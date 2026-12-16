<script setup>
// 关卡详情：浮在地图上，放在点中的那关旁边（放不下放另一边）；竖屏时由样式摆成底部卡片
import { computed, nextTick, ref, watch } from "vue";
import { STEPS, STEP_DONE, bookOf, isDone, isDoing, starCount } from "../core.js";
import { copyText, host, sendOrCopy } from "../bridge.js";

const props = defineProps({ core: Object, view: Object, mainEl: Object });
const emit = defineEmits(["jump", "close"]);
const pnl = ref(null);

const book = computed(() => props.core.DATA[props.view.book]);
const ch = computed(() => book.value && book.value.chapters.find((c) => c.id === props.view.chapter));
const s = computed(() => ch.value && props.view.sel && ch.value.stages.find((x) => x.id === props.view.sel));

const d = computed(() => {
  if (!s.value) return null;
  const core = props.core, stage = s.value, c = ch.value;
  const hit = { s: stage, ch: c, book: book.value }, st = core.state(stage.id), open = core.unlocked(c, stage.id);
  const label = {
    mastered: "已完成：举一反三通过", default: "建档时默认已会", practiced: "正在学：练习通过了",
    explained: "正在学：讲过了", none: open ? "可以挑战这一关" : "还没解锁",
  }[st];

  const done = STEP_DONE[st] || 0;
  const steps = STEPS.map((name, i) => ({ name, n: i + 1, cls: i < done ? "ok" : i === done && open ? "now" : "" }));

  // 下一步要发给 AI 的话：锁着就先去先修，点亮了就推荐下一关
  let target = hit, note = "";
  const missing = core.prereqsOf(c, stage.id).filter((p) => !isDone(core.state(p))).map((p) => core.findStage(p, c.id)).filter(Boolean);
  if (!open && isDoing(st)) {
    // 已经开始学的关卡（比如补差时先学了它）：照常往下走，只提醒先修还没点亮
    note = "先修「" + missing.map((m) => m.s.name).join("」「") + "」还没点亮，学完这关记得回去补";
  } else if (!open) {
    const blocker = missing[0];
    if (blocker) { target = blocker; note = "这一关还锁着，先去闯「" + blocker.s.name + "」"; }
  } else if (isDone(st)) {
    const nx = core.nextAfter(hit);
    if (nx) { target = nx; note = "这一关已经点亮，接着闯「" + nx.s.name + "」"; } else { target = null; note = "这一关已经点亮"; }
  }
  const prompt = target && core.promptFor(target);

  const refOf = (id) => {
    const h = core.findStage(id, c.id), r = (book.value.refs || {})[id];
    return { name: h ? h.s.name : r ? r.name : id, ch: h ? h.ch.id : r ? r.ch : "", book: h ? h.book.name : r ? r.bookName : "" };
  };
  const chip = (id, showBook) => {
    const x = core.state(id), r = refOf(id);
    return { id, ch: r.ch, cls: isDone(x) ? "done" : isDoing(x) ? "doing" : "", label: (showBook && r.book ? r.book + " · " : "") + r.name };
  };
  const here = core.bookRank(bookOf(c.id));
  return {
    stage, label, steps, note, prompt, canSkip: !isDone(st),
    jumpTarget: target && target.s.id !== stage.id ? { ch: target.ch.id, id: target.s.id } : null,
    needs: core.prereqsOf(c, stage.id).map((x) => chip(x, bookOf(x) !== props.view.book)),
    unlocksIn: c.roads.filter((r) => r[0] === stage.id).map((r) => chip(r[1], false)),
    unlocksFar: (stage.unlocksFar || []).filter((x) => core.bookRank(bookOf(x)) >= here).map((x) => chip(x, true)),
  };
});

// ---------- 单元小结（点地图终点那一站）：单元复习 + 一道难题
const u = computed(() => {
  if (props.view.sel !== "@unit" || !ch.value) return null;
  const core = props.core, c = ch.value, tu = core.tally(c.stages), marks = core.unitMarks(c.id);
  const stages = c.stages.slice().sort((a, b) => a.layer - b.layer || a.order - b.order)
    .map((x) => ({ id: x.id, name: x.name, stars: starCount(core.state(x.id)), done: isDone(core.state(x.id)) }));
  return { ch: c, tu, marks, stages, left: tu.total - tu.done, canReview: tu.done > 0, canExplore: tu.total > 0 && tu.done === tu.total };
});
const ubtn = ref({ review: { label: "", done: false, busy: false }, explore: { label: "", done: false, busy: false } });
watch(() => [props.view.sel, props.view.chapter], () => { ubtn.value = { review: { label: "", done: false, busy: false }, explore: { label: "", done: false, busy: false } }; });
async function sendUnit(kind) {
  const b = ubtn.value[kind];
  b.busy = true;
  const text = kind === "review" ? props.core.unitReviewPrompt(u.value.ch) : props.core.unitExplorePrompt(u.value.ch);
  const r = await sendOrCopy(props.core.inPanel, text, {
    what: kind === "review" ? "单元复习" : "一道难题", sent: "已发给小高老师，马上出题", copied: "已复制，去 WorkBuddy 粘贴",
    copyFailed: "没复制成功，请手动复制", failCopied: "没发出去，已经复制好了，去对话里粘贴", failManual: "没发出去，请稍后再试",
  });
  ubtn.value[kind] = { label: r.label, done: r.done, busy: false };
}

