// 和外面打交道：host.js 提供的 window.XGHost（右侧面板通信、诊断日志），剪贴板，地图背景图能不能加载。
import { reactive } from "vue";

// fill_page 会把这个占位符换成小高老师头像（data URI）；整页只出现这一次
export const LOGO = "__XG_LOGO__";
// fill_page 填成这一版的版本号（例如 v1.3.2）。页面每次向技能取数据都带上，技能据此发现 WorkBuddy 还在用内存里的旧页面
export const PAGE_VERSION = "__XG_VERSION__";

export const host = () => window.XGHost || null;
export function log(msg) {
  const H = host();
  if (H && H.log) H.log(msg);
}

function copyFallback(text) {
  const ta = document.createElement("textarea");
  ta.value = text; ta.style.position = "absolute"; ta.style.left = "-9999px";
  document.body.appendChild(ta); ta.select();
  let ok = false;
  try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
  ta.remove();
  return ok;
}
// 先用系统剪贴板；没权限（比如直接打开本地文件）就退回老办法
export function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    return navigator.clipboard.writeText(text).then(() => true, () => copyFallback(text));
  }
  return Promise.resolve(copyFallback(text));
}

/**
 * 在右侧面板里：直接发到对话（发不出去就复制）；网页文件：复制。
 * 返回按钮上该换成的字和是否算成功。
 */
export async function sendOrCopy(inPanel, text, labels) {
  const H = host();
  if (inPanel && H) {
    log("点了「" + labels.what + "」：发到对话");
    try {
      await H.say(text);
      return { label: labels.sent, done: true };
    } catch (e) {
      log("没发出去：" + (e && e.message) + "，改成复制");
      const ok = await copyText(text);
      return { label: ok ? labels.failCopied : labels.failManual, done: false };
    }
  }
  const ok = await copyText(text);
  return { label: ok ? labels.copied : labels.copyFailed, done: ok };
}

// 地图背景图（tools/gen_backgrounds.sh 生成的彩色手绘插画）：网页文件里在 XG.bg，右侧面板里随页面给（window.XG_BG）。
// 先试着加载、拿到宽高比，加载得了才铺；加载不了就用页面里画的线稿
export const bgInfo = reactive({});   // src → { ok, ratio }
export function sceneImg(XG, i) {
  const list = (XG && XG.bg && XG.bg.length ? XG.bg : window.XG_BG) || [];
  return list.length ? list[i % list.length] || "" : "";
}
export function probeImg(src) {
  if (!src || src in bgInfo) return;
  bgInfo[src] = { ok: null, ratio: 16 / 9 };
  const im = new Image();
  im.onload = () => { bgInfo[src] = { ok: true, ratio: im.naturalWidth / im.naturalHeight || 16 / 9 }; };
  im.onerror = () => { bgInfo[src] = { ok: false, ratio: 16 / 9 }; };
  im.src = src;
}
