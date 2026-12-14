<script setup>
// 页面太窄（右侧面板被压得太窄）时盖一层：动画演示把面板往左拉宽，宽度够了自动消失，才能接着点。
import { onBeforeUnmount, onMounted, ref } from "vue";
import { LOGO } from "../bridge.js";

const MIN_WIDTH = 600;   // 再窄地图就挤了（用户定的）

const props = defineProps({ inPanel: Boolean });
const width = ref(window.innerWidth);
const update = () => { width.value = window.innerWidth; };
onMounted(() => window.addEventListener("resize", update));
onBeforeUnmount(() => window.removeEventListener("resize", update));
</script>

<template>
  <div v-if="width < MIN_WIDTH" class="narrow" role="alertdialog" aria-label="页面太窄，请拉宽">
    <div class="narrow-art" aria-hidden="true">
      <div class="na-panel">
        <i class="na-edge"></i>
        <span class="na-arrow">
          <svg viewBox="0 0 40 20"><path d="M38 10H5M12 3 4 10l8 7" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="square" /></svg>
        </span>
        <span class="na-line"></span><span class="na-line short"></span><span class="na-line"></span>
      </div>
    </div>
    <h3>页面有点窄</h3>
    <p v-if="inPanel">把右侧面板的<b>左边</b>往左拖，拉宽一点，地图就能接着用了。</p>
    <p v-else>把浏览器窗口拉宽一点，地图就能接着用了。</p>
    <small>现在 {{ width }} · 至少 {{ MIN_WIDTH }}</small>
    <slot />
    <div class="narrow-brand"><img :src="LOGO" alt="">小高老师 · AI 自学 skill</div>
  </div>
</template>
