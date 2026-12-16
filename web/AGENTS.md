# web/AGENTS.md — Vue 壳与五坊切片细则

本文件是根 [AGENTS.md](../AGENTS.md) 的 web/ 细则：外壳、桥梁、五坊 Vue 切片、控件层叠与弹层。改 web/ 任何代码前先读对应小节；迁移硬规则与构建契约在根文件；runtime 侧契约（语料建模、入口台账、脚手架污染、API 回退）在 docs/AGENTS.md。

## 外壳与桥梁（2026-12-01 起五坊 tab 与子步 tab Vue 接管）

顶部五坊 tab 与子步 tab 由 [ShellWorkshopTabs.vue](src/components/shell/ShellWorkshopTabs.vue)、[ShellSubtabs.vue](src/components/shell/ShellSubtabs.vue) 经 [shell-navigation-bridge.js](src/bridges/shell-navigation-bridge.js) 挂载到 #workTabs / #subtabsBar，读取 app store 当前位置，点击仍走 window.App.goWork/goStep；App.renderSubtabs() 在 Vue-owned 子步栏上只派发 gbw:subtabs-refresh，不得恢复 runtime innerHTML 重建；[shell-masthead-bridge.js](src/bridges/shell-masthead-bridge.js) 在 app.mount(host) 之后必须补调一次 window.ExportMenu?.init?.()（漏掉 = 顶栏「导出 ▼」整菜单无处理器，回归 tests/shell-masthead.test.js）。masthead 操作、摘要、通知横幅、工作区容器、设置/历史/PDF 弹层均已是 Vue；Settings / History / SavePanel / DemoMenu / ExportMenu 的业务状态机仍是 runtime service，DOM 呈现归 Vue。外壳启动集中在 [shell-bootstrap.js](src/services/shell-bootstrap.js) 与 [bridges/index.js](src/bridges/index.js)；Vue Router 独占 ?w=&s=&case=。Runner 的按钮内联进度、外置进度条和全局任务控制由 RunnerButtonView / RunnerBarView / RunnerGlobalControl 渲染；Interaction 确认框、撤销、notice、toast、data-tooltip 由 [InteractionOverlay.vue](src/components/shell/InteractionOverlay.vue) 渲染。状态机和 Timer 仍分别由 Runner / Interaction 持有。

bridges/index.js 必须先装 workspace bridge 再装 interaction bridge（mountInto 会清空 host，反了会把 notices 容器抹掉；断言在 tests/interaction-vue.test.js）。notices 落在 ShellWorkspace 的 #workspaceNoticesSlot（main 的第一个子节点）；.interaction-notices 的 z-index 不得高于 sticky 的 masthead/tabs。

## Alert 皮肤（2026-12-03）

toast / notice / 撤销条共用 interaction.css 的 .alert + .alert--{success|info|warning|error}（左侧 4px 语义色条 + AlertIcon + 12px semibold 正文；hover 用 inset 0 0 0 999px 压暗，不引入新色值；toast 是 pointer-events:none 的瞬时反馈，不做 hover 放大）。语义档只在一个入口判定：showToast(msg, ms, type) / Interaction.notice({ tone }) 的显式值优先，未给时由 resolveTone() 按文案推断（失败/无法→error，请先/尚未/请复核→warning，已…/成功/完成→success，其余 info）。新增 alert 走同一入口，不要在各坊里自己拼 class。色条取 token：success=--color-switch-on*、info=--color-input-focus*、warning=--color-caution*、error=--color-warn*。

工作坊内联的 .warning（38 处）并入同一套语义 token，但保持内容块尺寸排版（14px/1.6、正文 ink，不加图标）：默认走 caution 琥珀，真正承载失败信息的几处（3.2 ldaError、1.5 调研 survey.error、W5 同步/未保存失败）加 .warning--error 走 warn 锈红。bar 类（#demoBanner 案例只读条、.narrow-width-notice 窄屏提示）不是 alert：常驻、不自动消失、不由单次动作触发，保持 bar 语义，不要塞进 .alert 或加超时。

## W1 八步（全部 Vue 切片）

