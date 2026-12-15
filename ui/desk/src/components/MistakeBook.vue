<script setup>
// 错题本（盖在地图上，跟着当前科目）：练习里第一次答错的题自动收进来，卷子上的错题点「录入错题」发给小高老师分析后登记。
// 分页：待消 / 可以消 / 已消；按错因、知识点、来源筛。勾几道点「再挑战」，小高老师出同类题，全部一次做对才「可以消」，
// 孩子自己选消掉还是再练一组。在右侧面板里改错因、消掉直接写档案（boot.mistake）；网页文件里这些都变成复制一段话。
import { computed, reactive, ref, watch } from "vue";
import { sendOrCopy, copyText } from "../bridge.js";

const props = defineProps({ core: Object, act: Function, savePhoto: Function, archive: String, archiveNow: Function, checkArchive: Function });
// 错题本打开时是哪个孩子的档案：改错因、传照片、发消息都带着它；中途换了档案（重新建档、换了孩子）就不发，草稿不会进别人的档案
const bound = props.archive || "";
const stale = () => !!(props.archiveNow && bound && props.archiveNow() !== bound);
const SWITCHED = "学习档案换了：这份草稿没有发出去。请回到地图重新打开错题本";
const emit = defineEmits(["close"]);

const LET = "ABCDEF";
const TABS = [["open", "待消"], ["ready", "可以消"], ["cleared", "已消"]];
const ORIGIN = { practice: "练习里的", paper: "卷子上的" };

const book = computed(() => props.core.XG.mistakes || { items: [], causes: {} });
const causes = computed(() => book.value.causes || {});
const local = reactive({});   // 刚在这里改过、档案还没刷新回来的：{ id: { cause, status } }
watch(() => props.core.XG, () => { for (const k of Object.keys(local)) delete local[k]; });
const all = computed(() => book.value.items.map((m) => ({ ...m, ...(local[m.id] || {}) })));

const f = reactive({ tab: "open", cause: "", node: "", origin: "" });
const counts = computed(() => Object.fromEntries(TABS.map(([k]) => [k, all.value.filter((m) => m.status === k).length])));
const inTab = computed(() => all.value.filter((m) => m.status === f.tab));
const causeChips = computed(() => {
  const n = {};
  inTab.value.forEach((m) => { const k = m.cause || "none"; n[k] = (n[k] || 0) + 1; });
  return Object.keys(causes.value).concat(["none"]).filter((k) => n[k]).map((k) => ({ k, name: k === "none" ? "待分析" : causes.value[k], n: n[k] }));
});
const nodes = computed(() => [...new Map(inTab.value.filter((m) => m.node).map((m) => [m.node, m.nodeName || m.node])).entries()]);
const origins = computed(() => [...new Set(inTab.value.map((m) => m.origin))]);
const shown = computed(() => inTab.value.filter((m) =>
  (!f.cause || (m.cause || "none") === f.cause) && (!f.node || m.node === f.node) && (!f.origin || m.origin === f.origin)));
watch(() => f.tab, () => { f.cause = ""; f.node = ""; f.origin = ""; picked.value = []; });

// ---------- 题目怎么显示
const qtext = (q) => (q.scene ? q.scene + "\n" : "") + (q.q || "");
function rightAnswer(q) {
  const a = q.answer;
  if (q.type === "choice" && q.options) return LET[a] + "　" + q.options[a];
  if (q.type === "multi" && Array.isArray(a)) return a.map((k) => LET[k]).join("");
  if (q.type === "truefalse") return a ? "对" : "错";
  if (q.type === "match" && q.pairs) return q.pairs.map((p) => p[0] + " → " + p[1]).join("；");
  if (q.type === "order" && q.items) return q.items.join(" → ");
  if (Array.isArray(a)) return a.join(" 或 ");
  return a === undefined || a === null ? "" : String(a);
}
function optClass(m, k) {
  const q = m.q, a = q.answer, right = Array.isArray(a) ? a.includes(k) : a === k;
  const first = String((m.tries || [])[0] || "");
  return { right, picked: !right && first.includes(LET[k]) };
}
const tries = (m) => (m.tries || []).filter((x) => x !== undefined && x !== null && x !== "");

