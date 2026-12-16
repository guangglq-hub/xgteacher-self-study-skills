"""练习网页：用固定模板生成、回收操作记录、评价。所有输出都是 JSON。

    python3 practice.py build 题目.json        检查题目数据 → 生成练习网页（在 学习档案/练习/ 下）
    python3 practice.py collect <练习编号>      找回孩子做完导出的记录文件 → 存进 records/ → 给出评价
    python3 practice.py result "XGR1.…"       孩子粘贴回来的「学习记录」（完整逐题记录）→ 存进 records/ → 评价；抄坏了会说清楚并去自动存档找
    python3 practice.py result XG-7F3A-8-5-7-2 只有结果码时（只有汇总，没有逐题）
    python3 practice.py review p2026… --wait 30 学习台做完直接存进档案的记录 → 评价，并给出 学习档案/练习记录/<编号>.md（右侧面板首选）

题目数据格式见 build/practice-templates.md。阶段 step：practice 练习 / transfer 举一反三 / diagnose 摸底 / skip 跳关挑战 /
review 单元复习 / explore 一道难题（后两个是单元小结里的，node 写单元编号）。
"""
import argparse
import contextlib
import io
import json
import os
import random
import re
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xglib as X  # noqa: E402
import itemcheck  # noqa: E402
import mistakes as M  # noqa: E402

TYPES = {"choice", "multi", "truefalse", "fill", "match", "order", "apply", "solve"}
PART_TYPES = {"choice", "multi", "truefalse", "fill", "match", "order"}   # 应用题的小问能用的题型
STEPS = {"practice": "练习", "transfer": "举一反三", "diagnose": "摸底", "skip": "跳关挑战",
         "review": "单元复习", "explore": "一道难题", "redo": "消错题"}
UNIT_STEPS = ("review", "explore")   # 单元小结里的两项：node 写单元（章）编号，不算星
# 通过线：练习 最终答对 ≥ 80% 且一次答对 ≥ 60%；举一反三更难，放宽一点；摸底按知识点看一次答对；
# 跳关挑战（孩子说「我已经会了」）要更稳：最终 ≥ 90%、一次答对 ≥ 80%，而且一次提示都没看；
# 单元复习沿用练习通过线；一道难题按小问评分，自动判分的部分最终答对 ≥ 60%，解答过程由 AI 批改
PASS = {"practice": (0.8, 0.6), "transfer": (0.7, 0.5), "skip": (0.9, 0.8), "review": (0.8, 0.6), "explore": (0.6, 0.0)}
# 消错题（redo）：每道错题出 2 道同类题，按错题分开判——一道错题的同类题全部一次答对，它就可以消了（mistakes.apply_redo）
# 难度：1 基础 / 2 中等（两步以上、反过来问、找错、换情境）/ 3 挑战（综合几个知识点、真实问题、多步）
LEVEL_DEFAULT = {"practice": 1, "diagnose": 1, "review": 3, "skip": 2, "transfer": 2, "explore": 3, "redo": 1}
APPLY_TYPES = ("apply", "solve")
# 每题几次机会（按能不能蒙对给）：判断题只有对错两种，1 次；其余 2 次。tries 可以单独改小，不能超过 3
TRIES = {"truefalse": 1}


# 题目问的是哪个字母：「解出 x」「求 m 的值」「a 应等于多少」「x =（　）」
def answer_var(it):
    """所求的未知数（页面判分用 var）：孩子写 x=11、x＝11 和 11 一样算对，写 y=11 不算。
    题目 JSON 写了 var 就用它（"var": "" 表示只认数）；答案自己写成 x=11 的认 x；
    再就是答案代回题里只含一个字母的方程成立的那个字母（itemcheck.verified_var：「解方程 x = 2x − 3」答案 3 是 x，
    「已知 x 满足方程 2x + 3 = 9，求 x + 5」答案 8 不是）。不靠猜题意：验不出来的，出题检查要求题目自己写明 var。"""
    if it.get("type") not in ("fill", "solve"):
        return None
    if "var" in it:
        return it["var"] or None
    ans = it.get("answer")
    answers = [str(a) for a in (ans if isinstance(ans, list) else [ans]) if a is not None and str(a).strip()]
    lead = re.compile(r"^\s*([A-Za-z])\s*[=＝]\s*(?=\S)")
    named = {m.group(1) for a in answers for m in [lead.match(a)] if m}
    # 科学计数法的 e 是指数标记。数值及其文字别名交给出题检查共用的解析器。
    if len(named) == 1 and (itemcheck.answer_numbers(it) or not any(re.search(r"[A-Za-z]", lead.sub("", a)) for a in answers)):
        return named.pop()
    # 应用题的小问连着情境一起验算（方程常写在情境里），和出题检查看到的一样
    return itemcheck.verified_var(dict(it, q=(str(it.get("scene") or "") + "\n" + str(it.get("q") or "")).strip()))


def tries_of(it):
    t = it.get("tries")
    base = TRIES.get(it.get("type"), 2)
    return t if isinstance(t, int) and 1 <= t <= 3 else base


def check_one(it, where, step, errs):
    """一道（扁平的）题：题型自己的格式。应用题的小问也走这里。"""
    t = it.get("type")
    if not isinstance(t, str) or t not in TYPES or t == "apply":
        errs.append(f"{where}：type 只能是 {', '.join(sorted(TYPES))}")
        return
    if not isinstance(it.get("q"), str) or not it["q"].strip():
        errs.append(f"{where}：缺少题干 q")
    if t in ("choice", "multi"):
        opts = it.get("options") or []
        if not 4 <= len(opts) <= 6:
            errs.append(f"{where}：选择题要 4 个选项（最多 6 个）。只有两三种可能的，改成判断题或填空题；"
                        "错项来自真实的常见错误（见 build/practice-templates.md「题目要让孩子动脑」）")
        ans = it.get("answer")
        ans_list = ans if isinstance(ans, list) else [ans]
        if t == "choice" and not isinstance(ans, int):
            errs.append(f"{where}：单选的 answer 是选项序号（从 0 开始）")
        if any(not isinstance(a, int) or not 0 <= a < len(opts) for a in ans_list):
            errs.append(f"{where}：answer 序号超出选项范围")
        if len(set(map(str, opts))) < len(opts):
            errs.append(f"{where}：选项有重复")
        traps = it.get("traps")
        if traps is not None:
            if not isinstance(traps, list) or len(traps) != len(opts):
                errs.append(f"{where}：traps（每个错项对应的错因）要和 options 一样长，正确选项写 null")
            else:
                for k, tr in enumerate(traps):
                    if k in ans_list or not tr:
                        continue
                    if not M.parse_trap(tr)[0]:
                        errs.append(f"{where}：traps 第 {k + 1} 项要写成「错因: 说明」，错因是 " + "、".join(f"{a}（{b}）" for a, b in M.CAUSES.items()))
    elif t == "truefalse" and not isinstance(it.get("answer"), bool):
        errs.append(f"{where}：判断题 answer 是 true / false")
    elif t == "fill" and not (it.get("answer") or it.get("answer") == 0):
        errs.append(f"{where}：填空题 answer 是正确答案或几种可接受写法的列表")
    elif t == "match":
        pairs = it.get("pairs") or []
        if not 2 <= len(pairs) <= 6 or any(len(p) != 2 for p in pairs):
            errs.append(f"{where}：pairs 需要 2–6 对 [左, 右]")
        lefts = [str(p[0]) for p in pairs if len(p) == 2]
        for g in it.get("swap") or []:
            ks = [x if isinstance(x, int) else (lefts.index(str(x)) if str(x) in lefts else -1) for x in (g if isinstance(g, list) else [g])]
            if len(ks) < 2 or any(not 0 <= k < len(pairs) for k in ks):
                errs.append(f"{where}：swap 每组至少 2 项，写 pairs 的序号（从 0 开始）或左边的原文")
    elif t == "order" and not 2 <= len(it.get("items") or []) <= 7:
        errs.append(f"{where}：items 需要 2–7 项（按正确顺序写）")
    elif t == "solve":
        steps = it.get("steps") or []
        if not isinstance(steps, list) or not 1 <= len(steps) <= 8 or not all(isinstance(x, str) and x.strip() for x in steps):
            errs.append(f"{where}：解答题要写 steps（得分点：解这道题必须走到的 1–8 个关键步骤，AI 按它批改孩子的过程）")
        if not (it.get("answer") or it.get("answer") == 0) and step not in UNIT_STEPS:
            errs.append(f"{where}：解答题要写 answer（最后的结果，页面自动判对错）；单元复习和一道难题里的证明题、说理题可以不写，由 AI 看过程批改")
    if it.get("tries") is not None and not (isinstance(it.get("tries"), int) and 1 <= it["tries"] <= 3):
        errs.append(f"{where}：tries（机会次数）只能是 1–3")
    if it.get("var") is not None and not (isinstance(it["var"], str) and re.fullmatch(r"[A-Za-z]?", it["var"])):
        errs.append(f"{where}：var（所求的未知数）写一个英文字母，比如 \"x\"；写 \"\" 表示不认 x=… 的写法")
    if it.get("case") is not None and not isinstance(it["case"], bool):
        errs.append(f"{where}：case（是否分大小写）是 true / false")


def expand(items):
    """应用题（apply）拆成几道连着的小问：每一问是一道普通的题，带着同一段情境（scene）和图。
    其余题原样。返回扁平的题目列表（页面、判分、记录都按这个来），每道题带 no（第几大题）。"""
    out = []
    for k, it in enumerate(items, 1):
        if it.get("type") != "apply":
            out.append(dict(it, no=k))
            continue
        parts = it.get("parts") or []
        for i, p in enumerate(parts, 1):
            q = dict(p, no=k, scene=it.get("scene", ""), part=i, parts=len(parts), apply=True)
            for key in ("visual", "svg", "node", "level", "uses", "mistake"):
                if it.get(key) is not None and q.get(key) is None:
                    q[key] = it[key]
            if "uses" not in p and q.get("node") in (it.get("uses") or []):
                # 小问另选主知识点时，其余知识点跟着换位。
                q["uses"] = [n for n in [it.get("node"), *it["uses"]] if n and n != q["node"]]
            out.append(q)
    return out


def check_points(it, where, errs, default=None):
    """读取主知识点和其他知识点，不能把同一关重复算作综合。"""
    node = it.get("node", default)
    if not isinstance(node, str) or not node:
        errs.append(f"{where}：node 要写知识点编号")
        node = ""
    uses = it.get("uses", [])
    if not isinstance(uses, list) or any(not isinstance(i, str) or not i for i in uses):
        errs.append(f"{where}：uses 要写其他知识点编号的列表")
        uses = []
    if len(set(uses)) != len(uses) or node in uses:
        errs.append(f"{where}：uses 不能重复，也不能包含这一题的 node")
    return node, set(uses)


def check_unit_item(it, step, scope, where, errs):
    node, uses = check_points(it, where, errs)
    current = scope["review"] if step == "review" else scope["current"]
    if node not in current:
        need = "本单元已点亮的" if step == "review" else "本单元的"
        errs.append(f"{where}：node 要选{need}知识点（用 kg.py scope 查编号）")
    for i in sorted(uses):
        if i not in current and i not in scope["earlier"]:
            errs.append(f"{where}：uses 里的 {i} 超出范围，只能用同科本单元或更早的知识点，复习只用本单元已点亮的关")
    if step == "explore" and len(uses) + 1 < scope["minPoints"]:
        errs.append(f"{where}：一道难题要综合至少 {scope['minPoints']} 个不同知识点，除 node 外的编号写在 uses 里")
    if it.get("type") == "apply":
        for k, part in enumerate(it.get("parts", []), 1):
            if "node" in part or "uses" in part:
                label = f"{where}第 {k} 问"
                subnode, subuses = check_points(part, label, errs, node)
                if not (subuses | {subnode}) <= (uses | {node}):
                    errs.append(f"{label}：小问的 node 和 uses 只能选大题 node 和 uses 里列出的知识点")
    return node, bool(uses)


