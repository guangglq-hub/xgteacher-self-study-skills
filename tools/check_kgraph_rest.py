"""Coverage / bench / exercises / train checks. Usage: python3 -I check_rest.py <data_dir>"""
import json, sys, os, glob, collections, re
C = collections.Counter
os.chdir(sys.argv[1])

nodes, edges = {}, []
for f in sorted(glob.glob("K12-KGraph/subject_specific_KG/*.json")):
    d = json.load(open(f))
    for n in d["nodes"]:
        nodes[n["id"]] = n
    for e in d["edges"]:
        if "target" in e:
            edges.append((e["source"], e["target"], e["type"]))
        else:
            for m in e.get("target_name_to_ids") or []:
                edges.append((e["source"], m["target"], e["type"]))

# ---- SCC (Tarjan, iterative) for all cycles
def sccs(pairs):
    adj = collections.defaultdict(list)
    vs = set()
    for s, t in pairs:
        adj[s].append(t); vs |= {s, t}
    idx, low, on, st, out, i = {}, {}, set(), [], [], 0
    for v0 in vs:
        if v0 in idx: continue
        work = [(v0, 0)]
        while work:
            v, pi = work.pop()
            if pi == 0:
                idx[v] = low[v] = i; i += 1; st.append(v); on.add(v)
            recurse = False
            for j in range(pi, len(adj[v])):
                w = adj[v][j]
                if w not in idx:
                    work.append((v, j + 1)); work.append((w, 0)); recurse = True; break
                elif w in on:
                    low[v] = min(low[v], idx[w])
            if recurse: continue
            if low[v] == idx[v]:
                comp = []
                while True:
                    w = st.pop(); on.discard(w); comp.append(w)
                    if w == v: break
                if len(comp) > 1: out.append(comp)
            if work:
                u = work[-1][0]; low[u] = min(low[u], low[v])
    return out

print("=" * 20, "CYCLES (SCC, all subjects)")
for t in ("is_a", "prerequisites_for"):
    comps = sccs([(s, g) for s, g, ty in edges if ty == t])
    print(f"{t}: {len(comps)} strongly-connected groups with size>1")
    for c in comps:
        print("   ", [nodes[i]["name"] for i in c])

print("\n" + "=" * 20, "BOOK / GRADE COVERAGE")
books = [n for n in nodes.values() if n["label"] == "Book"]
by_subj = collections.defaultdict(list)
for b in books:
    by_subj[b["id"].split("_")[0]].append(b["id"].split("_", 1)[1].replace("_rjb", "") + ":" + b["name"])
for s, l in sorted(by_subj.items()):
    print(f"{s} ({len(l)}): {sorted(l)}")
# per-book concept counts, find thin books
prefix_of = lambda i: re.match(r"^(.*?_rjb(?:_[a-z0-9]+)?)_", i + "_").group(1) if "_rjb" in i else i
book_ids = {b["id"] for b in books}
cnt = C()
for n in nodes.values():
    if n["label"] == "Concept":
        bid = next((b for b in book_ids if n["id"].startswith(b + "_")), None)
        cnt[bid] += 1
print("concepts per book (lowest 8):", sorted(((v, k) for k, v in cnt.items()))[:8])
print("books with zero concepts:", sorted(book_ids - set(cnt)))
yaml_books = re.findall(r"book_prefix:\s*(\S+)", open("../K12-KGraph/books.yaml").read())
print(f"books.yaml lists {len(yaml_books)}; in yaml not in graph: {sorted(set(yaml_books) - book_ids)}; in graph not in yaml: {sorted(book_ids - set(yaml_books))}")

print("\n" + "=" * 20, "K12-BENCH")
name_index = collections.defaultdict(set)
for n in nodes.values():
    name_index[n["name"]].add(n["id"])
all_ids = C()
for f in sorted(glob.glob("K12-Bench/*.jsonl")):
    rows, broken = [], []
    for ln, l in enumerate(open(f), 1):
        if not l.strip(): continue
        try:
            rows.append(json.loads(l))
        except Exception:
            try:
                rows.append(json.loads(re.sub(r'\\(?![\\"/bfnrtu])', r"\\\\", l))); broken.append((ln, "repaired"))
            except Exception as e:
                broken.append((ln, "UNREPAIRABLE " + str(e)[:60]))
    issues = C()
    anchor_missing = 0
    for r in rows:
        all_ids[r["id"]] += 1
        opts, ans = r.get("options") or {}, r.get("answer")
        if not isinstance(ans, list) or not ans: issues["empty answer"] += 1
        elif any(a not in opts for a in ans): issues["answer not in options"] += 1
        if len(opts) < 2: issues["<2 options"] += 1
        if any(not str(v).strip() for v in opts.values()): issues["empty option text"] += 1
        if len(set(map(str, opts.values()))) < len(opts): issues["duplicate option text"] += 1
        if not str(r.get("question", "")).strip(): issues["empty question"] += 1
        anchor = r["id"].split("::")[-1]
        if anchor not in nodes: anchor_missing += 1
    nopt = C(len(r.get("options") or {}) for r in rows)
    nans = C(len(r.get("answer") or []) for r in rows)
    print(f"{os.path.basename(f):24s} rows={len(rows):5d} broken={broken} issues={dict(issues)} anchor_id_not_in_graph={anchor_missing}")
    print(f"{'':24s} options/q={dict(nopt)} answers/q={dict(sorted(nans.items()))}")
dups = [k for k, v in all_ids.items() if v > 1]
print(f"duplicate bench ids across all files: {len(dups)} {dups[:5]}")

print("\n" + "=" * 20, "AFTERCLASS EXERCISES")
for f in sorted(glob.glob("K12-KGraph/afterclass_exercises/*.json")):
    d = json.load(open(f)); qs = d["questions"]
    issues = C()
    unresolved = C()
    for q in qs:
        for k in ("stem", "answer"):
            if not str(q.get(k, "")).strip(): issues[f"empty {k}"] += 1
        links = q.get("links") or {}
        cn, sn = links.get("concept_names") or [], links.get("skill_names") or []
        if not cn and not sn: issues["no links"] += 1
        for nm in cn + sn:
            if nm not in name_index: unresolved[nm] += 1
    print(f"{os.path.basename(f):38s} q={len(qs):4d} {dict(issues)} link_names_not_found={sum(unresolved.values())}")
    if unresolved: print(f"{'':38s} e.g. {list(unresolved)[:4]}")

print("\n" + "=" * 20, "K12-TRAIN")
rows = [json.loads(l) for l in open("K12-Train/train.jsonl") if l.strip()]
print("rows", len(rows), "keys", C(tuple(sorted(r)) for r in rows))
print("empty q/a:", sum(1 for r in rows if not str(r.get("question", "")).strip() or not str(r.get("answer", "")).strip()))
print("duplicate questions:", sum(v - 1 for v in C(r["question"] for r in rows).values() if v > 1))
