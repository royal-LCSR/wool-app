# 零花 · 羊毛筛选台（wool-app）

「不额外花钱就能薅到的零花」筛选台：移动优先单文件 H5 + 每日增量刷新管道。内容分三类：**银行权益**（线报酷三源）、**平台任务**（各 App 签到/任务）、**政策福利**（个税/养老金/公积金/医保/国补等官方政策）。

- **线上页面**：https://workbuddy.link/p/vfhy9wnU1BrJY89oydHkbr
- **编辑链接**：https://www.workbuddy.cn/space/d/vfhy9wnU1BrJY89oydHkbr

## 功能

1. **筛选台（v3 红金主题 UI）**：顶栏 + 渐变 Hero（今日截止 / 7 天内 / 平台任务 / 政策福利 四个概览数）→ **分类导航**（全部 / 银行权益 / 平台任务 / 政策福利，带计数，切换时渠道 chips 随之重建）→ 截止窗口（当日 / 3 天 / 7 天 / 12 月内，按打开当天动态计算）/ 档位 / 渠道 / 权益类型 / 频次组合过滤；方案包一键套用（纯白嫖 / 话费党 / 早八人 / 临期抢救）；关键字搜索与三种排序。卡片带档位色条、分组图标（内联 SVG）、倒计时徽标、金额高亮。
2. **过期项自动隐藏**：`deadline_day < 当天` 的条目默认不进列表与统计，顶部提示条显示「已自动隐藏 N 条已截止条目」，可点「显示」灰显回看（排在列表末尾）。所有计数（Hero / 统计栏 / 分类计数 / 命中数）均基于可见集。
3. **临期订阅**：保存「渠道 × 档位 × 提前天数 × 关键词」规则到云端订阅表，实时显示每条订阅的临期命中数，可一键套用筛选；匿名打开先存浏览器本地草稿（`wool_sub_draft`），登录后可保存到云端。
4. **问零花（自然语言）**：本地语义解析（分类词 / 渠道别名 / 档位词 / 时间窗 / 权益关键词）直接套筛选；「Agent 深挖」经 `workbench.launchWorkBuddy` 唤起 WorkBuddy Agent 查询云端库。
5. **每日自动刷新**：早班情报简报 → 解析 → 分级 → 去重 → 增量入库；页面经 `db.onUpdated` 自动重载。

## 仓库结构

| 文件 | 说明 |
| --- | --- |
| `frontend/index.html` | 前端源码（当前发布版本 v9）。单文件，无构建依赖 |
| `daily_refresh.py` | 每日增量刷新管道（线报酷简报 → 银行权益组入库） |
| `seed_new_categories.py` | 新分类种子入库（平台任务 app 20 条 + 政策福利 policy 16 条，2026-12-16 首批，可重复 dry-run） |
| `parse_seed.py` / `make_batches.py` / `batch_*.json` / `spec.json` | 首版种子数据从源 Markdown 结构化并批量灌入云端库的一次性工具链 |
| `activities.jsonl` | 本地活动索引（402 条 = bank 366 + app 20 + policy 16，与云端库同步的镜像，回读核验通过后才追加） |

## 云端资源（WorkBuddy 资料库 DataStore）

| 资源 | ID |
| --- | --- |
| 活动库 | `PgNNNketlexgRfDNazmTnP`（字段见 `spec.json`；2026-12-16 新增 `group` 文本列：`bank`/`app`/`policy`，缺省按 bank 处理，存量免迁移） |
| 临期订阅表 | `baV9jPtoA8iJs1zybS0hMR`（字段 sid/bank/tier/days_ahead(number)/keyword/created/active(number)） |

前端通过页面注入的 Database SDK（`window.__SMART_PAGE__.database`）经 RPC 访问；匿名可读，写操作需登录态。

## daily_refresh.py

```bash
python3 daily_refresh.py --date 2026-12-16 --dry-run   # 干跑审计
python3 daily_refresh.py --date 2026-12-16             # 正式入库
```

路径默认指向本机现行部署，可用环境变量覆盖：

| 变量 | 默认 | 含义 |
| --- | --- | --- |
| `WOOL_APP_BASE` | 本仓库目录 | `activities.jsonl` 所在处 |
| `WOOL_BRIEF_DIR` | `/Users/lr/project9` | 情报简报目录（`零花-每日情报合并简报-<date>.md`，回退 `零花-情报简报-<date>.md`） |
| `WOOL_SKILL_SCRIPTS` | 自动发现的 workbuddy-html skill scripts 目录 | database CLI 所在处 |

**入库纪律**：底层 database CLI 的 `error_exit` 退出码为 0 不可信，必须解析输出的 JSON 判定；且只有回读核验「当日快照计数 == 预期新增数」通过后才追加本地索引。任一环节失败保留现场、不重试超过一次。

## seed_new_categories.py（新分类种子）

```bash
python3 seed_new_categories.py --snapshot 2026-12-16 --dry-run   # 干跑看候选与重复
python3 seed_new_categories.py --snapshot 2026-12-16             # 去重 → 入库 → 回读核验 → 追加 jsonl
```

- 种子来源：`零花-内容扩展清单-v1.md`（项目根目录，含八大分类规划、P0/P1/P2 分期与红线）；
- 政策类数字均标注官方出处（财政部/税务总局公告、国务院令第 844 号、发改环资〔2025〕1745 号、国家医保局等），不确定的收益一律 `pend`，促消费类（外卖/打车券）在 `threshold` 显式标注；
- 新分类不参与 `daily_refresh.py`（那条管道只写线报酷的 bank 组），需人工维护或后续扩源时增量追加。

## 分级口径（v4）

唯一排序键是「拿到这张券你自己要掏多少钱」：

- `sure` 确认零成本现金（精确白名单门槛：立减金 / 红包 / 支付券 / 还款金 / 刷卡金等）
- `recy` 可回收等价物（话费、流量、乘车券、油卡、电商券、E 卡、积分兑）
- `pend` 待核实（线报未写门槛）
- `exclude` 促消费、非现金、非银/证/运营商/支付平台主体

去重：同 bank 且（token 重叠 ≥2 且 Jaccard ≥0.34，或 Jaccard ≥0.6，或金额 + 权益类相同）+ 批内去重。

## 每日自动化（WorkBuddy automation，非本仓库运行）

| 任务 | 时间 | 动作 |
| --- | --- | --- |
| 零花羊毛库每日增量刷新 | 09:50 | 早班简报（09:35）后跑 `daily_refresh.py`，干跑 → 正式 → 回读核验 |
| 零花临期订阅每日评估 | 10:05 | 订阅表 × 活动库实时匹配 `[今天, 今天+days_ahead]`，有命中发邮件（Agent Mail 未开通时降级落盘 `零花-临期提醒-<date>.md`） |

## 已知局限

- 银行归属与地区为关键词推断，与原帖语境可能有出入；
- `pend` 档部分条目因源清单单银行展示截断而不存在完整信息；
- 数据为公开线报的二次汇总快照，银行活动以官方页面为准；本工具不代扣费、不碰账号凭证。

## 发布链路（备忘）

workbuddy.link 外壳 → 跨域 iframe（workbuddy-space-static.codebuddy.work）→ inject.js 仅在 iframe 内生效 + 父域白名单校验 → 父壳按 database/workbench/scroll 等 kind 经 postMessage 注入 SDK。页面编辑流程：`prepare_page_edit.py` → 改 work-dir 产物 → `finalize_page_edit.py`（lint + SDK 边界检查）提交 → `workbench_publish.py` 重新发布（publishVersion 不随编辑自动前进）。