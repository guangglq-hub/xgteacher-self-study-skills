<script setup>
// 科目 tab（顶栏里，logo 右边）：初中以上好几科，一科一张地图。在学的点了换科；
// 还没摸底 / 还没开始 / 下一年级才开课的，点了弹窗（SubjectGate）：从头开始学 / 学过了直接摸底 / 看看地图 / 以后再说
import { computed } from "vue";

const props = defineProps({ core: Object, loading: String });
const emit = defineEmits(["pick"]);

const tabs = computed(() => (props.core.XG.subjects || []).map((t) => ({
  ...t,
  on: t.id === props.core.XG.subject,
  sub: t.state === "ready" ? t.lit + "/" + t.total
    : t.state === "diagnose" ? "待摸底"
    : t.state === "add" ? "未开始"
    : t.startText,
})));
</script>

<template>
  <nav v-if="tabs.length > 1" class="subjects" aria-label="科目">
    <button v-for="t in tabs" :key="t.id" class="subject" :class="[t.state, { on: t.on, busy: loading === t.id }]" type="button"
            :aria-current="t.on ? 'page' : undefined" @click="emit('pick', t)">
      <b>{{ t.name }}</b><small>{{ t.sub }}</small>
    </button>
  </nav>
</template>