// 发送 / 复制按钮：换了一关、或者进度变了，按钮恢复原样
const btn = ref({ label: "", done: false, busy: false });
const diagLabel = ref("复制诊断信息");
watch(() => d.value && d.value.prompt && d.value.prompt.text, () => { btn.value = { label: "", done: false, busy: false }; diagLabel.value = "复制诊断信息"; });
async function send() {
  btn.value.busy = true;
  const r = await sendOrCopy(props.core.inPanel, d.value.prompt.text, {
    what: "发给小高老师", sent: "已发给小高老师，回到对话看看", copied: "已复制，去 WorkBuddy 粘贴",
    copyFailed: "没复制成功，请手动选中上面的文字复制",
    failCopied: "没发出去，已经复制好了，去对话里粘贴", failManual: "没发出去，请手动选中上面的文字复制",
  });
  btn.value = { label: r.label, done: r.done, busy: false };
}
// 「我已经会了」：发一段跳关挑战的话给小高老师
const skip = ref({ label: "", done: false, busy: false });
watch(() => props.view.sel, () => { skip.value = { label: "", done: false, busy: false }; });
async function sendSkip() {
  skip.value.busy = true;
  const r = await sendOrCopy(props.core.inPanel, props.core.skipPrompt({ s: s.value, ch: ch.value, book: book.value }), {
    what: "我已经会了", sent: "已发给小高老师，马上出挑战题", copied: "已复制，去 WorkBuddy 粘贴",
    copyFailed: "没复制成功，请手动复制", failCopied: "没发出去，已经复制好了，去对话里粘贴", failManual: "没发出去，请稍后再试",
  });
  skip.value = { label: r.label, done: r.done, busy: false };
}
async function copyDiag() {
  const H = host();
  const ok = await copyText(H && H.diagnostics ? H.diagnostics() : "（没有诊断信息）");
  diagLabel.value = ok ? "已复制诊断信息" : "复制失败";
}

// 位置：选中那关的右边，放不下放左边，上下夹在地图框里
function place() {
  const el = pnl.value, main = props.mainEl;
  if (!el || !main || !(d.value || u.value)) return;
  if (document.documentElement.getAttribute("data-shape") === "tall") { el.style.left = ""; el.style.top = ""; return; }
  const mr = main.getBoundingClientRect();
  const node = main.querySelector('.stage[data-id="' + CSS.escape(props.view.sel) + '"]');
  const r = node ? node.getBoundingClientRect() : null, pw = el.offsetWidth, ph = el.offsetHeight;
  let x, y;
  if (r && r.width) {
    const right = r.right - mr.left + 14, left = r.left - mr.left - pw - 14;
    x = right + pw <= mr.width - 8 ? right : left >= 8 ? left : Math.max(8, Math.min(mr.width - pw - 8, r.left - mr.left));
    y = r.top - mr.top + r.height / 2 - ph / 2;
  } else { x = mr.width - pw - 12; y = 12; }
  y = Math.max(8, Math.min(mr.height - ph - 8, y));
  el.style.left = Math.round(x) + "px"; el.style.top = Math.round(y) + "px";
}
watch([d, u], () => nextTick(place), { flush: "post" });
defineExpose({ place });
</script>

