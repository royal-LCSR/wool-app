#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""activities.jsonl -> 分批 PropertyValue 记录文件 (每批 ≤100)"""
import json, os

BASE = "/Users/lr/project9/.workbuddy/build/wool-app"
rows = [json.loads(l) for l in open(f"{BASE}/activities.jsonl", encoding="utf-8")]

def pv(r):
    props = {}
    for k, v in r.items():
        if k == "deadline_day":
            props[k] = {"number": int(v or 0)}
        else:
            props[k] = {"text": str(v or "")}
    return props

batches = [rows[i:i + 100] for i in range(0, len(rows), 100)]
paths = []
for i, b in enumerate(batches):
    p = f"{BASE}/batch_{i}.json"
    json.dump([pv(r) for r in b], open(p, "w", encoding="utf-8"), ensure_ascii=False)
    paths.append(p)
    print(f"batch_{i}.json: {len(b)} records")
print("total:", len(rows))