**SBU 与环境（1.1/1.2）**：[W1SbuStep.vue](src/workshops/w1/W1SbuStep.vue) + Pinia [work1 store](src/stores/work1.js)，由 [w1-sbu-bridge.js](src/bridges/w1-sbu-bridge.js) 替换 Work1.render.sbu；环境步 [W1EnvironmentStep.vue](src/workshops/w1/W1EnvironmentStep.vue)（五张语义卡 + 竞品删除 bin.vue，删除/撤销仍走 Interaction.removeItem）。环境步 AI 起草按钮带 data-cup-loader="true"：Runner 只在看到该标记时把运行态换成杯子+烟 loading（ai-draft.css）；其他 AI 按钮的 Runner 内联结构不要改（runner_button 测试锁死 row.children[0] 是标题）。[W1SmileCurve.vue](src/workshops/w1/W1SmileCurve.vue)（微笑曲线 SVG 拖拽、收口结论）+ [W1EnvironmentAiDraft.vue](src/workshops/w1/W1EnvironmentAiDraft.vue)，由 [w1-environment-bridge.js](src/bridges/w1-environment-bridge.js) 替换，样式 [environment.css](src/styles/environment.css)。environment 的 AI 起草块是**有意用命令式岛**：API.manualBox 在手动模式会整块替换 container 的 innerHTML，模板不能依赖响应式数据。微笑曲线在 /app 走 Vue；runtime Work1.renderSmileCurve 只剩旧路径与测试在用。结论卡（「曲线收口」引用卡）用 contenteditable 块而不是 textarea（display 字体 CJK 行距在 textarea 里会裁掉 2–3 行结论）；编辑经 store.setSmileCurve() 落盘；拖动节点结束会重算结论并覆盖手改文本（与旧版一致）。曲线节点提示不要用 SVG <title>（弹原生白 tooltip），改用节点 aria-label；用户明确要求去掉 hover 白底方块。runtime state 仍是落盘真相，window.__gbw.getState() 提供切片，store actions 写回并 autosave。

**指标体系（1.4）**：[W1MetricsStep.vue](src/workshops/w1/W1MetricsStep.vue) + metrics actions（hydrate 内幂等 normalize 旧数据：字符串二级→对象、forecast→selfScore、去 target），由 [w1-metrics-bridge.js](src/bridges/w1-metrics-bridge.js) 替换，样式 [metrics-step.css](src/styles/metrics-step.css)。输入走 soft 模板（.sbu-input；表格内紧凑 .metrics-cell-input/.metrics-score）；删除用 bin.vue（表格行 32px、卡片 40px），点击仍调 Work1.removeMetric（impact 确认、关联清理、afterRemoval rerender 全在 runtime）。按钮按 design.md：纸底 + rule 描边的 .metrics-btn，添加类按钮点名对象；AI 起草是 [W1MetricsAiDraft.vue](src/workshops/w1/W1MetricsAiDraft.vue) 命令式岛（圆形展开模板；_ctx 消息设置在 onMounted 挂一次、点击复用 buildPrompt），结果经 Work1.normalizeMetricDims 后 store.applyMetricsDraft() 整组覆盖并 rerender。结构增删必须 notifyChange() 派发冒泡 change，否则 rail / 下一步 CTA 不刷新；健康面板与汇总由 Vue 响应式计算。

**合成调研（1.5）**：[W1SurveyStep.vue](src/workshops/w1/W1SurveyStep.vue)（题目设计器 + [W1SurveyRun.vue](src/workshops/w1/W1SurveyRun.vue)），由 [w1-survey-bridge.js](src/bridges/w1-survey-bridge.js) 替换。设计器：题目卡（Q 编号 / 李克特标签 / 圆形 bin / 软题干输入 / 5 锚点分段轨道）+ 原生 HTML5 拖拽重排；删除仍走 Work1.removeQuestion（impact 确认、清理、撤销全在 runtime），生成/重建按钮调 Work1.generateMissingQuestions / rebuildQuestionsFromMetrics。运行区：密度分段 tab + few-shot 勾选（28px 绿模板）+ RAG 上传（.md/.txt）+ 进度/状态/按钮。运行管线仍是 runtime（Runner 锁、断点续跑、analyzeResponses）；[w1-survey-run-bridge.js](src/bridges/w1-survey-run-bridge.js) 只包装 Work1.refreshDynamic（id==='survey' → store.bumpSurveyRevision()），组件用 revision 读 raw survey 的 status/progress（不要替换共享 survey 对象）。运行按钮保留 .primary 让 Runner 接管内联进度；文案 setup 取一次，运行结束由 rerender 重挂载刷新，**不要做成响应式文案绑定**。设置走 store actions + autosave。样式 [survey-step.css](src/styles/survey-step.css) / [survey-run.css](src/styles/survey-run.css)。

**数据分析（1.6）**：[W1AnalysisStep.vue](src/workshops/w1/W1AnalysisStep.vue) + [W1HundredField.vue](src/workshops/w1/W1HundredField.vue) / [W1BarChart.vue](src/workshops/w1/W1BarChart.vue) + [W1AnalysisAiDraft.vue](src/workshops/w1/W1AnalysisAiDraft.vue) + [W1OpenThemeAi.vue](src/workshops/w1/W1OpenThemeAi.vue)，由 [w1-analysis-bridge.js](src/bridges/w1-analysis-bridge.js) 替换，样式 [analysis-step.css](src/styles/analysis-step.css)。insights 与开放题主题分别走 store actions；自评/实测表按 |Δ| 降序、Δ 阈值 warn/focus、n<10 取整，与 runtime 一致。顶部章节跳接（.section-nav + a.sec-jump，锚点 #sec-dist/#sec-means/#sec-backfill/#sec-insights）由 W1AnalysisStep 渲染；合成调研 Runner.start 不再传 onResume（暂停后唯一出口是中止）。

