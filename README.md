# 零花 · 羊毛筛选台（wool-app）

「不额外花钱就能薅到的零花」筛选台：移动优先单文件 H5 + 每日增量刷新管道。内容分三类：**银行权益**（线报酷三源）、**平台任务**（各 App 签到/任务）、**政策福利**（个税/养老金/公积金/医保/国补等官方政策）。

- **线上页面**：https://workbuddy.link/p/vfhy9wnU1BrJY89oydHkbr
- **编辑链接**：https://www.workbuddy.cn/space/d/vfhy9wnU1BrJY89oydHkbr

## 功能

1. **票券票根 UI（v4，2026-12-16 上线；v15 起增加宽屏响应式，2026-12-17 发布 version 15）**：暖米纸底 `.stage`（≤480px 移动舞台）；顶部「零花 · 券包」+ 副标题「今天 N 张可薅 · 已收起 M 张过期」+ 订阅铃铛（有订阅亮红点）/ 问零花气泡按钮 + 搜索框；横向筹码（全部 / 零成本 / 待核实 / 可回收 / 7天内 / 长期，可多选组合，0 计数自动隐藏；NL 带入的今天/3天/本月/渠道以可点掉的活动筹码展示）+ 右侧排序按钮（⇅ 紧急→渠道→名称）；每张券 = 左侧票根大金额（按档位着色，金额取自 amount 或从标题提取，缺则「随机/红包|立减金」）+ 齿孔 + 右侧标题/标签/截止信息 + **仅 7 天内与已过期盖邮戳**；点券展开详情（描述、金额、门槛、入口、地区、来源·快照、编号 + 「去官方入口」= 复制入口文案并 toast / 「设为提醒」= 按该券截止日写订阅表）；已过期内容收进「过期抽屉」底部弹层（灰显、无操作按钮）；底部 4 Tab（全部 / 银行 / 平台 / 政策）切分类并重算筹码；空态带「清空筛选」；页脚保留口径/来源/免责说明与快照计数。
2. **过期项自动隐藏**：`deadline_day < 当天` 的条目默认不进列表与筹码计数，顶部抽屉行显示「过期的 N 张券已收进抽屉」，点开弹层回看。所有计数均基于可见集。
3. **临期订阅**：底部弹层保存「渠道（可多选）× 档位（可多选）× 提前天数 × 关键词」到云端订阅表；「我的订阅」实时显示每条规则的临期命中数，可一键套用（回填渠道/档位/关键词并关面板）或删除。未登录浏览时条件自动存为本地草稿（`wool_sub_draft`）；写云端（保存订阅 / 设为提醒 / 删除）走平台登录：匿名点击会由 SDK 跳转 WorkBuddy 登录页，登录后回到本页重试。
4. **问零花（自然语言）**：底部弹层，快捷问（工行 7 天内 / 政策 白嫖 / 平台任务 零成本 / 公积金 / 今天到期的）+ 手输/回车；本地解析（分类 / 渠道别名 / 主题词 / 档位 / 时间窗 / 权益关键词）直接套 Tab+筹码+渠道+关键词并回答「理解：… 命中 N 张」；政策主题（个税/公积金/医保/国补等）显示为「主题·xxx」筹码；「Agent 深挖」经 `workbench.launchWorkBuddy` 唤起 WorkBuddy Agent 查询云端库。
5. **每日自动刷新**：早班情报简报 → 解析 → 分级 → 去重 → 增量入库；页面经 `db.onUpdated` 自动重载（防抖 800ms，不重复绑定事件）。
6. **加载/错误态**：骨架屏三张票券占位 + 错误卡片带「重试」按钮；数据未到时不出空态。
7. **宽屏响应式（v15，2026-12-17）**：同一份单文件按视口分流——<768px 保持移动票券版式（480 居中单列 + 底部 Tab，行为与 v4/v13 完全一致）；≥768px 切两栏 grid：左栏常驻筛选（分类 Tab 竖排导航 + 实时计数、过期抽屉入口、筹码换行竖排、排序），右栏顶栏通栏（品牌 + 搜索 + 快捷操作同行）+ 多列票券网格（768–1279 两列起、≥1280 最多三列，票根加宽到 96px）；弹层由底部抽屉改为居中对话框（关闭态 `opacity:0` + `pointer-events:none`，修复了初版把隐藏态 transform 设成 `-46%` 导致关闭弹层仍可见的问题）。Tab 计数经 `data-count` 属性 + CSS `attr()` 呈现，移动端不显示。

