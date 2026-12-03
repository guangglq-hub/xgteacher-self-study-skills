#!/bin/zsh
# 学习台地图背景：用 ChatGPT 自带的 Codex 生图，画 8 张彩色手绘插画（和官网 edu.xgteacher.cn 一个调子）。
#   原图 PNG → ui/art/bg/scene-XX.png（不进仓库）
#   压缩后的 JPG → xgteacher-self-study-skills/assets/map/bg/scene-XX.jpg（打进技能包）
# 用法：tools/gen_backgrounds.sh 01 03     （不给参数就画 8 张里还没有的）
#       FORCE=1 tools/gen_backgrounds.sh 02 （重画）
set -u
CODEX=/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex
ROOT=${0:A:h:h}
ART=$ROOT/ui/art
OUT=$ROOT/xgteacher-self-study-skills/assets/map/bg
mkdir -p $ART/bg $ART/logs $OUT

# 场景顺序和 ui/desk/src/mapRender.js 的 SCENES 一致
typeset -A THEME
THEME[01]="a quiet woodland: pine trees and round deciduous trees, ferns, a few birds, a small stream"
THEME[02]="distant mountains: layered mountain ridges with a little snow, drifting clouds, a few pines on the slopes"
THEME[03]="a seaside: gentle waves, a small sailboat, a lighthouse, seagulls, a few rocks and shells on the shore"
THEME[04]="countryside fields: a windmill, wheat fields, a wooden fence, haystacks, rolling farmland"
THEME[05]="a desert: soft dunes, a few cacti, sandstone rocks, a low warm sun"
THEME[06]="a small town: low buildings and rooftops, an arched bridge over a canal, street trees"
THEME[07]="a garden: flower beds, climbing plants, leaves, butterflies, a small greenhouse"
THEME[08]="a starry evening: a crescent moon, small planets and constellations in the upper sky, a hilltop with a telescope and a tent"

gen() {
  local n=$1 png=$ART/bg/scene-$1.png
  if [[ -f $png && -z ${FORCE:-} ]]; then echo "skip $n (exists)"; else
    rm -f $png
    "$CODEX" exec --skip-git-repo-check -s workspace-write -C "$ART" "Use your built-in image generation tool to create ONE image, then copy the generated PNG to ./bg/scene-$n.png (create nothing else, do not write code).
Image spec: wide landscape 16:9 background for a learning-progress map in a calm, premium education product. Theme: ${THEME[$n]}.
Style: colored hand-drawn illustration, like a refined picture book or editorial illustration: confident ink linework in deep navy blue (#071a3a), filled with soft watercolor and colored-pencil washes. Muted, harmonious palette: sage green, dusty teal, terracotta, ochre, warm grey, with small accents of warm yellow (#ffd447). Paper texture on a warm off-white paper background (#f5f2e9). Sophisticated and gentle, NOT cartoonish, no glossy shading, no gradients in the sky, no neon or saturated candy colors.
Composition: scenery only along the TOP band (about the upper 22%) and the BOTTOM band (about the lower 22%) of the image; the whole middle horizontal band (about 56% of the height, full width) must stay almost empty warm off-white paper with at most a very faint texture, because a road and level markers will be drawn across it. Both the left and right edges should look similar so the image can be repeated side by side.
Strictly no roads, no paths, no text, no letters, no numbers, no people or characters, no UI elements, no frames or borders." > $ART/logs/scene-$n.log 2>&1
  fi
  if [[ -f $png ]]; then
    # 压成 1400 宽、质量 62 的 JPG（每张 150KB 左右），打进技能包
    sips -s format jpeg -s formatOptions 62 --resampleWidth 1400 $png --out $OUT/scene-$n.jpg >/dev/null && echo "ok $n $(du -h $OUT/scene-$n.jpg | cut -f1)"
  else
    echo "FAIL $n（看 $ART/logs/scene-$n.log）"
  fi
}

if (( $# )); then nums=("$@"); else nums=(01 02 03 04 05 06 07 08); fi
for n in $nums; do
  gen $n &
  while (( $(jobs -r | wc -l) >= 3 )); do sleep 2; done   # 一次最多 3 张
done
wait
