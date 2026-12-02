"""从 K12-KGraph 原始数据生成随技能包发布的精简图谱。

用法:
    python3 -I tools/build_kgraph.py [原始数据目录] [输出目录]
默认: source/K12-KGraph-data → xgteacher-self-study-skills/data/kgraph

每个学科输出两个文件：
    <subject>.json            书、单元、节、知识点（概念/技能/实验/习题）和关系
    <subject>-exercises.json  课后习题（只有数学、化学有），已对到知识点编号

生成时做的处理（都记在 fixes 里）：
    - 一道题对应多个知识点的边展开成多条
    - 删掉名字为空的节点（一年级上册数学 6 个空习题）
    - 先修 / 上下位关系里的环断开（保留从早学的指向晚学的那条）
    - 指向以后学期的先修关系视为噪声删除（例如把四年级的知识标成一年级的先修）
    - 去掉关系上的教材原文出处（evidence）和页码，减少原文照搬
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBJECTS = {"math": "数学", "physics": "物理", "chemistry": "化学", "biology": "生物"}
LABEL = {"Book": "book", "Chapter": "chapter", "Section": "section", "Concept": "concept",
         "Skill": "skill", "Experiment": "experiment", "Exercise": "exercise"}
KEEP_PROPS = {
    "concept": ["definition", "importance", "examples", "formula", "aliases", "unit"],
    "skill": ["description"],
    "experiment": ["instrument", "is_student", "process", "phenomena", "conclusion"],
    "exercise": ["stem", "answer", "difficulty", "type", "analysis"],
}
CN_NUM = "零一二三四五六七八九"


def read_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def read_text(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write_json_file(p, obj, **kw):
    kw.setdefault("ensure_ascii", False)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, **kw)


def book_code(book_id):
    """math_3a_rjb -> 3a；physics_9_rjb -> 9；math_bx1_rjb -> bx1"""
    return book_id.split("_")[1]


def book_order(book_id):
    """全学段统一的先后顺序：小学、初中按年级和上下册，高中必修在选择性必修之前。"""
    c = book_code(book_id)
    m = re.fullmatch(r"(\d+)([ab]?)", c)
    if m:
        return int(m.group(1)) * 10 + (5 if m.group(2) == "b" else 0)
    m = re.fullmatch(r"(xzxbx|bx)(\d+)", c)
    if m:
        return (110 if m.group(1) == "xzxbx" else 100) + int(m.group(2))
    return 999


def book_short(book_id):
    c = book_code(book_id)
    m = re.fullmatch(r"(\d+)([ab]?)", c)
    if m:
        g = CN_NUM[int(m.group(1))]
        return g + ({"a": "上", "b": "下"}.get(m.group(2)) or "年级")
    m = re.fullmatch(r"(xzxbx|bx)(\d+)", c)
    if m:
        return ("选必" if m.group(1) == "xzxbx" else "必修") + CN_NUM[int(m.group(2))]
    return c


def book_stage(book_id):
    o = book_order(book_id)
    return "小学" if o < 70 else ("初中" if o < 100 else "高中")


def num(s, key):
    m = re.search(key + r"(\d+)", s)
    return int(m.group(1)) if m else 0


def node_key(node_id):
    """同一册内按编号排序，用于断环时判断谁先学。"""
    book = re.match(r"^(.*?_rjb)", node_id)
    return (book_order(book.group(1)) if book else 999, int((re.findall(r"(\d+)$", node_id) or [0])[0]))


def sccs(pairs):
    adj = defaultdict(list)
    vs = set()
    for s, t in pairs:
        adj[s].append(t)
        vs |= {s, t}
    idx, low, on, st, out, counter = {}, {}, set(), [], [], [0]
    for v0 in sorted(vs):
        if v0 in idx:
            continue
        work = [(v0, 0)]
        while work:
            v, pi = work.pop()
            if pi == 0:
                idx[v] = low[v] = counter[0]
                counter[0] += 1
                st.append(v)
                on.add(v)
            recurse = False
            for j in range(pi, len(adj[v])):
                w = adj[v][j]
                if w not in idx:
                    work.append((v, j + 1))
                    work.append((w, 0))
                    recurse = True
                    break
                if w in on:
                    low[v] = min(low[v], idx[w])
            if recurse:
                continue
            if low[v] == idx[v]:
                comp = []
                while True:
                    w = st.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                if len(comp) > 1:
                    out.append(set(comp))
            if work:
                u = work[-1][0]
                low[u] = min(low[u], low[v])
    return out


def build_subject(src, subject):
    raw = read_json(os.path.join(src, "K12-KGraph", "subject_specific_KG", subject + ".json"))
    fixes = []

    # 节点
    nodes = {}
    dropped = set()
    for n in raw["nodes"]:
        kind = LABEL[n["label"]]
        if not str(n.get("name", "")).strip():
            dropped.add(n["id"])
            continue
        props = n.get("properties", {}) or {}
        keep = {k: props[k] for k in KEEP_PROPS.get(kind, []) if props.get(k) not in (None, "", [])}
        for k in ("aliases", "examples"):  # 原始数据里有时是字符串，统一成列表
            if isinstance(keep.get(k), str):
                keep[k] = [x.strip() for x in re.split(r"[,，、;；]", keep[k]) if x.strip()]
        nodes[n["id"]] = {"kind": kind, "name": n["name"].strip(), **keep}
    if dropped:
        fixes.append({"fix": "drop_empty_name", "nodes": sorted(dropped)})

    # 关系：展开多目标边
    edges = []
    for e in raw["edges"]:
        rel = (e.get("properties") or {}).get("relations")
        targets = [e["target"]] if "target" in e else [m["target"] for m in e.get("target_name_to_ids") or []]
        for t in targets:
            if e["source"] in nodes and t in nodes:
                edges.append([e["source"], t, e["type"]] + ([rel] if rel and e["type"] == "relates_to" else []))

    # 指向以后学期的先修：噪声
    def bo(i):
        m = re.match(r"^(.*?_rjb)", i)
        return book_order(m.group(1)) if m else 999
    noise = [e for e in edges if e[2] == "prerequisites_for" and bo(e[0]) > bo(e[1])]
    if noise:
        fixes.append({"fix": "drop_later_book_prereq", "count": len(noise),
                      "examples": [f"{nodes[e[0]]['name']} -> {nodes[e[1]]['name']}" for e in noise[:5]]})
    edges = [e for e in edges if not (e[2] == "prerequisites_for" and bo(e[0]) > bo(e[1]))]

    # 断环
    for typ in ("prerequisites_for", "is_a"):
        for comp in sccs([(e[0], e[1]) for e in edges if e[2] == typ]):
            back = [e for e in edges if e[2] == typ and e[0] in comp and e[1] in comp and node_key(e[0]) >= node_key(e[1])]
            if not back:  # 兜底：同序时删掉编号最大的那条
                back = [max((e for e in edges if e[2] == typ and e[0] in comp and e[1] in comp), key=lambda e: node_key(e[0]))]
            fixes.append({"fix": "break_cycle", "type": typ,
                          "removed": [f"{nodes[e[0]]['name']}({e[0]}) -> {nodes[e[1]]['name']}({e[1]})" for e in back]})
            ids = {id(e) for e in back}
            edges = [e for e in edges if id(e) not in ids]

    # 去重
    seen, uniq = set(), []
    for e in edges:
        k = (e[0], e[1], e[2])
        if k not in seen:
            seen.add(k)
            uniq.append(e)
    edges = uniq

    # 书、单元、节
    books = sorted((i for i, n in nodes.items() if n["kind"] == "book"), key=book_order)
    sec_to_ch = {e[0]: e[1] for e in edges if e[2] == "is_part_of" and nodes[e[0]]["kind"] == "section"}
    chapters = defaultdict(list)
    for i, n in nodes.items():
        if n["kind"] == "chapter":
            chapters[re.match(r"^(.*?_rjb)", i).group(1)].append(i)

    # 每个知识点的"家"：自己那一册里第一次出现的单元和节
    home = {}
    for s, t, typ, *_ in edges:
        if typ != "appears_in":
            continue
        ch = t if nodes[t]["kind"] == "chapter" else sec_to_ch.get(t)
        if not ch:
            continue
        own = ch.startswith(re.match(r"^(.*?_rjb)", s).group(1) + "_")
        sec = t if nodes[t]["kind"] == "section" else None
        if s not in home or (own and not home[s][2]):
            home[s] = (ch, sec, own)
    for i, (ch, sec, _) in home.items():
        nodes[i]["chapter"] = ch
        if sec:
            nodes[i]["section"] = sec

    out_books = []
    for b in books:
        chs = sorted(chapters[b], key=lambda c: num(c, "_ch"))
        out_books.append({
            "id": b, "name": nodes[b]["name"], "short": book_short(b), "stage": book_stage(b), "order": book_order(b),
            "chapters": [{"id": c, "order": k + 1, "name": nodes[c]["name"],
                          "sections": sorted((s for s, cc in sec_to_ch.items() if cc == c), key=lambda s: num(s, "_s"))}
                         for k, c in enumerate(chs)],
        })
    # 书 / 单元 / 节本身只留名字
    for i, n in nodes.items():
        if n["kind"] in ("book", "chapter", "section"):
            nodes[i] = {"kind": n["kind"], "name": n["name"]}

    return {
        "schema": "xg-kgraph/1",
        "subject": subject,
        "subjectName": SUBJECTS[subject],
        "source": "K12-KGraph (https://github.com/haolpku/K12-KGraph), CC BY-NC-SA 4.0；经 xgteacher-self-study-skills 精简改编",
        "books": out_books,
        "nodes": nodes,
        "edges": edges,
        "fixes": fixes,
    }


def build_exercises(src, subject, graph):
    """课后习题：按书收集，把标注的知识点名字对到同一册（或同学科）的知识点编号。"""
    d = os.path.join(src, "K12-KGraph", "afterclass_exercises")
    by_name = defaultdict(list)
    for i, n in graph["nodes"].items():
        if n["kind"] in ("concept", "skill"):
            by_name[n["name"]].append(i)
    out, unresolved = [], 0
    for f in sorted(os.listdir(d)):
        if not f.startswith(subject + "_"):
            continue
        raw = read_json(os.path.join(d, f))
        prefix = raw["book_prefix"]
        book = next((b["id"] for b in graph["books"] if b["id"] == prefix or
                     b["id"] == re.sub(r"highschool_rjb_(\w+)$", r"\1_rjb", prefix)), prefix)
        for q in raw["questions"]:
            if not str(q.get("stem", "")).strip():
                continue
            links = q.get("links") or {}
            ids = []
            for nm in (links.get("concept_names") or []) + (links.get("skill_names") or []):
                cand = by_name.get(nm, [])
                pick = [c for c in cand if c.startswith(book + "_")] or cand
                if pick:
                    ids.append(pick[0])
                else:
                    unresolved += 1
            m = re.match(r"ch(\d+)", (q.get("meta") or {}).get("source_md", ""))
            out.append({
                "id": "ac_" + q["id"], "book": book, "chapter": f"{book}_ch{m.group(1)}" if m else None,
                "stem": q["stem"], "answer": q.get("answer", ""), "analysis": q.get("analysis", ""),
                "difficulty": q.get("difficulty"), "type": q.get("type", ""), "nodes": ids,
            })
    return {"schema": "xg-exercises/1", "subject": subject, "exercises": out, "unresolvedLinks": unresolved}


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "source", "K12-KGraph-data")
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "xgteacher-self-study-skills", "data", "kgraph")
    os.makedirs(dst, exist_ok=True)
    for subject in SUBJECTS:
        g = build_subject(src, subject)
        write_json_file(os.path.join(dst, subject + ".json"), g, ensure_ascii=False, separators=(",", ":"))
        kinds = defaultdict(int)
        for n in g["nodes"].values():
            kinds[n["kind"]] += 1
        msg = f"{subject}: {len(g['books'])} 册, {dict(kinds)}, {len(g['edges'])} 条关系, 修正 {len(g['fixes'])} 项"
        ex = build_exercises(src, subject, g)
        if ex["exercises"]:
            write_json_file(os.path.join(dst, subject + "-exercises.json"), ex, ensure_ascii=False, separators=(",", ":"))
            msg += f", 课后习题 {len(ex['exercises'])} 道（未对上的知识点名 {ex['unresolvedLinks']} 个）"
        print(msg)


if __name__ == "__main__":
    main()
