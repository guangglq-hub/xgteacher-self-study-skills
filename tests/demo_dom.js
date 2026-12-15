// 在 node 里跑画板页面的脚本，读出画板上显示的读数，用来核对数学和科学对不对。
// 只模拟页面用到的那一小部分 DOM，不画图、不排版。
// 用法：node demo_dom.js <页面.html>  从标准输入读 JSON：[{"set": {"V": 10}}, ...]，每步后输出一次读数。
"use strict";
const fs = require("fs");

const html = fs.readFileSync(process.argv[2], "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);

// 画板大小：默认 620 × 600；环境变量 DEMO_BOARD="宽,高" 可以模拟矮窗口
const [BW, BH] = (process.env.DEMO_BOARD || "620,600").split(",").map(Number);

class ClassList {
  constructor() { this.set = new Set(); }
  add(...c) { c.forEach(x => this.set.add(x)); }
  remove(...c) { c.forEach(x => this.set.delete(x)); }
  toggle(c, on) { if (on === undefined) on = !this.set.has(c); on ? this.set.add(c) : this.set.delete(c); return on; }
  contains(c) { return this.set.has(c); }
}

class Node_ {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.children = [];
    this.parentNode = null;
    this.attrs = {};
    this.style = { setProperty() {}, removeProperty() {} };
    this.classList = new ClassList();
    this.htmlFor = new ClassList();
    this._text = "";
    this.hidden = false;
    this.disabled = false;
  }
  // dataset 跟着 data-* 属性走（计数圆片靠 data-chip 认出点的是第几个）
  get dataset() {
    const out = {};
    for (const [k, v] of Object.entries(this.attrs)) if (k.startsWith("data-")) out[k.slice(5).replace(/-(\w)/g, (_, c) => c.toUpperCase())] = v;
    return out;
  }
  get id() { return this.attrs.id || ""; }
  set id(v) { this.attrs.id = String(v); }
  get className() { return [...this.classList.set].join(" "); }
  set className(v) { this.classList = new ClassList(); String(v).split(/\s+/).filter(Boolean).forEach(c => this.classList.add(c)); }
  get valueAsNumber() { return Number(this.value); }
  set valueAsNumber(v) { this.value = String(v); }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "class") this.className = v; }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  hasAttribute(k) { return k in this.attrs; }
  removeAttribute(k) { delete this.attrs[k]; }
  toggleAttribute(k, on) { if (on === undefined) on = !(k in this.attrs); on ? (this.attrs[k] = "") : delete this.attrs[k]; return on; }
  addEventListener() {}
  removeEventListener() {}
  append(...kids) {
    for (const k of kids) {
      const n = typeof k === "string" ? Object.assign(new Node_("#text"), { _text: k }) : k;
      if (n.parentNode) n.remove();
      n.parentNode = this;
      this.children.push(n);
    }
  }
  appendChild(n) { this.append(n); return n; }
  prepend(...kids) { const old = this.children; this.children = []; this.append(...kids); this.children.push(...old); }
  insertBefore(n, ref) { this.append(n); if (ref) { this.children.pop(); this.children.splice(Math.max(0, this.children.indexOf(ref)), 0, n); } return n; }
  replaceChildren(...kids) { this.children.forEach(c => { c.parentNode = null; }); this.children = []; this.append(...kids); }
  remove() { if (this.parentNode) { const p = this.parentNode; p.children = p.children.filter(c => c !== this); this.parentNode = null; } }
  contains(n) { for (let x = n; x; x = x.parentNode) if (x === this) return true; return false; }
  closest(sel) { for (let x = this; x && x.test; x = x.parentNode) if (x.test(sel)) return x; return null; }
  matches() { return false; }
  focus() { doc.activeElement = this; }
  blur() {}
  scrollIntoView() {}
  setPointerCapture() {}
  releasePointerCapture() {}
  dispatchEvent() { return true; }
  getBoundingClientRect() { return { left: 0, top: 0, right: BW, bottom: BH, width: BW, height: BH, x: 0, y: 0 }; }
  get clientWidth() { return BW; }
  get clientHeight() { return BH; }
  get textContent() { return this.tagName === "#TEXT" ? this._text : this._text + this.children.map(c => c.textContent).join(""); }
  set textContent(v) { this.replaceChildren(); this._text = v == null ? "" : String(v); }
  set innerHTML(v) { this.replaceChildren(); this._text = String(v).replace(/<[^>]*>/g, ""); }
  get innerHTML() { return this.textContent; }
  walk(f) { for (const c of this.children) { if (f(c)) return c; const r = c.walk(f); if (r) return r; } return null; }
  all(f, out = []) { for (const c of this.children) { if (f(c)) out.push(c); c.all(f, out); } return out; }
  test(sel) {
    if (sel.startsWith("#")) return this.id === sel.slice(1);
    if (sel.startsWith(".")) return this.classList.contains(sel.slice(1));
    const a = sel.match(/^\[([\w-]+)(?:="([^"]*)")?\]$/);
    if (a) return a[1] in this.attrs && (a[2] === undefined || this.attrs[a[1]] === a[2]);
    return this.tagName === sel.toUpperCase();
  }
  querySelector(sel) { return this.walk(n => n.test(sel)); }
  querySelectorAll(sel) { return this.all(n => n.test(sel)); }
}

