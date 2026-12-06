<script setup>
// 科目 tab（顶栏里，logo 右边）：只写科目名。开始学了的灰色，还没开始的红色，正在看的深蓝底；
// 窄面板里只写一个字（数 物 化 生）。详细状态（进度、待摸底、初三开课）放在鼠标悬停的提示里。在学的点了换科；
// 还没摸底 / 还没开始 / 还没开课的（初中四科都显示），点了弹窗（SubjectGate）：从头开始学 / 学过了直接摸底 / 看看地图 / 以后再说
import { computed } from "vue";

const props = defineProps({ core: Object, loading: String });
const emit = defineEmits(["pick"]);

const tabs = computed(() => (props.core.XG.subjects || []).map((t) => ({
  ...t,
  on: t.id === props.core.XG.subject,
  hint: t.name + "：" + (t.state === "ready" ? "已点亮 " + t.lit + "/" + t.total
    : t.state === "diagnose" ? "待摸底"
    : t.state === "add" ? "未开始"
    : t.startText),
})));
</script>

<template>
  <nav v-if="tabs.length > 1" class="subjects" aria-label="科目">
    <button v-for="t in tabs" :key="t.id" class="subject" :class="[t.state === 'ready' ? 'started' : 'fresh', { on: t.on, busy: loading === t.id }]" type="button"
            :title="t.hint" :aria-label="t.hint" :aria-current="t.on ? 'page' : undefined" @click="emit('pick', t)"><span class="full">{{ t.name }}</span><span class="short">{{ t.name[0] }}</span></button>
  </nav>
</template>