def validate(spec, lr=None):
    errs = []
    step = spec.get("step")
    if step not in STEPS:
        errs.append(f"step 只能是 {', '.join(STEPS)}")
    items = spec.get("items") or []
    if not isinstance(items, list) or not all(isinstance(it, dict) for it in items):
        return ["items 应为题目列表"]
    if step == "skip" and len(items) < 5:
        errs.append("跳关挑战至少 5 道题，覆盖这一关的全部要点，其中要有 1–2 道举一反三")
    if not spec.get("node") and step not in ("diagnose", "redo"):
        errs.append("缺少 node（知识点编号；单元复习、一道难题写单元编号）")
    if step == "explore":
        if len(items) != 1 or items[0].get("type") != "apply":
            errs.append("一道难题只能出 1 道共用题干的 apply 大题，分 2–5 个小问逐步推进")
    elif step == "review":
        if not 3 <= len(items) <= 5:
            errs.append("单元复习 3–5 道题")
    elif step == "redo":
        # 按错题本中的原题分组。应用题按大题数计，一道题的各小问归同一个错题编号。
        if not 2 <= len(items) <= 20:
            errs.append("消错题每次选 1–10 道错题，每道出 2 道同类题。选得更多时请分批出题")
        counts = Counter(it["mistake"] for it in items if isinstance(it.get("mistake"), str) and it["mistake"].strip())
        for mid, count in counts.items():
            if count != 2:
                errs.append(f"错题 {mid} 要出 2 道同类题，当前有 {count} 道")
    elif not 3 <= len(items) <= 20:
        errs.append("题目数量应在 3–20 道之间")
    scope = None
    if spec.get("node"):
        if not isinstance(spec["node"], str) or X.subject_of(spec["node"]) not in X.SUBJECTS:
            return ["node 要写有效的图谱编号"]
        g = X.Graph(X.subject_of(spec["node"]))
        kind = g.nodes.get(spec["node"], {}).get("kind")
        if spec["node"] not in g.nodes:
            errs.append(f"图谱里没有 {spec['node']}")
        elif step in UNIT_STEPS and kind != "chapter":
            errs.append(f"{STEPS[step]}的 node 写单元编号（例如 math_3a_rjb_ch8），不是知识点编号")
        elif step in UNIT_STEPS:
            scope = g.unit_scope(spec["node"], lr)
        elif step not in UNIT_STEPS and kind == "chapter":
            errs.append("node 写这一关的知识点编号；单元编号只用在单元复习（review）和一道难题（explore）")

    # ---- 每道大题
    lv_default = LEVEL_DEFAULT.get(step, 1)
    levels, apply_n, mixed_n = [], 0, 0
    asked = set()
    for k, it in enumerate(items, 1):
        where, t = f"第 {k} 题", it.get("type")
        lv = it.get("level", lv_default)
        if not isinstance(lv, int) or not 1 <= lv <= 3:
            errs.append(f"{where}：level（难度）只能是 1 基础 / 2 中等 / 3 挑战")
            lv = lv_default
        if step in ("transfer", *UNIT_STEPS) and "level" not in it:
            errs.append(f"{where}：{STEPS[step]}的每道题都要标 level（难度 1–3）")
        levels.append(lv)
        if t in APPLY_TYPES:
            apply_n += 1
            if t == "apply" and not (isinstance(it.get("scene"), str) and it["scene"].strip()):
                errs.append(f"{where}：apply 要写 scene（几问共用的那段题干，会和每一问写在一起显示）")
        if t == "apply":
            parts = it.get("parts", [])
            if not isinstance(parts, list) or not all(isinstance(p, dict) for p in parts):
                errs.append(f"{where}：parts 要写小问的列表")
                continue
            max_parts = 5 if step == "explore" else 4
            if not 2 <= len(parts) <= max_parts:
                errs.append(f"{where}：应用题（apply）要 2–{max_parts} 个小问（parts）")
            part_types = PART_TYPES | {"solve"} if step in UNIT_STEPS else PART_TYPES
            for i, p in enumerate(parts, 1):
                if step == "redo" and p.get("mistake") is not None and p["mistake"] != it.get("mistake"):
                    errs.append(f"{where}第 {i} 问：mistake 要和大题的错题编号一致")
                if not isinstance(p.get("type"), str) or p["type"] not in part_types:
                    errs.append(f"{where}第 {i} 问：小问的 type 只能是 {', '.join(sorted(part_types))}")
                else:
                    check_one(dict(p, node=p.get("node") or it.get("node")), f"{where}第 {i} 问", step, errs)
                if step == "explore" and p in parts[:i - 1]:
                    errs.append(f"{where}第 {i} 问：小问重复，请用前一问的结果继续推理")
                if p.get("visual"):
                    errs += [f"{where}第 {i} 问：{e}" for e in X.check_visual(p["visual"])]
        else:
            check_one(it, where, step, errs)
        if scope:
            node, mixed = check_unit_item(it, step, scope, where, errs)
            mixed_n += mixed
            if node in scope["review"]:
                asked.add(node)
        elif step not in UNIT_STEPS:
            for nid in [x for x in [it.get("node")] + list(it.get("uses") or []) if x]:
                if nid not in X.Graph(X.subject_of(nid)).nodes:
                    errs.append(f"{where}：图谱里没有 {nid}")
        if step == "redo" and not (isinstance(it.get("mistake"), str) and it["mistake"].strip()):
            errs.append(f"{where}：消错题的每道题都要写 mistake（是哪道错题的同类题，错题编号 m…）")
        if step == "diagnose" and not it.get("node"):
            errs.append(f"{where}：{STEPS.get(step, '')}的每道题都要标 node（考的是哪个知识点）")
        if it.get("visual"):
            errs += [f"{where}：{e}" for e in X.check_visual(it["visual"])]

    # ---- 按阶段的难度要求（举一反三是中等，单元小结两项均为挑战）
    n = len(items)
    if step == "transfer" and n:
        if not 4 <= n <= 6:
            errs.append("举一反三 4–6 道题")
        if sum(1 for v in levels if v >= 2) < n - 1:
            errs.append("举一反三是中等难度：除了最多 1 道热身题，其余都要 level ≥ 2（两步以上、反过来问、找错、换了情境）")
        if apply_n < 2:
            errs.append("举一反三至少 2 道要想好几步的综合题（type 写 apply 分问，或 solve 写过程）")
    if step in UNIT_STEPS and any(v < 3 for v in levels):
        errs.append(f"{STEPS[step]}每道大题都要 level 3（综合多个知识点、要想好几步）")
    if step == "review" and n:
        if apply_n < 2:
            errs.append("单元复习至少 2 道要想好几步的大题（type 写 apply 分问，或 solve 写过程）")
        if scope and len(scope["review"]) + len(scope["earlier"]) > 1 and mixed_n * 2 < n:
            errs.append("单元复习至少一半的题要综合用到别的知识点，在 uses 里列出其他编号")
        if scope and len(asked) < scope["reviewMinNodes"]:
            errs.append(f"单元复习要考到这个单元至少 {scope['reviewMinNodes']} 个不同的知识点（现在 {len(asked)} 个）")
    if not errs:
        count = len(expand(items))
        if count > 24:
            errs.append(f"应用题拆开后一共 {count} 问，太多了（最多 24）：少出几道，或者小问少一点")
    return errs


def warn_spec(spec):
    """不拦、但要 AI 看一眼的。"""
    w = []
    items = spec.get("items") or []
    if spec.get("step") == "practice" and items and not any(it.get("type") in APPLY_TYPES for it in items):
        w.append("这组练习没有要想几步的题：放 1–2 道 apply 或 solve，不要全是概念题")
    # 几何题要配图：题里说到三角形、角、平行、圆……却没有 visual / svg，孩子只能靠脑补
    geo = re.compile(r"三角形|△|∠|角[A-Z]|平行|垂直|⊥|∥|圆|四边形|对角线|线段[A-Z]|[A-Z]{2}\s*=\s*[A-Z]{2}|坐标系|抛物线")
    choices = [it for it in items if it.get("type") == "choice"]
    if spec.get("step") in M.COLLECT_STEPS and choices and not any(it.get("traps") for it in choices):
        w.append("单选题没有标 traps（每个错项是哪种错因）：孩子选错时错题本就知道错在哪，见 build/practice-templates.md")
    for k, it in enumerate(items, 1):
        text = " ".join(str(it.get(x, "")) for x in ("scene", "q")) + " ".join(str(p.get("q", "")) for p in it.get("parts") or [])
        if geo.search(text) and not (it.get("visual") or it.get("svg")):
            w.append(f"第 {k} 题：是几何题（说到了「{geo.search(text).group(0)}」）却没有配图，用 svg 把图画出来（标好字母）")
    return w


clean_svg = X.clean_svg


def proofread_items(items):
    """只给出题 agent 复读大题用。白名单摘取题面，不带答案、步骤、提示或排好序的配对。"""
    def prompt(it):
        fields = {k: it[k] for k in ("type", "q", "unit", "options") if k in it}
        if it.get("visual") or it.get("svg"):
            fields["figure"] = True
        return fields

    result = []
    for no, it in enumerate(items, 1):
        if it.get("type") in APPLY_TYPES:
            item = dict(prompt(it), no=no)
            if it.get("scene"):
                item["scene"] = it["scene"]
            if it["type"] == "apply":
                item["parts"] = [prompt(p) for p in it["parts"]]
            result.append(item)
    return result


def cmd_build(a, lr):
    try:
        spec = X.read_json(a.spec)
    except (OSError, json.JSONDecodeError) as e:
        X.fail(f"读不了题目文件：{e}")
    errs = validate(spec, lr) + scope_errors(spec)
    if not errs and spec.get("step") == "redo" and lr.exists:
        for mid in sorted({it["mistake"] for it in spec["items"]}):
            if not M.find(lr, mid)[2]:
                errs.append(f"错题本里没有 {mid}（用 mistakes.py list 看编号）")
    flat = expand(spec.get("items") or []) if not errs else []
    # 图文检查按拆开后的每一问做：应用题的小问连着情境一起看，报错时写「第 3 题第 2 问」
    checked = [dict(it, q=(str(it.get("scene", "")) + "\n" + str(it.get("q", ""))).strip(),
                    _subject=X.subject_of(it.get("node") or spec.get("node")),
                    _where=f"第 {it['no']} 题" + (f"第 {it['part']} 问" if it.get("part") else "")) for it in flat]
    quality, warnings = itemcheck.check_items({"items": checked}) if not errs else ([], [])
    warnings = (warn_spec(spec) + warnings) if not errs else []
    errs += quality
    if errs:
        X.emit({"ok": False, "errors": errs,
                "fix": "按 errors 逐条改题目 JSON，复核题意、配图和答案，再运行 build。"})
        sys.exit(2)
    session = "p" + datetime.now().strftime("%Y%m%d%H%M") + format(random.randrange(16 ** 4), "04x")
    node = spec.get("node") or spec["step"]
    g = X.Graph(X.subject_of(node)) if spec.get("node") else None
    title = spec.get("title") or f"{g.name_of(node) if g else ('错题本' if spec['step'] == 'redo' else '摸底')} · {STEPS[spec['step']]}"
    items = []
    lv = LEVEL_DEFAULT.get(spec["step"], 1)
    for it in flat:
        it = dict(it, qid=f"q{it['no']}" + ("abcdef"[it["part"] - 1] if it.get("part") else ""))
        it["svg"] = clean_svg(it.get("svg"))
        it.setdefault("level", lv)
        it["tries"] = tries_of(it)
        x = answer_var(it)
        if x:
            it["var"] = x
        items.append(it)
    short = re.sub(r"^[a-z]+_", "", node)
    # 归属在出题时定：记下出题的学习档案身份（题目 JSON 里自己写的不算）。页面、作答记录都带着它，存档时先核对
    spec = {k: v for k, v in spec.items() if k not in ("archiveId", "diagnosisScopes")}
    if lr.exists:
        spec["archiveId"] = X.archive_id(lr)
        if spec["step"] == "diagnose":
            spec["diagnosisScopes"] = diagnosis_scopes(lr, spec)
    data = page_data(dict(spec, session=session, title=title, items=items))
    tpl = X.read_text(os.path.join(X.ASSETS_DIR, "practice", "practice.html"))
    boot = "window.XG_PRACTICE = " + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + ";"
    html = X.fill_page(tpl, XG_PRACTICE=boot)
    out_dir = os.path.join(lr.dir, "练习")
    os.makedirs(out_dir, exist_ok=True)
    base = f"{X.today()}-{short}-{spec['step']}-{session}"
    html_path = os.path.join(out_dir, base + ".html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    X.save_json(os.path.join(out_dir, base + ".spec.json"),
                dict(spec, session=session, title=title, items=items, groups=len(spec["items"]), source=spec["items"]))
    proofread = proofread_items(spec["items"])
    review = "逐条看 warnings，有问题先改题并重新 build。" if warnings else ""
    if proofread:
        review += ("发题前必须复审大题歧义。只读 proofread 的题面，另核对原图和选项。"
                   "逐问尝试另一种合理读法，检查时间顺序、对象指代、沿用或改变的条件、范围和所求。"
                   "若有歧义，改题，逐问验算，重新 build 并复审。确认题意明确后才能推送或给出网页。")
    X.emit({"ok": True, "session": session, "items": len(items), "groups": data["groups"],
            "warnings": warnings, "review": review, "proofread": proofread, "page": html_path,
            "tellKid": "打开这个网页做题。判断题 1 次机会，别的题 2 次，不会可以点提示。做完点「复制学习记录」，回到这里粘贴发送。",
            "panel": {"tool": "xg_open_practice", "args": {"workspace": os.path.dirname(lr.dir), "session": session},
                      "note": "接好了右侧互动面板就用这个工具把题推到学习台（盖在地图上弹出，不开新页面）；deskOpen 是 false 就先 xg_open_map。孩子做完记录会自动发回来"},
            "expectFile": data["fileName"]})


def stage_of(node):
    """知识点所在学段：low 小学 1–2 年级 / mid 3–4 / high 5–6 / junior 初中 / senior 高中（bx 必修、xzxbx 选择性必修）。
    练习页按学段配填空键盘（低年级只有数字，初中才有 x、²、√）。认不出返回 None。"""
    m = re.match(r"^[a-z]+_(\d{1,2})[ab]?_", node or "")
    if m:
        g = int(m.group(1))
        return "low" if g <= 2 else "mid" if g <= 4 else "high" if g <= 6 else "junior" if g <= 9 else "senior"
    return "senior" if re.match(r"^[a-z]+_(xzx)?bx\d_", node or "") else None


