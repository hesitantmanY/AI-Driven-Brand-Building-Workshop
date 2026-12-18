<script setup>
import { ChevronDown, ChevronRight } from '@lucide/vue'

/* SummaryChevron — 原生 <details>/<summary> 的统一箭头（2026-12-17）。
   放进 <summary> 开头、details 带 ctl-details 类后，浏览器默认三角被隐藏：
   默认态右箭头、展开态下箭头（Lucide ChevronRight / ChevronDown）。 */
</script>

<template>
  <span class="ctl-summary-chevron" aria-hidden="true">
    <ChevronRight class="chevron-right" :size="12" />
    <ChevronDown class="chevron-down" :size="12" />
  </span>
</template>