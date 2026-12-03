<script setup>
// 得星动效：一颗大星星在屏幕中间放大、闪一闪，再沿弧线飞到地图上那一关对应的星星位置落下去
import { ref } from "vue";

const show = ref(false), label = ref(""), star = ref(null), layer = ref(null);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const SIZE = 120;

/**
 * 播一颗星。target()：每次调用都返回目标星星此刻在屏幕上的位置（getBoundingClientRect）——
 * 飞的过程中每一帧都重新量，地图还在滑也能正好落在那颗星上。first：这一关的第一颗（放大、停留久一点）。
 * 返回的 Promise 在星星落到位置时完成。
 */
async function play({ target, text, first = true }) {
  label.value = text || "";
  show.value = true;
  await new Promise((r) => requestAnimationFrame(r));
  const el = star.value, cx = window.innerWidth / 2, cy = window.innerHeight * 0.42;
  el.style.left = cx - SIZE / 2 + "px"; el.style.top = cy - SIZE / 2 + "px";
  el.style.transform = "";

  // 1. 冒出来：从小到大，转一下，四周的小星星闪开
  layer.value.classList.add("burst");
  await el.animate([
    { transform: "scale(0) rotate(-120deg)", opacity: 0 },
    { transform: "scale(1.3) rotate(12deg)", opacity: 1, offset: 0.65 },
    { transform: "scale(1) rotate(0deg)", opacity: 1 },
  ], { duration: first ? 620 : 380, easing: "cubic-bezier(.2,.9,.3,1.2)" }).finished;
  await wait(first ? 650 : 150);

  // 2. 飞过去：沿弧线缩小。终点每一帧现量，保证落在那颗星的正中
  layer.value.classList.remove("burst");
  layer.value.classList.add("leave");
  const DUR = 760, t0 = performance.now();
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  await new Promise((done) => {
    function frame(now) {
      const t = Math.min(1, (now - t0) / DUR), e = ease(t);
      const r = target && target();
      const ex = r ? r.left + r.width / 2 : cx, ey = r ? r.top + r.height / 2 : -60;
      const es = r ? Math.max(0.08, r.width / SIZE) : 0.2;
      // 二次贝塞尔：起点（屏幕中间）→ 往上拱的控制点 → 终点（目标星星）
      const mx = (cx + ex) / 2, my = Math.min(cy, ey) - 110;
      const x = (1 - e) * (1 - e) * cx + 2 * (1 - e) * e * mx + e * e * ex;
      const y = (1 - e) * (1 - e) * cy + 2 * (1 - e) * e * my + e * e * ey;
      const s = 1 + (es - 1) * e;
      el.style.transform = `translate(${x - cx}px, ${y - cy}px) scale(${s}) rotate(${360 * e}deg)`;
      if (t < 1) requestAnimationFrame(frame); else done();
    }
    requestAnimationFrame(frame);
  });
  show.value = false;
  el.style.transform = "";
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