// ---------- 勾选、再挑战
const picked = ref([]);
const pickedItems = computed(() => all.value.filter((m) => picked.value.includes(m.id)));
const btn = reactive({});
async function redo(list, key) {
  btn[key] = { busy: true };
  const r = await sendOrCopy(props.core.inPanel, props.core.mistakeRedoPrompt(list), {
    what: "再挑战错题", sent: "已发给小高老师", copied: "已复制，去 WorkBuddy 粘贴",
    copyFailed: "没复制成功", failCopied: "没发出去，已复制", failManual: "没发出去，请稍后再试",
  });
  btn[key] = { label: r.label, done: r.done };
  if (r.done && key === "bar") setTimeout(() => { picked.value = []; btn.bar = null; }, 1800);
}
const label = (key, text) => (btn[key] && btn[key].label) || (props.core.inPanel ? text : "复制：" + text);

// ---------- 改错因、消掉
const toast = ref("");
const big = ref(null);   // 点卡片上的照片放大看
function say(t) { toast.value = t; setTimeout(() => { if (toast.value === t) toast.value = ""; }, 2600); }
async function edit(m, action, cause) {
  if (stale()) { say(SWITCHED); return; }
  if (props.core.inPanel && props.act) {
    try {
      const r = await props.act(action, m.id, cause, bound);
      local[m.id] = { ...(local[m.id] || {}), cause: r.cause, status: r.status, ...(action === "cause" ? { causeBy: "child", why: "自己选的" } : {}) };
      say(action === "clear" ? "消掉了，在「已消」里还能看到" : "错因改成了「" + causes.value[cause] + "」");
    } catch (e) {
      say("没改成：" + ((e && e.message) || "请稍后再试"));
    }
    return;
  }
  const ok = await copyText(props.core.mistakeEditPrompt(m, action, cause));
  say(ok ? "已复制，去 WorkBuddy 粘贴给小高老师" : "没复制成功");
}
function pickCause(m, e) {
  const k = e.target.value;
  e.target.value = "";
  if (k && k !== m.cause) edit(m, "cause", k);
}

// ---------- 录入卷子上的错题
const entry = ref(false);
const form = reactive({ q: "", work: "", answer: "", source: "" });
const sent = ref(null);
const models = computed(() => book.value.models || []);

// 照片：选文件 / 拍照、粘贴截图、拖进来。原图压到长边 2400（字够清楚），另做一张 720 的小图给卡片显示。
// 只在右侧面板里能存进学习档案；网页文件里请孩子把照片直接发到对话里
const canPhoto = computed(() => props.core.inPanel && !!props.savePhoto);
const photos = ref([]);   // { id, url（小图，预览用）, data, thumb, warn, saved: { path, abs } }
const PHOTO_MAX = 4;
const photoErr = ref("");
function loadImg(file) {
  return new Promise((ok, bad) => {
    const url = URL.createObjectURL(file), img = new Image();
    img.onload = () => { ok(img); setTimeout(() => URL.revokeObjectURL(url), 1000); };
    img.onerror = () => { URL.revokeObjectURL(url); bad(new Error("读不了这张图片")); };
    img.src = url;
  });
}
function toJpeg(img, side, q) {
  const k = Math.min(1, side / Math.max(img.naturalWidth, img.naturalHeight));
  const c = document.createElement("canvas");
  c.width = Math.round(img.naturalWidth * k); c.height = Math.round(img.naturalHeight * k);
  const g = c.getContext("2d");
  g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
  g.drawImage(img, 0, 0, c.width, c.height);
  return c;
}
// 清楚不清楚：缩到 400 宽算拉普拉斯方差，太小多半是糊的（只提醒，不拦）
function sharpness(img) {
  const c = toJpeg(img, 400, 1), g = c.getContext("2d"), { width: w, height: h } = c;
  const d = g.getImageData(0, 0, w, h).data, gray = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) gray[i] = d[i * 4] * 0.299 + d[i * 4 + 1] * 0.587 + d[i * 4 + 2] * 0.114;
  let sum = 0, sq = 0, n = 0;
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    const i = y * w + x, v = gray[i - 1] + gray[i + 1] + gray[i - w] + gray[i + w] - 4 * gray[i];
    sum += v; sq += v * v; n++;
  }
  return n ? sq / n - (sum / n) ** 2 : 0;
}
async function addFiles(list) {
  photoErr.value = "";
  for (const file of [...(list || [])].filter((f) => f.type.startsWith("image/"))) {
    if (photos.value.length >= PHOTO_MAX) { photoErr.value = "最多 " + PHOTO_MAX + " 张，一道题拍清楚就够了"; break; }
    try {
      const img = await loadImg(file);
      const short = Math.min(img.naturalWidth, img.naturalHeight);
      const warn = short < 900 ? "照片有点小，字可能看不清：离近一点、拍整道题再试试"
        : sharpness(img) < 40 ? "照片好像有点糊：拿稳、对好焦再拍一张更好" : "";
      const thumb = toJpeg(img, 720, 0.75).toDataURL("image/jpeg", 0.75);
      photos.value.push({ id: Date.now() + Math.random(), url: thumb, thumb, data: toJpeg(img, 2400, 0.92).toDataURL("image/jpeg", 0.92), warn, saved: null });
    } catch (e) { photoErr.value = (e && e.message) || "读不了这张图片"; }
  }
}
function onPick(e) { addFiles(e.target.files); e.target.value = ""; }
function onPaste(e) { const fs = [...((e.clipboardData && e.clipboardData.files) || [])]; if (fs.length) { e.preventDefault(); addFiles(fs); } }
const dragOver = ref(false);
function onDrop(e) { dragOver.value = false; addFiles(e.dataTransfer && e.dataTransfer.files); }
function dropPhoto(p) { photos.value = photos.value.filter((x) => x !== p); }

