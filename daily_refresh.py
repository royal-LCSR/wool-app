#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日增量刷新管道：当日情报合并简报 -> 解析 -> v4 分级 -> 去重 -> 增量入库。

用法:
    python3 daily_refresh.py --date 2026-12-16 [--dry-run]

流程:
    1. 读取 <WOOL_BRIEF_DIR>/零花-每日情报合并简报-<date>.md
       （缺失时回退 零花-情报简报-<date>.md；目录默认 /Users/lr/project9，可用环境变量覆盖）
    2. 解析 A(主帖)/B(散帖)/E(省省吧) 三通道条目 -> 18 字段候选
    3. v4 分级：唯一排序键=获取权益的自身花费
       sure=确认零成本现金（精确白名单门槛） / recy=可回收等价物(话费等) /
       pend=待核实（线报未写门槛） / exclude=促消费·非现金·非银证主体
    4. 去重：与云端库存量比对（同 bank + 名称 token 重叠 or 金额+权益类相同）+ 批内去重
    5. 仅增量经 batch_add_database_records.py 入库，并追加本地 activities.jsonl
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entry_extract as ee  # noqa: E402

# 路径均可由环境变量覆盖（默认值与本机现行部署一致，已建自动化无需改动）：
#   WOOL_APP_BASE       本仓库根目录（activities.jsonl 所在处）
#   WOOL_BRIEF_DIR      情报简报所在目录（零花-每日情报合并简报-*.md / 零花-情报简报-*.md）
#   WOOL_SKILL_SCRIPTS  WorkBuddy workbuddy-html skill 的 scripts 目录（database CLI 所在处）
BASE = Path(os.environ.get("WOOL_APP_BASE", "/Users/lr/project9/.workbuddy/build/wool-app"))
BRIEF_DIR = Path(os.environ.get("WOOL_BRIEF_DIR", "/Users/lr/project9"))
JSONL = BASE / "activities.jsonl"
_SKILL_DEFAULT = "/Users/lr/.workbuddy/plugins/cache/workbuddy-builtin/skill-workbuddy-html"
_SKILL_GLOB = sorted(Path(_SKILL_DEFAULT).glob("*/scripts"), reverse=True)


def _resolve_skill_scripts():
    env = os.environ.get("WOOL_SKILL_SCRIPTS")
    if env and Path(env).is_dir():
        return Path(env)
    for cand in _SKILL_GLOB:
        if cand.is_dir():
            return cand
    return Path("/Users/lr/.workbuddy/plugins/cache/workbuddy-builtin/skill-workbuddy-html/5.13.1-wb.46203104.g61cd03a9.h4e1a2bba13af/scripts")


SKILL_SCRIPTS = _resolve_skill_scripts()
DATABASE_ID = "PgNNNketlexgRfDNazmTnP"

# ---------------------------------------------------------------- 基础词表
BANK_KEYS = ["工商银行", "工行", "建设银行", "建行", "农业银行", "农行", "中国银行", "中行",
             "交通银行", "交行", "邮储银行", "邮储", "招商银行", "招行", "平安银行", "平安",
             "兴业银行", "兴业", "中信银行", "中信", "浦发银行", "浦发", "民生银行", "民生",
             "光大银行", "光大", "华夏银行", "华夏", "广发银行", "广发", "北京银行", "宁波银行",
             "上海银行", "江苏银行", "杭州银行", "浙商银行", "浙商", "云闪付", "移动", "电信", "联通"]
BANK_NORM = {"工商银行": "工行", "建设银行": "建行", "农业银行": "农行", "中国银行": "中行",
             "交通银行": "交行", "招商银行": "招行", "平安银行": "平安", "中信银行": "中信",
             "浦发银行": "浦发", "民生银行": "民生", "光大银行": "光大", "华夏银行": "华夏",
             "广发银行": "广发", "浙商银行": "浙商"}
# 每日简报主体白名单（银/证/运营商/支付平台）；之外的非现金权益主体不计入现金库
CASH_SUBJECTS = set(BANK_KEYS) | {"支付宝", "微信", "微信支付", "云闪付"}

