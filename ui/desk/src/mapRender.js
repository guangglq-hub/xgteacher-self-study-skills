// 单元地图：蛇形棋盘。按先修关系分层排关卡，算出路口和弯路，画成一张 SVG（字符串，页面里 v-html 放进去）。
import { isDone, isDoing, starCount } from "./core.js";

export const SCENES = [
  { bg: "#e3f2d3", hill: ["#cfe8b8", "#bddfa1"], deco: ["d-tree", "d-flower", "d-bush", "d-flower"], sky: "d-sun" },
  { bg: "#d8ebd2", hill: ["#c3e0ba", "#a9d29e"], deco: ["d-pine", "d-mushroom", "d-pine", "d-bush"] },
  { bg: "#f7e7c6", hill: ["#f0d7a6", "#e8c98c"], deco: ["d-cactus", "d-rock", "d-cactus"], sky: "d-sun" },
  { bg: "#d2ecf3", hill: ["#f3e2bd", "#ecd5a4"], deco: ["d-palm", "d-shell", "d-wave", "d-wave"] },
  { bg: "#fbe3ec", hill: ["#f8d0de", "#f3bccf"], deco: ["d-lolly", "d-candy", "d-cupcake"] },
  { bg: "#e4ecf8", hill: ["#f4f7fc", "#dbe5f3"], deco: ["d-snowmt", "d-snowman", "d-flake", "d-pine"] },
  { bg: "#f6e0d5", hill: ["#e9c8b6", "#dcb19b"], deco: ["d-volcano", "d-rock", "d-lava"] },
  { bg: "#dcdaf4", hill: ["#cbc7ee", "#bcb6e6"], deco: ["d-moon", "d-planet", "d-dot", "d-dot"] },
  { bg: "#f3ecd0", hill: ["#e6deb3", "#d9cf9a"], deco: ["d-apple", "d-sunflower", "d-bush"], sky: "d-sun" },
  { bg: "#cfe5f2", hill: ["#bcdaea", "#a7cde2"], deco: ["d-fish", "d-weed", "d-bubble", "d-bubble"] },
];
export const scene = (i) => SCENES[i % SCENES.length];

export function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
}
export function use(id, x, y, w, h, extra) {
  return '<use href="#' + id + '" x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + w + '" height="' + h + '"' + (extra || "") + "/>";
}

