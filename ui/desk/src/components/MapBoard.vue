<script setup>
// 单元地图：一个单元一张图，单元里所有知识点都在上面；关卡多就在地图里上下滚
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { CN } from "../core.js";
import { LOGO, imgOk, probeImg, sceneImg, sendOrCopy } from "../bridge.js";
import { MIN_SCALE, renderUnitMap, scene } from "../mapRender.js";

const props = defineProps({ core: Object, view: Object });
const emit = defineEmits(["select", "jump", "blank", "drawn"]);

const box = ref(null), inner = ref(null);
const size = ref({ w: 900, h: 520 });

const book = computed(() => props.core.DATA[props.view.book]);
const ci = computed(() => book.value.chapters.findIndex((c) => c.id === props.view.chapter));
const ch = computed(() => book.value.chapters[ci.value]);
const bg = computed(() => sceneImg(props.core.XG, ci.value));
const hasImg = computed(() => { probeImg(bg.value); return imgOk[bg.value] === true; });
const tu = computed(() => (ch.value ? props.core.tally(ch.value.stages) : { done: 0, total: 0 }));

const map = computed(() => {
  if (!ch.value || !ch.value.stages.length) return null;
  return renderUnitMap({
    core: props.core, ch: ch.value, bookId: props.view.book, sel: props.view.sel,
    boxW: size.value.w, boxH: size.value.h - 64, sceneIndex: ci.value, hasImg: hasImg.value,
  });
});

// 关卡太多、在地图里滚的时候：宽屏按地图框的实际宽度（扣掉滚动条）排满、只上下滚；窄屏排成一行、只左右滑
let scrolledTo = "";
function fit() {
  const m = map.value, el = inner.value;
  if (!m || !el) return;
  const svg = el.querySelector("svg.map");
  if (!svg) return;
  svg.style.width = ""; svg.style.height = "";
  if (m.dir === "x") {
    // 窄屏左右滑：按算好的比例定大小，第一次打开这个单元时滑到「我在这」（没有就滑到第一个能挑战的关）
    svg.style.width = m.W * m.scale + "px"; svg.style.height = m.H * m.scale + "px";
    const key = props.view.book + "/" + props.view.chapter;
    if (key !== scrolledTo) {
      scrolledTo = key;
      const target = el.querySelector(".stage.sel") || el.querySelector(".bob") || (el.querySelector(".stage .pulse") || {}).parentNode;
      if (target && target.getBoundingClientRect) {
        const r = target.getBoundingClientRect(), box = el.getBoundingClientRect();
        el.scrollLeft = Math.max(0, el.scrollLeft + r.left + r.width / 2 - box.left - el.clientWidth / 2);
      } else el.scrollLeft = 0;
    }
  } else if (m.scroll) {
    const fitW = el.clientWidth / m.W;
    if (fitW >= MIN_SCALE && fitW <= 1) { svg.style.width = "100%"; svg.style.height = "auto"; }
    else {
      const s = Math.max(MIN_SCALE, Math.min(1, m.scale));
      svg.style.width = m.W * s + "px"; svg.style.height = m.H * s + "px";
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
  ["#f2b33d", "#a86d06", "已完成"], ["#f7d88c", "#c99a2e", "默认已会"], ["#6c5ce7", "#3d32a8", "正在学"],
  ["#fff", "#6c5ce7", "可以挑战"], ["#cbc6bc", "#8d887e", "还没解锁"],
];
defineExpose({ box, inner });
</script>

<template>
  <div ref="box" class="mapbox" :class="{ scroll: map && map.scroll, 'scroll-x': map && map.dir === 'x' }"
       :style="{ backgroundColor: scene(Math.max(0, ci)).bg, backgroundImage: hasImg ? `url(&quot;${bg}&quot;)` : 'none' }"
       @click="onClick" @keydown="onKey">
    <div v-if="!map" class="empty">这个单元还没有关卡</div>
    <template v-else>
      <div ref="inner" class="map-inner" @scroll.passive="emit('drawn')" v-html="map.svg"></div>
      <div class="map-title">
        <small>第{{ CN[ch.order - 1] }}单元</small><b>{{ ch.name }}</b><span>{{ tu.done }} / {{ tu.total }} 关</span>
        <button v-if="tu.done < tu.total" class="unit-go" :class="{ done: unitBtn.done }" type="button" :disabled="unitBtn.busy" @click="learnUnit">
          {{ unitBtn.label || (core.inPanel ? "学这个单元" : "复制：学这个单元") }}
        </button>
      </div>
      <div class="legend">
        <span v-for="l in legend" :key="l[2]"><svg viewBox="0 0 14 14"><circle cx="7" cy="7" r="5.5" :fill="l[0]" :stroke="l[1]" stroke-width="2"/></svg>{{ l[2] }}</span>
        <span>星星：讲过 · 练习通过 · 举一反三通过</span>
      </div>
      <div class="brand-foot"><img :src="LOGO" alt="">小高老师 · AI 自学 skill<span class="ver">{{ core.XG.version ? "v" + core.XG.version : "" }}</span></div>
    </template>
  </div>
</template>