<template>
  <aside ref="pnl" class="panel pop" :class="{ open: !!d || !!u }" aria-live="polite">
    <template v-if="u">
      <button class="pop-close" type="button" aria-label="关闭" @click="emit('close')">×</button>
      <span class="kind"><svg viewBox="0 0 64 56"><use href="#i-cup"/></svg>单元小结</span>
      <span class="status">已点亮 {{ u.tu.done }} / {{ u.tu.total }} 关</span>
      <h3>{{ u.ch.name }}</h3>
      <div class="unit-part">
        <div class="p-head">单元复习<em v-if="u.marks.reviewed" class="u-mark">{{ u.marks.reviewed }} 复习过</em></div>
        <div class="hint">用 3–5 道挑战题复习已点亮的关卡，不加星。</div>
        <button class="copy" :class="{ done: ubtn.review.done }" type="button" :disabled="!u.canReview || ubtn.review.busy" @click="sendUnit('review')">
          {{ ubtn.review.label || (u.canReview ? (core.inPanel ? "开始单元复习" : "复制「单元复习」") : "先点亮一关再来复习") }}
        </button>
      </div>
      <div class="unit-part explore" :class="{ locked: !u.canExplore }">
        <div class="p-head">一道难题<em v-if="u.marks.explored" class="u-mark gold">已得难题徽章</em></div>
        <div class="hint">一道压轴题，分 2–5 问。用前面的发现解开最后一问，赢得难题徽章。</div>
        <button class="copy" :class="{ done: ubtn.explore.done }" type="button" :disabled="!u.canExplore || ubtn.explore.busy" @click="sendUnit('explore')">
          {{ ubtn.explore.label || (u.canExplore ? (core.inPanel ? (u.marks.explored ? "再来一道难题" : "挑战一道难题") : "复制「一道难题」") : "再点亮 " + u.left + " 关就能挑战") }}
        </button>
      </div>
      <ul class="unit-list" aria-label="本单元关卡">
        <li v-for="x in u.stages" :key="x.id" :class="{ done: x.done }">
          <span class="u-stars"><svg v-for="k in 3" :key="k" viewBox="0 0 24 24" :class="{ on: k <= x.stars }"><use href="#i-star"/></svg></span>{{ x.name }}
        </li>
      </ul>
    </template>
    <template v-else-if="d">
      <button class="pop-close" type="button" aria-label="关闭" @click="emit('close')">×</button>
      <span class="kind"><svg viewBox="0 0 24 24" fill="#6b6878"><use :href="d.stage.kind === 'skill' ? '#i-ruler' : '#i-bulb'"/></svg>{{ d.stage.kind === "skill" ? "技能" : "概念" }}</span>
      <span class="status">{{ d.label }}</span>
      <h3>{{ d.stage.name }}</h3>
      <ol class="steps">
        <li v-for="st in d.steps" :key="st.n" :class="st.cls">
          <span><svg v-if="st.cls === 'ok'" viewBox="0 0 24 24"><use href="#i-check"/></svg><template v-else>{{ st.n }}</template></span>{{ st.name }}
        </li>
      </ol>
      <div v-if="d.stage.text" class="text">{{ d.stage.text }}<div v-if="d.stage.formula" class="formula">{{ d.stage.formula }}</div></div>

      <div v-if="d.prompt || d.note" class="next">
        <div v-if="d.note" class="note">{{ d.note }}
          <button v-if="d.jumpTarget" class="link" type="button" @click="emit('jump', d.jumpTarget.ch, d.jumpTarget.id)">去这一关</button>
        </div>
        <template v-if="d.prompt">
          <div class="p-head">{{ d.prompt.title }}</div>
          <pre class="prompt">{{ d.prompt.text }}</pre>
          <button class="copy" :class="{ done: btn.done }" type="button" :disabled="btn.busy" @click="send">
            {{ btn.label || (core.inPanel ? "发给小高老师" : "复制这段话") }}
          </button>
          <div class="hint">{{ core.inPanel ? "点一下，这段话就发到对话里了" : "复制后，粘贴到 WorkBuddy 里发送" }}</div>
        </template>
      </div>

      <div v-if="d.canSkip" class="skip">
        <button class="skip-btn" :class="{ done: skip.done }" type="button" :disabled="skip.busy" @click="sendSkip">
          {{ skip.label || "我已经会了 · 直接挑战" }}
        </button>
        <div class="hint">不用讲解，做一组更难的题，过了直接点亮三颗星</div>
      </div>

      <h4>先要会</h4>
      <div class="chips">
        <button v-for="c in d.needs" :key="c.id" class="chip" :class="c.cls" type="button" @click="emit('jump', c.ch, c.id)">{{ c.label }}</button>
        <span v-if="!d.needs.length" class="chip">不用先学别的</span>
      </div>
      <template v-if="d.unlocksIn.length">
        <h4>闯过这一关，能解锁</h4>
        <div class="chips"><button v-for="c in d.unlocksIn" :key="c.id" class="chip" :class="c.cls" type="button" @click="emit('jump', c.ch, c.id)">{{ c.label }}</button></div>
      </template>
      <template v-if="d.unlocksFar.length">
        <h4>学会了，还能跳去学</h4>
        <div class="chips"><button v-for="c in d.unlocksFar" :key="c.id" class="chip" :class="c.cls" type="button" @click="emit('jump', c.ch, c.id)">{{ c.label }}</button></div>
      </template>
      <div v-if="core.inPanel" class="diag">发送有问题？家长可以<button type="button" @click="copyDiag">{{ diagLabel }}</button></div>
    </template>
  </aside>
</template>