**客户价值框架（1.7）**：[W1ValuesStep.vue](src/workshops/w1/W1ValuesStep.vue) + [W1ValuesAiDraft.vue](src/workshops/w1/W1ValuesAiDraft.vue)（圆形展开 AI 岛，_ctx(['sbu','personas','insights']) 只挂一次；运行态 data-square-loader 五方块 snake），由 [w1-values-bridge.js](src/bridges/w1-values-bridge.js) 替换，样式 [values-step.css](src/styles/values-step.css)。tags 走 store actions（稳定 proxy、整组覆盖、hydrate 内幂等 normalize {value}→字符串）；chip 删除/撤销仍走 Interaction.removeItem；结构变更派发冒泡 change 刷新 rail/CTA。

**策略建议（1.8）**：[W1RecommendationsStep.vue](src/workshops/w1/W1RecommendationsStep.vue)（短/中/长期三段是 .sbu-card + .sbu-card-head 卡片，与 1.1/1.2 同款，不要再套 macOS 窗口 chrome；字段是 <textarea class="ctl-inset">，仍是多行 textarea，不要改成 input；关键风险 chip 编辑）+ [W1RecommendationsAiDraft.vue](src/workshops/w1/W1RecommendationsAiDraft.vue)（data-bounce-loader 三球弹跳），由 [w1-recommendations-bridge.js](src/bridges/w1-recommendations-bridge.js) 替换，样式 [recommendations-step.css](src/styles/recommendations-step.css)。三段与风险走 store actions；风险 chip 删除/撤销仍走 Interaction.removeItem。

**客户画像（1.3）**：[W1PersonasStep.vue](src/workshops/w1/W1PersonasStep.vue)（场景矩阵、关联画像、添加和卡片网格）+ [W1PersonaCard.vue](src/workshops/w1/W1PersonaCard.vue) + [W1PersonaGenerator.vue](src/workshops/w1/W1PersonaGenerator.vue)（生成器 input/preview/drawer），由 [w1-personas-bridge.js](src/bridges/w1-personas-bridge.js) 替换 Work1.render.personas 并覆盖 openPersonaGenerator。场景/画像删除级联、clearAdoptedPersonas 和 AI 生成仍调用 runtime 服务。#personaList 保持两列错落网格和 .w1-persona-cell 直接子节点。画像无头像、无星级，空名自动编号 P1/P2…；删除画像必须调 Work1.removePersona(index, trigger)。demo 只读锁下 .persona-card-toggle 单独豁免；场景删除继续使用 Work1.binScenarioIcons 双 SVG 模板。**画像摘要**：state.work1.personaSummary 是可选用户可改字段，Work1.generatePersonaSummary 生成后 AiContext 画像节优先用它（覆盖全部画像、受 1100 字上限），未生成时走「前 8 条 + 未展开列名」；生成后由组件 store.hydrate 刷新 facade，**不要在 onResult 里 rerender**（会在 Runner 收尾前销毁按钮）。生成器保留 sessionStorage w1.personaDraft、预览编辑、采纳整组覆盖和 side drawer；场景中的 personaNames 映射必须使用生成时的 _sourceName（预览中改名也不能丢关联）。样式 [scenario-matrix.css](src/styles/scenario-matrix.css)、[persona-card.css](src/styles/persona-card.css)、[persona-draft.css](src/styles/persona-draft.css)。PDF CSS 收集与打印 v-show 契约不变。

W1 原生下拉（.sbu-select 阶段/地理、.persona-gender）由 [controls/select.vue](src/components/controls/select.vue) + [select-bridge.js](src/bridges/select-bridge.js) 增强。**隐藏的原生 select 不能删**：它是旧 onchange/autosave/scope 刷新的兼容层，自定义菜单只负责选择后 set value + dispatch change。W2/W3 已改为 Vue SelectMenu。

## W2 目标市场三步（完整 Vue 切片）

[framework/evaluate/decision 三步](src/workshops/w2/) 由 [w2-bridge.js](src/bridges/w2-bridge.js) 替换三个 Work2.render.*，经 useWork2Store hydrate 同一份 runtime state.work2。AI 流水线、Delphi persona/收敛、AI 评分、矩阵绘制、删除 cascade 仍调 runtime 服务。样式与控件在 [w2.css](src/styles/w2.css)。2.2 AI 评分按钮带 primary + data-cradle-loader（纸色 Newton's cradle）；2.3 决策卡由 API.aiCtxBox 生成、[W2DecisionAi.vue](src/workshops/w2/W2DecisionAi.vue) 补 data-domino-loader；2.3 顶部是 macOS window「矩阵结论」卡，三档卡纵向：TIER1 整行，TIER2/3 两列（<1024px 堆叠）。