PROVINCES = ["北京", "上海", "天津", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江", "江苏",
             "浙江", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南", "广东", "海南",
             "四川", "贵州", "云南", "陕西", "甘肃", "青海", "广西", "内蒙古", "西藏", "宁夏",
             "新疆", "深圳", "广州", "苏州", "宁波", "杭州", "南京", "成都", "武汉", "西安"]

CASH_WORDS = ["立减金", "立减", "红包", "支付券", "还款金", "刷卡金", "现金", "余额宝红包"]
RF_WORDS = ["话费", "流量", "乘车券", "油卡", "电商券", "E卡", "积分兑"]
EXCLUDE_WORDS = ["消费领", "岁末消费", "里程兑", "旅行礼遇", "火锅立减优惠", "专属优惠",
                 "消费立减", "消费券", "会员", "权益礼", "新人礼包", "非现金"]

FILLER = ["用户", "直接领", "来领", "速速", "刚刚", "每人", "亲测", "可兑换", "自测", "限量",
          "出了", "两个", "有", "可", "的", "了", "吧", "速", "领"]


def norm_bank(text):
    for k in BANK_KEYS:
        if k in text:
            return BANK_NORM.get(k, k)
    return "其他"


def clean_tokens(name):
    """名称清洗：去银行名/填充词，保留数字(带单位)与权益词。"""
    s = name
    for k in BANK_KEYS:
        s = s.replace(k, " ")
    s = re.sub(r"[（(].*?[)）]", " ", s)
    s = re.sub(r"[^\w.%x×*]", " ", s)
    toks = []
    for t in s.split():
        t = t.strip(".")
        if not t or t in FILLER:
            continue
        if re.fullmatch(r"\d+(\.\d+)?", t) and float(t) > 31:  # 大额数字可能是金额语义，保留
            pass
        toks.append(t)
    return set(toks)


def benefit_class(text):
    if "话费" in text:
        return "话费"
    if "立减" in text:
        return "立减"
    if "红包" in text:
        return "红包"
    if "支付券" in text or "还款" in text:
        return "支付券"
    if "刷卡金" in text:
        return "刷卡金"
    return "其他"


def extract_amount(text):
    """统一金额归一：识别 (单价 x 数量) 结构，输出如 '0.39x7'；普通金额输出 '50.88元'。"""
    # 结构A：0.39x7张 / 7x0.39元（单价与数量顺序不定）
    m = re.search(r"(\d+(?:\.\d+)?)\s*[x×*]\s*(\d+(?:\.\d+)?)", text)
    if m and float(m.group(1)) != float(m.group(2)):
        a, b = m.group(1), m.group(2)
        lo, hi = (a, b) if float(a) < float(b) else (b, a)
        return f"{lo}x{hi}"
    # 结构B：0.39元话费7张（金额与张数分离）
    m = re.search(r"(\d+(?:\.\d+)?)\s*元[^，。；\n]{0,8}?(\d+)\s*张", text)
    if m:
        return f"{m.group(1)}x{m.group(2)}"
    # 结构C：7张0.39元（张数在前）
    m = re.search(r"(\d+)\s*张[^，。；\n]{0,8}?(\d+(?:\.\d+)?)\s*元", text)
    if m:
        return f"{m.group(2)}x{m.group(1)}"
    m = re.search(r"(至高|最高|up to)?\s*(\d+(?:\.\d+)?)\s*元", text)
    if m:
        return (m.group(1) or "") + m.group(2) + "元"
    m = re.search(r"(\d+(?:\.\d+)?)\s*积分", text)
    if m:
        return m.group(1) + "积分"
    m = re.search(r"(\d+)\s*[kK]\s*份", text)
    if m:
        return m.group(1) + "k份"
    return ""


def extract_region(block, title):
    m = re.search(r"地区限定[：:]\s*([^\n（(]+)", block)
    if m:
        raw = m.group(1).strip().rstrip("卡）)")
        for p in PROVINCES:
            if p in raw:
                return raw if "/" in raw or len(raw) <= 6 else p
        return raw
    m = re.search(r"[（(]([一-龥]{2,8})-[全限]", title)
    if m:
        return m.group(1)
    for p in PROVINCES:
        if p in title:
            return p
    return ""