function seeded(seed) {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) { h ^= seed.charCodeAt(i); h = Math.imul(h, 16777619); }
  return function () {
    h += 0x6D2B79F5; let t = h;
    t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
// 先修关系分层，每层最多 3 个并排成岔路，多了按课本顺序拆成下一段
function buildSteps(ch) {
  const byLayer = {};
  ch.stages.forEach((s) => { (byLayer[s.layer] = byLayer[s.layer] || []).push(s); });
  const steps = [];
  Object.keys(byLayer).map(Number).sort((a, b) => a - b).forEach((L) => {
    const row = byLayer[L].sort((a, b) => a.order - b.order);
    for (let i = 0; i < row.length; i += 3) steps.push(row.slice(i, i + 3));
  });
  return steps;
}
function splitName(name) {
  if (name.length <= 9) return [name];
  const cut = Math.ceil(name.length / 2), lines = [name.slice(0, cut), name.slice(cut)];
  if (lines[1].length > 9) lines[1] = lines[1].slice(0, 8) + "…";
  return lines;
}

// COL 是最窄列宽；colW 是实际列宽：屏幕宽时自动拉开，最多到 COL_MAX
const COL = 190, COL_MAX = 340, FORK = 168, PADL = 170, PADR = 220, TOP = 40, BOTTOM = 70, GAP = 36;
export const MIN_SCALE = 0.62;   // 再小字就看不清：改成在地图里滚着看
const NARROW = 620;              // 地图框比这窄（或者竖着）算窄屏：左右滑
const FOOT = 40;                 // 左右滑时底下留给「小高老师」角标的高度，别盖住关卡名字

function layout(steps, k, colW) {
  const rows = [];
  for (let i = 0; i < steps.length; i += k) rows.push(steps.slice(i, i + k));
  let y = TOP;
  const info = [];
  rows.forEach((r) => {
    const h = Math.max(...r.map((s) => s.length)) * FORK;
    info.push({ top: y, h, mid: y + h / 2 - 10 });
    y += h + GAP;
  });
  return { k, rows, info, W: PADL + k * colW + PADR, H: y - GAP + BOTTOM, colW };
}
function bestLayout(steps, boxW, boxH) {
  let best = null;
  for (let k = 1; k <= steps.length; k++) {
    const L = layout(steps, k, COL), s = Math.min(boxW / L.W, boxH / L.H);
    if (!best || s > best.s + 0.001) { best = L; best.s = s; }
  }
  return best;
}
function curve(a, da, b, db) {
  const d = Math.max(36, Math.hypot(b.x - a.x, b.y - a.y) * 0.42);
  return "M" + a.x.toFixed(1) + " " + a.y.toFixed(1) + " C " + (a.x + da[0] * d).toFixed(1) + " " + (a.y + da[1] * d).toFixed(1) + ", " +
    (b.x - db[0] * d).toFixed(1) + " " + (b.y - db[1] * d).toFixed(1) + ", " + b.x.toFixed(1) + " " + b.y.toFixed(1);
}
function bez(a, da, b, db, t) {
  const d = Math.max(36, Math.hypot(b.x - a.x, b.y - a.y) * 0.42);
  const p1 = { x: a.x + da[0] * d, y: a.y + da[1] * d }, p2 = { x: b.x - db[0] * d, y: b.y - db[1] * d }, u = 1 - t;
  return { x: u * u * u * a.x + 3 * u * u * t * p1.x + 3 * u * t * t * p2.x + t * t * t * b.x,
           y: u * u * u * a.y + 3 * u * u * t * p1.y + 3 * u * t * t * p2.y + t * t * t * b.y };
}

/**
 * 画一个单元的地图。
 * @returns {{svg: string, W: number, H: number, scale: number, scroll: boolean, dir: "x"|"y"|null}}
 *   scroll：关卡太多、缩到字看不清，在地图区域里滚着看（页面本身仍是一屏）；dir：窄屏左右滑 x，宽屏上下滚 y
 */
export function renderUnitMap({ core, ch, bookId, sel, boxW, boxH, sceneIndex, hasImg }) {
  const sc = scene(sceneIndex);
  const steps = buildSteps(ch);
  let L = bestLayout(steps, boxW, boxH);
  if (boxW / L.W > boxH / L.H) {           // 高度先顶满、宽度还有富余：把列拉宽
    const colW = Math.max(COL, Math.min(COL_MAX, (boxW * L.H / boxH - PADL - PADR) / L.k));
    L = layout(steps, L.k, colW); L.s = Math.min(boxW / L.W, boxH / L.H);
  }
  let dir = null;   // 一屏放不下时往哪个方向滚：x 左右滑（窄屏），y 上下滚（宽屏）
  if (L.s < MIN_SCALE) {
    if (boxW < NARROW || boxW < boxH) {
      // 窄屏（手机、竖着的右侧栏）：所有关卡排成一行，高度撑满地图框，左右滑着看
      L = layout(steps, steps.length, COL);
      L.s = Math.max(MIN_SCALE, Math.min(1, (boxH - FOOT) / L.H));
      dir = "x";
    } else {
      // 宽屏：按宽度排满，高度往下长，上下滚
      const kFit = Math.max(1, Math.min(steps.length, Math.floor((boxW / MIN_SCALE - PADL - PADR) / COL)));
      L = layout(steps, kFit, COL); L.s = Math.min(1, boxW / L.W);
      dir = "y";
    }
  }
  const { W, H, colW } = L, rnd = seeded(ch.id);
  const { state, unlocked, tally, P } = core;

  // 关卡位置与路口（路口带方向，用来画顺滑的弯路）
  const pos = {}, J = [], stepDir = [], stepX = [], rowOf = [];
  L.rows.forEach((row, r) => {
    const dir = r % 2 === 0 ? 1 : -1;
    row.forEach((step, j) => {
      const col = dir > 0 ? j : L.k - 1 - j;
      const x = PADL + col * colW + colW / 2;
      stepX.push(x); stepDir.push(dir); rowOf.push(r);
      step.forEach((s, q) => { pos[s.id] = { x, y: L.info[r].mid + (q - (step.length - 1) / 2) * FORK, row: r }; });
    });
  });
  const S = steps.length;
  J.push({ x: stepX[0] - colW * 0.55, y: L.info[0].mid, d: [1, 0] });
  for (let i = 1; i < S; i++) {
    if (rowOf[i] === rowOf[i - 1]) J.push({ x: (stepX[i - 1] + stepX[i]) / 2, y: L.info[rowOf[i]].mid, d: [stepDir[i], 0] });
    else {
      const side = stepDir[i - 1] > 0 ? PADL + L.k * colW + 34 : PADL - 34;
      const a = L.info[rowOf[i - 1]];
      J.push({ x: side, y: (a.top + a.h + L.info[rowOf[i]].top) / 2, d: [0, 1] });
    }
  }
  const lastDir = stepDir[S - 1];
  J.push({ x: stepX[S - 1] + lastDir * Math.max(colW * 0.55, 120), y: L.info[rowOf[S - 1]].mid, d: [lastDir, 0] });

  // 路段
  const segs = [];
  steps.forEach((step, i) => {
    step.forEach((s) => {
      const p = pos[s.id], nd = [stepDir[i], 0], lit = isDone(state(s.id));
      segs.push({ a: J[i], da: J[i].d, b: p, db: nd, lit });
      segs.push({ a: p, da: nd, b: J[i + 1], db: J[i + 1].d, lit });
    });
  });

  const out = [];
  out.push('<svg class="map" viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="' + esc(ch.name) + '">');
  if (!hasImg) {
    // 没有背景图时：用 SVG 画远山与近坡
    out.push('<rect x="-400" y="-400" width="' + (W + 800) + '" height="' + (H + 800) + '" fill="' + sc.bg + '"/>');
    out.push('<path d="M-400 ' + (H - 120) + " C " + W * 0.2 + " " + (H - 210) + ", " + W * 0.45 + " " + (H - 60) + ", " + W * 0.7 + " " + (H - 150) +
      " S " + (W + 200) + " " + (H - 140) + ", " + (W + 400) + " " + (H - 170) + " V " + (H + 400) + " H -400 Z" + '" fill="' + sc.hill[0] + '"/>');
    out.push('<path d="M-400 ' + (H - 50) + " C " + W * 0.25 + " " + (H - 110) + ", " + W * 0.55 + " " + (H - 10) + ", " + (W + 400) + " " + (H - 80) +
      " V " + (H + 400) + " H -400 Z" + '" fill="' + sc.hill[1] + '"/>');
    if (sc.sky) out.push(use(sc.sky, W - 110, 12, 64, 64, ' opacity=".9"'));

    // 装饰：避开关卡、名字牌、道路和标题
    const keep = [];
    Object.keys(pos).forEach((id) => keep.push({ x: pos[id].x, y: pos[id].y + 30, rx: 100, ry: 92 }));
    segs.forEach((sg) => { for (let t = 0; t <= 1; t += 0.125) { const q = bez(sg.a, sg.da, sg.b, sg.db, t); keep.push({ x: q.x, y: q.y, rx: 44, ry: 40 }); } });
    keep.push({ x: J[S].x + lastDir * 40, y: J[S].y + 40, rx: 130, ry: 100 });
    keep.push({ x: J[0].x - 30, y: J[0].y, rx: 50, ry: 50 });
    let placed = 0;
    for (let tries = 0; tries < 900 && placed < 30; tries++) {
      const x = 20 + rnd() * (W - 40), y = 70 + rnd() * (H - 100);
      if (keep.some((k) => { const dx = (x - k.x) / k.rx, dy = (y - k.y) / k.ry; return dx * dx + dy * dy < 1; })) continue;
      const id = sc.deco[Math.floor(rnd() * sc.deco.length)], sz = 34 + rnd() * 26;
      out.push(use(id, x - sz / 2, y - sz / 2, sz, sz));
      keep.push({ x, y, rx: sz * 0.8, ry: sz * 0.8 });
      placed++;
    }
  }

  // 道路
  segs.forEach((sg) => out.push('<path d="' + curve(sg.a, sg.da, sg.b, sg.db) + '" fill="none" stroke="#d6bd8a" stroke-width="32" stroke-linecap="round"/>'));
  segs.forEach((sg) => out.push('<path d="' + curve(sg.a, sg.da, sg.b, sg.db) + '" fill="none" stroke="#f4e4c1" stroke-width="25" stroke-linecap="round"/>'));
  segs.forEach((sg) => {
    if (sg.lit) out.push('<path d="' + curve(sg.a, sg.da, sg.b, sg.db) + '" fill="none" stroke="#f2b33d" stroke-width="7" stroke-linecap="round" stroke-dasharray="1 13"/>');
  });

  // 起点小旗
  out.push(use("i-flag", J[0].x - 46, J[0].y - 56, 40, 56));
  out.push('<text x="' + (J[0].x - 26) + '" y="' + (J[0].y + 20) + '" font-size="14" font-weight="600" text-anchor="middle" fill="#7a4a1e">出发</text>');

  // 关卡
  steps.forEach((step, si) => {
    step.forEach((s) => {
      const p = pos[s.id], st = state(s.id), open = unlocked(ch, s.id);
      let fill, ring, icon, iconColor;
      if (st === "mastered") { fill = "#f2b33d"; ring = "#a86d06"; icon = "i-star"; iconColor = "#fff"; }
      else if (st === "default") { fill = "#f7d88c"; ring = "#c99a2e"; icon = "i-check"; iconColor = "#8a5a00"; }
      else if (isDoing(st)) { fill = "#6c5ce7"; ring = "#3d32a8"; icon = s.kind === "skill" ? "i-ruler" : "i-bulb"; iconColor = "#fff"; }
      else if (open) { fill = "#fff"; ring = "#6c5ce7"; icon = s.kind === "skill" ? "i-ruler" : "i-bulb"; iconColor = "#6c5ce7"; }
      else { fill = "#cbc6bc"; ring = "#8d887e"; icon = "i-lock"; iconColor = "#fff"; }
      let g = '<g class="stage' + (sel === s.id ? " sel" : "") + '" tabindex="0" role="button" data-id="' + esc(s.id) + '" aria-label="' + esc(s.name) + '">';
      if (st === "none" && open) g += '<circle class="pulse" cx="' + p.x + '" cy="' + p.y + '" r="45" fill="none" stroke="#6c5ce7" stroke-width="3" stroke-dasharray="6 6"/>';
      g += '<ellipse cx="' + p.x + '" cy="' + (p.y + 33) + '" rx="30" ry="7" fill="#000" opacity=".13"/>';
      g += '<circle class="ring" cx="' + p.x + '" cy="' + p.y + '" r="34" fill="' + fill + '" stroke="' + ring + '" stroke-width="5"/>';
      g += '<g style="color:' + iconColor + '" fill="' + iconColor + '">' + use(icon, p.x - 17, p.y - 17, 34, 34) + "</g>";
      if (st === "default") g += '<rect x="' + (p.x + 16) + '" y="' + (p.y - 44) + '" width="38" height="19" rx="9.5" fill="#fff" stroke="#c99a2e"/>' +
        '<text x="' + (p.x + 35) + '" y="' + (p.y - 30) + '" font-size="11.5" text-anchor="middle" fill="#8a5a00">默认</text>';
      const n = starCount(st);
      for (let k = 0; k < 3; k++) g += '<g fill="' + (k < n ? "#f5a300" : "#d2ccc0") + '">' + use("i-star", p.x - 29 + k * 20, p.y + 38, 18, 18) + "</g>";
      const lines = splitName(s.name), bw = Math.max(...lines.map((l) => l.length)) * 15 + 22, by = p.y + 58;
      g += '<rect x="' + (p.x - bw / 2) + '" y="' + by + '" width="' + bw + '" height="' + (lines.length * 19 + 9) + '" rx="10" fill="#fff" opacity=".96"/>';
      lines.forEach((l, li) => {
        g += '<text x="' + p.x + '" y="' + (by + 19 + li * 19) + '" font-size="14.5" font-weight="600" text-anchor="middle" fill="#2b2a33">' + esc(l) + "</text>";
      });
      out.push(g + "</g>");
      if (s.id === P.current) {
        const ax = p.x - 66 * stepDir[si], ay = p.y - 30;
        out.push('<g class="bob">' + use("i-kid", ax - 24, ay - 24, 48, 48) +
          '<rect x="' + (ax - 28) + '" y="' + (ay - 50) + '" width="56" height="21" rx="10.5" fill="#3d32a8"/>' +
          '<text x="' + ax + '" y="' + (ay - 35) + '" font-size="12" fill="#fff" text-anchor="middle">我在这</text></g>');
      }
    });
  });

  // 终点：宝箱 / 奖杯，以及以后通往哪里
  const t = tally(ch.stages);
  const je = J[S], cx = je.x + lastDir * 34, allDone = t.total && t.done === t.total;
  out.push(use(allDone ? "i-cup" : "i-chest", cx - 34, je.y - 34, 68, 60));
  out.push('<text x="' + cx + '" y="' + (je.y + 46) + '" font-size="14" font-weight="600" text-anchor="middle" fill="#2b2a33">' + (allDone ? "本单元通关" : "通关宝箱") + "</text>");
  const far = (ch.next || []).filter((n) => n.id.indexOf(bookId) !== 0)[0];
  if (far) {
    let cname = far.name.replace(/^第.+?章\s*/, "");
    if (cname.length > 7) cname = cname.slice(0, 6) + "…";
    const sw = 132, sh = 62, sx = Math.max(12, Math.min(W - sw - 40, cx - sw / 2)), sy = je.y + 66;
    out.push('<g class="jump" data-jump-ch="' + esc(far.id) + '" data-jump-book="' + esc(far.book) + '" role="button" tabindex="0" style="cursor:pointer">' +
      "<title>点一下，看看以后要学的内容</title>" +
      '<rect x="' + (cx - 3) + '" y="' + (sy - 10) + '" width="6" height="14" fill="#7a4a1e"/>' +
      '<rect class="board" x="' + sx + '" y="' + sy + '" width="' + sw + '" height="' + sh + '" rx="10" fill="#a36b35"/>' +
      '<text x="' + (sx + 12) + '" y="' + (sy + 17) + '" font-size="11" fill="#ffe2bd">以后这条路通往</text>' +
      '<text x="' + (sx + 12) + '" y="' + (sy + 35) + '" font-size="13.5" font-weight="700" fill="#fff">' + esc(far.book) + "</text>" +
      '<text x="' + (sx + 12) + '" y="' + (sy + 52) + '" font-size="12.5" fill="#fff">' + esc(cname) + "</text>" +
      '<g class="go"><circle cx="' + (sx + sw + 14) + '" cy="' + (sy + sh / 2) + '" r="15" fill="#fff" stroke="#a36b35" stroke-width="3"/>' +
      '<path d="M' + (sx + sw + 9) + " " + (sy + sh / 2 - 6) + " l7 6 l-7 6" + '" fill="none" stroke="#a36b35" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g></g>');
  }
  out.push("</svg>");

  const scroll = dir === "x" ? W * L.s > boxW + 1 : H * L.s > boxH + 1 || L.s < MIN_SCALE;
  return { svg: out.join(""), W, H, scale: L.s, scroll, dir: scroll ? dir || "y" : null };
}

// 单元条上的小缩略图
export function sceneThumbSvg(i) {
  const sc = scene(i);
  return '<svg viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" fill="' + sc.bg + '"/>' +
    '<path d="M0 30c10-8 20-8 40-2v12H0z" fill="' + sc.hill[1] + '"/>' + use(sc.deco[0], 9, 6, 22, 26) + "</svg>";
}