## W3 六步（Vue 切片；语料/建模契约见 docs/AGENTS.md）

**3.1 场景细分**：[W3ScenariosStep.vue](src/workshops/w3/W3ScenariosStep.vue) + [W3ScenariosAi.vue](src/workshops/w3/W3ScenariosAi.vue)（API.aiCtxBox 命令式岛，data-square-loader），store [work3.js](src/stores/work3.js)，由 [w3-bridge.js](src/bridges/w3-bridge.js) 替换。场景卡保持纸卡（主战场选中 accent 描边），删除用 bin.vue（40px 圆 bin），仍走 Work3.removeScenario。关联画像 chip 选中态必须同时带 maroon（PDF 导出契约，export_menu._cleanChips 按 .chip.maroon 过滤）和 is-on（选中态填充走绿）。三个「去修改」只写位置 query（useRouter().replace({query})），由 afterEach → handleRouteQuery → applyRouteQuery 完成切换；demo 下三个按钮与缺 TIER1 的 warning 一起隐藏，TIER1 空值显示「— 未设置」。bridge 给切片单独 createApp，必须 app.use(router)，否则 useRouter/useRoute 无注入、跳转静默失效。

**3.2 卖点挖掘**：[W3MiningStep.vue](src/workshops/w3/W3MiningStep.vue) + [W3MiningSimAi.vue](src/workshops/w3/W3MiningSimAi.vue) / [W3MiningPainAi.vue](src/workshops/w3/W3MiningPainAi.vue) / [W3MiningFreqChart.vue](src/workshops/w3/W3MiningFreqChart.vue) / [controls/disclosure.vue](src/components/controls/disclosure.vue) / [W3TagEditor.vue](src/workshops/w3/W3TagEditor.vue)；store 增加 mining actions，bridge 替换 Work3.render.mining 并在 hydrate 前 Work3.ensureLdaEngine()；AI 生成、LDA 跑批、删痛点/语料仍走 runtime。本地真实语料输入模块已移除（用户决定）：界面只保留「语料构成」只读摘要；m.documents 数据与 importExcel/clearCorpus/removeDocument 保留给旧数据与模拟语料风格种子，不要据函数存在把入口加回来。模拟语料按钮 data-bounce-loader（纸色三球）、「AI 起草痛点地图」data-domino-loader（纸色 domino），运行态标题压回 mono 12px。痛点地图表格文本输入用 soft 模板；checkbox 走 28px 绿勾模板（.w3-check 保留为排除类）；新建痛点的痛点/证据字段必须带占位。「代表性文档」用 chevron toggle：隐藏 checkbox + 右/下 SVG（0.5s rotate/scale），body 由 change 处理器展开；checkbox 必须带 .w3-docs-check 并加入 demo 豁免，否则案例里无法展开。来源前缀只标异常来源：真实默认不挂 tag，模拟标 [模拟]，同一原文双命中标 [真实/模拟]，匹配不到才标 [来源待核对]。

**3.3 备选卖点**：[W3CandidatesStep.vue](src/workshops/w3/W3CandidatesStep.vue) + [W3CandidatesAi.vue](src/workshops/w3/W3CandidatesAi.vue)（resolvePainBinding 整组覆盖后 rerender）。表格列宽 24/19/22/16/14% + 52px、table-layout:fixed、min-width:1080px；名称列容纳 15 个汉字，自定义痛点用 textarea 换行，场景 SelectMenu 不得被挤成省略号。删除仍走 Work3.removeCandidate。

**3.4 评分与矩阵**：[W3MatrixStep.vue](src/workshops/w3/W3MatrixStep.vue)（双维评分表 + 维度管理 + 矩阵参数 + 散点图 + 排名表 + 迁移路径）+ [W3MatrixChart.vue](src/workshops/w3/W3MatrixChart.vue)（renderMatrix 命令式 island）+ [W3MatrixScoreAi.vue](src/workshops/w3/W3MatrixScoreAi.vue) / [W3MatrixMigrationAi.vue](src/workshops/w3/W3MatrixMigrationAi.vue)；store 增加 matrix actions，bridge 替换 Work3.render.matrix 并在 hydrate 前 Work3.healCandidatesPain()。带宽滑块：W3MatrixStep 只在 sectorWidth 缺失/非法时兜底填参考值；_wRef 不写进档案，suggestedWidth 只作 hint 只读展示（2026-12-11 修复：滑块不再被参考值回抢）。Work3.syncMatrixSelection 由 runtime 与 Vue 共用，扇面/切分线派生选择必须经它（手动 manualSelected 保留）。

