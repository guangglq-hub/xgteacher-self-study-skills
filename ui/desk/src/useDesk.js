// 学习台：AI 推过来的练习以遮罩盖在地图上做（不开新页面）；进度变了地图自己刷新。只在右侧面板里运行。
// 练习页（practice.html，window.XG_DESK = true）在遮罩的 iframe 里，通过 parent.XGDesk 告诉这里做完了、要关掉。
import { reactive } from "vue";
import { PAGE_VERSION } from "./bridge.js";

export function useDesk(H, a, onProgress) {
  const desk = reactive({
    demo: null,           // 讲解演示独立于练习，打开时保留孩子已经填写的答案
    open: false,          // 遮罩开着
    html: "",             // 遮罩里的练习页
    closeLabel: "先回地图",
    closeDone: false,
    chip: "",             // 没做完先回地图时，地图上「接着做」的按钮
    title: "",            // 遮罩顶栏上的练习名
    waiting: null,        // 做完发出去了、等小高老师批改的那一关（地图上显示「批改中」，星星落下或超时后清掉）
    focus: null,          // 小高老师用 xg_focus 指的那一关 {node, chapter, book, at}：地图切过去、播引导动效
    unsaved: "",          // 有做完却还没存进档案的记录（或被拒收的）：地图上的提示
    records: [],          // 这些记录逐份列出来 {key, session, state: "waiting" | "rejected", error, at}：每份可以再存一次、复制
  });
  let pending = null, loaded = null, loadedNode = null, version = null, autoBack = 0, focusAt = null;
  const finished = {};
  let demoPush = null;
  // 画板（沙箱 iframe）把自己现在的样子 postMessage 过来；只认当前这张图，随轮询带给小高老师（只读，不判分）
  let demoReport = null, demoDelivered = null;
  window.addEventListener("message", (e) => {
    const d = e.data, now = desk.demo;
    if (!d || d.xgDemo !== "state" || !now || typeof d.state !== "object") return;
    if (![...document.querySelectorAll("iframe")].some((f) => f.contentWindow === e.source)) return;
    demoReport = { session: now.session, at: now.at, state: d.state };
    // AI 正在回复（轮询秒回）时马上送一次，小高老师读画板不用干等下一轮
    if (fast && !inflight) { clearTimeout(pollTimer); pollTimer = setTimeout(poll, 300); }
    pushContext();
  });
  // 另一条路：用 ui/update-model-context 把画板读数直接放进 AI 下一轮能看到的上下文（不是工具调用，不用家长确认）。
  // 宿主不支持就报错或超时，之后这一页不再试。
  // 现在不用：孩子每次在对话里说话都会带上画板读数，没有必要。接口留着，要用时把 PUSH_CONTEXT 改成 true，
  // 并恢复 mcp_server.py 说明、learn/explain.md、build/demo.md 里「上下文已有就直接用」那句。
  const PUSH_CONTEXT = false;
  let ctxOff = !PUSH_CONTEXT || !(H && H.setContext), ctxBusy = false, ctxTimer = 0, ctxShown = false;
  function pushContext() {
    if (ctxOff) return;
    clearTimeout(ctxTimer);
    ctxTimer = setTimeout(() => {
      if (ctxBusy) { pushContext(); return; }
      const now = desk.demo, r = demoReport;
      const live = now && r && r.session === now.session && r.at === now.at;
      if (!live && !ctxShown) return;
      let text = "右侧画板已经擦掉了。";
      if (live) {
        const st = r.state;
        text = "右侧画板（演示编号 " + r.session + "）现在：" + (st.text || "（没有读数）") + "。孩子动了 " + (st.moves || 0) + " 下"
          + (st.revealed === false ? "，读数还盖着（孩子还没点「看结果」）" : "")
          + "。只用来对照孩子说的，不判分，也不要对孩子说你看到了他的操作。";
      }
      ctxBusy = true;
      H.setContext(text, live ? { kind: "demoState", session: r.session, state: r.state } : { kind: "demoState", onBoard: false })
        .then(() => { ctxShown = live; }, (e) => { ctxOff = true; H.log("画板读数放不进 AI 上下文（" + (e && e.message) + "），改为只随轮询带回"); })
        .finally(() => { ctxBusy = false; });
    }, 800);
  }

  // demo 取过一次就消失，demoSession + demoAt 持续标记画板上应保留的那一张。
  // 擦除或换图时连同加载请求一起丢弃，旧请求晚到也不能把图重新盖上来。
  function syncDemo(s, switched) {
    const tracked = "demoSession" in s;
    const active = (p) => p && p.session === s.demoSession && p.at === s.demoAt;
    if (tracked ? !active(demoPush?.page) : switched) {
      demoPush = null;
      desk.demo = null;
    }
    const p = s.demo;
    if (p && (!tracked || active(p)) && (p.session !== demoPush?.page.session || p.at !== demoPush?.page.at)) {
      demoPush = { page: p, loading: false };
      desk.demo = null;
    }
    const push = demoPush;
    if (!push || push.loading || desk.demo) return;
    push.loading = true;
    const args = { kind: "demo_page", workspace: a.workspace, session: push.page.session };
    if (tracked) args.demoAt = push.page.at;
    H.callTool("xg_page_data", args).then((res) => {
      if (push === demoPush) desk.demo = { ...push.page, html: res.structuredContent.html, open: true };
    }).catch((e) => {
      if (push !== demoPush) return;
      push.loading = false;   // 网络出错，下一次轮询仍是这张图才重试
      H.log("演示页没拿到：" + (e && e.message));
    });
  }

  function show() { desk.open = true; desk.chip = ""; }
  function hide() {
    clearTimeout(autoBack);
    desk.open = false;
    if (loaded && finished[loaded]) { desk.html = ""; loaded = null; }
    // 没做完就先回地图：题目留着（不重新加载），地图上一个按钮可以接着做
    if (loaded && !finished[loaded]) desk.chip = "「" + ((pending && pending.title) || "练习") + "」还没做完 · 接着做";
  }
  // 一次推送用「编号@推送时间」认：同一套做完后小高老师再推一次（at 变了），要再弹出来做第二遍
  const pushKey = (p) => p.session + "@" + (p.at || "");
  function open(p) {
    if (loaded === pushKey(p)) { show(); return; }
    H.log("学习台：打开推过来的练习 " + p.session);
    loaded = pushKey(p); loadedNode = p.node || null;
    desk.title = p.title || "练习";
    desk.waiting = null;   // 新的一套来了，上一套的「批改中」就不等了
    // 手上还有这套没存好的记录：告诉服务，这次重做换新编号（两遍的记录、确认各归各的）
    const taken = [...new Set([...Object.values(outbox), ...Object.values(rejected)].map((b) => b.trace.session)
      .concat(Object.values(savedNow).map((r) => r.session)))];
    H.callTool("xg_page_data", { kind: "practice_page", workspace: a.workspace, session: p.session, taken }).then((res) => {
      desk.closeLabel = "先回地图"; desk.closeDone = false;
      desk.html = res.structuredContent.html;
      show();
    }, (e) => { loaded = null; H.log("练习页没拿到：" + (e && e.message)); });
  }
  function resume() { if (pending) open(pending); }

  // 做完的完整记录：跟着轮询直接存进学习档案（不靠 AI 从消息里转抄那一长串，长记录最容易抄坏）。
  // 服务回 savedRecord.saved 才算存好；没存好（超时、写文件失败、正在别处存）就一直留着，隔一会儿接着带。
  // 服务明确拒收（不是这个档案的练习、对不上题目、和已存的冲突）就挪到「拒收」里留着，不再送、也不丢。
  // 都放进 XGHost.store，按学习档案分开存：换到另一个档案的学习台不会把这一个的记录送走，换回来也都还在。
  // 一份作答用「练习编号@开始时间」认：同一套重做的一遍是另一份，确认、待存、拒收都不会和上一遍混在一起。
  const OUTBOX = "xg-desk-outbox:" + a.workspace, REJECTED = "xg-desk-rejected:" + a.workspace;
  const store = (H && H.store) || { get: () => null, set: () => {} };
  const keyOf = (t) => (t && t.session) + "@" + ((t && t.startedAt) || "");
  const load = (k) => {
    let raw = {};
    try { raw = JSON.parse(store.get(k) || "{}") || {}; } catch (e) { raw = {}; }
    const out = {};
    Object.values(raw).forEach((b) => { if (b && b.trace && b.trace.session) out[keyOf(b.trace)] = { ...b, stale: true }; });   // 以前按编号存的也换成按这份作答存
    return out;
  };
  const outbox = load(OUTBOX);
  const rejected = load(REJECTED);
  // 1.7.0 中间版本的待存记录放在不分档案的 xg-desk-outbox 里，看不出是谁的：先问服务哪些是这个档案出过的练习（claim），
  // 只把那几份接过来送；别的原样留在旧队列里，不在这个档案里显示、复制或提交（可能是另一个孩子的）
  const LEGACY = "xg-desk-outbox";
  let legacyAsk = Object.values(load(LEGACY)).map((b) => b.trace.session);
  function adoptLegacy(mine) {
    const left = load(LEGACY), take = new Set(mine);
    Object.entries(left).forEach(([k, b]) => {
      if (!take.has(b.trace.session)) return;
      if (!outbox[k]) outbox[k] = b;
      delete left[k];
    });
    try { store.set(LEGACY, JSON.stringify(left)); } catch (e) { /* 写不回去就下次再认领 */ }
    legacyAsk = [];
    keepOutbox();
  }
  const savedNow = {};   // 这一次打开学习台以来存好的：key → { session, saved, markdown }
  const waiters = {};    // 练习页在等存档确认的：key → [{ resolve, reject }]
  function keepOutbox() {
    try { store.set(OUTBOX, JSON.stringify(outbox)); store.set(REJECTED, JSON.stringify(rejected)); } catch (e) { /* 存不下就只留在内存里 */ }
    // 地图上的提示：只算练习页没在等的（练习页自己弹「再存一次」）——上次没送成的、刷新前留下的、被拒收的
    const list = Object.entries(outbox).filter(([k, b]) => !waiters[k] && (b.stale || b.tries))
      .map(([k, b]) => ({ key: k, session: b.trace.session, state: "waiting", error: b.error || "", at: b.at }))
      .concat(Object.entries(rejected).map(([k, b]) => ({ key: k, session: b.trace.session, state: "rejected", error: b.error || "", at: b.at })))
      .sort((x, y) => x.at - y.at);
    desk.records = list;
    desk.unsaved = list.length ? list.length + " 份学习记录没存好" : "";
  }
  keepOutbox();
  function settle(key, err, res) {
    (waiters[key] || []).forEach((w) => (err ? w.reject(err) : w.resolve(res)));
    delete waiters[key];
  }
  function due() {
    const now = Date.now(), list = Object.entries(outbox).filter(([, b]) => !b.nextAt || b.nextAt <= now);
    list.sort(([kx, x], [ky, y]) => (waiters[ky] ? 1 : 0) - (waiters[kx] ? 1 : 0) || x.at - y.at);
    return list[0] || null;
  }
  function soon() { if (!inflight) { clearTimeout(pollTimer); pollTimer = setTimeout(poll, 300); } }
  // 练习页给的可以是「编号@开始时间」，也可以只给编号（旧练习页）：只给编号时找这个编号最新的一份
  function resolveKey(k) {
    if (!k || String(k).includes("@")) return k;
    const hits = [...Object.entries(outbox), ...Object.entries(rejected)].filter(([, b]) => b.trace.session === k)
      .sort(([, x], [, y]) => y.at - x.at);
    if (hits.length) return hits[0][0];
    const done = Object.keys(savedNow).filter((x) => x.startsWith(k + "@"));
    return done.length === 1 ? done[0] : k;
  }
  // 「复制学习记录」退路：XGR0.<编号>~<字符数>~<crc32>~<base64url(JSON)>（practice.py result 能解）
  function recordText(trace) {
    const raw = new TextEncoder().encode(JSON.stringify(trace));
    let c, crc = 0xFFFFFFFF, bin = "";
    for (let i = 0; i < raw.length; i++) { c = (crc ^ raw[i]) & 255; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; crc = c ^ (crc >>> 8); }
    for (let i = 0; i < raw.length; i += 8192) bin += String.fromCharCode.apply(null, raw.subarray(i, i + 8192));
    const b = btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    return "XGR0." + trace.session + "~" + b.length + "~" + ("0000000" + ((crc ^ 0xFFFFFFFF) >>> 0).toString(16)).slice(-8) + "~" + b;
  }
  function copyText(text) {
    const fallback = () => {
      const ta = document.createElement("textarea"); ta.value = text; ta.style.position = "fixed"; ta.style.left = "-9999px";
      document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand("copy"); } catch (e) { ok = false; } ta.remove(); return ok;
    };
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text).then(() => true, fallback);
    return Promise.resolve(fallback());
  }

  window.XGDesk = {
    workspace: a.workspace,
    keyOf,
    // 练习页点「发给小高老师」时先交给这里（同步，不等网络）
    keep(trace) {
      if (!trace || !trace.session) return;
      const k = keyOf(trace);
      if (!outbox[k]) outbox[k] = { trace, at: Date.now() };
      else outbox[k].trace = trace;
      keepOutbox();
      // 这里先不催轮询：消息还没发出去，AI 没在回复，这时的工具调用会挂着等家长确认。发出去以后 flush() 再催
      H.log("学习台：收下练习记录 " + k + "，消息发出去后跟着轮询存进档案");
    },
    // 消息发出去了：马上带记录去存。返回的 Promise 在服务确认存好「这一份」时 resolve（{ session, saved, markdown }），
    // 明确拒收时 reject；一时没存上就一直等（练习页自己掐时间，超时给孩子「再存一次」「复制学习记录」）
    flush(key) {
      const k = resolveKey(key);
      if (savedNow[k]) return Promise.resolve(savedNow[k]);
      if (rejected[k]) return Promise.reject(new Error(rejected[k].error || "存档拒收了这份记录"));
      if (!outbox[k]) return Promise.reject(new Error("学习台没收到这份记录"));
      outbox[k].nextAt = 0;
      const p = new Promise((resolve, reject) => { (waiters[k] = waiters[k] || []).push({ resolve, reject }); });
      keepOutbox();
      soon();
      return p;
    },
    // 拒收的记录重新排进去再送一次（孩子点「再存一次」）
    retry(key) {
      const k = resolveKey(key);
      if (rejected[k] && !outbox[k]) { outbox[k] = { trace: rejected[k].trace, at: Date.now() }; delete rejected[k]; keepOutbox(); }
      return this.flush(k);
    },
    finished(session) {
      finished[session] = true;
      if (loaded) finished[loaded] = true;   // 重做的一遍换了编号（<原编号>-2）：学习台打开它时用的还是原编号
      desk.closeLabel = "回到地图"; desk.closeDone = true;
      H.log("学习台：练习做完 " + session);
      // 发出去了：过一会儿自动回到地图，那一关显示「批改中」
      if (loadedNode) desk.waiting = { id: loadedNode, session, at: Date.now(), passed: null };
      clearTimeout(autoBack);
      autoBack = setTimeout(hide, 1600);
      if (Object.values(outbox).some((b) => b.trace.session === session)) soon();   // 还没存好（旧练习页不会先 flush）：马上带去存
    },
    close: hide,
  };
  // 地图上逐份恢复：「再存一次」——等着存的马上再送，被拒收的重新排进去再送一次（比如家长处理好以后）
  function saveOne(key) {
    if (rejected[key] && !outbox[key]) { outbox[key] = { trace: rejected[key].trace, at: rejected[key].at || Date.now() }; delete rejected[key]; }
    if (outbox[key]) outbox[key].nextAt = 0;
    keepOutbox();
    soon();
  }
  function saveNow() { Object.keys(outbox).forEach(saveOne); }
  // 「复制学习记录」：选中的那一份（只有这个档案自己的待存、拒收记录），孩子回到对话里粘贴发送
  function copyOne(key) {
    const b = outbox[key] || rejected[key];
    if (!b) return Promise.resolve(false);
    return copyText(recordText(b.trace)).then((ok) => {
      H.log("学习台：复制没存好的学习记录 " + b.trace.session + (ok ? "" : "（没复制成功）"));
      return ok;
    });
  }
  // 有还没存好的记录的那一套（按原编号比：重做的一遍 p…-2 也算这一套）：不再当成新推来的题重新打开
  // （刷新后会把空白的题又弹出来，孩子再做一遍就成了另一份）
  const baseOf = (s) => String(s || "").replace(/-\d{1,3}$/, "");
  const unsavedSession = (s) => [...Object.values(outbox), ...Object.values(rejected)].some((b) => baseOf(b.trace.session) === baseOf(s));

  function refreshMap() {
    H.callTool("xg_page_data", { kind: "map", workspace: a.workspace, subject: a.subject, page: PAGE_VERSION }, 30000, true)
      .then((res) => {
        const d = res.structuredContent.data;
        if (!a.subject || d.subject === a.subject) onProgress(d);   // 刚换了科：旧科的数据不要了
      }, () => { /* 下次轮询再试 */ });
  }
  // 轮询：AI 正在回复时 WorkBuddy 秒回；AI 没在回复时它要家长确认右侧页面的工具调用（确认框显示不出来，会一直挂着），
  // 所以没回音就放慢到 20 秒一次，别每 2.5 秒堆一个确认请求；一有回音就恢复。
  // 画板有还没送到的变化、或者有还没存进档案的练习记录时，没回音也只隔 6 秒再试（仍然一次只挂一个请求），AI 一开始回复就能尽快送到。
  const FAST = 2500, SLOW = 20000, DEMO_RETRY = 6000;
  let fast = false, inflight = false, pollTimer = 0;
  function poll() {
    clearTimeout(pollTimer);
    inflight = true;
    const args = { workspace: a.workspace, page: PAGE_VERSION };
    const now = desk.demo, report = demoReport;
    const live = now && report && report.session === now.session && report.at === now.at;
    if (live) args.demoState = { ...report, sentAt: Date.now() };
    // 一次带一份还没存好的记录（练习页在等的先带，其次先做完的先带；刚失败过的隔一会儿再带）
    const hit = due(), key = hit && hit[0], box = hit && hit[1];
    if (box) args.record = box.trace;
    if (legacyAsk.length) args.claim = legacyAsk;
    H.callTool("xg_desk_poll", args, box ? 12000 : 8000, true).then((res) => {
      fast = true;
      if (live) demoDelivered = report;
      const s = res.structuredContent || {};
      if (args.claim && Array.isArray(s.claimed)) adoptLegacy(s.claimed);
      // 确认要和带去的这一份对得上（编号 + 开始时间）：别拿上一遍的「存好了」告诉这一遍
      const sr = s.savedRecord;
      const mine = box && sr && sr.session === box.trace.session && (!("startedAt" in sr) || (sr.startedAt || "") === (box.trace.startedAt || ""));
      if (mine && sr.saved) {
        H.log("学习台：练习记录已存进档案 " + sr.saved);
        savedNow[key] = { session: sr.savedAs || sr.session, saved: sr.saved, markdown: sr.markdown };
        delete outbox[key];
        keepOutbox();
        settle(key, null, savedNow[key]);
      } else if (mine && sr.retry === false) {
        // 服务明确拒收：再送也没用。挪到「拒收」里留着（不丢），告诉在等的练习页
        H.log("学习台：练习记录被存档拒收：" + sr.error);
        rejected[key] = { trace: box.trace, error: sr.error, at: Date.now() };
        delete outbox[key];
        keepOutbox();
        settle(key, new Error(sr.error || "存档拒收了这份记录"));
      } else if (box) {
        // 没存上（正在别处存、写文件失败、服务没回 savedRecord）：留着，隔一会儿再带
        if (sr && sr.error) { H.log("学习台：练习记录这次没存上：" + sr.error); box.error = sr.error; }
        box.tries = (box.tries || 0) + 1;
        box.nextAt = Date.now() + Math.min(30000, 3000 * box.tries);
        keepOutbox();
      }
      pending = s.pending || null;
      if (version !== null && s.progressVersion !== version) refreshMap();
      version = s.progressVersion;
      // 「批改中」的那一套批改完了：记下过没过（地图据此收尾：没过停转提示，过了等星星）
      const w = desk.waiting, r = w && s.results && s.results[w.session];
      if (r && w.passed === null) desk.waiting = { ...w, passed: r.passed !== false, gradedAt: Date.now() };
      // 小高老师刚指了一关（孩子说「我要学 XX」、确认过）：同一次只播一次引导
      const newFocus = s.focus && s.focus.at !== focusAt;
      if (newFocus) { focusAt = s.focus.at; desk.focus = { ...s.focus }; }
      // 新推来的一套（不是正在做、也没做完的）：直接盖上来
      const newPractice = pending && !finished[pushKey(pending)] && loaded !== pushKey(pending) && !unsavedSession(pending.session);
      const hadDemo = !!desk.demo;
      syncDemo(s, newFocus || newPractice);
      if (hadDemo && !desk.demo) pushContext();
      if (newPractice) open(pending);
      return due() ? 300 : FAST;
    }, () => {
      fast = false;
      if (box) { box.tries = (box.tries || 0) + 1; box.nextAt = Date.now() + Math.min(30000, 3000 * box.tries); }
      const unsent = (desk.demo && demoReport && demoReport !== demoDelivered) || Object.keys(outbox).length;
      return unsent ? DEMO_RETRY : SLOW;
    }).then((next) => { inflight = false; pollTimer = setTimeout(poll, next); });
  }
  poll();

  return { desk, hide, resume, refreshMap, saveNow, saveOne, copyOne };
}
