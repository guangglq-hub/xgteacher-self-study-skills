"""错题本：每科一本，存在 学习档案/错题本/<科目>.json。所有输出都是 JSON。

    python3 mistakes.py list   [--subject math] [--status open|ready|cleared|all]
    python3 mistakes.py show   --ids m…,m…                 出同类题（消错题）前看原题和错因
    python3 mistakes.py add    --subject math --json '{…}'   登记卷子 / 作业上的错题（先分析，再登记）
    python3 mistakes.py cause  --id m… --cause concept --why "…" [--by child]
    python3 mistakes.py clear  --id m…                     消掉：只有同类题全对过（ready）的能消

练习里第一次答错的题，在 practice.py 存记录时自动收进来（collect_from_trace）；
消错题的练习（step: redo）存好时自动判：一道错题的同类题全部一次答对，就变成「可以消」（apply_redo）。
"""
import argparse
import base64
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xglib as X  # noqa: E402

SCHEMA = "xg-mistakes/1"
CAUSES = {"reading": "审题不清", "concept": "概念误解", "approach": "思路错误",
          "method": "方法不对", "calc": "计算粗心", "rushed": "未思考"}
CAUSE_BY_NAME = {v: k for k, v in CAUSES.items()}
STATUS = {"open": "待消", "ready": "可以消", "cleared": "已消"}
# 收哪些阶段的错题：摸底不收（答错只说明还没学），消错题的同类题不收（原题还在本子里）
COLLECT_STEPS = {"practice", "transfer", "skip", "review", "explore"}
STEP_NAME = {"practice": "练习", "transfer": "举一反三", "skip": "跳关挑战", "review": "单元复习", "explore": "一道难题"}
Q_KEYS = ("type", "scene", "q", "options", "answer", "explain", "hint", "svg", "visual", "pairs", "items", "steps", "unit", "part", "parts", "no")
RUSHED_MS = 3000
# 大题、难题（拍照识别、几何压轴、多步推理）建议换的高等级模型；flash 一类的快速模型容易看错题、算错。学习台和文档都从这里取
STRONG_MODELS = ["GLM5.4", "Kimi K3.1 Pro", "Kimi K3"]
PHOTO_DIR = "照片"          # 学习档案/错题本/照片/
PHOTO_MAX = 8 * 1024 * 1024
THUMB_MAX = 400 * 1024      # 卡片上显示的小图直接放进错题本（data URI），太大就不放
MAGIC = {b"\xff\xd8\xff": ".jpg", b"\x89PNG": ".png"}


def cause_key(c):
    """key 或中文都认：concept / 概念误解。认不出返回 None。"""
    c = str(c or "").strip()
    return c if c in CAUSES else CAUSE_BY_NAME.get(c)


def parse_trap(s):
    """出题时给错项标的错因：「concept: 把周长和面积弄混」或「概念误解：…」→ (key, 说明)。"""
    m = re.match(r"\s*([A-Za-z]+|[一-鿿]{2,4})\s*[:：]\s*(.*)$", str(s or ""), re.S)
    if not m:
        return None, str(s or "").strip()
    return cause_key(m.group(1)), m.group(2).strip()


def photo_dir(lr):
    return os.path.join(lr.dir, "错题本", PHOTO_DIR)


def _decode(b64, limit):
    raw = base64.b64decode(re.sub(r"^data:[^,]*,", "", str(b64 or "")), validate=False)
    if not raw or len(raw) > limit:
        raise ValueError(f"照片太大或是空的（最大 {limit // 1024 // 1024 or 1} MB）")
    ext = next((e for m, e in MAGIC.items() if raw.startswith(m)), None)
    if not ext:
        raise ValueError("只收 JPG、PNG 照片")
    return raw, ext


