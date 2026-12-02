#!/bin/zsh
# 用 Codex 的生图能力生成各单元地图背景，输出到 bg/scene-XX.png
# 用法: ./gen_backgrounds.sh 01 02 03 ...   （不给参数就生成全部 10 张中缺失的）
set -u
CODEX=/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex
DIR=${0:A:h}
cd "$DIR"
mkdir -p bg logs

typeset -A THEME
THEME[01]="a sunny spring meadow: soft green grass, small round trees, clusters of colorful flowers, ladybugs, a friendly sun in the sky area at the top edge"
THEME[02]="a magical mushroom forest: tall pine trees and round trees at the edges, red-and-white spotted mushrooms, ferns, a small hedgehog"
THEME[03]="a warm desert canyon: sandy beige ground, cute cacti, smooth orange rock formations at the edges, a lizard, a bright sun at the top edge"
THEME[04]="a tropical beach island: pale sand ground, palm trees, shells, starfish-free tide pools, turquoise sea waves along the top and side edges"
THEME[05]="a candy town: soft pink ground, giant lollipops, cupcakes, wrapped candies and gumdrop hills along the edges"
THEME[06]="snowy mountains: very light blue-white snow ground, snow-capped mountains along the top edge, snowy pine trees, a cute snowman, a penguin"
THEME[07]="a friendly volcano land: very pale peach-beige ground (light, low saturation, NOT orange or red), a cute cartoon volcano with a little smoke at the top edge, round rocks, small glowing lava streams only at the corners"
THEME[08]="a cozy night camp under the stars: soft lavender ground, small tents, a telescope, crescent moon, little planets and twinkling dots in the sky area at the top edge"
THEME[09]="a sunny orchard: light golden-green grass, apple trees with red apples, sunflowers, beehives, a wooden fence at the edges"
THEME[10]="an underwater city: light aqua sandy sea floor, coral, seaweed, friendly fish, bubbles, a few small shells along the edges"

gen() {
  local n=$1
  [[ -f bg/scene-$n.png ]] && { echo "skip $n (exists)"; return 0; }
  "$CODEX" exec --skip-git-repo-check -s workspace-write -C "$DIR" "Use your built-in image generation tool to create ONE image, then copy the generated PNG to ./bg/scene-$n.png (create nothing else, do not write code).
Image spec: background for a children's educational adventure map (ages 6-12), landscape 16:9. Theme: ${THEME[$n]}.
Style: flat vector illustration, soft pastel colors, gentle shading, top-down three-quarter view like a mobile game world map. Keep the ground color light and low-saturation so colorful level icons drawn on top stay easy to read.
Composition: decorative elements ONLY along the four edges and corners; the large central area (about 70% of the image) must be calm, mostly plain ground texture with very little detail, because a board-game path and level icons will be drawn on top of it.
Strictly no roads, no paths, no text, no letters, no numbers, no characters or people, no UI elements, no stars shaped like rating stars." > logs/scene-$n.log 2>&1
  [[ -f bg/scene-$n.png ]] && echo "ok $n" || echo "FAIL $n (see logs/scene-$n.log)"
}

if (( $# )); then nums=("$@"); else nums=(01 02 03 04 05 06 07 08 09 10); fi
for n in $nums; do
  gen $n &
  # 一次最多 3 个并发
  while (( $(jobs -r | wc -l) >= 3 )); do sleep 2; done
done
wait
