<script setup>
// 册和章连成一块：上面一排册（上一册、这一册、后面两册，其余收进「全部册」），下面紧接着是选中这一册的各章
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { CN } from "../core.js";
import { sceneThumbSvg } from "../mapRender.js";
import { bgInfo, probeImg, sceneImg } from "../bridge.js";

const props = defineProps({ core: Object, view: Object, flash: String });
const emit = defineEmits(["pick-book", "pick-chapter"]);
const allOpen = ref(false);
// 引导到别的单元：那张单元卡片滑到看得见的地方再闪
watch(() => props.flash, (id) => {
  if (!id) return;
  nextTick(() => {
    const el = document.querySelector('.chapter[data-ch="' + CSS.escape(id) + '"]');
    if (el && el.scrollIntoView) el.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" });
  });
});

const learner = computed(() => props.core.learner);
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
           on: b[0] === props.view.book, now: b[0] === learner.value.currentBook && !props.core.P.browse, pv: b[0] === props.core.P.preview };
}

const chapters = computed(() => props.core.DATA[props.view.book].chapters.map((c, i) => {
  const t = props.core.tally(c.stages), img = sceneImg(props.core.XG, i);
  probeImg(img);
  return {
    id: c.id, name: c.name.replace(/^第.+?章\s*/, "") || c.name, no: String(c.order).padStart(2, "0"), cn: "第" + CN[c.order - 1] + "单元", t,
    allDone: t.total && t.done === t.total,
    here: props.core.P.currentChapter ? c.id === props.core.P.currentChapter : c.stages.some((s) => s.id === props.core.P.current),
    thumb: sceneThumbSvg(i), img: bgInfo[img] && bgInfo[img].ok ? img : "",
  };
}));

function pickBook(id) { allOpen.value = false; emit("pick-book", id); }
function outside(e) { if (!e.target.closest(".books-pop, .book.all")) allOpen.value = false; }
onMounted(() => document.addEventListener("click", outside));
onBeforeUnmount(() => document.removeEventListener("click", outside));
</script>

<template>
  <nav class="booknav" aria-label="册和单元">
    <div class="books">
      <span class="nav-k">册</span>
      <button v-for="b in shown.map(term)" :key="b.id" class="book" :class="{ on: b.on, now: b.now, pv: b.pv }" :title="b.name" type="button" @click="pickBook(b.id)">
        {{ b.short }}<small>{{ b.done }}/{{ b.total }}</small>
      </button>
      <button v-if="list.length > shown.length" class="book all" type="button" :aria-expanded="allOpen" @click="allOpen = !allOpen">
        全部册<small>共 {{ list.length }} 册</small>
      </button>
    </div>
    <div v-if="allOpen" class="books-pop">
      <button v-for="b in list.map(term)" :key="b.id" class="book" :class="{ on: b.on, now: b.now, pv: b.pv }" :title="b.name" type="button" @click="pickBook(b.id)">
        {{ b.short }}<small>{{ b.done }}/{{ b.total }}</small>
      </button>
    </div>
    <div class="chapters">
      <button v-for="c in chapters" :key="c.id" class="chapter" :class="{ on: c.id === view.chapter, flash: c.id === flash }" :data-ch="c.id" :title="c.cn + ' ' + c.name" type="button" @click="emit('pick-chapter', c.id)">
        <span v-if="c.allDone" class="flag done">通关</span>
        <span v-else-if="c.here" class="flag here">在学</span>
        <span v-if="c.img" class="thumb img" :style="{ backgroundImage: `url(&quot;${c.img}&quot;)` }"></span>
        <span v-else class="thumb" v-html="c.thumb"></span>
        <span class="c-no"><span>{{ c.cn }}</span></span>
        <span class="c-name">{{ c.name }}</span>
        <span class="mini"><i :style="{ width: (c.t.total ? (c.t.done / c.t.total) * 100 : 0) + '%' }"></i></span>
      </button>
    </div>
  </nav>
</template>
