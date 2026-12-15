<script setup>
// 单元地图：一个单元一张图，单元里所有知识点都在上面；关卡多就在地图里上下滚
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { CN } from "../core.js";
import { LOGO, bgInfo, probeImg, sceneImg, sendOrCopy } from "../bridge.js";
import { C, FOOT, renderUnitMap } from "../mapRender.js";

// room：地图底下浮着的按钮那一行的高度（App 量好传进来），画关卡时在底下让出来
const props = defineProps({ core: Object, view: Object, waiting: String, waitPhase: String, grow: Object, guide: Object, room: { type: Number, default: 0 } });
const emit = defineEmits(["select", "jump", "blank", "drawn"]);

const box = ref(null), inner = ref(null);
const size = ref({ w: 900, h: 520 });

const book = computed(() => props.core.DATA[props.view.book]);
const ci = computed(() => book.value.chapters.findIndex((c) => c.id === props.view.chapter));
const ch = computed(() => book.value.chapters[ci.value]);
// 这一章的背景图：加载得了才用（拿到宽高比），否则画线稿
const bg = computed(() => {
  const src = sceneImg(props.core.XG, Math.max(0, ci.value));
  probeImg(src);
  const info = bgInfo[src];
  return info && info.ok ? { src, ratio: info.ratio } : null;
});
const tu = computed(() => (ch.value ? props.core.tally(ch.value.stages) : { done: 0, total: 0 }));

// 有浮着的按钮时：按钮占图例那一行（图例和角标先收起来），地图的可视区（连同能上下滚的部分）停在按钮上面，
// 关卡按这个高度画；地图框太矮、按最小比例画要滚动时，滚到底关卡也不会钻到按钮底下
const reserve = computed(() => (props.room ? props.room + 18 : 0));
const map = computed(() => {
  if (!ch.value || !ch.value.stages.length) return null;
  return renderUnitMap({
    core: props.core, ch: ch.value, bookId: props.view.book, sel: props.view.sel, waiting: props.waiting, waitPhase: props.waitPhase, grow: props.grow, guide: props.guide,
    boxW: size.value.w, boxH: reserve.value ? size.value.h - titleH() - reserve.value + FOOT : size.value.h - titleH(), sceneIndex: ci.value, bg: bg.value,
  });
});

// 地图上面标题栏的高度（和 desk.css 一致：竖屏 54，其余 60）
const titleH = () => (document.documentElement.getAttribute("data-shape") === "tall" ? 54 : 60);

// 地图是一行：关卡多就在地图里左右滑
let scrolledTo = "";
function fit() {
  const m = map.value, el = inner.value;
  if (!m || !el) return;
  const svg = el.querySelector("svg.map");
  if (!svg) return;
  // 一行排开：按算好的比例定大小（放得下就居中）；第一次打开这个单元时滑到「我在这」（没有就滑到第一个能挑战的关）
  svg.style.width = m.W * m.scale + "px"; svg.style.height = m.H * m.scale + "px";
  const key = props.view.book + "/" + props.view.chapter;
  if (key !== scrolledTo) {
    scrolledTo = key;
    el.scrollLeft = 0;
    const target = el.querySelector(".stage.sel") || el.querySelector(".bob") || (el.querySelector(".stage .pulse") || {}).parentNode;
    if (m.scroll && target && target.getBoundingClientRect) {
      const r = target.getBoundingClientRect(), box = el.getBoundingClientRect();
      el.scrollLeft = Math.max(0, r.left + r.width / 2 - box.left - el.clientWidth / 2);
    }
  }
  emit("drawn");
}
watch(map, () => nextTick(fit), { flush: "post" });

// 地图框的大小会变（窗口、版式、竖屏时详情卡片）：框变了就重画
let timer = 0;
function measure(delay) {
  clearTimeout(timer);
  timer = setTimeout(() => {
    const b = box.value;
    if (!b) return;
    const w = b.clientWidth || 900, h = b.clientHeight || 520;
    if (w !== size.value.w || h !== size.value.h) size.value = { w, h };
  }, delay);
}
let ro = null;
const onResize = () => measure(120);
const onShape = () => measure(30);
onMounted(() => {
  measure(0);
  window.addEventListener("resize", onResize);
  window.addEventListener("xg:shape", onShape);
  if (window.ResizeObserver) { ro = new ResizeObserver(() => measure(80)); ro.observe(box.value); }
  nextTick(fit);
});
onBeforeUnmount(() => {
  window.removeEventListener("resize", onResize);
  window.removeEventListener("xg:shape", onShape);
  if (ro) ro.disconnect();
});

// 地图里的点击：关卡、通往以后的路牌、空白处（收起详情）
function onClick(e) {
  const j = e.target.closest("[data-jump-ch]");
  if (j) { emit("jump", j.dataset.jumpCh, null, j.dataset.jumpBook); return; }
  const s = e.target.closest(".stage");
  if (s) { emit("select", s.dataset.id); return; }
  if (!e.target.closest("button, a, .map-title, .legend, .brand-foot")) emit("blank");
}
function onKey(e) {
  const s = e.target.closest && e.target.closest(".stage, .jump");
  if (!s || (e.key !== "Enter" && e.key !== " ")) return;
  e.preventDefault();
  if (s.classList.contains("jump")) emit("jump", s.dataset.jumpCh, null, s.dataset.jumpBook);
  else emit("select", s.dataset.id);
}

