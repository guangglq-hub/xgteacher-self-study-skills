/* 小高老师 · 页面外框（地图、练习页共用，scripts/xglib.py fill_page 打包进页面）
 *
 * 1. XGHost：页面在 Agent 的右侧面板里打开时（MCP Apps，比如 WorkBuddy），和对话双向通信：
 *    拿题目数据、做完自动把学习记录存进学习档案、给对话发一句话。直接打开网页文件时什么都不做。
 * 2. XGFrame：按右侧栏的实际宽高切三种版式（tall 竖屏 / square 方形 / wide 宽屏），
 *    栏太窄、画面放不下时弹出"太挤啦"提示，教孩子把预览栏往左拉宽。
 * 3. 诊断日志：和宿主之间每一次握手、请求、回复、出错都记一行（不记孩子的答题内容）。
 *    XGHost.diagnostics() 拿到整段文字给家长复制；在面板里时也会存到电脑上的日志文件（xg_log）。
 */
(function () {
  "use strict";
  var PROTOCOL = "2026-01-26";

  // ---------------------------------------------------------------- XGHost
  var nextId = 1, pending = {}, handlers = {}, buffered = {};
  var host = window.XGHost = {
    inHost: false,     // true：在支持 MCP Apps 的 Agent 面板里
    ctx: {},           // 宿主给的上下文：containerDimensions、displayMode、theme…
    toolInput: null,   // 打开这个面板的那次工具调用的参数
    toolResult: null   // 那次工具调用的结果（structuredContent 里有 workspace、session…）
  };
  var embedded = window.parent && window.parent !== window;

  // ---------------------------------------------------------------- 诊断日志
  var T0 = Date.now(), LOG = [], LOG_MAX = 400, unsent = [], pageName = "page";
  function stamp() { var d = new Date(); return d.toTimeString().slice(0, 8) + "." + String(d.getMilliseconds()).padStart(3, "0") + " +" + ((Date.now() - T0) / 1000).toFixed(1) + "s"; }
  function short(v, n) { v = typeof v === "string" ? v : JSON.stringify(v); v = v == null ? "" : String(v); return v.length > (n || 80) ? v.slice(0, n || 80) + "…" : v; }
  function log(line) {
    var s = stamp() + "  " + line;
    LOG.push(s); if (LOG.length > LOG_MAX) LOG.splice(0, LOG.length - LOG_MAX);
    unsent.push(s);
    try { console.log("[xg]", line); } catch (e) { /* 没有 console */ }
  }
  host.log = log;
  log("页面启动：" + location.protocol + (embedded ? "，在框架里（可能是 Agent 面板）" : "，不在框架里（直接打开的网页文件）") +
      "，窗口 " + window.innerWidth + "×" + window.innerHeight);

  function post(msg) { try { window.parent.postMessage(msg, "*"); } catch (e) { /* 宿主不在了 */ } }
  function describe(method, params) {
    params = params || {};
    if (method === "tools/call") return "tools/call " + params.name;
    if (method === "ui/message") { var c = (params.content || [])[0] || {}; return "ui/message（发到对话，" + String(c.text || "").length + " 字：" + short(c.text, 30) + "）"; }
    if (method === "ui/initialize") return "ui/initialize（握手，协议 " + params.protocolVersion + "）";
    return method;
  }
  function request(method, params, timeoutMs, quiet) {
    if (!embedded) { if (!quiet) log("✗ " + describe(method, params) + "：不在 Agent 面板里，发不出去"); return Promise.reject(new Error("不在 Agent 面板里")); }
    var id = "xg" + (nextId++), sentAt = Date.now(), what = describe(method, params);
    if (!quiet) log("→ " + id + " " + what);
    return new Promise(function (resolve, reject) {
      var t = setTimeout(function () {
        delete pending[id];
        if (!quiet) log("✗ " + id + " " + what + "：" + ((timeoutMs || 20000) / 1000) + " 秒没有回复（宿主可能不支持这个请求）");
        reject(new Error(method + " 超时"));
      }, timeoutMs || 20000);
      pending[id] = {
        resolve: function (r) {
          clearTimeout(t);
          if (!quiet) log("← " + id + " 成功 " + (Date.now() - sentAt) + "ms" + (r && r.isError ? "，但工具报错：" + short(((r.content || [])[0] || {}).text, 120) : ""));
          resolve(r);
        },
        reject: function (e) { clearTimeout(t); if (!quiet) log("✗ " + id + " " + what + " 被拒绝：" + short(e && e.message, 160)); reject(e); }
      };
      post({ jsonrpc: "2.0", id: id, method: method, params: params || {} });
    });
  }
  function notify(method, params) { if (embedded) { log("→ 通知 " + method); post({ jsonrpc: "2.0", method: method, params: params || {} }); } }
  function emit(name, data) {
    if (handlers[name] && handlers[name].length) handlers[name].forEach(function (cb) { try { cb(data); } catch (e) { console.error(e); } });
    else buffered[name] = data;   // 先到的通知留着，等页面挂上回调再交给它
  }
  host.on = function (name, cb) {
    (handlers[name] = handlers[name] || []).push(cb);
    if (name in buffered) { var d = buffered[name]; delete buffered[name]; cb(d); }
  };

  window.addEventListener("message", function (ev) {
    if (!embedded || ev.source !== window.parent) return;
    var m = ev.data;
    if (!m || m.jsonrpc !== "2.0") return;
    if (m.id != null && !m.method && !pending[m.id]) { log("← 收到对 " + m.id + " 的回复，但已经超时放弃了"); return; }
    if (m.id != null && !m.method && pending[m.id]) {       // 宿主对我们请求的回复
      var p = pending[m.id]; delete pending[m.id];
      if (m.error) p.reject(new Error(m.error.message || "宿主拒绝了请求")); else p.resolve(m.result || {});
      return;
    }
    if (m.method && m.id != null) {                          // 宿主发来的请求
      log("← 宿主请求 " + m.method);
      if (m.method === "ui/resource-teardown") { emit("teardown", m.params); post({ jsonrpc: "2.0", id: m.id, result: {} }); return; }
      if (m.method === "ping") { post({ jsonrpc: "2.0", id: m.id, result: {} }); return; }
      log("  （页面不支持 " + m.method + "，已回复不支持）");
      post({ jsonrpc: "2.0", id: m.id, error: { code: -32601, message: "不支持：" + m.method } });
      return;
    }
    if (m.method !== "ui/notifications/host-context-changed") log("← 通知 " + m.method + (m.method === "ui/notifications/tool-result" ? "（structuredContent：" + short(Object.keys(((m.params || {}).structuredContent) || {}).join(","), 80) + "）" : ""));
    switch (m.method) {                                      // 宿主发来的通知
      case "ui/notifications/tool-input": host.toolInput = (m.params || {}).arguments || {}; emit("toolInput", host.toolInput); break;
      case "ui/notifications/tool-result": host.toolResult = m.params || {}; emit("toolResult", host.toolResult); break;
      case "ui/notifications/tool-cancelled": emit("cancelled", m.params || {}); break;
      case "ui/notifications/host-context-changed":
        for (var k in (m.params || {})) host.ctx[k] = m.params[k];
        applyContainer(); frame.update(); emit("context", host.ctx); break;
    }
  });

  // 握手：在面板里 → true；直接打开的网页文件、或宿主不说话 → false（照旧走复制粘贴）
  var connecting = null;
  host.connect = function (opts) {
    if (connecting) return connecting;
    opts = opts || {};
    pageName = opts.name || pageName;
    if (!embedded) { log("网页文件模式：做完只能复制粘贴回对话（要自动发回，得让小高老师用右侧面板工具打开）"); return (connecting = Promise.resolve(false)); }
    connecting = request("ui/initialize", {
      appInfo: { name: "xgteacher-" + (opts.name || "page"), version: opts.version || "1" },
      appCapabilities: { availableDisplayModes: ["inline", "fullscreen"] },
      protocolVersion: PROTOCOL
    }, opts.timeoutMs || 2500).then(function (r) {
      host.inHost = true;
      host.ctx = (r && r.hostContext) || {};
      host.hostInfo = r && r.hostInfo;
      host.hostCapabilities = (r && r.hostCapabilities) || {};
      log("握手成功：宿主 " + short(host.hostInfo, 80) + "，协议 " + (r && r.protocolVersion) + "，宿主能力 " + short(Object.keys(host.hostCapabilities).join(",") || "（没说）", 120) +
          "，容器 " + short(host.ctx.containerDimensions, 80) + "，displayMode " + host.ctx.displayMode);
      document.documentElement.classList.add("in-host");
      notify("ui/notifications/initialized", {});
      applyContainer(); frame.update(); startSizeReport();
      return true;
    }, function (e) { log("握手失败：" + short(e && e.message, 120) + "。按网页文件模式运行（复制粘贴）"); return false; });
    return connecting;
  };
  // 打开面板的那次工具调用结果（里面有 workspace、session…）
  host.waitToolResult = function (timeoutMs) {
    if (host.toolResult) return Promise.resolve(host.toolResult);
    return new Promise(function (resolve, reject) {
      var t = setTimeout(function () { reject(new Error("没收到打开面板的数据")); }, timeoutMs || 30000);
      host.on("toolResult", function (r) { clearTimeout(t); resolve(r); });
    });
  };
  // quiet：学习台的轮询这类反复调用不写进诊断日志，免得刷屏
  host.callTool = function (name, args, timeoutMs, quiet) {
    return request("tools/call", { name: name, arguments: args || {} }, timeoutMs || 30000, quiet).then(function (r) {
      if (r && r.isError) {
        var msg = ((r.content || [])[0] || {}).text || "工具出错";
        throw new Error(msg);
      }
      return r;
    });
  };
  // 往对话里发一句话（就像孩子自己打字发出去），AI 会接着回应
  host.say = function (text) {
    return request("ui/message", { role: "user", content: [{ type: "text", text: text }] }).then(function (r) {
      if (r && r.isError) { log("  宿主说没发出去：" + short(r, 160)); throw new Error("宿主没有把消息发到对话"); }
      return r;
    }).finally(function () { host.flushLog(); });
  };

  // 诊断：整段文字（家长点「复制诊断信息」），以及在面板里存到电脑上的日志文件
  host.diagnostics = function () {
    var head = [
      "小高老师 · AI 自学 skill 诊断信息（" + pageName + "）",
      "时间：" + new Date().toString(),
      "模式：" + (host.inHost ? "右侧面板（MCP Apps）" : (embedded ? "在框架里，但没和宿主握手成功" : "网页文件（直接打开）")),
      "宿主：" + short(host.hostInfo || "无", 120) + "　宿主能力：" + short(Object.keys(host.hostCapabilities || {}).join(",") || "无", 120),
      "版式：" + frame.shape + "　窗口：" + window.innerWidth + "×" + window.innerHeight + "　容器：" + short(host.ctx.containerDimensions || "无", 80),
      "浏览器：" + short(navigator.userAgent, 160),
      "---- 日志 ----"
    ];
    return head.concat(LOG).join("\n");
  };
  var workspaceForLog = null;
  host.setLogWorkspace = function (ws) { workspaceForLog = ws; };
  host.flushLog = function () {
    if (!host.inHost || !unsent.length) return Promise.resolve();
    var lines = unsent.splice(0, unsent.length);
    return request("tools/call", { name: "xg_log", arguments: { page: pageName, workspace: workspaceForLog || undefined, lines: lines } }, 8000, true)
      .then(function () { /* 已存 */ }, function () { unsent = lines.concat(unsent).slice(-LOG_MAX); });
  };
  window.addEventListener("error", function (e) { log("页面脚本出错：" + short(e.message, 160) + " @" + short(e.filename, 40) + ":" + e.lineno); });
  window.addEventListener("unhandledrejection", function (e) { log("未处理的失败：" + short(e.reason && e.reason.message || e.reason, 160)); });
  document.addEventListener("visibilitychange", function () { if (document.visibilityState === "hidden") host.flushLog(); });
  // 悄悄告诉 AI 现在的状态（不占一条消息，下一轮对话时 AI 能看到）
  host.setContext = function (text, structured) {
    var p = { content: [{ type: "text", text: text }] };
    if (structured) p.structuredContent = structured;
    return request("ui/update-model-context", p);
  };

  // 宿主给的容器尺寸：固定高度 → 铺满；只给最大高度 → 页面自己定高度并告诉宿主
  var flexibleHeight = false;
  function applyContainer() {
    var d = host.ctx.containerDimensions || {}, root = document.documentElement;
    flexibleHeight = !("height" in d);
    if (!flexibleHeight) { root.style.height = "100%"; return; }
    var want = frame.opts.preferHeight ? frame.opts.preferHeight(frame.shape, window.innerWidth) : 680;
    if (d.maxHeight) want = Math.min(want, d.maxHeight);
    root.style.height = Math.round(want) + "px";
  }
  var lastSize = "";
  function reportSize() {
    if (!host.inHost) return;
    var w = Math.ceil(document.documentElement.getBoundingClientRect().width);
    var h = Math.ceil(flexibleHeight ? document.documentElement.getBoundingClientRect().height : window.innerHeight);
    var key = w + "x" + h; if (key === lastSize) return; lastSize = key;
    notify("ui/notifications/size-changed", { width: w, height: h });
  }
  function startSizeReport() {
    if (window.ResizeObserver) new ResizeObserver(function () { reportSize(); }).observe(document.documentElement);
    reportSize();
  }

  // 本地存储在有的面板（沙箱 iframe）里会直接报错：包一层，出错就当没有
  host.store = {
    get: function (k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { window.localStorage.setItem(k, v); } catch (e) { /* 忽略 */ } }
  };

  // ---------------------------------------------------------------- XGFrame
  var frame = window.XGFrame = { shape: "", cramped: false, opts: { minWidth: 340 } };
  // 版式：按宽度和宽高比分三档。页面可以改阈值（opts.wideAt / squareAt / tallRatio / wideRatio）
  function pickShape(w, h) {
    var o = frame.opts, ratio = h > 0 ? w / h : 1.6;
    if (w < (o.squareAt || 600) || ratio < (o.tallRatio || 0.82)) return "tall";
    if (w >= (o.wideAt || 900) && ratio >= (o.wideRatio || 1.2)) return "wide";
    return "square";
  }
  frame.update = function () {
    var w = window.innerWidth, h = window.innerHeight;
    if (host.inHost && flexibleHeight) h = (host.ctx.containerDimensions || {}).maxHeight || w / 1.6;
    var shape = pickShape(w, h), root = document.documentElement, changed = shape !== frame.shape;
    frame.shape = shape;
    root.setAttribute("data-shape", shape);
    if (changed && host.inHost) applyContainer();
    var cramped = w < frame.opts.minWidth;
    if (cramped !== frame.cramped) { frame.cramped = cramped; showCramped(cramped); }
    if (changed) { try { window.dispatchEvent(new CustomEvent("xg:shape", { detail: { shape: shape } })); } catch (e) { /* 老浏览器 */ } }
    return shape;
  };
  frame.init = function (opts) {
    for (var k in (opts || {})) frame.opts[k] = opts[k];
    frame.update();
    var t; window.addEventListener("resize", function () { clearTimeout(t); t = setTimeout(frame.update, 60); });
    return frame.shape;
  };

  // "太挤啦"：两边的墙往里挤，中间的画面被压扁；下面一只手把左边的分隔线往左拉
  var CRAMP_CSS =
    ".xg-cramped{position:fixed;left:8px;right:8px;top:8px;z-index:9999;background:#fff;border:2.5px solid #2b2a33;border-radius:18px;" +
    "box-shadow:0 10px 30px rgba(0,0,0,.18);padding:12px 12px 10px;font:14px/1.6 'PingFang SC','Microsoft YaHei',system-ui,sans-serif;color:#2b2a33;" +
    "animation:xgDrop .45s cubic-bezier(.2,1.3,.4,1) both;text-align:center}" +
    ".xg-cramped b{display:block;font-size:17px;margin-top:2px}" +
    ".xg-cramped p{margin:4px 0 8px;font-size:13px;color:#6b6878}" +
    ".xg-cramped button{border:0;border-radius:12px;background:#ebe8ff;color:#3d32a8;font:inherit;font-weight:700;padding:6px 14px;cursor:pointer}" +
    ".xg-cramped svg{display:block;margin:0 auto;width:150px;height:74px;overflow:visible}" +
    ".xg-cramped .wl{animation:xgWallL 1.6s ease-in-out infinite}.xg-cramped .wr{animation:xgWallR 1.6s ease-in-out infinite}" +
    ".xg-cramped .pg{transform-box:fill-box;transform-origin:center;animation:xgSquish 1.6s ease-in-out infinite}" +
    ".xg-cramped .sw{animation:xgSweat 1.6s ease-in-out infinite}" +
    ".xg-cramped .hand{animation:xgPull 1.6s ease-in-out infinite}" +
    "@keyframes xgDrop{from{transform:translateY(-30px);opacity:0}to{transform:none;opacity:1}}" +
    "@keyframes xgWallL{0%,100%{transform:translateX(0)}45%,60%{transform:translateX(12px)}}" +
    "@keyframes xgWallR{0%,100%{transform:translateX(0)}45%,60%{transform:translateX(-12px)}}" +
    "@keyframes xgSquish{0%,100%{transform:scaleX(1)}45%,60%{transform:scaleX(.72)}}" +
    "@keyframes xgSweat{0%,40%{opacity:0;transform:translateY(0)}55%{opacity:1}75%,100%{opacity:0;transform:translateY(8px)}}" +
    "@keyframes xgPull{0%,30%{transform:translateX(0)}70%,100%{transform:translateX(-22px)}}" +
    "@media (prefers-reduced-motion:reduce){.xg-cramped *{animation:none!important}}";
  var CRAMP_SVG =
    '<svg viewBox="0 0 150 74" aria-hidden="true">' +
    '<g class="wl"><rect x="14" y="4" width="8" height="50" rx="3" fill="#cbc6bc"/></g>' +
    '<g class="wr"><rect x="128" y="4" width="8" height="50" rx="3" fill="#cbc6bc"/></g>' +
    '<g class="pg"><rect x="40" y="8" width="70" height="42" rx="8" fill="#ebe8ff" stroke="#6c5ce7" stroke-width="2.5"/>' +
    '<circle cx="62" cy="26" r="3" fill="#3d32a8"/><circle cx="88" cy="26" r="3" fill="#3d32a8"/>' +
    '<path d="M64 38q11-7 22 0" fill="none" stroke="#3d32a8" stroke-width="2.4" stroke-linecap="round"/></g>' +
    '<path class="sw" d="M104 12q4 6 0 9q-4-3 0-9z" fill="#3a8fd9"/>' +
    '<g class="hand"><rect x="12" y="58" width="3" height="14" rx="1.5" fill="#6c5ce7"/>' +
    '<path d="M10 65h-10m4-4l-4 4l4 4" fill="none" stroke="#6c5ce7" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>' +
    '<text x="75" y="70" text-anchor="middle" font-size="10" fill="#6b6878">往左拉宽</text></svg>';
  var crampBox = null, crampDismissed = false;
  function showCramped(on) {
    if (!on) { if (crampBox) crampBox.remove(); crampBox = null; crampDismissed = false; return; }
    if (crampDismissed || crampBox || !document.body) return;
    if (!document.getElementById("xg-cramped-css")) {
      var st = document.createElement("style"); st.id = "xg-cramped-css"; st.textContent = CRAMP_CSS; document.head.appendChild(st);
    }
    crampBox = document.createElement("div");
    crampBox.className = "xg-cramped"; crampBox.setAttribute("role", "alert");
    crampBox.innerHTML = CRAMP_SVG + "<b>地方太挤啦</b><p>把这一栏拉宽一点：按住它左边的分隔线，往左拖，画面就能完整显示。</p>" +
      '<button type="button">先这样看</button>';
    crampBox.querySelector("button").addEventListener("click", function () { crampDismissed = true; crampBox.remove(); crampBox = null; });
    document.body.appendChild(crampBox);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { if (frame.cramped) showCramped(true); });
})();
