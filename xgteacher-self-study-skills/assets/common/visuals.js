/* 小高老师 · 动画示意图组件（练习网页的题目配图）。
   用法：XGVisual.render({type: "fraction", shape: "circle", parts: 4, shade: 1}) → SVG 字符串（自带入场动画）。
   组件：fraction 分数图 / array 点阵 / groups 分组 / numberline 数轴 / clock 钟面 / bars 线段图 / shape 图形 / counters 计数。
   全部 SVG，不用 emoji；颜色和项目其他页面一致。 */
(function () {
  "use strict";
  // 和官网一致：深蓝为主、黄色点缀；苹果、糖果这类实物图保留实物本来的颜色，方便孩子认
  var C = { ink: "#071a3a", soft: "#617088", line: "#bdc5ce", main: "#071a3a", mainSoft: "#e9e5da", gold: "#ffd447",
            goldDeep: "#071a3a", green: "#2e7d5b", red: "#a53b32", teal: "#1f7a6d", paper: "#fffdf7" };
  var PALETTE = ["#071a3a", "#1f7a6d", "#b7791f", "#a53b32", "#3d6d9e", "#6b4c8a"];

  var CSS = [
    ".xv{max-width:100%;height:auto;overflow:visible;font-family:'PingFang SC','Microsoft YaHei',sans-serif}",
    ".xv text{font-family:inherit}",
    ".xv-pop{transform-box:fill-box;transform-origin:center;animation:xvPop .45s cubic-bezier(.3,1.6,.5,1) both;animation-delay:var(--d,0s)}",
    ".xv-fade{animation:xvFade .5s ease both;animation-delay:var(--d,0s)}",
    ".xv-draw{stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:xvDraw .7s ease forwards;animation-delay:var(--d,0s)}",
    ".xv-grow{transform-box:fill-box;transform-origin:left center;animation:xvGrow .7s ease both;animation-delay:var(--d,0s)}",
    ".xv-rot{transform-box:view-box;animation:xvRot 1.4s cubic-bezier(.4,1.3,.5,1) both;animation-delay:var(--d,0s)}",
    ".xv-cross{stroke-dasharray:40;stroke-dashoffset:40;animation:xvDraw .35s ease forwards;animation-delay:var(--d,0s)}",
    "@keyframes xvPop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:scale(1)}}",
    "@keyframes xvFade{from{opacity:0}to{opacity:1}}",
    "@keyframes xvDraw{to{stroke-dashoffset:0}}",
    "@keyframes xvGrow{from{transform:scaleX(0)}to{transform:scaleX(1)}}",
    "@keyframes xvRot{from{transform:rotate(0deg)}to{transform:rotate(var(--to))}}",
    "@media (prefers-reduced-motion:reduce){.xv *{animation:none!important;stroke-dashoffset:0!important}}"
  ].join("\n");

  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function n(v, d) { v = Number(v); return isFinite(v) ? v : d; }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function d(s) { return ' style="--d:' + s.toFixed(2) + 's"'; }
  function svg(w, h, body) { return '<svg class="xv" viewBox="0 0 ' + w + " " + h + '" width="' + w + '" xmlns="http://www.w3.org/2000/svg">' + body + "</svg>"; }
  function text(x, y, s, size, color, anchor, extra) {
    return '<text x="' + x + '" y="' + y + '" font-size="' + (size || 16) + '" fill="' + (color || C.ink) + '" text-anchor="' + (anchor || "middle") + '"' + (extra || "") + ">" + esc(s) + "</text>";
  }

  // 小物件：苹果、星星、花、圆点、方块、糖果
  function item(kind, x, y, r, delay, faded) {
    var g = '<g class="xv-pop"' + d(delay) + (faded ? ' opacity=".35"' : "") + ">";
    if (kind === "apple") {
      g += '<circle cx="' + x + '" cy="' + (y + r * .08) + '" r="' + r * .82 + '" fill="#e2553c"/><path d="M' + x + " " + (y - r * .7) + " q" + r * .15 + " -" + r * .4 + " " + r * .45 + " -" + r * .45 + '" stroke="#7a4a1e" stroke-width="' + r * .14 + '" fill="none" stroke-linecap="round"/>' +
        '<ellipse cx="' + (x + r * .32) + '" cy="' + (y - r * .78) + '" rx="' + r * .3 + '" ry="' + r * .15 + '" fill="#4f9d41" transform="rotate(-25 ' + (x + r * .32) + " " + (y - r * .78) + ')"/><circle cx="' + (x - r * .3) + '" cy="' + (y - r * .15) + '" r="' + r * .16 + '" fill="#fff" opacity=".6"/>';
    } else if (kind === "star") {
      var pts = [];
      for (var i = 0; i < 10; i++) { var a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * .42 : r * .95; pts.push((x + rr * Math.cos(a)).toFixed(1) + "," + (y + rr * Math.sin(a)).toFixed(1)); }
      g += '<polygon points="' + pts.join(" ") + '" fill="' + C.gold + '" stroke="' + C.goldDeep + '" stroke-width="1.2"/>';
    } else if (kind === "flower") {
      for (var k = 0; k < 5; k++) { var b = k * Math.PI * 2 / 5; g += '<circle cx="' + (x + r * .5 * Math.cos(b)).toFixed(1) + '" cy="' + (y + r * .5 * Math.sin(b)).toFixed(1) + '" r="' + r * .42 + '" fill="#ff8fab"/>'; }
      g += '<circle cx="' + x + '" cy="' + y + '" r="' + r * .35 + '" fill="#ffd34e"/>';
    } else if (kind === "block") {
      g += '<rect x="' + (x - r * .8) + '" y="' + (y - r * .8) + '" width="' + r * 1.6 + '" height="' + r * 1.6 + '" rx="' + r * .25 + '" fill="' + C.teal + '" stroke="#1d7f74" stroke-width="1.5"/>';
    } else if (kind === "candy") {
      g += '<path d="M' + (x - r) + " " + (y - r * .45) + " L" + (x - r * .55) + " " + y + " L" + (x - r) + " " + (y + r * .45) + 'Z" fill="#7ec8e3"/><path d="M' + (x + r) + " " + (y - r * .45) + " L" + (x + r * .55) + " " + y + " L" + (x + r) + " " + (y + r * .45) + 'Z" fill="#7ec8e3"/><ellipse cx="' + x + '" cy="' + y + '" rx="' + r * .62 + '" ry="' + r * .5 + '" fill="#ff8fab"/>';
    } else {
      g += '<circle cx="' + x + '" cy="' + y + '" r="' + r * .8 + '" fill="' + C.main + '"/><circle cx="' + (x - r * .25) + '" cy="' + (y - r * .25) + '" r="' + r * .22 + '" fill="#fff" opacity=".55"/>';
    }
    return g + "</g>";
  }

  // ---------------- 分数图
  function fraction(s) {
    var parts = clamp(Math.round(n(s.parts, 4)), 1, 24), shade = clamp(Math.round(n(s.shade, 1)), 0, parts), shape = s.shape || "circle";
    var color = s.color || C.gold, out = "", w, h, i;
    if (shape === "circle") {
      w = 220; h = s.label === false ? 200 : 240;
      var cx = 110, cy = 100, r = 88;
      for (i = 0; i < parts; i++) {
        var a0 = -Math.PI / 2 + i * 2 * Math.PI / parts, a1 = a0 + 2 * Math.PI / parts, large = (a1 - a0) > Math.PI ? 1 : 0;
        var p = parts === 1 ? '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '"' :
          '<path d="M' + cx + " " + cy + " L" + (cx + r * Math.cos(a0)).toFixed(2) + " " + (cy + r * Math.sin(a0)).toFixed(2) + " A" + r + " " + r + " 0 " + large + " 1 " + (cx + r * Math.cos(a1)).toFixed(2) + " " + (cy + r * Math.sin(a1)).toFixed(2) + 'Z"';
        out += p + ' fill="' + C.paper + '" stroke="' + C.ink + '" stroke-width="3" stroke-linejoin="round"/>';
        if (i < shade) out += p.replace("<path", '<path class="xv-fade"' + d(.5 + i * .35)).replace("<circle", '<circle class="xv-fade"' + d(.5)) + ' fill="' + color + '" stroke="' + C.ink + '" stroke-width="3" stroke-linejoin="round"/>';
      }
      if (s.label !== false) out += text(110, 228, shade + "/" + parts, 22, C.ink, "middle", ' font-weight="700" class="xv-fade"' + d(.6 + shade * .35));
    } else {
      w = 320; h = s.label === false ? 110 : 150;
      var bw = 280, bh = shape === "bar" ? 56 : 90, x0 = 20, y0 = 14, cw = bw / parts;
      for (i = 0; i < parts; i++) {
        out += '<rect x="' + (x0 + i * cw).toFixed(1) + '" y="' + y0 + '" width="' + cw.toFixed(1) + '" height="' + bh + '" fill="' + C.paper + '" stroke="' + C.ink + '" stroke-width="3"/>';
        if (i < shade) out += '<rect class="xv-fade"' + d(.5 + i * .3) + ' x="' + (x0 + i * cw).toFixed(1) + '" y="' + y0 + '" width="' + cw.toFixed(1) + '" height="' + bh + '" fill="' + color + '" stroke="' + C.ink + '" stroke-width="3"/>';
      }
      h = y0 + bh + (s.label === false ? 16 : 52);
      if (s.label !== false) out += text(160, y0 + bh + 38, shade + "/" + parts, 22, C.ink, "middle", ' font-weight="700" class="xv-fade"' + d(.6 + shade * .3));
    }
    return svg(w, h, out);
  }

  // ---------------- 点阵（几行几列）
  function array(s) {
    var rows = clamp(Math.round(n(s.rows, 3)), 1, 10), cols = clamp(Math.round(n(s.cols, 4)), 1, 12), kind = s.item || "dot";
    var cell = 34, pad = 20, w = pad * 2 + cols * cell + 60, h = pad * 2 + rows * cell + (s.label === false ? 0 : 40), out = "";
    for (var r = 0; r < rows; r++) {
      out += '<rect class="xv-fade"' + d(r * .35) + ' x="' + (pad - 6) + '" y="' + (pad + r * cell - 2) + '" width="' + (cols * cell + 12) + '" height="' + (cell + 4) + '" rx="10" fill="' + C.mainSoft + '" opacity=".6"/>';
      for (var c = 0; c < cols; c++) out += item(kind, pad + c * cell + cell / 2, pad + r * cell + cell / 2, 13, r * .35 + c * .05);
      out += text(pad + cols * cell + 34, pad + r * cell + cell / 2 + 6, cols, 15, C.soft, "middle", ' class="xv-fade"' + d(r * .35 + .3));
    }
    if (s.label !== false) {
      var lab = s.showAnswer === false ? rows + " × " + cols + " = ?" : rows + " × " + cols + " = " + rows * cols;
      out += text(pad + cols * cell / 2, h - 14, lab, 20, C.ink, "middle", ' font-weight="700" class="xv-fade"' + d(rows * .35 + .3));
    }
    return svg(w, h, out);
  }

  // ---------------- 分组（几组，每组几个）
  function groups(s) {
    var g = clamp(Math.round(n(s.groups, 3)), 1, 8), each = clamp(Math.round(n(s.each, 4)), 0, 12), kind = s.item || "apple";
    var perRow = Math.min(each, 4), rowsIn = Math.max(1, Math.ceil(each / 4)), gw = perRow * 30 + 26, gh = rowsIn * 30 + 30;
    var cols = Math.min(g, 4), gRows = Math.ceil(g / cols), w = cols * (gw + 16) + 16, h = gRows * (gh + 16) + 16 + (s.label === false ? 0 : 40), out = "";
    for (var i = 0; i < g; i++) {
      var gx = 16 + (i % cols) * (gw + 16), gy = 16 + Math.floor(i / cols) * (gh + 16);
      out += '<rect class="xv-pop"' + d(i * .5) + ' x="' + gx + '" y="' + gy + '" width="' + gw + '" height="' + gh + '" rx="22" fill="' + C.paper + '" stroke="' + PALETTE[i % PALETTE.length] + '" stroke-width="3" stroke-dasharray="8 5"/>';
      for (var k = 0; k < each; k++) out += item(kind, gx + 28 + (k % 4) * 30, gy + 30 + Math.floor(k / 4) * 30, 12, i * .5 + .2 + k * .06);
    }
    if (s.label !== false) {
      var lab = s.mode === "add" ? Array(g + 1).join(each + " + ").slice(0, -3) + " = " + (s.showAnswer === false ? "?" : g * each)
        : (s.mode === "divide" ? g * each + " ÷ " + g + " = " + (s.showAnswer === false ? "?" : each) : g + " × " + each + " = " + (s.showAnswer === false ? "?" : g * each));
      out += text(w / 2, h - 14, lab, 20, C.ink, "middle", ' font-weight="700" class="xv-fade"' + d(g * .5 + .2));
    }
    return svg(w, h, out);
  }

  // ---------------- 数轴
  function numberline(s) {
    var from = n(s.from, 0), to = n(s.to, 10), step = n(s.step, 1), span = to - from || 1;
    var w = 560, x0 = 30, x1 = w - 30, y = 120, out = "", X = function (v) { return x0 + (v - from) / span * (x1 - x0); };
    var marks = (s.marks || []).map(Number), jumps = s.jumps || [];
    out += '<line x1="' + (x0 - 14) + '" y1="' + y + '" x2="' + (x1 + 14) + '" y2="' + y + '" stroke="' + C.ink + '" stroke-width="3" stroke-linecap="round"/>';
    out += '<path d="M' + (x1 + 6) + " " + (y - 7) + " L" + (x1 + 18) + " " + y + " L" + (x1 + 6) + " " + (y + 7) + '" fill="none" stroke="' + C.ink + '" stroke-width="3" stroke-linejoin="round"/>';
    var count = Math.round(span / step), every = Math.max(1, Math.ceil(count / 20));
    for (var k = 0; k <= count; k++) {
      var v = from + k * step, xv = X(v), lab = Math.round(v * 1000) / 1000;
      out += '<line x1="' + xv.toFixed(1) + '" y1="' + (y - 8) + '" x2="' + xv.toFixed(1) + '" y2="' + (y + 8) + '" stroke="' + C.ink + '" stroke-width="2"/>';
      if (k % every === 0 || k === count) out += text(xv.toFixed(1), y + 30, lab, 15, C.soft);
    }
    jumps.forEach(function (j, i) {
      var a = X(n(j[0], from)), b = X(n(j[1], from)), mid = (a + b) / 2, hgt = Math.min(70, 20 + Math.abs(b - a) * .35);
      var len = Math.abs(b - a) * 1.6 + 40, col = PALETTE[i % PALETTE.length];
      out += '<path class="xv-draw" style="--len:' + len.toFixed(0) + ";--d:" + (.3 + i * .7).toFixed(2) + 's" d="M' + a.toFixed(1) + " " + (y - 10) + " Q" + mid.toFixed(1) + " " + (y - 10 - hgt * 2).toFixed(1) + " " + b.toFixed(1) + " " + (y - 10) + '" fill="none" stroke="' + col + '" stroke-width="3.5" stroke-linecap="round"/>';
      var diff = Math.round((n(j[1], 0) - n(j[0], 0)) * 1000) / 1000;
      out += text(mid.toFixed(1), (y - 18 - hgt).toFixed(1), j[2] != null ? j[2] : (diff >= 0 ? "+" + diff : String(diff)), 16, col, "middle", ' font-weight="700" class="xv-fade"' + d(.6 + i * .7));
    });
    marks.forEach(function (m, i) { out += '<circle class="xv-pop"' + d(.2 + jumps.length * .7 + i * .2) + ' cx="' + X(m).toFixed(1) + '" cy="' + y + '" r="8" fill="' + C.red + '" stroke="#fff" stroke-width="2"/>'; });
    return svg(w, 160, out);
  }

  // ---------------- 钟面
  function clock(s) {
    var h = n(s.h, 3) % 12, m = clamp(n(s.m, 0), 0, 59), cx = 110, cy = 110, r = 96, out = "";
    out += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + C.paper + '" stroke="' + C.ink + '" stroke-width="5"/>';
    for (var k = 0; k < 60; k++) {
      var a = k * Math.PI / 30, big = k % 5 === 0;
      out += '<line x1="' + (cx + (r - (big ? 14 : 7)) * Math.sin(a)).toFixed(1) + '" y1="' + (cy - (r - (big ? 14 : 7)) * Math.cos(a)).toFixed(1) + '" x2="' + (cx + (r - 3) * Math.sin(a)).toFixed(1) + '" y2="' + (cy - (r - 3) * Math.cos(a)).toFixed(1) + '" stroke="' + C.ink + '" stroke-width="' + (big ? 3 : 1.2) + '"/>';
    }
    for (var i = 1; i <= 12; i++) { var b = i * Math.PI / 6; out += text((cx + (r - 30) * Math.sin(b)).toFixed(1), (cy - (r - 30) * Math.cos(b) + 7).toFixed(1), i, 19, C.ink, "middle", ' font-weight="600"'); }
    var hDeg = (h * 30 + m * .5), mDeg = m * 6;
    out += '<line class="xv-rot" style="--to:' + hDeg + 'deg;transform-origin:' + cx + "px " + cy + 'px" x1="' + cx + '" y1="' + cy + '" x2="' + cx + '" y2="' + (cy - 52) + '" stroke="' + C.ink + '" stroke-width="7" stroke-linecap="round"/>';
    out += '<line class="xv-rot" style="--to:' + mDeg + 'deg;transform-origin:' + cx + "px " + cy + 'px;--d:.2s" x1="' + cx + '" y1="' + cy + '" x2="' + cx + '" y2="' + (cy - 78) + '" stroke="' + C.main + '" stroke-width="4.5" stroke-linecap="round"/>';
    out += '<circle cx="' + cx + '" cy="' + cy + '" r="7" fill="' + C.gold + '" stroke="' + C.ink + '" stroke-width="2"/>';
    if (s.showDigits) out += text(cx, 248, h + ":" + (m < 10 ? "0" : "") + m, 22, C.ink, "middle", ' font-weight="700" class="xv-fade"' + d(1.4));
    return svg(220, s.showDigits ? 262 : 222, out);
  }

  // ---------------- 线段图（应用题的数量关系）
  function bars(s) {
    var rows = (s.rows || []).slice(0, 6), unit = s.unit || "", max = 0, out = "";
    rows.forEach(function (r) { if (r.value != null) max = Math.max(max, n(r.value, 0)); });
    max = max || 1;
    var x0 = 92, wMax = 360, y = 20;
    rows.forEach(function (r, i) {
      var unknown = r.value == null, val = unknown ? n(r.guess, max * .6) : n(r.value, 0), bw = Math.max(18, val / max * wMax);
      var col = r.color || PALETTE[i % PALETTE.length];
      out += text(x0 - 12, y + 24, r.label || "", 16, C.ink, "end", ' font-weight="600"');
      out += '<rect class="xv-grow"' + d(i * .45) + ' x="' + x0 + '" y="' + (y + 6) + '" width="' + bw.toFixed(1) + '" height="26" rx="6" fill="' + (unknown ? "#fff" : col) + '"' + (unknown ? ' stroke="' + col + '" stroke-width="3" stroke-dasharray="7 5"' : "") + "/>";
      if (r.parts > 1) for (var k = 1; k < r.parts; k++) out += '<line class="xv-fade"' + d(i * .45 + .5) + ' x1="' + (x0 + bw * k / r.parts).toFixed(1) + '" y1="' + (y + 6) + '" x2="' + (x0 + bw * k / r.parts).toFixed(1) + '" y2="' + (y + 32) + '" stroke="#fff" stroke-width="3"/>';
      out += text((x0 + bw + 10).toFixed(1), y + 25, unknown ? "?" : (s.showValues === false ? "" : val + unit), 17, unknown ? col : C.ink, "start", ' font-weight="700" class="xv-fade"' + d(i * .45 + .5));
      y += 48;
    });
    if (s.total != null) {
      var tw = wMax;
      out += '<path class="xv-fade"' + d(rows.length * .45 + .2) + ' d="M' + x0 + " " + (y + 2) + " q0 12 12 12 H" + (x0 + tw / 2 - 12) + " q12 0 12 12 q0 -12 12 -12 H" + (x0 + tw - 12) + " q12 0 12 -12" + '" fill="none" stroke="' + C.soft + '" stroke-width="2.5"/>';
      out += text(x0 + tw / 2, y + 50, s.total === "?" ? "一共 ?" : "一共 " + s.total + unit, 17, C.ink, "middle", ' font-weight="700" class="xv-fade"' + d(rows.length * .45 + .4));
      y += 60;
    }
    return svg(540, y + 6, out);
  }

  // ---------------- 图形（周长 / 面积）
  function shape(s) {
    var kind = s.kind || "rect", show = s.show || "none", out = "", W = 340, H = 240, cell = 30;
    var labels = s.labels || {};
    if (kind === "rect" || kind === "square") {
      var a = clamp(Math.round(n(s.w, 5)), 1, 9), b = kind === "square" ? a : clamp(Math.round(n(s.h, 3)), 1, 6);
      var x0 = (W - a * cell) / 2, y0 = 30, rw = a * cell, rh = b * cell;
      out += '<rect x="' + x0 + '" y="' + y0 + '" width="' + rw + '" height="' + rh + '" fill="' + C.paper + '" stroke="' + C.ink + '" stroke-width="3"/>';
      if (show === "area" || s.grid) {
        for (var i = 0; i < a; i++) for (var j = 0; j < b; j++) {
          out += '<rect class="' + (show === "area" ? "xv-pop" : "") + '"' + d(.2 + (j * a + i) * .05) + ' x="' + (x0 + i * cell + 2) + '" y="' + (y0 + j * cell + 2) + '" width="' + (cell - 4) + '" height="' + (cell - 4) + '" rx="4" fill="' + (show === "area" ? "#fff1b8" : "none") + '" stroke="' + C.line + '"/>';
        }
      }
      if (show === "perimeter") {
        var len = 2 * (rw + rh);
        out += '<rect class="xv-draw" style="--len:' + len + ';--d:.3s" x="' + x0 + '" y="' + y0 + '" width="' + rw + '" height="' + rh + '" fill="none" stroke="' + C.red + '" stroke-width="6" stroke-linejoin="round"/>';
      }
      out += text(x0 + rw / 2, y0 + rh + 30, labels.w || (a + (s.unit || "")), 17, C.ink, "middle", ' font-weight="600"');
      out += text(x0 + rw + 12, y0 + rh / 2 + 6, labels.h || (b + (s.unit || "")), 17, C.ink, "start", ' font-weight="600"');
      H = y0 + rh + 46;
    } else if (kind === "triangle") {
      var p = "70,190 270,190 170,40";
      out += '<polygon points="' + p + '" fill="' + C.paper + '" stroke="' + C.ink + '" stroke-width="3" stroke-linejoin="round"/>';
      if (show === "perimeter") out += '<polygon class="xv-draw" style="--len:560;--d:.3s" points="' + p + '" fill="none" stroke="' + C.red + '" stroke-width="6" stroke-linejoin="round"/>';
      if (show === "area") out += '<polygon class="xv-fade"' + d(.3) + ' points="' + p + '" fill="#fff1b8" stroke="' + C.ink + '" stroke-width="3"/>';
      if (labels.a) out += text(170, 216, labels.a, 17, C.ink);
      if (labels.b) out += text(98, 112, labels.b, 17, C.ink, "end");
      if (labels.c) out += text(242, 112, labels.c, 17, C.ink, "start");
      H = 226;
    } else {
      out += '<circle cx="170" cy="115" r="85" fill="' + (show === "area" ? "#fff1b8" : C.paper) + '" stroke="' + C.ink + '" stroke-width="3" class="' + (show === "area" ? "xv-fade" : "") + '"/>';
      if (show === "perimeter") out += '<circle class="xv-draw" style="--len:540;--d:.3s" cx="170" cy="115" r="85" fill="none" stroke="' + C.red + '" stroke-width="6" transform="rotate(-90 170 115)"/>';
      out += '<line x1="170" y1="115" x2="255" y2="115" stroke="' + C.main + '" stroke-width="3" stroke-dasharray="6 5"/><circle cx="170" cy="115" r="4" fill="' + C.ink + '"/>';
      if (labels.r) out += text(212, 106, labels.r, 16, C.main);
    }
    return svg(W, H, out);
  }

  // ---------------- 计数（加减法：出现、划掉）
  function counters(s) {
    var count = clamp(Math.round(n(s.count, 8)), 0, 30), take = clamp(Math.round(n(s.take, 0)), 0, count), add = clamp(Math.round(n(s.add, 0)), 0, 20);
    var kind = s.item || "dot", per = clamp(Math.round(n(s.perRow, 5)), 1, 10), total = count + add, cell = 40, rows = Math.ceil(total / per) || 1;
    var w = per * cell + 40, h = rows * cell + 30 + (s.label === false ? 0 : 40), out = "";
    for (var i = 0; i < total; i++) {
      var x = 20 + (i % per) * cell + cell / 2, y = 20 + Math.floor(i / per) * cell + cell / 2, extra = i >= count;
      out += item(extra ? (s.addItem || "star") : kind, x, y, 14, extra ? 1 + (i - count) * .2 : i * .06);
      if (!extra && i >= count - take) {
        var t = 1 + (i - count + take) * .25;
        out += '<path class="xv-cross" style="--d:' + t.toFixed(2) + 's" d="M' + (x - 13) + " " + (y - 13) + " L" + (x + 13) + " " + (y + 13) + '" stroke="' + C.red + '" stroke-width="4" stroke-linecap="round"/>';
      }
    }
    if (s.label !== false) {
      var lab = take ? count + " − " + take + " = " + (s.showAnswer === false ? "?" : count - take) : (add ? count + " + " + add + " = " + (s.showAnswer === false ? "?" : total) : String(count));
      out += text(w / 2, h - 12, lab, 20, C.ink, "middle", ' font-weight="700" class="xv-fade"' + d(1.2 + (take + add) * .25));
    }
    return svg(w, h, out);
  }

  var TYPES = { fraction: fraction, array: array, groups: groups, numberline: numberline, clock: clock, bars: bars, shape: shape, counters: counters };
  window.XGVisual = {
    css: CSS,
    types: Object.keys(TYPES),
    render: function (spec) {
      if (!spec || !TYPES[spec.type]) return "";
      try { return TYPES[spec.type](spec); } catch (e) { return ""; }
    },
    injectCss: function () {
      if (document.getElementById("xv-css")) return;
      var st = document.createElement("style"); st.id = "xv-css"; st.textContent = CSS; document.head.appendChild(st);
    }
  };
})();
