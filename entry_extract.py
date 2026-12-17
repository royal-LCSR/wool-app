#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""入口抽取：从线报详情页正文提取「真实入口」并清洗历史入口文本。

背景：旧逻辑把「正文里第一个 URL」当入口，导致散帖入口是线报酷原帖地址、
主帖入口是「微信小程序（12月18日截止）」这类占位文字。真实入口要在原帖正文里找：
  1) 活动链接（排除原帖/聚合/站内功能链接，且必须带合法主机名）；
  2) 没有链接就找 App 操作路径句（如「工行 App 搜「工行消费季」→ …」）；
  3) 都没有就返回空，前端显示「入口未标注」，不编造。
"""
import re
from urllib.parse import urlparse

# 原帖来源/聚合/站内功能链接：不是活动入口，不能当 entry
NON_ENTRY_HOSTS = (
    "new.xianbao.fun", "xianbao.fun", "iqnew.com", "zblogcn.com", "beian.miit.gov.cn",
    "douban.com", "coolapk.com", "zuanke8.com", "xdglt.com", "huluxia.com",
    "ym2.cc", "playai.ren",
)

URL_RE = re.compile(r"https?://[^\s\u4e00-\u9fff…\"'<>）)】]+")
MALFORMED_URL_RE = re.compile(r"^https?://(?:/|$)")
ENTRY_HINT_RE = re.compile(r"活动地址|活动链接|参与地址|领取地址|附链接")
APP_WORD_RE = re.compile(r"(?:APP|App|app)")
APP_STEP_RE = re.compile(r"搜索|搜「|搜【|搜“|搜\"|→|->|-|首页|底部|顶部|会员|小程序|公众号")
ONLY_APP_NAME_RE = re.compile(r"^活动地址\s*[:：]?\s*\S{0,12}(?:APP|App|app)\s*[。.]?$")

# 「（12月18日截止）」这类截止说明属于 deadline 字段，不属于入口文本
DEADLINE_SUFFIX_RE = re.compile(r"[（(]\s*\d{1,2}月\d{1,2}[日号]\s*截止\s*[）)]")
# 只有渠道名、没有小程序名/路径的占位入口
PLACEHOLDER_ENTRY_RE = re.compile(r"^微信小程序(?:\s*$|[（(].*[）)])$")


def _host_ok(url):
    if MALFORMED_URL_RE.match(url):
        return False
    host = (urlparse(url).netloc or "").lower()
    if not host or "." not in host:
        return False
    return not any(host == h or host.endswith("." + h) for h in NON_ENTRY_HOSTS)


def extract_url(body):
    """正文里找活动链接；同一链接出现多次取最高频，带「活动地址」提示词的优先。"""
    cands = []
    for m in URL_RE.finditer(body or ""):
        u = m.group(0).rstrip(".,;:，。、；")
        if _host_ok(u):
            cands.append(u)
    if not cands:
        return ""
    hinted = []
    for line in (body or "").splitlines():
        if ENTRY_HINT_RE.search(line):
            for m in URL_RE.finditer(line):
                u = m.group(0).rstrip(".,;:，。、；")
                if u in cands and u not in hinted:
                    hinted.append(u)
    pool = hinted or cands
    return max(pool, key=lambda u: (pool.count(u), -pool.index(u)))


def extract_app_path(body):
    """正文里找 App 操作路径句；只写「活动地址：XX银行APP」这种不含步骤的不算。"""
    for raw in (body or "").splitlines():
        line = raw.strip()
        if len(line) < 8:
            continue
        if not APP_WORD_RE.search(line) or not APP_STEP_RE.search(line):
            continue
        if ONLY_APP_NAME_RE.match(line):
            continue
        return line
    return ""


def extract_entry(text):
    """返回 (kind, entry)：kind ∈ {'url','text',''}。"""
    u = extract_url(text)
    if u:
        return "url", u
    t = extract_app_path(text)
    if t:
        return "text", t
    return "", ""


def clean_entry_text(entry):
    """去掉入口文本里的「（X月X日截止）」截止后缀。"""
    return DEADLINE_SUFFIX_RE.sub("", entry or "").strip()


def is_placeholder_entry(entry):
    """「微信小程序（12月18日截止）」这类只有渠道名的占位入口。"""
    return bool(PLACEHOLDER_ENTRY_RE.match((entry or "").strip()))
