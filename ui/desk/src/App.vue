<script setup>
// 学习台：顶栏（品牌 + 这一册进度）+ 册和章（连成一块）+ 单元地图；点关卡，详情浮在地图上；AI 推来的练习盖在地图上做
import { computed, nextTick, reactive, ref, shallowRef, watch } from "vue";
import { bookOf, isDone, makeCore, starCount } from "./core.js";
import StarFly from "./components/StarFly.vue";
import DetailPop from "./components/DetailPop.vue";
import MapBoard from "./components/MapBoard.vue";
import TopBar from "./components/TopBar.vue";
import BookNav from "./components/BookNav.vue";
import SubjectGate from "./components/SubjectGate.vue";
import MistakeBook from "./components/MistakeBook.vue";
import NarrowGuard from "./components/NarrowGuard.vue";
import DeskSheet from "./components/DeskSheet.vue";
import RecordRescue from "./components/RecordRescue.vue";

const props = defineProps({ boot: Object });   // main.js 里的启动状态：{ status, message, xg, inPanel, desk }
// 页面上显示的数据：新进度到了先播得星动效，星星落下以后才换上（不是一刷新就突然有了）
const shown = shallowRef(props.boot.xg);
const core = computed(() => makeCore(shown.value, props.boot.inPanel));

const view = reactive({ book: null, chapter: null, sel: null });
const mainEl = ref(null), detail = ref(null), board = ref(null), fly = ref(null);
// 地图下方浮着的按钮（接着做、再看演示、没存好的记录）：排在图例上面一行，画关卡时按它们实际的高度在底下留出地方，
// 不压在关卡上（展开的记录卡片是临时浮层，不算进去）
const actionsEl = ref(null), actionsRoom = ref(0);
let actionsRo = null;
function measureActions() {
  const el = actionsEl.value;
  if (!el || !el.offsetHeight) { actionsRoom.value = 0; return; }
  const card = el.querySelector(".rescue-card");
  actionsRoom.value = Math.max(0, el.offsetHeight - (card ? card.offsetHeight + 6 : 0));
}
watch(actionsEl, (el) => {
  if (actionsRo) actionsRo.disconnect();
  actionsRo = null;
  if (el && window.ResizeObserver) { actionsRo = new ResizeObserver(measureActions); actionsRo.observe(el); }
  measureActions();
});
const grow = shallowRef(null);   // 刚点亮的关卡：路上的黄色慢慢铺过去
const guide = shallowRef(null);  // 引导：{ id, at } 从「出发」沿路亮到这一关，标「从这里开始」
const flashCh = ref(null);       // 单元卡片闪一下
const toast = ref("");

function openBook(id) {
  view.book = id;
  view.chapter = core.value.startChapter(id);
  view.sel = null;   // 一开始不弹详情，正在学的那关在地图上闪着；点哪关再浮出来
}
// 数据到了 / 刷新了：保留正在看的册、单元；看的那册没了就回到当前册
watch(core, (c) => {
  if (!c.BOOKS.length) return;
  const focusedBook = bookOf(c.P.currentChapter);
  if (!view.book || !c.DATA[view.book]) openBook([focusedBook, c.learner.currentBook, ...c.BOOKS.map((b) => b[0])].find((b) => c.DATA[b]));
  else if (!c.DATA[view.book].chapters.some((x) => x.id === view.chapter)) openBook(view.book);
}, { immediate: true });
// 档案刚换（重新建档、换了孩子）、新档案的地图还没到：不显示上一个孩子的地图
const ready = computed(() => !props.boot.switching && !!(view.book && core.value.DATA[view.book]));
const demo = computed(() => props.boot.desk?.state.demo);
const sheetOpen = computed(() => demo.value?.open || props.boot.desk?.state.open);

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
// ---------- 「批改中」：练习发出去以后，地图上那一关转圈等小高老师记成绩 ----------
// 收尾：小高老师存好记录时会告诉学习台过没过——
//   没过：停转，牌子变成「这次没过」，那一关轻轻晃一下，几秒后收起；
//   过了：接着转，等小高老师记新状态、星星落下；过了却没加星（比如复习已经会的关）就显示「已批改」后收起；
//   一直没消息（小高老师还没读记录）：最多等 3 分钟。
const WAIT_MAX = 3 * 60 * 1000, AFTER_PASS = 60 * 1000;
const waitObj = () => props.boot.desk && props.boot.desk.state.waiting;
const waitingId = computed(() => { const w = waitObj(); return w && core.value.findStage(w.id) ? w.id : null; });
const waitPhase = ref("grading");   // grading 批改中 / failed 这次没过 / checked 已批改
function stopWaiting() { if (props.boot.desk) props.boot.desk.state.waiting = null; waitPhase.value = "grading"; }
watch(() => { const w = waitObj(); return w ? w.at + ":" + w.passed : ""; }, () => {
  const w = waitObj();
  if (!w || w.passed === null) return;
  const at = w.at, same = () => { const x = waitObj(); return x && x.at === at; };
  if (w.passed === false) {
    waitPhase.value = "failed";
    setTimeout(() => { if (same()) stopWaiting(); }, 5000);
  } else {
    setTimeout(() => {   // 过了但一直没加星：显示「已批改」再收起
      if (!same()) return;
      waitPhase.value = "checked";
      setTimeout(() => { if (same()) stopWaiting(); }, 2200);
    }, AFTER_PASS);
  }
});
watch(waitingId, async (id) => {
  if (!id) return;
  waitPhase.value = "grading";
  const hit = core.value.findStage(id, view.chapter), at = props.boot.desk.state.waiting.at;
  setTimeout(() => { const w = props.boot.desk.state.waiting; if (w && w.at === at) stopWaiting(); }, WAIT_MAX);
  // 回到地图时直接看到那一关：切到它的单元，滑到中间
  view.sel = null;
  if (view.book !== bookOf(hit.ch.id) || view.chapter !== hit.ch.id) { view.book = bookOf(hit.ch.id); view.chapter = hit.ch.id; }
  await nextTick(); await sleep(300);
  if (board.value) board.value.reveal(id);
});

