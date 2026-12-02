"""K12-KGraph graph integrity check. Usage: python3 -I check_kg.py <data_dir>"""
import json, sys, os, glob, collections

root = sys.argv[1]
os.chdir(root)
C = collections.Counter

def load(p):
    return json.load(open(p))

def cycles(nodes_ids, edges):
    """Return list of cycles (as node id lists) in directed graph via iterative DFS."""
    adj = collections.defaultdict(list)
    for s, t in edges:
        adj[s].append(t)
    color, found = {}, []
    for start in list(adj):
        if start in color:
            continue
        stack = [(start, iter(adj[start]))]
        path = [start]; color[start] = 1
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                color[node] = 2; stack.pop(); path.pop(); continue
            c = color.get(nxt)
            if c == 1:
                found.append(path[path.index(nxt):] + [nxt])
            elif c is None:
                color[nxt] = 1; path.append(nxt); stack.append((nxt, iter(adj[nxt])))
    return found

print("=" * 20, "SUBJECT GRAPHS")
subj_nodes_all, subj_edge_count = {}, 0
for f in sorted(glob.glob("K12-KGraph/subject_specific_KG/*.json")):
    name = os.path.basename(f)[:-5]
    d = load(f); nodes, edges = d["nodes"], d["edges"]
    ids = [n["id"] for n in nodes]
    idset = set(ids)
    dup = [k for k, v in C(ids).items() if v > 1]
    print(f"\n## {name}: nodes={len(nodes)} edges={len(edges)} dup_ids={len(dup)} {dup[:5]}")
    for n in nodes:
        subj_nodes_all.setdefault(n["id"], n)
    subj_edge_count += len(edges)

    # empty names / required props
    empty_name = [n["id"] for n in nodes if not str(n.get("name", "")).strip()]
    print(f"  empty name: {len(empty_name)} {empty_name[:8]}")
    req = {"Concept": ["definition"], "Skill": ["description"], "Exercise": ["stem", "answer"],
           "Experiment": ["process", "conclusion"]}
    for lab, keys in req.items():
        for k in keys:
            miss = [n["id"] for n in nodes if n["label"] == lab and not str(n.get("properties", {}).get(k, "")).strip()]
            if miss:
                print(f"  {lab} missing/empty {k}: {len(miss)} e.g. {miss[:4]}")

    # edge shapes
    shapes = C(tuple(sorted(k for k in e if k not in ("properties",))) for e in edges)
    print("  edge shapes:")
    for s, c in shapes.most_common():
        print(f"    {c:5d} {s}")

    # referential integrity
    bad_src = [e for e in edges if e.get("source") not in idset]
    bad_tgt = [e for e in edges if "target" in e and e["target"] not in idset]
    no_tgt = [e for e in edges if "target" not in e]
    print(f"  source not in nodes: {len(bad_src)}; target not in nodes: {len(bad_tgt)}; edges without target: {len(no_tgt)}")
    for e in (bad_src + bad_tgt)[:3]:
        print("    e.g.", json.dumps(e, ensure_ascii=False)[:220])
    if no_tgt:
        print("    no-target edge types:", dict(C(e["type"] for e in no_tgt)))
        empty_list = sum(1 for e in no_tgt if not e.get("target_name_to_ids"))
        expanded = []
        for e in no_tgt:
            for m in e.get("target_name_to_ids") or []:
                expanded.append({"source": e["source"], "target": m.get("target"), "target_name": m.get("target_name"),
                                 "type": e["type"], "properties": e.get("properties", {})})
        dang = [x for x in expanded if x["target"] not in idset]
        print(f"    multi-target edges: {len(no_tgt)} (empty list: {empty_list}) -> expanded to {len(expanded)}; dangling: {len(dang)}")
        for x in dang[:3]:
            print("      dangling e.g.", json.dumps(x, ensure_ascii=False)[:200])
        edges = [e for e in edges if "target" in e] + expanded

    # type-label compat
    lab = {n["id"]: n["label"] for n in nodes}
    combos = C((e["type"], lab.get(e.get("source")), lab.get(e.get("target"))) for e in edges)
    print("  edge type (src label -> tgt label):")
    for (t, s, g), c in sorted(combos.items(), key=lambda x: (x[0][0], -x[1])):
        print(f"    {t:18s} {str(s):10s}-> {str(g):10s} {c}")

    # self loops & dup edges
    loops = [e for e in edges if e.get("source") == e.get("target")]
    dupe = sum(v - 1 for v in C((e.get("source"), e.get("target"), e["type"]) for e in edges if "target" in e).values() if v > 1)
    print(f"  self-loops: {len(loops)}; duplicate (src,tgt,type): {dupe}")

    # evidence coverage per type
    ev = collections.defaultdict(lambda: [0, 0])
    for e in edges:
        ev[e["type"]][1] += 1
        if str(e.get("properties", {}).get("evidence", "")).strip():
            ev[e["type"]][0] += 1
    print("  evidence coverage:", {t: f"{a}/{b}" for t, (a, b) in ev.items()})

    # cycles
    for t in ("is_a", "prerequisites_for"):
        cyc = cycles(idset, [(e["source"], e["target"]) for e in edges if e["type"] == t and "target" in e])
        names = {n["id"]: n["name"] for n in nodes}
        print(f"  cycles in {t}: {len(cyc)}")
        for c in cyc[:6]:
            print("    ", " -> ".join(f"{names.get(i, i)}({i})" for i in c))

    # orphans: Concepts not attached to any Section (appears_in)
    in_sec = {e["source"] for e in edges if e["type"] == "appears_in"}
    orphan = [n["id"] for n in nodes if n["label"] in ("Concept", "Skill", "Experiment") and n["id"] not in in_sec]
    print(f"  Concept/Skill/Experiment with no appears_in: {len(orphan)} {orphan[:5]}")
    isolated_ids = idset - {e.get("source") for e in edges} - {e.get("target") for e in edges}
    print(f"  completely isolated nodes: {len(isolated_ids)} labels={dict(C(lab[i] for i in isolated_ids))}")

