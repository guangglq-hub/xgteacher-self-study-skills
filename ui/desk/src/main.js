// 学习台入口。地图数据两种来路：
// 1. 网页文件（scripts/learner.py map）：数据打包在页面里，window.XG；
// 2. Agent 右侧面板（scripts/mcp_server.py）：通过 window.XGHost 向技能的 MCP 服务要，背景图随页面模板给（window.XG_BG），
//    之后轮询学习台：AI 推来的练习盖在地图上做，进度变了地图自己刷新。
import { createApp, markRaw, shallowReactive } from "vue";
import App from "./App.vue";
import { PAGE_VERSION } from "./bridge.js";
import { useDesk } from "./useDesk.js";
import "./desk.css";

window.XGFrame.init({ minWidth: 340, squareAt: 620, wideAt: 980, preferHeight: (shape) => (shape === "wide" ? 680 : 900) });

// 地图数据很大，只在整份换掉时更新页面（markRaw：不做深层响应式）
const boot = shallowReactive({ message: "", xg: null, inPanel: false, desk: null });
window.XGMapUpdate = (next) => { boot.xg = markRaw(next); };
if (window.XG) boot.xg = markRaw(window.XG);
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
        if (H.flushLog) H.flushLog();
        const d = useDesk(H, a, window.XGMapUpdate);
        boot.desk = { state: d.desk, hide: d.hide, resume: d.resume };
      });
    }).catch((e) => {
      if (H.log) H.log("地图没打开：" + (e && e.message));
      if (H.flushLog) H.flushLog();
      boot.message = "地图没打开：" + ((e && e.message) || "") + "。请回到对话，说「打开闯关地图」。";
    });
  });
}
