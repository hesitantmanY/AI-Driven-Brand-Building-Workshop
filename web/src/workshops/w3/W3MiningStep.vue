<script setup>
import { computed, ref } from 'vue'
import { DeleteBinButton, InfoTip, SummaryChevron } from '../../components/controls'
import { SelectMenu } from '../../components/controls'
import { useWork3Store } from '../../stores/work3'
import { Disclosure as W3DocsDisclosure } from '../../components/controls'
import W3MiningFreqChart from './W3MiningFreqChart.vue'
import W3MiningPainAi from './W3MiningPainAi.vue'
import W3MiningSimAi from './W3MiningSimAi.vue'
import W3TagEditor from './W3TagEditor.vue'

const store = useWork3Store()
const root = ref(null)
const ldaButton = ref(null)
const mining = computed(() => store.data.mining || {})
const painMap = computed(() => mining.value.painMap || [])
const scenarios = computed(() => store.data.scenarios || [])
const simCount = computed(() => (mining.value.simulatedDocuments || []).length)
const counts = computed(() => {
  void store.revision
  const Work3 = window.Work3
  if (typeof Work3?.corpusCounts === 'function') return Work3.corpusCounts()
  return { localReal: 0, simulated: 0, realUsed: 0, simulatedUsed: 0, total: 0, openAvailable: 0, openUsed: 0, themesAvailable: 0, themesUsed: 0 }
})
const simStatus = computed(() => {
  const Work3 = window.Work3
  if (typeof Work3?.simulatedStatus === 'function') return Work3.simulatedStatus()
  return simCount.value ? '模拟语料仍参与建模' : '当前无模拟语料'
})
const topicsView = computed(() => {
  void store.revision
  const topics = mining.value.topics || []
  const Work3 = window.Work3
  if (typeof Work3?.markEvidenceSources === 'function' && typeof Work3?.collectDocsLabeled === 'function') {
    return Work3.markEvidenceSources(topics, Work3.collectDocsLabeled())
  }
  return topics
})
const stale = computed(() => !!mining.value.ldaStale)

/* LDA 参数：给中文名 + 白话解释 + 默认值。原始参数名（passes / no_below…）
   对非建模背景的用户没有意义，数字框旁边必须写清「它在影响什么」。 */
const LDA_PARAMS = [
  { key: 'k', name: '主题数', hint: '想从语料里拆出几个主题。一般 3–8；不少于语料条数时主题会高度重叠、区分度变差。', min: 2, max: 15, step: 1 },
  { key: 'passes', name: '训练轮次', hint: '模型反复通读全部语料的次数。越多结果越稳，也越慢。一般 10–30。', min: 1, max: 50, step: 1 },
  { key: 'iterations', name: '优化步数', hint: '每一轮训练内部的迭代步数。越大越精细，也越慢。一般 50–200。', min: 10, max: 500, step: 10 },
  { key: 'no_below', name: '最少出现篇数', hint: '一个词至少要在这么多篇语料里出现过，才算主题词。调大＝只留专有词，调小＝主题更宽泛。一般 2–3。', min: 1, max: 20, step: 1 },
  { key: 'no_above', name: '最多出现占比', hint: '一个词最多能出现在多大比例的语料里。调小＝只留专有词，调大＝主题更宽泛。一般 0.4–0.6。', min: 0.1, max: 1, step: 0.05 }
]

/* 默认值单一出处：runtime 的 defaultData（docs/workshop3.js），不在组件里复写。 */
const defaultParams = computed(() => {
  const Work3 = window.Work3
  const d = (Work3 && typeof Work3.defaultData === 'function' ? Work3.defaultData().mining.ldaParams : null) || {}
  const cur = mining.value.ldaParams || {}
  const out = {}
  LDA_PARAMS.forEach(p => { out[p.key] = d[p.key] != null ? d[p.key] : (cur[p.key] != null ? cur[p.key] : null) })
  return out
})

/* ⓘ 提示：白话解释 + 默认值（默认值不进版面，悬停才看） */
function paramTip(p) {
  const d = defaultParams.value[p.key]
  return d == null ? p.hint : p.hint + '（默认 ' + d + '）'
}

function resetLdaParams() {
  const d = defaultParams.value
  let n = 0
  LDA_PARAMS.forEach(p => {
    if (d[p.key] == null) return
    if (store.setLdaParam(p.key, d[p.key])) n++
  })
  window.showToast?.(n ? '已恢复默认建模参数' : '默认参数读取失败')
}

