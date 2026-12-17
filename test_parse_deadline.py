#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""parse_deadline 红例：来源时间戳不是截止日；显式截止/到期才认。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_refresh as dr  # noqa: E402

CASES = [
    # (block, 期望日号, 说明)
    ("赚客吧 | 2026-12-17 08:36", 0, "红例：赚客吧发帖时间戳不是截止日"),
    ("搜索:微信立减金 | 2026-12-14 23:11", 0, "红例：搜索线报时间戳不是截止日"),
    ("酷安 | 2026-12-15 17:21", 0, "红例：酷安时间戳不是截止日"),
    ("小嘀咕 | 2026-12-16 17:59", 0, "红例：小嘀咕时间戳不是截止日"),
    ("活动截止 2026-12-31", 31, "显式截止+日期"),
    ("2026-12-31 截止", 31, "日期+截止"),
    ("即日起至2026-12-25", 25, "至+日期"),
    ("12月31日截止", 31, "12月N日截止"),
    ("截止日期：12月20日", 20, "截止日期：12月N日"),
    ("（截止 2026-12-17）", 17, "括号内截止日期"),
    ("每日9点开抢，2026-12-31 截止（今日）", 31, "带说明的截止日期"),
    ("活动时间 2026-12-01 至 2026-12-20", 20, "至后面的日期"),
]


def main():
    fails = 0
    for block, want, note in CASES:
        got = dr.parse_deadline(block)
        ok = got == want
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + note + " | want=%s got=%s | %r" % (want, got, block))
    print("\n%d PASS / %d FAIL" % (len(CASES) - fails, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