**3.5 主张定位 / 3.6 人格与 Slogan（完整 Vue 切片）**：[W3PropositionStep.vue](src/workshops/w3/W3PropositionStep.vue) / [W3IdentityStep.vue](src/workshops/w3/W3IdentityStep.vue)（MBTI + 特质 tags + 5 slogan 选定/删除）+ [W3IdentityAi.vue](src/workshops/w3/W3IdentityAi.vue)；AI 流水线抽到 Work3.runIdentityPipeline(btn, container, cfg)；store 增加 setIdentityMbti/setSloganOption/chooseSlogan，slogan 改名同步 chosenSlogan。3.4–3.6 的输入统一用 supplied soft 模板 / 28px 绿勾模板 / SelectMenu / DeleteBinButton。**MBTI 契约（2026-12-02）**：persona 单元 schema 锁定 16 型 enum（Work3.MBTI_TYPES），AI 结果与手动提交（输入框 blur、手动模式粘贴）都经 Work3.normalizeMbti 归一化成四字母；没有合法四字母时保留旧值，旧档案不主动迁移。

**W3 生成按钮的公共外观（2026-11-30）**：所有生成按钮上方的 .ai-box 分隔线已移除（#steps3 .ai-box{border-top:none}；线来自 runtime border-top + soft 层圆角）。运行态统一走 #steps3 button.primary.running 的墨底反白 + mono 12px 标题。loader 只从已用过的种类里选：3.1 scenarios square、3.2 模拟语料 bounce、3.2 痛点地图 domino、3.3 备选卖点 Newton 摇篮、3.4 双维评分 orbit、3.4 迁移路径 cup、3.5 主张 cradle、3.6 人格 orbit；不要新造 loader，也不要把默认细进度条留在 W3 生成按钮上。

**3.5 / 3.6 备选条目可手动补（2026-11-30）**：备选主张与 Slogan 原本只能由 AI 生成或案例预置，删光后无法恢复编辑。两个列表末尾都有 .w3-alt-add 按钮，分别走 store addPropositionAlternative('') / addSloganOption('') 补一条空条目，textarea/input 用占位提示；标题下 hint 说明来源（AI 起草或案例预置）和「删光后仍可手动添加」。demo 锁仍按全局规则禁用这些按钮。

**「选定」是状态，不是一次性动作（2026-11-30）**：已选中的那一条按钮显示「已选定」并禁用（.w3-alt-choose.is-chosen：纸底 accent 描边，不能置灰成不可用状），其余显示「选定」；点击另一条把指针移过去，卡片描边与顶栏「价值主张」摘要同步。空白条目点「选定」给 toast 提示（请先填写备选主张 / 请先填写 Slogan），不得把 chosenValueText / chosenSlogan 写成空串；判定选中必须要求文本非空，否则空串会匹配所有空候选。

**旧 LDA 结果清空后的修复入口（2026-11-30）**：3.2 stale 警告框内「重新运行 LDA 建模」按钮（data-square-loader）调用 runtime Work3.runLDA(button, false) 后 Work3.rerender('mining')；只重建主题/词频，**不覆盖用户已整理的痛点地图**（与「AI 起草痛点地图」整组重跑不同）。警告文案必须说明「痛点地图保留」。ensureLdaEngine 清空旧引擎结果后，3.2 的 MVO「已有主题」检查会失败，这正是 W5 成稿检查 III 未完成的来源。

**W3 Router 契约**：六个 Vue 切片都由 bridge 的独立 createApp 挂载并 app.use(router)；步骤切换仍是 App.goStep → renderStep → w3-bridge 重挂载，URL 只由 Vue Router 的 afterEach → handleRouteQuery → applyRouteQuery 驱动。3.1 的三个「去修改」用 router.push({query})，以便浏览器后退回到原步骤；任何 W3 组件都不得直接调用 App.goWork/goStep 或恢复第二套 URL 状态。

## W4 营销组合（五步完整 Vue 切片）

route / product / price / place / promotion 已全部由 [w4 各切片](src/workshops/w4/) 接管。共享控件：W4ChoiceGrid（原生 radio/checkbox 驱动自定义勾选卡）、W4TagEditor、W4PartnerEditor、W4DataTable、W4Narrative、W4AiDraft、W4ChannelChart。样式 [w4.css](src/styles/w4.css)，输入走 soft 模板；卡片/按钮必须具备 border/background hover 与按压缩放，绿勾模板、focus ring、AI circle fill 与全部 loader 的纸色运行态都已实测。**不要在 W4 新造 loader**：product 用 square、price 用 cradle、place 用 cup、promotion 用 bounce。

