<script setup>
import { h, nextTick, onBeforeUnmount, onMounted, ref, render as renderVNode, watch } from 'vue'
import { SummaryChevron } from '../../components/controls'

const props = defineProps({
  method: { type: String, required: true },
  revision: { type: Number, default: 0 },
})

const host = ref(null)
let chevronHosts = []

function clearChevrons() {
  chevronHosts.forEach(holder => renderVNode(null, holder))
  chevronHosts = []
}

function render() {
  if (!host.value) return
  clearChevrons()
  host.value.innerHTML = ''
  const renderer = window.Work5?.[props.method]
  if (typeof renderer === 'function') renderer(host.value)
  /* runtime renderer 产出的 <details>（如收敛权重 / 主题词表明细层）同样换成
     默认右 / 展开下 chevron，与 Vue 里的折叠行一致。 */
  host.value.querySelectorAll('details > summary').forEach(summary => {
    summary.parentElement?.classList.add('ctl-details')
    const holder = document.createElement('span')
    summary.prepend(holder)
    renderVNode(h(SummaryChevron), holder)
    chevronHosts.push(holder)
  })
}

onMounted(() => nextTick(render))
watch(() => [props.method, props.revision], () => nextTick(render))
onBeforeUnmount(() => {
  clearChevrons()
  if (host.value) host.value.innerHTML = ''
})
</script>

<template>
  <div ref="host" class="w5-evidence-island" :data-method="method"></div>
</template>