const FREQUENCIES = [
  { value: '高', label: '高' },
  { value: '中', label: '中' },
  { value: '低', label: '低' },
]
const TYPES = [
  { value: '痛点', label: '痛点' },
  { value: '痒点', label: '痒点' },
]

function notifyChange() {
  root.value?.dispatchEvent(new Event('change', { bubbles: true }))
}

/* 旧分词口径的结果被清空后，只重建主题（不覆盖用户已整理的痛点地图）。
   runLDA 直接改 live slice，必须 rerender 让 Vue 切片重新 hydrate。 */
async function rerunLda() {
  const Work3 = window.Work3
  if (!Work3 || typeof Work3.runLDA !== 'function') {
    window.showToast?.('LDA 服务未就绪')
    return
  }
  const ok = await Work3.runLDA(ldaButton.value, false)
  Work3.rerender?.('mining')
  if (ok) window.showToast?.('主题建模完成')
}

function scenarioOptionsFor(pain) {
  const options = [
    { value: '', label: '—' },
    ...scenarios.value.map(scenario => ({ value: scenario.id, label: scenario.name || '未命名' })),
  ]
  if (pain.scenarioId && !scenarios.value.some(scenario => scenario.id === pain.scenarioId)) {
    options.push({ value: pain.scenarioId, label: '(已删除场景)' })
  }
  return options
}

function setPainField(index, key, value) {
  store.setPainField(index, key, value)
  notifyChange()
}

function removePain(index, event) {
  window.Work3?.removePain?.(index, event?.currentTarget)
}

function deletePainLabel(pain, index) {
  const Interaction = window.Interaction
  if (Interaction && typeof Interaction.deleteLabel === 'function') {
    return Interaction.deleteLabel('痛点', pain?.pain || '', index, painMap.value, item => item.pain)
  }
  return '删除痛点：' + (String(pain?.pain || '').trim() || `第 ${index + 1} 项`)
}

function removeSimulatedDoc(index, event) {
  window.Work3?.removeDocument?.('simulated', index, event?.currentTarget)
}

function clearSimulated(event) {
  window.Work3?.clearCorpus?.('simulated', event?.currentTarget)
}

function deleteSimulatedLabel(doc, index) {
  const Interaction = window.Interaction
  if (Interaction && typeof Interaction.deleteLabel === 'function') {
    return Interaction.deleteLabel('模拟语料', doc, index, mining.value.simulatedDocuments || [])
  }
  return '删除模拟语料：第 ' + (index + 1) + ' 条'
}

function addPain() {
  store.addPain()
  notifyChange()
}

function toggleFlag(key, event) {
  store.setMiningFlag(key, event.target.checked)
  notifyChange()
}
</script>