// ---------- 引导：孩子说「我要学 XX」，小高老师确认后用 xg_focus 指了一关 ----------
// 切到那一册那个单元（单元卡片闪一下）→ 地图从「出发」开始，路一段一段亮过去、镜头跟着走 → 那一关标「从这里开始」
const GUIDE_SHOW = 7000;
watch(() => props.boot.desk && props.boot.desk.state.focus, async (f) => {
  if (!f || !f.node) return;
  const at = f.at, alive = () => { const x = props.boot.desk.state.focus; return x && x.at === at; };
  if (props.boot.desk.state.open) props.boot.desk.hide();
  gateTab.value = null;
  await followSubject(f.node);
  // 「我在这」挪了以后地图数据会刷新：等那一关出现在地图数据里（最多 6 秒；那一册不在地图里就算了）
  const target = () => {
    const h = core.value.findStage(f.node, f.chapter);
    return !f.chapter || h?.ch.id === f.chapter ? h : null;
  };
  for (let t = 0; t < 30 && !(target() && core.value.P.current === f.node); t++) await sleep(200);
  const hit = target();
  if (!hit || !alive()) return;
  while (playing) await sleep(200);   // 得星动效先放完
  view.sel = null;
  view.book = bookOf(hit.ch.id); view.chapter = hit.ch.id;
  flashCh.value = { id: hit.ch.id, at };
  await nextTick(); await sleep(420);
  if (!board.value || !alive()) return;
  if (calm()) { await board.value.reveal(f.node); guide.value = { id: f.node, at, calm: true }; }
  else {
    guide.value = { id: f.node, at };
    await nextTick();
    await board.value.follow(f.node);   // 镜头从出发跟着路走到那一关
  }
  setTimeout(() => { if (guide.value && guide.value.at === at) guide.value = null; if (flashCh.value && flashCh.value.at === at) flashCh.value = null; }, GUIDE_SHOW);
});

