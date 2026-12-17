#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""entry_extract 用例：正例用 12-17 线报酷详情页实抓正文片段；红例防把原帖链接/占位文字当入口。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entry_extract as ee  # noqa: E402

CEB_WEB = ("https://eoap.cebbank.com/uiap/ebzh/static/#/multi-task?id=141&mertype=merchantweb"
           "&distribution=bd83b70ca3897a343ef99aacb8ce9c236484861e2d3b0c552599f493acd0fef376fcf242cf35fd9423534f7ff036e8b7")

URL_CASES = [
    # (正文, 期望 URL 或 "", 说明)
    ("微信打开底部地址 跳转光大 完成任务抽奖试试\n活动地址：" + CEB_WEB + "\n扫码参与：\n智能AI助手为您解析出二维码链接：" + CEB_WEB,
     CEB_WEB, "正例：活动地址出现两次取该链接"),
    ("光大银行微信立减金10元 跳转有情况可能火爆\n附链接\nhttps:///uiap/ebzh/static/#/multi-task?id=141", "",
     "红例：缺主机名的 https:/// 不是可用入口"),
    ("中国银行 App → 中银财富节 →「风险测评 完成有礼」→ 点「立即报名参加」", "",
     "红例：正文没有链接不返回 URL"),
    ("查看原文 原帖 https://www.iqnew.com/activity/217032.html", "",
     "红例：爱Q生活网原文链接不是活动入口"),
    ("豆瓣原帖 https://www.douban.com/doubanapp/dispatch?uri=/group/topic/508904429", "",
     "红例：豆瓣原帖链接不是活动入口"),
    ("原帖 https://www.coolapk.com/feed/75647626 酷安", "", "红例：酷安原帖链接不是活动入口"),
    ("原帖 http://www.zuanke8.com/thread-9565927-1-1.html", "", "红例：赚客吧原帖链接不是活动入口"),
    ("原帖 https://h5.xdglt.com/mag/circle/v1/show/wapShowView?content_id=475342", "",
     "红例：小嘀咕原帖链接不是活动入口"),
    ("活动地址：https://eoap.cebbank.com/uiap/ebzh/static/#/detail?id=1448145&type=1&shareSource=1\n扫码参与：",
     "https://eoap.cebbank.com/uiap/ebzh/static/#/detail?id=1448145&type=1&shareSource=1", "正例：光大 detail 活动地址"),
    ("活动地址：微信打开：https://syx6.dmsp.ccb.com/ccbact/m30106/AP010202609121803102-act.html#/home\n微信扫码：",
     "https://syx6.dmsp.ccb.com/ccbact/m30106/AP010202609121803102-act.html#/home", "正例：建行活动地址"),
    ("活动地址：微信打开：https://syx6.dmsp.ccb.com/ccbact/m3878/DP21132608261428J39F-act.html?__dmsp_channel_type=m1#/\n扫码：",
     "https://syx6.dmsp.ccb.com/ccbact/m3878/DP21132608261428J39F-act.html?__dmsp_channel_type=m1#/", "正例：建行财富相伴"),
    ("活动地址：http://localhost:8080/x", "", "红例：无点号主机名不算外链入口"),
]

APP_CASES = [
    # (正文, 期望包含的子串 或 "" 表示应为空, 说明)
    ("工行APP-搜【工行消费季】点进去下拉 部分号有【升金礼上礼】领取20元微信立减金\n没有入口就工行搜索【升金礼上礼】看看能否报名",
     "工行APP-搜【工行消费季】", "正例：工行 App 路径句"),
    ("【参与方式】\n中国银行 App → 中银财富节 →「风险测评 完成有礼」→ 点「立即报名参加」→ 完成风险测评。",
     "中国银行 App → 中银财富节", "正例：中行 App 路径句"),
    ("中信银行APP-底部【会员】-顶部【活动】下拉至【理财知识赢好礼】然后抽立减金即可\n活动地址：中信银行APP",
     "中信银行APP-底部【会员】", "正例：中信 App 路径句；纯 App 名那行不算"),
    ("活动地址：中信银行APP", "", "红例：只有 App 名没有步骤不算路径"),
    ("华夏银行两次机会必中，最低两元微信立减金。", "", "红例：原帖正文只有标题句 → 无入口"),
    ("支付宝碰一碰 下载体验领无门槛红包 蚂蚁财富绑卡有30元无门槛", "", "红例：标题重复 → 无入口"),
    ("这个活动不是每个用户都有的哦\n大家可以自己看看，我就没有这个领取立减金的入口自测。", "",
     "红例：只在说没有入口，不是路径"),
    ("在掌上生活还款成功后参与抽奖，或识别海报二维码参与。", "", "红例：未写 App 关键字，由回填清单人工录入"),
]

CLEAN_CASES = [
    ("建设银行APP-搜索“缴费小美好”（12月31日截止）", "建设银行APP-搜索“缴费小美好”"),
    ("中信银行APP-首页-会员3周年（12月31日截止）", "中信银行APP-首页-会员3周年"),
    ("云闪付APP-搜索“邮储公交”（3月31日截止）", "云闪付APP-搜索“邮储公交”"),
    ("工行APP-搜【工行消费季】", "工行APP-搜【工行消费季】"),
    ("", ""),
]

PLACEHOLDER_CASES = [
    ("微信小程序（12月18日截止）", True),
    ("微信小程序", True),
    ("“平安好车主”小程序-领券中心", False),
    ("全国住房公积金小程序 / 当地公积金 App", False),
    ("", False),
]


def main():
    fails = 0
    total = 0
    for body, want, note in URL_CASES:
        total += 1
        got = ee.extract_url(body)
        ok = got == want
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + note + " | want=%s got=%s" % (want[:60], got[:60]))
    for body, want, note in APP_CASES:
        total += 1
        got = ee.extract_app_path(body)
        ok = (got == "" if want == "" else want in got)
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + note + " | want=%r got=%r" % (want, got[:60]))
    for src, want in CLEAN_CASES:
        total += 1
        got = ee.clean_entry_text(src)
        ok = got == want
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + "clean_entry_text | want=%r got=%r" % (want, got))
    for src, want in PLACEHOLDER_CASES:
        total += 1
        got = ee.is_placeholder_entry(src)
        ok = got == want
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + "is_placeholder_entry | want=%s got=%s | %r" % (want, got, src))
    print("\n%d PASS / %d FAIL" % (total - fails, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
