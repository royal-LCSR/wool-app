#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""入口回填 + 入口文本清洗（2026-12-17）。

做三件事：
1) 按 entry_backfill_1217.json 把 15 条 URL 型条目的 entry 换成来源页正文里的真实入口；
2) 占位入口「微信小程序（12月18日截止）」→ 清空，desc 追加渠道说明（前端显示「入口未标注」）；
3) 其余入口文本去掉「（X月X日截止）」截止后缀（截止日已在 deadline 字段里）。

用法：
  python3 backfill_entries.py --dry-run        # 只打印将变更的内容，不写任何东西
  python3 backfill_entries.py --apply-db       # 改 activities.jsonl + 写云端 + 回读核验
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import entry_extract as ee  # noqa: E402

JSONL = HERE / "activities.jsonl"
PLAN = HERE / "entry_backfill_1217.json"
SKILL_SCRIPTS = Path("/Users/lr/.workbuddy/plugins/cache/workbuddy-builtin/skill-workbuddy-html/"
                     "5.13.1-wb.46203104.g61cd03a9.h4e1a2bba13af/scripts/database")
DATABASE_ID = "PgNNNketlexgRfDNazmTnP"

PLACEHOLDER_NOTE = "｜原帖仅注明渠道：微信小程序（未给小程序名与路径）"


def load_rows():
    return [json.loads(l) for l in JSONL.read_text(encoding="utf-8").splitlines() if l.strip()]


def build_updates(rows, plan):
    """返回 {id: {"entry":..., "desc":..., "why":...}}，只含真正变化的字段。"""
    by_id = {r["id"]: r for r in rows}
    upd = {}

    # 1) 自动清洗：占位入口 / 截止后缀
    for r in rows:
        old = r.get("entry") or ""
        if not old or "http" in old:
            continue
        if ee.is_placeholder_entry(old):
            new_desc = (r.get("desc") or "") + PLACEHOLDER_NOTE
            upd[r["id"]] = {"entry": "", "desc": new_desc, "why": "占位入口清空"}
            continue
        cleaned = ee.clean_entry_text(old)
        if cleaned != old:
            upd[r["id"]] = {"entry": cleaned, "desc": r.get("desc") or "", "why": "去截止后缀"}

    # 2) 回填清单覆盖
    for it in plan["items"]:
        i = it["id"]
        r = by_id[i]
        rec = upd.setdefault(i, {"entry": r.get("entry") or "", "desc": r.get("desc") or "", "why": "来源页入口回填"})
        if "entry" in it:
            rec["entry"] = it["entry"]
        if it.get("desc_suffix") and it["desc_suffix"] not in rec["desc"]:
            rec["desc"] = rec["desc"] + it["desc_suffix"]
        rec["why"] = "来源页入口回填" + ("+原帖无入口说明" if "entry" not in it else "")
    # 3) 只保留真正变化的
    out = {}
    for i, rec in upd.items():
        r = by_id[i]
        ch = {}
        if rec["entry"] != (r.get("entry") or ""):
            ch["entry"] = rec["entry"]
        if rec["desc"] != (r.get("desc") or ""):
            ch["desc"] = rec["desc"]
        if ch:
            ch["why"] = rec["why"]
            out[i] = ch
    return out


def fetch_db():
    out, cursor = [], None
    for _ in range(20):
        cmd = [sys.executable, str(SKILL_SCRIPTS / "query_database_record.py"), "--database-id", DATABASE_ID, "--page-size", "200"]
        if cursor:
            cmd += ["--start-cursor", cursor]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("query failed: " + (r.stderr or r.stdout)[:300])
        data = json.loads(r.stdout.strip().splitlines()[-1])
        out.extend(data.get("results") or [])
        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")
        if not cursor:
            break
    return out


def push_db(db_rows, updates):
    rec_by_id = {r["id"]: r["record_id"] for r in db_rows}
    records = []
    for i, ch in updates.items():
        props = {}
        if "entry" in ch:
            props["entry"] = {"text": ch["entry"]}
        if "desc" in ch:
            props["desc"] = {"text": ch["desc"]}
        records.append({"record_id": rec_by_id[i], "properties": props})
    ok = 0
    for k in range(0, len(records), 50):
        chunk = records[k:k + 50]
        payload = {"database_id": DATABASE_ID, "records": chunk}
        r = subprocess.run([sys.executable, str(SKILL_SCRIPTS / "batch_update_database_records.py"), "--stdin"],
                           input=json.dumps(payload, ensure_ascii=False), capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("batch update failed: " + (r.stderr or r.stdout)[:500])
        ok += len(chunk)
        print("  已提交 %d 条 (累计 %d/%d)" % (len(chunk), ok, len(records)))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply-db", action="store_true")
    args = ap.parse_args()
    rows = load_rows()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    updates = build_updates(rows, plan)
    print("待更新 %d 条" % len(updates))
    for i, ch in updates.items():
        print("  %s [%s] entry: %r -> %r" % (i, ch["why"], next(r.get("entry") for r in rows if r["id"] == i)[:38],
                                            ch.get("entry", "(不变)")[:60]))
        if "desc" in ch:
            print("      desc += %r" % ch["desc"][-40:])
    if args.dry_run or not args.apply_db:
        return 0

    # 写 jsonl
    for r in rows:
        ch = updates.get(r["id"])
        if not ch:
            continue
        if "entry" in ch:
            r["entry"] = ch["entry"]
        if "desc" in ch:
            r["desc"] = ch["desc"]
    JSONL.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print("activities.jsonl 已写回")

    db_rows = fetch_db()
    print("云端现有 %d 条" % len(db_rows))
    push_db(db_rows, updates)

    # 回读核验
    again = {r["id"]: r for r in fetch_db()}
    bad = 0
    for i, ch in updates.items():
        if "entry" in ch and (again[i].get("entry") or "") != ch["entry"]:
            bad += 1
            print("  VERIFY FAIL entry", i, repr(again[i].get("entry"))[:60])
        if "desc" in ch and (again[i].get("desc") or "") != ch["desc"]:
            bad += 1
            print("  VERIFY FAIL desc", i)
    print("回读核验：%d 条更新，%d 处不一致" % (len(updates), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