def page_data(spec):
    """练习网页要的数据（题目、编号、标题、学段）。网页文件和右侧互动面板（mcp_server.py）共用。"""
    node = spec.get("node") or spec.get("step") or "diagnose"
    short = re.sub(r"^[a-z]+_", "", node)
    # 单元题可能回用小学知识点。用当前单元的学段配键盘，避免初高中写方程时缺少符号。
    unit_stage = stage_of(node) if spec.get("step") in UNIT_STEPS else None
    items = [dict(it, stage=it.get("stage") or unit_stage or stage_of(it.get("node") or spec.get("node")),
                  tries=it.get("tries") or tries_of(it)) for it in spec["items"]]
    stage = stage_of(spec.get("node")) or (items[0]["stage"] if items else None)
    # 朗读（小喇叭）：一二年级的题默认有；题目 JSON 里 "read": true / false 可以强制开关（比如三年级识字慢的孩子）
    read = spec.get("read") if isinstance(spec.get("read"), bool) else stage == "low"
    return {"session": spec["session"], "node": spec.get("node"), "step": spec["step"], "title": spec["title"],
            "stage": stage, "items": items, "read": read, "groups": spec.get("groups") or len({it.get("no", k) for k, it in enumerate(items)}),
            "fileName": f"xg-{short}-{spec['step']}-{spec['session']}.json",
            **({"archiveId": spec["archiveId"]} if spec.get("archiveId") else {})}


TRACE_SCHEMAS = {"xg-trace/1", "xg-trace/2"}
OP_NAME = {"key": "按键", "type": "输入", "pick": "勾选", "unpick": "取消勾选", "link": "连线", "unlink": "擦掉线", "add": "放入",
           "remove": "退回", "move": "挪动", "hint": "看提示", "away": "离开页面", "submit": "提交",
           "work": "写过程", "read": "听题"}
REVISE_OPS = {"unpick", "unlink", "remove", "move"}
KEY_NAME = {"del": "删", "-": "−"}


def _sec(ms):
    return f"{ms / 1000:.1f}秒"


def _drafts(ops):
    """填空停住过的内容；接着往后打（1 → 12）算同一次输入，不算修改。"""
    out = []
    for o in ops:
        if o.get("op") != "type":
            continue
        v = str(o.get("v", "")).strip()
        if out and v and v.startswith(out[-1]) and v != out[-1]:
            out[-1] = v
        elif v and (not out or v != out[-1]):
            out.append(v)
    return out


def process_of(t):
    """从操作流水看提交前的过程：改了几次、有没有犹豫、是不是先看提示、离开多久。"""
    ops = t.get("ops")
    if not ops:
        return None
    subs = [i for i, o in enumerate(ops) if o.get("op") == "submit"]
    before = ops[:subs[0]] if subs else ops
    first_ok = bool(subs) and bool(ops[subs[0]].get("ok"))
    first_ms = ops[subs[0]]["t"] if subs else None
    if t.get("type") == "fill":
        drafts = _drafts(before)
        revisions = max(0, len(drafts) - 1)
        revisit = any(drafts[i] in drafts[:i - 1] for i in range(2, len(drafts)))
    else:
        drafts = None
        revisions = sum(1 for o in before if o.get("op") in REVISE_OPS)
        seen, revisit = {}, False
        for o in before:  # 同一个选项/同一根线反复勾了又取消
            if o.get("op") in ("pick", "link", "add"):
                seen[o.get("v")] = seen.get(o.get("v"), 0) + 1
                revisit = revisit or seen[o.get("v")] >= 2
    flags = []
    if revisions and first_ok and not revisit:  # 改回原来的答案不算改对，算犹豫
        flags.append("自己改对：提交前改过答案，交上去就是对的")
    if revisit or revisions >= 3:
        flags.append("犹豫：在几个答案之间来回改")
    if any(o.get("op") == "hint" for o in before):
        flags.append("先看提示再答")
    if first_ms is not None and ops[subs[0]].get("ok") is False and first_ms < 3000:
        flags.append("答得太快：不到 3 秒就交了，而且错了")
    away = t.get("awayMs") or sum(o.get("ms", 0) for o in ops if o.get("op") == "away")
    if away >= 10000:
        flags.append(f"中途离开页面 {round(away / 1000)} 秒")
    marks = [0] + [o["t"] for o in before if isinstance(o.get("t"), (int, float))]
    pause = max((b - a for a, b in zip(marks, marks[1:])), default=0)
    line = []
    for o in ops[:30]:
        if o.get("op") == "key" and line and line[-1].startswith("@key "):   # 连着按的键合成一条：按键 8 x ²
            line[-1] += " " + KEY_NAME.get(o.get("v"), str(o.get("v")))
            continue
        if o.get("op") == "key":
            line.append(f"@key {_sec(o.get('t', 0))} 按键 " + KEY_NAME.get(o.get("v"), str(o.get("v"))))
            continue
        name = OP_NAME.get(o.get("op"), o.get("op"))
        txt = f"{_sec(o.get('t', 0))} {name}"
        if o.get("op") == "away":
            txt += f" {round(o.get('ms', 0) / 1000)} 秒"
        elif o.get("op") == "move":
            txt += f" {o.get('v')}（第 {o.get('from')} → 第 {o.get('to')} 个）"
        elif o.get("op") == "work":
            v = str(o.get("v", "")).replace("\n", " / ")
            txt += f" {v[:60]}{'…' if len(v) > 60 else ''}"
        elif "v" in o:
            txt += f" {o.get('v') if o.get('v') != '' else '（清空）'}"
        if o.get("op") == "submit":
            txt += "（交给老师）" if "ok" not in o or o.get("ok") is None else "（对）" if o.get("ok") else "（错）"
        line.append(txt)
    line = [s[5:] if s.startswith("@key ") else s for s in line]
    if len(ops) > 30 or t.get("opsCut"):
        line.append("……（后面还有操作，省略）")
    out = {"revisionsBeforeFirstSubmit": revisions, "firstActionSec": round(marks[1] / 1000, 1) if len(marks) > 1 else None,
           "longestPauseSec": round(pause / 1000, 1), "flags": flags, "timeline": "；".join(line)}
    if drafts is not None:
        out["drafts"] = drafts
        out["keys"], out["deletes"] = t.get("keys", 0), t.get("dels", 0)
    return out


def base_session(session):
    """重做的那一遍编号是 <原编号>-2、-3…：原题文件、学习台待做都按原编号找。"""
    return re.sub(r"-\d{1,3}$", "", str(session or ""))


def find_spec(lr, session):
    for s in dict.fromkeys([session, base_session(session)]):
        hits = X.glob_in(os.path.join(lr.dir, "练习"), f"*{s}.spec.json") if s else []
        if hits:
            return X.read_json(hits[0])
    return None


def evaluate(trace, spec):
    s = trace.get("summary") or {}
    # 页面从 total 中扣除了待批改的解答题。若全部是说理题，0 表示没有自动判分项。
    total = s.get("total", len(trace.get("items", [])))
    final, first = s.get("finalCorrect", 0) / max(1, total), s.get("firstTryCorrect", 0) / max(1, total)
    out = {"step": trace.get("step"), "node": trace.get("node"), "total": total,
           "firstTryRate": round(first, 2), "finalRate": round(final, 2), "hints": s.get("hints", 0),
           "minutes": round(s.get("durationMs", 0) / 60000, 1)}
    step = trace.get("step")
    if step in PASS:
        need_final, need_first = PASS[step]
        out["passed"] = final >= need_final and first >= need_first
        out["rule"] = f"最终答对 ≥ {int(need_final * 100)}%" + (f" 且一次答对 ≥ {int(need_first * 100)}%" if need_first else "")
        if step == "skip":
            out["passed"] = out["passed"] and not s.get("hints", 0)
            out["rule"] += "，而且没看提示"
            out["next"] = ("跳关成功：learner.py set 这一关 mastered（举一反三通过，点亮三颗星），告诉孩子可以去下一关" if out["passed"] else
                           "这次没跳过：先别记状态，告诉孩子哪几道不会（看 wrongOrSlow），从讲解开始学这一关（learn/explain.md）")
        if step in UNIT_STEPS:
            mark = "reviewed" if step == "review" else "explored"
            out["unit"] = trace.get("node")
            out["byNode"] = s.get("byNode") or {}
            record = f"learner.py unit {out['unit']} {mark} --evidence records/<记录文件>（不加星，单元小结上记一笔）"
            if not total:
                out.update(passed=None, firstTryRate=None, finalRate=None, rule="没有自动判分的小问，全部由老师批改")
                out["next"] = "逐问对照 solve 的得分点批改，过程基本正确再记：" + record
            elif out["passed"]:
                out["next"] = record
            else:
                out["next"] = "这次没过：不记。看 wrongOrSlow 是哪几个知识点，挑 1–2 个回去讲一讲、练一练，过几天再来"
    elif step == "redo":
        out["rule"] = "按错题分开判：一道错题的同类题全部一次答对，就可以消了（孩子自己选消不消）"
    elif step == "diagnose":
        by = s.get("byNode") or {}
        known = [n for n, b in by.items() if b["firstTry"] / max(1, b["total"]) >= 0.5]
        out["knownNodes"] = known
        out["failedNodes"] = [n for n in by if n not in known]
        out["rule"] = "每个知识点：一次答对的题 ≥ 一半算会"
    # 逐题细节，给孩子讲错在哪
    items = {it["qid"]: it for it in (spec or {}).get("items", [])}
    detail = []
    for t in trace.get("items", []):
        if not t:
            continue
        q = items.get(t.get("qid"), {})
        qtext = (str(q.get("scene", ""))[:60] + " …（第" + str(q.get("part")) + "问）" if q.get("part") else "") + str(q.get("q", ""))
        d = {"qid": t.get("qid"), "q": qtext[:140], "node": t.get("node"),
             "firstTry": t.get("firstTry"), "finalCorrect": t.get("finalCorrect"),
             "tries": [x.get("answer") for x in t.get("attempts", [])], "hints": t.get("hints", 0),
             "seconds": round(t.get("timeMs", 0) / 1000)}
        if step in UNIT_STEPS and q.get("part"):
            d.update(no=q.get("no"), part=q["part"], parts=q.get("parts"))
            if t.get("pending"):
                d.update(pending=True, firstTry=None, finalCorrect=None)
        pr = process_of(t)
        if pr:
            d["process"] = pr
        detail.append(d)
    # 解答题：过程（孩子说的 / 写的，每行一步）+ 得分点，AI 逐条对照批改
    solve = []
    for t in trace.get("items", []):
        q = items.get((t or {}).get("qid"), {})
        if t and (t.get("type") == "solve" or q.get("type") == "solve"):
            solve.append({"qid": t.get("qid"), "q": str(q.get("q", ""))[:200], "steps": q.get("steps") or [],
                          "work": t.get("work") or [], "workMath": t.get("workMath") or [],
                          "answer": q.get("answer"), "tries": [x.get("answer") for x in t.get("attempts", [])],
                          "finalCorrect": t.get("finalCorrect"), "needsTeacher": bool(t.get("pending"))})
    if solve:
        out["solve"] = solve
        out["solveHow"] = ("逐道对照 steps（得分点）看 work（孩子说 / 写的过程，workMath 是页面转成的算式，可能有语音识别错字，按意思读）："
                           "哪几步做到了、哪一步缺了或错了。最后结果对、过程缺步的，告诉他考试要写全；needsTeacher 的题（没有标准答案）由你判对错")
        if step in UNIT_STEPS and out["passed"]:
            out["next"] = "自动判分部分已过。先逐问批改 solve，过程也基本正确再记：" + out["next"]
    if step == "explore" and (spec or {}).get("groups") == 1 and spec.get("items"):
        out["parts"] = detail
        out["scene"] = spec["items"][0].get("scene", "")
    detail = [d for d in detail if not any(x["qid"] == d["qid"] and x["needsTeacher"] for x in solve)]
    out["wrongOrSlow"] = [d for d in detail if not d["firstTry"] or d["seconds"] > 90]
    # 提交前的过程：自己改对、犹豫、先看提示、答得太快、离开页面（只用来讲评，不影响是否通过）
    noted = [d for d in detail if d.get("process", {}).get("flags")]
    if any("process" in d for d in detail):
        out["process"] = [{"qid": d["qid"], "q": d["q"], "firstTry": d["firstTry"], **d["process"]} for d in noted]
        out["processSummary"] = {k: sum(1 for d in noted if any(f.startswith(k) for f in d["process"]["flags"]))
                                 for k in ("自己改对", "犹豫", "先看提示再答", "答得太快", "中途离开页面")}
    return out


