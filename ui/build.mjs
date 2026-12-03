// 构建页面并放进技能包：npm run build（tools/package.py 打包前会自动跑）
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { Script } from "node:vm";
import { build } from "vite";

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const PAGES = [{ name: "desk", out: "../xgteacher-self-study-skills/assets/map/map.html" }];

for (const page of PAGES) {
  await build({ configFile: here("./vite.config.js"), logLevel: "warn" });
  const built = here(`./dist/${page.name}/index.html`);
  let html = readFileSync(built, "utf8");
  // vite-plugin-singlefile 把打包好的 JS 放在 <head>；挪到 </body> 前面（在 host.js、数据脚本之后），头部只留样式
  const m = html.match(/[ \t]*<script type="module"[^>]*>[\s\S]*?<\/script>\n?/);
  if (!m) throw new Error(`${page.name}: 找不到打包好的脚本`);
  html = html.replace(m[0], () => "").replace("</body>", () => m[0].trim() + "\n</body>");   // 函数形式：JS 里的 $& 不被当成替换符
  // 运行时要填的占位符，构建后必须还在；品牌文字必须是原样的中文（fill_page 会检查）
  for (const mark of ["__XG_LOGO__", "__XG_VERSION__", "/*__XG_HOST__*/", "/*__XG_BOOT__*/", "小高老师", "AI 自学 skill"]) {
    if (!html.includes(mark)) throw new Error(`${page.name}: 构建结果里找不到「${mark}」`);
  }
  // 挪完再解析一遍（只解析不运行），确认脚本没被弄坏
  for (const [, code] of html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)) new Script(code.replace(/\/\*__XG_\w+__\*\//g, ""));
  writeFileSync(here(page.out), html);
  console.log(`${page.name} → ${page.out}  ${(html.length / 1024).toFixed(0)} KB`);
}