## 仓库结构

| 文件 | 说明 |
| --- | --- |
| `frontend/index.html` | 前端源码（v15 宽屏响应式版，2026-12-17 发布为 version 15；移动端票券版式同 v4/v13）。单文件，无构建依赖；数据经 `window.__SMART_PAGE__.database` 实时读云端，本地无内嵌数据 |
| `apply_edit.py` | 把 `frontend/index.html` 的 style/body/script 注入平台编辑副本并保留 `data-page-node-id` 骨架标签（`prepare_page_edit` 后用） |
| `daily_refresh.py` | 每日增量刷新管道（线报酷简报 → 银行权益组入库） |
| `seed_new_categories.py` | 新分类种子入库（平台任务 app 20 条 + 政策福利 policy 16 条，2026-12-16 首批，可重复 dry-run） |
| `parse_seed.py` / `make_batches.py` / `batch_*.json` / `spec.json` | 首版种子数据从源 Markdown 结构化并批量灌入云端库的一次性工具链 |
| `activities.jsonl` | 本地活动索引（402 条 = bank 366 + app 20 + policy 16，与云端库同步的镜像，回读核验通过后才追加） |

## 云端资源（WorkBuddy 资料库 DataStore）

| 资源 | ID |
| --- | --- |
| 活动库 | `PgNNNketlexgRfDNazmTnP`（字段见 `spec.json`；2026-12-16 新增 `group` 文本列：`bank`/`app`/`policy`，缺省按 bank 处理，存量免迁移） |
| 临期订阅表 | `baV9jPtoA8iJs1zybS0hMR`（字段 sid/bank/tier/days_ahead(number)/keyword/created/active(number)） |

前端通过页面注入的 Database SDK（`window.__SMART_PAGE__.database`）经 RPC 访问；匿名可读；写操作（`addRecord`/`deleteRecord`）在匿名态下由平台 SDK 直接跳转 WorkBuddy 登录页（`redirect_uri` 登录后回到本页），并非返回 401，代码里仍保留 `.catch` 兜底。

票根金额取值 `stubOf()`（`frontend/index.html`）：先查 `STUB_OV` 覆盖字典（16 条政策 + 22 条早期 app/银行种子）→ `amount` 含数字直接用 → 常规规则从标题/描述提取「N-M元 / N元 / N积分」→ 余下显示「随机 + 红包|立减金」。与原型期 402 条票根 100% 一致。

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

workbuddy.link 外壳 → 跨域 iframe（workbuddy-space-static.codebuddy.work）→ inject.js 仅在 iframe 内生效 + 父域白名单校验 → 父壳按 database/workbench/scroll 等 kind 经 postMessage 注入 SDK。页面编辑流程：`prepare_page_edit.py` → 改 work-dir 产物（本仓库用 `python3 apply_edit.py editN`）→ `finalize_page_edit.py --check-only`（lint + SDK 边界检查）→ 去掉 `--check-only` 正式提交（注意 `--message` 必填，输出 `KS_PAGE_COMMIT`）→ `workbench_publish.py --action publish`。publishVersion 不随编辑自动前进；每次发布后静态资源换新随机路径（外壳页 `publishVersion` 同步），旧路径缓存不影响新访问。

线上验证（CDP）：`/json/new` 只建 about:blank，需自己 `Page.navigate`；必须按内容探测（如 `!!document.getElementById('chipRow')`）挑出当前版本的内嵌页 iframe，不能按 URL 串匹配（可能残留旧版 iframe）。顶层页截图：在新 page target 里先设 `Emulation.setDeviceMetricsOverride(430×932/2400, mobile)` 再等 2–3 秒截图（在已加载页上改视口或重载后截易得白屏）；iframe 自身 target 不支持 `Page.captureScreenshot`。