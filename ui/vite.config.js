import { fileURLToPath } from "node:url";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";

// 学习台（闯关地图）：Vue 3 源码在 desk/，打成一个自包含的 HTML（JS、CSS 全部内联），
// 由 build.mjs 复制成技能包里的 assets/map/map.html。占位符（__XG_LOGO__ 等）原样留着，运行时由 xglib.fill_page 填。
export default defineConfig({
  root: fileURLToPath(new URL("./desk", import.meta.url)),
  base: "./",
  plugins: [vue(), viteSingleFile({ removeViteModuleLoader: true })],
  esbuild: { charset: "utf8" },
  build: {
    outDir: fileURLToPath(new URL("./dist/desk", import.meta.url)),
    emptyOutDir: true,
    target: "es2020",
    reportCompressedSize: false,
  },
});