def save_photo(lr, data, thumb=None):
    """学习台「录入错题」里拍的 / 选的照片：存进 学习档案/错题本/照片/，小图存在旁边（.thumb.jpg）。返回相对 学习档案/ 的路径。"""
    raw, ext = _decode(data, PHOTO_MAX)
    os.makedirs(photo_dir(lr), exist_ok=True)
    name = X.today() + "-" + format(random.randrange(16 ** 6), "06x")
    path = os.path.join(photo_dir(lr), name + ext)
    with open(path, "wb") as f:
        f.write(raw)
    if thumb:
        traw, _ = _decode(thumb, THUMB_MAX)
        with open(os.path.join(photo_dir(lr), name + ".thumb.jpg"), "wb") as f:
            f.write(traw)
    return {"path": os.path.relpath(path, lr.dir).replace(os.sep, "/"), "abs": path}


def attach_photos(lr, paths):
    """登记错题时带上的照片：学习台存好的（错题本/照片/ 下）直接用；别处的（孩子在对话里发的）复制进来。
    卡片上显示的小图：有 .thumb.jpg 用它，没有而原图不大就用原图。"""
    import shutil
    out = []
    for p in paths or []:
        # 绝对路径、相对 学习档案/、相对工作空间、相对当前文件夹都认
        tries = [p] if os.path.isabs(p) else [os.path.join(lr.dir, p), os.path.join(os.path.dirname(lr.dir), p), os.path.abspath(p)]
        src = next((os.path.realpath(t) for t in tries if os.path.isfile(t)), None)
        if not src:
            raise ValueError(f"找不到照片：{p}")
        with open(src, "rb") as f:
            head = f.read(4)
        ext = next((e for m, e in MAGIC.items() if head.startswith(m)), None)
        if not ext:
            raise ValueError(f"只收 JPG、PNG 照片：{p}")
        os.makedirs(photo_dir(lr), exist_ok=True)
        pd = os.path.realpath(photo_dir(lr))
        if os.path.dirname(src) != pd:
            dest = os.path.join(pd, X.today() + "-" + format(random.randrange(16 ** 6), "06x") + ext)
            shutil.copy2(src, dest)
            src = dest
        base = os.path.splitext(src)[0]
        tpath = base + ".thumb.jpg" if os.path.isfile(base + ".thumb.jpg") else (src if os.path.getsize(src) <= THUMB_MAX else None)
        thumb = None
        if tpath:
            with open(tpath, "rb") as f:
                traw = f.read()
            mime = "image/png" if traw.startswith(b"\x89PNG") else "image/jpeg"
            thumb = f"data:{mime};base64," + base64.b64encode(traw).decode()
        out.append({"path": os.path.relpath(src, os.path.realpath(lr.dir)).replace(os.sep, "/"), "thumb": thumb})
    return out


def book_path(lr, subject):
    return os.path.join(lr.dir, "错题本", f"{subject}.json")


def load(lr, subject):
    d = X.load_json(book_path(lr, subject))
    return d if d and isinstance(d.get("items"), list) else {"schema": SCHEMA, "subject": subject, "items": []}


def save(lr, subject, book):
    X.save_json(book_path(lr, subject), book)


def subjects_with_books(lr):
    d = os.path.join(lr.dir, "错题本")
    try:
        return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json"))
    except OSError:
        return []


def new_id():
    return "m" + X.today().replace("-", "") + format(random.randrange(16 ** 5), "05x")


def find(lr, mid):
    for s in subjects_with_books(lr):
        book = load(lr, s)
        for it in book["items"]:
            if it["id"] == mid:
                return s, book, it
    return None, None, None


def counts(lr, subject):
    items = load(lr, subject)["items"]
    return {k: sum(1 for it in items if it.get("status") == k) for k in STATUS}


def brief(it):
    """给 AI 看的一行概要（list 用）。"""
    q = it.get("q") or {}
    text = ((q.get("scene") or "") + " " + (q.get("q") or "")).strip()
    return {"id": it["id"], "status": it.get("status"), "node": it.get("node"), "nodeName": it.get("nodeName"),
            "origin": it.get("origin"), "from": (it.get("from") or {}).get("label"), "addedAt": it.get("addedAt"),
            "q": text[:120], "cause": CAUSES.get(it.get("cause")) or "待分析", "why": it.get("why") or "",
            "challenges": len(it.get("challenges") or [])}


# ---------------------------------------------------------------- 自动收题（practice.py 调）