[work4.js](src/stores/work4.js) 是 W4 写入口：hydrate 幂等修复 5 个容器、归一 keyPartners {name,side}、表格行 id 与数字/布尔字段；actions 覆盖五步。Vue 写入必须依赖 store revision（包括表格图表、渠道图、预算图这些二级 computed），只改 live nested array 在独立 SFC app 里可能不触发重绘。结构增删/标签提交必须派发冒泡 change，否则 rail / CTA 滞后。

[w4-bridge.js](src/bridges/w4-bridge.js) 替换五个 render，每个切片独立 createApp 并必须 app.use(pinia) + app.use(router)。W4ProductStep 的「在 Work 1 修改」只调 router.push({query}) 到 ?w=1&s=sbu；不要调 App.goWork/goStep 或恢复第二套 URL 状态。bridge 把 runtime Work4.syncFromSbu 路由到 store action。AI 复用 runtime buildStepPrompt / JSON 容错解析，字段与 narrative 落盘经 store.applyDraftText。W4 无汇总步，promotion 仍由 runtime CTA 在 MVO 全过后进入 W5。

**渠道一级分组（2026-12-11 契约）**：Work4.migrateKeyPartners 与 store normalizeStructure 都不得只留 [线上,线下]——保留所有「有名或有二级渠道」的分组；两个标准桶都在时线上排线下前；少于 2 组才补空桶；只有无名**且**无子项的组才丢弃。伙伴按**组名**挂（side === group.name），改名后挂不上的伙伴由 W4ChannelChart 的「未挂载伙伴」行列出，不要静默隐藏。**hydrate 不跑加载期迁移**：Work4.migrations 只在 mergeWithDefaults 里跑一次；store normalize() 不得再调 migrateKeyPartners。

业务类型四类口径与 showServiceFields 取 service/platform/content 的规则见根 AGENTS.md「归一化单一出处」。

## W5 策划书（完整 Vue 长文档）

[W5Plan.vue](src/workshops/w5/W5Plan.vue) 接管单步长文档，五章拆为 ChapterOne–Five；共享控件 W5Editable（contenteditable 正文，输入经 store 落盘）、W5Toolbar、W5Readiness、W5Provenance、W5UpstreamButton、W5MvoHost、W5EvidenceBlock。样式 [w5.css](src/styles/w5.css)。W5 不用左栏，W5MvoHost 仍挂旧 UI.mvoCard。[work5.js](src/stores/work5.js) hydrate 幂等修复 5 章/PEST/SWOT/STP/4P/4C/pTable；聚合、自动同步、AI 润色/起草仍复用 runtime Work5.*，组件只经 runRuntimeTask / 具名 action 调用，完成后 rehydrate。[w5-bridge.js](src/bridges/w5-bridge.js) 挂载后调 UI.mountMark；「去 Work N」回链与成稿检查按钮只用 router.push({query})；Work5.autoSync 包成 store action 边界并 rehydrate。**成稿检查缺失项**：Work5.upstreamStatus() 每项返回 firstStep 与 missing；W5Readiness 的「去完成」必须跳 firstStep（不是该坊第一步），按钮后显示「缺少：…」、title 列全部未通过检查。

**W5 PDF DOM 契约不变**：Vue 章节必须继续输出 5 个 .chapter、.fourp-table、.channel-tree-svg、.budget-row、3 个 .detail-layer 与 [contenteditable] 正文。PdfExport.clonePlanHtml 依赖这些选择器，并会移除按钮、.ai-actions、toolbar、readiness、provenance、synced badge。不要把正文改成 textarea 或把证据块搬出章节 DOM。

**W5 正文的内凹皮肤**：可编辑区是 contenteditable；只有四类正文块（.chapter-text / .four-text / .stp-text / .pest-text）带 .ctl-inset（[controls/inset.css](src/components/controls/inset.css)）：paper-2 内凹 + --radius-card，聚焦转白 + 7px 蓝圈 + scale(1.01)。SWOT 与 PEST 同方案：内凹挂在容纳条目的 .items 容器上（四象限各一块），容器不可聚焦，用 :is(:hover,:focus-within) 点亮、不做 scale。pTable 单元格（.w5-cell-edit）**不要套**——尺寸小会碎。这些类名会跟 clonePlanHtml 进 PDF，控件里带 @media print 还原：正文块与 .items 容器无底无阴影无圆角无内边距，.chapter-text 还原 2px accent 竖线 + paper 底。#steps5 .w5-editable 的默认聚焦仍在 w5.css；.smile-conclusion-card:focus-within 另有语义，不要套成 soft 模板。

