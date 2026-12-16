"""孩子的学习档案：建档、查状态、更新进度、生成闯关地图、存学习记录。所有输出都是 JSON。

    python3 learner.py status                                   入口第一步：有没有档案、学到哪、下一关
    python3 learner.py init --nickname 小禾 --birth 2017-09 --grade 3 --term 上 --unit 8 --subject math
                                                                首次建档（高中加 --book math_bx1_rjb）
    python3 learner.py add-subject --subject physics --grade 8 --term 上 --unit 2
    python3 learner.py add-subject --subject chemistry --from-start   从头开始学（第一册第一单元，不用摸底）
    python3 learner.py set math_3a_rjb_cpt26 explained --note "复述覆盖了 3/3 要点"
                                                                更新一个知识点的状态（自动刷新地图）
    python3 learner.py apply-diagnosis --book math_3a_rjb --unit 7 --failed id1,id2 --asked 14
                                                                应用摸底结果（已学单元默认会，答错的和依赖它的算没学）
    python3 learner.py mark --state default --nodes id1,id2     批量标记
    python3 learner.py record --kind retell --node math_3a_rjb_cpt26 --json '{"points": ...}'
                                                                存一条学习记录（复述、错题、攻题…）
    python3 learner.py map [--subject math]                     重新生成闯关地图页面
    python3 learner.py current math_3a_rjb_cpt26                标记"正在学"的关卡
    python3 learner.py unit math_3a_rjb_ch8 explored --evidence records/xg-…json
                                                                单元小结：单元复习过了（reviewed）/ 一道难题过了（explored，得难题徽章）
    python3 learner.py preview --subject math [--decline | --off]
                                                                预习下一册：开（下一关推荐接上下一册）/ 只记「问过了」/ 关
    python3 learner.py new-term [--book physics=physics_bx2_rjb …] [--skip]
                                                                新学期换册：年级、学期往前走，各科换到新的一册（status 的 termChange 提示后、家长同意才跑）

状态：none 没学 / explained 讲过 / practiced 练习通过 / mastered 举一反三通过 / default 默认已会
学习档案默认在当前目录的「学习档案/」，也可以用 --home 指定。
"""
import argparse
import json
import os
import re
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xglib as X  # noqa: E402
import update as U  # noqa: E402
import connect as C  # noqa: E402
import mistakes as M  # noqa: E402

DIAG_ALGO = 6        # 摸底进度算法。4：摸底不算学习证据；5：未通过的跳关不保护旧进度；6：消错题也不锁定摸底结果。
DIAG_MIGRATION = 4   # 旧档下次存练习记录时备份并校正一次；新档直接使用当前版本。
GRADE_CN = "零一二三四五六七八九十"


def grade_text(g):
    if g <= 6:
        return GRADE_CN[g] + "年级"
    if g <= 9:
        return ("初一", "初二", "初三")[g - 7]
    return ("高一", "高二", "高三")[min(g, 12) - 10]


def resolve_subject(s):
    s = X.SUBJECT_BY_NAME.get(s, s)
    if s not in X.SUBJECTS:
        X.fail(f"只支持理科：数学 / 物理 / 化学 / 生物（收到 {s}）")
    return s


def subject_entry(g, grade, term, unit, book=None, edition="人教版"):
    book = book or X.book_for_grade(g, grade, term)
    if not book:
        hint = "、".join(f"{b['id']}（{b['name']}）" for b in g.books if b["stage"] == "高中")
        X.fail(f"高中不按年级分册，请用 --book 指定当前这一册：{hint}" if grade >= 10 else
               f"{g.name}没有 {grade_text(grade)}{term}册的教材（{g.name}从 {g.books[0]['name']} 开始）")
    if book not in g.book:
        X.fail(f"没有这一册：{book}")
    # 摸底：这一科第一次开课（第一册、还没学到单元）没有可摸的，记 notNeeded；其他等摸底写进来（apply_diagnosis）
    first = g.order(book) == min(b["order"] for b in g.books)
    return {"book": book, "unit": unit, "edition": edition, "diagnosed": "notNeeded" if first and not unit else None}


def first_book(g, grade):
    """「从头开始学」从哪一册开始：高中生从高中第一册，其他从这一科的第一册。"""
    if grade >= 10:
        hs = [b for b in g.books if b["stage"] == "高中"]
        if hs:
            return hs[0]["id"]
    return g.books[0]["id"]


def browse_entry(lr, g):
    """还没开始的科目只是看看地图：按年级该学的那一册；还没开课的看第一册；高中看高中第一册。"""
    grade = lr.profile["grade"]
    book = X.book_for_grade(g, grade, lr.profile.get("term", "上")) if grade < 10 else None
    return {"book": book or first_book(g, grade), "unit": 0}


def is_diagnosed(info):
    """这一科摸过底没有。旧档案没有这个字段：当作摸过（不让孩子重摸）。"""
    return "diagnosed" not in info or bool(info["diagnosed"])


def subject_tabs(lr):
    """学习台顶上的科目 tab：ready 摸过底 / diagnose 加了还没摸底 / add 按年级该学、还没加 / later 还没开课。
    初中生四科都显示（初一也能看到化学）；小学生只显示下一年级就开课的科目。"""
    grade = lr.profile["grade"]
    tabs = []
    for subj in X.SUBJECTS:
        g = X.Graph(subj)
        start = X.start_grade(g)
        info = lr.profile["subjects"].get(subj)
        t = {"id": subj, "name": g.name}
        if info:
            lit, total = X.book_progress(g, lr, info["book"])
            t.update(state="ready" if is_diagnosed(info) else "diagnose", book=info["book"],
                     bookName=g.book[info["book"]]["short"], lit=lit, total=total)
        elif start <= grade and (grade >= 10 or X.book_for_grade(g, grade, lr.profile.get("term", "上"))):
            t.update(state="add")   # 这个年级没有这一科的书（比如初三生物）就不显示
        elif start == grade + 1 or 7 <= grade < start:
            t.update(state="later", startText=grade_text(start) + "开始学")
        else:
            continue
        tabs.append(t)
    return tabs


