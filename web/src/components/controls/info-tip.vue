<script setup>
/* ⓘ 说明提示：hover 或键盘聚焦图标时，在图标下方弹出白话解释。
   交互参照「图标 + 绝对定位浮层」的常见模式，视觉用本仓库的语言
   （纸底 + 墨边 + 控件圆角 + 浮层阴影），不引 Tailwind。
   浮层不设 pointer-events，避免挡住下面的按钮。 */
const props = defineProps({
  text: { type: String, default: '' },
  label: { type: String, default: '' },
})
</script>

<template>
  <span class="info-tip" tabindex="0" :aria-label="props.label || props.text">
    <svg
      class="info-tip-icon"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
    >
      <path d="M12 16v-4M12 8h.01M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" />
    </svg>
    <span class="info-tip-body" role="tooltip">{{ props.text }}</span>
  </span>
</template>
