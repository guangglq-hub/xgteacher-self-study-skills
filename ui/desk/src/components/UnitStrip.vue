<script setup>
// 单元条：这一册的每个单元一张小卡片（缩略图、进度、通关 / 正在学的角标）
import { computed } from "vue";
import { CN } from "../core.js";
import { imgOk, probeImg, sceneImg } from "../bridge.js";
import { sceneThumbSvg as thumb } from "../mapRender.js";

const props = defineProps({ core: Object, view: Object });
const emit = defineEmits(["pick"]);

const book = computed(() => props.core.DATA[props.view.book]);
const units = computed(() => book.value.chapters.map((c, i) => {
  const t = props.core.tally(c.stages), img = sceneImg(props.core.XG, i);
  probeImg(img);
  return {
    id: c.id, name: c.name, no: "第" + CN[c.order - 1] + "单元", t,
    allDone: t.total && t.done === t.total,
    here: c.stages.some((s) => s.id === props.core.P.current),
    thumb: thumb(i), img: imgOk[img] === true ? img : "",
  };
}));
</script>

<template>
  <section class="units" aria-label="单元" :style="{ gridTemplateColumns: `repeat(${units.length}, minmax(0, 1fr))` }">
    <button v-for="u in units" :key="u.id" class="unit" :class="{ on: u.id === view.chapter }" :title="u.name" @click="emit('pick', u.id)">
      <span v-if="u.allDone" class="flag done" title="已通关"><svg viewBox="0 0 24 24" style="color:#fff"><use href="#i-check"/></svg></span>
      <span v-else-if="u.here" class="flag here" title="正在这个单元"></span>
      <span class="thumb"><span v-html="u.thumb"></span><img v-if="u.img" :src="u.img" alt=""></span>
      <div class="u-no"><span>{{ u.no }}</span></div>
      <div class="u-name">{{ u.name }}</div>
      <div class="mini"><i :style="{ width: (u.t.total ? (u.t.done / u.t.total) * 100 : 0) + '%' }"></i></div>
    </button>
  </section>
</template>