def first_wrong_choice(t):
    for a in t.get("attempts") or []:
        if a.get("correct") is False:
            return a.get("answer")
    return None


def guess_cause(q, t):
    """收题时先猜一个错因：错项标了错因的按错项；不到 3 秒就交了的算未思考；别的留给小高老师。"""
    traps = q.get("traps")
    ans = first_wrong_choice(t)
    if q.get("type") == "choice" and isinstance(traps, list) and isinstance(ans, str) and len(ans) == 1 and "A" <= ans <= "Z":
        k = ord(ans) - 65
        if 0 <= k < len(traps) and traps[k]:
            key, note = parse_trap(traps[k])
            if key:
                return key, f"选了 {ans}：{note}" if note else f"选了 {ans}"
    atts = t.get("attempts") or []
    if atts and atts[0].get("correct") is False and (atts[0].get("t") or 0) < RUSHED_MS:
        return "rushed", f"不到 {RUSHED_MS // 1000} 秒就交了"
    return None, ""


def collect_from_trace(lr, trace, spec):
    """一套练习的记录存好时：第一次就答错的题收进错题本。返回新收的错题编号。"""
    step = trace.get("step")
    if step not in COLLECT_STEPS or not lr.exists:
        return []
    qs = {q.get("qid"): q for q in (spec or {}).get("items", [])}
    session = trace.get("session")
    added, books = [], {}
    for t in trace.get("items") or []:
        if not t or t.get("pending") or t.get("firstTry") is not False:
            continue
        q = qs.get(t.get("qid")) or {}
        node = t.get("node") or q.get("node") or trace.get("node")
        if not node:
            continue
        subject = X.subject_of(node)
        if subject not in X.SUBJECTS:
            continue
        book = books.get(subject) or load(lr, subject)
        books[subject] = book
        if any((it.get("from") or {}).get("session") == session and (it.get("from") or {}).get("qid") == t.get("qid")
               for it in book["items"]):
            continue
        cause, why = guess_cause(q, t)
        try:
            name = X.Graph(subject).name_of(node)
        except Exception:  # noqa: BLE001
            name = node
        it = {"id": new_id(), "subject": subject, "node": node, "nodeName": name, "origin": "practice",
              "from": {"session": session, "step": step, "qid": t.get("qid"), "label": STEP_NAME.get(step, step)},
              "addedAt": X.today(),
              "q": {k: q[k] for k in Q_KEYS if q.get(k) not in (None, "", [])},
              "tries": [a.get("answer") for a in t.get("attempts") or []],
              "work": t.get("work") or [], "selfFixed": bool(t.get("finalCorrect")),
              "cause": cause, "why": why, "causeBy": "auto" if cause else None,
              "solution": "", "status": "open", "challenges": [], "clearedAt": None}
        if t.get("type") and "type" not in it["q"]:
            it["q"]["type"] = t["type"]
        book["items"].append(it)
        added.append(it["id"])
    for s, book in books.items():
        save(lr, s, book)
    return added


def apply_redo(lr, trace, spec):
    """消错题的练习存好时：每道错题的同类题全部一次答对 → 可以消；否则记一次没过。"""
    if trace.get("step") != "redo" or not lr.exists:
        return []
    qs = {q.get("qid"): q for q in (spec or {}).get("items", [])}
    by = {}
    for t in trace.get("items") or []:
        if not t:
            continue
        mid = (qs.get(t.get("qid")) or {}).get("mistake")
        if mid:
            by.setdefault(mid, []).append(bool(t.get("firstTry")) and not t.get("pending"))
    out = []
    for mid, oks in by.items():
        s, book, it = find(lr, mid)
        if not it:
            out.append({"id": mid, "found": False})
            continue
        passed = all(oks)
        ch = it.setdefault("challenges", [])
        if not any(c.get("session") == trace.get("session") for c in ch):
            ch.append({"at": X.today(), "session": trace.get("session"), "passed": passed, "right": sum(oks), "total": len(oks)})
        if passed and it.get("status") == "open":
            it["status"] = "ready"
        save(lr, s, book)
        out.append({"id": mid, "passed": passed, "right": sum(oks), "total": len(oks), "status": it["status"],
                    "nodeName": it.get("nodeName")})
    return out


