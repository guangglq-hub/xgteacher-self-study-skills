<script setup>
// 顶栏：头像（有新版本时带角标）+ 科目 tab（初中以上）+ 孩子正在看的这一册的进度。册和章的切换在下面的 BookNav 里，连成一块
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { LOGO } from "../bridge.js";
import SubjectTabs from "./SubjectTabs.vue";

const props = defineProps({ core: Object, view: Object, loading: String });
const emit = defineEmits(["pick-subject", "open-mistakes"]);
// 错题本：这一科还没消的（待消 + 可以消）
const wrong = computed(() => ((props.core.XG.mistakes || {}).items || []).filter((m) => m.status !== "cleared").length);

const updOpen = ref(false);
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

function outside(e) { if (!e.target.closest(".upd-pop, .upd-badge")) updOpen.value = false; }
onMounted(() => document.addEventListener("click", outside));
onBeforeUnmount(() => document.removeEventListener("click", outside));
</script>

<template>
  <header class="top">
    <div class="who">
      <div class="logo-wrap">
        <img class="logo" :src="LOGO" alt="小高老师">
        <template v-if="XG.update">
          <button class="upd-badge" type="button" :title="'有新版本 v' + XG.update" @click="updOpen = !updOpen">NEW</button>
          <div v-show="updOpen" class="upd-pop">
            <b>小高老师技能有新版本 v{{ XG.update }}</b>
            <span>现在是 v{{ XG.version || "" }}。学习进度不会丢。</span>
            <span class="say">家长对 AI 说：更新技能</span>
          </div>
        </template>
      </div>
      <div><b>小高老师</b><span>AI 自学 skill</span></div>
    </div>
    <SubjectTabs :core="core" :loading="loading" @pick="(t) => emit('pick-subject', t)" />

    <div class="prog">
      <div class="label">
        <span class="who-book"><span class="kid">{{ learner.nickname || "我" }}</span>（{{ learner.grade || "" }}）· {{ book.name }}<span v-if="core.P.demo" class="demo">演示数据</span></span>
        <span v-if="core.P.browse" class="demo browse">只是看看</span>
        <span class="count"><b>{{ t.done }}</b> / {{ t.total }}<span class="unit"> 个知识点</span></span>
      </div>
      <div class="bar">
        <i :style="{ background: '#fff1b8', width: pct(t.def) }"></i>
        <i :style="{ background: 'var(--yellow)', width: pct(t.mastered) }"></i>
        <i :style="{ background: 'var(--navy)', width: pct(t.doing) }"></i>
      </div>
      <div class="note">{{ XG.subjectName || "" }}共 {{ all.total }} 关，已点亮 {{ all.done }} 关（默认会 {{ all.def }}，自己闯过 {{ all.mastered }}）</div>
    </div>
    <button v-if="!core.P.browse" class="mb-open" type="button" :class="{ has: wrong }" @click="emit('open-mistakes')">
      <b>错题本</b><small>{{ wrong ? wrong + " 道没消" : "还没有" }}</small>
    </button>
  </header>
</template>
