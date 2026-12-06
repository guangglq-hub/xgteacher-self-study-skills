<script setup>
// 科目弹窗：点了还没在学的科目（待摸底 / 未开始 / 下一年级才开课）都弹这个，四个选项：
//   从头开始学（第一册第一单元，不用摸底）/ 学过了（自学过）直接摸底 / 看看地图 / 以后再说
import { computed, ref, watch } from "vue";
import { sendOrCopy } from "../bridge.js";

const props = defineProps({ core: Object, tab: Object });
const emit = defineEmits(["close", "browse"]);

const c = computed(() => {
  const t = props.tab, n = t.name, grade = props.core.learner.grade || "";
  if (t.state === "later") return {
    kicker: t.startText, title: n + "还没开课",
    body: n + "是" + t.startText + "。可以现在就从头学起，自学过的话直接摸个底；也可以先看看" + n + "的地图长什么样。",
    diag: "自学过，直接摸底",
  };
  return {
    kicker: t.state === "diagnose" ? "待摸底" : "未开始", title: n + "还没开始",
    body: grade + "要学" + n + "啦。没学过就从头开始学；学校已经学过一些，就直接摸个底（大约 15 分钟），小高老师就知道从哪一关接着学。",
    diag: "学过了，直接摸底",
  };
});

const btn = ref({});
watch(() => props.tab && props.tab.id + props.tab.state, () => { btn.value = {}; });
async function send(kind) {
  btn.value = { [kind]: { busy: true } };
  const what = kind === "start" ? "从头开始学" : c.value.diag;
  const r = await sendOrCopy(props.core.inPanel, props.core.subjectPrompt(props.tab, kind), {
    what, sent: "已发给小高老师，回到对话看看", copied: "已复制，去 WorkBuddy 粘贴",
    copyFailed: "没复制成功，请稍后再试", failCopied: "没发出去，已经复制好了，去对话里粘贴", failManual: "没发出去，请稍后再试",
  });
  btn.value = { [kind]: { label: r.label, done: r.done } };
}
const label = (kind, text) => (btn.value[kind] && btn.value[kind].label) || (props.core.inPanel ? text : "复制：" + text);
</script>

<template>
  <div class="gate-wrap" @click.self="emit('close')">
    <section class="gate" role="dialog" :aria-label="c.title">
      <span class="kicker">{{ c.kicker }}</span>
      <h3>{{ c.title }}</h3>
      <p>{{ c.body }}</p>
      <div class="gate-btns">
        <button class="go" :class="{ done: btn.start && btn.start.done }" type="button" :disabled="btn.start && btn.start.busy" @click="send('start')">{{ label("start", "从头开始学") }}</button>
        <button class="go" :class="{ done: btn.diagnose && btn.diagnose.done }" type="button" :disabled="btn.diagnose && btn.diagnose.busy" @click="send('diagnose')">{{ label("diagnose", c.diag) }}</button>
        <button class="later" type="button" @click="emit('browse', tab)">看看地图</button>
        <button class="later" type="button" @click="emit('close')">以后再说</button>
      </div>
    </section>
  </div>
</template>