def parse_freq(block):
    if re.search(r"\bdaily\b|每日|天天", block):
        return "每日"
    if re.search(r"\bweekly\b|每周", block):
        return "每周"
    if re.search(r"\bmonthly\b|每月", block):
        return "每月"
    return "未标注"


def parse_deadline(block):
    """从线报正文提取 12 月截止日（日号，0=未标注）。

    只认显式写了「截止/到期/截至/结束/至」的日期；来源时间戳
    （如「赚客吧 | 2026-12-17 08:36」）是发帖时间，不是截止日。
    """
    s = re.sub(r"20\d{2}-\d{1,2}-\d{1,2}\s+\d{1,2}:\d{2}", " ", block)
    pats = (
        r"20\d{2}-12-(\d{1,2})\s*日?\s*(?:截止|到期|结束)",
        r"(?:截止|到期|截至|结束)\s*(?:时间|日期)?\s*[:：]?\s*(?:20\d{2}-)?12-(\d{1,2})",
        r"(?:截止|到期|截至|结束)\s*(?:时间|日期)?\s*[:：]?\s*12月(\d{1,2})[日号]?",
        r"(?:至|到)\s*20\d{2}-12-(\d{1,2})",
        r"12月(\d{1,2})[日号]\s*(?:截止|到期|结束)",
    )
    for pat in pats:
        m = re.search(pat, s)
        if m:
            return int(m.group(1))
    return 0


def parse_threshold(title, block):
    if re.search(r"无门槛|零门槛", title + block):
        return "无门槛（线报自称）"
    if "受邀" in title + block:
        return "受邀"
    if "限量" in title + block:
        return "限量"
    m = re.search(r"满(\d+[-–]\d+|\d+)", title)
    if m:
        return "满" + m.group(1)
    return ""


def parse_welfare(text):
    if "话费" in text:
        return "话费"
    if "立减" in text:
        return "立减金"
    if "红包" in text:
        return "红包"
    if "支付券" in text or "还款" in text:
        return "支付/还款券"
    if "刷卡金" in text:
        return "刷卡金"
    if "积分" in text:
        return "话费/积分" if "话费" in text else "积分"
    return "其他"


def grade_item(title, block, channel, source=""):
    """v4 分级，返回 (tier, grade) 或 None=排除。主体口径：A/B 通道看标题主办方，E 通道看来源前缀。"""
    blob = title + " " + block
    if channel == "省省吧":
        subject = source.split("｜")[0].split("|")[0].strip()
        if not (subject in CASH_SUBJECTS or subject in BANK_KEYS):
            return None
    else:
        if not any(k in blob for k in CASH_SUBJECTS):
            return None
    # 排除：促消费 / 非现金权益 / 需付费
    for w in EXCLUDE_WORDS:
        if w in blob:
            return None
    if re.search(r"付费[:：]?\s*paid", block):
        return None
    benefit = benefit_class(blob)
    has_cash = any(w in blob for w in CASH_WORDS)
    # 可回收等价物：话费券/话费红包等刚性可回收项
    if benefit == "话费":
        return ("recy", "B")
    # 现金类但未验证门槛 -> 待核实
    if has_cash or benefit in ("立减", "红包", "支付券", "刷卡金"):
        return ("pend", "A")
    return None


# ---------------------------------------------------------------- 简报解析
ITEM_RE = re.compile(r"^(\d+)\.\s+\*\*\[(\d+(?:\.\d+)?)\]\s+(.+?)\*\*(?:（(.+?)）)?\s*$")
# 单通道简报（collect.py 直出格式）圆点条目：`- **[9] 标题**  ` 或 `- [7] 标题（来源）`
BULLET_HI_RE = re.compile(r"^-\s+\*\*\[(\d+(?:\.\d+)?)\]\s+(.+?)\*\*(.*)$")
BULLET_SC_RE = re.compile(r"^-\s+\[(\d+(?:\.\d+)?)\]\s+(.+?)（([^（）]+)）\s*(.*)$")
SECTION_RE = re.compile(r"^#{2,6}\s+(.+?)\s*$")