# ---------------------------------------------------------------- 改动（命令和学习台共用）

def set_cause(lr, mid, cause, why="", by="ai"):
    key = cause_key(cause)
    if not key:
        raise ValueError("错因只能是：" + "、".join(f"{k}（{v}）" for k, v in CAUSES.items()))
    s, book, it = find(lr, mid)
    if not it:
        raise ValueError(f"错题本里没有 {mid}")
    it.update(cause=key, causeBy=by if by in ("ai", "child") else "ai")
    if why or by == "child":
        it["why"] = why or ("孩子自己选的" if by == "child" else it.get("why", ""))
    save(lr, s, book)
    return it


def clear(lr, mid):
    s, book, it = find(lr, mid)
    if not it:
        raise ValueError(f"错题本里没有 {mid}")
    if it.get("status") != "ready":
        raise ValueError("这道错题还不能消：要先做对同类题（消错题练习全部一次答对）")
    it.update(status="cleared", clearedAt=X.today())
    save(lr, s, book)
    return it


def add_paper(lr, subject, body):
    """卷子 / 作业上的错题：小高老师分析完、跟孩子确认过再登记。"""
    q = body.get("q")
    if isinstance(q, str):
        q = {"q": q}
    if not isinstance(q, dict) or not str(q.get("q", "")).strip():
        raise ValueError("要写题目 q（题干；选择题把选项写在 options 里）。拍照的题也要把题目转成文字写上，方便以后出同类题")
    photos = attach_photos(lr, body.get("photos"))
    key = cause_key(body.get("cause"))
    if not key:
        raise ValueError("要写错因 cause：" + "、".join(f"{k}（{v}）" for k, v in CAUSES.items()))
    if not str(body.get("solution", "")).strip():
        raise ValueError("要写解法 solution：先顺着孩子的过程指出错在哪一步，再给完整解法")
    node = body.get("node")
    name = ""
    if node:
        g = X.Graph(X.subject_of(node))
        if node not in g.nodes:
            raise ValueError(f"图谱里没有 {node}")
        if X.subject_of(node) != subject:
            raise ValueError(f"{node} 不是这一科的知识点")
        name = g.name_of(node)
    q = {k: v for k, v in q.items() if k in Q_KEYS and v not in (None, "", [])}
    q.setdefault("type", "paper")
    if body.get("answer") not in (None, ""):
        q["answer"] = body["answer"]
    work = body.get("work") or []
    it = {"id": new_id(), "subject": subject, "node": node, "nodeName": name, "origin": "paper",
          "from": {"label": str(body.get("source") or "卷子")[:30]}, "addedAt": X.today(), "q": q,
          "tries": [body["childAnswer"]] if body.get("childAnswer") not in (None, "") else [],
          "work": work if isinstance(work, list) else [ln for ln in str(work).splitlines() if ln.strip()],
          "selfFixed": False, "cause": key, "why": str(body.get("why") or ""), "causeBy": "ai",
          "solution": str(body["solution"]), "status": "open", "challenges": [], "clearedAt": None}
    if photos:
        it["photos"] = photos
    book = load(lr, subject)
    book["items"].append(it)
    save(lr, subject, book)
    return it


def for_page(lr, subject):
    """学习台要的：这一科的全部错题（新的在前）+ 错因表。"""
    items = sorted(reversed(load(lr, subject)["items"]), key=lambda it: it.get("addedAt") or "", reverse=True)   # 同一天的后收的在前
    # 旧错题的来源曾写入当时的按钮名。显示时跟随当前名称，保留原始档案。
    for item in items:
        origin = item.get("from") or {}
        if origin.get("step") == "explore":
            origin["label"] = STEP_NAME["explore"]
    return {"items": items, "causes": CAUSES, "models": STRONG_MODELS}


# ---------------------------------------------------------------- 命令

