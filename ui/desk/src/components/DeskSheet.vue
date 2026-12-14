<script setup>
// 两张纸共用外框。收起时保留 iframe，回来看时滑块和练习草稿都在。
defineProps({ open: Boolean, kind: String, title: String, closeLabel: String, done: Boolean });
defineEmits(["close"]);
</script>

<template>
  <div class="desk-overlay" :hidden="!open" role="dialog" aria-modal="true">
    <div class="sheet">
      <div class="sheet-bar">
        <span class="kicker">{{ kind }}</span><b :title="title">{{ title }}</b>
        <slot name="actions" />
        <button class="desk-close" :class="{ done }" type="button" @click="$emit('close')">{{ closeLabel }}</button>
      </div>
      <slot />
    </div>
  </div>
</template>
