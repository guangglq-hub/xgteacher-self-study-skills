"""从 K12-KGraph 学科图谱生成闯关地图数据（每册书一个 JS 文件）。

用法:
    python3 -I build_map_data.py <K12-KGraph-data 目录> <输出目录> <book_prefix> [<book_prefix> ...]

输出 <输出目录>/<book_prefix>.js，内容为
    window.MAP_DATA = window.MAP_DATA || {}; window.MAP_DATA["<book_prefix>"] = {...};
用 <script> 加载而不是 fetch JSON，是因为浏览器直接打开本地 HTML 时不允许读取旁边的 JSON 文件。
"""
import json
import os
import re
import sys

SUBJECT_FILE = {"math": "math", "physics": "physics", "chemistry": "chemistry", "biology": "biology"}
STAGE_LABELS = ("Concept", "Skill")


def load_subject(data_dir, subject):
    path = os.path.join(data_dir, "K12-KGraph", "subject_specific_KG", SUBJECT_FILE[subject] + ".json")
    d = json.load(open(path, encoding="utf-8"))
    nodes = {n["id"]: n for n in d["nodes"]}
    edges = []
    for e in d["edges"]:
        if "target" in e:
            edges.append((e["source"], e["target"], e["type"]))
        else:  # 一道题对应多个知识点的写法，展开成多条边
            for m in e.get("target_name_to_ids") or []:
                edges.append((e["source"], m["target"], e["type"]))
    return nodes, edges


def book_of(node_id):
    m = re.match(r"^(.*?_rjb)", node_id)
    return m.group(1) if m else node_id


def num(s, key):
    m = re.search(key + r"(\d+)", s)
    return int(m.group(1)) if m else 0


def build_book(nodes, edges, book_id):
    chapters = sorted((n for n in nodes.values() if n["label"] == "Chapter" and n["id"].startswith(book_id + "_")),
                      key=lambda n: num(n["id"], "_ch"))
    section_to_chapter = {s: t for s, t, ty in edges if ty == "is_part_of" and nodes.get(s, {}).get("label") == "Section"}
    prereq = [(s, t) for s, t, ty in edges if ty == "prerequisites_for"]
    leads_to = [(s, t) for s, t, ty in edges if ty == "leads_to"]
    # 每个知识点的"家"：它在自己那册书里出现的第一个单元（用来跨单元、跨学期跳转）
    home = {}
    for s, t, ty in edges:
        if ty != "appears_in" or nodes[s]["label"] not in STAGE_LABELS:
            continue
        c = t if nodes[t]["label"] == "Chapter" else section_to_chapter.get(t)
        if not c:
            continue
        own = c.startswith(book_of(s) + "_")
        if s not in home or (own and not home[s][1]):
            home[s] = (c, own)

    out_chapters = []
    for order, ch in enumerate(chapters, 1):
        # 知识点挂在章上（小学数学）或节上（其余），两种都收
        seen, items = set(), []
        for s, t, ty in edges:
            if ty != "appears_in" or nodes[s]["label"] not in STAGE_LABELS:
                continue
            if t == ch["id"] or section_to_chapter.get(t) == ch["id"]:
                if s not in seen:
                    seen.add(s)
                    items.append(s)
        inner = [(s, t) for s, t in prereq if s in seen and t in seen]

        # 分层：一个关卡的层 = 它在本章内的先修关卡最深层 + 1；没有先修的在第 0 层
        layer = {}
        def depth(i, stack=()):
            if i in layer:
                return layer[i]
            if i in stack:  # 防环：图谱里个别先修关系成环
                return 0
            ps = [s for s, t in inner if t == i]
            layer[i] = 0 if not ps else 1 + max(depth(p, stack + (i,)) for p in ps)
            return layer[i]
        for i in items:
            depth(i)

        stage_list = []
        for idx, i in enumerate(items):
            n = nodes[i]
            p = n.get("properties", {})
            stage_list.append({
                "id": i,
                "kind": "concept" if n["label"] == "Concept" else "skill",
                "name": n["name"],
                "text": (p.get("definition") or p.get("description") or "").strip(),
                "formula": p.get("formula", ""),
                "layer": layer[i],
                "order": idx,
                # 跨章 / 跨学期的先修（用于"这一关要先会什么"）
                "needs": [s for s, t in prereq if t == i and s not in seen],
                # 学会它以后，能解锁的别的单元 / 别的学期的知识点（有能力的孩子可以顺着跳过去学）
                "unlocksFar": [t for s, t in prereq if s == i and t not in seen and nodes[t]["label"] in STAGE_LABELS],
            })
        out_chapters.append({
            "id": ch["id"],
            "order": order,
            "name": ch["name"],
            "stages": stage_list,
            "roads": [[s, t] for s, t in inner],
            # 通关后通往的章节（可能在以后的学期，甚至别的学段）
            "next": [{"id": t, "name": nodes[t]["name"], "book": nodes.get(t.split("_ch")[0], {}).get("name", "")}
                     for s, t in leads_to if s == ch["id"] and t in nodes],
        })
    book = nodes[book_id]
    return {
        "id": book_id,
        "name": book["name"],
        "subject": book.get("properties", {}).get("subject", ""),
        "chapters": out_chapters,
        "_home": {k: v[0] for k, v in home.items()},
        "refs": {},  # 由 main 填入：本册引用到的外部知识点（名字、所在册、单元）
    }


def main():
    data_dir, out_dir, books = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out_dir, exist_ok=True)
    cache = {}
    for b in books:
        subject = b.split("_")[0]
        if subject not in cache:
            cache[subject] = load_subject(data_dir, subject)
        nodes, edges = cache[subject]
        data = build_book(nodes, edges, b)
        ext = {i for ch in data["chapters"] for st in ch["stages"] for i in st["needs"] + st["unlocksFar"]}
        data["refs"] = {}
        for i in sorted(ext):
            if i not in nodes:
                continue
            c = data["_home"].get(i)
            rb = c.split("_ch")[0] if c else book_of(i)
            data["refs"][i] = {"name": nodes[i]["name"], "book": rb, "bookName": nodes.get(rb, {}).get("name", ""),
                               "ch": c or "", "chName": nodes[c]["name"] if c else ""}
        del data["_home"]
        js = ("window.MAP_DATA = window.MAP_DATA || {};\n"
              f"window.MAP_DATA[{json.dumps(b)}] = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
        open(os.path.join(out_dir, b + ".js"), "w", encoding="utf-8").write(js)
        n_stage = len({s["id"] for ch in data["chapters"] for s in ch["stages"]})
        print(f"{b} {data['name']}: {len(data['chapters'])} 章, {n_stage} 个关卡")


if __name__ == "__main__":
    main()
