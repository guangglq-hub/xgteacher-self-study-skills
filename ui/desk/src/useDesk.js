// 学习台：AI 推过来的练习以遮罩盖在地图上做（不开新页面）；进度变了地图自己刷新。只在右侧面板里运行。
// 练习页（practice.html，window.XG_DESK = true）在遮罩的 iframe 里，通过 parent.XGDesk 告诉这里做完了、要关掉。
import { reactive } from "vue";
import { PAGE_VERSION } from "./bridge.js";

export function useDesk(H, a, onProgress) {
  const desk = reactive({
    open: false,          // 遮罩开着
    html: "",             // 遮罩里的练习页
    closeLabel: "先回地图",
    closeDone: false,
    chip: "",             // 没做完先回地图时，地图上「接着做」的按钮
  });
  let pending = null, loaded = null, version = null, busy = false;
  const finished = {};

  function show() { desk.open = true; desk.chip = ""; }
  function hide() {
    desk.open = false;
    if (loaded && finished[loaded]) { desk.html = ""; loaded = null; }
    // 没做完就先回地图：题目留着（不重新加载），地图上一个按钮可以接着做
    if (loaded && !finished[loaded]) desk.chip = "「" + ((pending && pending.title) || "练习") + "」还没做完 · 接着做";
  }
  function open(p) {
    if (loaded === p.session) { show(); return; }
    H.log("学习台：打开推过来的练习 " + p.session);
    loaded = p.session;
    H.callTool("xg_page_data", { kind: "practice_page", workspace: a.workspace, session: p.session }).then((res) => {
      desk.closeLabel = "先回地图"; desk.closeDone = false;
      desk.html = res.structuredContent.html;
      show();
    }, (e) => { loaded = null; H.log("练习页没拿到：" + (e && e.message)); });
  }
  function resume() { if (pending) open(pending); }

  window.XGDesk = {
    workspace: a.workspace,
    finished(session) {
      finished[session] = true;
      desk.closeLabel = "回到地图"; desk.closeDone = true;
      H.log("学习台：练习做完 " + session);
    },
    close: hide,
  };

  function refreshMap() {
    H.callTool("xg_page_data", { kind: "map", workspace: a.workspace, subject: a.subject, page: PAGE_VERSION }, 30000, true)
      .then((res) => onProgress(res.structuredContent.data), () => { /* 下次轮询再试 */ });
  }
  function poll() {
    if (busy) return;
    busy = true;
    H.callTool("xg_desk_poll", { workspace: a.workspace, page: PAGE_VERSION }, 10000, true).then((res) => {
      const s = res.structuredContent || {};
      pending = s.pending || null;
      if (version !== null && s.progressVersion !== version) refreshMap();
      version = s.progressVersion;
      // 新推来的一套（不是正在做、也没做完的）：直接盖上来
      if (pending && !finished[pending.session] && loaded !== pending.session) open(pending);
    }, () => { /* 面板可能刚好在忙，下次再问 */ }).then(() => { busy = false; });
  }
  poll();
  setInterval(poll, 2500);

  return { desk, hide, resume };
}
