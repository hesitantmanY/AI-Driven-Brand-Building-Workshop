# docs/AGENTS.md — runtime 与 server 契约细则

本文件是根 [AGENTS.md](../AGENTS.md) 的 docs/ 与 server/ 细则。docs/ 下除 app/（构建产物，git-ignore）外都是手工维护源：workshop*.js、core-runtime.js、lib/*.js、tokens.css 直接编辑。web/ 侧的 Vue 切片与控件规则在 web/AGENTS.md。

## Runtime 入口台账（2026-12-12）

/app 的运行时脚本清单只有 web/src/runtime/load-runtime.js 的 RUNTIME_SCRIPTS 一处；docs/lib/runner.js 已退役。新加入口先归位再写代码，三类之外不留第四类：

- **活服务（Vue 侧直接调用）**：Store（load/save/migrateFromLocalStorage）、Cases（has/load）、App（init/goWork/updateSummary/syncCaseLock/renderSubtabs）、UI.syncCtas、Interaction（removeItem/deleteLabel/retrySave/invalidateUndo）、Settings（hasKey/renderModeSwitch）、ExportMenu（init/sync）、DemoMenu.init、Runner（web/src/services/runner.js，不是退役的 docs 版）、API.aiCtxBox/manualBox、ai_context.mountSettings、renderMatrix（docs/lib/matrix_chart.js）、各坊计算与 AI 管线（Work1 调研/回填/画像、Work2 矩阵与 Delphi、Work3 评分与 LDA、Work4 迁移与解析、Work5 sync/autoSync/PDF DOM 契约）、W5 的 UI.mvoCard。
- **仅导出与测试**：WorkN.render.* 的方法体（/app 中不可达——bridge 用 WorkN.renderStep = … 整体覆盖挂载缝）；UI.mountMvo（W1–W4 已被 stepper-bridge 拦掉）。五个 workshop*.js 文件头有「render.* 仅服务导出与测试」标注，tests/runtime_boundary.test.js 守卫「web/src 不直调 WorkN.render.*」。
- **已退役**：docs/lib/runner.js（2026-12-12 移入本地测试夹具 tests/fixtures/legacy_runner.js；任务锁语义的回归仍跑真实旧实现）。

## 归一化单一出处（2026-12-12）

业务规则只在 runtime 实现一次；store 只做展示层形状（id、数值、容器默认值）。两份实现被审计定为 A1 数据丢失的根因——改名分组被加载期迁移整组丢弃。

- **W4**：Work4.repair / repairPartners / repairStructure / repairBusinessType / normalizeBusinessType。store 的 hydrate 调 Work4.repair；加载期 migrateKeyPartners / migrateBusinessType 调同一批函数；伙伴词表只有 runtime 一份（天猫/淘宝/京东/拼多多已在 2026-12-12 补进 PARTNER_ONLINE_WORDS）。
- **W5**：Work5.repair / repairPTable / _stripBold / _swotGarbage。桥在挂载前调的 _entryHeal 与 store 的 hydrate/actions 共用同一份；migrateClearImportedScaffolds 仍是加载期专属（会改内容）。
- **W1**：Work1.normalizeBusinessType（含 physical→product / hybrid→service）是枚举唯一出处，store 的 hydrate 与 setBusinessType 委托它。metrics / environment 的 healer 归 store（Vue 切片接管后 runtime render 不再服务主路径）。
- **W2 / W3**：store 的 normalize 只补容器默认值（权重、rubric、id、决策卡字段）；runtime 的 migrateWork2 / migrateWork3 / migrateCriteria / migrateDelphiWeights 是一次性旧 schema 转换——两边不是同一条规则，不要合并。
- 改一条会被持久化的归一化规则时：先改 WorkN.repair*，让加载期迁移委托它，再让 store 调它；同时补「加载路径 == hydrate 路径、幂等、未知字段保留」的回归（样板：tests/work4_repair_single_source.test.js）。web 测试不得手写规则副本，用 web/tests/helpers/work{1,4,5}-runtime.js 加载真实 runtime。

## Work3 卖点挖掘（语料双来源 + 混合建模）

改动或评审 workshop3.js 的语料/建模逻辑（runLDA、collectDocs、painPrompt、simulatedDocuments、「生成模拟语料」按钮、语料构成标注）或评分判分逻辑（MVO/ensureDesirabilityAggregates/computeMatrix）前，先核对 [CONTEXT.md](../CONTEXT.md) 的 Work3 术语：真实 + 模拟混合建模、构成可见、样本补足、真实 ≥3 条可建模、模拟默认参与且可勾选退出、模拟语料默认包含负面反馈（includeNegative）；评分 MVO 判分基于维度分或 persona 子分，聚合值不回写。**纳入勾选（includeWork1Open / includeWork1Themes / includeSimulated）只决定下一次建模的语料范围，不得调用 invalidateLda()**——否则用户在没改任何内容时取消勾选，「已有主题」会翻成未完成（2026-12-02 修复；回归见 tests/work3_theme_toggle_preserves_mvo.test.js 与 tests/work3_diag_corpus.test.js 第 5 组）。语料内容增删与 LDA 参数变化仍照旧立即失效。

LDA 分词/展示口径（2026-11-29，server/lda.py）：建模用 jieba.posseg 只保留 n*/v*/a*/t，丢掉虚词词性与所有单字中文；word_freq_top 和 topics[].keywords 只展示 n*/t + 白名单「半夜」，**不做回退**（主题可以没有关键词 chips；高频榜 0 条直接隐藏，标题为「Top 25 高频名词」）。结果带 engine:'pos-v1'；旧结果（无 engine）在非 demo 打开 3.2 时清空、ldaStale=true 并提示重新建模；离线 LLM 模拟不请求/不展示词频，engine 记 llm-v1。五个 demo 案例已用放宽参数（no_below=1 / no_above=1.0）重跑，并人工重命名主题、重映射 painMap.linkedTopicId；不要把旧的手工结果塞回去。

