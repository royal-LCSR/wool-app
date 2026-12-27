# 零花 · 羊毛筛选台（wool-app）

「不额外花钱就能薅到的零花」筛选台：移动优先单文件 H5 + 每日增量刷新管道。内容分三类：**银行权益**（线报酷三源）、**平台任务**（各 App 签到/任务）、**政策福利**（个税/养老金/公积金/医保/国补等官方政策）。

- **线上页面**：https://workbuddy.link/p/vfhy9wnU1BrJY89oydHkbr
- **编辑链接**：https://www.workbuddy.cn/space/d/vfhy9wnU1BrJY89oydHkbr

## 功能

1. **多源线报独立 tab（v16.5，2026-12-23 发布）**：顶部新增「羊毛精选 | 多源线报」大按钮 tab 栏（多源按钮带高价值计数徽标）。多源视图数据来自独立云端库 `UakUgbH9H907MFNgiPfEhS`（13 源 76 页 2415 条 → 同题跨源去重 1880 簇，F 通道 9 直爬源全量分页 + CDP 真实浏览器渲染 4 源，管线在 `/.零花-情报.ref/`），与主库是两条独立管线，同题活动可能两边都出现。视图含：口径说明 + 快照 → 4 格统计（去重簇 / 高价值≥8 / 关注 4–7 / 多源互证）→ 档位段（高价值+关注 / 仅高价值 / 全部）→ 搜索 → 卡片列表（标题 + 黑底评分徽标 `[9]` + 档位徽标（高价值/关注/长尾）+「N 源互证」徽标（title 显示来源清单）+ 来源 meta + 看原帖 ghost 链接）→「显示更多」（首屏 300，每次 +400，数据已全量在内存仅分批渲染 DOM）→ 多源口径与诚实边界页脚（线报屋仅首屏、小刀仅 2 类、xb8a 门户壳暂缓）。懒加载：首次切 tab 才请求（`loadMulti` 分页 200 × guard 15）。本次修复三缺陷：①「显示更多」按钮显隐逻辑写反（`hidden = rows.length > limit` 应为 `<=`），线上 1880 条时按钮永远藏起；② `#mtLoading` 初始缺 `hidden`；③ SDK 把查询失败包在 resolve 里（`{code,msg}` 非 reject），`r.results || []` 把失败静默吞成 0 条 → 改为 `!r.results` 显式报错（详情 `console.warn`）。**平台机制**：页面查询云端库要求「页面-库关联」，缺失时 query resolve `{code:12607,"page not linked to database"}`——用 `page_database_relation.py --action link --page-id <id> --database-id <库id> --database-extra '{"title":"…","sourceName":"csv",…}'` 建立关联（`--database-source-type datastore` 会 11607 invalid params，datastore 不被该 API 支持；缺省 csv + extra 即可）；本次多源库 UakUg 与订阅库 baV9j 均补 link（订阅库此前线上一直 12607 静默失效，`loadSubs` 的 catch 吞错掩盖）。静态检查约束：DSDK010 禁止访问 query 结果的 `.code/.msg`；DSDK015 禁止 `results.slice(0,N)` 显式截断（分批渲染改用 for 循环 + 注释说明）；DSDK011 禁止给非主库元素写 `data-sp-database-id` 属性。**v16.6 增补（2026-12-26 发布，version 29）**：多源卡片新增「已在主库」绿色徽标（`in_main=1`，该题 14 天内已在线报酷 A/B 通道报过同题，simhash+Jaccard 双条件口径）与互证徽标去同族票数（`n_votes<n_src` 时显示「N 源互证（去同族 M 票）」）；快照行追加「· 已在主库 X 条」；页脚补徽标口径；`loadMulti` fields 增加 `n_votes,in_main`；多源库新增两列 `in_main`(number)/`n_votes`(number) 并回填（存量 in_main 命中 46 条、n_votes 2578 条）。**v16.7 修复（2026-12-26 发布，version 31）**：`loadMulti` 分页上限 `guard > 15`→`guard > 60`（15×200=3000 条封顶；库增长至 3483 条后按 id 升序加载被截断，最新快照加载不到）。验证：本地 mock 20 PASS（新增 3 徽标断言）→ 线上回归 17 PASS（total=库总数 3483 动态断言、高价值档命中数=mt-high 65、高价值档「已在主库」徽标 18 个、快照行含「已在主库 71 条」）。 **v16.8 增补（2026-12-27 发布，version 33）**：**今日可领聚合区**（tabs 下方跨 tab 常驻面板：主库确认层按『可信度(sure>recy>pend)×grade×截止近×金额』Top 8 + 多源线索层 `in_main=0 && invalid≠1` 的 high/mid 按评分 Top 3；主库卡入口点击同卡片逻辑、多源看原帖；多源预加载首屏后台并行）+ **多源卡片失效共识标红**（多源库新增 `invalid`(number, 1=已失效) / `consensus`(text, `result|alive|dead`) 列，`status_summary` 12-26 匹配 506 条、9 条有票、1 条已失效：羊毛收入帖 dead11）+ **反馈按钮**（主库卡每卡两个按钮『我领到了/入口失效』：localStorage 先记 + `db.addRecord` 写云端新库 `IVYyQAsREvQmWuTCOeyvnm`（未登录 catch 忽略，本地已记）；该库已 `page_database_relation link` 到页面）。**daily_refresh 健壮性修复**：单通道简报圆点条目解析（`- **[9] 标题**`）、无合并简报时回退 3 通道简报合并解析、12-25 补入 19 条 + 12-23 补入 8 条（主库 461→488）；回读核验改『增量差』防同日分次补跑误判。**消费侧金标**：`零花-金标-30-2026-12-27.md/json`（high9+mid11+low10）+ `gold_eval.py`（填 gold_label 后出 precision/阈值建议）。**可达性探针**：新增每周日 11:00 automation（entry_probe.py）。 **v16.9 增补（2026-12-27 发布，version 35）**：今日可领 todayScore 增权益类型权重 welfareWeight——立减金 1.0 > 话费 0.95 > 红包 0.9 > 返现/现金 0.85 > 支付/还款券 0.8 > 积分/金币/E卡/油卡 0.55 > **刷卡金 0.25** > 政策/税优/补贴 0.15（未分类 0.5）；权重顺序=用户定的前排优先级，刷卡金/个税等大金额项不再霸榜（线上验证：Top8=红包/支付券/话费/立减金，刷卡金 666 元盲盒落至第 135 位）。 **v16.10 / S0–S3（2026-12-27 发布，version 37）**：S0 供给 SLA——早班由「模型写合并简报」改为确定性链路 `run_daily_pipeline.py` + `merge_briefs.py`，运行日志 `零花-管线运行日志.jsonl`；12-27 实跑 8/8 OK，主库 488→499（当日新增 11 条、snapshot 12-27）。周日深页 41 页超时曾致宿主执行令牌过期并中断日志写入，已加日志容错、深页拆出（默认日常模式 16~19 页，--deep 单独跑）。S1 入口可执行性——`entry_coverage.py` 把「探针 99.7%」与「入口覆盖率」拆开（Top30 活动 URL 0 / 原帖链接 6 / App 路径 17 / 空 7；可执行率 56.7%）；`entry_backfill_top30.py` 仅回填有据可查的 2 条（a0090/a0491），源头无入口的 5 条不编造；前端空入口显性标「入口未标注」、「复制入口」改「复制路径」。S2 飞轮——`invalid_consensus.py --days 7` 从 MCP 3/7 天热榜抓有票共识并滚存 7 天，与多源簇同题/URL id 匹配回写（invalid=1: 1→3，consensus: 9→12，已挂 10:20 自动化）；`零花-金标-12-2026-12-27.json/.md`（F high 9 + MCP 独有 3，标注后跑 `gold_eval.py`）；多源线索层按 `0.82^age` 时间衰减并标「N 天前·已降权」；反馈新增本机 CSV 导出（`#fbExport`，`wool_feedback_meta_v1` 记录时间/标题，云端写入仍需登录态）。S3 语义——明确「主库=确认层 / 多源=线索层」，更新 `todayHint`、线索子块与 `.mt-desc`。线上回归 23 PASS / 0 FAIL。
2. **第一版形态（v16，2026-12-17 发布 version 19；v16.2 发布 version 21；v16.3 发布 version 23）**：恢复 v7 的「筛选规则 + 搜索 + 帖子卡片」版式，白卡片浅灰底、`.wrap` 860px 居中单列，移动端与 Web 端统一。结构自上而下：品牌栏 + 数据快照日期/总条数 → 过期提示（「今日在架 N 条 · 已自动收起 M 条过期（按打开当天计算）」）→ 5 格统计条（总条目 / 确认零成本 / 待核实 / 可回收 / 今日截止）→ 方案包（一键套用规则组合：纯白嫖 / 话费党 / 早八人 / 临期抢救 / 重置全部）→ 截止窗口（全部 / 当日截止 / 3天内 / 7天内 / 12月内 / 未标注）→ 分类（银行权益 / 平台任务 / 政策福利，可多选）→ 档位（确认零成本 / 待核实 / 可回收等价物）→ 银行·渠道 chips（按 `BANK_ORDER` + 出现频次排序）→ 权益类型 chips → 频次（每日 / 每周 / 每月 / 每年 / 一次性 / 未标注）→ 临期订阅面板 → 问零花面板 → 搜索框 + 排序下拉 + 「命中 N / M 条」计数 → 帖子卡片列表（标题 + 档位徽标 + 今日截止红标 + 标签 + 描述 + **入口行**）→ 口径页脚。入口行为醒目操作区：有入口时显示红色实底按钮「复制入口 ↗」（点击复制入口文案并 toast「入口已复制，去对应 App 粘贴打开」；`navigator.clipboard` 不可用时回退 `execCommand('copy')`）或「打开入口 ↗」（entry 含 http 链接时为 `target=_blank rel=noopener` 外链）+ 灰色入口全文；无入口时显示弱化提示「ⓘ 入口未标注 · 玩法见来源描述，以官方渠道为准」，不再留白。v16.3 起：entry 外链若指向线报来源页（`xianbao.fun / ym2.cc / playai.ren`）说明原帖没给入口，渲染为白底描边的「看原帖 ↗」并附「原帖未附活动入口，可打开原帖看评论区补充」，不再冒充「打开入口」。v4–v15 的票券 UI 已替换下线（历史见 git 与 memory）。
2. **过期项自动收起**：`deadline_day` 有值且 `< 当天（TODAY）` 的条目默认不进列表与统计，顶部 `#expHint` 显示「已自动收起 M 条过期」；统计条、分类计数与 `#count` 分母全部基于在架集（`visible()`）。
3. **临期订阅**：面板保存「渠道（可多选）× 档位（可多选）× 提前天数 × 关键词」到云端订阅表；「我的订阅」实时显示每条规则的临期命中数，可一键套用（回填渠道/档位/关键词）或删除。未登录浏览时条件自动存为本地草稿（`wool_sub_draft`）；写云端（保存订阅 / 删除）走平台登录：匿名点击会由 SDK 跳转 WorkBuddy 登录页，登录后回到本页重试。
4. **问零花（自然语言）**：输入框 + 快捷提问；本地解析（分类 / 渠道别名 / 政策主题词 / 档位 / 时间窗 / 权益关键词）直接套用筛选并回答「理解：… 命中 N 条」（如「工行 7 天内」「政策 白嫖」「公积金」）；「Agent 深挖」经 `workbench.launchWorkBuddy` 唤起 WorkBuddy Agent 查询云端库。
5. **每日自动刷新**：早班情报简报 → 解析 → 分级 → 去重 → 增量入库；页面经 `db.onUpdated` 自动重载（防抖 800ms，不重复绑定事件）。
6. **加载/错误态**：骨架屏三张票券占位 + 错误卡片带「重试」按钮；数据未到时不出空态。
7. **v16 对第一版（v7）的数据兼容最小适配（2026-12-17）**：① 新增「分类」chips 读取 `group` 字段（bank / app / policy，缺省归 bank）；② 频次词表补 `每年`（31 条种子里的年度权益不再漏筛）；③ 过期自动收起 `isExp()/visible()` 以打开当天 `TODAY` 计算；④ 问零花增加分类词与政策主题别名（「政策 白嫖」「公积金」可解析，回答含「分类=政策福利」）；⑤ 方案包 / 重置会同时清空分类选择；⑥ 长 URL 描述断行修复：`.card` 加 `min-width:0; overflow-wrap:anywhere`，`.desc / .name` 允许任意断行，修复含长链接的线报在 430px 移动端把页面撑宽 38px 的横向溢出。⑦（v16.2）入口显眼化：旧版 12px 灰字 `.entry` 改为红色按钮行（复制/打开）+ 空入口弱化提示 + 全局 toast；⑧（v16.2）`daily_refresh.py` 截止日修复：`parse_deadline()` 只认显式「截止/到期/截至/结束/至 + 日期」，解析前剥离带时间的来源时间戳（如「赚客吧 | 2026-12-17 08:36」），修复散帖把发帖时间误当截止日的问题（12-17 批次 a0417/a0418/a0419/a0420/a0421/a0422 六条，云端与本地 jsonl 已同步改回「未标注」/0，活集 413→418）；⑨（v16.2）a0420「工行30立减金」数据诚实标注：desc 改为「仅赚客吧线报标题（2026-12-17 08:36），原帖未附领取路径与门槛，入口待核实，以工行官方渠道为准」，threshold 改「入口未标注(待核实)」（未核实到原帖，不编造入口）。⑩（v16.3）入口回填与清洗（2026-12-17，54 条云端更新、回读 0 差异）：15 条 URL 型条目的 entry 原本是线报酷/省省吧来源页；经真实浏览器 CDP 抓详情页正文后，13 条换成正文里的真实入口（5 条活动链接：a0404/a0405 光大 eoap、a0408 光大 detail、a0409/a0413 建行 syx6；8 条 App 路径：a0403/a0406/a0407/a0410/a0411/a0414/a0366/a0423），a0412/a0415 原帖正文只有标题无入口 → 保留原帖链接并标「看原帖」；19 条占位入口「微信小程序（X月X日截止）」（盘点表入口列原文即无小程序名）清空为未标注并在 desc 注明渠道；20 条带「（X月X日截止）」后缀的入口文本去掉截止后缀（截止日已在 deadline 字段）；a0047 只剩「交通银行」的入口清空。`daily_refresh.build_record` 接入 `entry_extract.clean_entry_text` / `is_placeholder_entry`，后续入库自动清洗。历史：v15 宽屏票券版（version 15）已被 v16 取代。

