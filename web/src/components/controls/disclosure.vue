<script setup>
import { ref } from 'vue'
import { ChevronDown, ChevronRight } from '@lucide/vue'

/* Disclosure — 折叠面板（3.2 代表性文档用的 chevron 模板，2026-11-29 用户提供）。
   隐藏 checkbox 是唯一状态源；展开/收起靠 :checked 兄弟选择器切换右侧/下侧箭头
   （Lucide ChevronRight / ChevronDown）。
   类名保留 w3-docs*：App.syncCaseLock 的 demo 豁免与既有测试按它匹配。 */
const props = defineProps({
  summary: { type: String, default: '' },
  startOpen: { type: Boolean, default: false },
})

const open = ref(props.startOpen)
</script>

<template>
  <div class="w3-docs">
    <label class="w3-docs-toggle">
      <input v-model="open" type="checkbox" class="w3-docs-check" />
      <span class="w3-docs-icon">
        <ChevronRight class="chevron-right" :size="11" />
        <ChevronDown class="chevron-down" :size="11" />
      </span>
      <span class="w3-docs-text">{{ summary }}</span>
    </label>
    <div v-show="open" class="w3-docs-body">
      <slot />
    </div>
  </div>
</template>