矩阵切分线（ADR 0010，W2/W3 同口径）：手动值优先；留空 → 自动区间中点 (min+max)/2；**退化轴（该轴所有点同分）mid() 返回 null，不给自动切线**，象限显示「—」，交手动值填写（W2 2.3 提示手填 X/Y 切分线，W3 3.4 提示用「入选」勾选钉住）；旧默认中位数在 3 点场景必然穿过中间点，>= 平局裁决静默加冕明星（2026-09-01 荷兰案例）。Work3.mvo.matrix 检查 2 只认「完整评分候选身上的 selected」；切分线/扇面只从完整评分候选推导；null 切分线不参与比较；部分评分/未评分候选保守地不自动入选（selectionReason 标明）。文献依据 JM 2025（Arora, Chakraborty & Nishimura）：人机混合优于纯人类/纯 LLM；DOI：https://doi.org/10.1177/00222429241276529。

## Schema 迁移 / mergeWithDefaults

改 mergeWithDefaults、任何 migrate 函数、或给工作坊数据加新字段前，遵循：迁移必须幂等、必须随加载落盘、migrate 函数里禁止 showToast；新默认字段优先做嵌套合并而不是只靠 migrate。

迁移与 Pinia hydrate 的字段契约必须一致：hydrate 会补的稳定 id、扩展字段和归一化字段，migration 只能校正而不能删除或重建掉。否则会形成「migration 去 id → hydrate 加 id → 异步保存写回 id → 下次刷新再次 migration」的循环，并反复出现「旧档案已迁移并保存」。Work4 keyPartners 的回归在 tests/work4_seed_load_time.test.js。

## W4 → W5 脚手架污染

W4 的示例渠道结构只用于 W4 界面教学，不得进入 W5 正文或证据块；Work5.effectivePlaceStructure() 把精确的 Work4.SEED_STRUCTURE() 视为空。W4 价格步骤不得再自动写入「【自动从 Work 1 … 预填】」/「【自动从 Work 2 · … 预填】」脚手架；Work4.migrateClearScaffolds 只清空精确匹配这些旧模板的字段，用户改过的文本保留。W5 ch4_mix 的旧派生值由 Work5.migrateClearImportedScaffolds 幂等清理；_stripImportedScaffolds 的匹配要同时认 runtime 的 '- ' 与 W5 normalizeBullets 之后的 '· '、允许块前有缩进空白（2026-12-01 修：旧正则只认 '- '，已归一化的存档永远清不掉），默认「市场范围：出海/跨国|国内市场」不单独构成 4P 内容。回归在 tests/work4_scaffold_pollution.test.js。

## AI 契约

**空上下文闸口**：AiContext.buildPromptCore() 返回的 messages 必须携带不可枚举的 __aiNeeds() 元数据。API.aiButton、API.aiPipeline、直接 API.call/callJson 都必须在发请求前读取函数属性或消息属性并调用 AiContext.hasContent()；手动模式不拦。新增 AI 入口必须声明 needs/sections，不要只靠单点手工判断。

**AI 起草按钮的重新生成语义**：所有「AI 起草…」「用 AI 起名」「让 AI 生成…」「一键生成…」「用 AI 起草建议/综合洞察/价值框架」类按钮：已生成 → 按钮文案变「重新生成…」，点击**直接覆盖**上一次结果（不追加、不 confirm、不静默空转）；未生成 → 原文案。流水线类按钮（双维评分、评估体系、人格与 Slogan、主张与定位）点击重新生成时需清断点整组重跑。AI 生成类按钮直接跑、不弹 confirm（workshop2.js:214 的先例）。

**本地 API 地址的启动期回退**：apiUrl() 与 Backend.base() 在 state 尚未建立时必须优先使用当前 loopback location.origin，只有取不到时才回退 DEFAULT_SETTINGS.backendUrl。禁止在预览/隔离端口加载页面时默认访问 127.0.0.1:8765 或 localhost:8765；这曾导致真实 server/data/default/current.json 被误写。

## server/ 侧

**任何模型返回的 JSON**：改 server/lda.py、server/app.py 的 JSON 端点、或任何把 gensim/numpy 输出返回给前端的地方：numpy.float32 会炸 Pydantic 序列化，输出前必须转原生类型并用 json.dumps 自检（回归测试在 server/test_lda.py）。

**启动**：FastAPI 从 docs 根路径托管 workshop*.js 与 lib/*.js（app.py 的 /{filename} /lib/{filename} 路由）；服务绑定 loopback 且有 _host_allowed 闸门（allow_origin_regex 仅放行本机来源）——不要放宽。安全回归在 server/test_security.py（445 行）。
