#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析 12-15 零成本清单 MD -> activities 种子记录 (jsonl)
输入: /Users/lr/project9/零花-零成本立减金红包清单-2026-12-15.md
输出: /Users/lr/project9/.workbuddy/build/wool-app/activities.jsonl
"""
import json, re, sys

SRC = "/Users/lr/project9/零花-零成本立减金红包清单-2026-12-15.md"
OUT = "/Users/lr/project9/.workbuddy/build/wool-app/activities.jsonl"
SNAPSHOT = "2026-12-15"

BANK_KEYS = ["工商银行", "工行", "建设银行", "建行", "农业银行", "农行", "中国银行", "中行",
             "交通银行", "交行", "邮储银行", "邮储", "招商银行", "招行", "平安银行", "平安",
             "兴业银行", "兴业", "中信银行", "中信", "浦发银行", "浦发", "民生银行", "民生",
             "光大银行", "光大", "华夏银行", "华夏", "广发银行", "广发", "北京银行", "宁波银行",
             "上海银行", "江苏银行", "杭州银行", "浙商银行", "浙商", "恒丰银行", "渤海银行",
             "徽商银行", "中原银行", "西安银行", "蒙商银行", "哈密银行", "农商", "农信",
             "银联", "云闪付", "移动", "电信", "联通"]

def infer_bank(text):
    for k in BANK_KEYS:
        if k in text:
            return k
    return "其他"

REGION_PAT = re.compile(r'（([^（）]*?)-(?:全国|限)）|限([一-龥]{2,6})(?:手机号|开户|借记卡|信用卡|卡)')
def infer_region(text):
    m = REGION_PAT.search(text or "")
    if m:
        return (m.group(1) or m.group(2) or "").strip()
    m2 = re.search(r'(北京|南京|山东|江苏|河北|四川|广东|湖南|湖北|浙江|上海|深圳|广州|苏州|宁波|天津|重庆|河南|安徽|陕西|云南|贵州)', text or "")
    if m2 and ("银行" in (text or "") or "行" in (text or "")[:30]):
        return m2.group(1)
    return ""

def parse_day(text):
    m = re.search(r'2026-12-(\d+)', text or "")
    if m:
        return int(m.group(1))
    m = re.search(r'12\s*[-月]\s*(\d+)\s*[日号]', text or "")
    if m:
        return int(m.group(1))
    return 0

BANK_NORM = {"工商银行": "工行", "建设银行": "建行", "农业银行": "农行", "中国银行": "中行",
             "交通银行": "交行", "招商银行": "招行", "平安银行": "平安", "中信银行": "中信",
             "浦发银行": "浦发", "民生银行": "民生", "光大银行": "光大", "华夏银行": "华夏",
             "广发银行": "广发", "浙商银行": "浙商", "恒丰银行": "恒丰", "邮政储蓄": "邮储",
             "农商/农信": "农商", "农村信用社": "农商"}

def norm_bank(b):
    return BANK_NORM.get(b, b)

def split_fields(line):
    """**name**｜权益：x｜金额量级：y｜门槛：z｜频次：w｜时段：v｜截止：u（s）｜来源：t"""
    d = {"name": "", "welfare": "", "amount": "", "threshold": "", "freq": "",
         "slot": "", "deadline": "", "status": "", "src": ""}
    m = re.match(r'\*\*(.+?)\*\*', line)
    if m:
        d["name"] = m.group(1).strip()
    rest = line[m.end():] if m else line
    for part in rest.split("｜"):
        part = part.strip()
        if "：" not in part:
            continue
        k, v = part.split("：", 1)
        v = v.strip()
        if k == "权益": d["welfare"] = v
        elif k == "金额量级": d["amount"] = v
        elif k == "门槛": d["threshold"] = v
        elif k == "频次": d["freq"] = v
        elif k == "时段": d["slot"] = v
        elif k == "截止":
            mm = re.match(r'([^（]*)（(.+)）', v)
            if mm:
                d["deadline"], d["status"] = mm.group(1).strip(), mm.group(2).strip()
            else:
                d["deadline"] = v
        elif k == "来源": d["src"] = v
    return d

text = open(SRC, encoding="utf-8").read()
lines = text.split("\n")

def section(start_pat, end_pat):
    out, on = [], False
    for ln in lines:
        if re.match(start_pat, ln):
            on = True
            continue
        if on and end_pat and re.match(end_pat, ln):
            break
        if on:
            out.append(ln)
    return out

rows = []
seq = 0
def add(tier, grade, bank, d, desc="", entry=""):
    global seq
    seq += 1
    blob = " ".join([d.get("name", ""), d.get("desc", ""), entry, desc])
    rows.append({
        "id": f"a{seq:04d}",
        "bank": norm_bank(bank),
        "name": d.get("name", ""),
        "welfare": d.get("welfare", ""),
        "grade": grade,
        "tier": tier,
        "threshold": d.get("threshold", ""),
        "amount": d.get("amount", ""),
        "freq": d.get("freq", ""),
        "slot": d.get("slot", ""),
        "deadline": d.get("deadline", ""),
        "deadline_day": parse_day(d.get("deadline", "") + " " + entry),
        "status": d.get("status", ""),
        "src": d.get("src", ""),
        "region": infer_region(blob),
        "desc": re.sub(r'\s+', ' ', desc).strip()[:300],
        "entry": re.sub(r'\s+', ' ', entry).strip()[:200],
        "snapshot": SNAPSHOT,
    })

# ---- §3 确认零成本 one_line 块（按银行分节）----
sec3 = section(r'^## 3\.', r'^## 4\.')
cur_bank, cur = "其他", None
for ln in sec3:
    h = re.match(r'^### (.+?)（(\d+) 条）', ln)
    if h:
        cur_bank = h.group(1)
        continue
    if ln.startswith("**"):
        if cur:
            add("sure", "A", cur_bank, cur[0], cur[1], cur[2])
        cur = (split_fields(ln), "", "")
        continue
    s = ln.strip()
    if s.startswith("- 入口/操作："):
        cur = (cur[0], s[len("- 入口/操作："):], cur[2])
    elif s.startswith("- 活动入口："):
        cur = (cur[0], cur[1], s[len("- 活动入口："):])
if cur:
    add("sure", "A", cur_bank, cur[0], cur[1], cur[2])

# ---- §4 待核实紧凑行 ----
sec4 = section(r'^## 4\.', r'^### 4\.1')
for ln in sec4:
    m = re.match(r'^- \*\*(.+?)\*\*（(\d+) 条线报 / 归一化 (\d+) 个活动）：(.+)$', ln)
    if not m:
        continue
    bank = m.group(1)
    for item in m.group(4).split("；"):
        item = item.strip()
        if not item:
            continue
        tag = re.search(r'（(\d+)条(?:/(\d{4}-\d{1,2}-\d{1,2}[^）]*)?)?）\s*$', item)
        title = re.sub(r'（\d+条(?:/[^）]*)?）\s*$', '', item).strip()
        d = {"name": title, "welfare": "立减金/红包", "threshold": "未标注(待核实)",
             "freq": "未标注", "src": "散帖"}
        add("pend", "A", bank, d,
            desc=f"线报标题（出现 {tag.group(1) if tag else 1} 次）",
            entry="")
        rows[-1]["deadline"] = ""

# ---- §4.1 主帖/速览待核实 ----
sec41 = section(r'^### 4\.1', r'^## 5\.')
for ln in sec41:
    m = re.match(r'^- \[(.+?)/(.+?)\] (.+)$', ln)
    if not m:
        continue
    src, bank, rest = m.group(1), m.group(2), m.group(3)
    parts = [p.strip() for p in rest.split("｜")]
    d = {"name": parts[0] if parts else "", "welfare": "立减金/红包",
         "threshold": "未标注(待核实)", "freq": parts[1] if len(parts) > 1 else "未标注",
         "src": src}
    add("pend", "A", bank, d, desc="｜".join(parts[2:]) if len(parts) > 2 else "")

# ---- §5 可回收 one_line（无银行分节，关键词推断）----
sec5 = section(r'^## 5\.', r'^## 6\.')
cur = None
for ln in sec5:
    if ln.startswith("**"):
        if cur:
            d, desc, entry = cur
            add("recy", "B", infer_bank(d.get("name", "") + " " + desc), d, desc, entry)
        cur = (split_fields(ln), "", "")
        continue
    s = ln.strip()
    if s.startswith("- 入口/操作："):
        cur = (cur[0], s[len("- 入口/操作："):], cur[2])
    elif s.startswith("- 活动入口："):
        cur = (cur[0], cur[1], s[len("- 活动入口："):])
if cur:
    d, desc, entry = cur
    add("recy", "B", infer_bank(d.get("name", "") + " " + desc), d, desc, entry)

from collections import Counter
print("total:", len(rows))
print("by tier:", Counter(r["tier"] for r in rows))
print("by bank:", Counter(r["bank"] for r in rows).most_common())
print("urgent(sure, deadline_day>=15):", sum(1 for r in rows if r["tier"] == "sure" and r["deadline_day"] >= 15))
print("deadline_day=15:", sum(1 for r in rows if r["deadline_day"] == 15))
with open(OUT, "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("saved:", OUT)