async function sendEntry() {
  if (!form.q.trim() && !photos.value.length) { sent.value = { label: "先写上题目或者拍张照片", done: false }; return; }
  if (stale()) { sent.value = { label: SWITCHED, done: false }; return; }
  sent.value = { busy: true };
  const saved = [];
  for (const p of photos.value) {
    if (!p.saved) {
      if (stale()) { sent.value = { label: SWITCHED, done: false }; return; }
      try { p.saved = await props.savePhoto(p.data, p.thumb, bound); } catch (e) {
        sent.value = { label: stale() || /档案/.test((e && e.message) || "") ? SWITCHED : "照片没传上：直接在对话里发照片也行", done: false };
        return;
      }
    }
    saved.push(p.saved);
  }
  // 发给小高老师以前再核对一次（学习台可能还没发现档案换了）：不是这个档案就不发
  if (stale() || (props.core.inPanel && bound && props.checkArchive && !(await props.checkArchive(bound)))) {
    sent.value = { label: SWITCHED, done: false };
    return;
  }
  const r = await sendOrCopy(props.core.inPanel, props.core.mistakeEntryPrompt(form, saved), {
    what: "录入错题", sent: "已发给小高老师，回到对话看分析", copied: "已复制，去 WorkBuddy 粘贴",
    copyFailed: "没复制成功", failCopied: "没发出去，已复制", failManual: "没发出去，请稍后再试",
  });
  sent.value = { label: r.label, done: r.done };
  if (r.done) setTimeout(() => { entry.value = false; sent.value = null; photos.value = []; Object.assign(form, { q: "", work: "", answer: "", source: "" }); }, 2200);
}
</script>

