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
  let pending = null, loaded = null, loadedSession = null, loadedAttempt = null, tookAt = null, loadedNode = null, version = null, autoBack = 0, focusAt = null;
  // 档案换了一次就加一：换档前发出去的取页、刷新地图、取演示，回来时已经不是这个档案的了，丢掉（A → B → A 也认得出）
  let gen = 0;
  // 取练习页、刷新地图各有一个请求序号：先发的后回来，不盖住后发的；needMap：换档以后新档案的地图还没拿到，没拿到就过一会儿再取
  let openSeq = 0, mapSeq = 0, needMap = false;
  const finished = {};
  let demoPush = null;
  // 画板（沙箱 iframe）把自己现在的样子 postMessage 过来；只认当前这张图，随轮询带给小高老师（只读，不判分）
  let demoReport = null, demoDelivered = null;
  // 只在当前标签页暂存最后一次操作。刷新可能比下一轮轮询更早，服务仍按演示编号和推送时间复核。
  const demoKey = "xg:demo:last";
  window.addEventListener("message", (e) => {
    const d = e.data, now = desk.demo;
    if (!d || d.xgDemo !== "state" || !now || !d.state || typeof d.state !== "object") return;
    if (document.querySelector("iframe[data-demo]")?.contentWindow !== e.source) return;
    demoReport = { session: now.session, at: now.at, state: d.state, sentAt: Date.now() };
    try { window.sessionStorage.setItem(demoKey, JSON.stringify(demoReport)); } catch { /* 宿主可能禁用本地存储，仍可恢复上次轮询的读数 */ }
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
    // 刷新后本页没有 demoPush，已投递的图仍有 demoSession 和 demoAt，可补取一次。
    const p = s.demo || (!demoPush && s.demoSession && s.demoAt ? { session: s.demoSession, at: s.demoAt } : null);
    if (p && (!tracked || active(p)) && (p.session !== demoPush?.page.session || p.at !== demoPush?.page.at)) {
      demoPush = { page: p, loading: false };
      desk.demo = null;
    }
    const push = demoPush;
    if (!push || push.loading || desk.demo) return;
    push.loading = true;
    const args = { kind: "demo_page", workspace: a.workspace, session: push.page.session };
    if (tracked) args.demoAt = push.page.at;
    if (ARCH) args.archive = ARCH;
    if (!s.demo) {
      try {
        const r = JSON.parse(window.sessionStorage.getItem(demoKey));
        if (active(r)) args.demoState = r;
      } catch { /* 用服务上次保存的状态 */ }
    }
    const g = gen;
    H.callTool("xg_page_data", args).then((res) => {
      if (g !== gen || push !== demoPush) return;
      const { html, title } = res.structuredContent;
      desk.demo = { ...push.page, title: title || push.page.title || "互动演示", html, open: true };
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
    // 同一套还没做完（孩子正在答）又推了一次：接着显示原来那一页，不重新加载（不然写了一半的答案就没了）。做完以后再推才开新的一份
    if (loaded && baseOf(loadedSession) === baseOf(p.session) && !finished[loaded]) {
      H.log("学习台：同一套又推了一次，孩子还没做完，接着显示原来的那一页 " + p.session);
      loaded = pushKey(p);
      tookAt = p.at || null;   // 这一份作答接手了这次推送：随轮询告诉服务，交卷时连这次推送一起收掉（不然交完重开又弹一份空白的）
      if (loadedAttempt) Object.values(outbox).forEach((b) => { if (b.trace.session === loadedAttempt) b.took = tookAt; });
      show();
      return;
    }
    H.log("学习台：打开推过来的练习 " + p.session);
    loaded = pushKey(p); loadedSession = p.session; loadedAttempt = null; tookAt = null; loadedNode = p.node || null;
    desk.title = p.title || "练习";
    desk.waiting = null;   // 新的一套来了，上一套的「批改中」就不等了
    // 手上还有这套没存好的记录：告诉服务，这次重做换新编号（两遍的记录、确认各归各的）
    const taken = [...new Set([...Object.values(outbox), ...Object.values(rejected)].map((b) => b.trace.session)
      .concat(Object.values(savedNow).map((r) => r.session)))];
    const g = gen, seq = ++openSeq, args = { kind: "practice_page", workspace: a.workspace, session: p.session, taken };
    if (ARCH) args.archive = ARCH;
    H.callTool("xg_page_data", args).then((res) => {
      if (g !== gen || seq !== openSeq) return;   // 取页期间档案换了、或者又推来了另一套：这一页不要了
      desk.closeLabel = "先回地图"; desk.closeDone = false;
      desk.html = res.structuredContent.html;
      loadedAttempt = res.structuredContent.session || p.session;
      show();
    }, (e) => { if (g === gen && seq === openSeq) loaded = null; H.log("练习页没拿到：" + (e && e.message)); });
  }
  function resume() { if (pending) open(pending); }

  // 做完的完整记录：跟着轮询直接存进学习档案（不靠 AI 从消息里转抄那一长串，长记录最容易抄坏）。
  // 服务回 savedRecord.saved 才算存好；没存好（超时、写文件失败、正在别处存）就一直留着，隔一会儿接着带。
  // 服务明确拒收（不是这个档案的练习、对不上题目、和已存的冲突）就挪到「拒收」里留着，不再送、也不丢。
  // 都放进 XGHost.store，按学习档案分开存：换到另一个档案的学习台不会把这一个的记录送走，换回来也都还在。
  // 一份作答用「练习编号@开始时间」认：同一套重做的一遍是另一份，确认、待存、拒收都不会和上一遍混在一起。
  // 按档案身份（profile.json 里的 archiveId，随档案走）分开存，不按文件夹路径：同一个文件夹换了个孩子重新建档，
  // 看不到、也送不出、复制不了上一个孩子的作答；整个档案搬到别处，打开学习台还能接着补交。
  let ARCH = a.archive || "";
  const boxKeys = () => (ARCH ? ["xg-desk-outbox:@" + ARCH, "xg-desk-rejected:@" + ARCH]
    : ["xg-desk-outbox:" + a.workspace, "xg-desk-rejected:" + a.workspace]);
  let [OUTBOX, REJECTED] = boxKeys();
  const store = (H && H.store) || { get: () => null, set: () => {} };
  const keyOf = (t) => (t && t.session) + "@" + ((t && t.startedAt) || "");
  const load = (k) => {
    let raw = {};
    try { raw = JSON.parse(store.get(k) || "{}") || {}; } catch (e) { raw = {}; }
    const out = {};
    Object.values(raw).forEach((b) => { if (b && b.trace && b.trace.session) out[keyOf(b.trace)] = { ...b, stale: true, nextAt: 0 }; });   // 以前按编号存的也换成按这份作答存；新打开的窗口马上就送
    return out;
  };
  // 同一个档案可能开着几个学习台窗口：每个窗口写回时先读一遍本地存储，把别的窗口存的记录合进来，
  // 只删自己确认过（存好、挪去拒收、退回旧队列）的那几条，不会整个盖掉别的窗口刚存的作答
  const outbox = load(OUTBOX);
  const rejected = load(REJECTED);
  const goneOut = new Set(), goneRej = new Set();
  // 是这个档案的：这个档案的练习页交来的，或者服务确认过是这个档案出过的练习（ok），并且记的档案身份就是现在这个
  // 作答记录自己带着出题档案的身份（archiveId）：和现在的档案不一样，就算标了 ok 也不是这个档案的（认领、显示、复制、送出都按它再核对一遍）
  const traceOk = (t) => !t || !t.archiveId || !ARCH || t.archiveId === ARCH;
  const mine = (b) => !!(b && b.ok && (!ARCH || b.aid === ARCH) && traceOk(b.trace));
  // 1.7.1 测试版按文件夹路径存的：那个文件夹里现在的档案不一定还是当时那个孩子。都当成归属没确认的，先问服务
  function adoptPathBoxes() {
    if (!ARCH) return;
    [["xg-desk-outbox:" + a.workspace, outbox], ["xg-desk-rejected:" + a.workspace, rejected]].forEach(([k, box]) => {
      const old = load(k);
      if (!Object.keys(old).length) return;
      Object.entries(old).forEach(([key, b]) => { if (!outbox[key] && !rejected[key]) box[key] = { ...b, ok: false, aid: "" }; });
      try { store.set(k, "{}"); } catch (e) { /* 下次再搬 */ }
    });
  }
  adoptPathBoxes();
  function dropOut(k) { delete outbox[k]; goneOut.add(k); }
  function dropRej(k) { delete rejected[k]; goneRej.add(k); }
  function putOut(k, b) { outbox[k] = b; goneOut.delete(k); }
  function putRej(k, b) { rejected[k] = b; goneRej.delete(k); }
  function syncStore() {
    const disk = load(OUTBOX), diskRej = load(REJECTED);
    Object.entries(disk).forEach(([k, b]) => { if (!outbox[k] && !rejected[k] && !goneOut.has(k)) outbox[k] = { ...b, stale: false }; });
    Object.entries(diskRej).forEach(([k, b]) => { if (!rejected[k] && !outbox[k] && !goneRej.has(k)) rejected[k] = b; });
  }
  // 归属：这个窗口自己的练习页交来的，和服务确认过是这个档案出过的练习，标 ok。
  // 没标 ok 的（1.7.0 中间版本不分档案的旧队列 xg-desk-outbox，以及 1.7.1 测试版从旧队列整个搬进某个档案的记录）
  // 先随轮询问服务（claim），只认领服务说是这个档案的；认领以前不送、不显示、不能复制；不是的退回旧队列，留给它真正的档案
  const LEGACY = "xg-desk-outbox";
  // 存在这个档案名下、作答却带着别的档案身份的（以前的版本错放进来的）：退回旧队列，留给它自己的档案认领
  function returnForeign() {
    if (!ARCH) return;
    [[outbox, dropOut], [rejected, dropRej]].forEach(([box, drop]) => Object.entries(box).forEach(([k, b]) => {
      if (!traceOk(b.trace)) { toLegacy(k, b); drop(k); }
    }));
  }
  returnForeign();
  let claimAsk = true;
  function claimList() {
    // 带着别的档案身份的不用问：一定不是这个档案的
    const ask = (b) => traceOk(b.trace);
    return [...new Set(Object.values(load(LEGACY)).filter(ask).map((b) => b.trace.session)
      .concat([...Object.values(outbox), ...Object.values(rejected)].filter((b) => !mine(b) && ask(b)).map((b) => b.trace.session)))];
  }
  function adoptClaimed(claimed) {
    const take = new Set(claimed), left = load(LEGACY);
    Object.entries(left).forEach(([k, b]) => {
      if (!take.has(b.trace.session) || !traceOk(b.trace)) return;
      if (!outbox[k] && !rejected[k]) putOut(k, { ...b, ok: true, aid: ARCH });
      delete left[k];
    });
    [[outbox, dropOut], [rejected, dropRej]].forEach(([box, drop]) => {
      Object.entries(box).forEach(([k, b]) => {
        if (mine(b)) return;
        if (take.has(b.trace.session) && traceOk(b.trace)) { box[k] = { ...b, ok: true, aid: ARCH }; return; }
        left[k] = { trace: b.trace, at: b.at };   // 不是这个档案的：退回旧队列，不留在这里
        drop(k);
      });
    });
    try { store.set(LEGACY, JSON.stringify(left)); } catch (e) { /* 写不回去就下次再认领 */ }
    claimAsk = false;
    keepOutbox();
  }
  // 学习台开着的时候档案换了（文件夹里换了个孩子重新建档）：上一个档案的记录原样留在它自己名下，换成这个档案的；
  // 开着的练习页也是上一个孩子的，收起来
  function switchArchive(id) {
    H.log("学习台：学习档案换了，换成这个档案自己的待存记录");
    keepOutbox();
    ARCH = id;
    [OUTBOX, REJECTED] = boxKeys();
    [outbox, rejected].forEach((box) => Object.keys(box).forEach((k) => delete box[k]));
    goneOut.clear(); goneRej.clear();
    Object.assign(outbox, load(OUTBOX));
    Object.assign(rejected, load(REJECTED));
    adoptPathBoxes();
    returnForeign();
    claimAsk = true;
    gen++;
    a.archive = id;   // main.js 也用这一份（错题、照片带着它）
    a.subject = "";   // 上一个孩子在看的科目新档案不一定有：按新档案的默认科目取地图
    needMap = true;
    if (a.onArchive) a.onArchive(id);
    // 上一个档案的练习、演示、「批改中」、做完标记、存好的确认、在等确认的练习页、自动回地图的计时都作废（它的待存记录留在它自己名下）
    clearTimeout(autoBack);
    Object.keys(finished).forEach((k) => delete finished[k]);
    Object.keys(savedNow).forEach((k) => delete savedNow[k]);
    Object.keys(waiters).forEach((k) => settle(k, new Error("学习档案换了：这份作答留在原来那个档案名下")));
    desk.open = false; desk.html = ""; desk.chip = ""; desk.waiting = null; desk.demo = null; desk.focus = null;
    loaded = null; loadedSession = null; loadedAttempt = null; tookAt = null; loadedNode = null; pending = null; demoPush = null;
    version = null;
    keepOutbox();
    refreshMap();   // 换成这个档案的地图（不靠 progressVersion 恰好变了）
  }
  // 说不清归属的（服务说不是这个档案的、作答带着别的档案身份）：放回不分档案的旧队列，留给它真正的档案认领，不列在这个孩子名下
  function toLegacy(key, b) {
    const left = load(LEGACY);
    left[key] = { trace: b.trace, at: b.at };
    try { store.set(LEGACY, JSON.stringify(left)); } catch (e) { /* 存不下就只留在内存里 */ }
  }
  const savedNow = {};   // 这一次打开学习台以来存好的：key → { session, saved, markdown }
  const waiters = {};    // 练习页在等存档确认的：key → [{ resolve, reject }]
  function keepOutbox() {
    syncStore();
    try {
      store.set(OUTBOX, JSON.stringify(outbox));
      store.set(REJECTED, JSON.stringify(rejected));
    } catch (e) { /* 存不下就只留在内存里 */ }
    // 地图上的提示：只算练习页没在等的（练习页自己弹「再存一次」）——上次没送成的、刷新前留下的、点过重送的、被拒收的；
    // 归属还没确认的不列
    const list = Object.entries(outbox).filter(([k, b]) => mine(b) && !waiters[k] && (b.stale || b.tries || b.shown))
      .map(([k, b]) => ({ key: k, session: b.trace.session, state: "waiting", error: b.error || "", at: b.at }))
      .concat(Object.entries(rejected).filter(([, b]) => mine(b))
        .map(([k, b]) => ({ key: k, session: b.trace.session, state: "rejected", error: b.error || "", at: b.at })))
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
    const now = Date.now(), list = Object.entries(outbox).filter(([, b]) => mine(b) && (!b.nextAt || b.nextAt <= now));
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
      if (trace.archiveId && ARCH && trace.archiveId !== ARCH) {
        // 迟到的上一个档案的作答：不给它盖上现在的档案身份，放回旧队列等它自己的档案认领
        H.log("学习台：收到另一个学习档案的作答 " + k + "，不放进这个档案");
        toLegacy(k, { trace, at: Date.now() });
        return;
      }
      const took = trace.session === loadedAttempt && tookAt ? { took: tookAt } : {};
      if (!outbox[k]) putOut(k, { trace, at: Date.now(), ok: true, aid: ARCH, ...took });
      else outbox[k] = { ...outbox[k], trace, ok: true, aid: ARCH, ...took };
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
      if (mine(rejected[k]) && !outbox[k]) { putOut(k, { ...rejected[k], at: rejected[k].at || Date.now(), error: "" }); dropRej(k); keepOutbox(); }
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
    if (mine(rejected[key]) && !outbox[key]) {
      putOut(key, { ...rejected[key], at: rejected[key].at || Date.now(), shown: true });
      dropRej(key);
    }
    if (mine(outbox[key])) { outbox[key].nextAt = 0; outbox[key].shown = true; }   // 重送时一直列着，直到存好
    keepOutbox();
    soon();
  }
  function saveNow() { Object.keys(outbox).forEach(saveOne); }
  // 「复制学习记录」：选中的那一份（只有这个档案自己的待存、拒收记录），孩子回到对话里粘贴发送
  function copyOne(key) {
    const b = outbox[key] || rejected[key];
    if (!mine(b)) return Promise.resolve(false);   // 归属没确认的、别的档案的（可能是别的孩子的）不给复制
    return copyText(recordText(b.trace)).then((ok) => {
      H.log("学习台：复制没存好的学习记录 " + b.trace.session + (ok ? "" : "（没复制成功）"));
      return ok;
    });
  }
  // 有还没存好的记录的那一套（按原编号比：重做的一遍 p…-2 也算这一套）：不再当成新推来的题重新打开
  // （刷新后会把空白的题又弹出来，孩子再做一遍就成了另一份）
  const baseOf = (s) => String(s || "").replace(/-\d{1,3}$/, "");
  const unsavedSession = (s) => [...Object.values(outbox), ...Object.values(rejected)].some((b) => mine(b) && baseOf(b.trace.session) === baseOf(s));

  function refreshMap() {
    const g = gen, seq = ++mapSeq, args = { kind: "map", workspace: a.workspace, page: PAGE_VERSION };
    if (a.subject) args.subject = a.subject;
    if (ARCH) args.archive = ARCH;   // 档案换了服务就不给（轮询会先告诉学习台换成哪个档案）
    H.callTool("xg_page_data", args, 30000, true)
      .then((res) => {
        const d = (res.structuredContent || {}).data;
        // 换档前发出去的、比后一次刷新先发的、带着别的档案身份的：都不是现在该显示的地图
        if (!d || g !== gen || seq !== mapSeq || (ARCH && d.archive && d.archive !== ARCH)) return;
        if (!a.subject) a.subject = d.subject;   // 换档以后：新档案的默认科目
        if (d.subject === a.subject) { needMap = false; onProgress(d); }   // 刚换了科：旧科的数据不要了
      }, () => {
        // 换档以后新档案的地图还没拿到：过一会儿再取（不然一直显示上一个孩子的地图）；平时下次轮询再试
        if (g === gen && seq === mapSeq && needMap) setTimeout(() => { if (g === gen && needMap) refreshMap(); }, 1500);
      });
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
    if (ARCH) args.archive = ARCH;   // 服务先核对：档案换了就回 archive_changed，什么都不写
    const now = desk.demo, report = demoReport;
    const live = now && report && report.session === now.session && report.at === now.at;
    if (live) args.demoState = { ...report, sentAt: Date.now() };
    // 一次带一份还没存好的记录（练习页在等的先带，其次先做完的先带；刚失败过的隔一会儿再带）
    const hit = due(), key = hit && hit[0], box = hit && hit[1];
    if (box) args.record = box.trace;
    if (claimAsk) { const c = claimList(); if (c.length) args.claim = c; else claimAsk = false; }
    const took = [];
    if (loadedAttempt && tookAt) took.push({ session: loadedAttempt, at: tookAt });
    if (box && box.took && box.trace.session !== loadedAttempt) took.push({ session: box.trace.session, at: box.took });
    if (took.length) args.took = took;
    H.callTool("xg_desk_poll", args, box ? 12000 : 8000, true).then((res) => {
      fast = true;
      if (live) demoDelivered = report;
      const s = res.structuredContent || {};
      if (s.status === "archive_changed") {
        if (s.archive && s.archive !== ARCH) switchArchive(s.archive);
        return FAST;
      }
      // 档案换了：这一轮带去的记录、认领结果都是按上一个档案算的，不用；那份记录还留在上一个档案名下
      const switched = !!(s.archive && s.archive !== ARCH);
      if (switched) switchArchive(s.archive);
      if (!switched && args.claim && Array.isArray(s.claimed)) adoptClaimed(s.claimed);
      // 确认要和带去的这一份对得上（编号 + 开始时间）：别拿上一遍的「存好了」告诉这一遍
      const sr = s.savedRecord;
      const ours = !switched && box && sr && sr.session === box.trace.session && (!("startedAt" in sr) || (sr.startedAt || "") === (box.trace.startedAt || ""));
      if (ours && sr.saved) {
        H.log("学习台：练习记录已存进档案 " + sr.saved);
        savedNow[key] = { session: sr.savedAs || sr.session, saved: sr.saved, markdown: sr.markdown };
        dropOut(key);
        keepOutbox();
        settle(key, null, savedNow[key]);
      } else if (ours && sr.owner === "unverified") {
        // 服务说不清它是不是这个档案的：不放进这个孩子的拒收列表，放回旧队列等它真正的档案认领
        H.log("学习台：练习记录归属对不上，放回待认领：" + sr.error);
        toLegacy(key, box);
        dropOut(key);
        keepOutbox();
        settle(key, new Error(sr.error || "这份作答不是这个学习档案的"));
      } else if (ours && sr.retry === false) {
        // 服务明确拒收：再送也没用。挪到「拒收」里留着（不丢），告诉在等的练习页
        H.log("学习台：练习记录被存档拒收：" + sr.error);
        putRej(key, { ...box, error: sr.error, at: box.at || Date.now(), triedAt: Date.now(), tries: 0, nextAt: 0, shown: false });   // 做完时间不变，重试时间另记
        dropOut(key);
        keepOutbox();
        settle(key, new Error(sr.error || "存档拒收了这份记录"));
      } else if (box && !switched) {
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
      if (box) { box.tries = (box.tries || 0) + 1; box.nextAt = Date.now() + Math.min(30000, 3000 * box.tries); keepOutbox(); }
      const unsent = (desk.demo && demoReport && demoReport !== demoDelivered) || Object.keys(outbox).length;
      return unsent ? DEMO_RETRY : SLOW;
    }).then((next) => { inflight = false; pollTimer = setTimeout(poll, next); });
  }
  poll();

  return { desk, hide, resume, refreshMap, saveNow, saveOne, copyOne };
}
