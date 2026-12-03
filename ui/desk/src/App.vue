<script setup>
// 学习台：顶栏（品牌 + 这一册进度）+ 册和章（连成一块）+ 单元地图；点关卡，详情浮在地图上；AI 推来的练习盖在地图上做
import { computed, reactive, ref, watch } from "vue";
import { bookOf, makeCore } from "./core.js";
import DetailPop from "./components/DetailPop.vue";
import MapBoard from "./components/MapBoard.vue";
import TopBar from "./components/TopBar.vue";
import BookNav from "./components/BookNav.vue";

const props = defineProps({ boot: Object });   // main.js 里的启动状态：{ status, message, xg, inPanel, desk }
const core = computed(() => makeCore(props.boot.xg, props.boot.inPanel));

const view = reactive({ book: null, chapter: null, sel: null });
const mainEl = ref(null), detail = ref(null);
const toast = ref("");

function openBook(id) {
  view.book = id;
  view.chapter = core.value.startChapter(id);
  view.sel = null;   // 一开始不弹详情，正在学的那关在地图上闪着；点哪关再浮出来
}
// 数据到了 / 刷新了：保留正在看的册、单元；看的那册没了就回到当前册
watch(core, (c) => {
  if (!c.BOOKS.length) return;
  if (!view.book || !c.DATA[view.book]) openBook(c.DATA[c.learner.currentBook] ? c.learner.currentBook : c.BOOKS.find((b) => c.DATA[b[0]])[0]);
  else if (!c.DATA[view.book].chapters.some((x) => x.id === view.chapter)) openBook(view.book);
}, { immediate: true });
const ready = computed(() => !!(view.book && core.value.DATA[view.book]));

function pickChapter(id) { view.chapter = id; view.sel = null; }
function select(id) { view.sel = id; }
function jumpTo(chId, stageId, bookName) {
  const b = bookOf(chId);
  if (!core.value.DATA[b]) {
    const r = (core.value.DATA[view.book].refs || {})[stageId] || {};
    toast.value = (bookName || r.bookName || "这一册") + " 还没放进地图";
    setTimeout(() => { toast.value = ""; }, 2600);
    return;
  }
  view.book = b; view.chapter = chId; view.sel = stageId || null;
}
function onKey(e) { if (e.key === "Escape" && view.sel) view.sel = null; }
</script>

<template>
  <div v-if="!ready" class="app" style="grid-template-rows: minmax(0, 1fr)">
    <div class="main"><div class="mapbox"><div class="empty">{{ boot.message || "找不到地图数据" }}</div></div></div>
  </div>
  <div v-else class="app" @keydown="onKey">
    <TopBar :core="core" :view="view" />
    <BookNav :core="core" :view="view" @pick-book="openBook" @pick-chapter="pickChapter" />
    <div ref="mainEl" class="main">
      <MapBoard :core="core" :view="view" @select="select" @jump="jumpTo" @blank="view.sel = null" @drawn="detail && detail.place()" />
      <DetailPop ref="detail" :core="core" :view="view" :main-el="mainEl" @jump="jumpTo" @close="view.sel = null" />
      <button v-if="boot.desk && boot.desk.state.chip" class="desk-chip" type="button" @click="boot.desk.resume()">{{ boot.desk.state.chip }}</button>
      <div v-if="toast" class="map-toast">{{ toast }}</div>
    </div>
  </div>

  <!-- 做题遮罩：题目盖在地图上做，不开新页面。没做完先回地图时 iframe 留着，回来接着做 -->
  <div v-if="boot.desk" class="desk-overlay" :hidden="!boot.desk.state.open">
    <div class="sheet">
      <button class="desk-close" :class="{ done: boot.desk.state.closeDone }" type="button" @click="boot.desk.hide()">{{ boot.desk.state.closeLabel }}</button>
      <iframe title="练习" :srcdoc="boot.desk.state.html"></iframe>
    </div>
  </div>
</template>
