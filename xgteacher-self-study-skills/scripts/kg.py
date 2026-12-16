"""查 K12-KGraph 图谱（只读）。所有输出都是 JSON。

    python3 kg.py books    --subject math                     各册书和单元
    python3 kg.py find     --subject math "分数"               按名字/别名/定义找知识点
    python3 kg.py locate   --subject math "除法"               孩子说「我要学除法了」→ 地图上的单元（按孩子年级排，任何版本的课本都行）
    python3 kg.py match    --subject math "题目原文…"           题目（错题、难题）→ 候选知识点
    python3 kg.py node     math_3a_rjb_cpt26                   一个知识点的全部信息（定义、先修、解锁、相关、习题）
    python3 kg.py next     --subject math                      下一关推荐（需要学习档案）
    python3 kg.py backfill math_3a_rjb_cpt29                   补差：往回要补的先修，从最底层开始
    python3 kg.py diagnose --subject math --book math_3a_rjb --unit 8   建档摸底挑题
    python3 kg.py unit     math_3a_rjb_ch8                     一个单元的所有关卡和先修关系
    python3 kg.py scope    math_3a_rjb_ch8 [--limit 12]        单元复习、一道难题可用的知识点，--all-books 列出全部更早关卡

学习档案默认在当前目录的「学习档案/」，也可以用 --home 指定。
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xglib as X  # noqa: E402
import demo as D  # noqa: E402


def subject_arg(a, node=None):
    s = a.subject or (X.subject_of(node) if node else None)
    if s in X.SUBJECT_BY_NAME:
        s = X.SUBJECT_BY_NAME[s]
    if not s:
        X.fail("请用 --subject 指定学科：math / physics / chemistry / biology")
    return s


def book_scope(g, lr, upto_next=True):
    """只在孩子学过和正在学的书里找（再往后放一册），避免对到太超前的知识点。"""
    cur = lr.current_book(g.subject) if lr.exists else None
    if not cur:
        return None
    limit = g.order(cur)
    nxt = min((b["order"] for b in g.books if b["order"] > limit), default=limit)
    return {b["id"] for b in g.books if b["order"] <= (nxt if upto_next else limit)}


def unit_candidates(g, lr, chapter, limit):
    scope = g.unit_scope(chapter, lr)
    current, earlier = scope["current"], scope["earlier"]
    prereqs = {p for i in current for p in g.prereqs(i)}

    def rank(i):
        ch = g.chapter[earlier[i]]
        return (i not in prereqs, not lr.done(i), -g.order(ch["book"]), -ch["order"])

    def point(i):
        return {"id": i, "name": g.name_of(i), "lit": lr.done(i)}

    return {"unit": chapter, "name": g.name_of(chapter),
            "current": [point(i) for i in current],
            "earlier": [dict(point(i), chapter=earlier[i]) for i in sorted(earlier, key=rank)[:limit]],
            "earlierCount": len(earlier), "reviewMinNodes": scope["reviewMinNodes"], "minPoints": scope["minPoints"],
            "note": "单元复习主考已点亮的关。earlier 优先列先修和已亮关卡，--all-books 列出全部更早关卡。"
                    "一道难题的 node 选本单元，uses 选同科本单元或更早关卡，共至少 minPoints 个不同知识点。"}


def main():
    X.utf8_stdout()
    p = argparse.ArgumentParser(description="查 K12-KGraph 图谱")
    p.add_argument("cmd", choices=["books", "find", "locate", "match", "node", "next", "backfill", "diagnose", "unit", "scope"])
    p.add_argument("arg", nargs="?", help="搜索文字 / 题目原文 / 知识点编号 / 单元编号")
    p.add_argument("--subject")
    p.add_argument("--book")
    p.add_argument("--unit", type=int)
    p.add_argument("--per-unit", type=int, default=2)
    p.add_argument("--limit", type=int, default=6)
    p.add_argument("--all-books", action="store_true", help="不限于孩子学过的书；scope 下列出全部更早关卡")
    p.add_argument("--home", help="学习档案所在的工作空间")
    a = p.parse_args()
    run(a)
    X.note_usage(a.home)


def run(a):
    lr = X.Learner(a.home)

    if a.cmd in ("node", "backfill", "unit", "scope"):
        if not a.arg:
            X.fail("请给出编号")
        g = X.Graph(X.subject_of(a.arg))
        if a.cmd == "node":
            d = g.detail(a.arg, lr if lr.exists else None)
            d["demo"] = D.suggest(g, a.arg)
            d["demoPlan"], name = D.plan(d["demo"])
            if d["demoPlan"] == "open":
                d["demoHint"] = (f"这一关有专门的「{name}」画板（按知识点名字配的）：新授讲第一个点时就用 xg_open_demo 推到右侧，不用等孩子要。"
                                 "demo[].spec 可以直接用（数值按要讲的内容改；spec 为 null 的按 build/demo.md 写）。" + D.CHECK)
            elif d["demoPlan"] == "judge":
                d["demoHint"] = ("这张画板不一定贴合这一关（按小节、单元的名字配的，或者只是沾边，match 不是 name）：先对照 demo[].use 想想它能不能帮孩子看懂这个点，"
                                 "合适再用 xg_open_demo 打开，不合适就不开，继续在对话里一问一答。" + D.CHECK)
            else:
                d["demoHint"] = ("这一关只有知识关系图（concept），没有专门的演示：主要在对话里一问一答。讲到它属于什么、和谁容易混，"
                                 "觉得图能帮上忙时再打开，请孩子点对应的卡片；想对比别的知识点，可在 spec 里加 with（最多 4 个编号）。")
            X.emit(d)
        elif a.cmd == "backfill":
            if a.arg not in g.nodes:
                X.fail(f"图谱里没有这个编号：{a.arg}")
            X.emit({"target": g.brief(a.arg, lr), "toLearnFirst": X.backfill_chain(g, lr, a.arg),
                    "note": "从第一个开始补；列表为空说明先修都会了，问题就在这个知识点本身"})
        else:
            ch = g.chapter.get(a.arg) or X.fail(f"没有这个单元：{a.arg}")
            if a.cmd == "scope":
                X.emit(unit_candidates(g, lr, a.arg, None if a.all_books else max(0, a.limit)))
                return
            m = g.book_map(ch["book"])
            X.emit(next(c for c in m["chapters"] if c["id"] == a.arg))
        return

    g = X.Graph(subject_arg(a))
    if a.cmd == "books":
        X.emit([{"id": b["id"], "name": b["name"], "short": b["short"], "stage": b["stage"],
                 "units": [f"{c['order']}. {c['name']}" for c in b["chapters"]]} for b in g.books])
    elif a.cmd == "find":
        scope = None if a.all_books else book_scope(g, lr)
        X.emit({"results": g.find(a.arg or "", scope, a.limit), "scope": "孩子学过的书" if scope else "全部"})
    elif a.cmd == "locate":
        X.emit(g.locate_units(a.arg or "", lr, a.limit if a.limit != 6 else 3))
    elif a.cmd == "match":
        scope = None if a.all_books else book_scope(g, lr)
        r = g.match_problem(a.arg or sys.stdin.read(), scope, a.limit)
        r["note"] = "候选按可能性排序；请让孩子或家长确认是哪一个。都对不上就说明超出了图谱范围，不要硬对。"
        X.emit(r)
    elif a.cmd == "next":
        if not lr.exists:
            X.fail("还没有学习档案，先走规划路线建档")
        book = a.book or lr.current_book(g.subject) or X.fail("学习档案里没有这一科的当前册")
        X.emit({"book": book, "next": X.frontier(g, lr, book, a.limit)})
    elif a.cmd == "diagnose":
        book = a.book or (lr.current_book(g.subject) if lr.exists else None) or X.fail("请用 --book 指定当前册")
        unit = a.unit or ((lr.profile or {}).get("subjects", {}).get(g.subject, {}).get("unit")) or X.fail("请用 --unit 指定学到第几单元")
        X.emit({"book": book, "uptoUnit": unit, "items": X.diagnostic_plan(g, book, unit, a.per_unit)})


if __name__ == "__main__":
    main()