// ---------- 得星动效 ----------
const STAR_TEXT = ["讲过了 · 第 1 颗星", "练习通过 · 第 2 颗星", "举一反三通过 · 点亮这一关！"];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const calm = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
// epoch：换科、换档案时加一。正在放的得星动效发现它变了就停下，不再把上一科的地图写回来，排着的更新也作废
let playing = false, queued = null, epoch = 0;
function take(next) {
  if (!next) return;
  if (!shown.value || next.subject !== shown.value.subject || next.archive !== shown.value.archive) {   // 换科、换档案：直接换，不比星星
    epoch++; queued = null; shown.value = next; return;
  }
  if (playing) { queued = next; return; }
  celebrate(next);
}
watch(() => props.boot.xg, take);
async function celebrate(next) {
  const mine = epoch, gone = () => epoch !== mine;
  const old = core.value, nc = makeCore(next, props.boot.inPanel), gains = [];
  for (const id of Object.keys(nc.P.items || {})) {
    const a = starCount(old.state(id)), b = starCount(nc.state(id));
    if (b > a && nc.state(id) !== "default" && nc.findStage(id) && old.findStage(id)) gains.push({ id, from: a, to: b });
  }
  // 等批改的那一关状态变了（没加星，比如退回重学）：也不用再转了
  if (waitingId.value && !gains.some((g) => g.id === waitingId.value) && old.state(waitingId.value) !== nc.state(waitingId.value)) stopWaiting();
  if (!gains.length || calm() || !board.value || !fly.value) {
    if (gains.some((g) => g.id === waitingId.value)) stopWaiting();
    shown.value = next; return;
  }
  playing = true;
  try {
    for (const g of gains.slice(0, 3)) {
      if (gone()) break;
      const hit = old.findStage(g.id, view.chapter), bookId = bookOf(hit.ch.id);
      if (view.book !== bookId || view.chapter !== hit.ch.id) {   // 先切到那一关所在的单元
        view.book = bookId; view.chapter = hit.ch.id; view.sel = null;
        await nextTick(); await sleep(380);
        if (gone()) break;
      }
      await board.value.reveal(g.id);                               // 把那一关滑到中间
      if (g.id === waitingId.value) { stopWaiting(); await nextTick(); }   // 批改完了：停掉转圈，星星落下来
      for (let k = g.from; k < g.to && !gone(); k++) {
        await fly.value.play({ target: () => board.value && board.value.starRect(g.id, k), text: STAR_TEXT[k], first: k === g.from });
        if (gone()) break;
        board.value.lightStar(g.id, k);
        await sleep(160);
      }
    }
  } catch (e) { /* 动效出错也不能卡住：直接换上新进度 */ }
  if (gone()) {   // 放的时候孩子换了科目（或换了档案）：地图已经是新的那一科，这一科的进度下次打开时直接显示
    playing = false;
    if (queued) { const q = queued; queued = null; take(q); }
    return;
  }
  // 星星都落下了：这次刚点亮（变成「完成」）的关卡，路上的黄色从路口慢慢铺过去
  const lit = Object.keys(nc.P.items || {}).filter((id) => !isDone(old.state(id)) && isDone(nc.state(id)) && nc.state(id) !== "default");
  if (lit.length) { grow.value = new Set(lit); setTimeout(() => { grow.value = null; }, 2600); }
  shown.value = next;
  await nextTick();
  gains.forEach((g) => {
    const el = document.querySelector('.stage[data-id="' + CSS.escape(g.id) + '"]');
    if (el) { el.classList.add("earned"); setTimeout(() => el.classList.remove("earned"), 1600); }
  });
  playing = false;
  if (queued) { const q = queued; queued = null; take(q); }
}

// ---------- 科目 tab（顶栏里） ----------
// 在学的科目：点了直接换地图。还没在学的（待摸底 / 未开始 / 下一年级才开课）：点了都弹窗，
// 从头开始学 / 学过了直接摸底 / 看看地图 / 以后再说
const gateTab = shallowRef(null);
const tabs = computed(() => core.value.XG.subjects || []);
function pickSubject(t) {
  view.sel = null;
  if (t.state !== "ready") { gateTab.value = t; return; }
  gateTab.value = null;
  if (t.id !== core.value.XG.subject && props.boot.switchSubject) props.boot.switchSubject(t.id, t.name);
}
function browseSubject(t) {
  gateTab.value = null;
  if (t.id !== core.value.XG.subject && props.boot.switchSubject) props.boot.switchSubject(t.id, t.name);
}
function closeGate() { gateTab.value = null; }
// 错题本：盖在地图上，跟着当前科目（换到没在学的科目就收起）
const mistakesOpen = ref(false);
watch(() => core.value.P.browse, (b) => { if (b) mistakesOpen.value = false; });
// 档案换了：上一个孩子的错题本（写了一半的草稿、选好的照片）、弹窗、选中的关卡都收起，按新档案重新开
watch(() => props.boot.archive, (now, before) => {
  if (now === before) return;
  mistakesOpen.value = false; gateTab.value = null; view.sel = null; view.book = null;
});
function openMistakes() { view.sel = null; gateTab.value = null; mistakesOpen.value = true; }
// 小高老师指的那一关 / 等批改的那一关在别的科目：先换过去
const subjOf = (id) => String(id || "").split("_")[0];
function followSubject(id) {
  const s = subjOf(id);
  if (!s || s === core.value.XG.subject || !tabs.value.some((t) => t.id === s && (t.state === "ready" || t.state === "diagnose"))) return Promise.resolve();
  return props.boot.switchSubject ? props.boot.switchSubject(s) : Promise.resolve();
}
watch(() => waitObj() && waitObj().id, (id) => { if (id) followSubject(id); });