def term_change(lr):
    """过了学期边界（2 月 15 日 / 9 月 1 日）还没换册：给出从哪学期到哪学期，让 AI 问家长一句。"""
    p = lr.profile
    since = p.get("termAt") or p.get("createdAt")
    if not since:
        return None
    try:
        d = date.fromisoformat(since[:10])
    except ValueError:
        return None
    base = X.term_index(d)
    if base % 2 != (0 if p.get("term", "上") == "上" else 1):
        base += 1   # 假期里建档 / 换册，说的是马上开学的那一学期（8 月说「上学期」= 9 月开始的这一学期）
    steps = X.term_index(date.today()) - base
    if steps <= 0:
        return None
    grade, term = X.advance_term(p["grade"], p.get("term", "上"), steps)
    if (grade, term) == (p["grade"], p.get("term", "上")):
        return None
    frm, to = grade_text(p["grade"]) + p.get("term", "上"), grade_text(grade) + term
    return {"from": frm, "to": to, "grade": grade, "term": term, "highSchool": grade >= 10,
            "ask": f"新学期了，地图要换到{to}吗？（学过的都会保留；不换就说「先不换」）"}


def preview_offer(lr):
    """当前这一册点亮 80% 以上、以前学期没缺口、这一册还没问过、也没开预习：问一次要不要预习下一册。"""
    for subj, info in lr.profile["subjects"].items():
        if info.get("preview") or info.get("previewAsked") == info["book"] or not is_diagnosed(info):
            continue
        g = X.Graph(subj)
        nxt = X.next_book(g, info["book"])
        lit, total = X.book_progress(g, lr, info["book"])
        if not nxt or not total or lit / total < 0.8 or lit == total:
            continue
        cur = g.order(info["book"])
        if any(not lr.done(i) for b in g.books if b["order"] < cur for i in X.book_stages(g, b["id"])):
            continue
        return {"subject": subj, "book": info["book"], "nextBook": nxt, "lit": lit, "total": total,
                "ask": f"{g.name}{g.book[info['book']]['short']}已经点亮 {lit}/{total} 关，快学完了。要不要先预习{g.book[nxt]['short']}？"}
    return None


def default_books(g, book):
    """建档规则：当前这一册之前的所有册默认已会。"""
    cur = g.order(book)
    return [b["id"] for b in g.books if b["order"] < cur]


def summary(lr):
    out = {"ok": True, "hasProfile": lr.exists, "home": lr.dir, "skillVersion": U.read_version()["version"],
           "panel": C.panel_state()}
    note = U.notice(lr)
    if note:
        out["update"] = note
    if not lr.exists:
        out["next"] = "没有学习档案：走规划路线，先建档（routes/plan.md）"
        return out
    page = (X.load_json(os.path.join(lr.dir, ".xg-desk.json")) or {}).get("page") or {}
    if page and out["panel"].get("state") == "ready" and (page.get("version") or None) != "v" + out["skillVersion"]:
        # 右侧上次显示的页面不是这一版：WorkBuddy 把更新前的页面留在内存里了（routes/update.md 第 3 步）
        out["panel"].update({"state": "old_page", "pageVersion": page.get("version"),
                             "tellParent": "上一次打开时，右边的学习台还是更新前的旧页面（WorkBuddy 把旧页面留在了内存里）。"
                                           "请家长完全退出 WorkBuddy（菜单栏 WorkBuddy → 退出，或按 ⌘Q；只关窗口不行），再打开、新建任务。"
                                           "已经重开过的话，打开学习台就会换成新的。"})
    p = lr.profile
    out["profile"] = {"nickname": p["nickname"], "age": lr.age(), "grade": grade_text(p["grade"]),
                      "input": p.get("input", "voice"), "subjects": {}}
    if 1 <= p["grade"] <= 4:
        out["explainPace"] = ("每轮只讲 1 个点，最多 2 个紧密相关的点。用 1–3 句短句，"
                              "在对话里只问 1 个小问题就停下，等孩子回答再继续。"
                              "右侧只演示，可用 xg_open_demo 直接传参数，离线才用 demo.py。"
                              "从孩子的话听出已理解当前变化，就用 xg_clear_demo 擦掉对应的图。")
    items = lr.progress["items"]
    for subj, info in p["subjects"].items():
        g = X.Graph(subj)
        counts = {k: 0 for k in X.STATES}
        for i, it in items.items():
            if X.subject_of(i) == subj:
                counts[it["state"]] = counts.get(it["state"], 0) + 1
        out["profile"]["subjects"][subj] = {
            "name": g.name, "book": info["book"], "bookName": g.book[info["book"]]["name"], "unit": info.get("unit"),
            "edition": info.get("edition"), "counts": {X.STATE_LABEL[k]: v for k, v in counts.items() if v},
            "defaultBooks": [b for b in lr.progress.get("defaultBooks", []) if X.subject_of(b) == subj],
            "next": X.frontier(g, lr, info["book"], 3),
            "map": os.path.join(lr.dir, f"闯关地图-{g.name}.html"),
            "diagnosed": is_diagnosed(info), "bookProgress": list(X.book_progress(g, lr, info["book"])),
            "mistakes": {k: v for k, v in M.counts(lr, subj).items() if k != "cleared"},
            **({"preview": info["preview"], "previewName": g.book[info["preview"]]["short"]} if info.get("preview") else {}),
        }
    # 按年级该学、还没加进来的科目（学习台上是「待摸底」tab）
    out["profile"]["notAdded"] = [t["id"] for t in subject_tabs(lr) if t["state"] == "add"]
    tc = term_change(lr)
    if tc:
        out["termChange"] = tc
    po = preview_offer(lr)
    if po:
        out["previewOffer"] = po
    cur = lr.progress.get("current")
    if cur:
        g = X.Graph(X.subject_of(cur))
        out["current"] = g.brief(cur, lr)
        out["current"]["stateLabel"] = X.STATE_LABEL[lr.state(cur)]
    # 练习的文件名以 xg- 开头，复述和补差以日期开头。按写入时间比较两类记录。
    records = []
    if os.path.isdir(lr.records_dir):
        with os.scandir(lr.records_dir) as entries:
            records = [(e.stat().st_mtime_ns, e.name) for e in entries if e.name.endswith(".json") and e.is_file()]
    out["recentRecords"] = [name for _, name in sorted(records)[-5:]]
    return out


# ---------------------------------------------------------------- 地图页面