print("\n" + "=" * 20, "GLOBAL vs SUBJECT")
gn = load("K12-KGraph/global_KG/nodes.json"); ge = load("K12-KGraph/global_KG/edges.json")
gids = {n["id"] for n in gn}
print(f"global nodes={len(gn)} unique={len(gids)}; subject union nodes={len(subj_nodes_all)}")
print(f"  in global not subject: {len(gids - set(subj_nodes_all))} {list(gids - set(subj_nodes_all))[:5]}")
print(f"  in subject not global: {len(set(subj_nodes_all) - gids)} {list(set(subj_nodes_all) - gids)[:5]}")
print(f"global edges={len(ge)}; subject edges sum={subj_edge_count}")
print("  global edge shapes:", C(tuple(sorted(k for k in e if k != 'properties')) for e in ge).most_common(4))
gb = [e for e in ge if e.get("source") not in gids or ("target" in e and e["target"] not in gids)]
print(f"  global edges with dangling endpoints: {len(gb)}")
cross = [e for e in ge if "target" in e and e["source"].split("_")[0] != e["target"].split("_")[0]]
print(f"  cross-subject edges: {len(cross)} types={dict(C(e['type'] for e in cross))}")
for e in cross[:3]:
    print("    e.g.", e.get("source_name"), "->", e.get("target_name"), e["type"])
gcyc = cycles(gids, [(e["source"], e["target"]) for e in ge if e["type"] == "prerequisites_for" and "target" in e])
print(f"  global prerequisites_for cycles: {len(gcyc)}")
gcyc2 = cycles(gids, [(e["source"], e["target"]) for e in ge if e["type"] == "is_a" and "target" in e])
print(f"  global is_a cycles: {len(gcyc2)}")
