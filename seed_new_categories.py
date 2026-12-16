#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
seed_new_categories.py —— 新分类种子入库（平台任务 app + 政策福利 policy）

用法：
    python3 seed_new_categories.py --snapshot 2026-12-16 --dry-run
    python3 seed_new_categories.py --snapshot 2026-12-16

要点：
- 需先在云端库加 `group` 字段（bank/app/policy），已通过 add_database_field 完成；
- group 缺失的存量记录由前端默认按 bank 处理，免迁移；
- 纪律沿用 daily_refresh：CLI 输出 JSON 判定成功（退出码不可信）、回读核验后才追加本地索引。
"""
import argparse
import json
import sys
from pathlib import Path

SELF_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SELF_DIR))

from daily_refresh import (  # noqa: E402
    DATABASE_ID, JSONL, SKILL_SCRIPTS, add_records, cli, db_count, fetch_existing,
)

GROUP_APP = "app"
GROUP_POLICY = "policy"


def app(**kw):
    r = {"group": GROUP_APP, "slot": "平台任务", "src": "公开任务机制",
         "region": "全国", "freq": "每日", "grade": "A", "status": "长期有效",
         "threshold": "零门槛活动"}
    r.update(kw)
    return r


def policy(**kw):
    r = {"group": GROUP_POLICY, "slot": "政策福利", "src": "官方公告",
         "region": "全国", "freq": "未标注", "grade": "A", "tier": "sure",
         "status": "长期有效", "threshold": "零门槛（政策普惠）"}
    r.update(kw)
    return r


PROMO_NOTE = "需实际消费方可抵扣（促消费类）"

# ---------------------------------------------------------------- A. 平台任务种子
SEEDS_APP = [
    app(bank="多多视频", name="多多视频每日签到+看视频", welfare="金币", tier="pend",
        amount="约 1 元/天（浮动）",
        desc="每日签到和看视频任务得金币，金币按平台比例兑换现金或优惠券；兑换比例与提现门槛以 App 内页面实时为准，不承诺具体金额，收益微小需坚持。",
        entry="拼多多 App → 多多视频 → 任务中心"),
    app(bank="京东", name="京东看短剧赚金币", welfare="金币", tier="pend",
        amount="约 10-50 金币/天（浮动）",
        desc="京东 App 短剧频道完成观看时长任务得金币，金币可兑京豆或红包；兑换比例以活动页为准，收益微小。",
        entry="京东 App → 首页「视频」→ 短剧任务"),
    app(bank="淘宝", name="淘宝红包签到", welfare="红包", tier="sure",
        amount="0.1-2 元/个（浮动）",
        desc="每日签到领无门槛红包，淘宝购物下单时直接抵扣；0 门槛、不消费也能领，用不用自主决定。",
        entry="淘宝 App → 首页 → 红包签到"),
    app(bank="网易云音乐", name="网易云音乐云贝任务", welfare="云贝", tier="recy",
        amount="约 100-300 云贝/周（浮动）", freq="每周",
        desc="签到、听歌、分享等任务得云贝；云贝可兑换会员体验、优惠券、周边等实物权益（等价物，非现金）。",
        entry="网易云音乐 App → 我的 → 云贝中心"),
    app(bank="支付宝", name="支付宝摇一摇得红包", welfare="消费券", tier="sure",
        amount="0.5-5 元/张（浮动）",
        desc="搜索进入摇一摇，摇出红包/消费券，到店付款（含碰一碰场景）自动抵扣；0 门槛，可与他行活动叠加。",
        entry="支付宝 App → 搜索「摇一摇」"),
    app(bank="抖音", name="抖音极速版签到+看视频", welfare="金币", tier="pend",
        amount="约 1-3 元/天（浮动）",
        desc="极速版签到、看视频/推广任务得金币，现金兑换比例约 10000:1（以 App 实时为准），提现设有门槛，收益微小。",
        entry="抖音极速版 App → 来赚钱"),
    app(bank="快手", name="快手极速版签到赚金币", welfare="金币", tier="pend",
        amount="约 1-3 元/天（浮动）",
        desc="极速版签到、看视频任务得金币，兑换比例与提现门槛以 App 实时为准，收益微小。",
        entry="快手极速版 App → 任务中心"),
    app(bank="百度", name="百度 App 签到积分任务", welfare="积分", tier="pend",
        amount="积分+小额现金（浮动）", grade="B",
        desc="签到、搜索、浏览资讯任务得积分，积分兑红包/权益；金额小，适合日常顺手做。",
        entry="百度 App → 我的 → 任务中心"),
    app(bank="微博", name="微博每日签到积分", welfare="积分", tier="pend",
        amount="积分按日累积（浮动）", grade="B",
        desc="微博签到领积分，连续签到有加成，积分可兑换红包/会员/实物；规则以 App 内为准。",
        entry="微博 App → 我 → 签到"),
    app(bank="美团", name="美团外卖每日签到红包", welfare="红包", tier="pend",
        amount="2-5 元/周（浮动）", freq="每周", threshold=PROMO_NOTE,
        desc="外卖频道每日签到领红包，下单时抵扣；红包要点外卖才用得上，非零成本场景，按需领取、勿为用券强消费。",
        entry="美团 App → 外卖 → 红包/签到"),
    app(bank="饿了么", name="饿了么签到吃货豆红包", welfare="红包", tier="pend",
        amount="2-5 元/周（浮动）", freq="每周", threshold=PROMO_NOTE,
        desc="签到领吃货豆/红包，下单抵扣；同属促消费类，按需领取、勿强消费。",
        entry="饿了么 App → 我的 → 签到"),
    app(bank="高德", name="高德打车金币任务", welfare="金币", tier="pend",
        amount="1-3 元/月（浮动）", freq="每月", threshold=PROMO_NOTE, grade="B",
        desc="签到、导航、打车任务得金币，金币抵打车费；有出行需求才划算，属促消费类。",
        entry="高德地图 App → 我的 → 金币"),
    app(bank="12306", name="铁路畅行常旅客积分", welfare="积分", tier="recy",
        amount="按票款累积（刚性出行等价物）", freq="未标注",
        desc="常旅客会员购票乘车后累积积分，积分可兑换指定车票（倍率与兑换比例以会员中心公示为准）；有出行刚需时顺带累积，非额外支出。",
        entry="12306 App → 铁路畅行 → 会员中心"),
    app(bank="航司会", name="航司会员 App 签到（东航/南航等）", welfare="里程", tier="recy",
        amount="数十至数百里程/周（浮动）", freq="每周", grade="B",
        desc="东航东方万里行、南航明珠等会员 App 签到得里程/积分，累积兑机票（里程价值随航线差异大，勿为攒里程额外消费）。",
        entry="各航司 App → 会员中心"),
    app(bank="酒店会", name="酒店会员会签到（华住/锦江等）", welfare="积分", tier="recy",
        amount="积分按日累积（浮动）", grade="B",
        desc="华住会、锦江会员等 App 签到得积分，积分兑房晚/实物；有住宿刚需时顺带。",
        entry="华住 / 锦江 App → 会员中心"),
    app(bank="移动", name="移动 App 每日签到领流量", welfare="流量", tier="recy",
        amount="50-200MB/日或 1 元话费券/周（浮动）", freq="每日",
        desc="中国移动 App 每日签到、做简单任务领流量/话费券，流量与话费属刚性支出等价物；联通/电信 App 亦有同类签到，可同号多做。",
        entry="中国移动 App → 首页 → 签到/任务"),
    app(bank="数字人民币", name="数字人民币试点消费红包", welfare="红包", tier="pend",
        amount="5-50 元（试点地区，活动性）", freq="一次性", grade="B",
        desc="试点城市发放的数字人民币消费红包，到店/线上抵扣；限试点地区、限活动期、限报名资格，以当地公告为准。",
        entry="数字人民币 App → 本地服务/活动"),
    app(bank="云闪付", name="云闪付天天签到积分", welfare="积分", tier="recy",
        amount="积分按日累积（浮动）",
        desc="云闪付 App 天天签到领积分，积分兑立减金、卡券、会员等；与银行卡羊毛可叠加使用。",
        entry="云闪付 App → 首页 → 签到"),
    app(bank="京东金融", name="京东金融签到领京豆", welfare="京豆", tier="pend",
        amount="京豆按日累积（100 京豆≈1 元）", threshold=PROMO_NOTE,
        desc="京东金融 App 签到得京豆/金贴，京东购物支付时抵扣；属促消费类，按需领取。",
        entry="京东金融 App → 首页 → 签到"),
    app(bank="苏宁易购", name="苏宁易购签到云钻", welfare="云钻", tier="pend",
        amount="云钻按日累积（浮动）", grade="B", threshold=PROMO_NOTE,
        desc="苏宁易购 App 签到得云钻，云钻抵现/兑券；属促消费类，按需领取。",
        entry="苏宁易购 App → 我的 → 云钻"),
]

# ---------------------------------------------------------------- B. 政策福利种子
SEEDS_POLICY = [
    policy(bank="个税", name="个税专项附加扣除 2026 年度确认", welfare="税前扣除",
           amount="七项合计最高约 9900 元/月（大病医疗据实）", freq="每年",
           deadline="2026-12-31", deadline_day=31, status="年底截止",
           desc="12 月 31 日前须在个人所得税 App 确认 2026 年度扣除信息：3 岁以下婴幼儿照护 2000 元/月/孩、子女教育 2000 元/月/孩、赡养老人 3000 元/月（独生）、首套房贷利息 1000 元/月、住房租金分档 1500/1100/800 元、继续教育 400 元/月或职业资格 3600 元/年、大病医疗自付超 15000 元部分据实扣（上限 8 万元）。不确认次年按原标准预扣，可能多缴。",
           entry="个人所得税 App → 专项附加扣除填报", src="国家税务总局"),
    policy(bank="个人养老金", name="个人养老金 12000 元/年抵税", welfare="递延纳税",
           amount="每年最多抵扣 12000 元应纳税所得额", freq="每年",
           deadline="2026-12-31", deadline_day=31, status="年底截止",
           desc="12000 元/年限额据实扣除、投资收益暂不征税、领取时单独按 3%；当年额度须 12 月 31 日前缴存。通过银行/理财平台开立个人养老金账户，与社保养老金不冲突，可与专项附加扣除叠加少缴个税。",
           entry="银行 App / 个人养老金信息管理服务平台开户缴存",
           src="财政部 税务总局公告 2024 年第 21 号"),
    policy(bank="税优健康险", name="税优商业健康险 2400 元/年", welfare="税前扣除",
           amount="2400 元/年税前扣除", freq="每年",
           deadline="2026-12-31", deadline_day=31, status="年底截止",
           desc="带税优识别码的商业健康险按 2400 元/年限额税前扣除；12 月 31 日前投保可抵当年，保单上认准「税优识别码」。",
           entry="个人所得税 App → 商业健康险", src="国家税务总局"),
    policy(bank="个税", name="年终奖计税方式二选一", welfare="税务优化",
           amount="视收入结构省数百至数千元", freq="每年", status="汇算期适用（次年 3.1—6.30）",
           desc="全年一次性奖金可单独计税或并入综合所得，汇算清缴时两种方式选低者；高收入者单独计税常更优，需在申报时核对比较。政策延续至 2027 年底。",
           entry="个人所得税 App → 综合所得年度汇算",
           src="财政部 税务总局公告 2023 年第 25 号"),
    policy(bank="住房公积金", name="公积金提取情形扩容（9 种）", welfare="政策福利",
           amount="按账户余额与提取情形", freq="未标注",
           desc="新《住房公积金管理条例》（国务院令第 844 号，2026-09-20 施行）：提取情形由 6 种增至 9 种，新增装修自住住房、支付物业费；还贷提取由按年优化为按月；缴存记录全国互信互认；贷款审批由 15 日压至 10 日。",
           entry="各地公积金中心 App / 全国住房公积金小程序", src="国务院令第 844 号"),
    policy(bank="住房公积金", name="无房职工租房按月提取公积金", welfare="政策福利",
           amount="各地约 800—2000 元/月", freq="每月",
           desc="缴存地无房职工可按月定额提取公积金付房租，线上签约定额扣；各地额度与条件不同，以当地公积金中心为准。",
           entry="全国住房公积金小程序 / 当地公积金 App"),
    policy(bank="住房公积金", name="灵活就业人员自愿缴存公积金", welfare="政策福利",
           tier="pend", grade="B",
           amount="自愿缴存、权益累加", freq="未标注",
           desc="新条例允许灵活就业人员自愿缴存公积金，缴存记录全国互信互认、可累计算贷款资格；各地是否开放及细则以当地公积金中心为准。",
           entry="各地公积金中心"),
    policy(bank="医保", name="职工医保个账家庭共济", welfare="政策福利",
           amount="共济个账余额，看病少掏现金", freq="未标注",
           desc="职工医保个人账户余额可共济给近亲属（23 省份扩至兄弟姐妹、祖父母等），全国所有省份支持省内跨统筹区共济；家人就诊买药刷本人凭证，结算时调用共济人余额。红线：不得套现、冒名使用（骗保违法）。",
           entry="国家医保服务平台 App → 亲情账户/家庭共济", src="国家医保局"),
    policy(bank="医保", name="门诊统筹报销要点", welfare="政策福利",
           amount="起付线以上按比例报销", freq="未标注",
           desc="参保人在定点医疗机构普通门诊，起付线以上按比例报销；务必刷医保卡（码）结算才累计报销额度，自费后补报不了。",
           entry="各地医保局 / 国家医保服务平台 App"),
    policy(bank="国家补贴", name="国补家电以旧换新（6 类）", welfare="政府补贴",
           amount="售价 15%、每件≤1500 元", freq="一次性",
           deadline="2026-12-31", deadline_day=31, status="年底截止（额度有限）",
           desc="冰箱、洗衣机、电视、空调、电脑、热水器 6 类，1 级能效补贴售价 15%、每件封顶 1500 元、每类限 1 件；资金分批投放、各地额度用尽即止，以商务部门公告为准。",
           entry="各地以旧换新活动平台 / 电商 App 国补专区",
           src="发改环资〔2025〕1745 号"),
    policy(bank="国家补贴", name="国补数码购新补贴（4 类）", welfare="政府补贴",
           amount="售价 15%、每件≤500 元（单价≤6000 元）", freq="一次性",
           deadline="2026-12-31", deadline_day=31, status="年底截止（额度有限）",
           desc="手机、平板、智能手表（手环）、智能眼镜 4 类，单价≤6000 元按售价 15% 补贴、每件封顶 500 元；凭本人身份证在参与渠道购买，以当地额度公告为准。",
           entry="各地数码购新补贴平台 / 电商 App 国补专区",
           src="发改环资〔2025〕1745 号"),
    policy(bank="国家补贴", name="国补汽车报废/置换更新", welfare="政府补贴",
           amount="报废更新：新能源 12%≤2 万 / 燃油 10%≤1.5 万；置换更新：新能源 8%≤1.5 万 / 燃油 6%≤1.3 万",
           freq="一次性", deadline="2026-12-31", deadline_day=31, status="年底截止",
           desc="按 2026 年国补标准执行；报废/置换须符合旧车持有条件与新车准入车型，以各地实施细则为准，额度有限先办先得。",
           entry="各地汽车以旧换新补贴申报平台", src="发改环资〔2025〕1745 号"),
    policy(bank="生育保险", name="生育津贴申领", welfare="保险待遇",
           amount="= 单位上年度职工月均工资 ÷ 30 × 产假天数", freq="未标注",
           desc="单位缴纳生育保险的女职工可申领生育津贴，多数地区支持国家医保服务平台 App 线上申领；各地产假天数与材料要求有差异，以当地医保部门为准。",
           entry="国家医保服务平台 App → 生育保险", src="国家医保局"),
    policy(bank="失业保险", name="失业金线上申领", welfare="保险待遇",
           amount="各地最低工资的 80%—90%（按月）", freq="每月",
           desc="缴费满 1 年、非因本人意愿中断就业、已办理失业登记，可申领失业保险金，最长 24 个月，领取期间医保由失业保险基金缴纳；各地标准不同，以当地人社为准。",
           entry="电子社保卡 / 各地人社 App"),
    policy(bank="个税", name="个税年度汇算（补退核对）", welfare="税务优化",
           amount="多缴退、少缴补（视申报质量）", freq="每年",
           status="次年 3.1—6.30 汇算期",
           desc="次年 3 月 1 日—6 月 30 日办理综合所得年度汇算：核对预扣预缴与专项附加扣除、年终奖计税二选一、大病医疗据实归集；发现漏报扣除项可退税。",
           entry="个人所得税 App → 综合所得年度汇算", src="国家税务总局"),
    policy(bank="民政福利", name="高龄津贴（各地）", welfare="政策福利",
           tier="pend", grade="B",
           amount="各地 50—500 元/月（浮动）", freq="每月",
           desc="多数地区对 80 岁及以上老年人发放高龄津贴，标准与起始年龄线各地不一，向户籍地街道办/社区申领；细则以当地民政部门为准。",
           entry="街道办 / 社区居委会"),
]

ALL_SEEDS = SEEDS_APP + SEEDS_POLICY


def dedupe_key(rec):
    return (rec["group"], rec["bank"], rec["name"])


def is_dup(a, b):
    """同 bank + 名称 token 重叠即判重（新种子均为新渠道，正常不该命中存量）。"""
    if a["bank"] != b["bank"]:
        return False
    ta, tb = set(a["name"]), set(b["name"])
    inter, union = len(ta & tb), len(ta | tb)
    return union > 0 and (inter / union >= 0.5 or a["name"] == b["name"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default="2026-12-16")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    existing = fetch_existing()
    print(f"云端存量: {len(existing)} 条")
    local = [json.loads(l) for l in open(JSONL, encoding="utf-8")] if JSONL.exists() else []
    max_id = max([int(r["id"][1:]) for r in local if r.get("id", "").startswith("a")] or [0])
    if existing:
        max_id = max(max_id, max([int(r["id"][1:]) for r in existing if r.get("id", "").startswith("a")]))

    new_recs, dup = [], 0
    for s in ALL_SEEDS:
        rec = dict(s)
        rec["snapshot"] = args.snapshot
        hit = next((e for e in existing if is_dup(rec, e)), None) or \
              next((n for n in new_recs if is_dup(rec, n)), None)
        if hit is not None:
            dup += 1
            print(f"  = [重复] {rec['name'][:40]} -> 命中「{hit['name'][:40]}」")
            continue
        new_recs.append(rec)

    for i, rec in enumerate(new_recs):
        rec["id"] = f"a{max_id + 1 + i:04d}"

    n_app = sum(1 for r in new_recs if r["group"] == GROUP_APP)
    n_pol = sum(1 for r in new_recs if r["group"] == GROUP_POLICY)
    print(f"种子候选: {len(ALL_SEEDS)} | 重复: {dup} | 待新增: {len(new_recs)}（app {n_app} / policy {n_pol}）")
    for r in new_recs:
        print(f"  + [{r['group']}/{r['tier']}] {r['bank']} | {r['name'][:36]} | {r['amount'][:30]}")

    if args.dry_run or not new_recs:
        if new_recs:
            print("DRY_RUN：未写入。")
        return 0

    same_snap_before = sum(1 for e in existing if e.get("snapshot") == args.snapshot)
    before = db_count()
    ok, errors = add_records(new_recs)
    snap_filter = {"property": {"property": "snapshot", "text": {"equals": args.snapshot}}}
    after_snap = db_count(snap_filter)
    total_after = db_count()
    print(f"入库: {ok}/{len(new_recs)} | 云端快照[{args.snapshot}]记录数: {after_snap}（写前 {same_snap_before}）| 库总量: {total_after}（写前 {before}）")
    if errors:
        for e in errors:
            print("ERROR:", e)
    if after_snap == same_snap_before + len(new_recs):
        with open(JSONL, "a", encoding="utf-8") as f:
            for r in new_recs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"本地索引已追加（activities.jsonl 现有 {len(local) + len(new_recs)} 条）")

        # 回读抽查 3 条新记录的 group 字段，确认属性真实落库
        import subprocess
        for rec in new_recs[:3]:
            flt = json.dumps({"property": {"property": "id", "text": {"equals": rec["id"]}}})
            r = subprocess.run(["python3", str(SKILL_SCRIPTS / "database" / "query_database_record.py"),
                                "--database-id", DATABASE_ID, "--filter", flt, "--page-size", "5"],
                               capture_output=True, text=True)
            try:
                data = json.loads((r.stdout or "").strip().splitlines()[-1])
                hit = (data.get("results") or [None])[0]
                if hit:
                    print(f"  抽查 {rec['id']} -> 云端记录读到 group={hit.get('group')!r} bank={hit.get('bank')!r}")
                else:
                    print(f"  抽查 {rec['id']} 未在云端命中")
            except Exception as ex:
                print(f"  抽查 {rec['id']} 解析失败: {ex}")
        return 0
    print("VERIFY_FAIL：云端条数与预期不符，未追加本地索引。")
    return 1


if __name__ == "__main__":
    sys.exit(main())