def _channel_from_heading(title):
    """标题 -> 通道名；'KEEP'=非通道标题（小节/前言），保持当前通道。"""
    if title.startswith("A 通道") or "标准库" in title:
        return "主帖"
    if title.startswith("B 通道"):
        return "散帖"
    if title.startswith("E 通道"):
        return "省省吧"
    if title.startswith("C 通道"):
        return None  # 严选库存量速览，不解析
    return "KEEP"


def parse_table_row(ln):
    """解析 markdown 表格行为候选条目（2026-12-17 起简报改用表格呈现）。
    列形如 | 评分 | 标题 | 来源 | 链接/时间 | 依据 |；转义竖线 \\| 不当分隔。
    非数据行（表头/分隔行/非表格行）返回 None。表格条目为闭合项，不再累积后续行。"""
    if not ln.lstrip().startswith("|"):
        return None
    parts = [p.strip() for p in re.split(r"(?<!\\)\|", ln.strip())]
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    if len(parts) < 3:
        return None
    score_cell = parts[0].strip("*").strip("[]").strip("*")
    if not re.fullmatch(r"\d+(\.\d+)?", score_cell):
        return None
    title = parts[1].replace("**", "").strip()
    source = parts[2].replace("**", "").strip()
    rest = [p.replace("**", "").replace("\\|", "|").strip() for p in parts[3:]]
    block = " | ".join([source] + [r for r in rest if r]).strip()
    return {"idx": 0, "score": float(score_cell), "title": title, "source": source,
            "channel": None, "block": block, "closed": True}


def parse_brief(path, default_channel=None):
    text = Path(path).read_text(encoding="utf-8")
    lines = text.splitlines()
    channel = None
    items = []
    cur = None
    for ln in lines:
        sec = SECTION_RE.match(ln)
        if sec:
            ch = _channel_from_heading(sec.group(1).strip())
            if ch != "KEEP":
                channel = ch
            cur = None
            continue
        row = parse_table_row(ln)
        if row is not None and channel:
            row["channel"] = channel
            items.append(row)
            cur = row
            continue
        m = ITEM_RE.match(ln)
        if m and channel:
            cur = {"idx": int(m.group(1)), "score": float(m.group(2)), "title": m.group(3).strip(),
                   "source": (m.group(4) or "").strip(), "channel": channel, "block": ""}
            items.append(cur)
            continue
        # 单通道简报（如 2026-12-25 零花-情报简报：collect.py 直出，无「A 通道」小节标题）：
        # 圆点条目 `- **[9] 标题**`（高价值）/`- [7] 标题（来源）`（关注），无通道标题时默认归「主帖」
        mb = BULLET_HI_RE.match(ln)
        if mb:
            cur = {"idx": 0, "score": float(mb.group(1)), "title": mb.group(2).strip(),
                   "source": "", "channel": channel or default_channel or "主帖",
                   "block": (mb.group(3) or "").strip()}
            items.append(cur)
            continue
        mb2 = BULLET_SC_RE.match(ln)
        if mb2:
            cur = {"idx": 0, "score": float(mb2.group(1)), "title": mb2.group(2).strip(),
                   "source": mb2.group(3).strip(), "channel": channel or default_channel or "主帖",
                   "block": (mb2.group(4) or "").strip()}
            items.append(cur)
            continue
        if cur is not None and ln.strip() and not cur.get("closed"):
            cur["block"] += ln.strip() + "\n"
        if ln.startswith("---") and cur is not None:
            cur = None
    # 兼容 2026-12-18 起的新简报格式：编号标题行不含来源，来源在后续缩进行「来源：X｜...」
    # 单通道简报为「来源 X｜...」（无冒号），一并兼容
    for it in items:
        if not it.get("source"):
            sm = re.search(r"来源[:：]?\s*([^\n]+)", it.get("block", ""))
            if sm:
                it["source"] = sm.group(1).strip()
            elif it.get("channel") == "省省吧":
                # 省省吧条目：`- **[5.5] 标题**（建设银行｜非现金…） ｜…` → source 取括号内主体
                mm = re.match(r"（([^｜）]+)", it.get("block", ""))
                if mm:
                    it["source"] = mm.group(1).strip()
    return items


