"""xgteacher-self-study-skills 脚本共用模块：读图谱、读写学习档案、算解锁和下一关、生成地图数据。

只用 Python 标准库。图谱在技能包的 data/kgraph/ 下；孩子的学习档案在当前工作空间的「学习档案/」下。
"""
import contextlib
import json
import glob
import os
import re
import secrets
import sys
import tempfile
import time
from collections import defaultdict
from datetime import date, datetime

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(SKILL_DIR, "data", "kgraph")
ASSETS_DIR = os.path.join(SKILL_DIR, "assets")
SUBJECTS = {"math": "数学", "physics": "物理", "chemistry": "化学", "biology": "生物"}
SUBJECT_BY_NAME = {v: k for k, v in SUBJECTS.items()}
STATES = ("none", "explained", "practiced", "mastered", "default")
DONE = ("mastered", "default")
STATE_LABEL = {"none": "没学", "explained": "讲过", "practiced": "练习通过", "mastered": "举一反三通过", "default": "默认已会"}


def utf8_stdout():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=1))


def fail(msg, code=2):
    emit({"ok": False, "error": msg})
    sys.exit(code)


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


def book_of(node_id):
    m = re.match(r"^(.*?_rjb)", node_id or "")
    return m.group(1) if m else ""


def subject_of(node_id):
    return (node_id or "").split("_")[0]


def today():
    return date.today().isoformat()


# ---------------------------------------------------------------- 图谱