<template>
  <div class="mb-wrap">
    <section class="mb" role="dialog" aria-label="错题本">
      <header class="mb-head">
        <div class="mb-title"><span class="kicker">错题本</span><h3>{{ core.XG.subjectName }}错题本</h3></div>
        <div class="mb-acts">
          <button class="go" type="button" @click="entry = true; sent = null">录入错题</button>
          <button class="later" type="button" @click="emit('close')">回到地图</button>
        </div>
      </header>

      <nav class="mb-tabs">
        <button v-for="[k, n] in TABS" :key="k" type="button" :class="{ on: f.tab === k }" @click="f.tab = k">{{ n }}<i>{{ counts[k] }}</i></button>
      </nav>

      <div v-if="inTab.length" class="mb-filters">
        <button type="button" class="chip" :class="{ on: !f.cause }" @click="f.cause = ''">全部错因</button>
        <button v-for="c in causeChips" :key="c.k" type="button" class="chip" :class="[c.k, { on: f.cause === c.k }]" @click="f.cause = f.cause === c.k ? '' : c.k">{{ c.name }} {{ c.n }}</button>
        <select v-if="nodes.length > 1" v-model="f.node" aria-label="知识点"><option value="">全部知识点</option><option v-for="[id, n] in nodes" :key="id" :value="id">{{ n }}</option></select>
        <select v-if="origins.length > 1" v-model="f.origin" aria-label="来源"><option value="">练习和卷子</option><option v-for="o in origins" :key="o" :value="o">{{ ORIGIN[o] || o }}</option></select>
      </div>

      <div class="mb-list">
        <p v-if="!shown.length" class="mb-empty">
          {{ f.tab === "open" ? (all.length ? "没有待消的错题了，真棒！" : "还没有错题。练习里第一次答错的题会自动收到这里；卷子上的错题点「录入错题」。")
            : f.tab === "ready" ? "还没有可以消的。勾上待消的错题点「再挑战」，同类题全部一次做对就能消。" : "还没有消掉的错题。" }}
        </p>
        <article v-for="m in shown" :key="m.id" class="mcard" :class="m.status">
          <div class="mc-top">
            <label v-if="m.status !== 'cleared'" class="pick"><input v-model="picked" type="checkbox" :value="m.id" :aria-label="'选这道：' + (m.nodeName || '')"></label>
            <b>{{ m.nodeName || "还没对到知识点" }}</b>
            <span class="tag">{{ (m.from && m.from.label) || "" }} · {{ m.addedAt }}</span>
            <span v-if="m.selfFixed" class="tag ok">自己改对</span>
            <span v-if="(m.challenges || []).length" class="tag">挑战过 {{ m.challenges.length }} 次</span>
          </div>
          <p class="mc-q">{{ qtext(m.q) }}</p>
          <div v-if="(m.photos || []).some((p) => p.thumb)" class="mc-photos">
            <button v-for="p in m.photos.filter((x) => x.thumb)" :key="p.path" type="button" @click="big = p.thumb"><img :src="p.thumb" alt="题目照片"></button>
          </div>
          <div v-if="m.q.svg" class="mc-fig" v-html="m.q.svg"></div>
          <p v-else-if="m.q.visual" class="mc-note">（这道题有示意图）</p>
          <ol v-if="m.q.options" class="mc-opts">
            <li v-for="(o, k) in m.q.options" :key="k" :class="optClass(m, k)"><i>{{ LET[k] }}</i>{{ o }}</li>
          </ol>
          <dl class="mc-ans">
            <template v-if="tries(m).length"><dt>我的作答</dt><dd><span v-for="(t, k) in tries(m)" :key="k" class="try" :class="{ ok: m.selfFixed && k === tries(m).length - 1 }">{{ tries(m).length > 1 ? "第 " + (k + 1) + " 次 " : "" }}{{ t }}</span></dd></template>
            <template v-if="(m.work || []).length"><dt>我的过程</dt><dd class="pre">{{ m.work.join("\n") }}</dd></template>
            <template v-if="rightAnswer(m.q)"><dt>正确答案</dt><dd>{{ rightAnswer(m.q) }}</dd></template>
            <template v-if="m.q.explain"><dt>讲解</dt><dd class="pre">{{ m.q.explain }}</dd></template>
            <template v-if="m.solution"><dt>解法</dt><dd class="pre">{{ m.solution }}</dd></template>
          </dl>
          <div class="mc-cause">
            <span class="cause" :class="m.cause || 'none'">{{ causes[m.cause] || "待分析" }}</span>
            <span class="why">{{ m.why || (m.cause ? "" : "讲评时小高老师会问你当时怎么想的") }}</span>
            <select v-if="m.status !== 'cleared'" class="recause" aria-label="改错因" @change="pickCause(m, $event)">
              <option value="">改错因</option><option v-for="(n, k) in causes" :key="k" :value="k">{{ n }}</option>
            </select>
          </div>
          <div v-if="m.status === 'open'" class="mc-btns">
            <button class="later" :class="{ done: btn[m.id] && btn[m.id].done }" type="button" :disabled="btn[m.id] && btn[m.id].busy" @click="redo([m], m.id)">{{ label(m.id, "再挑战这道") }}</button>
          </div>
          <div v-else-if="m.status === 'ready'" class="mc-btns">
            <span class="ready-note">同类题全部做对了，消不消你说了算</span>
            <button class="go" type="button" @click="edit(m, 'clear')">{{ core.inPanel ? "消掉" : "复制：消掉" }}</button>
            <button class="later" :class="{ done: btn[m.id] && btn[m.id].done }" type="button" @click="redo([m], m.id)">{{ label(m.id, "再练一组") }}</button>
          </div>
          <p v-else class="mc-note">已消 · {{ m.clearedAt }}</p>
        </article>
      </div>

      <footer v-if="picked.length" class="mb-bar">
        <span>已选 {{ picked.length }} 道</span>
        <button class="go" :class="{ done: btn.bar && btn.bar.done }" type="button" :disabled="btn.bar && btn.bar.busy" @click="redo(pickedItems, 'bar')">{{ label("bar", "再挑战（" + picked.length + " 道）") }}</button>
        <button class="later" type="button" @click="picked = []">取消</button>
      </footer>
      <div v-if="toast" class="map-toast">{{ toast }}</div>
    </section>

    <div v-if="big" class="gate-wrap ph-big" @click="big = null"><img :src="big" alt="题目照片（放大）"></div>
    <div v-if="entry" class="gate-wrap" @click.self="entry = false">
      <section class="gate mb-entry" role="dialog" aria-label="录入错题" @paste="onPaste">
        <span class="kicker">录入错题</span>
        <h3>卷子、作业上的错题</h3>
        <p>拍照或写好发给小高老师，他会问你当时怎么想的，找出错因、讲清楚解法，再记进错题本。</p>
        <div v-if="canPhoto" class="ph-zone" :class="{ over: dragOver }" @dragover.prevent="dragOver = true" @dragleave="dragOver = false" @drop.prevent="onDrop">
          <div class="ph-list">
            <figure v-for="p in photos" :key="p.id" :class="{ warn: p.warn }">
              <img :src="p.url" alt="题目照片"><button type="button" aria-label="去掉这张" @click="dropPhoto(p)">×</button>
              <figcaption v-if="p.warn">{{ p.warn }}</figcaption>
            </figure>
            <label v-if="photos.length < PHOTO_MAX" class="ph-add">
              <input type="file" accept="image/*" capture="environment" multiple @change="onPick">
              <b>拍照 / 选照片</b><small>也可以粘贴截图、拖进来</small>
            </label>
          </div>
          <p v-if="photoErr" class="ph-err">{{ photoErr }}</p>
          <ul class="ph-tips">
            <li>光线亮一点，别反光；手机和纸平行，正对着拍</li>
            <li>整道题拍全，图形也拍进去；一张照片一道题</li>
            <li>拍完放大看一眼，小字、上标、根号都要看得清</li>
          </ul>
        </div>
        <p v-else class="ph-note">网页文件里传不了照片：复制这段话发出去以后，把照片直接拖进对话里。</p>
        <label>题目<textarea v-model="form.q" rows="3" :placeholder="canPhoto ? '拍了照片可以不写；写上更好（题干，选择题把选项也写上）' : '题干，选择题把选项也写上'"></textarea></label>
        <label>我的解题过程和答案<textarea v-model="form.work" rows="3" placeholder="一行写一步，打字或语音都行；写在卷子上的可以一起拍进照片"></textarea></label>
        <div class="row">
          <label>正确答案<input v-model="form.answer" placeholder="可以不填"></label>
          <label>来源<input v-model="form.source" placeholder="比如：期中考试"></label>
        </div>
        <p v-if="models.length" class="model-tip"><b>难题换个强模型</b>几何压轴、要好几步推理的大题，建议在 WorkBuddy 里把模型换成 {{ models.join("、") }} 这类高等级模型，别用 flash 一类的快速模型，它们容易看错题、算错。</p>
        <div class="gate-btns">
          <button class="go" :class="{ done: sent && sent.done }" type="button" :disabled="sent && sent.busy" @click="sendEntry">{{ (sent && sent.label) || (core.inPanel ? "发给小高老师" : "复制：发给小高老师") }}</button>
          <button class="later" type="button" @click="entry = false">取消</button>
        </div>
      </section>
    </div>
  </div>
</template>