def build_record(item, date, seq):
    title, block, channel = item["title"], item["block"], item["channel"]
    title = title.strip(".。…· \t")
    bank = norm_bank(title + " " + item["source"])
    tier_grade = grade_item(title, block, channel, item["source"])
    if tier_grade is None:
        return None, None
    tier, grade = tier_grade
    link_m = re.search(r"https?://\S+", block)
    entry = link_m.group(0).rstrip("）)") if link_m else ""
    # 入口清洗：去掉「（X月X日截止）」后缀；只有渠道名的占位入口（微信小程序）不算入口
    entry = ee.clean_entry_text(entry)
    if ee.is_placeholder_entry(entry):
        entry = ""
    deadline_day = parse_deadline(block)
    deadline = f"2026-12-{deadline_day:02d}" if deadline_day else "未标注"
    status = ""
    if tier != "pend":
        status = "有效(未标注截止)"
    rec = {
        "id": f"a{seq:04d}",
        "bank": bank,
        "name": title,
        "welfare": parse_welfare(title + " " + block),
        "grade": grade,
        "tier": tier,
        "threshold": parse_threshold(title, block),
        "amount": extract_amount(title),
        "freq": parse_freq(block),
        "slot": f"{date[5:]} 新增",
        "deadline": deadline,
        "deadline_day": deadline_day,
        "status": status,
        "src": channel if channel != "省省吧" else "散帖",
        "region": extract_region(block, title),
        "desc": re.sub(r"\s+", " ", block).strip()[:200],
        "entry": entry,
        "snapshot": date,
    }
    return rec, (tier, grade)


# ---------------------------------------------------------------- 去重
def dup_key(rec):
    return (rec["bank"], benefit_class(rec["name"] + " " + rec["welfare"]), rec["amount"])


def is_dup(a, b):
    if a["bank"] != b["bank"]:
        return False
    ta, tb = clean_tokens(a["name"]), clean_tokens(b["name"])
    if ta and tb:
        inter = len(ta & tb)
        union = len(ta | tb)
        # 双 token 以上重叠才认重名（防「立减金」这类单词弱匹配）；高重叠度可放宽
        if (inter >= 2 and union and inter / union >= 0.34) or (union and inter / union >= 0.6):
            return True
    if a["amount"] and a["amount"] == b["amount"] and benefit_class(a["name"]) == benefit_class(b["name"]):
        return True
    return False


def fetch_existing():
    """全量拉取云端库存量（分页），返回 record dict 列表。"""
    out, cursor = [], None
    for _ in range(20):
        cmd = ["python3", str(SKILL_SCRIPTS / "database" / "query_database_record.py"),
               "--database-id", DATABASE_ID, "--page-size", "200"]
        if cursor:
            cmd += ["--start-cursor", cursor]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"query failed: {r.stderr[:200]}")
        data = json.loads(r.stdout.strip().splitlines()[-1])
        out.extend(data.get("results") or [])
        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")
        if not cursor:
            break
    return out


def cli(script, args, stdin_text=None):
    r = subprocess.run(["python3", str(SKILL_SCRIPTS / "database" / script), *args],
                       input=stdin_text, capture_output=True, text=True)
    return r


def to_property_values(records):
    """裸字段 -> PropertyValue 包装（deadline_day 为 number，其余 text）。"""
    out = []
    for r in records:
        props = {}
        for k, v in r.items():
            if k == "deadline_day":
                props[k] = {"number": int(v or 0)}
            else:
                props[k] = {"text": str(v or "")}
        out.append(props)
    return out


def add_records(records):
    """经 stdin 分批 1-100 条入库；按输出内容判定成功（该 CLI 出错退出码也是 0，不可信）。"""
    ok, errors = 0, []
    payload_records = to_property_values(records)
    for i in range(0, len(payload_records), 100):
        batch = payload_records[i:i + 100]
        payload = json.dumps({"database_id": DATABASE_ID, "records": batch}, ensure_ascii=False)
        r = cli("batch_add_database_records.py", ["--stdin"], stdin_text=payload)
        out = (r.stdout or "").strip()
        try:
            resp = json.loads(out.splitlines()[-1]) if out else {}
        except json.JSONDecodeError:
            resp = {}
        if isinstance(resp, dict) and "error" not in resp and resp:
            ok += len(batch)
        else:
            errors.append(out[:300] or r.stderr[:300])
    return ok, errors