class Graph:
    def __init__(self, subject):
        if subject not in SUBJECTS:
            fail(f"不支持的学科：{subject}（只有 {', '.join(SUBJECTS)}）")
        g = read_json(os.path.join(DATA_DIR, subject + ".json"))
        self.subject = subject
        self.name = g["subjectName"]
        self.books = g["books"]
        self.book = {b["id"]: b for b in self.books}
        self.chapter = {}
        for b in self.books:
            for c in b["chapters"]:
                self.chapter[c["id"]] = dict(c, book=b["id"])
        self.nodes = g["nodes"]
        self.out = defaultdict(lambda: defaultdict(list))   # out[type][s] -> [t]
        self.inn = defaultdict(lambda: defaultdict(list))   # inn[type][t] -> [s]
        self.rel_text = {}
        for e in g["edges"]:
            s, t, typ = e[0], e[1], e[2]
            self.out[typ][s].append(t)
            self.inn[typ][t].append(s)
            if len(e) > 3:
                self.rel_text[(s, t)] = e[3]
        self._exercises = None

    # 基本信息
    def order(self, book_id):
        b = self.book.get(book_id)
        return b["order"] if b else 999

    def name_of(self, i):
        n = self.nodes.get(i)
        return n["name"] if n else i

    def where(self, i):
        """知识点在教材里的位置。"""
        n = self.nodes.get(i, {})
        ch = self.chapter.get(n.get("chapter", ""))
        b = self.book.get(ch["book"] if ch else book_of(i), {})
        out = {"book": b.get("id", ""), "bookName": b.get("name", ""), "bookShort": b.get("short", "")}
        if ch:
            out.update({"chapter": ch["id"], "unit": ch["order"], "unitName": ch["name"]})
        if n.get("section"):
            out["section"] = self.name_of(n["section"])
        return out

    def brief(self, i, prog=None):
        n = self.nodes.get(i, {})
        d = {"id": i, "name": n.get("name", i), "kind": n.get("kind", "")}
        d.update(self.where(i))
        if prog is not None:
            d["state"] = prog.state(i)
        return d

    # 先修：只认同一册或更早学期的（构建时已删掉指向以后学期的噪声）
    def prereqs(self, i):
        return list(self.inn["prerequisites_for"].get(i, []))

    def unlocks(self, i):
        return list(self.out["prerequisites_for"].get(i, []))

    def stage_nodes(self):
        return [i for i, n in self.nodes.items() if n["kind"] in ("concept", "skill")]

    # 习题
    def exercises(self):
        if self._exercises is None:
            self._exercises = []
            for i, n in self.nodes.items():
                if n["kind"] == "exercise":
                    self._exercises.append({"id": i, "stem": n.get("stem", n["name"]), "answer": n.get("answer", ""),
                                            "analysis": n.get("analysis", ""), "type": n.get("type", ""),
                                            "difficulty": n.get("difficulty"), "book": book_of(i),
                                            "nodes": self.out["tests_concept"].get(i, []) + self.out["tests_skill"].get(i, [])})
            p = os.path.join(DATA_DIR, self.subject + "-exercises.json")
            if os.path.exists(p):
                self._exercises += read_json(p)["exercises"]
        return self._exercises

    def exercises_for(self, i, limit=6):
        return [e for e in self.exercises() if i in e["nodes"]][:limit]

    def detail(self, i, prog=None):
        n = self.nodes.get(i)
        if not n:
            fail(f"图谱里没有这个编号：{i}")
        d = self.brief(i, prog)
        for k in ("definition", "description", "formula", "examples", "aliases", "unit", "importance",
                  "instrument", "process", "phenomena", "conclusion", "stem", "answer", "analysis"):
            if n.get(k):
                d[k] = n[k]
        lst = lambda ids: [self.brief(x, prog) for x in ids]
        d["prereqs"] = lst(self.prereqs(i))
        d["unlocks"] = lst(self.unlocks(i))
        d["isA"] = lst(self.out["is_a"].get(i, []))
        d["subTypes"] = lst(self.inn["is_a"].get(i, []))
        d["related"] = [dict(self.brief(x, prog), relation=self.rel_text.get((i, x)) or self.rel_text.get((x, i), ""))
                        for x in self.out["relates_to"].get(i, []) + self.inn["relates_to"].get(i, [])]
        d["experiments"] = lst(self.inn["verifies"].get(i, []))
        d["exercises"] = self.exercises_for(i)
        return d

    # 搜索：按名字、别名、定义找知识点
    def node_score(self, i, text, tb=None):
        """一个知识点和一句话有多像：名字、别名、定义都比。text 要先 norm。"""
        tb = tb if tb is not None else bigrams(text)
        n = self.nodes[i]
        names = [norm(n["name"])] + [norm(a) for a in aliases(n)]
        score = 0.0
        for k, nm in enumerate(names):
            if not nm:
                continue
            if nm == text:
                score = max(score, 100 - k * 5)
            elif len(nm) >= 2 and (nm in text or text in nm):
                score = max(score, 60 + 20 * min(len(nm), len(text)) / max(len(nm), len(text)))
            elif len(text) >= 3 and set(text) <= set(nm):   # 字都在、顺序不同：「乘法笔算」对「笔算乘法」，和同名差不多
                score = max(score, 60 + 30 * len(text) / len(nm))
            score = max(score, 50 * jaccard(tb, bigrams(nm)))
        return score + 15 * jaccard(tb, bigrams(norm(n.get("definition", "") + n.get("description", ""))))

    def find(self, text, books=None, limit=8):
        text = norm(text)
        tb = bigrams(text)
        res = []
        for i in self.stage_nodes():
            if books and book_of(i) not in books:
                continue
            score = self.node_score(i, text, tb)
            if score >= 12:
                res.append((score, i))
        res.sort(key=lambda x: (-x[0], self.order(book_of(x[1]))))
        return [dict(self.brief(i), score=round(s, 1)) for s, i in res[:limit]]

    # 孩子说「我要学除法了」→ 地图上的单元。按单元比（单元名 + 单元里各关的名字），按离孩子当前这一册的远近排：
    # 7 岁说「除法」就落到二下《表内除法》，不会落到「排除法」（只有一关字面带「除法」的推理单元）或高中的复数除法。
    # 课本不是人教版也一样：知识点相同，只是在哪一册、第几单元不同，所以只认内容不认单元号。
    def locate_units(self, text, prog=None, limit=3):
        q = norm(re.sub(r"^(我要|我想|想要|今天|我们|老师|开始|准备|要)?(学|讲|上|复习)?(到)?(了)?", "", str(text)).strip("了。！!？? "))
        if not q:
            return {"query": text, "units": [], "note": "没听出要学什么"}
        for said, book_word in sorted(SPOKEN.items(), key=lambda x: -len(x[0])):   # 孩子的说法 → 课本里的叫法（长的先换）
            q = q.replace(said, book_word)
        qb = bigrams(q)
        cur = prog.current_book(self.subject) if prog and prog.exists else None
        books = sorted(self.books, key=lambda b: b["order"])
        idx = {b["id"]: k for k, b in enumerate(books)}
        ci = idx.get(cur)
        out = []
        for b in books:
            m = self.book_map(b["id"])
            for ch in (m or {}).get("chapters", []):
                un = norm(re.sub(r"^第.+?[章单元]\s*", "", ch["name"]))
                if q == un:
                    su = 100
                elif q in un or (len(un) >= 2 and un in q):
                    su = 70 + 20 * min(len(q), len(un)) / max(len(q), len(un))
                else:
                    su = 60 * jaccard(qb, bigrams(un))
                # 单元里各关：名字、别名、定义都比（「认识分数」对得上《分数的初步认识》，「乘法竖式」对得上「笔算乘法」）
                hits = sorted((self.node_score(st["id"], q, qb) for st in ch["stages"]), reverse=True)
                good = [h for h in hits if h >= 30]
                sn = (0.4 * hits[0] + 4 * min(len(good) - 1, 4)) if good else 0.2 * (hits[0] if hits else 0)
                score = su + sn
                if score < 18:
                    continue
                # 离孩子当前这一册越远越不像：这一册 ×1，下一册 ×0.95（别的版本可能早一学期），上一册 ×0.9，再远就明显降
                if ci is not None:
                    d = idx[b["id"]] - ci
                    score *= {0: 1.0, 1: 0.95, -1: 0.9, 2: 0.7, -2: 0.75}.get(d, max(0.15, 0.6 - 0.1 * abs(d)))
                order = sorted(ch["stages"], key=lambda x: (x["layer"], x["order"]))
                done = [x for x in order if prog and prog.exists and prog.done(x["id"])]
                start = next((x for x in order if not (prog and prog.exists and prog.done(x["id"]))), None)
                if start is None:
                    score *= 0.6   # 这个单元已经全会了：多半说的是后面那个还没学的
                ahead = idx[b["id"]] - ci if ci is not None else 0
                out.append({"score": round(score, 1), "book": b["id"], "bookName": b["name"], "bookShort": b["short"],
                            **({"aheadTerms": ahead} if ahead >= 4 else {}),
                            "chapter": ch["id"], "unit": ch["order"], "unitName": ch["name"],
                            "start": {"id": start["id"], "name": start["name"]} if start else None,
                            "done": len(done), "total": len(order),
                            "matched": [x["name"] for x in sorted(order, key=lambda x: -self.node_score(x["id"], q, qb))][:4]})
        out.sort(key=lambda u: (-u["score"], self.order(u["book"]), u["unit"]))
        top = out[:limit]
        # 有把握：只有一个，或第一名明显领先，或前几名是同一册连着的几个单元（从前面那个开始学）
        sure = bool(top) and (len(top) == 1 or top[0]["score"] - top[1]["score"] >= 12 or top[1]["book"] == top[0]["book"])
        if top:   # 同一册里的几个候选按课本顺序排：从前面那个（还有没学会的关）开始
            same = sorted([u for u in top if u["book"] == top[0]["book"]], key=lambda u: (u["start"] is None, u["unit"]))
            top = same + [u for u in top if u["book"] != top[0]["book"]]
        return {"query": q, "units": top, "sure": sure,
                "note": "先反问一句确认是不是第一个单元（不问第几单元，拿这个单元的一道代表题问「你说的是像这样的吗？」）；"
                        "孩子说是，就把该单元的 chapter 和 start.id（作为 node）一起传给 xg_focus，把学习台带过去；说不是，再拿下一个单元问。"
                        "带 aheadTerms 的单元比孩子现在超前好几个学期，先跟家长确认要不要提前学" +
                        ("" if sure else "。前几个分数接近，第一个不一定对，问的时候别带倾向")}

    # 题目 → 候选知识点：比对相似习题、题目里直接出现的知识点名、定义相似度
    def match_problem(self, text, books=None, limit=5):
        t = norm(text)
        tb = bigrams(re.sub(r"[\d.]+", "#", t))   # 比较题目时数字不算，只看文字结构
        votes = defaultdict(float)
        why = defaultdict(list)
        sims = []
        for e in self.exercises():
            if books and e["book"] not in books:
                continue
            s = jaccard(tb, bigrams(re.sub(r"[\d.]+", "#", norm(e["stem"]))))
            if s > 0.15:
                sims.append((s, e))
        sims.sort(key=lambda x: -x[0])
        for s, e in sims[:8]:
            for nid in e["nodes"]:
                votes[nid] += 40 * s
                why[nid].append(f"像课本习题：{e['stem'][:30]}")
        for i in self.stage_nodes():
            if books and book_of(i) not in books:
                continue
            n = self.nodes[i]
            for nm in [n["name"]] + aliases(n):
                nm2 = norm(nm)
                if len(nm2) >= 2 and nm2 in t:
                    votes[i] += 10 + 2 * len(nm2)
                    why[i].append(f"题目里出现「{nm}」")
                    break
            d = norm(n.get("definition", "") + n.get("description", ""))
            if d:
                s = jaccard(tb, bigrams(d))
                if s > 0.08:
                    votes[i] += 30 * s
        ranked = sorted(votes.items(), key=lambda x: (-x[1], self.order(book_of(x[0]))))[:limit]
        return {"candidates": [dict(self.brief(i), score=round(v, 1), why=why[i][:3]) for i, v in ranked],
                "similarExercises": [{"id": e["id"], "stem": e["stem"][:80], "similarity": round(s, 2),
                                      "nodes": [self.name_of(x) for x in e["nodes"]]} for s, e in sims[:3]]}

    def _stage_sections(self, chapter):
        """地图和出题共用同一套关卡。先按节找，再收直接挂在章上的知识点。"""
        found = {}
        for place in chapter["sections"] + [chapter["id"]]:
            for i in self.inn["appears_in"].get(place, []):
                if self.nodes.get(i, {}).get("kind") in ("concept", "skill"):
                    found.setdefault(i, place if place != chapter["id"] else None)
        return found

    def unit_scope(self, chapter_id, prog=None):
        """同一关可能出现在多册、多章。按地图首次出现划定范围，不按编号前缀或章号猜。"""
        chapter = self.chapter[chapter_id]
        current = self._stage_sections(chapter).keys()
        lit = {i for i in current if prog and prog.done(i)}
        # 无档案、尚未点亮时也能预制样题。真实复习只从已亮关中选主知识点。
        review = lit or set(current)
        order = (self.order(chapter["book"]), chapter["order"])
        earlier = {}
        for other in self.chapter.values():
            if (self.order(other["book"]), other["order"]) < order:
                for i in self._stage_sections(other):
                    if i not in current:
                        earlier[i] = other["id"]
        return {"current": list(current), "earlier": earlier, "review": review,
                "reviewMinNodes": min(3, len(review)), "minPoints": min(3, len(current) + len(earlier))}

    # 一册书的闯关地图数据（地图网页用）
    def book_map(self, book_id):
        b = self.book[book_id]
        chapters, refs_needed = [], set()
        for ch in b["chapters"]:
            sec_of = self._stage_sections(ch)
            items = sorted(sec_of, key=lambda x: (0 if self.nodes[x]["kind"] == "concept" else 1, num_tail(x)))
            inner = [(s, t) for t in items for s in self.prereqs(t) if s in sec_of]
            layer = {}

            def depth(i, stack=()):
                if i in layer:
                    return layer[i]
                if i in stack:
                    return 0
                ps = [s for s, t in inner if t == i]
                layer[i] = 0 if not ps else 1 + max(depth(p, stack + (i,)) for p in ps)
                return layer[i]

            import demo as D   # 这里才导入：demo 自己也导入 xglib
            stages = []
            for k, i in enumerate(items):
                n = self.nodes[i]
                needs = [s for s in self.prereqs(i) if s not in sec_of]
                far = [t for t in self.unlocks(i) if t not in sec_of and self.order(book_of(t)) >= b["order"]]
                refs_needed.update(needs + far)
                stages.append({"id": i, "kind": n["kind"], "name": n["name"],
                               "text": (n.get("definition") or n.get("description") or "").strip(),
                               "formula": n.get("formula", ""), "layer": depth(i), "order": k,
                               "needs": needs, "unlocksFar": far, **({"sec": sec_of[i]} if i in sec_of else {})})
                # 这一关配的画板（中文名）。只有知识点名字本身对上的专门画板才写 demo（地图会请 AI 一开始就打开）；
                # 按小节、单元名字配上的写 demoMaybe（AI 先判断合不合适）；只有知识关系图的两样都不写
                how, name = D.plan(D.suggest(self, i))
                if how != "talk":
                    stages[-1]["demo" if how == "open" else "demoMaybe"] = name
            nxt = []
            for t in self.out["leads_to"].get(ch["id"], []):
                if t in self.chapter:
                    tb = self.book[self.chapter[t]["book"]]
                    nxt.append({"id": t, "name": self.chapter[t]["name"], "book": tb["name"]})
            secs = [{"id": x, "name": self.name_of(x)} for x in ch["sections"] if any(st.get("sec") == x for st in stages)]
            chapters.append({"id": ch["id"], "order": ch["order"], "name": ch["name"], "stages": stages,
                             "roads": [[s, t] for s, t in inner], "next": nxt, "sections": secs})
        refs = {}
        for i in sorted(refs_needed):
            w = self.where(i)
            refs[i] = {"name": self.name_of(i), "book": w["book"], "bookName": w["bookName"],
                       "ch": w.get("chapter", ""), "chName": w.get("unitName", "")}
        return {"id": book_id, "name": b["name"], "short": b["short"], "chapters": chapters, "refs": refs}