def main():
    X.utf8_stdout()
    p = argparse.ArgumentParser(description="错题本")
    sub = p.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("--subject")
    ls.add_argument("--status", default="open", choices=["open", "ready", "cleared", "all"])
    sh = sub.add_parser("show")
    sh.add_argument("--ids", required=True)
    ad = sub.add_parser("add")
    ad.add_argument("--subject", required=True)
    ad.add_argument("--json", required=True, help='{"q": {"q": 题干, "options": [...]}, "work": [孩子的过程], "childAnswer": …, '
                                                 '"answer": 正确答案, "node": 知识点, "cause": 错因, "why": 依据, "solution": 解法, "source": 来源, '
                                                 '"photos": [照片路径（学习台存好的 错题本/照片/…，或孩子在对话里发的图片文件）]}')
    ca = sub.add_parser("cause")
    ca.add_argument("--id", required=True)
    ca.add_argument("--cause", required=True)
    ca.add_argument("--why", default="")
    ca.add_argument("--by", default="ai", choices=["ai", "child"])
    cl = sub.add_parser("clear")
    cl.add_argument("--id", required=True)
    for sp in (ls, sh, ad, ca, cl):
        sp.add_argument("--home")
    a = p.parse_args()
    try:
        with X.workspace_guard(a.home):   # 和学习台存档、重新建档互斥
            run(a)
    except X.LockBusy as e:
        X.fail(str(e))
    X.note_usage(a.home)


def run(a):
    lr = X.Learner(a.home)
    if not lr.exists:
        X.fail("还没有学习档案")
    try:
        if a.cmd == "list":
            import learner as L  # noqa: E402
            subs = [L.resolve_subject(a.subject)] if a.subject else (list(lr.profile["subjects"]) + [s for s in subjects_with_books(lr) if s not in lr.profile["subjects"]])
            out = {}
            for s in subs:
                items = [it for it in load(lr, s)["items"] if a.status == "all" or it.get("status") == a.status]
                out[s] = {"name": X.SUBJECTS.get(s, s), "counts": counts(lr, s), "items": [brief(it) for it in items]}
            X.emit({"ok": True, "status": a.status, "subjects": out})
        elif a.cmd == "show":
            got = []
            for mid in [x.strip() for x in a.ids.split(",") if x.strip()]:
                _, _, it = find(lr, mid)
                got.append(dict(it, causeName=CAUSES.get(it.get("cause")) or "待分析") if it else {"id": mid, "found": False})
            X.emit({"ok": True, "items": got,
                    "how": "消错题：每道错题出 2 道同类题（同一个知识点、同一种题型，换数字或情境，针对错因），每道题写 mistake: 错题编号，"
                           "step 写 redo，node 写第一道错题的知识点，用 practice.py build。见 learn/mistakes.md"})
        elif a.cmd == "add":
            import learner as L  # noqa: E402
            try:
                body = json.loads(a.json)
            except json.JSONDecodeError as e:
                X.fail(f"--json 不是合法 JSON：{e}")
            it = add_paper(lr, L.resolve_subject(a.subject), body)
            X.emit({"ok": True, "id": it["id"], "counts": counts(lr, it["subject"]),
                    "tellKid": "这道题已经记进错题本了。等你觉得弄懂了，在错题本里点「再挑战」，做对同类题就能把它消掉。"})
        elif a.cmd == "cause":
            it = set_cause(lr, a.id, a.cause, a.why, a.by)
            X.emit({"ok": True, "id": it["id"], "cause": it["cause"], "causeName": CAUSES[it["cause"]]})
        elif a.cmd == "clear":
            it = clear(lr, a.id)
            X.emit({"ok": True, "id": it["id"], "status": it["status"], "counts": counts(lr, it["subject"])})
    except ValueError as e:
        X.fail(str(e))
    if a.cmd in ("add", "cause", "clear"):
        refresh(lr)


def refresh(lr):
    """网页文件版的地图里也有错题本：改了就重建（学习台在面板里会自己刷新）。"""
    try:
        import learner as L  # noqa: E402
        L.refresh_maps(lr)
    except Exception:  # noqa: BLE001
        pass


if __name__ == "__main__":
    main()
