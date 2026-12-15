// 学习台入口。地图数据两种来路：
// 1. 网页文件（scripts/learner.py map）：数据打包在页面里，window.XG；
// 2. Agent 右侧面板（scripts/mcp_server.py）：通过 window.XGHost 向技能的 MCP 服务要，
//    之后轮询学习台：AI 推来的练习盖在地图上做，进度变了地图自己刷新。
import { createApp, markRaw, shallowReactive } from "vue";
import App from "./App.vue";
import { PAGE_VERSION } from "./bridge.js";
import { useDesk } from "./useDesk.js";
import "./desk.css";

window.XGFrame.init({ minWidth: 320, squareAt: 620, wideAt: 980, preferHeight: (shape) => (shape === "wide" ? 680 : 900) });

// 地图数据很大，只在整份换掉时更新页面（markRaw：不做深层响应式）
// archive：现在这个学习档案的身份；switching：档案刚换、新档案的地图还没到（先收起上一个孩子的地图）
const boot = shallowReactive({ message: "", xg: null, inPanel: false, desk: null, loadingSubject: null, switchSubject: null, mistake: null, savePhoto: null,
  archive: "", switching: false, archiveNow: null, checkArchive: null });
window.XGMapUpdate = (next) => {
  if (!next) return;
  boot.xg = markRaw(next);
  if (!boot.archive || !next.archive || next.archive === boot.archive) boot.switching = false;
};
if (window.XG) boot.xg = markRaw(window.XG);
// 换科（科目 tab）：网页文件直接跳到那一科的地图文件
boot.switchSubject = (id, name) => { location.href = encodeURIComponent("闯关地图-" + name + ".html"); return Promise.resolve(); };
createApp(App, { boot }).mount("#app");

if (!window.XG) {
  const H = window.XGHost;
  boot.message = "正在打开闯关地图……";
  H.connect({ name: "map" }).then((inHost) => {
    if (!inHost) { boot.message = "这个页面要在小高老师的对话里打开。请回到对话，说「打开闯关地图」。"; return; }
    return H.waitToolResult().then((r) => {
      const a = (r && r.structuredContent) || H.toolInput || {};
      if (H.setLogWorkspace) H.setLogWorkspace(a.workspace);
      return H.callTool("xg_page_data", { kind: "map", workspace: a.workspace, subject: a.subject, page: PAGE_VERSION }).then((res) => {
        boot.inPanel = true;
        boot.xg = markRaw(res.structuredContent.data);
        a.subject = boot.xg.subject;   // 之后轮询刷新、换科都按这一科
        a.archive = boot.xg.archive || "";   // 档案身份：学习台按它分开存没存好的作答
        boot.archive = a.archive;
        boot.archiveNow = () => a.archive || "";
        // 换科：取过的先拿缓存马上显示，同时取一份最新的。每次换科一个序号，回来时序号、档案都对得上才用
        // （先点物理、回音还没到就换了档案或者又点了别的科：那份回音不要了）
        const cache = {};
        let subjSeq = 0;
        boot.switchSubject = (id) => {
          if (boot.xg && boot.xg.subject && boot.xg.archive === a.archive) cache[boot.xg.subject] = boot.xg;
          a.subject = id;
          const seq = ++subjSeq, arch = a.archive;
          if (cache[id] && cache[id].archive === arch) boot.xg = cache[id];   // 档案换过：上一个档案缓存的地图不用
          boot.loadingSubject = id;
          const args = { kind: "map", workspace: a.workspace, subject: id, page: PAGE_VERSION };
          if (arch) args.archive = arch;
          return H.callTool("xg_page_data", args).then((r) => {
            const d = r.structuredContent.data;
            if (seq === subjSeq && a.archive === arch && a.subject === id && (!arch || !d.archive || d.archive === arch)) boot.xg = markRaw(d);
          }, (e) => { H.log("换科没成功：" + (e && e.message)); }).then(() => { if (boot.loadingSubject === id) boot.loadingSubject = null; });
        };
        // 学习台发现档案换了（重新建档、换了孩子）：先收起上一个孩子的地图、错题本、换科请求，按新档案的默认科目取地图
        a.onArchive = (id) => {
          subjSeq++;
          Object.keys(cache).forEach((k) => delete cache[k]);
          boot.loadingSubject = null;
          boot.archive = id;
          boot.message = "学习档案换了，正在打开这个档案的地图……";
          boot.switching = true;
        };
        if (H.flushLog) H.flushLog();
        const d = useDesk(H, a, window.XGMapUpdate);
        boot.desk = { state: d.desk, hide: d.hide, resume: d.resume, saveOne: d.saveOne, copyOne: d.copyOne };
        // 错题本：孩子改错因、消掉（做对过同类题的）错题，直接写进学习档案，写完刷新地图数据
        // 都带上错题本打开时的档案身份（archive）：中途换了孩子，服务就拒绝，不会写进新档案
        boot.mistake = (action, id, cause, archive) => H.callTool("xg_mistake", { workspace: a.workspace, archive: archive || a.archive || undefined, action, id, cause })
          .then((r) => { d.refreshMap(); return r.structuredContent; });
        // 录入错题：拍的照片存进 学习档案/错题本/照片/，发给小高老师的话里带上路径
        boot.savePhoto = (data, thumb, archive) => H.callTool("xg_save_photo", { workspace: a.workspace, archive: archive || a.archive || undefined, data, thumb }, 60000)
          .then((r) => r.structuredContent);
        // 发消息给小高老师以前再问一次：现在还是不是这个档案
        boot.checkArchive = (id) => H.callTool("xg_page_data", { kind: "archive", workspace: a.workspace, archive: id }, 8000)
          .then((r) => !!r.structuredContent && r.structuredContent.archive === id, () => false);
      });
    }).catch((e) => {
      if (H.log) H.log("地图没打开：" + (e && e.message));
      if (H.flushLog) H.flushLog();
      boot.message = "地图没打开：" + ((e && e.message) || "") + "。请回到对话，说「打开闯关地图」。";
    });
  });
}