// 页面上写死的元素
const doc = new Node_("#document");
const body = new Node_("body");
doc.append(body);
for (const id of ["title", "board", "plot", "controls", "dots", "note", "result", "value", "reset", "reveal", "zoomIn", "zoomOut", "zoomFit"]) {
  const tag = id === "board" ? "svg" : id === "plot" ? "g" : id === "value" ? "output" : "div";
  const n = new Node_(tag);
  n.id = id;
  (id === "plot" ? doc.walk(x => x.id === "board") : body).append(n);
}
const sheet = new Node_("div");
sheet.className = "sheet";
body.append(sheet);
Object.assign(doc, {
  body,
  activeElement: body,
  title: "",
  getElementById: id => doc.walk(n => n.id === id),
  createElement: tag => new Node_(tag),
  createElementNS: (_ns, tag) => new Node_(tag),
  createTextNode: t => Object.assign(new Node_("#text"), { _text: t }),
  elementFromPoint: () => null,
});

// 计时器排队，由 flush() 统一跑完；动画帧不跑（画板动画只是过渡）
let timers = [];
const snapshots = [];
const host = { postMessage: msg => { if (msg && msg.state) snapshots.push(msg.state); } };
const win = {
  document: doc,
  parent: host,
  addEventListener() {},
  removeEventListener() {},
  matchMedia: () => ({ matches: false, addEventListener() {}, addListener() {} }),
  devicePixelRatio: 1,
  innerWidth: 620,
  innerHeight: 760,
  ResizeObserver: class { observe() {} disconnect() {} unobserve() {} },
};
win.window = win;
const g = globalThis;
Object.assign(g, {
  window: win,
  document: doc,
  ResizeObserver: win.ResizeObserver,
  matchMedia: win.matchMedia,
  requestAnimationFrame: () => 0,
  cancelAnimationFrame: () => {},
  setTimeout: (f) => { timers.push(f); return timers.length; },
  clearTimeout: () => {},
  getComputedStyle: () => ({ getPropertyValue: () => "" }),
});
g.performance = g.performance || { now: () => Date.now() };

function flush() {
  for (let i = 0; i < 50 && timers.length; i++) { const t = timers; timers = []; t.forEach(f => { try { f(); } catch (e) { /* 过渡动画之类 */ } }); }
}
function reading() {
  flush();
  const last = snapshots[snapshots.length - 1] || {};
  return {
    value: doc.getElementById("value").textContent,
    note: doc.getElementById("note").textContent,
    text: last.text || "",
    values: last.values || {},
    // 画板上写的字：[x, y, 字]，用来核对竖式每一位写了什么
    texts: doc.getElementById("plot").all(n => n.tagName === "TEXT").map(n => [Math.round(+n.attrs.x), Math.round(+n.attrs.y), n.textContent]),
    // 画板上的线段：[x1, y1, x2, y2, 颜色]，用来核对箭头方向
    lines: doc.getElementById("plot").all(n => n.tagName === "LINE").map(n => [+n.attrs.x1, +n.attrs.y1, +n.attrs.x2, +n.attrs.y2, n.attrs.stroke]),
  };
}

// 先放 XG_DEMO，再跑页面主脚本
for (const s of scripts) {
  if (/window\.XG_DEMO\s*=/.test(s)) { (0, eval)(s.replace(/window\.XG_DEMO\s*=/, "globalThis.window.XG_DEMO =")); }
}
const main = scripts.reduce((a, b) => (b.length > a.length ? b : a), "");
(0, eval)(main);

// 点画板上的一个东西：{"click": {"tag": "circle", "attr": {"fill": "#ffd447"}, "nth": 0}}，点它的中心
function click(sel) {
  const plot = doc.getElementById("plot");
  const found = plot.all(n => n.tagName === sel.tag.toUpperCase() && Object.entries(sel.attr || {}).every(([k, v]) => n.attrs[k] === String(v)));
  const el = found[sel.nth || 0];
  if (!el) throw new Error("画板上没有 " + JSON.stringify(sel));
  const a = el.attrs;
  const x = "cx" in a ? +a.cx : +a.x + (+a.width || 0) / 2, y = "cy" in a ? +a.cy : +a.y + (+a.height || 0) / 2;
  const board = doc.getElementById("board");
  const e = { isPrimary: true, button: 0, pointerId: 1, clientX: x, clientY: y, target: el, preventDefault() {}, stopPropagation() {} };
  board.onpointerdown(e);
  if (board.onpointerup) board.onpointerup(e);
}

// 拖图上的黄点：{"drag": {"knob": "px", "to": [x, y]}}，从黄点按下，移到 (x, y) 松手
function drag(sel) {
  const el = doc.getElementById("plot").walk(n => n.attrs["data-knob"] === sel.knob);
  if (!el) throw new Error("画板上没有黄点 " + sel.knob);
  const board = doc.getElementById("board");
  const ev = (x, y) => ({ isPrimary: true, button: 0, pointerId: 1, clientX: x, clientY: y, target: el, preventDefault() {}, stopPropagation() {} });
  board.onpointerdown(ev(+el.attrs.cx, +el.attrs.cy));
  board.onpointermove(ev(...sel.to));
  if (board.onpointerup) board.onpointerup(ev(...sel.to));
}

const steps = JSON.parse(fs.readFileSync(0, "utf8") || "[]");
const out = [reading()];
for (const step of steps) {
  if (step.click) click(step.click);
  if (step.drag) drag(step.drag);
  for (const [k, v] of Object.entries(step.set || {})) {
    const input = doc.getElementById("range-" + k);
    if (!input) throw new Error("没有滑块 " + k);
    input.valueAsNumber = v;
    input.oninput();
  }
  out.push(reading());
}
process.stdout.write(JSON.stringify(out));
