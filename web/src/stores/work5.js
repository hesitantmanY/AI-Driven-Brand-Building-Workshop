import { defineStore } from 'pinia'
import { reactive, ref } from 'vue'

const isObject = value => !!value && typeof value === 'object' && !Array.isArray(value)
const text = value => String(value == null ? '' : value)

const SWOT_KEYS = ['strengths', 'weaknesses', 'opportunities', 'threats']
const PEST_KEYS = ['political', 'economic', 'social', 'technological']
const STP_KEYS = ['segmentation', 'targeting', 'positioning']
const MIX_KEYS = [
  'route', 'product', 'price', 'place', 'promotion',
  'customerValue', 'customerCost', 'convenience', 'communication',
  'reactionMechanism',
]
const PT_KEYS = ['product', 'price', 'place', 'promotion']
const PT_FIELDS = ['core', 'actions', 'nums']

/* W5 清洗规则（粗体标记、SWOT 垃圾项、pTable 形状）只在 runtime 的
   Work5.repair* / _stripBold / _swotGarbage 实现一次；store 的 hydrate 与 actions
   都委托过去。runtime 缺失时退化为「不清洗」，不复制第二份规则。 */
const stripBold = value => (typeof window.Work5?._stripBold === 'function'
  ? window.Work5._stripBold(value)
  : text(value))
const swotGarbage = value => (typeof window.Work5?._swotGarbage === 'function'
  ? !!window.Work5._swotGarbage(value)
  : false)

function normalize(slice) {
  if (!isObject(slice)) slice = {}

  // 归一化单一出处：加载期 _entryHeal 与这里都调 Work5.repair。
  if (typeof window.Work5?.repair === 'function') {
    try { window.Work5.repair(slice) } catch (_) { /* runtime 缺失时只补容器 */ }
  }

  if (slice.lastAggregated != null) slice.lastAggregated = text(slice.lastAggregated)
  else slice.lastAggregated = null
  if (!isObject(slice.syncedValues)) slice.syncedValues = {}

  return slice
}

export const useWork5Store = defineStore('work5', () => {
  const data = reactive({})
  const revision = ref(0)
  let liveSlice = null

  function bumpRevision() {
    revision.value++
  }

  function save() {
    bumpRevision()
    if (typeof window.autosave === 'function') window.autosave()
    window.App?.updateSummary?.()
  }

  function hydrate(next) {
    const slice = normalize(next || {})
    liveSlice = slice
    Object.keys(data).forEach(key => {
      if (!(key in slice)) delete data[key]
    })
    Object.assign(data, slice)
    bumpRevision()
    return data
  }

  function setChapterField(key, value) {
    if (!['ch1_business', 'ch5_outlook'].includes(key)) return false
    const next = stripBold(value)
    data[key] = next
    if (liveSlice) liveSlice[key] = next
    save()
    return true
  }

  function setPestField(key, value) {
    if (!PEST_KEYS.includes(key) || !data.ch2_environment) return false
    data.ch2_environment[key] = stripBold(value)
    save()
    return true
  }

  function setSwotItem(key, index, value) {
    const row = data.ch2_environment?.[key]?.[index]
    if (!SWOT_KEYS.includes(key) || row == null) return false
    const next = stripBold(value)
    if (swotGarbage(next)) data.ch2_environment[key].splice(index, 1)
    else data.ch2_environment[key][index] = next
    save()
    return true
  }

  function addSwotItem(key, value) {
    if (!SWOT_KEYS.includes(key)) return -1
    const next = stripBold(value)
    if (swotGarbage(next)) return -1
    if (!Array.isArray(data.ch2_environment[key])) data.ch2_environment[key] = []
    data.ch2_environment[key].push(next)
    save()
    return data.ch2_environment[key].length - 1
  }

  function setStpField(key, value) {
    if (!STP_KEYS.includes(key) || !data.ch3_strategy) return false
    data.ch3_strategy[key] = stripBold(value)
    save()
    return true
  }

  function setMixField(key, value) {
    if (!MIX_KEYS.includes(key) || !data.ch4_mix) return false
    data.ch4_mix[key] = stripBold(value)
    save()
    return true
  }

  function setReactionMechanism(value) {
    return setMixField('reactionMechanism', value)
  }

  function setPTableField(mixKey, field, value) {
    const row = data.ch4_mix?.pTable?.[mixKey]
    if (!row || !PT_FIELDS.includes(field)) return false
    row[field] = text(value)
    save()
    return true
  }

  async function runRuntimeTask(name, ...args) {
    const service = window.Work5?.[name]
    if (typeof service !== 'function') return undefined
    try {
      return await service(...args)
    } finally {
      const current = window.__gbw?.getState?.()?.work5 || liveSlice
      if (current) hydrate(current)
      else bumpRevision()
    }
  }

  const aggregateAll = () => runRuntimeTask('aggregateAll')
  const aggregateCh1 = force => runRuntimeTask('aggregateCh1', force)
  const aiPolish = (field, label, button) => runRuntimeTask('aiPolish', field, label, button)
  const importPest = () => runRuntimeTask('importPestFromWork1')
  const aiSwot = button => runRuntimeTask('aiSwot', button)
  const importTargeting = () => runRuntimeTask('importTargeting')
  const importPositioning = () => runRuntimeTask('importPositioning')
  const import4P = () => runRuntimeTask('import4P')
  const aiPolish4P = button => runRuntimeTask('aiPolish4P', button)
  const aiSummary4P = button => runRuntimeTask('aiSummary4P', button)
  const convert4C = button => runRuntimeTask('convert4C', button)
  const aiReaction = button => runRuntimeTask('aiReaction', button)
  const aiPolishAll = button => runRuntimeTask('aiPolishAll', button)
  const aiOutlook = button => runRuntimeTask('aiOutlook', button)

  return {
    data,
    revision,
    hydrate,
    save,
    setChapterField,
    setPestField,
    setSwotItem,
    addSwotItem,
    setStpField,
    setMixField,
    setReactionMechanism,
    setPTableField,
    runRuntimeTask,
    aggregateAll,
    aggregateCh1,
    aiPolish,
    importPest,
    aiSwot,
    importTargeting,
    importPositioning,
    import4P,
    aiPolish4P,
    aiSummary4P,
    convert4C,
    aiReaction,
    aiPolishAll,
    aiOutlook,
    liveSlice: () => liveSlice,
  }
})