def map_data(lr, subject):
    """闯关地图要用的全部数据：地图、进度、背景图。网页文件和右侧互动面板（mcp_server.py）共用。"""
    g = X.Graph(subject)
    info = lr.profile["subjects"].get(subject) or browse_entry(lr, g)   # 还没开始的科目：只是看看地图
    cur = g.order(info["book"])
    # 这一科以前的全部学期（孩子能回看已经点亮的）+ 当前册 + 往后两册（看到前面的路）
    ahead = sorted(x["order"] for x in g.books if x["order"] > cur)[:2]
    now = lr.progress.get("current") or ""   # 正在学的那关在更后面的册（家长同意提前学）：那一册也放进来
    now_book = X.book_of(now) if X.subject_of(now) == subject else None
    # 同一知识点也可能出现在更后面的册，保留孩子确认过的那一章。
    chapter = lr.progress.get("currentChapter") if now_book else None
    books = [b for b in g.books if b["order"] <= cur or b["order"] in ahead
             or b["id"] in (now_book, X.book_of(chapter), info.get("preview"))]
    maps = {b["id"]: g.book_map(b["id"]) for b in books}
    p = lr.profile
    progress = {
        "learner": {"nickname": p["nickname"], "grade": grade_text(p["grade"]), "currentBook": info["book"]},
        "defaultBooks": lr.progress.get("defaultBooks", []),
        "current": lr.progress.get("current") if X.subject_of(lr.progress.get("current") or "") == subject else None,
        "currentChapter": chapter,
        "items": {k: {"state": v["state"]} for k, v in lr.progress["items"].items() if X.subject_of(k) == subject},
        # 单元小结：复习过、完成一道难题（难题徽章）的单元。不算星，只在地图终点那一站显示
        "units": {k: {m: v[m] for m in UNIT_MARKS if v.get(m)} for k, v in (lr.progress.get("units") or {}).items() if X.subject_of(k) == subject},
        "preview": info.get("preview"),
        "diagnosed": is_diagnosed(info),
        "browse": subject not in lr.profile["subjects"],
    }
    return {"subject": subject, "subjectName": g.name, "subjects": subject_tabs(lr),
            "books": [[b["id"], b["short"]] for b in books], "maps": maps, "progress": progress, "bg": X.map_backgrounds(),
            "version": U.read_version()["version"], "update": U.pending_version(lr),
            "mistakes": M.for_page(lr, subject)}


