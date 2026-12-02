#!/bin/zsh
# 下载 K12-KGraph 原始数据到 source/K12-KGraph-data（只下图谱、题库、训练数据，不下 SFT-Baselines）。
# 原始数据不进 git；技能包里用的是 tools/ 生成的精简版。
# 数据许可：CC BY-NC-SA 4.0（不可商用），来源 https://github.com/haolpku/K12-KGraph
set -euo pipefail
ROOT=${0:A:h:h}
DEST="$ROOT/source/K12-KGraph-data"
REPO="lhpku20010120/K12-KGraph"
mkdir -p "$DEST"

curl -sf "https://huggingface.co/api/datasets/$REPO/tree/main?recursive=true" \
  | python3 -I -c 'import json,sys
for f in json.load(sys.stdin):
    p = f["path"]
    if f["type"] == "file" and (p == "README.md" or p.startswith(("K12-KGraph/", "K12-Bench/", "K12-Train/"))):
        print(p, f["size"])' > "$DEST/.manifest.txt"

while read -r p size; do
  out="$DEST/$p"
  if [[ -f "$out" && $(stat -f%z "$out") == "$size" ]]; then continue; fi
  mkdir -p "${out:h}"
  curl -sfL --retry 3 -o "$out" "https://huggingface.co/datasets/$REPO/resolve/main/$p"
  [[ $(stat -f%z "$out") == "$size" ]] || { echo "size mismatch: $p" >&2; exit 1; }
done < "$DEST/.manifest.txt"

curl -sfL -o "$DEST/LICENSE" "https://raw.githubusercontent.com/haolpku/K12-KGraph/main/LICENSE"
curl -sfL -o "$DEST/UPSTREAM-README_zh.md" "https://raw.githubusercontent.com/haolpku/K12-KGraph/main/README_zh.md"
echo "done: $(wc -l < "$DEST/.manifest.txt" | tr -d ' ') files in $DEST"