def cmd_collect(a, lr):
    session = a.session
    dirs = [os.path.expanduser("~/Downloads"), os.path.expanduser("~/Desktop"), os.getcwd(), lr.dir] + (a.dir or [])
    hits = []
    for d in dirs:
        hits += X.glob_in(d, f"*{session}*.json") + X.glob_in(d, "*", f"*{session}*.json")
    hits = [h for h in set(hits) if not h.endswith(".spec.json") and os.sep + "records" + os.sep not in h]
    # 优先完整编号：要第一遍（p…）时不拿第二遍的文件（p…-2）。浏览器重名下载会加「 (1)」
    exact = [h for h in hits if re.sub(r" \(\d+\)$", "", os.path.basename(h)[:-5]).endswith(f"-{session}")]
    hits = exact or hits
    if not hits:
        X.emit({"ok": False, "found": False, "searched": dirs,
                "next": "没找到记录文件：请孩子把下载的 xg-…json 文件拖进对话，或者念出页面上的结果码（用 practice.py code）"})
        sys.exit(3)
    path = max(hits, key=os.path.getmtime)
    try:
        trace = X.read_json(path)
    except json.JSONDecodeError:
        X.fail(f"记录文件损坏：{path}")
    if (not isinstance(trace, dict) or trace.get("schema") not in TRACE_SCHEMAS
            or base_session(trace.get("session")) != base_session(session)):
        X.fail(f"这个文件不是本次练习的记录：{path}")
    # 和学习台、粘贴回来的记录走同一个存法：同一份再导入返回第一次的结果；重做的一遍另起编号；对不上的不覆盖原记录
    try:
        X.emit(dict(save_trace(lr, trace), found=path, source="下载的记录文件（逐题完整）"))
    except SaveBusy as e:
        X.fail(f"{e}：过几秒再导入一次")


class RecordError(ValueError):
    """学习记录解不开：message 是说给 AI 听的原因（被截断 / 有字符抄错 / 不是学习记录）。"""


RECORD_RE = re.compile(r"XGR([01])\.(?:([A-Za-z0-9_-]{1,40})~(\d{1,7})~([0-9a-f]{8})~)?([A-Za-z0-9_\-\s]+)")


def record_session(text):
    """学习记录或消息里带的练习编号：新记录的头里有（XGR1.<编号>~…），消息里有「练习编号 p…」。"""
    m = RECORD_RE.search(text or "")
    if m and m.group(2):
        return m.group(2)
    m = re.search(r"练习编号\s*([A-Za-z0-9_-]{1,40})", text or "") or re.search(r"\b(p\d{12}[0-9a-f]{4})\b", text or "")
    return m.group(1) if m else None