# 孩子、家长嘴里的说法 → 课本里的叫法（检索单元时先换掉）
SPOKEN = {"竖式": "笔算", "列竖式": "笔算", "列竖式算": "笔算", "用竖式算": "笔算", "竖式计算": "笔算", "怎么算": "", "九九表": "乘法口诀", "背口诀": "乘法口诀", "小数点": "小数", "百分比": "百分数",
          "x": "方程", "未知数": "方程", "加减乘除": "四则运算", "应用题": "解决问题", "几何": "图形"}


def aliases(n):
    a = n.get("aliases") or []
    return [a] if isinstance(a, str) else list(a)


def norm(s):
    s = str(s or "").strip().lower()
    s = s.translate(str.maketrans("０１２３４５６７８９（）：，。！？＋－×÷＝", "0123456789():,.!?+-*/="))
    return re.sub(r"[\s$\\{}]|mathrm|frac", "", s)


def bigrams(s):
    return {s[i:i + 2] for i in range(len(s) - 1)} or ({s} if s else set())


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def num_tail(i):
    m = re.search(r"(\d+)$", i)
    return int(m.group(1)) if m else 0


# ---------------------------------------------------------------- 学习档案

def add_evidence(entry, link):
    """自动存档和老师确认学习状态可能引用同一份记录。每个条目只挂一次。"""
    evidence = entry.setdefault("evidence", [])
    if link in evidence:
        return False
    evidence.append(link)
    return True