## 仓库结构

| 文件 | 说明 |
| --- | --- |
| `frontend/index.html` | 前端源码（v16 第一版形态恢复版，2026-12-17 发布为 version 23：筛选规则 + 搜索 + 帖子卡片 + 入口按钮行 + 看原帖幽灵按钮，移动端与 Web 统一）。单文件，无构建依赖；数据经 `window.__SMART_PAGE__.database` 实时读云端，本地无内嵌数据 |
| `test_parse_deadline.py` | `daily_refresh.parse_deadline` 红例测试（12/12：来源时间戳不是截止日；显式截止/到期/至 才认） |
| `entry_extract.py` | 详情页正文入口抽取：`extract_url`（活动链接优先、排除原帖/聚合/站内链接与缺主机名 URL）、`extract_app_path`（App 路径句）、`clean_entry_text`（去「（X月X日截止）」后缀）、`is_placeholder_entry`（「微信小程序」占位） |
| `test_entry_extract.py` | `entry_extract` 用例（30/30：12 条实抓正文正例 + 原帖链接/占位/纯标题红例） |
| `entry_backfill_1217.json` | 12-17 入口回填清单：每条含 `src`（来源页）与 `basis`（原帖原文摘录，entry 须能在 basis 找到依据） |
| `backfill_entries.py` | 入口回填/清洗执行器：读清单 + 自动清洗 → 写 `activities.jsonl` → 云端 batch update → 回读核验（`--dry-run` 只预演） |
| `apply_edit.py` | 把 `frontend/index.html` 的 style/body/script 注入平台编辑副本并保留 `data-page-node-id` 骨架标签（`prepare_page_edit` 后用） |
| `daily_refresh.py` | 每日增量刷新管道（线报酷简报 → 银行权益组入库） |
| `seed_new_categories.py` | 新分类种子入库（平台任务 app 20 条 + 政策福利 policy 16 条，2026-12-16 首批，可重复 dry-run） |
| `parse_seed.py` / `make_batches.py` / `batch_*.json` / `spec.json` | 首版种子数据从源 Markdown 结构化并批量灌入云端库的一次性工具链 |
| `activities.jsonl` | 本地活动索引（2026-12-17：423 条 = 今日在架 418 + 过期 5；含银行权益 / 平台任务 / 政策福利三组，与云端库同步的镜像，回读核验通过后才追加） |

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
| 零花情报确定性日更（早班） | 09:35 | `run_daily_pipeline.py`：A/B/C/E 四通道脚本采集 → `merge_briefs.py` 确定性合并 → `daily_refresh.py` 干跑/正式入库 → `pipeline_health.py` + `entry_coverage.py` → `build_cloud_app.py` 重建云端同源静态快照（发布仍需确认）；逐行记 `零花-管线运行日志.jsonl` |
| 零花羊毛库每日增量刷新（兜底） | 09:50 | 核验早班 `daily_refresh_add`，失败时补跑 `run_daily_pipeline.py --skip-collect --health` |
| 零花临期订阅每日评估 | 10:05 | 云数据库 `public.subscriptions`（`activity_id` JSON 存 bank/tier/keyword）× 活动库实时匹配 `[今天, 今天+days_ahead]`，有命中发邮件（Agent Mail 未开通时降级落盘 `零花-临期提醒-<date>.md`） |
| 零花多源线报每日刷新 | 10:20 | CDP 采集 → `multi_collect.py` → `publish_multi_to_db.py` → `invalid_consensus.py --days 7`（失效共识扩窗回写） |
| 零花入口可达性探针 | 每周日 11:00 | `entry_probe.py`（已附 URL 的可达率，与入口覆盖率分开报告） |

