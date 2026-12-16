# 零花 · 羊毛筛选台（wool-app）

「不额外花钱就能拿的银行权益」筛选台：移动优先单文件 H5 + 每日增量刷新管道。

- **线上页面**：https://workbuddy.link/p/vfhy9wnU1BrJY89oydHkbr
- **编辑链接**：https://www.workbuddy.cn/space/d/vfhy9wnU1BrJY89oydHkbr

## 功能

1. **筛选台**：按截止窗口（当日 / 3 天 / 7 天 / 12 月内，全部按打开当天动态计算）、档位、银行、权益类型、频次组合过滤；方案包一键套用（纯白嫖 / 话费党 / 早八人 / 临期抢救）；关键字搜索与三种排序。
2. **临期订阅**：保存「银行 × 档位 × 提前天数 × 关键词」规则到云端订阅表，实时显示每条订阅的临期命中数，可一键套用筛选；匿名打开先存浏览器本地草稿（`wool_sub_draft`），登录后可保存到云端。
3. **问零花（自然语言）**：本地语义解析（银行别名 / 档位词 / 时间窗 / 权益关键词）直接套筛选；「Agent 深挖」经 `workbench.launchWorkBuddy` 唤起 WorkBuddy Agent 查询云端库。
4. **每日自动刷新**：早班情报简报 → 解析 → 分级 → 去重 → 增量入库；页面经 `db.onUpdated` 自动重载。

## 仓库结构

| 文件 | 说明 |
| --- | --- |
| `frontend/index.html` | 前端源码（当前发布版本 v7）。单文件，无构建依赖 |
| `daily_refresh.py` | 每日增量刷新管道（本仓库核心脚本） |
| `parse_seed.py` / `make_batches.py` / `batch_*.json` / `spec.json` | 首版种子数据从源 Markdown 结构化并批量灌入云端库的一次性工具链 |
| `activities.jsonl` | 本地活动索引（366 条，与云端库同步的镜像，回读核验通过后才追加） |

## 云端资源（WorkBuddy 资料库 DataStore）

| 资源 | ID |
| --- | --- |
| 活动库 | `PgNNNketlexgRfDNazmTnP` |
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