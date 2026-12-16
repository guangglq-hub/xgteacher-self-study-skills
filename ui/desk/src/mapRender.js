// 单元地图：一条从左到右的路。按先修关系分层排关卡，算出路口和弯路，画成一张 SVG（字符串，页面里 v-html 放进去）。
import { isDone, isDoing, starCount } from "./core.js";

// 官网配色：深蓝 #071a3a、米白纸 #f5f2e9、黄 #ffd447；场景是手绘线稿（深蓝细线 + 少量黄色），每章轮换一套
export const C = { navy: "#071a3a", navySoft: "#102a57", paper: "#f5f2e9", paperDeep: "#e9e5da", white: "#fffdf7",
                   yellow: "#ffd447", muted: "#617088", line: "#bdc5ce" };
export const SCENES = [
  { name: "树林", deco: ["l-pine", "l-tree", "l-grass", "l-pine", "l-bird"], sky: "l-sun" },
  { name: "远山", deco: ["l-mountain", "l-cloud", "l-pine", "l-mountain", "l-bird"] },
  { name: "海边", deco: ["l-wave", "l-boat", "l-bird", "l-wave"], sky: "l-sun" },
  { name: "田野", deco: ["l-windmill", "l-wheat", "l-fence", "l-wheat"] },
  { name: "沙漠", deco: ["l-cactus", "l-dune", "l-cactus", "l-dune"], sky: "l-sun" },
  { name: "城市", deco: ["l-building", "l-bridge", "l-tree", "l-cloud"] },
  { name: "花园", deco: ["l-flower", "l-leaf", "l-butterfly", "l-flower", "l-grass"] },
  { name: "星空", deco: ["l-star", "l-stars", "l-planet", "l-star"], sky: "l-moon" },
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
export const MIN_SCALE = 0.62;   // 再小字就看不清：地图框太矮时就按这个比例画，上下也能滚
const MAX_SCALE = 1.25;          // 关卡少、地图框高时最多放大这么多，免得关卡大得夸张
export const FOOT = 48;                 // 底下留给图例和「小高老师」角标的高度，别盖住关卡名字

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
 * @returns {{svg: string, W: number, H: number, scale: number, scroll: boolean}}
 *   一行排开；scroll：比地图框宽（或框太矮），在地图区域里左右滑着看（页面本身仍是一屏）
 */
export function renderUnitMap({ core, ch, bookId, sel, boxW, boxH, sceneIndex, bg, waiting, waitPhase, grow, guide }) {
  const sc = scene(sceneIndex);
  const steps = buildSteps(ch);
  // 不管屏幕多大：所有关卡从左到右排成一行（不拐弯）。高度撑满地图框，宽了就左右滑；
  // 屏幕宽、关卡少时把列拉开铺满宽度。
  const S0 = steps.length;
  let L = layout(steps, S0, COL);
  L.s = Math.max(MIN_SCALE, Math.min(MAX_SCALE, (boxH - FOOT) / L.H));
  if (L.W * L.s < boxW) {
    const colW = Math.min(COL_MAX, (boxW / L.s - PADL - PADR) / S0);
    if (colW > COL) { L = layout(steps, S0, colW); L.s = Math.max(MIN_SCALE, Math.min(MAX_SCALE, (boxH - FOOT) / L.H)); }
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
      segs.push({ a: J[i], da: J[i].d, b: p, db: nd, lit, id: s.id, part: "in" });
      segs.push({ a: p, da: nd, b: J[i + 1], db: J[i + 1].d, lit, id: s.id, part: "out" });
    });
  });

  const out = [];
  out.push('<svg class="map" viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="' + esc(ch.name) + '">');
  // 手绘感：线条轻轻抖一下（只用在背景线稿和路上，关卡本身保持清楚）
  out.push('<defs><filter id="sketch" x="-2%" y="-2%" width="104%" height="104%"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="' +
    (sceneIndex + 3) + '"/><feDisplacementMap in="SourceGraphic" scale="2.6" xChannelSelector="R" yChannelSelector="G"/></filter>' +
    '<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="' + C.navy + '" stroke-opacity=".055"/></pattern></defs>');
  out.push('<rect x="-400" y="-400" width="' + (W + 800) + '" height="' + (H + 800) + '" fill="' + C.paper + '"/>');
  if (bg && bg.src) {
    // 彩色手绘背景图：按地图高度铺满，左右一张正一张镜像地接下去（接缝两边对称，看不出来）
    const tw = H * (bg.ratio || 16 / 9);
    out.push('<defs><image id="bgtile" href="' + bg.src + '" width="' + tw.toFixed(1) + '" height="' + H + '" preserveAspectRatio="none"/></defs><g class="bgimg">');
    for (let x = 0, k = 0; x < W; x += tw, k++) {
      out.push(k % 2 ? '<use href="#bgtile" transform="translate(' + (x + tw).toFixed(1) + ' 0) scale(-1 1)"/>' : '<use href="#bgtile" x="' + x.toFixed(1) + '"/>');
    }
    out.push("</g>");
  } else {
    out.push('<rect x="-400" y="-400" width="' + (W + 800) + '" height="' + (H + 800) + '" fill="url(#grid)"/>');
  }

  // 背景线稿（没有背景图时）：远处一道起伏的地平线 + 避开关卡、名字牌和路的小景物
  const deco = ['<g class="scene" filter="url(#sketch)" fill="none" stroke="' + C.navy + '" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" color="' + C.navy + '">'];
  deco.push('<path d="M-20 ' + (H - 40) + " C " + W * 0.18 + " " + (H - 96) + ", " + W * 0.36 + " " + (H - 18) + ", " + W * 0.55 + " " + (H - 70) +
    " S " + W * 0.85 + " " + (H - 30) + ", " + (W + 20) + " " + (H - 76) + '" stroke-opacity=".22"/>');
  if (sc.sky) deco.push(use(sc.sky, W - 104, 10, 56, 56, ' stroke-opacity=".7"'));
  const keep = [];
  Object.keys(pos).forEach((id) => keep.push({ x: pos[id].x, y: pos[id].y + 30, rx: 96, ry: 90 }));
  segs.forEach((sg) => { for (let t = 0; t <= 1; t += 0.125) { const q = bez(sg.a, sg.da, sg.b, sg.db, t); keep.push({ x: q.x, y: q.y, rx: 40, ry: 36 }); } });
  keep.push({ x: J[S].x + lastDir * 40, y: J[S].y + 40, rx: 130, ry: 100 });
  keep.push({ x: J[0].x - 30, y: J[0].y, rx: 50, ry: 50 });
  keep.push({ x: W - 76, y: 38, rx: 50, ry: 40 });
  let placed = 0;
  const want = Math.min(40, Math.round(W * H / 26000));
  for (let tries = 0; tries < 1200 && placed < want; tries++) {
    const x = 20 + rnd() * (W - 40), y = 40 + rnd() * (H - 70);
    if (keep.some((k) => { const dx = (x - k.x) / k.rx, dy = (y - k.y) / k.ry; return dx * dx + dy * dy < 1; })) continue;
    const id = sc.deco[Math.floor(rnd() * sc.deco.length)], sz = 30 + rnd() * 22;
    deco.push(use(id, x - sz / 2, y - sz / 2, sz, sz, ' stroke-opacity="' + (0.28 + rnd() * 0.14).toFixed(2) + '"'));
    keep.push({ x, y, rx: sz * 0.85, ry: sz * 0.85 });
    placed++;
  }
  if (!(bg && bg.src)) out.push(deco.join("") + "</g>");

  // 路：米白路面 + 深蓝细边；走过的路段铺成黄色。刚点亮的那一关（grow）：黄色从路口往关卡、再往下一个路口慢慢铺过去
  out.push('<g filter="url(#sketch)">');
  segs.forEach((sg) => out.push('<path d="' + curve(sg.a, sg.da, sg.b, sg.db) + '" fill="none" stroke="' + C.navy + '" stroke-width="23" stroke-linecap="round" stroke-opacity="' + (bg && bg.src ? ".5" : ".8") + '"/>'));
  segs.forEach((sg) => out.push('<path d="' + curve(sg.a, sg.da, sg.b, sg.db) + '" fill="none" stroke="' + C.white + '" stroke-width="20" stroke-linecap="round"/>'));
  segs.forEach((sg) => {
    if (!sg.lit) return;
    const growing = grow && grow.has(sg.id);
    out.push('<path d="' + curve(sg.a, sg.da, sg.b, sg.db) + '" fill="none" stroke="' + C.yellow + '" stroke-width="20" stroke-linecap="round"' +
      (growing ? ' pathLength="1" class="road-grow ' + (sg.part === "out" ? "g-out" : "g-in") + '"' : "") + "/>");
  });
  out.push("</g>");

  // 引导（xg_focus）：从「出发」沿路一段一段画一条深蓝的线到那一关，经过的关卡依次亮一下
  let guideMs = 0, guideStep = -1, guidePath = null, guidePer = 0;
  const guideId = guide && guide.id && pos[guide.id] ? guide.id : null;
  if (guideId) {
    guideStep = steps.findIndex((st) => st.some((x) => x.id === guideId));
    const path = [];
    for (let i = 0; i < guideStep; i++) {
      const pick = steps[i].find((x) => isDone(state(x.id))) || steps[i][0];   // 岔路：走已经走过的那条，没有就走第一条
      path.push(...segs.filter((sg) => sg.id === pick.id));
    }
    path.push(segs.find((sg) => sg.id === guideId && sg.part === "in"));
    const per = guide.calm ? 0 : Math.min(0.3, 2.4 / path.length);
    guidePath = path; guidePer = per;
    guideMs = Math.round((path.length * per + 0.25) * 1000);
    out.push('<g class="guide-line">');
    path.forEach((sg, k) => out.push('<path d="' + curve(sg.a, sg.da, sg.b, sg.db) + '" fill="none" stroke="' + C.navy + '" stroke-width="5" stroke-linecap="round"' +
      (guide.calm ? "" : ' pathLength="1" class="guide-road" style="animation-delay:' + (k * per).toFixed(2) + "s;animation-duration:" + (per * 1.15).toFixed(2) + 's"') + "/>"));
    out.push("</g>");
  }

  // 起点小旗
  out.push(use("i-flag", J[0].x - 46, J[0].y - 56, 40, 56));
  out.push('<text class="mono" x="' + (J[0].x - 26) + '" y="' + (J[0].y + 22) + '" font-size="12" font-weight="700" letter-spacing="1" text-anchor="middle" fill="' + C.navy + '">出发</text>');

  // 关卡：圆形标记，完成 = 黄底星，默认会 = 浅黄底勾，正在学 = 深蓝底，可以挑战 = 白底深蓝圈，没解锁 = 灰
  steps.forEach((step, si) => {
    step.forEach((s) => {
      const p = pos[s.id], st = state(s.id), open = unlocked(ch, s.id);
      const kindIcon = s.kind === "skill" ? "i-ruler" : "i-bulb";
      let fill, ring, icon, iconColor;
      if (st === "mastered") { fill = C.yellow; ring = C.navy; icon = "i-star"; iconColor = C.navy; }
      else if (st === "default") { fill = "#fff1b8"; ring = C.navy; icon = "i-check"; iconColor = C.navy; }
      else if (isDoing(st)) { fill = C.navy; ring = C.navy; icon = kindIcon; iconColor = C.yellow; }
      else if (open) { fill = C.white; ring = C.navy; icon = kindIcon; iconColor = C.navy; }
      else { fill = C.paperDeep; ring = C.line; icon = "i-lock"; iconColor = "#8a94a3"; }
      const waitHere = waiting === s.id, phase = waitHere ? waitPhase || "grading" : "";
      // 引导经过的关卡：线走到它时亮一下；终点那关外面一圈黄光
      const passK = guidePath ? guidePath.findIndex((sg) => sg.id === s.id && sg.part === "in") : -1, animG = passK >= 0 && !guide.calm;
      let g = '<g class="stage' + (sel === s.id ? " sel" : "") + (animG && s.id !== guideId ? " guide-pass" : "") + (phase === "failed" ? " wait-failed" : "") + '"' +
        (animG ? ' style="--gd:' + ((passK + 1) * guidePer).toFixed(2) + 's"' : "") + ' tabindex="0" role="button" data-id="' + esc(s.id) + '" aria-label="' + esc(s.name) + '">';
      if (st === "none" && open && !waitHere) g += '<circle class="pulse" cx="' + p.x + '" cy="' + p.y + '" r="43" fill="none" stroke="' + C.navy + '" stroke-width="1.6" stroke-dasharray="4 5"/>';
      if (s.id === guideId) {
        // 引导的终点：外面一圈黄光（线走到了才出现，一直轻轻呼吸）
        g += '<circle class="guide-halo" style="animation-delay:' + (guideMs / 1000).toFixed(2) + 's" cx="' + p.x + '" cy="' + p.y + '" r="44" fill="none" stroke="' + C.yellow + '" stroke-width="9"/>';
      }
      if (phase === "grading") {
        // 批改中：一圈黄色弧线绕着转 + 外圈深蓝虚线反着慢转
        g += '<circle class="wait-spin" cx="' + p.x + '" cy="' + p.y + '" r="41" fill="none" stroke="' + C.yellow + '" stroke-width="6" stroke-linecap="round" stroke-dasharray="70 188"/>' +
             '<circle class="wait-spin2" cx="' + p.x + '" cy="' + p.y + '" r="48" fill="none" stroke="' + C.navy + '" stroke-width="1.4" stroke-dasharray="3 6"/>';
      }
      g += '<circle class="ring" cx="' + p.x + '" cy="' + p.y + '" r="32" fill="' + fill + '" stroke="' + ring + '" stroke-width="3"/>';
      g += '<g style="color:' + iconColor + '" fill="' + iconColor + '">' + use(icon, p.x - 15, p.y - 15, 30, 30) + "</g>";
      if (st === "default") g += '<rect x="' + (p.x + 16) + '" y="' + (p.y - 42) + '" width="36" height="17" fill="' + C.white + '" stroke="' + C.navy + '"/>' +
        '<text x="' + (p.x + 34) + '" y="' + (p.y - 29.5) + '" font-size="11" text-anchor="middle" fill="' + C.navy + '">默认</text>';
      const n = starCount(st);
      for (let k = 0; k < 3; k++) g += '<g class="st" data-k="' + k + '" fill="' + (k < n ? C.yellow : C.paperDeep) + '" stroke="' + (k < n ? C.navy : C.line) + '" stroke-width="1.4">' + use("i-star", p.x - 27 + k * 19, p.y + 37, 16, 16) + "</g>";
      const lines = splitName(s.name), bw = Math.max(...lines.map((l) => l.length)) * 14.5 + 20, by = p.y + 57;
      g += '<rect class="label" x="' + (p.x - bw / 2) + '" y="' + by + '" width="' + bw + '" height="' + (lines.length * 19 + 8) + '" fill="' + C.white + '" stroke="' + C.navy + '" stroke-opacity=".35"/>';
      lines.forEach((l, li) => {
        g += '<text x="' + p.x + '" y="' + (by + 18.5 + li * 19) + '" font-size="14" font-weight="600" text-anchor="middle" fill="' + C.navy + '">' + esc(l) + "</text>";
      });
      if (waitHere) {
        // 关卡右边的小牌子（上下方向挨着别的关卡和名字牌），小尖角指着这一关：
        // 批改中（三个点依次亮）/ 这次没过（砖红，提示听小高老师讲）/ 已批改（过了但这次不加星）
        const tx = p.x + 56, ty = p.y - 12;
        const tag = phase === "failed" ? { w: 76, bg: "#a53b32", fg: "#fffdf7", text: "这次没过" }
          : phase === "checked" ? { w: 78, bg: C.navy, fg: C.yellow, text: "已批改 ✓" }
          : { w: 86, bg: C.navy, fg: C.yellow, text: "批改中" };
        g += '<g class="wait-tag ' + phase + '"><rect x="' + tx + '" y="' + ty + '" width="' + tag.w + '" height="24" fill="' + tag.bg + '"/>' +
             '<path d="M' + tx + " " + (ty + 6) + "l-7 6l7 6z" + '" fill="' + tag.bg + '"/>' +
             '<text x="' + (phase === "grading" ? tx + 32 : tx + tag.w / 2) + '" y="' + (ty + 16.5) + '" font-size="12.5" font-weight="700" text-anchor="middle" fill="' + tag.fg + '">' + tag.text + "</text>" +
             (phase === "grading" ? [0, 1, 2].map((k) => '<circle class="wait-dot" style="animation-delay:' + k * 0.2 + 's" cx="' + (tx + 60 + k * 7) + '" cy="' + (ty + 12) + '" r="2.2" fill="' + C.yellow + '"/>').join("") : "") + "</g>";
      }
      out.push(g + "</g>");
      if (s.id === guideId && !waitHere) {
        // 「从这里开始」：黄底深蓝字的大牌子，线走到了弹出来（这时不显示「我在这」）
        const ax = p.x - 74 * stepDir[si], ay = p.y - 44;
        out.push('<g class="guide-tag" style="animation-delay:' + (guideMs / 1000).toFixed(2) + 's"><g class="bob">' +
          '<rect x="' + (ax - 46) + '" y="' + (ay - 15) + '" width="92" height="28" fill="' + C.yellow + '" stroke="' + C.navy + '" stroke-width="2"/>' +
          '<path d="M' + (ax - 7) + " " + (ay + 13) + "h14l-7 9z" + '" fill="' + C.navy + '"/>' +
          '<text x="' + ax + '" y="' + (ay + 4) + '" font-size="13" font-weight="800" fill="' + C.navy + '" text-anchor="middle">从这里开始</text></g></g>');
      } else if (s.id === P.current && (!P.currentChapter || ch.id === P.currentChapter) && !waitHere) {
        // 「我在这」：深蓝小牌子 + 黄色尖角，指着正在学的那关
        const ax = p.x - 62 * stepDir[si], ay = p.y - 40;
        out.push('<g class="bob"><rect x="' + (ax - 30) + '" y="' + (ay - 14) + '" width="60" height="24" fill="' + C.navy + '"/>' +
          '<path d="M' + (ax - 6) + " " + (ay + 10) + "h12l-6 8z" + '" fill="' + C.navy + '"/>' +
          '<rect x="' + (ax - 30) + '" y="' + (ay - 14) + '" width="4" height="24" fill="' + C.yellow + '"/>' +
          '<text x="' + (ax + 2) + '" y="' + (ay + 3) + '" font-size="12" font-weight="700" fill="' + C.yellow + '" text-anchor="middle">我在这</text></g>');
      }
    });
  });

  // 终点：宝箱 / 奖杯，以及以后通往哪里
  // 终点也是「单元小结」这一站：点开有单元复习、一道难题（全部点亮后解锁）。
  const t = tally(ch.stages);
  const je = J[S], cx = je.x + lastDir * 34, allDone = t.total && t.done === t.total;
  const um = (core.unitMarks && core.unitMarks(ch.id)) || {};
  const unitLabel = "单元小结 · 单元复习" + (um.reviewed ? "（已复习）" : "") + "、一道难题" + (um.explored ? "（已得难题徽章）" : "");
  let ug = '<g class="stage unit-end' + (sel === "@unit" ? " sel" : "") + '" tabindex="0" role="button" data-id="@unit" aria-label="' + unitLabel + '">' +
    "<title>" + unitLabel + "</title>" +
    '<rect x="' + (cx - 44) + '" y="' + (je.y - 40) + '" width="88" height="96" fill="transparent"/>';
  if (allDone) ug += '<circle class="unit-glow" cx="' + cx + '" cy="' + (je.y - 4) + '" r="40" fill="none" stroke="' + C.yellow + '" stroke-width="6"/>';
  ug += use(allDone ? "i-cup" : "i-chest", cx - 32, je.y - 32, 64, 56);
  const lbl = "单元小结", lw = 74;
  ug += '<rect class="label" x="' + (cx - lw / 2) + '" y="' + (je.y + 30) + '" width="' + lw + '" height="24" fill="' + (allDone ? C.yellow : C.white) + '" stroke="' + C.navy + '" stroke-opacity=".6"/>' +
    '<text x="' + cx + '" y="' + (je.y + 47) + '" font-size="13" font-weight="700" text-anchor="middle" fill="' + C.navy + '">' + lbl + "</text>";
  // 小牌：复习过（勾）、难题徽章
  let bx = cx + 30;
  if (um.reviewed) { ug += '<g class="unit-mark"><circle cx="' + bx + '" cy="' + (je.y - 30) + '" r="11" fill="' + C.white + '" stroke="' + C.navy + '" stroke-width="2"/>' + '<g style="color:' + C.navy + '">' + use("i-check", bx - 8, je.y - 38, 16, 16) + "</g></g>"; bx += 24; }
  if (um.explored) ug += '<g class="unit-mark"><circle cx="' + bx + '" cy="' + (je.y - 30) + '" r="12" fill="' + C.yellow + '" stroke="' + C.navy + '" stroke-width="2"/>' + '<g fill="' + C.navy + '">' + use("i-star", bx - 8, je.y - 38, 16, 16) + "</g></g>";
  out.push(ug + "</g>");
  const far = (ch.next || []).filter((n) => n.id.indexOf(bookId) !== 0)[0];
  if (far) {
    let cname = far.name.replace(/^第.+?章\s*/, "");
    if (cname.length > 7) cname = cname.slice(0, 6) + "…";
    const sw = 132, sh = 62, sx = Math.max(12, Math.min(W - sw - 40, cx - sw / 2)), sy = je.y + 62;
    out.push('<g class="jump" data-jump-ch="' + esc(far.id) + '" data-jump-book="' + esc(far.book) + '" role="button" tabindex="0" style="cursor:pointer">' +
      "<title>点一下，看看以后要学的内容</title>" +
      '<rect x="' + (cx - 1) + '" y="' + (sy - 10) + '" width="2" height="10" fill="' + C.navy + '"/>' +
      '<rect class="board" x="' + sx + '" y="' + sy + '" width="' + sw + '" height="' + sh + '" fill="' + C.navy + '"/>' +
      '<text x="' + (sx + 12) + '" y="' + (sy + 18) + '" font-size="10.5" letter-spacing="1" fill="' + C.yellow + '">以后这条路通往</text>' +
      '<text x="' + (sx + 12) + '" y="' + (sy + 36) + '" font-size="13.5" font-weight="700" fill="' + C.white + '">' + esc(far.book) + "</text>" +
      '<text x="' + (sx + 12) + '" y="' + (sy + 53) + '" font-size="12.5" fill="' + C.white + '">' + esc(cname) + "</text>" +
      '<g class="go"><path d="M' + (sx + sw + 8) + " " + (sy + sh / 2 - 7) + " l8 7 l-8 7" + '" fill="none" stroke="' + C.navy + '" stroke-width="2.4"/></g></g>');
  }
  out.push("</svg>");

  const scroll = W * L.s > boxW + 1 || H * L.s > boxH - FOOT + 1;
  return { svg: out.join(""), W, H, scale: L.s, scroll, guideMs };
}

// 章节卡片上的小图：有背景图用背景图（CSS 里裁出下边一角），没有就用这一章场景的线稿
export function sceneThumbSvg(i) {
  const sc = scene(i);
  return '<svg viewBox="0 0 40 40" aria-hidden="true"><g fill="none" stroke="' + C.navy + '" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" color="' + C.navy + '">' +
    use(sc.deco[0], 4, 4, 32, 32) + "</g></svg>";
}