## 已知局限

- 银行归属与地区为关键词推断，与原帖语境可能有出入；
- `pend` 档部分条目因源清单单银行展示截断而不存在完整信息；
- 数据为公开线报的二次汇总快照，银行活动以官方页面为准；本工具不代扣费、不碰账号凭证。

## 发布链路（备忘）

workbuddy.link 外壳 → 跨域 iframe（workbuddy-space-static.codebuddy.work）→ inject.js 仅在 iframe 内生效 + 父域白名单校验 → 父壳按 database/workbench/scroll 等 kind 经 postMessage 注入 SDK。页面编辑流程：`prepare_page_edit.py` → 改 work-dir 产物（本仓库用 `python3 apply_edit.py editN`）→ `finalize_page_edit.py --check-only`（lint + SDK 边界检查）→ 去掉 `--check-only` 正式提交（注意 `--message` 必填，输出 `KS_PAGE_COMMIT`）→ `workbench_publish.py --action publish`。publishVersion 不随编辑自动前进；每次发布后静态资源换新随机路径（外壳页 `publishVersion` 同步），旧路径缓存不影响新访问。

线上验证（CDP）：`/json/new` 只建 about:blank，需自己 `Page.navigate`；必须按内容探测（如 `!!document.getElementById('chipRow')`）挑出当前版本的内嵌页 iframe，不能按 URL 串匹配（可能残留旧版 iframe）。顶层页截图：在新 page target 里先设 `Emulation.setDeviceMetricsOverride(430×932/2400, mobile)` 再等 2–3 秒截图（在已加载页上改视口或重载后截易得白屏）；iframe 自身 target 不支持 `Page.captureScreenshot`。自 2026-12-17 起内嵌页是跨域 OOPIF：`/json/list` 中 `type=="iframe"` 且 `parentId==页面 target id` 的条目即它，直接连它的 `webSocketDebuggerUrl` 做 `Runtime.evaluate`（滚动、断言都在 iframe target 内执行），截图仍在顶层 page target；线上回归脚本见 `/tmp/wool_v16_online_test.py`（只读）。
## 云端鉴权统一应用（v17，WorkBuddy Cloud Service）

