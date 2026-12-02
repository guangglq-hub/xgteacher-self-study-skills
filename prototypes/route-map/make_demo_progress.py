"""生成原型用的演示进度：一个三年级孩子，一、二年级按建档规则默认已会，三年级上册学到第八单元。

用法: python3 -I make_demo_progress.py <map-data 目录> <输出 progress.demo.js>
真实使用时，这个文件由 WorkBuddy 写在孩子的工作空间里，格式相同。
"""
import json
import sys

map_dir, out = sys.argv[1], sys.argv[2]
t = open(f"{map_dir}/math_3a_rjb.js", encoding="utf-8").read()
book = json.loads(t.split("] = ", 1)[1].rstrip().rstrip(";"))
ch = {c["order"]: c for c in book["chapters"]}

items = {}
def mark(i, state, date):
    items[i] = {"state": state, "date": date}

for order in range(1, 7):                       # 第一到六单元：举一反三都通过了
    for s in ch[order]["stages"]:
        mark(s["id"], "mastered", f"2026-10-{order * 3 + 1:02d}")
for k, s in enumerate(ch[7]["stages"]):          # 第七单元：大部分通过，两个还在练
    mark(s["id"], "mastered" if k < 5 else "practiced", "2026-11-12")
byname = {s["name"]: s["id"] for s in ch[8]["stages"]}
mark(byname["将整体平均分"], "mastered", "2026-11-24")
mark(byname["用图形表示分数"], "mastered", "2026-11-25")
mark(byname["分子"], "practiced", "2026-11-27")
mark(byname["分数"], "explained", "2026-11-28")

progress = {
    "demo": True,
    "learner": {"nickname": "小禾", "grade": "三年级", "currentBook": "math_3a_rjb"},
    # 建档规则：当前年级之前的学期默认已会，不逐个写进 items
    "defaultBooks": ["math_1a_rjb", "math_1b_rjb", "math_2a_rjb", "math_2b_rjb"],
    "current": byname["分数"],
    "items": items,
}
open(out, "w", encoding="utf-8").write(
    "window.PROGRESS = " + json.dumps(progress, ensure_ascii=False, indent=1) + ";\n")
print(f"wrote {out}: {len(items)} items")