**W5 润色 loading**：只有 W5 的润色任务使用 data-hamster-loader="true"（全文/4P/单章润色）；其他摘要仍用小型 loader。被点击 primary 按钮展开为非模态毛玻璃任务条，运行期间 margin-bottom:-58px + z-index:12 浮在后续正文之上；玻璃 linear-gradient(rgba(255,255,255,.74) → rgba(244,249,254,.5)) + backdrop-filter: blur(28px) saturate(1.55) brightness(1.04)，边缘白高光描边 + inset 0 0 0 1px rgba(26,26,26,.07)，投影 0 18px 40px rgba(26,26,26,.18)；480ms 收尾态沿用同一材质（margin-bottom:-42px），@supports not (backdrop-filter) 回退不透明白底。仓鼠保留附件橙/暖粉/金属灰原色，跑轮 1.3s。整条正文不响应暂停，只有显式「暂停/继续/中止」按钮可操作；多单元显示真实 done/total 进度线与当前章节，单章不显示伪进度；prefers-reduced-motion 下仓鼠和滚轮静止。Runner 契约 setUnit() 与 finish({outcome,delay})，不要把这个 loader 扩散到 W1–W4。

## 控件层（components/controls/，一个类别一个文件）

新控件必须放这里，不要再往各坊 CSS 里复制皮肤。已落地：input.css（soft 模板：2px 透明描边 / --radius-control / paper-2 底 / hover-focus 蓝边 + 7px 光圈 / 占位符；W2 权重列 1px 可见描边 + 3px 光圈紧凑变体；对抗 #steps1 专则的 !important 升级站点）、button.css（.w2-btn / .w4-btn / .metrics-btn / .survey-btn / .analysis-btn 基底 + :hover/:focus-visible/--primary/--danger/--small）、checkbox.css（28px 擦入式绿勾模板）、四个 Vue 原子件 select.vue / toggle.vue / bin.vue / rail.vue（经 index.js 以原名导出，调用方只认 barrel）、window.vue+window.css（MacWindow）、inset.css（.ctl-inset，W1.8 与 W5 正文共用，含 print 还原）、ai-draft-button.css（19 处复用的圆形展开 AI 按钮）、choice-grid.vue+choice-grid.css（类名保留 w4-choice*）、disclosure.vue+disclosure.css（类名保留 w3-docs* 供 caseLock 豁免）、card.css（.sbu-cards/.sbu-card/.sbu-card-head/-num/-meta 卡壳与卡头，89 处调用不变）、range.css + [range-bridge.js](src/bridges/range-bridge.js)（全站 input[type=range] 绿色填充轨道，进度写成内联 --range-progress，input/change/focusin/MutationObserver/设置弹层 class 变化都重算；不要退回 accent-color，也不要把填充色抄回各坊 CSS；range.css 在 styles/index.css 里紧跟 input.css，已登记 controls-layer.test.js）、bar.css / tab.css / labels.css / table.css / loader.css（2026-12-03 落地：labels/bar/table 紧跟 core.css，tab.css 占据原 tabs.css 位置且 chrome 块必须排在文件最前，loader.css 跟在 ai-draft.css 之后）。

控件 CSS 加载位置不可挪：input.css / button.css 紧跟 soft.css、早于所有 workshop 文件，checkbox.css 必须最后。.w5-btn 是叠在 button.primary / button.ghost 上的修饰层，不要塞进按钮基底（会给墨底按钮加描边）。新增选择器**必须用逗号列表**：:is() 的优先级取整组参数最高那条，会把 .w4-cell-input(0,1,0) 抬到压过 core 的 table.data input(0,1,2)；danger 的 hover 还要带 button. 前缀，才压得过 interaction.css 的 button:not(:disabled):hover(0,2,1)。仍留在原处、不要误迁：core 的打印规则（#printRoot ...）、chrome.css 的 .sbu-chip.on 选中态组、interaction.css 的 .chip button.danger/delete-control、w5.css 的仓鼠任务条（#steps5 作用域）、各坊文件里的表格与语义 tag 皮肤。各坊文件只保留有意差异（letter-spacing、line-height、text-transform、transition 时长、:active 按压、禁用档、密度尺寸），被替换的声明在原文件按「旧方案」注释保留。迁移保持类名与规则文本不变，落地前用「分类规则序列对比」证明层叠等价。回归 tests/controls-layer.test.js。

**checkbox 统一模板**：W1–W5 的实际 checkbox 统一用 [checkbox.css](src/components/controls/checkbox.css) 的 28px 擦入式绿勾模板；原生 input[type=checkbox] 仍是唯一状态源。W4ChoiceGrid / W4DataTable 已带独立视觉 sibling 时复用 sibling。.toggle-input、.w3-docs-check 和 radio 明确排除。**唯一例外**：#steps4 .w4-choice input[type=radio] 已并入同一选择器组（2026-12-05 统一 4.3 radio 卡与 checkbox 卡勾选外观），新增 radio 卡仍按默认排除。

## 弹层与确认卡

