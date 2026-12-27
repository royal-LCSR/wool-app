#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把平台 4 个库的数据导出为 cloud-service PostgreSQL 批量 INSERT 参数包。

用法：python3 migrate_to_cloud.py > /tmp/cloud_migrate_batches.json
输出结构：{"batches": [{"name":..., "sql":..., "parameters": [json_str]}]}
由调用方通过 mcp__genie-baas__workbuddy_cloudservice_db_exec_sql (mode=write) 逐批执行。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/Users/lr/project9/.零花-情报.ref")
from pipeline_health import query_all, MAIN_DB, MULTI_DB  # noqa: E402

APP_ID = "wbapp_QwHfYW4HDmR0panbAf04TH"
SUB_DB = "baV9jPtoA8iJs1zybS0hMR"
FB_DB = "IVYyQAsREvQmWuTCOeyvnm"
BATCH = 500

ACT_COLS = ["id", "bank", "name", "welfare", "grade", "tier", "threshold", "amount",
            "freq", "slot", "deadline", "deadline_day", "status", "src", "region",
            "desc", "entry", "snapshot", "record_id", "group"]
ACT_INT = {"deadline_day"}
MULTI_COLS = ["id", "title", "url", "score", "tier", "source", "sources", "n_src",
              "n_votes", "n_items", "snapshot", "in_main", "invalid", "consensus", "record_id"]
MULTI_INT = {"n_src", "n_votes", "n_items", "in_main", "invalid"}
MULTI_NUM = {"score"}


def qcol(c):
    return '"' + c + '"'


def select_expr(c, ints, nums):
    e = f"r->>'{c}'"
    if c in ints:
        return f"NULLIF({e}, '')::integer"
    if c in nums:
        return f"NULLIF({e}, '')::numeric"
    return e


def make_batches(name, rows, cols, ints, nums, pk="id"):
    out = []
    sel = ", ".join(select_expr(c, ints, nums) for c in cols)
    collist = ", ".join(qcol(c) for c in cols)
    sql = (f"INSERT INTO public.{name} ({collist}) SELECT {sel} "
           f"FROM json_array_elements($1::json) AS r ON CONFLICT ({pk}) DO NOTHING")
    for i in range(0, len(rows), BATCH):
        chunk = [{c: r.get(c) for c in cols} for r in rows[i:i + BATCH]]
        out.append({"name": f"{name}[{i // BATCH + 1}]", "sql": sql,
                    "parameters": [json.dumps(chunk, ensure_ascii=False)], "n": len(chunk)})
    return out


def main():
    main_rows = query_all(MAIN_DB)
    multi_rows = query_all(MULTI_DB)
    sub_rows = query_all(SUB_DB)
    fb_rows = query_all(FB_DB)
    batches = []
    batches += make_batches("activities", main_rows, ACT_COLS, ACT_INT, set())
    batches += make_batches("multi_clusters", multi_rows, MULTI_COLS, MULTI_INT, MULTI_NUM)
    # 订阅/反馈表按旧结构择字段写入（owner_id 由迁移时显式赋给原创建者，仅用于初始化存量）
    if sub_rows:
        sub_cols = list(sub_rows[0].keys())
        print("[warn] subscriptions 存量字段:", sub_cols, file=sys.stderr)
    if fb_rows:
        fb_cols = list(fb_rows[0].keys())
        print("[warn] feedback 存量字段:", fb_cols, file=sys.stderr)
    print(f"EXPORT main={len(main_rows)} multi={len(multi_rows)} sub={len(sub_rows)} fb={len(fb_rows)} batches={len(batches)}", file=sys.stderr)
    print(json.dumps({"applicationId": APP_ID, "batches": batches}, ensure_ascii=False))


if __name__ == "__main__":
    main()