// 「学这个单元」：右侧面板里直接发到对话，网页文件里复制
const unitBtn = ref({ label: "", done: false, busy: false });
watch(() => [props.view.book, props.view.chapter, props.core], () => { unitBtn.value = { label: "", done: false, busy: false }; });
async function learnUnit() {
  unitBtn.value.busy = true;
  const r = await sendOrCopy(props.core.inPanel, props.core.unitPrompt(ch.value), {
    what: "学这个单元", sent: "已发给小高老师", copied: "已复制，去对话粘贴", copyFailed: "没复制成功，请手动复制",
    failCopied: "没发出去，已复制，去对话粘贴", failManual: "没发出去，请手动复制",
  });
  unitBtn.value = { label: r.label, done: r.done, busy: false };
}

const legend = [
  [C.yellow, C.navy, "已完成"], ["#fff1b8", C.navy, "默认已会"], [C.navy, C.navy, "正在学"],
  [C.white, C.navy, "可以挑战"], [C.paperDeep, C.line, "还没解锁"],
];
// 得星动效用：把某一关滑到地图中间；拿第 k 颗星在屏幕上的位置；星星落下时点亮它
function reveal(id) {
  const el = inner.value, node = el && el.querySelector('.stage[data-id="' + CSS.escape(id) + '"]');
  if (!el || !node) return Promise.resolve(false);
  const r = node.getBoundingClientRect(), b = el.getBoundingClientRect();
  const left = el.scrollLeft + r.left + r.width / 2 - b.left - el.clientWidth / 2;
  if (Math.abs(left - el.scrollLeft) > 4) el.scrollTo({ left: Math.max(0, left), behavior: "smooth" });
  // 等滑动真的停下来（连续几帧位置不变，最多等 1.5 秒），星星再起飞
  return new Promise((ok) => {
    let last = -1, still = 0;
    const t0 = performance.now();
    (function check() {
      const pos = node.isConnected ? node.getBoundingClientRect().left : -2;
      still = Math.abs(pos - last) < 0.5 ? still + 1 : 0;
      last = pos;
      if (still >= 4 || performance.now() - t0 > 1500) ok(true); else requestAnimationFrame(check);
    })();
  });
}
// 引导：镜头从「出发」跟着画线走到那一关（和线画的时间一样长），不能滑就只等线画完
function follow(id) {
  const el = inner.value, node = el && el.querySelector('.stage[data-id="' + CSS.escape(id) + '"]');
  const ms = (map.value && map.value.guideMs) || 0;
  if (!el || !node) return Promise.resolve(false);
  fit();   // 刚换上带引导线的新地图，宽度还没定：先定好再量，不然量出来的位置不对
  const r = node.getBoundingClientRect(), b = el.getBoundingClientRect();
  const to = Math.max(0, el.scrollLeft + r.left + r.width / 2 - b.left - el.clientWidth / 2);
  const max = el.scrollWidth - el.clientWidth;
  el.scrollLeft = 0;
  const end = Math.min(max, to), t0 = performance.now(), dur = Math.max(400, ms);
  return new Promise((ok) => {
    (function step(now) {
      const k = Math.min(1, (now - t0) / dur), e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      if (end > 0) el.scrollLeft = end * e;
      if (k < 1) requestAnimationFrame(step); else ok(true);
    })(t0);
  });
}
function starEl(id, k) {
  return inner.value && inner.value.querySelector('.stage[data-id="' + CSS.escape(id) + '"] .st[data-k="' + k + '"]');
}
function starRect(id, k) { const e = starEl(id, k); return e ? e.getBoundingClientRect() : null; }
function lightStar(id, k) {
  const e = starEl(id, k);
  if (!e) return;
  e.setAttribute("fill", C.yellow); e.setAttribute("stroke", C.navy);
  e.classList.add("lit");
}
defineExpose({ box, inner, reveal, follow, starRect, lightStar });
</script>

<template>
  <div ref="box" class="mapbox" :class="{ scroll: map && map.scroll, 'with-actions': !!props.room }" @click="onClick" @keydown="onKey">
    <div v-if="!map" class="empty">这个单元还没有关卡</div>
    <template v-else>
      <div ref="inner" class="map-inner" :style="reserve ? { bottom: reserve + 'px' } : null" @scroll.passive="emit('drawn')" v-html="map.svg"></div>
      <div class="map-title">
        <span class="kicker">第{{ CN[ch.order - 1] }}单元</span><b>{{ ch.name }}</b>
        <span class="count"><em>{{ tu.done }}</em> / {{ tu.total }} 关</span>
        <button v-if="tu.done < tu.total" class="unit-go" :class="{ done: unitBtn.done }" type="button" :disabled="unitBtn.busy" @click="learnUnit">
          {{ unitBtn.label || (core.inPanel ? "学这个单元" : "复制：学这个单元") }}
        </button>
      </div>
      <div class="legend">
        <span v-for="l in legend" :key="l[2]"><svg viewBox="0 0 14 14"><circle cx="7" cy="7" r="5.5" :fill="l[0]" :stroke="l[1]" stroke-width="1.5"/></svg>{{ l[2] }}</span>
        <span>星星：讲过 · 练习通过 · 举一反三通过</span>
      </div>
      <div class="brand-foot"><img :src="LOGO" alt="">小高老师 · AI 自学 skill<span class="ver">{{ core.XG.version ? "v" + core.XG.version : "" }}</span></div>
    </template>
  </div>
</template>