class Learner:
    """孩子工作空间里的「学习档案/」。"""

    def __init__(self, home=None):
        base = home or os.environ.get("XG_HOME") or os.getcwd()
        # 一律用绝对路径：--home . 时交给右侧面板的工作区、网页路径也是完整的
        self.dir = os.path.abspath(base if os.path.basename(os.path.normpath(base)) == "学习档案" else os.path.join(base, "学习档案"))
        _finish_switch(os.path.dirname(self.dir))
        self.profile_path = os.path.join(self.dir, "profile.json")
        self.progress_path = os.path.join(self.dir, "progress.json")
        self.records_dir = os.path.join(self.dir, "records")
        self.profile = load_json(self.profile_path)
        self.progress = load_json(self.progress_path) or {"schema": "xg-progress/1", "defaultBooks": [], "current": None, "items": {}}

    @property
    def exists(self):
        return self.profile is not None

    def state(self, i):
        it = self.progress["items"].get(i)
        if it and it.get("state"):
            return it["state"]
        return "default" if book_of(i) in self.progress.get("defaultBooks", []) else "none"

    def done(self, i):
        return self.state(i) in DONE

    def reload(self):
        """重新从磁盘读档案和进度：长时间运行的服务、别的进程可能刚改过（改共享文件前在 archive_lock 里调）。"""
        self.profile = load_json(self.profile_path)
        self.progress = load_json(self.progress_path) or self.progress
        return self

    def fresh(self):
        """严格按磁盘重读（进了工作区锁以后用）：档案可能刚被整个换掉（重新建档），文件没了就是没了，不沿用内存里旧档的进度。"""
        self.profile = load_json(self.profile_path)
        self.progress = load_json(self.progress_path) or {"schema": "xg-progress/1", "defaultBooks": [], "current": None, "items": {}}
        return self

    def save(self):
        os.makedirs(self.records_dir, exist_ok=True)
        save_json(self.progress_path, self.progress)
        if self.profile is not None:
            save_json(self.profile_path, self.profile)

    def age(self, on=None):
        b = (self.profile or {}).get("birth")
        if not b:
            return None
        y, m = map(int, b.split("-")[:2])
        on = on or date.today()
        return on.year - y - (1 if on.month < m else 0)

    def current_book(self, subject):
        return ((self.profile or {}).get("subjects", {}).get(subject) or {}).get("book")