def db_count(extra_filter=None):
    agg = [{"name": "n", "type": "count"}]
    if extra_filter:
        agg[0]["filter"] = extra_filter
    r = cli("aggregate_database.py", ["--database-id", DATABASE_ID, "--aggregates", json.dumps(agg)])
    try:
        return json.loads((r.stdout or "").strip())["results"][0]["value"]
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    date = args.date

    brief = BRIEF_DIR / f"零花-每日情报合并简报-{date}.md"
    if brief.exists():
        items = parse_brief(brief)
    else:
        # 合并简报缺失（晚班模型未写出）时，直接从 3 份通道简报拼条目：A 情报 / B 浏览器 / E 省省吧
        items = []
        for pth, dch in ((BRIEF_DIR / f"零花-情报简报-{date}.md", "主帖"),
                         (BRIEF_DIR / f"零花-浏览器线报-{date}.md", "散帖"),
                         (BRIEF_DIR / f"零花-省省吧增量简报-{date}.md", "省省吧")):
            if pth.exists():
                items.extend(parse_brief(pth, default_channel=dch))
        if not items:
            print(f"NO_BRIEF {date}：当日情报简报不存在，跳过（管道日自动运行时属正常——未到早班生成时间）。")
            return 2

    if not items:
        print(f"NO_ITEMS {date}：简报中无可解析条目。")
        return 2

    existing = fetch_existing()
    print(f"存量记录: {len(existing)} 条")
    local = [json.loads(l) for l in open(JSONL, encoding="utf-8")] if JSONL.exists() else []
    max_id = max([int(r["id"][1:]) for r in local if r.get("id", "").startswith("a")] or [0])
    if existing:
        max_id = max(max_id, max([int(r["id"][1:]) for r in existing if r.get("id", "").startswith("a")]))

    new_recs, excluded, dup_db = [], 0, 0
    for it in items:
        rec, _ = build_record(it, date, 0)
        if rec is None:
            excluded += 1
            continue
        hit = next((e for e in existing if is_dup(rec, e)), None) or next((n for n in new_recs if is_dup(rec, n)), None)
        if hit is not None:
            dup_db += 1
            print(f"  = [重复] {rec['name'][:36]} -> 命中存量「{hit['name'][:36]}」（{hit.get('src','')}/{hit.get('snapshot','')}）")
            continue
        new_recs.append(rec)

    # 编号接续存量
    for i, rec in enumerate(new_recs):
        rec["id"] = f"a{max_id + 1 + i:04d}"

    print(f"候选条目: {len(items)} | 分级排除(促消费/非现金/非主体): {excluded} | 重复(批内+存量): {dup_db} | 待新增: {len(new_recs)}")
    for r in new_recs:
        print(f"  + [{r['tier']}] {r['bank']} | {r['name'][:40]} | {r['amount'] or '-'} | {r['freq']}")

    if args.dry_run or not new_recs:
        if new_recs:
            print("DRY_RUN：未写入。")
        return 0

    before = db_count()
    # 同日可能分次补跑（如先补单通道后补全通道）：先记快照基数，核验用「增量差」而非绝对数
    snap_filter = {"property": {"property": "snapshot", "text": {"equals": date}}}
    before_snap = db_count(snap_filter)
    ok, errors = add_records(new_recs)
    # 回读核验：本次新增写入数必须等于待新增数（防 CLI 静默失败）；同日补跑用增量差
    after_snap = db_count(snap_filter)
    print(f"入库: {ok}/{len(new_recs)} 条 | 云端快照[{date}]记录数: {after_snap}（前 {before_snap}，本次 +{after_snap - before_snap}） | 库总量: {db_count()}（刷新前 {before}）")
    if errors:
        for e in errors:
            print("ERROR:", e)
    if after_snap - before_snap == len(new_recs):
        with open(JSONL, "a", encoding="utf-8") as f:
            for r in new_recs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"本地索引已追加（activities.jsonl 现有 {len(local) + len(new_recs)} 条）")
        return 0
    print("VERIFY_FAIL：云端条数与预期不符，未追加本地索引。请检查数据库连接与记录内容。")
    return 1


if __name__ == "__main__":
    sys.exit(main())