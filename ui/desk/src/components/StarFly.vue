<script setup>
// 得星动效：一颗大星星在屏幕中间放大、闪一闪，再沿弧线飞到地图上那一关对应的星星位置落下去
import { ref } from "vue";

const show = ref(false), label = ref(""), star = ref(null), layer = ref(null);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/**
 * 播一颗星。to：目标星星的屏幕位置（getBoundingClientRect）；first：这一关的第一颗（放大、停留久一点）。
 * 返回的 Promise 在星星落到位置时完成。
 */
async function play({ to, text, first = true }) {
  label.value = text || "";
  show.value = true;
  await new Promise((r) => requestAnimationFrame(r));
  const el = star.value, vw = window.innerWidth, vh = window.innerHeight, size = 120;
  const cx = vw / 2, cy = vh * 0.42;
  el.style.left = cx - size / 2 + "px"; el.style.top = cy - size / 2 + "px";

  // 1. 冒出来：从小到大，转一下，四周的小星星闪开
  layer.value.classList.add("burst");
  await el.animate([
    { transform: "scale(0) rotate(-120deg)", opacity: 0 },
    { transform: "scale(1.3) rotate(12deg)", opacity: 1, offset: 0.65 },
    { transform: "scale(1) rotate(0deg)", opacity: 1 },
  ], { duration: first ? 620 : 380, easing: "cubic-bezier(.2,.9,.3,1.2)", fill: "forwards" }).finished;
  await wait(first ? 650 : 150);

  // 2. 飞过去：沿弧线缩小，落到那一关的星星上
  layer.value.classList.remove("burst");
  layer.value.classList.add("leave");
  const tx = to ? to.left + to.width / 2 - cx : 0, ty = to ? to.top + to.height / 2 - cy : -vh;
  const s = to ? Math.max(0.08, to.width / size) : 0.2;
  await el.animate([
    { transform: "translate(0px, 0px) scale(1) rotate(0deg)" },
    { transform: `translate(${tx * 0.45}px, ${ty * 0.45 - 90}px) scale(${(1 + s) / 2}) rotate(160deg)`, offset: 0.5 },
    { transform: `translate(${tx}px, ${ty}px) scale(${s}) rotate(360deg)` },
  ], { duration: 720, easing: "cubic-bezier(.5,0,.3,1)", fill: "forwards" }).finished;
  show.value = false;
  layer.value.classList.remove("leave");
}
defineExpose({ play });
</script>

<template>
  <div ref="layer" class="starfly" :class="{ on: show }" aria-hidden="true">
    <div class="sf-dim"></div>
    <svg ref="star" class="sf-star" viewBox="0 0 24 24"><use href="#i-star" fill="#ffd447" stroke="#071a3a" stroke-width="1" /></svg>
    <div class="sf-sparks"><i v-for="k in 8" :key="k" :style="{ '--a': k * 45 + 'deg' }"></i></div>
    <div class="sf-label">{{ label }}</div>
  </div>
</template>