危险操作确认框 [popup.vue](src/components/controls/popup.vue) + popup.css（2026-12-02 重做）：警示图标牌（--color-warn-soft 圆底 + warn 三角）+ 居中标题/说明 + 竖排全宽按钮；破坏性动作在上、取消在下，data-default-action 仍落在 value == null 的动作上（开场焦点不在删除键）。设置面板三处确认（覆盖 Key、清除 Key、测试前对账）走 Interaction.confirm/choose；测试前那条是双选项，Esc·遮罩·取消都等于不测试。InteractionOverlay 只保留 backdrop、焦点陷阱、Esc/遮罩关闭与事件，不要把这些逻辑搬进 popup.vue。实心 warn 删除键 hover 用 inset 0 0 0 999px 压暗。interaction-vue.test.js 按按钮文本定位，不要恢复位置断言。

设置 / 历史 / PDF 三个 shell 弹层共用外壳 [modal.vue](src/components/controls/modal.vue)（样式也在 popup.css）：标题 + 圆角关闭键 + 可滚动内容区。根节点**必须保留 .modal**（既有选择器按它取皮肤），关闭键**必须保留 .modal-close**（测试与运行时按它查）。内容区 id/class 由各弹层自己负责，外壳不得包一层重置。外壳样式全部用双类名（.modal.ctl-modal）压过 core，不依赖加载顺序。设置弹层「保存」是控件层墨底主按钮（settings-modal.css 里旧绿色方案注释保留，主按钮规则必须写在 :not(.modal-close) 通用规则之后——特异性相同，靠顺序取胜）。

## 外壳杂项桥

业务三问的 不/是 分段控件由 [controls/toggle.vue](src/components/controls/toggle.vue) + [toggle-bridge.js](src/bridges/toggle-bridge.js) 换成 switch；**隐藏的 .sbu-seg 两个按钮仍是唯一状态源**（tq、status、verdict、autosave 都挂在它们的 click 上），switch 只代理点击；不要删这两个按钮或改它们的 click 语义。

步间 / 跨坊 CTA 的 pill + 圆形箭头由 [cta-bridge.js](src/bridges/cta-bridge.js) 包装 UI.stepNextCta / UI.nextWorkCta：只改按钮内容和 class，**onclick 与 MVO 闸门仍由原函数持有**。仅由 Vue 外壳安装。

设置里的厂商下拉由 [provider-select-bridge.js](src/bridges/provider-select-bridge.js) 用 SelectMenu 接管，**隐藏的 #setProvider 原生 select 仍是 Settings 的状态源**；Settings._markOptions() 写入的 ✓ 会被解析为 configured。配置勾的位置：厂商标签右侧的模板 checkbox 勾（擦除动画仅在配置状态变化时播放）。不要删除原生 select 或改它的 option value。

「消息设置」面板内容由 docs/lib/ai_context.js 的 mountSettings() 生成，**内容与行为不要改**；软/圆角视觉由 [ai-settings.css](src/styles/ai-settings.css) 覆盖（加载于 ai-draft.css 之后）。面板 checkbox 走 checkbox.css 的 28px 绿勾模板（不是 ai-draft.css，也没有蓝底白勾方案），原生 checked 仍是唯一状态源，不要改 ai_context.js 的 DOM 契约。W1 环境步的 AI 起草岛在 onMounted 就调一次 Work1._ctx 挂载面板（默认收起、未点生成也可见），点击时复用同一 buildPrompt，不要再在 click 里重复调用 _ctx。

## 视觉回归纪律

改按钮、tab、勾选或 icon action 时必须实测 hover：顶部/子步 tab 用滑块预览，danger 按钮用 paper-2 底且保留警示色，勾选模板用 focus-soft 光圈，bin 删除用红底掀盖；不要只改 border: none 元素的 border-color 当成可见反馈。#steps3–#steps4 的 .field 输入模板在 [workshop-fields.css](src/styles/workshop-fields.css)。新 token 用 --color-ai-adopted-fill/rule（W4 narrative 卡淡纸绿底 + 深绿 3px 条），不要在组件里写 #f0f7f0 / #2c6e2c。删除类点击目标 ≥24×24（.chip button 与 .w4-tag-remove 已放大；新增删除按钮同办）。hover 不位移：撤销条 / notice 的 :hover 只保留 inset 压暗 + --shadow-card。蓝勾皮肤（#2196f3/#1976d2 的 :checked）已删除干净，勾选外观唯一来源是 checkbox.css 绿模板。Runner 重挂载回接只有一个入口：Runner.reattachAfterRemount()（同一 #stepsN + 同一原始标题找回替身按钮并 attachButton），各坊不要自己写 onMounted 回接。

## 本步流程左栏（scoped 例外）

「本步流程」左栏（[controls/rail.vue](src/components/controls/rail.vue) + [stepper-bridge.js](src/bridges/stepper-bridge.js)，W1–W4，W5 不挂）是 design.md 的 scoped 例外（模板视觉），不要扩散到其他页面；全站换肤是迁移完成后的独立项目。