def decode_record(text):
    """学习记录 → 逐题记录。没有学习记录返回 None；解不开抛 RecordError（说清楚是截断还是抄错）。

    XGR1.<编号>~<字符数>~<crc32>~<base64url(deflate-raw(JSON))>   现在的页面（带校验，能分出截断和抄错）
    XGR0.<编号>~<字符数>~<crc32>~<base64url(JSON)>                 不支持压缩的浏览器
    XGR1.<base64url(…)> / XGR0.<base64url(…)>                     旧页面（没有校验）
    很长的一串在转抄时可能被折成几行：中间的空白、换行一律去掉。"""
    import base64
    import zlib
    m = RECORD_RE.search(text or "")
    if not m:
        return None
    zipped, session, want_len, want_crc = m.group(1) == "1", m.group(2), m.group(3), m.group(4)
    tries = [re.sub(r"\s+", "", m.group(5))]
    if not want_len:
        first = m.group(5).split()[0] if m.group(5).split() else ""
        if first and first != tries[0]:
            tries.append(first)   # 旧记录后面紧跟着别的英文字：只要第一段
    if want_len:
        got = len(tries[0])
        if got < int(want_len):
            raise RecordError(f"学习记录不完整：应该有 {want_len} 个字符，只收到 {got} 个（消息被截断，或者转抄时漏了）")
        if got > int(want_len):
            raise RecordError(f"学习记录多出了字符：应该有 {want_len} 个，收到 {got} 个（转抄时多抄了或者和别的字连在一起了）")
    err = None
    for body in tries:
        try:
            raw = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
            if zipped:
                raw = zlib.decompress(raw, -15)
        except Exception as e:  # noqa: BLE001
            err = e
            continue
        if want_crc and "%08x" % (zlib.crc32(raw) & 0xFFFFFFFF) != want_crc:
            raise RecordError("学习记录校验不符：字符数对，但有字符在转抄时抄错了")
        try:
            trace = json.loads(raw.decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            err = e
            continue
        if session and isinstance(trace, dict) and trace.get("session") != session:
            raise RecordError("学习记录里的练习编号和记录头上的不一致")
        return trace
    raise RecordError(("学习记录有字符损坏" if want_crc else "学习记录解不开（被截断或者有字符抄错）") + f"：{err}")


def find_saved(lr, session, wait=0.0):
    """自动存档里这套练习存好的记录（学习台把完整记录直接存进 records/，不经过对话）。
    要等存档的几步都做完（.xg-saves 里 done）才算；以前的版本存的只有 JSON，也算。wait 秒内每半秒再看一次；
    时间到了还停在半路（上次中途失败），就用已经存下的 JSON 把没做完的步骤补齐。"""
    if not session or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", session):
        return None
    end = time.time() + max(0.0, wait)
    while True:
        path = _saved_json(lr, session)
        st = save_state(lr, session)
        if path and (st is None or st.get("done")):
            return path
        if time.time() >= end:
            if not path:
                return None
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    save_trace(lr, X.read_json(path))
            except (SaveBusy, SystemExit, json.JSONDecodeError, OSError):
                return None
            return path
        time.sleep(0.5)


def cmd_result(a, lr):
    text = a.text if a.text != "-" else sys.stdin.read()
    if "XGR" in text:
        try:
            trace = decode_record(text)
        except RecordError as e:
            # 很长的记录让 AI 一个字一个字转抄，最容易抄坏：学习台已经把完整记录直接存进了档案，先去那里找
            session = record_session(text)
            path = find_saved(lr, session, a.wait)
            if path:
                X.emit({"ok": True, "source": "自动存档（逐题完整）", "saved": path,
                        "note": f"消息里的学习记录在转抄时坏了（{e}），这份是学习台直接存进档案的完整记录，以它为准",
                        "evaluation": evaluate(X.read_json(path), find_spec(lr, session))})
                return
            hint = (f"先用 practice.py review {session} --wait 30 从自动存档读（学习台会把完整记录直接存进档案，不用转抄）；"
                    if session else "如果消息里有练习编号 p…，用 practice.py review <练习编号> --wait 30 从自动存档读；")
            X.fail(f"{e}。不要再手抄这串字符。{hint}还没有的话，请孩子在完成页点「复制学习记录」，原样粘贴过来")
        if not trace or trace.get("schema") not in TRACE_SCHEMAS:
            X.fail("这不是练习网页的学习记录")
        try:
            X.emit(dict(save_trace(lr, trace), source="学习记录（逐题完整）"))
        except SaveBusy as e:
            X.fail(f"{e}（学习台可能正在存同一份）：过几秒用 practice.py review {trace.get('session')} --wait 30 读")
        return
    a.code = text
    cmd_code(a, lr)


def clean_text(v):
    """记录里落单的半个 emoji（孩子删字只删了一半）写不进 UTF-8 文件：换成 �，别让整份存档失败。"""
    if isinstance(v, str):
        return v.encode("utf-16", "surrogatepass").decode("utf-16", "replace") if re.search("[\ud800-\udfff]", v) else v
    if isinstance(v, list):
        return [clean_text(x) for x in v]
    if isinstance(v, dict):
        return {clean_text(k): clean_text(x) for k, x in v.items()}
    return v


MD_DIR = "练习记录"       # 学习档案/练习记录/<练习编号>.md：给小高老师（和家长）直接读的学习记录，消息里只带这个路径
TYPE_NAME = {"choice": "单选", "multi": "多选", "truefalse": "判断", "fill": "填空", "match": "连线", "order": "排序", "solve": "解答"}


def md_rel(session):
    """学习记录 MD 相对工作空间的路径。练习页按同样的规则写进消息，所以只看练习编号。"""
    return f"学习档案/{MD_DIR}/{session}.md"


def _answer_text(q):
    t, a = q.get("type"), q.get("answer")
    opts = q.get("options") or []
    letter = lambda k: f"{chr(65 + k)}. {opts[k]}" if isinstance(k, int) and 0 <= k < len(opts) else str(k)  # noqa: E731
    if t == "choice":
        return letter(a)
    if t == "multi":
        return "；".join(letter(k) for k in (a or []))
    if t == "truefalse":
        return "对" if a else "错"
    if t == "match":
        return "；".join(f"{x} — {y}" for x, y in (q.get("pairs") or []))
    if t == "order":
        return " → ".join(str(x) for x in (q.get("items") or []))
    if isinstance(a, list):
        return " 或 ".join(str(x) for x in a)
    return "" if a is None else str(a) + (q.get("unit") and not str(a).endswith(q.get("unit")) and f" {q['unit']}" or "")


def _md(v):
    """一行里的文字：换行收成「 / 」，竖线转义（不打乱表格）。"""
    return str(v if v is not None else "").replace("\r", "").replace("\n", " / ").replace("|", "\\|")


def trace_markdown(trace, spec, ev, json_rel=None, others=None):
    """把一份逐题记录写成小高老师直接能读的 Markdown：每问的题目、标准答案、每次作答、提示、用时、过程、操作时间线。"""
    spec = spec or {}
    s = trace.get("summary") or {}
    step = trace.get("step")
    qs = {q.get("qid"): q for q in spec.get("items", [])}
    L = [f"# 学习记录：{spec.get('title') or STEPS.get(step, '练习')}", ""]
    L.append(f"- 练习编号：{trace.get('session')}")
    if others:
        L.append(f"- 第几份：这套练习之前已经交过 {len(others)} 份（练习编号 {'、'.join(others)}，各有自己的记录），"
                 f"这一份是第 {len(others) + 1} 份，成绩只看这一份")
    L.append(f"- 阶段：{STEPS.get(step, step)}（{step}）　知识点 / 单元：{trace.get('node') or '—'}")
    if trace.get("startedAt") or trace.get("finishedAt"):
        L.append(f"- 时间：{trace.get('startedAt') or '?'} — {trace.get('finishedAt') or '?'}")
    L.append(f"- 用时：{ev.get('minutes')} 分钟　看提示：{s.get('hints', 0)} 次")
    total = s.get("total", 0)
    res = f"一次就对 {s.get('firstTryCorrect', 0)}/{total}，最后答对 {s.get('finalCorrect', 0)}/{total}" if total else "没有自动判分的题"
    if s.get("teacher"):
        res += f"；{s['teacher']} 问等老师批改"
    L.append(f"- 结果：{res}")
    if ev.get("rule"):
        verdict = "通过" if ev.get("passed") else ("待老师批改" if ev.get("passed") is None else "没通过")
        if s.get("teacher") and ev.get("passed") is not None:
            verdict = f"自动判分部分{verdict}，还有 {s['teacher']} 问待老师批改"
        L.append(f"- 判定：{verdict}（{ev['rule']}）")
    if json_rel:
        L.append(f"- 完整原始记录（JSON，含全部操作流水）：{json_rel}")
    if not spec.get("items"):
        L += ["", f"> 注意：这套练习的原题文件（学习档案/练习/*{trace.get('session')}.spec.json）找不到，下面没有题干、情境、标准答案和得分点，"
                  "只有孩子的作答。讲评前先问孩子题目，或者找到原题再看。"]
    # 按原题号分组：应用题（apply）先写这一题的情境，再写各问；独立题一题一节。题号用原题的 no，不用展平后的下标
    groups = []
    for k, t in enumerate(trace.get("items") or []):
        if not t:
            continue
        q = qs.get(t.get("qid"), {})
        m = re.fullmatch(r"q(\d+)([a-z]?)", str(t.get("qid") or ""))   # 题号 q3a = 第 3 题第 1 问（旧记录、缺原题文件时靠它）
        no = q.get("no") or t.get("no") or (int(m.group(1)) if m else k + 1)
        if m and m.group(2) and not (q.get("part") or t.get("part")):
            t = dict(t, part=ord(m.group(2)) - 96)
        if groups and groups[-1][0] == no:
            groups[-1][1].append((t, q))
        else:
            groups.append((no, [(t, q)]))
    for no, members in groups:
        t0, q0 = members[0]
        multi = len(members) > 1 or q0.get("part") or t0.get("part")
        if multi:
            L += ["", f"## 第 {no} 题（{len(members)} 问）"]
            scene = q0.get("scene")
            if scene:
                L += ["", f"**情境**：{scene}"]
            elif qs:
                L += ["", "**情境**：（原题文件里这一题没有情境）"]
        for j, (t, q) in enumerate(members, 1):
            typ = t.get("type") or q.get("type")
            n_try = len(t.get("attempts") or [])
            state = ("交给老师批改" if t.get("pending") else "一次就对" if t.get("firstTry")
                     else (f"第 {n_try} 次改对" if n_try > 2 else "第二次改对") if t.get("finalCorrect") else "没答对")
            if multi:
                part = q.get("part") or t.get("part") or j
                L += ["", f"### 第 {no} 题第 {part} 问（{t.get('qid')}，{TYPE_NAME.get(typ, typ or '')}）：{state}", ""]
            else:
                L += ["", f"## 第 {no} 题（{t.get('qid')}，{TYPE_NAME.get(typ, typ or '')}）：{state}", ""]
            if q.get("q"):
                L += [f"**题目**：{q['q']}", ""]
            elif qs:
                L += ["**题目**：（原题文件里没有这道题）", ""]
            if typ in ("choice", "multi") and q.get("options"):
                L += ["**选项**：" + "　".join(f"{chr(65 + i)}. {o}" for i, o in enumerate(q["options"])), ""]
            if q:
                ans = _answer_text(q)
                L += [f"**标准答案**：{ans}" if ans else "**标准答案**：没有标准答案，看过程批改", ""]
            if q.get("hint") and t.get("hints"):
                L += [f"**孩子看过的提示**：{q['hint']}", ""]
            L += ["| 第几次 | 交的时候 | 作答 | 结果 |", "|---|---|---|---|"]
            for i, at in enumerate(t.get("attempts") or []):
                ok = at.get("correct")
                L.append(f"| {i + 1} | {_sec(at.get('t', 0))} | {_md(at.get('answer'))} | {'交给老师' if ok is None else '对' if ok else '错'} |")
            extra = [f"提示 {t.get('hints', 0)} 次", f"用时 {_sec(t.get('timeMs', 0))}"]
            if t.get("awayMs"):
                extra.append(f"中途离开页面 {round(t['awayMs'] / 1000)} 秒")
            if typ in ("fill", "solve") and "keys" in t:
                extra.append(f"改动 {t.get('keys', 0)} 次、删除 {t.get('dels', 0)} 次")
            L += ["", "- " + "；".join(extra)]
            pr = process_of(t)
            if pr:
                if pr.get("flags"):
                    L.append("- 过程特点：" + "；".join(pr["flags"]))
                if pr.get("drafts"):
                    d = pr["drafts"]
                    L.append("- 停住过的内容：" + (f"（前面还有 {len(d) - 12} 次）… → " if len(d) > 12 else "") + " → ".join(_md(x) for x in d[-12:]))
                L.append(f"- 操作时间线：{pr['timeline']}")
            if t.get("work"):
                L += ["", "**孩子写 / 说的过程**（每行一步）：", ""] + [f"> {_md(x)}" for x in t["work"]]
                if t.get("workMath") and t.get("workMath") != t.get("work"):
                    L += ["", "**页面转成的算式**（可能有语音识别错字，按意思读）：", ""] + [f"> {_md(x)}" for x in t["workMath"]]
            if q.get("steps"):
                L += ["", "**参考得分点**：", ""] + [f"{i + 1}. {x}" for i, x in enumerate(q["steps"])]
            if q.get("explain"):
                L += ["", f"**讲解**：{q['explain']}"]
    if ev.get("next") or ev.get("solveHow"):
        L += ["", "## 给小高老师", ""]
        if ev.get("solveHow"):
            L.append(f"- 怎么批改：{ev['solveHow']}")
        if ev.get("next"):
            L.append(f"- 下一步：{ev['next']}")
    return "\n".join(L) + "\n"


def write_markdown(lr, trace, spec, ev, json_path=None, others=None):
    """存档时一并写 学习档案/练习记录/<练习编号>.md。返回绝对路径。"""
    session = str(trace.get("session"))
    path = os.path.join(lr.dir, MD_DIR, f"{session}.md")
    rel = os.path.relpath(json_path, os.path.dirname(lr.dir)) if json_path else None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(trace_markdown(trace, spec, ev, rel, others))
    os.replace(tmp, path)
    return path


SAVE_DIR = ".xg-saves"   # 学习档案/.xg-saves/<练习编号>.json：这套记录存档做到哪一步了（全做完才算存好）、第一次处理的结果
SAVE_STEPS = ("json", "markdown", "evidence", "desk", "mistakes", "diagnosis")   # 后四步改共享文件，在档案锁里做


class SaveBusy(Exception):
    """同一套练习正在别处存档（学习台和 practice.py 同时到）：等一会儿再试，不算记录有问题。"""


def _save_path(lr, session, ext=".json"):
    return os.path.join(lr.dir, SAVE_DIR, session + ext)


@contextlib.contextmanager
def save_lock(lr, session, wait=20.0):
    """同一套练习（连同重做的各遍）同一时间只让一个进程存档：学习台的服务和 AI 跑的 practice.py 可能同时到。"""
    try:
        with X.file_lock(_save_path(lr, base_session(session), ".lock"), wait, busy=f"练习 {session} 正在存档，请稍后再试"):
            yield
    except X.LockBusy as e:
        raise SaveBusy(str(e)) from None


@contextlib.contextmanager
def shared_lock(lr, wait=20.0):
    """几套练习同时存档时，改共享文件（进度、学习台状态、错题本、摸底）排队做，进锁以后重新读最新的。"""
    try:
        with X.archive_lock(lr, wait):
            lr.reload()
            yield
    except X.LockBusy as e:
        raise SaveBusy(str(e)) from None


def save_state(lr, session):
    return X.load_json(_save_path(lr, session)) if os.path.isdir(os.path.join(lr.dir, SAVE_DIR)) else None


def _fingerprint(trace):
    import hashlib
    return hashlib.sha256(json.dumps(trace, sort_keys=True, ensure_ascii=False).encode("utf-8", "surrogatepass")).hexdigest()


def _fps(st):
    """这一遍认哪些指纹：存下来的那份，和交来时的那份（重做的一遍存的时候改了编号，两者不同）。"""
    return set(st.get("fingerprints") or []) | ({st["fingerprint"]} if st.get("fingerprint") else set())


def _record_path(lr, trace, session):
    short = re.sub(r"[^A-Za-z0-9_]", "", re.sub(r"^[a-z]+_", "", trace.get("node") or "diagnose"))[:60] or "diagnose"
    step = trace.get("step") if trace.get("step") in STEPS else "practice"
    return os.path.join(lr.records_dir, f"xg-{short}-{step}-{session}.json")


def _saved_json(lr, session):
    hits = [h for h in X.glob_in(lr.records_dir, f"*{session}.json") if h.endswith(f"-{session}.json")]
    return max(hits, key=os.path.getmtime) if hits else None


def attempt_sessions(lr, base):
    """这套练习存过的各遍：原编号、<原编号>-2、-3…（按遍数排）。"""
    found = set()
    if save_state(lr, base) or _saved_json(lr, base):
        found.add(base)
    pat = re.compile(re.escape(base) + r"-(\d{1,3})")
    for h in X.glob_in(os.path.join(lr.dir, SAVE_DIR), f"{base}-*.json") + X.glob_in(lr.records_dir, f"*-{base}-*.json"):
        m = pat.search(os.path.basename(h)[:-5])
        if m and os.path.basename(h)[:-5].endswith(m.group(0)):
            found.add(m.group(0))
    return sorted(found, key=lambda x: 1 if x == base else int(x.rsplit("-", 1)[1]))


def attempt_no(session):
    m = re.search(r"-(\d{1,3})$", str(session or ""))
    return int(m.group(1)) if m else 1


def attempts_brief(lr, base, skip=None):
    """各遍的简况（给小高老师对照孩子消息里的成绩）。"""
    out = []
    for s in attempt_sessions(lr, base):
        path = _saved_json(lr, s)
        if s == skip or not path:
            continue
        try:
            sm = X.read_json(path).get("summary") or {}
        except (json.JSONDecodeError, OSError):
            continue
        n = sm.get("total", 0)
        out.append({"session": s, "attempt": attempt_no(s), "saved": path, "markdown": os.path.join(lr.dir, MD_DIR, f"{s}.md"),
                    "result": f"一次就对 {sm.get('firstTryCorrect', 0)}/{n}，最后答对 {sm.get('finalCorrect', 0)}/{n}" if n else "没有自动判分的题",
                    "done": bool((save_state(lr, s) or {"done": True}).get("done"))})
    return out


def check_trace(trace, spec):
    """一份记录能不能存：有题、题号对得上原题、阶段和知识点对得上、题量对、统计和逐题一致。返回问题列表（空 = 没问题）。"""
    items = trace.get("items")
    if not isinstance(items, list) or not [t for t in items if t]:
        return ["里面一道题也没有"]
    got = [t for t in items if t]
    probs = []
    if any(not isinstance(t, dict) or not t.get("qid") for t in got):
        return ["有的题没有题号"]
    qids = [t["qid"] for t in got]
    if len(set(qids)) != len(qids):
        probs.append("题号有重复")
    if spec and spec.get("items"):
        want = [q.get("qid") for q in spec["items"]]
        extra = [q for q in qids if q not in want]
        if extra:
            probs.append(f"题号 {'、'.join(extra[:5])} 不在这套练习里")
        if len(got) != len(want):
            probs.append(f"题量不对：这套练习有 {len(want)} 问，记录里只有 {len(got)} 问")
        for k, name in (("step", "阶段"), ("node", "知识点 / 单元")):
            if spec.get(k) and trace.get(k) != spec.get(k):
                probs.append(f"{name}对不上（记录写的 {trace.get(k)}，这套练习是 {spec.get(k)}）")
    sm = trace.get("summary")
    if isinstance(sm, dict):
        scored = [t for t in got if not t.get("pending")]
        for key, n in (("total", len(scored)), ("firstTryCorrect", sum(1 for t in scored if t.get("firstTry"))),
                       ("finalCorrect", sum(1 for t in scored if t.get("finalCorrect")))):
            if key in sm and sm[key] != n:
                probs.append(f"统计对不上逐题（{key} 写的 {sm[key]}，逐题算出来 {n}）")
        if "byNode" in sm and sm["byNode"] != by_node(got):
            probs.append("分知识点的统计对不上逐题")
    elif trace.get("step") == "diagnose":
        probs.append("摸底记录没有统计")
    return probs


def by_node(items):
    """按逐题重算分知识点统计（和页面 summarize 同一个算法）。"""
    out = {}
    for t in items:
        if not t or t.get("pending"):
            continue
        # 卷子错题可能没有图谱编号。页面以 null 为对象键，存成 JSON 后对应字符串 "null"。
        node = t.get("node")
        b = out.setdefault("null" if node is None else node, {"total": 0, "firstTry": 0, "final": 0})
        b["total"] += 1
        b["firstTry"] += 1 if t.get("firstTry") else 0
        b["final"] += 1 if t.get("finalCorrect") else 0
    return out


def fill_summary(trace):
    """统计缺了的项按逐题补上（整个统计为空时不会把 3/5 读成 0%，缺分知识点统计的摸底也能写进档案）。写了的项不动，由 check_trace 核对。"""
    got = [t for t in trace.get("items") or [] if isinstance(t, dict)]
    if not got:
        return trace
    sm = dict(trace.get("summary") or {}) if isinstance(trace.get("summary"), dict) else {}
    scored = [t for t in got if not t.get("pending")]
    want = {"total": len(scored), "firstTryCorrect": sum(1 for t in scored if t.get("firstTry")),
            "finalCorrect": sum(1 for t in scored if t.get("finalCorrect")), "byNode": by_node(got),
            "hints": sum(int(t.get("hints") or 0) for t in got), "durationMs": sum(int(t.get("timeMs") or 0) for t in got)}
    if len(got) > len(scored):
        want["teacher"] = len(got) - len(scored)
    missing = {k: v for k, v in want.items() if k not in sm}
    return dict(trace, summary=dict(sm, **missing)) if missing else trace


def _opened_path(lr, base):
    return _save_path(lr, base, ".opened.json")


def reserved_sessions(lr, base):
    return [o.get("session") for o in (X.load_json(_opened_path(lr, base)) or {}).get("opened", [])]


def reserve_attempt(lr, session, taken=()):
    """打开一套练习时先定好这一次作答的编号，并记下来（.xg-saves/<原编号>.opened.json）：
    第一次打开用原编号；之后再打开（存过、别的窗口已经开着、学习台手上有没存好的），用 <原编号>-2、-3…
    这样两个窗口先后打开同一套，各自的消息、讲评 MD 指向各自那一份。"""
    base = base_session(session)
    with save_lock(lr, base, 10):
        used = set(attempt_sessions(lr, base)) | set(reserved_sessions(lr, base)) | {x for x in taken or () if isinstance(x, str)}
        got, n = base, 2
        if got in used:
            while f"{base}-{n}" in used:
                n += 1
            got = f"{base}-{n}"
        d = X.load_json(_opened_path(lr, base)) or {}
        d["opened"] = (d.get("opened") or [])[-99:] + [{"session": got, "at": time.time(), "archiveId": X.archive_id(lr)}]
        X.save_json(_opened_path(lr, base), d)
    return got


def stash_conflict(lr, session, trace):
    """和已存记录冲突的那份另存起来，不覆盖原记录、也不丢。"""
    path = os.path.join(lr.dir, SAVE_DIR, "冲突", f"{session}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}.json")
    X.save_json(path, trace)
    return os.path.relpath(path, os.path.dirname(lr.dir))


def _is_retake(trace, old):
    """同一编号、不同内容：开始时间不一样，是孩子把这套重做了一遍（不是同一遍的记录被改坏）。"""
    a, b = trace.get("startedAt"), (old or {}).get("startedAt")
    return bool(a and b and a != b)


def save_trace(lr, trace, lock_wait=20.0):
    """把一份逐题记录存进 records/ 并评价。学习台交来的（mcp_server.py）、粘贴回来的（result）、下载文件导入的（collect）、
    review 补齐都走这里。

    存档分几步：原始 JSON → 讲评 MD → 关卡证据 → 学习台收尾 → 错题本 → 摸底写进档案。每做完一步记在 .xg-saves/<编号>.json，
    全做完才标 done（review 等的就是它）。中途失败，同一份记录再来时接着做没做完的步骤；已经做完的同一份记录再来，
    返回第一次处理的结果（错题本收了哪几道、摸底写了什么）。
    同一编号、内容不一样：开始时间不一样的是重做的一遍，另起编号 <原编号>-2、-3… 存（第一遍不动）；
    开始时间一样（同一遍被改坏了）或者对不上题的，不覆盖原记录，另存到 .xg-saves/冲突/ 并报错。
    进度、学习台状态、错题本、摸底几套练习共用：在档案锁里重新读、再改，几套同时存也不会互相盖掉。"""
    trace = clean_text(trace)
    session = str(trace.get("session") or "unknown")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", session):
        X.fail("学习记录里的练习编号不对")
    base = base_session(session)
    fp = _fingerprint(trace)   # 认「同一份」用交来时的样子；存下来的那份补全了统计
    trace = fill_summary(trace)
    try:
        with X.workspace_guard(lr.dir, wait=lock_wait):
            lr.fresh()   # 进锁以后按磁盘重读：档案可能刚被整个换掉
            spec = find_spec(lr, session)
            verify_origin(lr, trace, spec, session, fp)   # 写任何文件之前
            with save_lock(lr, base, lock_wait):
                return _save_locked(lr, trace, session, base, spec, fp, lock_wait)
    except X.LockBusy as e:
        raise SaveBusy(str(e)) from None


def _known_copy(lr, session, fp):
    """这个档案里已经存过这一份（按内容指纹）：原题文件丢了的旧练习，还可以重读、补讲评。"""
    for s in dict.fromkeys(attempt_sessions(lr, base_session(session)) + [session]):
        st = save_state(lr, s)
        if st and fp in _fps(st):
            return True
        p = _saved_json(lr, s)
        try:
            if p and _fingerprint(clean_text(X.read_json(p))) == fp:
                return True
        except (json.JSONDecodeError, OSError):
            pass
    return False


def verify_origin(lr, trace, spec, session, fp):
    """存档前先确认这份作答是这个学习档案的。路径、练习编号、找到同名的题都单独证明不了归属：
    作答记录带着出题时的档案身份（archiveId）就和现在的档案比；原题也带着就也比；
    都没带（1.7.0 及更早的页面），要有这个档案里出过的原题，或者这里已经存过的同一份。对不上就不存，什么文件都不写。"""
    if not lr.exists:
        X.fail("还没有学习档案：这份学习记录没有地方存")
    cur = X.archive_id(lr)
    rid, sid = trace.get("archiveId"), (spec or {}).get("archiveId")
    if rid and rid != cur:
        X.fail(f"这份学习记录（练习编号 {session}）是另一个学习档案出的练习，不是现在这个档案的：没有存。"
               "可能是重新建过档、换了孩子，或者粘贴了别人的记录")
    if sid and sid != cur:
        X.fail(f"练习 {session} 的原题属于另一个学习档案：没有存")
    if spec is None and not _known_copy(lr, session, fp):
        X.fail(f"这个学习档案里没有出过这套练习（练习编号 {session}），也没有存过这份记录：没有存。"
               "可能是别的孩子、别的档案的学习记录；是这个孩子的就请小高老师重新出题")


def _save_locked(lr, trace, session, base, spec, fp, lock_wait):
    target, st = None, None
    for s in dict.fromkeys(attempt_sessions(lr, base) + [session]):
        cand = save_state(lr, s)
        if cand and fp in _fps(cand):
            target, st = s, cand   # 同一份记录（哪一遍都算）：接着做没做完的步骤，或者返回第一次的结果
            break
    if target is None:
        old_path = _saved_json(lr, session)
        try:
            old = X.read_json(old_path) if old_path else None
        except (json.JSONDecodeError, OSError):
            old = None   # 上次写到一半坏了：当作没存过
        cand = save_state(lr, session)
        if old is not None and cand is None and _fingerprint(clean_text(old)) == fp:
            # 以前的版本存的同一份：当时已经全部处理过
            target, st = session, {"session": session, "fingerprint": fp, "steps": list(SAVE_STEPS), "done": True, "out": {}, "legacy": True}
            if old.get("step") == "diagnose" and lr.exists:
                # 以前的版本存的摸底（1.7.0 用下载文件导入的只存了记录、没写进度）：只重做「摸底」这一步，按凭据校正，不重复收错题、加证据
                st.update(steps=[x for x in SAVE_STEPS if x != "diagnosis"], done=False)
        elif old is None:
            target = session
        else:
            probs = check_trace(trace, spec)
            if probs or not _is_retake(trace, old):
                keep = stash_conflict(lr, session, trace)
                why = probs or ["和已经存好的那份内容不一样，开始时间却一样（不是重做的一遍）"]
                X.fail(f"练习 {session} 已经有一份存好的记录；这一份{'；'.join(why)}，没有覆盖原记录（这一份另存在 {keep}）")
            used = set(attempt_sessions(lr, base)) | set(reserved_sessions(lr, base)) | {session}
            n = 2
            while f"{base}-{n}" in used or save_state(lr, f"{base}-{n}"):
                n += 1
            target = f"{base}-{n}"
        if st is None:
            if target != session:
                trace = dict(trace, session=target, attemptOf=base, attempt=attempt_no(target))
            probs = check_trace(trace, spec)
            if probs:
                X.fail("这份学习记录对不上这套练习：" + "；".join(probs) + "。没有存档")
            st = {"session": target, "fingerprint": _fingerprint(trace), "fingerprints": sorted({fp, _fingerprint(trace)}),
                  "steps": [], "done": False, "out": {}, "startedAt": time.time()}
            if target != base:
                st["out"].update(attemptOf=base, attempt=attempt_no(target))
    elif trace.get("session") != target:
        trace = dict(trace, session=target, attemptOf=base, attempt=attempt_no(target))
    repeat = bool(st.get("done"))
    dest = _record_path(lr, trace, target)
    os.makedirs(lr.records_dir, exist_ok=True)

    def mark(name):
        st["steps"] = [x for x in st.get("steps", []) if x != name] + [name]
        X.save_json(_save_path(lr, target), st)

    X.save_json(_save_path(lr, target), st)   # 先记下「开始存了」：review 看到 JSON 也会等到 done
    done = set(st.get("steps") or [])
    step = trace.get("step") if trace.get("step") in STEPS else "practice"
    ev = evaluate(trace, spec)
    md = os.path.join(lr.dir, MD_DIR, f"{target}.md")
    if "json" not in done or not os.path.exists(dest):
        X.save_json(dest, trace)
        mark("json")
    if "markdown" not in done or not os.path.exists(md):
        md = write_markdown(lr, trace, spec, ev, dest, others=[x for x in attempt_sessions(lr, base) if x != target])
        mark("markdown")
    shared = [x for x in ("evidence", "desk", "mistakes", "diagnosis") if x not in done]
    refresh = False
    if shared:
        with shared_lock(lr, lock_wait):
            if "evidence" in shared:
                rel = "records/" + os.path.basename(dest)
                # 消错题整卷的 node 只用于标识练习，不能拿它锁住第一个知识点上次的摸底状态。
                learned = step not in ("diagnose", "redo") and (step != "skip" or ev.get("passed"))
                if learned and trace.get("node") and lr.exists and trace["node"] in lr.progress["items"]:
                    if X.add_evidence(lr.progress["items"][trace["node"]], rel):
                        lr.save()
                mark("evidence")
            if "desk" in shared:
                note_desk_result(lr, target, trace.get("node"), ev.get("passed"), also=[session],
                                 since=max([t for t in (_opened_at(lr, target), _opened_at(lr, session)) if t] or [_epoch(trace.get("startedAt"))],
                                           key=lambda t: t or 0))
                mark("desk")
            if "mistakes" in shared:
                notes = mistake_notes(lr, trace, spec, refresh=False)
                refresh = bool(notes)
                st["out"].update(notes)
                mark("mistakes")
            if "diagnosis" in shared:
                if step == "diagnose" and lr.exists:
                    rows, others = reconcile_diagnosis_locked(lr, incoming=trace)
                    st["out"]["diagnosisApplied"] = rows
                    if others:
                        st["out"]["diagnosisReconciled"] = others
                mark("diagnosis")
    if lr.exists and lr.progress.get("diagnosisMigrationVersion") != _diag_migration():
        # 以前的版本建的档：存任何一份记录时把各册的摸底按凭据校正一次（1.7.0 导入了没算进度的摸底在这里补上）
        with shared_lock(lr, lock_wait):
            if lr.progress.get("diagnosisMigrationVersion") != _diag_migration():
                _, others = reconcile_diagnosis_locked(lr)
                if others:
                    st["out"]["diagnosisReconciled"] = others
                    X.save_json(_save_path(lr, target), st)
    if refresh:
        M.refresh(lr)   # 重建网页版地图里的错题本：慢，放在档案锁外面
    if not st.get("done"):
        st["done"], st["doneAt"] = True, time.time()
        X.save_json(_save_path(lr, target), st)
    out = dict({"ok": True, "session": target, "saved": dest, "markdown": md, "evaluation": ev}, **(st.get("out") or {}))
    others = attempts_brief(lr, base, skip=target)
    if others:
        out["note"] = (f"这套练习不止交了一份：这一份是练习编号 {target}，其他几份的记录没动。"
                       f"讲评读这一份的 markdown，不要和其他几份的成绩混在一起")
        out["otherAttempts"] = others
    if repeat:
        out["repeat"] = "这份记录之前已经存过，下面是第一次处理的结果（错题本、摸底没有重复记）"
    return out


def mistake_notes(lr, trace, spec, refresh=True):
    """错题本：第一次答错的题收进来；消错题的练习按错题判能不能消。重复保存同一份记录不会重复收。"""
    if not lr.exists:
        return {}
    if trace.get("step") == "redo":
        r = M.apply_redo(lr, trace, spec)
        if r and refresh:
            M.refresh(lr)
        return {"mistakes": {"redo": r, "next": "告诉孩子哪几道错题可以消了（他自己在错题本里点「消掉」，也可以再练一组）；"
                                                "没过的讲一讲错在哪，错因要改就用 mistakes.py cause"}} if r else {}
    added = M.collect_from_trace(lr, trace, spec)
    if not added:
        return {}
    if refresh:
        M.refresh(lr)
    return {"mistakes": {"added": added,
                         "next": "这些题收进了错题本。讲评时先问孩子当时怎么想的，再用 mistakes.py cause 写错因和一句依据"
                                 "（审题不清 / 概念误解 / 思路错误 / 方法不对 / 计算粗心 / 未思考）。已经初判过的看一眼对不对"}}


def _epoch(iso):
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def _opened_at(lr, session):
    """这一份作答接手的最近一次推送：打开的时间（reserve_attempt 记的），没做完时又推了一次、学习台接着用原页面的，
    记的是那次推送的时间（note_took）。"""
    hit = [max(o.get("at") or 0, o.get("took") or 0) for o in (X.load_json(_opened_path(lr, base_session(session))) or {}).get("opened", [])
           if o.get("session") == session]
    return hit[-1] if hit else None


def note_took(lr, session, at):
    """学习台：这一份作答（session）没做完时，同一套又推了一次（推送时间 at），孩子接着在原来那一页做。
    记在 .xg-saves/<原编号>.opened.json 里这一份的 took 上，交卷时连那次推送一起收掉（不然交完重开学习台又弹一份空白的）。"""
    base = base_session(session)
    d = X.load_json(_opened_path(lr, base)) or {}
    hit = [o for o in d.get("opened") or [] if o.get("session") == session]
    if hit and (hit[-1].get("took") or 0) >= at:
        return
    with save_lock(lr, base, 3):
        d = X.load_json(_opened_path(lr, base)) or {}
        opened = d.get("opened") or []
        hit = [o for o in opened if o.get("session") == session]
        if hit:
            hit[-1]["took"] = max(hit[-1].get("took") or 0, at)
        else:
            opened = opened[-99:] + [{"session": session, "at": at, "took": at}]   # 1.7.0 打开的页面：没有预留记录
        d["opened"] = opened
        X.save_json(_opened_path(lr, base), d)


def note_desk_result(lr, session, node, passed, also=(), since=None):
    """这一份作答批改完了：记下过没过——学习台上那一关的「批改中」据此收尾
    （没过：停转、提示「这次没过」；过了：等小高老师记新状态、星星落下）。学习台的状态在 学习档案/.xg-desk.json（mcp_server.py 也写）。
    结果只记在这一份作答自己的编号下（also 只放页面等的那个编号，存档另起编号时用）：两个窗口同时做同一套，
    第二份的成绩不会写到第一份头上。待做任务按原编号和推送时间收：这一份是在那次推送之后打开的才算做完了它，
    更晚的新推送不会被旧作答清掉（since 是这一份打开 / 开始的时间，不知道就照旧收）。"""
    path = os.path.join(lr.dir, ".xg-desk.json")
    if not os.path.isdir(lr.dir):
        return
    st = X.load_json(path) or {}
    names = list(dict.fromkeys([session, *[x for x in also if x]]))
    p = st.get("pending") or {}
    if p and base_session(p.get("session")) == base_session(session) and (since is None or since >= p.get("at", 0)):
        st["pending"] = None
    st["done"] = [s for s in (st.get("done") or []) if s not in names][-49:] + names
    res = st.get("results") or {}
    for n in names:
        res[n] = {"node": node, "passed": passed, "at": time.time(), "savedAs": session}
    st["results"] = dict(sorted(res.items(), key=lambda kv: kv[1].get("at", 0))[-20:])   # 只留最近 20 套
    X.save_json(path, st)


def _diag_migration():
    import learner as L  # noqa: E402
    return L.DIAG_MIGRATION


def _utc(iso):
    """作答开始时间按 UTC 比（不同时区写法的字符串不能直接比）。没写时区的当 UTC。认不出回 None。"""
    try:
        t = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


def _diag_candidates(lr, incoming=None):
    """这个档案里能当摸底依据的记录：records/ 里的摸底（含 1.7.0 没有存档步骤记录的、已经存完的）和正在存的这一份。
    要有这个档案里的原题、逐题对得上原题、带档案身份的要是这个档案的；别的进程正在存、还没存完的不算。
    按开始作答的时间排先后；没写开始时间的（更早的页面、AI 手写的记录）用做完的时间，再没有就用送到的时间（文件的修改时间）。
    返回 (候选, 说不清的编号)。"""
    cur = X.archive_id(lr)
    raw, arrived = {}, {}
    for path in X.glob_in(lr.records_dir, "*-diagnose-*.json"):
        try:
            t = X.read_json(path)
        except (json.JSONDecodeError, OSError):
            continue
        s = str(t.get("session") or "")
        st = save_state(lr, s)
        if t.get("step") == "diagnose" and s and not (st and not st.get("done")):
            raw[s] = t
            arrived[s] = datetime.fromtimestamp(os.path.getmtime(path), timezone.utc)
    if incoming is not None:
        raw[str(incoming.get("session"))] = incoming
        arrived.setdefault(str(incoming.get("session")), datetime.now(timezone.utc))
    out, doubtful = [], []
    for s, t in raw.items():
        t = fill_summary(clean_text(t))
        spec = find_spec(lr, s)
        when = _utc(t.get("startedAt")) or _utc(t.get("finishedAt")) or arrived.get(s)
        if (t.get("archiveId") and t["archiveId"] != cur) or spec is None or (spec.get("archiveId") and spec["archiveId"] != cur) \
                or check_trace(t, spec):
            doubtful.append(s)
            continue
        out.append({"trace": t, "spec": spec, "session": s, "at": when, "fp": _fingerprint(t),
                    "books": sorted({X.book_of(it.get("node")) for it in t.get("items") or [] if isinstance(it, dict) and it.get("node")})})
    return out, doubtful


def scope_errors(spec):
    """题目 JSON 里的 diagnosisScope（只测某几个单元的摸底，比如连跳时只测一个单元）格式对不对。"""
    s = spec.get("diagnosisScope")
    if s is None:
        return []
    ok = (isinstance(s, dict) and s.get("kind", "units") == "units"
          and all(isinstance(s.get(k), int) and not isinstance(s.get(k), bool) and 1 <= s[k] <= 99 for k in ("fromUnit", "uptoUnit"))
          and s["fromUnit"] <= s["uptoUnit"] and (s.get("book") is None or isinstance(s.get("book"), str)))
    if not ok or spec.get("step") != "diagnose":
        return ['diagnosisScope 只给摸底用，写成 {"kind": "units", "fromUnit": 8, "uptoUnit": 8}（第几到第几单元，可以加 "book" 指定哪一册）']
    return []


def diagnosis_scopes(lr, spec):
    """摸底的适用范围在出题时定下来，每册一份，存进原题：交卷时这一科学到第几单元可能已经改了（改成第 0 单元、换了学期、从头学），
    不能拿交卷时的单元、更不能拿「整册」代替。题目 JSON 写了 diagnosisScope（只测某几个单元）就按它；
    没写就是这一册已经学过的单元：现在学的这一册是第 1–学到的单元，以前的册整册，以后的册（预习）没有。"""
    ask = spec.get("diagnosisScope") if isinstance(spec.get("diagnosisScope"), dict) else None
    out = {}
    for b in sorted({X.book_of(it["node"]) for it in spec.get("items") or [] if isinstance(it, dict) and it.get("node")}):
        if ask and (not ask.get("book") or ask["book"] == b):
            out[b] = {"kind": "units", "fromUnit": ask["fromUnit"], "uptoUnit": ask["uptoUnit"], "given": True}
        else:
            out[b] = {"kind": "units", "fromUnit": 1, "uptoUnit": _learned_unit(lr, b)}
    return out


def _learned_unit(lr, book):
    """现在这个档案里这一册学到第几单元：现在学的这一册按档案，以前的册 99（整册），以后的册 0。"""
    g = X.Graph(X.subject_of(book))
    info = ((lr.profile or {}).get("subjects") or {}).get(g.subject) or {}
    cur = info.get("book")
    if cur == book:
        return int(info.get("unit") or 0)
    if cur in g.book and book in g.book:
        return 99 if g.order(book) < g.order(cur) else 0
    return 99


def _scope_of(lr, spec, book):
    """这份摸底在这一册适用第几到第几单元。出题时定下的为准；以前的版本出的题没记，按现在的档案推（学到第 0 单元就是一个都没学，不当整册）。"""
    s = ((spec or {}).get("diagnosisScopes") or {}).get(book)
    if isinstance(s, dict) and isinstance(s.get("uptoUnit"), int):
        return max(1, int(s.get("fromUnit") or 1)), s["uptoUnit"]
    return 1, _learned_unit(lr, book)


def _with_scope(lr, c, book):
    """候选摸底在这一册的范围（第几到第几单元）、直接考到的知识点（tested）、其中答错的、问了几个知识点。"""
    if "failed" in c:   # 凭据里记着、记录文件已经不在的那份
        return c
    ev = evaluate(c["trace"], c["spec"])
    failed = sorted({n for n in ev.get("failedNodes") or [] if X.book_of(n) == book})
    tested = sorted({n for n in list(ev.get("knownNodes") or []) + failed if X.book_of(n) == book})
    lo, hi = _scope_of(lr, c["spec"], book)
    return dict(c, failed=failed, tested=tested, asked=len(tested), lo=lo, hi=hi)


def _stored_parts(now, book):
    """progress.json 里这一册记着的几份摸底（diagnosisByBook[book].parts）。1.7.1 测试版只记一份（没有 parts），按它的范围补成一份。"""
    if isinstance(now.get("parts"), list):
        return now["parts"]
    if not now.get("session"):
        return []
    sc, res = now.get("scope") or {}, now.get("result") or {}
    return [{"session": now["session"], "startedAt": now.get("startedAt"), "fingerprint": now.get("fingerprint"),
             "fromUnit": int(sc.get("fromUnit") or 1), "uptoUnit": int(sc.get("uptoUnit") or 0), "units": None,
             "failed": list(res.get("needLearn") or []) + list(res.get("reviewSuggested") or []), "direct": None, "result": res}]


def _book_plan(g, book, cs):
    """每个单元归测过它的、开始作答最晚的那份摸底；每个直接考到的知识点归最近一次考它的那份。
    返回 [(摸底, 它管的单元, 归它的直接作答)]，按作答先后排；单元和直接作答都不归它的那份不算（全被更晚的盖过了）。
    直接作答归它、但答对的知识点不在任何测过的单元里的不算数（还没学的单元只记答错的）。只看作答时间，先后交哪份结果都一样。"""
    import learner as L  # noqa: E402
    m = g.book_map(book)
    units_of = L.book_units(m, book)
    order = sorted(cs, key=lambda c: (c["at"], c["session"]))
    winner = {}
    for u in sorted({ch["order"] for ch in m["chapters"]}):
        for c in order:
            if c["lo"] <= u <= c["hi"]:
                winner[u] = c
    latest = {}
    for c in order:
        for n in set(c.get("tested") or []) | set(c["failed"]):
            latest[n] = c
    plan = []
    for c in order:
        units = sorted(u for u, w in winner.items() if w is c)
        owned = sorted(n for n, w in latest.items() if w is c and (n in c["failed"] or units_of.get(n, set()) & set(winner)))
        if units or owned:
            plan.append((c, units, owned))
    return plan


def _sig(parts):
    return [(p[0], p[1], list(p[2]) if p[2] is not None else None, list(p[3]) if p[3] is not None else None) for p in parts]


def _apply_plan(lr, g, book, plan, cur):
    """按计划把这一册的几份摸底合并进进度，同时记下这一册现在采用的是哪几份、各管哪几个单元（diagnosisByBook，同一次写盘）。"""
    import learner as L  # noqa: E402  learner 会 import 别的脚本，用到时再导入
    r = L.apply_parts(lr, g, book, [{"units": units, "failed": c["failed"], "tested": c.get("tested") or c["failed"],
                                     "note": L.diagnosis_note(g, book, c["lo"], c["hi"])} for c, units, _ in plan])
    covered = sorted({u for _, units, _ in plan for u in units})
    L.mark_subject_diagnosed(lr, g, book, covered)
    known = L.known_in_book(lr, book)
    parts = [{"session": c["session"], "startedAt": c.get("startedAt") or (c.get("trace") or {}).get("startedAt") or c["at"].isoformat(),
              "fingerprint": c["fp"],
              "archiveId": cur, "fromUnit": c["lo"], "uptoUnit": c["hi"], "units": units, "failed": c["failed"],
              "tested": c.get("tested") or c["failed"], "direct": owned,
              "result": {"needLearn": x["needLearn"], "reviewSuggested": x["reviewSuggested"]}}
             for (c, units, owned), x in zip(plan, r["parts"])]
    last = parts[-1] if parts else {}
    lr.progress.setdefault("diagnosisByBook", {})[book] = {
        "archiveId": cur, "session": last.get("session"), "startedAt": last.get("startedAt"), "fingerprint": last.get("fingerprint"),
        "scope": {"kind": "units", "fromUnit": last.get("fromUnit"), "uptoUnit": last.get("uptoUnit")},
        "algorithmVersion": L.DIAG_ALGO, "covered": covered, "parts": parts,
        "result": {"markedKnown": known, "needLearn": r["needLearn"], "reviewSuggested": r["reviewSuggested"]}}
    lr.save()
    L.refresh_maps(lr, [g.subject])
    return r, parts, known


def _row(lr, g, book, c, part, known, changed=None, unchanged=False):
    """这一份摸底在这一册的结果。part：凭据里它那一份（管的单元、需要学、建议复习）。"""
    units = part.get("units") if part else []
    tested = sorted(ch["order"] for ch in g.book_map(book)["chapters"] if c["lo"] <= ch["order"] <= c["hi"])
    res = (part or {}).get("result") or {}
    row = {"book": book, "fromUnit": c["lo"], "uptoUnit": c["hi"], "units": units, "markedKnown": known,
           "needLearn": res.get("needLearn") or [], "reviewSuggested": res.get("reviewSuggested") or []}
    if changed is not None:
        row.update(changed=changed, failRate=round(len(c["failed"]) / max(1, c["asked"]), 2) if c.get("asked") else None,
                   next=X.frontier(g, lr, lr.current_book(g.subject) or book, 3))
    if unchanged:
        row["unchanged"] = "这一册现在采用的就是这份摸底，进度没有变"
    later = [u for u in tested if units is not None and u not in units]
    if later:
        row["supersededUnits"] = later
        row["note"] = "第 " + "、".join(map(str, later)) + " 单元有更晚做的摸底，按那次算；别的单元按这一份"
    return row


def _repair_subject(lr, g, book, covered):
    """这一册现在采用的摸底已经写进进度（凭据对得上），但上次写到一半断了、这一科「已摸底」的标记没写上：按凭据补上，刷新地图。
    不重写知识点、不加历史。补了返回 True。"""
    import learner as L  # noqa: E402
    if not L.mark_subject_diagnosed(lr, g, book, covered):
        return False
    lr.save()
    L.refresh_maps(lr, [g.subject])
    return True


def _unlink_failed_skips(lr, archive):
    """旧版把没过的跳关也挂成学习证据。只解除核实过的关联，保留原始作答、讲评、错题和其他证据。"""
    for path in X.glob_in(lr.records_dir, "xg-*-skip-*.json"):
        try:
            t = X.read_json(path)
            if not isinstance(t, dict) or t.get("step") != "skip" or (t.get("archiveId") and t["archiveId"] != archive):
                continue
            item = lr.progress["items"].get(t.get("node"))
            link = "records/" + os.path.basename(path)
            if not item or link not in (item.get("evidence") or []):
                continue
            t = fill_summary(t)
            if check_trace(t, None) or evaluate(t, None).get("passed") is not False:
                continue
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            continue   # 旧记录无法核实，原样保留
        item["evidence"] = [e for e in item["evidence"] if e != link]


def reconcile_diagnosis_locked(lr, incoming=None):
    """按单元合并这一册的几份有效摸底：每个单元取测过它的、开始作答最晚的那份（不按到达顺序）；
    互不重叠的专项摸底（只测第 1 单元、只测第 8 单元）都算数，重叠的单元才比作答时间。常规存摸底和升级校正共用这一个入口，在档案锁里调用。
    1. 找出这个档案里的有效摸底（_diag_candidates），加上凭据里记着、记录文件已经不在的；
    2. 排出每个单元归哪一份（_book_plan），和 progress.json 的 diagnosisByBook 里记着的比（编号 + 内容指纹 + 管的单元）；
    3. 不一样才合并：只改建档预估和以前摸底推断的知识点（learner.merge_node），真学过的、人工设的不动；
    4. 知识点进度和「这一册现在采用哪几份、各管哪几个单元」一起写进 progress.json，一次写盘。中途断了，再来时按凭据判断，不会重复改。
    还没校正过的旧档（diagnosisMigrationVersion 不对）一次把所有册都对一遍，之后只对正在存的这一份涉及的册。
    返回 (这一份每册的结果, 顺带校正了的别的册)。"""
    import learner as L  # noqa: E402
    cur = X.archive_id(lr)
    migrate = lr.progress.get("diagnosisMigrationVersion") != L.DIAG_MIGRATION
    if migrate:
        # 第一次校正前把原来的进度另存一份，校错了也能找回
        X.save_json(os.path.join(lr.dir, SAVE_DIR, f"progress-校正前-{datetime.now().strftime('%Y%m%d%H%M%S')}.json"), lr.progress)
        # 旧版自动存档后再用 set 确认时会挂两次同一文件。按路径保留首次引用，重做的不同记录都保留。
        for group in ("items", "units"):
            for entry in (lr.progress.get(group) or {}).values():
                links = entry.get("evidence")
                if isinstance(links, list) and len(links) > 1 and all(isinstance(e, str) for e in links):
                    entry["evidence"] = list(dict.fromkeys(links))
        _unlink_failed_skips(lr, cur)
    cands, doubtful = _diag_candidates(lr, incoming)
    mine = next((c for c in cands if incoming is not None and c["session"] == str(incoming.get("session"))), None)
    books = sorted({b for c in cands for b in c["books"]}) if migrate else (mine["books"] if mine else [])
    live = lr.progress.get("diagnosisByBook") or {}
    rows, others = [], []
    for book in books:
        g = X.Graph(X.subject_of(book))
        cs = [_with_scope(lr, c, book) for c in cands if book in c["books"]]
        if not cs:
            continue
        now = live.get(book) or {}
        stored = _stored_parts(now, book)
        known_ids = {c["session"] for c in cs} | set(doubtful)
        for p in stored:   # 凭据里记着、记录文件已经不在的那份照样算数
            at = _utc(p.get("startedAt"))
            if p.get("session") and p["session"] not in known_ids and at:
                cs.append({"session": p["session"], "fp": p.get("fingerprint"), "at": at, "startedAt": p.get("startedAt"),
                           "failed": list(p.get("failed") or []), "tested": list(p.get("tested") or p.get("failed") or []),
                           "lo": int(p.get("fromUnit") or 1),
                           "hi": int(p.get("uptoUnit") or 0), "books": [book]})
        plan = _book_plan(g, book, cs)
        orders = sorted(ch["order"] for ch in g.book_map(book)["chapters"])
        stored_sig = _sig([(p.get("session"), p.get("fingerprint"), p["units"] if p.get("units") is not None else
                            [u for u in orders if int(p.get("fromUnit") or 1) <= u <= int(p.get("uptoUnit") or 0)], p.get("direct"))
                           for p in stored])
        in_use = (bool(stored) and now.get("algorithmVersion") == L.DIAG_ALGO
                  and stored_sig == _sig([(c["session"], c["fp"], units, owned) for c, units, owned in plan]))   # 旧算法算的重算
        me = next((c for c in cs if mine is not None and c["session"] == mine["session"]), None)
        newest = max(cs, key=lambda c: (c["at"], c["session"]))
        mine_part = next((i for i, (c, _, _) in enumerate(plan) if c is me), None)
        counts = me is not None and (mine_part is not None or (not plan and me is newest))
        if in_use:
            covered = sorted({u for _, units, _ in plan for u in units})
            repaired = _repair_subject(lr, g, book, covered)
            if me is None:
                continue
            if counts:
                part = stored[mine_part] if mine_part is not None else None
                row = _row(lr, g, book, me, dict(part or {}, units=plan[mine_part][1] if mine_part is not None else []),
                           (now.get("result") or {}).get("markedKnown"), unchanged=True)
                if repaired:
                    row["repaired"] = "上次存到一半断了：这一科「已摸底」的标记按这份摸底补上了，地图也刷新了"
                rows.append(row)
            else:
                rows.append({"book": book, "skipped": "这一次摸底测的单元、考到的知识点都有更晚做的摸底（练习编号 " + plan[-1][0]["session"]
                             + " 等），是晚到的旧记录：只留作历史，没有改进度" if plan else "这一次摸底没有可用的结果：只留作历史"})
            continue
        r, parts, known = _apply_plan(lr, g, book, plan, cur)
        if me is None:
            others.append({"book": book, "changed": r["changed"], "markedKnown": known, "parts": [p["session"] for p in parts]})
        elif counts:
            rows.append(_row(lr, g, book, me, parts[mine_part] if mine_part is not None else None, known, changed=r["changed"]))
        elif r["changed"]:
            rows.append({"book": book, "appliedFrom": plan[-1][0]["session"], "changed": r["changed"], "markedKnown": known,
                         "note": f"这一次摸底测的单元、考到的知识点都有更晚做的摸底，只留作历史；练习编号 {plan[-1][0]['session']} 那次之前没算进进度，现在按它补上了"})
        else:
            rows.append({"book": book, "skipped": f"这一次摸底测的单元、考到的知识点都有更晚做的摸底（练习编号 {plan[-1][0]['session'] if plan else newest['session']}），"
                                                  "是晚到的旧记录：只留作历史，没有改进度"})
    if mine is None and incoming is not None:
        rows.append({"skipped": "这份摸底对不上原题或者说不清是不是这个档案的：只存了记录，没有改进度"})
    if migrate:
        lr.progress["diagnosisMigrationVersion"] = L.DIAG_MIGRATION
        if doubtful:
            lr.progress["diagnosisDoubtful"] = sorted(set(doubtful))   # 说不清的旧记录单列，不拿来算进度
        lr.save()
    return rows, others


def cmd_review(a, lr):
    """学习台直接存进档案的记录：按练习编号找出来评价（不用转抄消息里那串学习记录）。
    --wait：孩子刚点「发给小高老师」，学习台正在存，最多等这么多秒。
    只有等待在工作区锁外面；找到记录以后进锁，核对档案还是发起时的那一个，重读记录和原题，再补写讲评。
    中间重新建过档（换了孩子）就停下，不把上一个孩子的答案写进新档案。"""
    owner = X.archive_id(lr) if lr.exists else None
    path = find_saved(lr, a.session, a.wait)
    if not path:
        X.emit({"ok": False, "found": False,
                "next": ("自动存档里还没有这次练习的记录。消息里带着「学习记录：XGR1.…」就用 practice.py result 解开；"
                         "没有或者解不开，请孩子在完成页点「复制学习记录」，原样粘贴过来")})
        sys.exit(3)
    try:
        with X.workspace_guard(lr.dir):
            out = _review_locked(lr, a, owner)
    except X.LockBusy as e:
        X.fail(str(e))
    X.emit(out)


def _review_locked(lr, a, owner):
    lr.fresh()
    changed = "学习档案换了（中间重新建过档或者换了孩子）：这份讲评没有写。请重新打开学习台，按现在这个孩子的练习来"
    if not lr.exists or X.archive_id(lr) != owner:
        X.fail(changed)
    path = find_saved(lr, a.session, 0)
    if not path:
        X.fail(changed)
    trace = X.read_json(path)
    spec = find_spec(lr, a.session)
    if (trace.get("archiveId") and trace["archiveId"] != owner) or (spec and spec.get("archiveId") and spec["archiveId"] != owner):
        X.fail("这份记录不是这个学习档案的：没有写讲评")
    ev = evaluate(trace, spec)
    md = os.path.join(lr.dir, MD_DIR, f"{a.session}.md")
    if not os.path.exists(md):
        md = write_markdown(lr, trace, spec, ev, path)
    notes = (save_state(lr, a.session) or {}).get("out") or {}
    out = dict({"ok": True, "source": "学习台直接存进档案的记录（逐题完整）", "session": a.session, "saved": path, "markdown": md,
                "read": "讲评时读 markdown 这份学习记录：每问的题目、标准答案、每次作答、提示、用时、过程和操作时间线都在里面",
                "evaluation": ev}, **notes)
    base = base_session(a.session)
    others = attempts_brief(lr, base, skip=a.session)
    if others:
        # 孩子把这套练习做了不止一遍：每一遍有自己的编号、原始记录和 MD，成绩互不覆盖
        out["otherAttempts"] = others
        later = [o for o in others if o["attempt"] > attempt_no(a.session)]
        out["attemptNote"] = (f"这是第 {attempt_no(a.session)} 遍。" +
                              (f"后来又做了第 {'、'.join(str(o['attempt']) for o in later)} 遍（{'、'.join(o['session'] for o in later)}）："
                               "孩子刚发来的成绩对得上哪一遍，就用 practice.py review <那一遍的编号> 读那一遍" if later else
                               "前面几遍的结果在 otherAttempts 里，不要把几遍的成绩混在一起讲"))
    return out


def cmd_code(a, lr):
    # 重做的一遍：编号后四位后面跟 R 和第几遍，比如 XG-7F3AR2-8-5-7-2
    m = re.fullmatch(r"XG-([0-9A-F]{4})(?:R(\d{1,3}))?-(\d+)-(\d+)-(\d+)-(\d+)", re.sub(r"\s+", "", a.code.strip().upper()))
    if not m:
        X.fail("结果码格式不对，应该像 XG-7F3A-8-5-7-2（重做的一遍像 XG-7F3AR2-8-5-7-2）")
    tail, again = m.group(1), m.group(2)
    total, first, final, hints = map(int, m.groups()[2:])
    specs = X.glob_in(os.path.join(lr.dir, "练习"), f"*{tail.lower()}.spec.json")
    spec = X.read_json(max(specs, key=os.path.getmtime)) if specs else {}
    trace = {"step": spec.get("step"), "node": spec.get("node"), "items": [],
             "summary": {"total": total, "firstTryCorrect": first, "finalCorrect": final, "hints": hints}}
    ev = evaluate(trace, spec)
    ev["note"] = "只有结果码，没有逐题记录：可以判断通没通过，讲错题时需要问孩子哪几题错了。最好请孩子在完成页点「复制学习记录」再粘贴一次"
    if spec.get("step") == "diagnose":
        ev["note"] = "摸底只有结果码判断不了哪个知识点没会：请孩子在完成页点「复制学习记录」粘贴过来，再用 practice.py result"
    if spec.get("step") in UNIT_STEPS and any(q["type"] == "solve" for q in spec["items"]):
        ev["passed"] = None
        ev["next"] = ev["note"] = "结果码缺少解题过程，先别记单元成绩。请孩子复制完整学习记录，再用 practice.py result 逐问批改"
    session = spec.get("session") and (f"{spec['session']}-{again}" if again else spec["session"])
    if again:
        ev["attempt"] = f"这是练习 {spec.get('session')} 的另一份作答（编号 {session}），成绩只看这一份"
    if lr.exists:
        X.save_json(os.path.join(lr.records_dir, f"{X.today()}-code-{tail.lower()}{'-' + again if again else ''}.json"),
                    {"schema": "xg-trace-code/1", "code": a.code, "session": session, **trace})
    X.emit({"ok": True, "session": session, "evaluation": ev})


def main():
    X.utf8_stdout()
    p = argparse.ArgumentParser(description="练习网页")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("spec")
    c = sub.add_parser("collect")
    c.add_argument("session")
    c.add_argument("--dir", action="append", help="额外去找的文件夹（比如孩子说存在了别处）")
    k = sub.add_parser("code")
    k.add_argument("code")
    r = sub.add_parser("result")
    r.add_argument("text", help="孩子粘贴的学习记录（XGR1.…）或结果码（XG-…）；- 表示从标准输入读")
    r.add_argument("--wait", type=float, default=5, help="记录抄坏了时，最多等几秒看学习台的自动存档")
    v = sub.add_parser("review")
    v.add_argument("session", help="练习编号 p…（右侧练习页做完会发「练习编号 p…」过来）")
    v.add_argument("--wait", type=float, default=0, help="还没存好就最多等几秒（学习台刚发出时用 30）")
    for sp in (b, c, k, r, v):
        sp.add_argument("--home")
    a = p.parse_args()
    run = {"build": cmd_build, "collect": cmd_collect, "code": cmd_code, "result": cmd_result, "review": cmd_review}[a.cmd]
    if a.cmd in ("build", "code"):
        # 出题、记结果码改档案：在工作区锁里做。存学习记录（result、collect）在 save_trace 里拿锁；
        # review 会等学习台存档，不能拿着锁等
        try:
            with X.workspace_guard(a.home):
                run(a, X.Learner(a.home))
        except X.LockBusy as e:
            X.fail(str(e))
    else:
        run(a, X.Learner(a.home))
    X.note_usage(a.home)


if __name__ == "__main__":
    main()