def build_map(lr, subject):
    """生成自包含的闯关地图页面：地图数据、进度、背景图都打包进 HTML，直接双击就能打开。"""
    data = map_data(lr, subject)
    boot = "window.XG = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";"
    tpl = X.read_text(os.path.join(X.ASSETS_DIR, "map", "map.html"))
    html = X.fill_page(tpl, XG_BOOT=boot)
    out = os.path.join(lr.dir, f"闯关地图-{data['subjectName']}.html")
    os.makedirs(lr.dir, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out


def refresh_maps(lr, subjects=None):
    """每张地图顶上都有各科 tab 和进度，所以一科变了所有科目的地图文件一起重建（很快）。
    还没开始的科目也生成一张，网页文件里点「看看地图」能打开。subjects 参数只为兼容旧调用。"""
    ids = list(lr.profile["subjects"].keys()) + [t["id"] for t in subject_tabs(lr) if t["id"] not in lr.profile["subjects"]]
    return [build_map(lr, s) for s in ids]


# ---------------------------------------------------------------- 命令

def _switch_archive(lr, build):
    """重新建档（--force）：新档先在工作区/.xg-stage/ 里建好、校验过，再把旧的「学习档案」整个挪到
    工作区/.xg-archives/<旧档案身份>-<时间>/ 备份，最后把新档放到原位。换档过程记在 .xg-switch.json，中途断了下次进锁时按磁盘真实情况收尾
    （xglib.recover_switch）。旧档里的练习、待做任务、学习台状态都跟着旧档走，不会落到新档里。在工作区锁里调用。返回 (新 Learner, 备份路径)。"""
    root = X.workspace_root(lr.dir)
    if os.path.islink(lr.dir) or getattr(os.path, "isjunction", lambda p: False)(lr.dir):
        X.fail("「学习档案」是一个指向别处的链接：为了不把别处的文件搬走，不自动重新建档。请家长先把它换成普通文件夹")
    old_id = X.archive_id(lr) or "noid"
    stamp = datetime.now().strftime("%Y%m%d%H%M%S") + "-" + X.new_archive_id()[:6]
    stage_rel = os.path.join(X.STAGE_DIR, stamp, "学习档案")
    backup_rel = os.path.join(X.BACKUP_DIR, f"{old_id}-{stamp}", "学习档案")
    new = X.Learner(os.path.join(root, stage_rel))
    build(new)
    new.save()
    check = X.Learner(new.dir)
    if not check.exists or check.profile.get("archiveId") != new.profile["archiveId"] or "items" not in check.progress:
        X.remove_stage(root, stamp)
        X.fail("新档案没有建好（校验没通过），原来的档案没动")
    journal = os.path.join(root, X.SWITCH_FILE)
    # 日志按事务编号恢复（xglib.switch_paths 在本机按固定结构重拼路径）；stage / backup 只给人看，统一写成 / 分隔
    X.save_json(journal, {"v": 2, "txn": stamp, "oldId": old_id, "newId": new.profile["archiveId"],
                          "stage": stage_rel.replace(os.sep, "/"), "backup": backup_rel.replace(os.sep, "/"),
                          "at": datetime.now().isoformat(timespec="seconds")})
    os.makedirs(os.path.dirname(os.path.join(root, backup_rel)), exist_ok=True)
    os.rename(lr.dir, os.path.join(root, backup_rel))
    os.rename(new.dir, lr.dir)
    os.remove(journal)
    X.remove_stage(root, stamp, new.profile["archiveId"])
    return X.Learner(lr.dir), os.path.join(root, backup_rel)


def cmd_init(a, lr):
    if lr.exists and not a.force:
        X.fail("已经有学习档案了。要重新建档请加 --force（旧档案会整个备份到 .xg-archives/，新档案从头开始）")
    subj = resolve_subject(a.subject)
    g = X.Graph(subj)
    if not re.fullmatch(r"\d{4}-\d{2}", a.birth or ""):
        X.fail("出生年月格式是 YYYY-MM，例如 2017-09")
    entry = subject_entry(g, a.grade, a.term, a.unit, a.book, a.edition)

    def build(new):
        new.profile = {"schema": "xg-profile/1", "nickname": a.nickname, "birth": a.birth, "grade": a.grade, "term": a.term,
                       "subjects": {subj: entry}, "input": a.input, "createdAt": X.today(), "termAt": X.today(),
                       "archiveId": X.new_archive_id()}
        new.progress = {"schema": "xg-progress/1", "defaultBooks": default_books(g, entry["book"]), "current": None, "items": {},
                        "diagnosisMigrationVersion": DIAG_MIGRATION}
        mark_learned_units(new, g, entry["book"], a.unit)

    backup = None
    if lr.exists:
        lr, backup = _switch_archive(lr, build)
    else:
        build(lr)
        lr.save()
    maps = refresh_maps(lr)
    out = summary(lr)
    out["created"] = True
    if backup:
        out["backup"] = backup
        out["note"] = (f"原来的档案整个备份在 {backup}（练习记录、进度、错题本都在里面）。新档案是全新的："
                       "之前推给学习台的练习、没存好的作答都留在旧档案里，不会算到新档案上")
    out["maps"] = maps
    out["next"] = "建档完成。下一步：对当前这一册已经学过的单元做摸底（kg.py diagnose）"
    X.emit(out)


def cmd_add_subject(a, lr):
    if not lr.exists:
        X.fail("还没有学习档案，先 init")
    subj = resolve_subject(a.subject)
    g = X.Graph(subj)
    grade = a.grade or lr.profile["grade"]
    book, unit = a.book, a.unit
    if a.from_start:
        book, unit = first_book(g, grade), 0   # 从头开始学：第一册第一单元，不用摸底
    elif unit is None:
        X.fail("要给 --unit（这学期学到第几单元，还没开学填 0），或者 --from-start 从头开始学")
    if not book and X.start_grade(g) > grade:
        book = g.books[0]["id"]   # 还没开课的科目（初二看化学）：自学过也从第一册算起
    entry = subject_entry(g, grade, a.term or lr.profile.get("term", "上"), unit, book, a.edition)
    if a.from_start:
        entry["diagnosed"] = "notNeeded"
    if subj in lr.profile["subjects"]:
        # 重新加这一科（比如加了还没摸底、又说从头开始学）：只清掉上次「学到第几单元」先记的预估；
        # 真学过的、人工设的、摸底推断的都留着（旧数据里真学过的条目还挂着预估标记的，把标记去掉）
        for i, it in list(lr.progress["items"].items()):
            if X.subject_of(i) != subj:
                continue
            if node_source(it) == "enrollment":
                del lr.progress["items"][i]
            elif it.get("provisional"):
                it.pop("provisional")
    lr.profile["subjects"][subj] = entry
    keep = [b for b in lr.progress.get("defaultBooks", []) if X.subject_of(b) != subj]
    lr.progress["defaultBooks"] = keep + default_books(g, entry["book"])
    mark_learned_units(lr, g, entry["book"], unit)
    lr.save()
    X.emit({"ok": True, "subject": subj, "entry": entry, "maps": refresh_maps(lr, [subj])})


def cmd_set(a, lr):
    if not lr.exists:
        X.fail("还没有学习档案")
    if a.state not in X.STATES:
        X.fail(f"状态只能是：{', '.join(X.STATES)}")
    g = X.Graph(X.subject_of(a.node))
    if a.node not in g.nodes:
        X.fail(f"图谱里没有这个编号：{a.node}")
    before = lr.state(a.node)
    it = lr.progress["items"].get(a.node, {})
    hist = it.get("history", [])
    hist.append({"state": a.state, "date": X.today(), **({"note": a.note} if a.note else {})})
    it.update({"state": a.state, "date": X.today(), "history": hist[-10:]})
    if a.evidence:
        X.add_evidence(it, a.evidence)
    # 明确设的状态是正式的：去掉「建档预估」的标记，记下来源（真学过的 learning，其他人工设的 manual），之后摸底、重加科目都不会改它
    it.pop("provisional", None)
    it["source"] = "learning" if a.state in LEARNED or learning_evidence(it) else "manual"
    lr.progress["items"][a.node] = it
    if a.state in ("explained", "practiced"):
        if lr.progress.get("current") != a.node:
            lr.progress.pop("currentChapter", None)
        lr.progress["current"] = a.node
    elif a.state in X.DONE and lr.progress.get("current") == a.node:
        lr.progress["current"] = None
        lr.progress.pop("currentChapter", None)
    lr.save()
    out = {"ok": True, "node": g.brief(a.node), "from": X.STATE_LABEL[before], "to": X.STATE_LABEL[a.state],
           "maps": refresh_maps(lr, [X.subject_of(a.node)])}
    if a.state == "mastered":
        book = lr.current_book(g.subject) or X.book_of(a.node)
        out["unlockedNow"] = [g.brief(t, lr) for t in g.unlocks(a.node) if not lr.done(t) and all(lr.done(p) for p in g.prereqs(t))]
        out["next"] = X.frontier(g, lr, book, 3)
    X.emit(out)


def cmd_mark(a, lr):
    if not lr.exists:
        X.fail("还没有学习档案")
    if a.state not in X.STATES:
        X.fail(f"状态只能是：{', '.join(X.STATES)}")
    nodes = [n.strip() for n in a.nodes.split(",") if n.strip()]
    subjects = set()
    for n in nodes:
        g = X.Graph(X.subject_of(n))
        if n not in g.nodes:
            X.fail(f"图谱里没有这个编号：{n}")
        it = dict(lr.progress["items"].get(n) or {})   # 保留以前的历史和证据
        it.pop("provisional", None)
        hist = list(it.get("history") or []) + [{"state": a.state, "date": X.today(), "note": a.note or "批量标记"}]
        it.update(state=a.state, date=X.today(), history=hist[-10:],
                  source="learning" if a.state in LEARNED or learning_evidence(it) else "manual")
        lr.progress["items"][n] = it
        subjects.add(g.subject)
    lr.save()
    X.emit({"ok": True, "count": len(nodes), "state": X.STATE_LABEL[a.state], "maps": refresh_maps(lr, list(subjects))})


def learned_in_book(g, book, unit, from_unit=1):
    """这一册第 from_unit–unit 单元的知识点（unit 给 99 = 整册）。"""
    m = g.book_map(book)
    return [s["id"] for ch in m["chapters"] if from_unit <= ch["order"] <= unit for s in ch["stages"] if X.book_of(s["id"]) == book]


def counts_for_subject(lr, g, book, covered=None):
    """这一册的摸底算不算这一科「摸过底」。covered：摸底合起来测过这一册的哪几个单元（None = 不按单元看，learner.py apply-diagnosis 手动写的）。
    - 这一科现在学的这一册：测过的单元要盖住第 1 到现在学到的单元。只测了第 1 单元、现在学到第 8 单元，第 2–8 单元还是预估，不算摸过底；
    - 这一册还一个单元都没学（刚开学）：往前探的紧挨着的上一册（四上刚开学探三下）。隔了两个学期的旧卷（三上）不算；
    别的册（换学期以前的旧卷、从头学以后补交的旧卷）只更新那一册的进度，不让这一科显示「已摸底」。"""
    info = (lr.profile or {}).get("subjects", {}).get(g.subject) or {}
    cur = info.get("book")
    if not cur:
        return True
    if cur == book:
        if covered is None:
            return True
        upto = min(int(info.get("unit") or 0), len(g.book_map(book)["chapters"]))
        return set(range(1, upto + 1)) <= set(covered)
    if info.get("unit") or cur not in g.book or book not in g.book or info.get("diagnosed") == "notNeeded":
        return False
    earlier = [b for b in g.book if g.order(b) < g.order(cur)]
    return bool(earlier) and book == max(earlier, key=g.order) and (covered is None or bool(covered))


def mark_subject_diagnosed(lr, g, book, covered=None):
    """这一册的摸底算这一科摸过底时，补上「已摸底」的标记（中途断过、标记没写上的也补）。改了返回 True（不写盘）。"""
    info = (lr.profile or {}).get("subjects", {}).get(g.subject)
    if info is None or not counts_for_subject(lr, g, book, covered) or (info.get("diagnosed") and info["diagnosed"] != "notNeeded"):
        return False
    info["diagnosed"] = X.today()
    return True


def known_in_book(lr, book):
    """这一册现在算会的知识点数（默认已会 + 掌握），按合并以后档案里的实际状态数。"""
    return sum(1 for n, it in lr.progress["items"].items() if X.book_of(n) == book and it.get("state") in ("default", "mastered"))


def mark_learned_units(lr, g, book, unit):
    """建档时：孩子说这学期已经学到第 unit 单元，先把这些单元记成「默认已会」（待摸底确认）。
    这样摸底结果万一没拿回来，下一步也是从第 unit+1 单元开始，而不是从第一单元重新学。摸底回来后 apply-diagnosis 会改写。"""
    if not unit or unit <= 0:
        return 0
    note = f"建档：说这学期已学到第 {unit if unit < 99 else '全部'} 单元（待摸底确认）"
    n = 0
    for i in learned_in_book(g, book, unit):
        if node_source(lr.progress["items"].get(i)) not in (None, "enrollment"):
            continue   # 真学过的、人工设的、摸底推断的：预估不盖掉它
        lr.progress["items"][i] = {"state": "default", "provisional": True, "source": "enrollment", "date": X.today(),
                                   "history": [{"state": "default", "date": X.today(), "note": note}]}
        n += 1
    return n


LEARNED = ("explained", "practiced", "mastered")
SOURCES = ("enrollment", "diagnosis", "learning", "manual")


def learning_evidence(it):
    """旧版会把摸底和消错题整卷挂到一个知识点。保留记录，但它们不能锁住此前的摸底推断。"""
    return [e for e in it.get("evidence") or [] if not re.search(
        r"(?:^|[/\\])xg-[A-Za-z0-9_]+-(?:diagnose|redo)-[A-Za-z0-9_-]+\.json$", str(e))]


def node_source(it):
    """这个知识点现在的状态是怎么来的：enrollment 建档时预估 / diagnosis 摸底推断 / learning 真实学习 / manual 人工明确设的。
    新写的条目带 source；以前的条目按状态、证据和历史推断：真学过的（讲解、练习、掌握，或有学习证据，摸底记录不算）一定算 learning；
    再看最后一条历史是谁写的：建档预估写「建档：…」「换到…」，摸底写「摸底：…」，别的（家长说的、learner.py set 写的）都是人工决定。
    1.7.0 的 set 不去掉预估标记 provisional，所以不能先看它：家长明确标了「没学」的条目还挂着它，照样算人工设的，摸底、重加科目都不改。
    没有历史只挂着 provisional 的才是预估。"""
    if not it:
        return None
    if it.get("state") in LEARNED or learning_evidence(it):
        return "learning"
    if it.get("source") in SOURCES:
        return it["source"]
    hist = it.get("history") or []
    if not hist:
        return "enrollment" if it.get("provisional") else "manual"
    last = str((hist[-1] or {}).get("note") or "")
    if re.match(r"摸底：.*(单元|答错)", last):   # 摸底自己写的「摸底：三年级上册 第 1–8 单元」；家长写的「摸底后确认……」是人工的
        return "diagnosis"
    if last.startswith("建档") or last.startswith("换到"):
        return "enrollment"
    return "manual"


def merge_node(old, proposed, note):
    """摸底提议把一个知识点记成 proposed（default 会 / none 没学）：只有预估和以前摸底推断的可以改；
    真学过的、人工设的不动（真学过的这次答错了，回 review：建议复习，状态和星星都留着）。没有变化就原样返回，不重写日期和历史。
    返回 (条目, 动作)：changed / unchanged / keep / review。不写盘。"""
    src = node_source(old)
    if src in ("learning", "manual"):
        return old, ("review" if proposed == "none" and old.get("state") in LEARNED else "keep")
    if old is not None and old.get("state") == proposed and not old.get("provisional"):
        return old, "unchanged"
    item = dict(old or {})
    item.pop("provisional", None)
    hist = list(item.get("history") or []) + [{"state": proposed, "date": X.today(), "note": note}]
    item.update(state=proposed, date=X.today(), source="diagnosis", history=hist[-10:])
    return item, "changed"


def diagnosis_note(g, book, lo, hi):
    """摸底写进历史的那一句：测的是这一册第几到第几单元。"""
    upto = min(hi, len(g.book_map(book)["chapters"]))
    return f"摸底：{g.book[book]['name']} " + (f"第 {lo} 单元" if lo == upto else f"第 {lo}–{upto} 单元"
                                               if lo < upto else "（这一册还没有学过的单元，只记答错的）")


def book_units(m, book):
    """这一册每个知识点在第几单元。同一个知识点可能出现在两个单元里（比如第 6 单元学、第 10 单元总复习又出现），都算。"""
    out = {}
    for ch in m["chapters"]:
        for st in ch["stages"]:
            if X.book_of(st["id"]) == book:
                out.setdefault(st["id"], set()).add(ch["order"])
    return out


def apply_parts(lr, g, book, parts):
    """把几份摸底合并进这一册的进度（不写盘）。parts 按作答先后排，每份 {"units": 这份管的单元, "failed": 答错的知识点,
    "tested": 直接考到的知识点（答对的加答错的；不给就只知道答错的）, "note": 历史里写的}。
    一个单元只归一份（practice.py 定：每个单元取测过它的、做得最晚的那份），所以先后交哪份结果都一样。
    1. 直接作答优先：直接考到的知识点按最近一次考它的那份算，答错记「没学」，答对记「默认已会」（答对只在测过的单元里算）。
       同一个知识点在两个单元里（第 2 单元学、第 3 单元又用到），第 3 单元的摸底没考它，就不会盖掉第 2 单元里答错的那次；
    2. 没直接考到的：每份管的单元里，依赖这份答错、并且最后还是答错的知识点的算「没学」（只在这份管的单元里往下推），其余算「默认已会」。
    每个知识点都经过 merge_node：真学过的、人工设的不改，真学过的这次答错了列进建议复习，也不从它往下推断别的知识点没学。
    需要学的清单按合并以后的最终结果出，和地图一致。返回 {"changed", "needLearn", "reviewSuggested", "parts": [每份的 needLearn / reviewSuggested]}。"""
    m = g.book_map(book)
    items = lr.progress["items"]
    units_of = book_units(m, book)
    covered = {u for p in parts for u in p["units"]}
    protected = lambda n: node_source(items.get(n)) in ("learning", "manual")  # noqa: E731
    order = lambda x: (g.nodes[x].get("chapter", ""), x)  # noqa: E731
    direct = {}   # 知识点 → (哪一份, 答错了没有)：后面的覆盖前面的，就是最近一次
    for i, p in enumerate(parts):
        failed = set(p["failed"])
        for n in set(p.get("tested") or []) | failed:
            direct[n] = (i, n in failed)
    proposals = {}   # 知识点 → (状态, 历史里写的, 算在哪一份头上)
    for i, p in enumerate(parts):
        mine = set(p["units"])
        for n, us in units_of.items():
            if us & mine:
                proposals[n] = ("default", p["note"], i)
    for i, p in enumerate(parts):
        mine = {n for n, us in units_of.items() if us & set(p["units"])}
        stack = [n for n in p["failed"] if direct[n][1] and not protected(n)]   # 后来重测答对了的不再往下推
        seen = set(stack)
        while stack:   # 沿解锁方向往下推：只推这份管的单元里、没直接考到的；直接考到的、真学过的、人工设的挡住
            for t in g.unlocks(stack.pop()):
                if t in mine and t not in direct and t not in seen and not protected(t):
                    seen.add(t)
                    proposals[t] = ("none", p["note"], i)
                    stack.append(t)
    for n, (i, bad) in direct.items():
        if bad:
            proposals[n] = ("none", parts[i]["note"] + ("" if n in proposals else "（答错）"), i)
        elif units_of.get(n, set()) & covered:
            proposals[n] = ("default", parts[i]["note"], i)
    review, changed = set(), 0
    for n, (st, why, _) in proposals.items():
        item, act = merge_node(items.get(n), st, why)
        if act == "changed":
            items[n] = item
            changed += 1
        elif act == "review":
            review.add(n)
    need = {n for n, (st, _, _) in proposals.items() if st == "none" and not protected(n)}
    per = [{"needLearn": sorted((n for n in need if proposals[n][2] == i), key=order),
            "reviewSuggested": sorted((n for n in review if proposals[n][2] == i), key=order)} for i in range(len(parts))]
    return {"changed": changed, "parts": per, "needLearn": sorted(need, key=order), "reviewSuggested": sorted(review, key=order)}


def apply_diagnosis(lr, book, unit, failed, asked=0, receipt=None, from_unit=1):
    """一份摸底结果写进档案，返回结果（不打印）。learner.py apply-diagnosis 手动写摸底时用；
    practice.py 存摸底记录时按单元合并几份（apply_parts），自己写凭据。
    第 from_unit–unit 单元整体算「默认已会」；答错的、以及本册里依赖它的算「没学」（见 apply_parts）。"""
    g = X.Graph(X.subject_of(book))
    if book not in g.book:
        X.fail(f"没有这一册：{book}")
    for n in failed:
        if n not in g.nodes:
            X.fail(f"图谱里没有这个编号：{n}")
    from_unit = max(1, int(from_unit or 1))
    units = sorted(ch["order"] for ch in g.book_map(book)["chapters"] if from_unit <= ch["order"] <= unit)
    r = apply_parts(lr, g, book, [{"units": units, "failed": list(failed),
                                   "note": diagnosis_note(g, book, from_unit, unit)}])
    mark_subject_diagnosed(lr, g, book)
    known = known_in_book(lr, book)   # 合并以后实际算会的（人工设的「没学」、建议复习以外的不多算）
    if receipt is not None:
        lr.progress.setdefault("diagnosisByBook", {})[book] = dict(
            receipt, scope={"kind": "units", "fromUnit": from_unit, "uptoUnit": unit}, algorithmVersion=DIAG_ALGO,
            result={"markedKnown": known, "needLearn": r["needLearn"], "reviewSuggested": r["reviewSuggested"]})
    lr.save()
    return diagnosis_result(lr, g, book, unit, r, known, len(failed), asked)


def diagnosis_result(lr, g, book, unit, r, known, failed_count, asked):
    """回给 AI 的摸底结果。"""
    return {"ok": True, "book": book, "uptoUnit": unit, "markedKnown": known, "changed": r["changed"],
            "needLearn": [g.brief(n, lr) for n in r["needLearn"]],
            "reviewSuggested": [g.brief(n, lr) for n in r["reviewSuggested"]],
            "failRate": round(failed_count / max(1, asked), 2) if asked else None,
            "next": X.frontier(g, lr, lr.current_book(g.subject) or book, 3),
            "maps": refresh_maps(lr, [g.subject])}


def cmd_apply_diagnosis(a, lr):
    """摸底结果：当前这一册已学的单元整体算"默认已会"；答错的知识点、以及本册里依赖它的知识点算"没学"。
    往前探上一册时同样用这个命令（--book 给上一册，--unit 给 99 表示整册）。"""
    if not lr.exists:
        X.fail("还没有学习档案")
    failed = [n.strip() for n in (a.failed or "").split(",") if n.strip()]
    X.emit(apply_diagnosis(lr, a.book, a.unit, failed, a.asked))


def cmd_current(a, lr):
    if not lr.exists:
        X.fail("还没有学习档案")
    if lr.progress.get("current") != a.node:
        lr.progress.pop("currentChapter", None)
    lr.progress["current"] = a.node
    lr.save()
    X.emit({"ok": True, "current": a.node, "maps": refresh_maps(lr, [X.subject_of(a.node)])})


UNIT_MARKS = ("reviewed", "explored")


def require_unit(lr, chapter, mark):
    """预制样题不看进度。实际发送、打开或记章时，按地图当前点亮的关卡核对。"""
    if not lr.exists:
        X.fail("还没有学习档案")
    g = X.Graph(X.subject_of(chapter))
    if chapter not in g.chapter:
        X.fail(f"这不是单元编号：{chapter}（单元编号像 math_3a_rjb_ch8）")
    scope = g.unit_scope(chapter, lr)
    current = scope["current"]
    missing = [i for i in current if not lr.done(i)]
    if not current:
        X.fail("这个单元没有关卡")
    if mark == "reviewed" and len(missing) == len(current):
        X.fail(f"《{g.name_of(chapter)}》单元复习还没解锁，请先点亮本单元至少一关。")
    if mark == "explored" and missing:
        todo = "、".join(g.name_of(i) for i in missing[:3])
        X.fail(f"《{g.name_of(chapter)}》一道难题还没解锁，还差 {len(missing)} 关。先点亮{todo}{'等' if len(missing) > 3 else ''}。")
    return g, scope


def cmd_unit(a, lr):
    """单元小结：单元复习（reviewed）、一道难题（explored）过了就记一笔。不改关卡的星星。"""
    if a.mark not in UNIT_MARKS:
        X.fail("只能记 reviewed（单元复习过了）或 explored（一道难题过了）")
    g, _ = require_unit(lr, a.chapter, a.mark)
    units = lr.progress.setdefault("units", {})
    u = units.setdefault(a.chapter, {})
    u[a.mark] = X.today()
    u.setdefault("history", []).append({"mark": a.mark, "date": X.today(), **({"note": a.note} if a.note else {})})
    u["history"] = u["history"][-10:]
    if a.evidence:
        X.add_evidence(u, a.evidence)
    lr.save()
    X.emit({"ok": True, "unit": a.chapter, "name": g.name_of(a.chapter), "marks": {m: u[m] for m in UNIT_MARKS if u.get(m)},
            "maps": refresh_maps(lr, [g.subject])})


def cmd_preview(a, lr):
    """预习下一册：开了以后 frontier 接着推荐下一册的关（标「预习」）。--decline 只记问过了；--off 关掉。"""
    if not lr.exists:
        X.fail("还没有学习档案")
    subj = resolve_subject(a.subject)
    info = lr.profile["subjects"].get(subj)
    if not info:
        X.fail(f"档案里还没有{X.SUBJECTS[subj]}，先 add-subject")
    g = X.Graph(subj)
    nxt = a.book or X.next_book(g, info["book"])
    if a.off:
        info.pop("preview", None)
    elif a.decline:
        info["previewAsked"] = info["book"]
    else:
        if not nxt or nxt not in g.book or g.order(nxt) <= g.order(info["book"]):
            X.fail(f"{g.name}{g.book[info['book']]['short']}后面没有下一册了")
        info["preview"] = nxt
        info["previewAsked"] = info["book"]
    lr.save()
    out = {"ok": True, "subject": subj, "book": info["book"], "preview": info.get("preview"),
           "next": X.frontier(g, lr, info["book"], 3), "maps": refresh_maps(lr, [subj])}
    if info.get("preview"):
        out["previewName"] = g.book[info["preview"]]["name"]
    X.emit(out)


def cmd_new_term(a, lr):
    """新学期换册（status 给了 termChange、家长同意后）：年级学期往前走，各科换到新的一册。
    上一册里没碰过的关记成「默认已会（学校学过）」；摸底答错、还没补的照样是缺口。高中逐科用 --book 指定。"""
    if not lr.exists:
        X.fail("还没有学习档案")
    p = lr.profile
    if a.skip:
        p["termAt"] = X.today()
        lr.save()
        X.emit({"ok": True, "skipped": True, "grade": grade_text(p["grade"]), "term": p.get("term")})
        return
    tc = term_change(lr)
    grade = a.grade or (tc or {}).get("grade")
    term = a.term or (tc or {}).get("term")
    if not grade or not term:
        X.fail("还没到新学期（status 没有 termChange）。要手动换，给 --grade 和 --term")
    given = {}
    for kv in a.book or []:
        k, _, v = kv.partition("=")
        given[resolve_subject(k.strip())] = v.strip()
    plan, missing = {}, []
    for subj, info in p["subjects"].items():
        g = X.Graph(subj)
        new = given.get(subj) or X.book_for_grade(g, grade, term)
        if new and new not in g.book:
            X.fail(f"没有这一册：{new}")
        if not new and grade >= 10:
            missing.append(f"{g.name}：" + "、".join(f"{b['id']}（{b['name']}）" for b in g.books if b["stage"] == "高中"))
            continue
        plan[subj] = new or info["book"]   # 这个年级没有这一科的书（比如九年级生物）：留在原来那一册
    if missing:
        X.fail("高中不按年级分册，逐科问孩子换到哪一册，用 --book 学科=册 传进来。" + "；".join(missing))
    changed = []
    for subj, new in plan.items():
        info, g = p["subjects"][subj], X.Graph(subj)
        old = info["book"]
        if new == old or g.order(new) < g.order(old):
            continue
        note = f"换到{grade_text(grade)}{term}：{g.book[old]['short']}学校学过（默认已会）"
        n = 0
        passed = [b["id"] for b in g.books if g.order(old) <= b["order"] < g.order(new)]   # 跳过的学期也算学校学过
        for i in (i for b in passed for i in X.book_stages(g, b)):
            if i not in lr.progress["items"]:
                lr.progress["items"][i] = {"state": "default", "provisional": True, "source": "enrollment", "date": X.today(),
                                           "history": [{"state": "default", "date": X.today(), "note": note}]}
                n += 1
        info.update(book=new, unit=0)
        if info.get("preview") and g.order(info["preview"]) <= g.order(new):
            info.pop("preview")
        info.pop("previewAsked", None)
        changed.append({"subject": subj, "from": old, "to": new, "toName": g.book[new]["name"], "markedDefault": n})
    p.update(grade=grade, term=term, termAt=X.today())
    lr.save()
    X.emit({"ok": True, "grade": grade_text(grade), "term": term, "changed": changed,
            "newSubjects": [t["id"] for t in subject_tabs(lr) if t["state"] == "add"],
            "maps": refresh_maps(lr)})


def cmd_record(a, lr):
    if not lr.exists:
        X.fail("还没有学习档案")
    try:
        body = json.loads(a.json) if a.json else {}
    except json.JSONDecodeError as e:
        X.fail(f"--json 不是合法 JSON：{e}")
    safe = re.sub(r"[^\w\-]", "", a.node or "general")[-40:]
    # 同一秒内可能连续记录多条复述。命令已持有工作区锁，逐个检查名称即可。
    stem = f"{X.today()}-{a.kind}-{safe}-{X.now_iso()[11:19].replace(':', '')}"
    name = stem + ".json"
    serial = 1
    while os.path.exists(os.path.join(lr.records_dir, name)):
        serial += 1
        name = f"{stem}-{serial}.json"
    path = os.path.join(lr.records_dir, name)
    X.save_json(path, {"schema": "xg-record/1", "kind": a.kind, "node": a.node, "at": X.now_iso(), **body})
    if a.node and a.node in lr.progress["items"]:
        X.add_evidence(lr.progress["items"][a.node], "records/" + name)
        lr.save()
    X.emit({"ok": True, "path": path})


def main():
    X.utf8_stdout()
    p = argparse.ArgumentParser(description="孩子的学习档案")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("status", "init", "add-subject", "set", "mark", "apply-diagnosis", "record", "map", "current", "unit",
                 "preview", "new-term"):
        sp = sub.add_parser(name)
        sp.add_argument("--home")
    s = sub.choices
    for name in ("init", "add-subject"):
        s[name].add_argument("--subject", required=True)
        s[name].add_argument("--grade", type=int, required=(name == "init"))
        s[name].add_argument("--term", choices=["上", "下"], required=(name == "init"))
        s[name].add_argument("--unit", type=int, required=(name == "init"), help="这学期学到第几单元（还没开学填 0）")
        s[name].add_argument("--book", help="直接指定当前这一册（高中必填）")
        s[name].add_argument("--edition", default="人教版")
    s["add-subject"].add_argument("--from-start", action="store_true", help="从头开始学：这一科第一册第一单元起（高中生从高中第一册），不用摸底")
    s["init"].add_argument("--nickname", required=True)
    s["init"].add_argument("--birth", required=True, help="出生年月 YYYY-MM")
    s["init"].add_argument("--input", default="voice", choices=["voice", "typing"])
    s["init"].add_argument("--force", action="store_true")
    s["set"].add_argument("node")
    s["set"].add_argument("state")
    s["set"].add_argument("--note")
    s["set"].add_argument("--evidence")
    s["mark"].add_argument("--state", required=True)
    s["mark"].add_argument("--nodes", required=True)
    s["mark"].add_argument("--note")
    s["record"].add_argument("--kind", required=True, help="retell / remedy / deepdive / diagnose / feedback …")
    s["record"].add_argument("--node")
    s["record"].add_argument("--json")
    s["apply-diagnosis"].add_argument("--book", required=True)
    s["apply-diagnosis"].add_argument("--unit", type=int, required=True, help="已学到第几单元；整册给 99")
    s["apply-diagnosis"].add_argument("--failed", default="", help="答错的知识点编号，逗号分隔")
    s["apply-diagnosis"].add_argument("--asked", type=int, default=0, help="一共考了几个知识点（用来算错误率）")
    s["map"].add_argument("--subject")
    s["current"].add_argument("node")
    s["unit"].add_argument("chapter", help="单元编号，例如 math_3a_rjb_ch8")
    s["unit"].add_argument("mark", help="reviewed 单元复习过了 / explored 一道难题过了")
    s["unit"].add_argument("--evidence")
    s["unit"].add_argument("--note")
    s["preview"].add_argument("--subject", required=True)
    s["preview"].add_argument("--book", help="预习哪一册（默认紧接着的下一册）")
    s["preview"].add_argument("--decline", action="store_true", help="孩子说先不预习：只记问过了，这一册不再问")
    s["preview"].add_argument("--off", action="store_true", help="关掉预习")
    s["new-term"].add_argument("--book", action="append", help="学科=册，高中逐科给，例如 physics=physics_bx2_rjb")
    s["new-term"].add_argument("--grade", type=int, help="手动指定新年级（默认按日期算）")
    s["new-term"].add_argument("--term", choices=["上", "下"])
    s["new-term"].add_argument("--skip", action="store_true", help="家长说先不换：不再提醒这一学期")
    a = p.parse_args()
    # 改档案的命令都在工作区锁里做（和学习台存档、重新建档互斥）；锁里再读档案，读到的就是这一刻磁盘上的那一份
    try:
        with X.workspace_guard(a.home):
            run(a)
    except X.LockBusy as e:
        X.fail(str(e))
    X.note_usage(a.home)


def run(a):
    lr = X.Learner(a.home)
    if a.cmd == "status":
        X.emit(summary(lr))
    elif a.cmd == "init":
        cmd_init(a, lr)
    elif a.cmd == "add-subject":
        cmd_add_subject(a, lr)
    elif a.cmd == "set":
        cmd_set(a, lr)
    elif a.cmd == "mark":
        cmd_mark(a, lr)
    elif a.cmd == "record":
        cmd_record(a, lr)
    elif a.cmd == "apply-diagnosis":
        cmd_apply_diagnosis(a, lr)
    elif a.cmd == "current":
        cmd_current(a, lr)
    elif a.cmd == "unit":
        cmd_unit(a, lr)
    elif a.cmd == "preview":
        cmd_preview(a, lr)
    elif a.cmd == "new-term":
        cmd_new_term(a, lr)
    elif a.cmd == "map":
        if not lr.exists:
            X.fail("还没有学习档案")
        X.emit({"ok": True, "maps": refresh_maps(lr, [resolve_subject(a.subject)] if a.subject else None)})


if __name__ == "__main__":
    main()