def load_json(p):
    try:
        return read_json(p)
    except FileNotFoundError:
        return None


def save_json(p, obj):
    """先写到同一文件夹里独有的临时文件再换上去：几个进程同时写同一个文件也不会互相删掉对方的临时文件。"""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=os.path.basename(p) + ".", suffix=".tmp", dir=os.path.dirname(p))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


class LockBusy(Exception):
    """锁被别的进程拿着、等到时间还没放。"""


@contextlib.contextmanager
def file_lock(path, wait=20.0, stale=120.0, busy="正在忙，请稍后再试"):
    """用锁文件让几个进程（学习台的服务、AI 跑的脚本）排队，Windows 也能用。上一个持有者崩了没放的锁 stale 秒后作废。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    end = time.time() + wait
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(path) > stale:
                    os.remove(path)
                    continue
            except OSError:
                continue
            if time.time() >= end:
                raise LockBusy(busy)
            time.sleep(0.05)
    try:
        yield
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def archive_lock(lr, wait=20.0):
    """同一个学习档案的共享文件（progress.json、错题本、.xg-desk.json）一次只让一个进程改：进锁以后重新读，改完再放。"""
    return file_lock(os.path.join(lr.dir, ".xg-saves", "档案.lock"), wait, busy="学习档案正在被另一处更新，请稍后再试")


# ---------------------------------------------------------------- 工作区锁和换档
# 锁放在「学习档案」外面（工作区/.xg-workspace.lock）：重新建档会把整个「学习档案」换掉，放在里面的锁会跟着换，挡不住正在存档的进程。
# 加锁顺序固定：工作区锁 → 同一套练习的存档锁 → 档案锁。同一个进程里可以重入（MCP 服务处理一次调用时会层层调用到）。
WORKSPACE_LOCK = ".xg-workspace.lock"
SWITCH_FILE = ".xg-switch.json"
BACKUP_DIR = ".xg-archives"
STAGE_DIR = ".xg-stage"
_guards = {}


def workspace_root(home=None):
    """工作区根目录（「学习档案」所在的文件夹）。--home、XG_HOME、当前目录、直接给「学习档案」都归到这里。"""
    base = os.path.abspath(home or os.environ.get("XG_HOME") or os.getcwd())
    return os.path.dirname(base) if os.path.basename(os.path.normpath(base)) == "学习档案" else base


def note_usage(home=None):
    """只由面向用户的入口调用，内部读档、自动轮询和自动更新不计。"""
    import usage
    usage.start(workspace_root(home))


def _os_lock(f, wait, busy):
    end = time.time() + wait
    while True:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except OSError:
            if time.time() >= end:
                raise LockBusy(busy)
            time.sleep(0.05)


def _os_unlock(f):
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_UN)
    except OSError:
        pass


def _finish_switch(root):
    """上次重新建档中途断了（留着换档日志）：任何脚本一读档案就先收尾，不等到下一个存档的命令。
    不然像画板这样不拿工作区锁的命令会在原位置新建一个空的「学习档案」，挡住自动恢复。收尾不了就照常往下（写档案的命令会拿锁、报忙）。"""
    if not os.path.exists(os.path.join(root, SWITCH_FILE)) or _guards.get(os.path.normcase(os.path.realpath(root))):
        return
    try:
        with workspace_guard(root, wait=5):
            pass
    except LockBusy:
        pass


@contextlib.contextmanager
def workspace_guard(home=None, wait=20.0):
    """整个工作区一次只让一个进程改档案：重新建档（换掉整个「学习档案」）和存练习记录、出题、改进度互斥。
    用系统文件锁，进程退出自动释放。进锁后先处理上次没做完的换档。不要拿着它等网络、等孩子作答。"""
    root = workspace_root(home)
    key = os.path.normcase(os.path.realpath(root))
    if _guards.get(key):
        _guards[key] += 1
        try:
            yield root
        finally:
            _guards[key] -= 1
        return
    try:
        os.makedirs(root, exist_ok=True)   # 第一次建档：工作区文件夹可能还没有
        f = open(os.path.join(root, WORKSPACE_LOCK), "a+b")
    except OSError as e:
        # 拿不到锁就不往下做（不然两个第一次建档会互相覆盖）
        raise LockBusy(f"工作区文件夹不能写（{e.strerror or e}）：没有改动学习档案。请换一个可以写的文件夹再试") from None
    try:
        _os_lock(f, wait, "学习档案正在被另一处更新（比如正在重新建档或存档），请稍后再试")
        _guards[key] = 1
        try:
            recover_switch(root)
            yield root
        finally:
            _guards.pop(key, None)
            _os_unlock(f)
    finally:
        f.close()


def glob_in(folder, *pattern):
    """在 folder 里按通配符找文件。folder 本身原样当路径用（工作区名里可能有 [ ] * ? 这些通配符字符），只有 pattern 部分是通配符。"""
    return glob.glob(os.path.join(glob.escape(folder), *pattern))


def _archive_id_at(arc):
    return (load_json(os.path.join(arc, "profile.json")) or {}).get("archiveId") if os.path.isdir(arc) else None


TXN_RE = re.compile(r"\d{14}-[0-9a-f]{6}")          # 一次换档的事务编号：时间 + 6 位随机
ARCHIVE_ID_RE = re.compile(r"[0-9a-f]{16}|noid")


def switch_paths(root, j):
    """换档日志 → 这次换档的暂存目录和备份目录。不直接用日志里的路径字符串（在 Windows 上写的日志拿到 macOS 上，
    分隔符不认，拆出来的上一级可能就是工作区本身）：只取事务编号和旧档案身份，按固定的目录结构在本机重新拼。
    第一版日志只记了路径：两种分隔符都认，拆开以后必须正好是 .xg-stage/<事务编号>/学习档案 和
    .xg-archives/<旧身份>-<事务编号>/学习档案，否则认不出，返回 None（调用方保留现场，不清理）。"""
    old, txn = j.get("oldId"), j.get("txn")
    split = lambda v: [p for p in re.split(r"[\\/]+", str(v or "")) if p]  # noqa: E731
    if not txn:
        parts = split(j.get("stage"))
        txn = parts[1] if len(parts) == 3 and parts[0] == STAGE_DIR and parts[2] == "学习档案" else None
        if txn and split(j.get("backup")) != [BACKUP_DIR, f"{old}-{txn}", "学习档案"]:
            txn = None
    if not (isinstance(txn, str) and TXN_RE.fullmatch(txn) and isinstance(old, str) and ARCHIVE_ID_RE.fullmatch(old)):
        return None
    return {"txn": txn, "stage": os.path.join(root, STAGE_DIR, txn, "学习档案"),
            "backup": os.path.join(root, BACKUP_DIR, f"{old}-{txn}", "学习档案")}


def _plain_dir(p):
    """普通文件夹：不是链接（也不是 Windows 的目录联接）。"""
    return os.path.isdir(p) and not os.path.islink(p) and not getattr(os.path, "isjunction", lambda x: False)(p)


def _child_of(p, parent):
    return os.path.dirname(os.path.realpath(p)) == os.path.realpath(parent)


def remove_stage(root, txn, new_id=None):
    """删掉一次换档的暂存目录 工作区/.xg-stage/<事务编号>。只删这一层，而且要样样核对过：编号格式对、两层都是普通文件夹、
    真实位置就在工作区的 .xg-stage 下面、里面只有这次建的「学习档案」（它的档案身份是这次的新身份或者还没有）。
    有一样对不上就不删（留着不碍事，删错了找不回来）。返回删没删。"""
    import shutil
    stage_root, top = os.path.join(root, STAGE_DIR), os.path.join(root, STAGE_DIR, str(txn))
    if not (isinstance(txn, str) and TXN_RE.fullmatch(txn) and _plain_dir(stage_root) and _plain_dir(top)
            and _child_of(stage_root, root) and _child_of(top, stage_root)):
        return False
    inside = os.listdir(top)
    if any(e != "学习档案" for e in inside):
        return False
    arc = os.path.join(top, "学习档案")
    if inside and (not _plain_dir(arc) or _archive_id_at(arc) not in (None, new_id)):
        return False
    shutil.rmtree(top)
    return True


def recover_switch(root):
    """重新建档换目录时中断了（.xg-switch.json 还在）：按磁盘上真实的档案身份收尾。在工作区锁里调用。
    - 原位置是新档案：换档已经完成，删日志（暂存目录核对过才删）；
    - 原位置还是旧档案：这次换档没生效，删日志（暂存目录核对过才删）；
    - 旧档案已经挪进备份、原位置空着（或者只有中途别的程序新建的、没有 profile.json 的空壳）：把旧档案放回去，空壳挪到一边留着；
    - 别的情况、日志认不出：保留现场，什么都不动，报「忙」请家长联系技术支持。"""
    path = os.path.join(root, SWITCH_FILE)
    j = load_json(path)
    if not j:
        return
    arc = os.path.join(root, "学习档案")
    p = switch_paths(root, j) if isinstance(j, dict) else None
    old_id, new_id = (j.get("oldId"), j.get("newId")) if isinstance(j, dict) else (None, None)
    cur = _archive_id_at(arc) if _plain_dir(arc) else None
    if cur and cur in (new_id, old_id):
        if p:
            remove_stage(root, p["txn"], new_id)
        os.remove(path)
        return
    if p and _plain_dir(p["backup"]) and _archive_id_at(p["backup"]) == old_id:
        if not os.path.lexists(arc):
            os.rename(p["backup"], arc)
            os.remove(path)
            return
        if _plain_dir(arc) and cur is None and not os.path.exists(os.path.join(arc, "profile.json")):
            aside = os.path.join(root, BACKUP_DIR, f"stray-{p['txn']}-{time.strftime('%Y%m%d%H%M%S')}", "学习档案")
            os.makedirs(os.path.dirname(aside), exist_ok=True)
            os.rename(arc, aside)
            os.rename(p["backup"], arc)
            os.remove(path)
            return
    raise LockBusy("上次重新建档没做完，现在的档案和记录对不上（.xg-switch.json）：先别存档，档案和备份都原样留着，请家长联系技术支持")


def new_archive_id():
    return secrets.token_hex(8)


def archive_id(lr, wait=10.0):
    """这份学习档案的身份：建档时随机生成（以前建的档第一次用到时补上），存在 profile.json 里，整个档案搬到别处也跟着走。
    学习台按它分开存还没存好的作答：同一个文件夹换了个孩子重新建档，身份就变了，看不到、也复制不了上一个孩子的作答。"""
    if not lr.profile:
        return None
    if not lr.profile.get("archiveId"):
        with archive_lock(lr, wait):
            prof = load_json(lr.profile_path)
            if prof is None:
                return None
            if not prof.get("archiveId"):
                prof["archiveId"] = new_archive_id()
                save_json(lr.profile_path, prof)
            lr.profile["archiveId"] = prof["archiveId"]
    return lr.profile["archiveId"]


def book_for_grade(graph, grade, term):
    """年级 + 上下册 → 这一学科对应的书。高中不按年级分册，需要明确给出。"""
    if grade >= 10:
        return None
    code = f"{grade}{'a' if term == '上' else 'b'}"
    for b in graph.books:
        if b["id"].split("_")[1] in (code, str(grade)):
            return b["id"]
    return None


# ---------------------------------------------------------------- 下一关

def frontier(graph, prog, book_id, limit=6):
    """最近发展区：自己还没会、但先修都会了的知识点。当前这册优先，其次是以前学期留下的缺口，再其次是下一册。"""
    cur = graph.order(book_id)
    ranked = []
    # 册的 order 不是连续数字（七上 70、七下 80…），按排好的顺序取当前这册后面的两册
    after = [b["id"] for b in sorted(graph.books, key=lambda x: x["order"]) if b["order"] > cur][:2]
    # 下一册只在两种情况下推荐：开了预习（learner.py preview），或者当前这册已经全学完
    info = (((getattr(prog, "profile", None) or {}).get("subjects") or {}).get(graph.subject) or {})
    preview = info.get("preview") if info.get("book") == book_id else None
    if preview:
        after = [preview]
    else:
        lit, total = book_progress(graph, prog, book_id)
        if lit < total:
            after = []
    for b in graph.books:
        # 当前这册、以前的册；当前这册学完了，接着往后两册找（比如七上全会了就到七下）
        if not (b["id"] == book_id or b["order"] < cur or b["id"] in after):
            continue
        m = graph.book_map(b["id"])
        order_in = {}
        if m:
            for ch in m["chapters"]:
                for s in ch["stages"]:
                    order_in.setdefault(s["id"], (ch["order"], s["layer"], s["order"]))
        for i in (order_in or {}):
            if book_of(i) != b["id"] or prog.done(i):
                continue
            if all(prog.done(p) for p in graph.prereqs(i)):
                tier = 0 if b["id"] == book_id else (1 if b["order"] < cur else 2)
                ranked.append(((tier, -b["order"] if tier == 1 else b["order"] if tier == 2 else 0) + order_in[i], i))
    ranked.sort()
    top = ranked[:limit]
    # 开了预习：推荐里至少留一个位置给下一册（不然当前册没学完时永远轮不到）
    if preview and limit >= 2 and not any(k[0] == 2 for k, _ in top):
        first = next((r for r in ranked if r[0][0] == 2), None)
        if first:
            top = top[:limit - 1] + [first]
    out = []
    for key, i in top:
        d = graph.brief(i, prog)
        d["why"] = ("当前这一册，先修都会了", "以前学期的缺口，先修都会了",
                    "预习下一册" if preview else "当前这一册已经学完，接着学下一册")[key[0]]
        if key[0] == 2:
            d["preview"] = True
        out.append(d)
    return out


def book_stages(graph, book_id, *, include_borrowed=False):
    """按地图顺序列出关卡，同一关跨单元出现只计一次。换册和检查前册缺口时只看各册自己的关卡。"""
    m = graph.book_map(book_id) or {"chapters": []}
    return list(dict.fromkeys(s["id"] for ch in m["chapters"] for s in ch["stages"]
                              if include_borrowed or book_of(s["id"]) == book_id))


def book_progress(graph, prog, book_id):
    """与学习台的 uniqueStages 一致，地图上的前册先修也参与计数。默认已会也算点亮。"""
    ids = book_stages(graph, book_id, include_borrowed=True)
    return sum(1 for i in ids if prog.done(i)), len(ids)


def start_grade(graph):
    """这一科从几年级开课：第一册是 math_1a / physics_8a / chemistry_9a / biology_7a；高中册算 10。"""
    code = graph.books[0]["id"].split("_")[1]
    m = re.match(r"\d+", code)
    return int(m.group()) if m and code[0].isdigit() else 10


def next_book(graph, book_id):
    later = [b["id"] for b in sorted(graph.books, key=lambda x: x["order"]) if b["order"] > graph.order(book_id)]
    return later[0] if later else None


# 学期边界：2 月 15 日起是下学期，9 月 1 日起是新学年的上学期
def term_index(d):
    if d.month >= 9:
        return d.year * 2
    return (d.year - 1) * 2 + (1 if (d.month, d.day) >= (2, 15) else 0)


def advance_term(grade, term, steps):
    for _ in range(max(0, steps)):
        if term == "上":
            term = "下"
        else:
            grade, term = min(grade + 1, 12), "上"
    return grade, term


def backfill_chain(graph, prog, node, max_depth=4):
    """补差：沿先修往回找还没会的，按从最底层到最上层排好。"""
    order, seen = [], set()

    def visit(i, d):
        if i in seen or d > max_depth:
            return
        seen.add(i)
        for p in graph.prereqs(i):
            if not prog.done(p):
                visit(p, d + 1)
        if i != node and not prog.done(i):
            order.append(i)

    visit(node, 0)
    return [graph.brief(i, prog) for i in order]


def diagnostic_plan(graph, book_id, upto_unit, per_unit=2):
    """建档摸底：当前学期已学的单元里，每单元挑最能说明问题的几个知识点（重要的、靠后的），附课本习题当出题参考。"""
    m = graph.book_map(book_id)
    picks = []
    for ch in m["chapters"]:
        if ch["order"] > upto_unit:
            continue
        own = [s for s in ch["stages"] if book_of(s["id"]) == book_id] or ch["stages"]
        own.sort(key=lambda s: (0 if graph.nodes[s["id"]].get("importance") == "重要" else 1, -s["layer"], 0 if s["kind"] == "concept" else 1))
        for s in own[:per_unit]:
            picks.append({"unit": ch["order"], "unitName": ch["name"], "id": s["id"], "name": s["name"], "kind": s["kind"],
                          "text": s["text"], "formula": s["formula"],
                          "prereqsInUnit": [graph.name_of(a) for a, b in ch["roads"] if b == s["id"]],
                          "seedExercises": [{"stem": e["stem"][:120], "answer": str(e.get("answer", ""))[:60]} for e in graph.exercises_for(s["id"], 2)]})
    return picks


# ---------------------------------------------------------------- 品牌与页面素材（闯关地图、练习网页共用）

BRAND_TEXT = "小高老师 · AI 自学 skill"
VISUAL_TYPES = {"fraction", "array", "groups", "numberline", "clock", "bars", "shape", "counters"}


def logo_data_uri():
    import base64
    with open(os.path.join(ASSETS_DIR, "brand", "logo.jpg"), "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


def visuals_js():
    return read_text(os.path.join(ASSETS_DIR, "common", "visuals.js"))


def host_js():
    """页面外框：右侧面板回传（MCP Apps）+ 三种版式 + 太挤提示。"""
    return read_text(os.path.join(ASSETS_DIR, "common", "host.js"))


def fill_page(tpl, **parts):
    """把模板里的占位符换成实际内容，并检查品牌标识还在（硬性要求：每个页面都要有小高老师 logo 和名称）。"""
    ver = (load_json(os.path.join(SKILL_DIR, "version.json")) or {}).get("version", "")
    html = (tpl.replace("__XG_LOGO__", logo_data_uri()).replace("/*__XG_VISUALS__*/", visuals_js())
            .replace("/*__XG_HOST__*/", host_js()).replace("__XG_VERSION__", "v" + ver if ver else ""))
    for k, v in parts.items():
        html = html.replace("/*__" + k + "__*/", v)
    if "data:image/jpeg;base64," not in html or "小高老师" not in html or "AI 自学 skill" not in html:
        fail("页面缺少小高老师品牌标识，模板被改坏了")
    return html


def check_visual(v):
    """检查示意图参数，返回错误列表。"""
    if not isinstance(v, dict) or v.get("type") not in VISUAL_TYPES:
        return [f"visual.type 只能是 {', '.join(sorted(VISUAL_TYPES))}"]
    t, errs = v["type"], []
    need = {"fraction": ["parts"], "array": ["rows", "cols"], "groups": ["groups", "each"], "numberline": ["from", "to"],
            "clock": ["h"], "bars": ["rows"], "shape": ["kind"], "counters": ["count"]}[t]
    for k in need:
        if k not in v:
            errs.append(f"visual（{t}）缺少 {k}")
    return errs


def clean_svg(svg):
    """题目配图只允许纯 SVG 图形：去掉脚本、事件和外链。"""
    if not svg:
        return ""
    svg = str(svg)
    if not re.match(r"^\s*<svg[\s>]", svg, re.I):
        return ""
    svg = re.sub(r"<\s*(script|foreignObject|iframe|image)[\s\S]*?(</\s*\1\s*>|/>)", "", svg, flags=re.I)
    svg = re.sub(r"\son\w+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", svg, flags=re.I)
    svg = re.sub(r"(href\s*=\s*[\"'])\s*(javascript:|https?:)[^\"']*", r"\1#", svg, flags=re.I)
    return svg


def log_dir():
    """诊断日志目录（右侧面板、检查更新共用）；XG_LOG_DIR 可改（测试用）。"""
    return os.environ.get("XG_LOG_DIR") or os.path.join(os.path.expanduser("~"), ".xgteacher-self-study", "logs")


def diag_log(kind, line):
    """往诊断日志追加一行（kind：panel / update）。写不进去也不影响学习。"""
    try:
        d = log_dir()
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f"{kind}-{datetime.now().strftime('%Y-%m-%d')}.log"), "a", encoding="utf-8") as f:
            f.write(datetime.now().strftime("%H:%M:%S.%f")[:-3] + "  " + str(line).replace("\n", " ")[:600] + "\n")
    except OSError:
        pass


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def map_backgrounds():
    """学习台地图的背景图（彩色手绘插画，tools/gen_backgrounds.sh 生成），按场景顺序给 data URI；没有就空列表（页面画线稿）。"""
    import base64
    out = []
    for f in sorted(glob_in(os.path.join(ASSETS_DIR, "map", "bg"), "scene-*.jpg")):
        with open(f, "rb") as fh:
            out.append("data:image/jpeg;base64," + base64.b64encode(fh.read()).decode())
    return out
