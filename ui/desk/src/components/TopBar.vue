<script setup>
// 顶栏：头像（有新版本时带角标）、学科、几册书的切换、这一册的进度
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { LOGO } from "../bridge.js";

const props = defineProps({ core: Object, view: Object });
const emit = defineEmits(["pick-book"]);

const updOpen = ref(false);
const booksOpen = ref(false);

const XG = computed(() => props.core.XG);
const learner = computed(() => props.core.learner);
const book = computed(() => props.core.DATA[props.view.book]);
const t = computed(() => props.core.tally(props.core.uniqueStages(book.value)));
const pct = (n) => (t.value.total ? (n / t.value.total) * 100 : 0) + "%";

const all = computed(() => {
  const a = { total: 0, done: 0, def: 0, mastered: 0 };
  for (const b of props.core.BOOKS) {
    const d = props.core.DATA[b[0]];
    if (!d) continue;
    const x = props.core.tally(props.core.uniqueStages(d));
    a.total += x.total; a.done += x.done; a.def += x.def; a.mastered += x.mastered;
  }
  return a;
});

// 册：只放上一册、当前这册、后面两册（以前的早就会了，不用一直摆着），其余点「全部册」
const list = computed(() => props.core.BOOKS.filter((b) => props.core.DATA[b[0]]));
const shown = computed(() => {
  const l = list.value;
  let ci = l.findIndex((b) => b[0] === learner.value.currentBook);
  if (ci < 0) ci = Math.max(0, l.findIndex((b) => b[0] === props.view.book));
  const s = l.slice(Math.max(0, ci - 1), ci + 3);
  if (!s.some((b) => b[0] === props.view.book)) {
    const cur = l.find((b) => b[0] === props.view.book);
    if (cur) s.push(cur);
  }
  return s;
});
function term(b) {
  const x = props.core.tally(props.core.uniqueStages(props.core.DATA[b[0]]));
  return { id: b[0], short: b[1], name: props.core.DATA[b[0]].name, done: x.done, total: x.total,
           on: b[0] === props.view.book, now: b[0] === learner.value.currentBook };
}

function pick(id) {
  booksOpen.value = false;
  emit("pick-book", id);
}
// 点别处：收起「全部册」和更新提示
function outside(e) {
  if (!e.target.closest(".books-pop, .term-all")) booksOpen.value = false;
  if (!e.target.closest(".upd-pop, .upd-badge")) updOpen.value = false;
}
onMounted(() => document.addEventListener("click", outside));
onBeforeUnmount(() => document.removeEventListener("click", outside));
</script>

<template>
  <header class="top">
    <div class="who">
      <div class="logo-wrap" :class="{ 'has-upd': XG.update }">
        <img class="logo" :src="LOGO" alt="小高老师">
        <template v-if="XG.update">
          <button class="upd-badge" type="button" :title="'有新版本 v' + XG.update" @click="updOpen = !updOpen">新</button>
          <div v-show="updOpen" class="upd-pop">
            <b>小高老师技能有新版本 v{{ XG.update }}</b>
            <span>现在是 v{{ XG.version || "" }}。学习进度不会丢。</span>
            <span class="say">家长对 AI 说：更新技能</span>
          </div>
        </template>
      </div>
      <div><b>小高老师</b><span class="brand-sub">AI 自学 skill</span><span>{{ (XG.subjectName || "") + "闯关地图" }}</span></div>
    </div>

    <nav class="terms" aria-label="学期">
      <button v-for="b in shown.map(term)" :key="b.id" class="term" :class="{ on: b.on, now: b.now }" :title="b.name" @click="pick(b.id)">
        {{ b.short }}<small>{{ b.done }}/{{ b.total }}</small>
        <div class="mini"><i :style="{ width: (b.total ? (b.done / b.total) * 100 : 0) + '%' }"></i></div>
      </button>
      <button v-if="list.length > shown.length" class="term term-all" type="button" :aria-expanded="booksOpen" @click="booksOpen = !booksOpen">
        全部册<small>共 {{ list.length }} 册</small>
      </button>
    </nav>
    <div v-if="booksOpen" class="books-pop">
      <button v-for="b in list.map(term)" :key="b.id" class="term" :class="{ on: b.on, now: b.now }" :title="b.name" @click="pick(b.id)">
        {{ b.short }}<small>{{ b.done }}/{{ b.total }}</small>
        <div class="mini"><i :style="{ width: (b.total ? (b.done / b.total) * 100 : 0) + '%' }"></i></div>
      </button>
    </div>

    <div class="prog">
      <div class="label">
        <span><span class="kid">{{ learner.nickname || "我" }}</span>（{{ learner.grade || "" }}）· {{ book.name }}<span v-if="core.P.demo" class="demo">演示数据</span></span>
        <span><b>{{ t.done }}</b> / {{ t.total }} 个知识点</span>
      </div>
      <div class="bar">
        <i :style="{ background: 'var(--def)', width: pct(t.def) }"></i>
        <i :style="{ background: 'var(--done)', width: pct(t.mastered) }"></i>
        <i :style="{ background: 'var(--doing)', width: pct(t.doing) }"></i>
      </div>
      <div class="note">{{ XG.subjectName || "" }}共 {{ all.total }} 关，已点亮 {{ all.done }} 关（默认会 {{ all.def }}，自己闯过 {{ all.mastered }}）</div>
    </div>
  </header>
</template>
