# AGENTS.md

# 品牌建设工作坊：五坊（W1 品牌资产 → W2 目标市场 → W3 价值主张 → W4 营销组合 → W5 策划书）逐步产出策划文档的 Vue + runtime 混合壳。指令按路径分两层：本文件是全局硬规则；web/AGENTS.md 管 Vue 壳与五坊切片，docs/AGENTS.md 管 runtime 与 server。改哪个目录先读哪层，但本文件全部适用。

## 构建与测试（改任何代码前）

- `web/` 是唯一新源码目录（Vite + Vue 3 SFC，JavaScript）；`docs/app/` 是 `npm run build` 产物，已 git-ignore，不要手改。构建与测试：`cd web && npm install && npm test`，`npm run build && npm run verify:build`。旧 Node 测试在仓库根 `node scripts/run-tests.js`。
- **改完 runtime 的枚举/归一化契约（WorkN.migrations、值域映射）必须在同一次改动里 npm run build**：docs/app/ 里的旧包仍带上一版 store 归一化，会和新 runtime 互相回写（例：runtime 把 sbu.businessType 迁成 product，旧包的 ['service','hybrid'] 判断把它写回 physical），表现为「旧档案已迁移并保存」每次刷新都弹。2026-12-12 起由 tests/runtime_stamp_fresh.test.js 守卫：runtime 文件在最近一次 npm run build && npm run verify:build 之后被改过，测试直接 RED；docs/app/runtime-stamp.json 记录 29 个 runtime 文件的内容哈希。排障先看 docs/app/assets/*.js 的时间戳是否早于 docs/workshop*.js 的改动。
- 旧版单页 docs/global-brand-building.html 已删除（2026-11-29）：/ 现在 302 到 /app/。docs/core-runtime.js 与 web/src/styles/{core,workshop5-editorial,interaction}.css 是手工维护源。web/index.html 只保留 Vue 入口；旧运行时脚本的唯一加载清单是 web/src/runtime/load-runtime.js。docs/workshop*.js 与 docs/lib/*.js 由 FastAPI 从 docs 根路径托管。
- 快速启动见 README：FastAPI 8765；npm run dev（Vite 5173，BACKEND_URL 默认 8765）实测可用，日常改 Vue 切片可直接 dev，改 runtime 后仍要 build。

## 迁移期硬规则（全部适用，违反即事故）

- 已迁坊（W1 八步、W2 三步、W3 六步、W4 五步、W5 单步）只通过 Pinia actions 写状态；不要再加 state.workN.* 直写。runtime render/服务仍保留给旧路径、导出和测试，但 /app 由 bridge 接管。
- URL 形态与刷新契约不变：?w=&s=&case=（非法参数静默回退、案例深链）。**Vue Router 独占该 query 的读写**：用户切换统一 router.push 新增浏览器历史；启动规范化、非法参数纠偏和对账统一 router.replace，不改 path 路由。runtime App.syncUrl/posFromUrl/restoreFromUrl 已删除，不要再恢复第二套 URL 状态。App.renderAll() 必须抑制中间子步的 position 通知，只在整轮渲染结束后发布最终位置，避免异步导航回调导致 goWork/goStep 回弹。
- History / SavePanel / DemoMenu / Settings / ExportMenu / Interaction 的状态机仍是 runtime service；UI 由 web/src/components/shell/ 的 Vue 组件呈现，外壳只通过事件与 window.App / window.Runner 门面交互。
- demo 只读锁（App.syncCaseLock）只覆盖 button/input/textarea/select/[contenteditable]/[tabindex]；**裸 div/span 点击卡片、HTML5 拖拽排序、SVG 拖拽/图表点击必须在组件内自行用 inDemo（appStore.root.meta.isDemo || demoCase）守卫**。已守卫：W1SbuStep 业务类型卡片与国家 chip、W1SmileCurve 拖动、W1SurveyStep 题目拖拽、W3ScenariosStep 画像 chip、W3PropositionStep 卖点拖拽、W3MatrixStep 图表点选；新增同类控件同办。纯视图开关（.env-layer-head、.persona-card-toggle、.w3-docs-check）保持可点。
- 改按钮、tab、勾选或 icon action 时必须实测 hover（详见 web/AGENTS.md 视觉回归纪律）。
- W1–W5 的实际 checkbox 统一使用 web/src/components/controls/checkbox.css 的 28px 擦入式勾选模板；原生 input[type=checkbox] 仍是唯一状态源（详细排除与例外清单见 web/AGENTS.md）。
- 控件集中在 web/src/components/controls/，一个类别一个文件；新控件必须放这里，不要再往各坊 CSS 里复制皮肤（层叠位置与逗号列表规则见 web/AGENTS.md）。
- 「本步流程」左栏是 design.md 的 scoped 例外，不要扩散到其他页面。

## Schema 迁移 / mergeWithDefaults

改 mergeWithDefaults、任何 migrate 函数、或给工作坊数据加新字段前：迁移必须幂等、必须随加载落盘、migrate 函数里禁止 showToast；新默认字段优先做嵌套合并而不是只靠 migrate。迁移与 Pinia hydrate 的字段契约必须一致：hydrate 会补的稳定 id、扩展字段和归一化字段，migration 只能校正不能删除或重建，否则形成「migration → hydrate → 写回 → 再 migration」循环，反复弹「旧档案已迁移并保存」（回归 tests/work4_seed_load_time.test.js）。

## AI 空上下文闸口

AiContext.buildPromptCore() 返回的 messages 必须携带不可枚举的 __aiNeeds() 元数据。API.aiButton、API.aiPipeline、直接 API.call/callJson 都必须在发请求前读取函数属性或消息属性并调用 AiContext.hasContent()；手动模式不拦。新增 AI 入口必须声明 needs/sections，不要只靠单点手工判断。

## 归一化单一出处（2026-12-12）

业务规则只在 runtime 实现一次；store 只做展示层形状（id、数值、容器默认值）。两份实现被审计定为 A1 数据丢失的根因——改名分组被加载期迁移整组丢弃。分工：W4 repair/normalize 系列与 W1 normalizeBusinessType 单一出处（store hydrate 与加载期迁移都委托它）；W5 repair 系列桥与 store 共用；**W2/W3 的 store normalize（补容器默认值）与 runtime 一次性旧 schema 转换不是同一条规则，不要合并**。改一条会被持久化的归一化规则时：先改 WorkN.repair*，让加载期迁移委托它，再让 store 调它；同时补「加载路径 == hydrate 路径、幂等、未知字段保留」的回归（样板 tests/work4_repair_single_source.test.js）。web 测试不得手写规则副本，用 web/tests/helpers/work{1,4,5}-runtime.js 加载真实 runtime。详细分工与函数清单在 docs/AGENTS.md。

## AI 起草按钮的重新生成语义

所有「AI 起草…」「用 AI 起名」「让 AI 生成…」「一键生成…」「用 AI 起草建议/综合洞察/价值框架」类按钮：已生成 → 按钮文案变「重新生成…」，点击**直接覆盖**上一次结果（不追加、不 confirm、不静默空转）；未生成 → 原文案。流水线类按钮（双维评分、评估体系、人格与 Slogan、主张与定位）重新生成时需清断点整组重跑。

## 本地 API 地址的启动期回退

apiUrl() 与 Backend.base() 在 state 尚未建立时必须优先使用当前 loopback location.origin，只有取不到时才回退 DEFAULT_SETTINGS.backendUrl。禁止在预览/隔离端口加载页面时默认访问 127.0.0.1:8765 或 localhost:8765；这曾导致真实 server/data/default/current.json 被误写。

## server/lda.py 或任何模型返回

改 server/lda.py、server/app.py 的 JSON 端点、或任何把 gensim/numpy 输出返回给前端的地方：numpy.float32 会炸 Pydantic 序列化，输出前必须转原生类型并用 json.dumps 自检（回归测试在 server/test_lda.py）。

## Runtime 入口台账（2026-12-12）

/app 的运行时脚本清单只有 web/src/runtime/load-runtime.js 的 RUNTIME_SCRIPTS 一处。新加入口先归位再写代码：**活服务**（Store/Cases/App/UI.syncCtas/Interaction/Settings/ExportMenu/DemoMenu/Runner=web/src/services/runner.js/API.aiCtxBox、manualBox/ai_context.mountSettings/renderMatrix/各坊计算与 AI 管线/W5 的 UI.mvoCard，Vue 侧直接调用）；**仅导出与测试**（WorkN.render.* 方法体 /app 不可达，UI.mountMvo 已被 stepper-bridge 拦掉，tests/runtime_boundary.test.js 守卫）；**已退役**（docs/lib/runner.js，移入 tests/fixtures/legacy_runner.js，任务锁回归仍跑真实旧实现）。完整清单在 docs/AGENTS.md。

## Work3 语料/建模与 W2/W3 矩阵

改 workshop3.js 的语料/建模逻辑（runLDA、collectDocs、painPrompt、simulatedDocuments、语料构成标注）或评分判分（MVO/ensureDesirabilityAggregates/computeMatrix）前，先核对 CONTEXT.md 的 Work3 术语：真实 + 模拟混合建模、构成可见、样本补足、真实 ≥3 条可建模、模拟默认参与且可勾选退出、模拟语料默认包含负面反馈；评分 MVO 判分基于维度分或 persona 子分，聚合值不回写。**纳入勾选（includeWork1Open/includeWork1Themes/includeSimulated）只决定下一次建模的语料范围，不得调用 invalidateLda()**——否则取消勾选就把「已有主题」翻成未完成（2026-12-02 修复；回归 tests/work3_theme_toggle_preserves_mvo.test.js）。语料内容增删与 LDA 参数变化仍立即失效。LDA 分词口径、engine 标记与旧结果清空规则见 docs/AGENTS.md。

W2/W3 矩阵切分线（ADR 0010，同口径）：手动值优先；留空 → 自动区间中点；**退化轴（该轴所有点同分）mid() 返回 null，不给自动切线**，象限显示「—」，交手动值填写；W3 mvo.matrix 检查 2 只认完整评分候选身上的 selected。

## 本地规格与约束

- macOS 开发；Bash 3.2（注意非 GNU 行为）；Python venv 在 server/.venv。
- tests/（117 文件）与 web/tests/（51 文件）按用户要求 git-ignore 不入库——**不要主动建议提交测试到公共库**；server/test_*.py 是入库的。
- 用户协作偏好：排查 UI 问题以实际运行页面的真实元素/状态为准（先 browser 实测再动代码），不确定直接问；评审类反馈直球给结论。
- W1 环境步 AI 起草按钮的圆形展开皮肤在 web/src/styles/ai-draft.css，仅 Vue 外壳加载。
