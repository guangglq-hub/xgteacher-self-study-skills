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
  function open(p) {
    if (loaded === p.session) { show(); return; }
    H.log("学习台：打开推过来的练习 " + p.session);
    loaded = p.session; loadedNode = p.node || null;
    desk.title = p.title || "练习";
    desk.waiting = null;   // 新的一套来了，上一套的「批改中」就不等了
    H.callTool("xg_page_data", { kind: "practice_page", workspace: a.workspace, session: p.session }).then((res) => {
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
  const OUTBOX = "xg-desk-outbox:" + a.workspace, REJECTED = "xg-desk-rejected:" + a.workspace;
  const store = (H && H.store) || { get: () => null, set: () => {} };
  const load = (k) => { try { return JSON.parse(store.get(k) || "{}") || {}; } catch (e) { return {}; } };
  let outbox = load(OUTBOX);
  const rejected = load(REJECTED);
  function keepOutbox() {
    try { store.set(OUTBOX, JSON.stringify(outbox)); store.set(REJECTED, JSON.stringify(rejected)); } catch (e) { /* 存不下就只留在内存里 */ }
  }
  const savedNow = {};   // 这一次打开学习台以来存好的：练习页再问就直接回
  const waiters = {};    // 练习页在等存档确认的：session → [{ resolve, reject }]
  function settle(session, err, res) {
    (waiters[session] || []).forEach((w) => (err ? w.reject(err) : w.resolve(res)));
    delete waiters[session];
  }
  function due() {
    const now = Date.now(), list = Object.values(outbox).filter((b) => !b.nextAt || b.nextAt <= now);
    list.sort((x, y) => (waiters[y.trace.session] ? 1 : 0) - (waiters[x.trace.session] ? 1 : 0) || x.at - y.at);
    return list[0] || null;
  }
  function soon() { if (!inflight) { clearTimeout(pollTimer); pollTimer = setTimeout(poll, 300); } }

  window.XGDesk = {
    workspace: a.workspace,
    // 练习页点「发给小高老师」时先交给这里（同步，不等网络）
    keep(trace) {
      if (!trace || !trace.session) return;
      if (!outbox[trace.session]) outbox[trace.session] = { trace, at: Date.now() };
      else outbox[trace.session].trace = trace;
      keepOutbox();
      // 这里先不催轮询：消息还没发出去，AI 没在回复，这时的工具调用会挂着等家长确认。发出去以后 flush() 再催
      H.log("学习台：收下练习记录 " + trace.session + "，消息发出去后跟着轮询存进档案");
    },
    // 消息发出去了：马上带记录去存。返回的 Promise 在服务确认存好时 resolve（{ saved, markdown }），明确拒收时 reject；
    // 一时没存上就一直等（练习页自己掐时间，超时给孩子「再存一次」「复制学习记录」）
    flush(session) {
      if (savedNow[session]) return Promise.resolve(savedNow[session]);
      if (rejected[session]) return Promise.reject(new Error(rejected[session].error || "存档拒收了这份记录"));
      if (!outbox[session]) return Promise.reject(new Error("学习台没收到这份记录"));
      outbox[session].nextAt = 0;
      const p = new Promise((resolve, reject) => { (waiters[session] = waiters[session] || []).push({ resolve, reject }); });
      soon();
      return p;
    },
    // 拒收的记录重新排进去再送一次（孩子点「再存一次」）
    retry(session) {
      if (rejected[session] && !outbox[session]) { outbox[session] = { trace: rejected[session].trace, at: Date.now() }; delete rejected[session]; keepOutbox(); }
      return this.flush(session);
    },
    finished(session) {
      finished[session] = true;
      desk.closeLabel = "回到地图"; desk.closeDone = true;
      H.log("学习台：练习做完 " + session);
      // 发出去了：过一会儿自动回到地图，那一关显示「批改中」
      if (loadedNode) desk.waiting = { id: loadedNode, session, at: Date.now(), passed: null };
      clearTimeout(autoBack);
      autoBack = setTimeout(hide, 1600);
      if (outbox[session]) soon();   // 还没存好（旧练习页不会先 flush）：马上带去存
    },
    close: hide,
  };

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
    const box = due();
    if (box) args.record = box.trace;
    H.callTool("xg_desk_poll", args, box ? 12000 : 8000, true).then((res) => {
      fast = true;
      if (live) demoDelivered = report;
      const s = res.structuredContent || {};
      const sr = s.savedRecord, sess = box && box.trace.session;
      if (box && sr && sr.session === sess && sr.saved) {
        H.log("学习台：练习记录已存进档案 " + sr.saved);
        savedNow[sess] = { saved: sr.saved, markdown: sr.markdown };
        delete outbox[sess];
        keepOutbox();
        settle(sess, null, savedNow[sess]);
      } else if (box && sr && sr.session === sess && sr.retry === false) {
        // 服务明确拒收：再送也没用。挪到「拒收」里留着（不丢），告诉在等的练习页
        H.log("学习台：练习记录被存档拒收：" + sr.error);
        rejected[sess] = { trace: box.trace, error: sr.error, at: Date.now() };
        delete outbox[sess];
        keepOutbox();
        settle(sess, new Error(sr.error || "存档拒收了这份记录"));
      } else if (box) {
        // 没存上（正在别处存、写文件失败、服务没回 savedRecord）：留着，隔一会儿再带
        if (sr && sr.error) H.log("学习台：练习记录这次没存上：" + sr.error);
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
      const newPractice = pending && !finished[pending.session] && loaded !== pending.session;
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

  return { desk, hide, resume, refreshMap };
}