<template>
  <div ref="root" class="w3-mining">
    <div class="plate">
      <span class="plate-label">
        语料构成 · 本地真实 {{ counts.localReal }} 条 + 模拟 {{ counts.simulated }} 条（{{ simStatus }}）
      </span>
      <p class="hint">
        Work1 上游真实来源：开放题 {{ counts.openAvailable }} 条（{{ mining.includeWork1Open ? '按勾选纳入 ' + counts.openUsed + ' 条' : '未纳入' }}）；主题 {{ counts.themesAvailable }} 条（{{ mining.includeWork1Themes ? '按勾选纳入 ' + counts.themesUsed + ' 条' : '未纳入' }}）。当前实际纳入真实 {{ counts.realUsed }} 条 + 模拟 {{ counts.simulatedUsed }} 条，共 {{ counts.total }} 条。
      </p>
    </div>

    <W3MiningSimAi />

    <div v-if="simCount" class="plate w3-sim-card">
      <div class="w3-sim-card-head">
        <span class="plate-label">模拟语料（画像生成 {{ simCount }} 条）</span>
        <span class="tag">模拟</span>
        <label class="w3-check">
          <input
            type="checkbox"
            :checked="mining.includeSimulated !== false"
            @change="toggleFlag('includeSimulated', $event)"
          />
          建模时包含模拟语料（默认勾选，可取消）
        </label>
        <button type="button" class="ghost small danger" @click="clearSimulated">清空模拟语料</button>
      </div>
      <div class="w3-sim-list">
        <div v-for="(doc, index) in (mining.simulatedDocuments || []).slice(0, 50)" :key="index" class="w3-sim-row">
          <span class="mono w3-sim-index">#{{ index + 1 }}</span>
          <div class="w3-sim-text">{{ doc.slice(0, 180) }}{{ doc.length > 180 ? '…' : '' }}</div>
          <DeleteBinButton
            small
            :label="deleteSimulatedLabel(doc, index)"
            @trigger="removeSimulatedDoc(index, $event)"
          />
        </div>
        <p v-if="(mining.simulatedDocuments || []).length > 50" class="hint">
          还有 {{ mining.simulatedDocuments.length - 50 }} 条未显示
        </p>
      </div>
    </div>

    <div class="w3-mining-toggles">
      <label class="w3-check">
        <input
          type="checkbox"
          :checked="mining.includeWork1Open !== false"
          @change="toggleFlag('includeWork1Open', $event)"
        />
        包含 Work 1 开放题答案
      </label>
      <label class="w3-check">
        <input
          type="checkbox"
          :checked="mining.includeWork1Themes !== false"
          @change="toggleFlag('includeWork1Themes', $event)"
        />
        包含 Work 1 主题文本
      </label>
    </div>

    <details class="w3-lda-params ctl-details">
      <summary class="hint"><SummaryChevron />建模参数（一般不用改）</summary>
      <div class="param-list">
        <div v-for="p in LDA_PARAMS" :key="p.key" class="param-row">
          <div class="param-copy">
            <span class="param-name">{{ p.name }}</span>
            <InfoTip :text="paramTip(p)" :label="p.name" />
          </div>
          <div class="param-control">
            <input
              class="sbu-input"
              type="number"
              :min="p.min"
              :max="p.max"
              :step="p.step"
              :aria-label="p.name"
              :value="mining.ldaParams?.[p.key]"
              @input="store.setLdaParam(p.key, $event.target.value)"
            />
          </div>
        </div>
      </div>
      <div class="param-actions">
        <button type="button" class="ghost small" @click="resetLdaParams">恢复默认值</button>
      </div>
    </details>

    <div v-if="stale" class="warning w3-lda-stale">
      <p>
        旧分词口径的建模结果已清空（主题与词频不再展示），痛点地图保留。重新运行 LDA
        只重建主题，不会覆盖你已整理的痛点；仅重新生成语料不会重建主题。
      </p>
      <button
        ref="ldaButton"
        type="button"
        class="primary w3-lda-rerun"
        data-square-loader="true"
        @click="rerunLda"
      >重新运行 LDA 建模</button>
    </div>

    <W3MiningPainAi />

    <div v-if="mining.ldaError" class="warning warning--error">{{ mining.ldaError }}</div>

    <template v-if="mining.stats">
      <hr class="rule" />
      <h4>LDA 结果</h4>
      <p v-if="mining.corpusComposition" class="hint">
        实际建模语料构成：真实 {{ mining.corpusComposition.real }} 条（{{ mining.corpusComposition.total ? (mining.corpusComposition.real / mining.corpusComposition.total * 100).toFixed(1) : '0.0' }}%）+ 模拟 {{ mining.corpusComposition.simulated }} 条（{{ mining.corpusComposition.total ? (mining.corpusComposition.simulated / mining.corpusComposition.total * 100).toFixed(1) : '0.0' }}%），共 {{ mining.corpusComposition.total }} 条（分词：jieba，中文按词、英文按单词原样参与）
      </p>
      <div v-if="mining.ldaDegenerate" class="warning">
        主题数（K）不少于参与建模的文档数：LDA 退化，主题关键词大量重叠、占比严重失衡是正常现象。建议补充语料或调低 K。
      </div>
      <div
        v-if="mining._simulated || (mining.corpusComposition && mining.corpusComposition.simulated > 0)"
        class="w3-mining-badges"
      >
        <span v-if="mining._simulated" class="tag">模拟建模（LLM）</span>
        <span v-if="mining.corpusComposition && mining.corpusComposition.simulated > 0" class="tag">
          含模拟语料 {{ mining.corpusComposition.simulated }} 条
        </span>
      </div>
      <div class="grid4">
        <div class="card w3-stat-card">
          <div class="hint">原始文档</div>
          <div class="mono w3-stat-value">{{ mining.stats.raw_count ?? '—' }}</div>
        </div>
        <div class="card w3-stat-card">
          <div class="hint">有效文档</div>
          <div class="mono w3-stat-value">{{ mining.stats.valid_count ?? '—' }}</div>
        </div>
        <div class="card w3-stat-card">
          <div class="hint">总词数</div>
          <div class="mono w3-stat-value">{{ mining.stats.total_words ?? '—' }}</div>
        </div>
        <div class="card w3-stat-card">
          <div class="hint">词典大小</div>
          <div class="mono w3-stat-value">{{ mining.stats.vocab_size ?? '—' }}</div>
        </div>
        <div v-if="mining.stats.coherence != null" class="card w3-stat-card">
          <div class="hint">Coherence c_v</div>
          <div class="mono w3-stat-value">{{ mining.stats.coherence }}</div>
        </div>
      </div>

      <p v-if="mining._simulated" class="hint">离线模拟建模不提供词频统计（LLM 无法给出可信计数）。</p>
      <template v-else-if="(mining.wordFreqTop || []).length">
        <h5>Top 25 高频名词</h5>
        <W3MiningFreqChart :items="mining.wordFreqTop" />
      </template>

      <h5>{{ topicsView.length }} 个主题</h5>
      <div v-for="(topic, index) in topicsView" :key="topic.id ?? index" class="card w3-topic-card">
        <div class="w3-topic-head">
          <input
            class="w3-topic-label"
            :value="topic.label || ('主题 ' + (Number(topic.id) + 1))"
            @input="store.setTopicLabel(index, $event.target.value)"
          />
          <span class="tag">占比 {{ topic.share }}%</span>
        </div>
        <div class="chip-row w3-topic-keywords">
          <span v-for="keyword in (topic.keywords || []).slice(0, 10)" :key="keyword.word" class="chip">
            {{ keyword.word }} {{ Math.round(keyword.weight * 100) }}
          </span>
        </div>
        <W3DocsDisclosure
          v-if="(topic.representative_docs || []).length"
          summary="代表性文档"
        >
          <p v-for="(doc, index) in topic.representative_docs" :key="index" class="quote">{{ doc }}</p>
        </W3DocsDisclosure>
      </div>
    </template>

    <hr class="rule" />
    <h4>痛点地图</h4>
    <div v-if="painMap.length" class="table-wrap">
      <table class="data w3-pain-table w3-mining-pain-table">
        <colgroup>
          <col style="width: 19%" />
          <col style="width: 28%" />
          <col style="width: 8%" />
          <col style="width: 8%" />
          <col style="width: 14%" />
          <col style="width: 19%" />
          <col style="width: 44px" />
        </colgroup>
        <thead>
          <tr>
            <th>痛点/痒点</th>
            <th>证据</th>
            <th>频次</th>
            <th>类型</th>
            <th>场景</th>
            <th>对应需求</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(pain, index) in painMap" :key="pain.id">
            <td>
              <input
                :value="pain.pain || ''"
                placeholder="痛点 / 痒点（必填）"
                @input="store.setPainField(index, 'pain', $event.target.value)"
              />
            </td>
            <td>
              <textarea
                rows="2"
                :value="pain.evidence || ''"
                placeholder="证据：语料摘录 / 数据 / 观察"
                @input="store.setPainField(index, 'evidence', $event.target.value)"
              ></textarea>
            </td>
            <td>
              <SelectMenu
                :options="FREQUENCIES"
                :initial-value="pain.frequency || '中'"
                aria-label="频次"
                :on-select="value => setPainField(index, 'frequency', value)"
              />
            </td>
            <td>
              <SelectMenu
                :options="TYPES"
                :initial-value="pain.type || '痛点'"
                aria-label="类型"
                :on-select="value => setPainField(index, 'type', value)"
              />
            </td>
            <td>
              <SelectMenu
                :options="scenarioOptionsFor(pain)"
                :initial-value="pain.scenarioId || ''"
                placeholder="—"
                aria-label="场景"
                :on-select="value => setPainField(index, 'scenarioId', value)"
              />
            </td>
            <td>
              <W3TagEditor
                :items="pain.linkedNeeds || []"
                type="需求"
                :on-change="() => store.save()"
              />
            </td>
            <td class="w3-pain-delete">
              <DeleteBinButton
                small
                :label="deletePainLabel(pain, index)"
                @trigger="removePain(index, $event)"
              />
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <button type="button" class="w3-pain-add" @click="addPain">+ 添加痛点</button>
  </div>
</template>