function onKey(e) {
  if (e.key === "Escape" && mistakesOpen.value) mistakesOpen.value = false;
  else if (e.key === "Escape" && view.sel) view.sel = null;
  else if (e.key === "Escape" && gateTab.value) closeGate();
}
</script>

<template>
  <div v-if="!ready" class="app" style="grid-template-rows: minmax(0, 1fr)">
    <div class="main"><div class="mapbox"><div class="empty">{{ boot.message || "找不到地图数据" }}</div></div></div>
  </div>
  <div v-else class="app" :inert="sheetOpen" @keydown="onKey">
    <TopBar :core="core" :view="view" :loading="boot.loadingSubject" @pick-subject="pickSubject" @open-mistakes="openMistakes" />
    <BookNav :core="core" :view="view" :flash="flashCh && flashCh.id" @pick-book="openBook" @pick-chapter="pickChapter" />
    <div ref="mainEl" class="main">
      <MapBoard ref="board" :core="core" :view="view" :room="actionsRoom" :waiting="waitingId" :wait-phase="waitPhase" :grow="grow" :guide="guide" @select="select" @jump="jumpTo" @blank="view.sel = null" @drawn="detail && detail.place()" />
      <DetailPop ref="detail" :core="core" :view="view" :main-el="mainEl" @jump="jumpTo" @close="view.sel = null" />
      <div v-if="boot.desk && !sheetOpen" ref="actionsEl" class="desk-actions">
        <button v-if="demo" class="desk-chip" type="button" @click="demo.open = true">再看演示 · {{ demo.title }}</button>
        <button v-if="boot.desk.state.chip" class="desk-chip" type="button" @click="boot.desk.resume()">{{ boot.desk.state.chip }}</button>
        <RecordRescue v-if="boot.desk.state.unsaved" :desk="boot.desk" />
      </div>
      <div v-if="toast" class="map-toast">{{ toast }}</div>
      <MistakeBook v-if="mistakesOpen" :key="boot.archive" :core="core" :act="boot.mistake" :save-photo="boot.savePhoto"
                   :archive="boot.archive" :archive-now="boot.archiveNow" :check-archive="boot.checkArchive" @close="mistakesOpen = false" />
      <SubjectGate v-if="gateTab" :core="core" :tab="gateTab" @close="closeGate" @browse="browseSubject" />
    </div>
  </div>

  <StarFly ref="fly" />
  <!-- 只有地图要求 600px。窄栏收起画板或练习也能直接回来。 -->
  <NarrowGuard v-if="!sheetOpen" :in-panel="!!boot.inPanel">
    <button v-if="demo" class="desk-chip" type="button" @click="demo.open = true">再看演示</button>
    <button v-if="boot.desk?.state.chip" class="desk-chip" type="button" @click="boot.desk.resume()">接着做练习</button>
    <RecordRescue v-if="boot.desk?.state.unsaved" :desk="boot.desk" />
  </NarrowGuard>

  <DeskSheet v-if="boot.desk" :open="boot.desk.state.open" :inert="demo?.open"
             kind="练习" aria-label="练习" :title="boot.desk.state.title"
             :close-label="boot.desk.state.closeLabel" :done="boot.desk.state.closeDone" @close="boot.desk.hide()">
    <template #actions>
      <button v-if="demo" class="desk-close" type="button" @click="demo.open = true">再看演示</button>
    </template>
    <iframe title="练习" :srcdoc="boot.desk.state.html"></iframe>
  </DeskSheet>
  <!-- 手动收起时保留滑块位置。老师擦图时 demo 置空，连同画板和再看入口一起移除。 -->
  <DeskSheet v-if="demo" :open="demo.open" kind="画板" aria-label="演示画板"
             :title="demo.title" close-label="收起画板" @close="demo.open = false">
    <iframe data-demo :key="demo.session + ':' + demo.at" :title="demo.title" sandbox="allow-scripts" :srcdoc="demo.html"></iframe>
  </DeskSheet>
</template>