- 应用：`wbapp_QwHfYW4HDmR0panbAf04TH`（「零花」），保留域名 `https://linghua-yangmao.app.workbuddy.host`；Auth / Database 共用同一 SDK 客户端与 Origin（服务端强制 publishableKey ↔ Origin 精确匹配）。
- 架构约束（实测）：原 Pages 页 `workbuddy-space-static.codebuddy.work` 的 CSP `frame-ancestors` 仅允许 `workbuddy.link / workbuddy.cn / tencent.com / qq.com / woa.com`，**不允许**嵌入云服务域名；Pages iframe 内也只注入 `database`，无 auth。因此改为把前端同源迁移到云服务域名，目录数据以同源静态 JSON 提供，用户态数据走云数据库，避免重复迁移近 4000 条目录记录。
- 构建：`python3 build_cloud_app.py` → 从平台主库 / 多源库导出 `data/activities.json`（499）与 `data/multi_clusters.json`（3483），以 `frontend/index.html` 为唯一前端真源，注入 CDN SDK、鉴权栏与 `db` 兼容层，产出根目录 `index.html`。
- 登录方式：手机号短信验证码 `AUTH.sendOtp({phone})` → `AUTH.verifyOtp({phone, verificationId, isExistingUser, token})`（新用户免密码自动注册）；微信网页授权 `AUTH.signInWithOAuth({provider:'wechat', redirectTo})` → 入口按 `provider` 分发 `handleWechatWebCallback`，成功后清 `code/state/provider` 并保留 `sharecode`；`getSession / onAuthStateChange / signOut` 维护会话。
- 云数据库：`activities` / `multi_clusters` 公开只读；`feedback` / `subscriptions` 开启 RLS，`owner_id TEXT NOT NULL DEFAULT auth.uid()` 且策略 `owner_id = auth.uid()`，前端不传 `owner_id`。反馈按钮与订阅保存仅在登录态写入云端，未登录保留本机 localStorage 记录与草稿。
- 本地预览限制：`endpoint` 绑定云服务保留域名，localhost 仅可验证目录渲染与表单本地校验；真实 OTP / OAuth / 云端读写必须在该保留域名上验证。

### v17.1 数据与体验修正（2026-12-27 晚）

- 多源线报补跑 12-27 快照（CDP 609 条 → 932 簇 high4/mid73，入库 ok=932 err=0；cleanup 删除 12-19 旧快照 1880 条，库内 12-19 起 7 天滚动窗口恢复生效）；删除测试脏记录 `mTEST9`（「fuzzy_seen 列验证测试（勿留）」）。
- `invalid_consensus.py --days 7` 复跑：缓存有票共识 266 条，近 7 天 2534 簇命中 11、回写 5 条。
- 云端统一应用 `index.html` 增加 meta description / og / theme-color / 内联 SVG favicon；「Agent 深挖」在云域名下无 `__SMART_PAGE__.workbench`，改为 Promise 化复制问题到剪贴板并给出明确提示；页脚与标题提示同步改为「复制去 WorkBuddy 深挖」。
- 静态快照瘦身：`multi_clusters.json` 1.14MB → 831KB（旧快照清理后 2534 簇，最新快照 2026-12-27）。
