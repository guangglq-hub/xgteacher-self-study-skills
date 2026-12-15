"""xgteacher-self-study-skills 脚本测试。运行：python3 -m unittest discover -s tests -v（在项目根目录）"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "xgteacher-self-study-skills")
SCRIPTS = os.path.join(SKILL, "scripts")
sys.path.insert(0, SCRIPTS)
import xglib as X  # noqa: E402


# 测试的面板日志写到临时目录，不弄脏家长电脑上真的诊断日志
TEST_LOG_DIR = tempfile.mkdtemp(prefix="xg-test-logs-")
os.environ["XG_LOG_DIR"] = TEST_LOG_DIR


def run(script, *args, home, ok=True, scripts=SCRIPTS, env=None):
    # 测试默认不联网查更新、不读家长电脑上真的 WorkBuddy 配置
    e = dict(os.environ, XG_UPDATE_OFF="1", XG_MCP_CONFIG=os.path.join(tempfile.gettempdir(), "xg-test-no-such-mcp.json"),
             XG_LOG_DIR=TEST_LOG_DIR)
    e.update(env or {})
    p = subprocess.run([sys.executable, os.path.join(scripts, script), *args, "--home", home],
                       capture_output=True, text=True, encoding="utf-8", cwd=home, env=e)
    out = json.loads(p.stdout) if p.stdout.strip() else {}
    if ok and p.returncode != 0:
        raise AssertionError(f"{script} {args} 失败：{p.stdout}{p.stderr}")
    return p.returncode, out


class GraphData(unittest.TestCase):
    def test_no_dangling_no_cycles_no_later_prereqs(self):
        for subj in X.SUBJECTS:
            g = X.Graph(subj)
            for typ, outs in g.out.items():
                for s, ts in outs.items():
                    self.assertIn(s, g.nodes, f"{subj} {typ} 起点不存在 {s}")
                    for t in ts:
                        self.assertIn(t, g.nodes, f"{subj} {typ} 终点不存在 {t}")
            for i, n in g.nodes.items():
                self.assertTrue(n["name"].strip(), f"{subj} 空名字 {i}")
            for typ in ("prerequisites_for", "is_a"):
                color = {}

                def dfs(v):
                    color[v] = 1
                    for w in g.out[typ].get(v, []):
                        if color.get(w) == 1:
                            self.fail(f"{subj} {typ} 有环：{v} -> {w}")
                        if w not in color:
                            dfs(w)
                    color[v] = 2
                sys.setrecursionlimit(10000)
                for v in list(g.out[typ]):
                    if v not in color:
                        dfs(v)
            for s, ts in g.out["prerequisites_for"].items():
                for t in ts:
                    self.assertLessEqual(g.order(X.book_of(s)), g.order(X.book_of(t)), f"以后学期的先修没删：{s}->{t}")

    def test_book_maps_cover_every_chapter(self):
        g = X.Graph("math")
        for b in g.books:
            m = g.book_map(b["id"])
            self.assertEqual(len(m["chapters"]), len(b["chapters"]))
        ch8 = next(c for c in g.book_map("math_3a_rjb")["chapters"] if c["order"] == 8)
        self.assertEqual(ch8["name"], "分数的初步认识")
        self.assertIn(["math_3a_rjb_skl16", "math_3a_rjb_cpt26"], ch8["roads"])

    def test_map_tells_ai_to_open_boards_without_waiting(self):
        """地图发给 AI 的话分量最重：写明这一关的现成画板、一开始就开，不能再写「需要时才用」。"""
        st = {s["id"]: s for c in X.Graph("physics").book_map("physics_8b_rjb")["chapters"] for s in c["stages"]}
        self.assertEqual(st["physics_8b_rjb_cpt59"]["demo"], "浮力")
        self.assertNotIn("demo", st.get("physics_8b_rjb_exe1", {}))
        page = X.read_text(os.path.join(X.ASSETS_DIR, "map", "map.html"))
        self.assertIn("不用等我要", page)
        self.assertNotIn("需要看变化时才用右侧画板", page)

    def test_sections_and_all_stages(self):
        """初高中知识点按节标注；每一科每一册都能生成地图，且每个单元都有关卡。"""
        for subj in X.SUBJECTS:
            g = X.Graph(subj)
            for b in g.books:
                m = g.book_map(b["id"])
                self.assertTrue(all(c["stages"] for c in m["chapters"]), f"{b['id']} 有空单元")
        c = X.Graph("chemistry").book_map("chemistry_bx1_rjb")["chapters"][1]
        self.assertGreater(len(c["sections"]), 1)
        self.assertTrue(all(st.get("sec") for st in c["stages"]))

    def test_unit_question_scope_matches_all_subject_maps(self):
        # 复用的知识点可能在多册出现。按地图走到该单元为止，应正好等于出题范围。
        for subject in X.SUBJECTS:
            g = X.Graph(subject)
            seen = set()
            for book in g.books:
                for chapter in g.book_map(book["id"])["chapters"]:
                    with self.subTest(chapter=chapter["id"]):
                        scope = g.unit_scope(chapter["id"])
                        ids = {i["id"] for i in chapter["stages"]}
                        self.assertEqual(set(scope["current"]), ids)
                        self.assertEqual(set(scope["earlier"]), seen - ids)
                        self.assertEqual(scope["review"], ids)
                        self.assertEqual(scope["minPoints"], min(3, len(seen | ids)))
                        seen.update(ids)

    def test_find_and_match(self):
        g = X.Graph("math")
        self.assertEqual(g.find("分子")[0]["id"], "math_3a_rjb_cpt27")
        r = g.match_problem("哥哥吃了一个西瓜的3/8，弟弟吃了2/8，两人一共吃了这个西瓜的几分之几？")
        self.assertIn("同分母分数加法", [c["name"] for c in r["candidates"][:2]])
        r = g.match_problem("把24个苹果平均分给6个小朋友，每人分几个？")
        self.assertEqual(r["candidates"][0]["name"], "平均分")


class Locate(unittest.TestCase):
    """孩子说「我要学 XX」→ 地图上的单元：按年级排，哪个版本的课本都行；结果要求先反问确认。"""

    @classmethod
    def setUpClass(cls):
        cls.homes = {}
        for key, birth, grade, term in (("2上", "2019-03", "2", "上"), ("3上", "2018-03", "3", "上"), ("4上", "2017-03", "4", "上")):
            h = tempfile.mkdtemp(prefix="xg-test-")
            run("learner.py", "init", "--nickname", "小禾", "--birth", birth, "--grade", grade, "--term", term,
                "--unit", "1", "--subject", "math", home=h)
            cls.homes[key] = h

    @classmethod
    def tearDownClass(cls):
        for h in cls.homes.values():
            shutil.rmtree(h, ignore_errors=True)

    def loc(self, who, text):
        return run("kg.py", "locate", text, "--subject", "math", home=self.homes[who])[1]

    def test_division_by_grade(self):
        d = self.loc("2上", "我要学除法了")
        top = d["units"][0]
        self.assertEqual((top["bookShort"], top["unitName"]), ("二下", "表内除法（一）"))   # 同一册几个除法单元，从前面那个开始
        self.assertTrue(d["sure"])
        self.assertIn("反问", d["note"])
        self.assertTrue(top["start"]["id"].startswith("math_2b"))
        self.assertFalse(any("推理" in u["unitName"] for u in d["units"]))   # 7 岁说的除法不是「排除法」
        self.assertEqual(self.loc("4上", "除法")["units"][0]["unitName"], "除数是两位数的除法")

    def test_spoken_words_and_word_order(self):
        self.assertEqual(self.loc("3上", "乘法竖式")["units"][0]["unitName"], "多位数乘一位数")   # 竖式 → 笔算，「乘法笔算」对「笔算乘法」
        self.assertEqual(self.loc("4上", "乘法竖式")["units"][0]["unitName"], "三位数乘两位数")
        self.assertEqual(self.loc("3上", "列竖式算除法")["units"][0]["unitName"], "除数是一位数的除法")
        self.assertEqual(self.loc("3上", "认识分数")["units"][0]["unitName"], "分数的初步认识")

    def test_far_ahead_is_flagged(self):
        top = self.loc("2上", "有理数")["units"][0]
        self.assertGreaterEqual(top.get("aheadTerms", 0), 4)
        self.assertEqual(self.loc("2上", "我要学了")["units"], [])


class LearnerFlow(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="xg-test-")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def init_kid(self):
        return run("learner.py", "init", "--nickname", "小禾", "--birth", "2017-09", "--grade", "3", "--term", "上",
                   "--unit", "8", "--subject", "数学", home=self.home)[1]

    def test_status_without_profile(self):
        _, out = run("learner.py", "status", home=self.home)
        self.assertFalse(out["hasProfile"])
        self.assertNotIn("explainPace", out)

    def test_early_grades_explain_one_point_then_wait(self):
        for grade in (1, 4, 5):
            run("learner.py", "init", "--force", "--nickname", "小禾", "--birth", "2017-09", "--grade", str(grade),
                "--term", "上", "--unit", "0", "--subject", "math", home=self.home)
            status = run("learner.py", "status", home=self.home)[1]
            if grade <= 4:
                for phrase in ("1 个点", "最多 2 个", "1–3 句", "在对话里", "等孩子回答",
                               "右侧只演示", "xg_open_demo", "xg_clear_demo"):
                    self.assertIn(phrase, status["explainPace"])
            else:
                self.assertNotIn("explainPace", status)

    def test_init_defaults_and_map(self):
        out = self.init_kid()
        subj = out["profile"]["subjects"]["math"]
        self.assertEqual(subj["book"], "math_3a_rjb")
        self.assertEqual(subj["defaultBooks"], ["math_1a_rjb", "math_1b_rjb", "math_2a_rjb", "math_2b_rjb"])
        html = X.read_text(out["maps"][0])
        self.assertIn("window.XG = ", html)
        self.assertNotIn("/*__XG_BOOT__*/", html)
        self.assertIn("data:image/jpeg;base64,", html)
        self.assertIn("AI 自学 skill", html)
        self.assertNotIn("__XG_LOGO__", html)
        # 已经建档再 init 要报错
        code, _ = run("learner.py", "init", "--nickname", "x", "--birth", "2017-09", "--grade", "3", "--term", "上",
                      "--unit", "1", "--subject", "math", home=self.home, ok=False)
        self.assertNotEqual(code, 0)

    def test_subject_grade_checks(self):
        code, out = run("learner.py", "init", "--nickname", "x", "--birth", "2017-09", "--grade", "3", "--term", "上",
                        "--unit", "1", "--subject", "物理", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        self.assertIn("没有", out["error"])
        code, out = run("learner.py", "init", "--nickname", "x", "--birth", "2009-09", "--grade", "10", "--term", "上",
                        "--unit", "1", "--subject", "math", home=self.home, ok=False)
        self.assertIn("--book", out["error"])
        run("learner.py", "init", "--nickname", "x", "--birth", "2009-09", "--grade", "10", "--term", "上",
            "--unit", "1", "--subject", "math", "--book", "math_bx1_rjb", home=self.home)

    def test_map_includes_earlier_books(self):
        _, out = run("learner.py", "init", "--nickname", "x", "--birth", "2010-02", "--grade", "10", "--term", "上",
                     "--unit", "2", "--subject", "chemistry", "--book", "chemistry_bx1_rjb", home=self.home)
        html = X.read_text(out["maps"][0])
        self.assertIn('"chemistry_9a_rjb"', html)   # 初中化学（默认已会）也能回看
        self.assertIn('"sections"', html)

    def test_diagnosis_set_and_unlock(self):
        # 建档说学到第 7 单元（和下面摸底的范围一致）；第 8 单元还没学，补差时要从那里找
        run("learner.py", "init", "--nickname", "小禾", "--birth", "2017-09", "--grade", "3", "--term", "上",
            "--unit", "7", "--subject", "数学", home=self.home)
        _, d = run("kg.py", "diagnose", "--subject", "math", "--unit", "7", home=self.home)
        self.assertTrue(all(i["unit"] <= 7 for i in d["items"]))
        _, ap = run("learner.py", "apply-diagnosis", "--book", "math_3a_rjb", "--unit", "7",
                    "--failed", "math_3a_rjb_cpt4", "--asked", "14", home=self.home)
        weak = [x["name"] for x in ap["needLearn"]]
        self.assertIn("时间单位的换算", weak)
        self.assertIn("时间的加减计算", weak)  # 依赖答错知识点的也算没学
        _, nx = run("kg.py", "next", "--subject", "math", home=self.home)
        self.assertEqual(nx["next"][0]["name"], "时间单位的换算")
        run("learner.py", "set", "math_3a_rjb_cpt4", "explained", home=self.home)
        _, st = run("learner.py", "status", home=self.home)
        self.assertEqual(st["current"]["id"], "math_3a_rjb_cpt4")
        _, m = run("learner.py", "set", "math_3a_rjb_cpt4", "mastered", home=self.home)
        self.assertIn("时间的加减计算", [x["name"] for x in m["unlockedNow"]])
        _, bf = run("kg.py", "backfill", "math_3a_rjb_cpt29", home=self.home)
        self.assertEqual([x["name"] for x in bf["toLearnFirst"]], ["用图形表示分数", "分数"])
        code, _ = run("learner.py", "set", "math_3a_rjb_cpt4", "great", home=self.home, ok=False)
        self.assertNotEqual(code, 0)

    def test_record(self):
        self.init_kid()
        _, r = run("learner.py", "record", "--kind", "retell", "--node", "math_3a_rjb_cpt26",
                   "--json", '{"points": {"平均分": "讲到了"}}', home=self.home)
        self.assertTrue(os.path.exists(r["path"]))


SPEC = {
    "node": "math_3a_rjb_cpt26", "step": "practice",
    "items": [
        {"type": "choice", "q": "涂色部分是几分之几？", "options": ["1/2", "1/3", "1/4", "3/4"], "answer": 2,
         "svg": "<svg viewBox='0 0 10 10' onload='alert(1)'><script>alert(1)</script><circle r='4'/></svg>"},
        {"type": "truefalse", "q": "随便切成 3 块，每块是 1/3。", "answer": False},
        {"type": "fill", "q": "3 段是几分之几？", "answer": ["3/8"]},
        {"type": "match", "q": "连线", "pairs": [["1/2", "二分之一"], ["2/3", "三分之二"]]},
        {"type": "order", "q": "从小到大", "items": ["1/8", "1/4", "1/2"]},
    ],
}


def fake_trace(session, step, node, results):
    items = [{"qid": f"q{k + 1}", "node": n, "attempts": [{"t": 1000, "answer": "x", "correct": f}],
              "hints": 0, "timeMs": 1000, "firstTry": f, "finalCorrect": f} for k, (n, f) in enumerate(results)]
    by = {}
    for n, f in results:
        b = by.setdefault(n, {"total": 0, "firstTry": 0, "final": 0})
        b["total"] += 1
        b["firstTry"] += f
        b["final"] += f
    return {"schema": "xg-trace/2", "session": session, "node": node, "step": step, "items": items,
            "summary": {"total": len(items), "firstTryCorrect": sum(f for _, f in results),
                        "finalCorrect": sum(f for _, f in results), "hints": 0, "durationMs": 5000, "byNode": by}}


class StartingPoint(unittest.TestCase):
    """实测反馈：说了七上学过了、摸底也做了，还是从第一单元有理数开始学。"""

    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="xg-start-")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def init(self, unit):
        return run("learner.py", "init", "--nickname", "小禾", "--birth", "2013-09", "--grade", "7", "--term", "上",
                   "--unit", str(unit), "--subject", "math", home=self.home)[1]

    def test_units_already_learned_are_not_the_starting_point(self):
        out = self.init(5)
        nxt = out["profile"]["subjects"]["math"]["next"]
        g = X.Graph("math")
        chapters = {s["id"]: ch["order"] for ch in g.book_map("math_7a_rjb")["chapters"] for s in ch["stages"]}
        self.assertTrue(nxt)
        self.assertTrue(all(chapters.get(d["id"], 99) > 5 for d in nxt), nxt)   # 不会再从第一单元开始

    def test_whole_book_learned_moves_on_to_the_next_book(self):
        out = self.init(99)
        nxt = out["profile"]["subjects"]["math"]["next"]
        self.assertTrue(nxt)
        self.assertTrue(all(d["id"].startswith("math_7b_") for d in nxt), nxt)
        self.assertIn("下一册", nxt[0]["why"])

    def test_diagnosis_record_is_applied_as_soon_as_it_is_saved(self):
        import base64
        self.init(5)
        g = X.Graph("math")
        learned = [s["id"] for ch in g.book_map("math_7a_rjb")["chapters"] if ch["order"] <= 5 for s in ch["stages"]
                   if s["id"].startswith("math_7a_")]
        wrong, right = learned[0], learned[-1]
        spec = {"step": "diagnose", "title": "摸底", "items": [
            {"type": "truefalse", "q": "a", "answer": True, "node": wrong, "hint": "h", "explain": "e"},
            {"type": "truefalse", "q": "b", "answer": True, "node": right, "hint": "h", "explain": "e"},
            {"type": "truefalse", "q": "c", "answer": True, "node": right, "hint": "h", "explain": "e"}]}
        p = os.path.join(self.home, "spec.json")
        X.write_json_file(p, spec, ensure_ascii=False)
        session = run("practice.py", "build", p, home=self.home)[1]["session"]
        trace = fake_trace(session, "diagnose", None, [(wrong, False), (right, True), (right, True)])
        rec = "XGR0." + base64.urlsafe_b64encode(json.dumps(trace).encode()).decode().rstrip("=")
        out = run("practice.py", "result", rec, home=self.home)[1]
        applied = out["diagnosisApplied"]
        self.assertEqual(applied[0]["book"], "math_7a_rjb")
        self.assertIn(wrong, applied[0]["needLearn"])
        st = X.read_json(os.path.join(self.home, "学习档案", "progress.json"))["items"]
        self.assertEqual(st[wrong]["state"], "none")
        self.assertEqual(st[right]["state"], "default")


class Practice(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="xg-test-")
        self.dl = tempfile.mkdtemp(prefix="xg-dl-")
        run("learner.py", "init", "--nickname", "小禾", "--birth", "2017-09", "--grade", "3", "--term", "上",
            "--unit", "8", "--subject", "math", home=self.home)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.dl, ignore_errors=True)

    def build(self, spec):
        p = os.path.join(self.home, "spec.json")
        X.write_json_file(p, spec, ensure_ascii=False)
        return run("practice.py", "build", p, home=self.home, ok=False)

    def test_build_sanitizes_and_embeds(self):
        code, out = self.build(SPEC)
        self.assertEqual(code, 0, out)
        html = X.read_text(out["page"])
        self.assertIn("window.XG_PRACTICE = ", html)
        self.assertNotIn("alert(1)", html)
        self.assertNotIn("/*__XG_PRACTICE__*/", html)

    def test_brand_and_visual(self):
        spec = dict(SPEC, items=SPEC["items"] + [{"type": "choice", "q": "几分之几？", "options": ["1/2", "1/4", "3/4", "1/3"], "answer": 1,
                                                   "visual": {"type": "fraction", "parts": 4, "shade": 1, "label": False}}])
        code, out = self.build(spec)
        self.assertEqual(code, 0, out)
        html = X.read_text(out["page"])
        self.assertIn("小高老师", html)
        self.assertIn("AI 自学 skill", html)
        self.assertIn("data:image/jpeg;base64,", html)   # logo 已打包进页面
        self.assertIn("window.XGVisual", html)          # 示意图组件已打包进页面
        self.assertNotIn("__XG_LOGO__", html)
        bad = dict(SPEC, items=SPEC["items"][:3] + [{"type": "truefalse", "q": "x", "answer": True, "visual": {"type": "pie"}}])
        code, out = self.build(bad)
        self.assertNotEqual(code, 0)
        self.assertTrue(any("visual" in e for e in out["errors"]))

    def test_result_from_pasted_record(self):
        """孩子在完成页点「复制学习记录」粘贴回来的文字：XGR1. + base64url(deflate-raw(JSON))"""
        import base64
        import zlib
        _, out = self.build(SPEC)
        s = out["session"]
        tr = fake_trace(s, "practice", "math_3a_rjb_cpt26", [("math_3a_rjb_cpt26", True)] * 3 + [("math_3a_rjb_cpt26", False)] * 2)
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        raw = co.compress(json.dumps(tr).encode()) + co.flush()
        text = "这是我的学习记录：XGR1." + base64.urlsafe_b64encode(raw).decode().rstrip("=")
        _, r = run("practice.py", "result", text, home=self.home)
        self.assertEqual(r["source"], "学习记录（逐题完整）")
        self.assertFalse(r["evaluation"]["passed"])
        self.assertEqual(len(r["evaluation"]["wrongOrSlow"]), 2)
        self.assertTrue(os.path.exists(r["saved"]))
        plain = "XGR0." + base64.urlsafe_b64encode(json.dumps(tr).encode()).decode().rstrip("=")
        _, r0 = run("practice.py", "result", plain, home=self.home)
        self.assertEqual(r0["evaluation"]["total"], 5)
        code, bad = run("practice.py", "result", "XGR1.abc", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        _, k = run("practice.py", "result", f"XG-{s[-4:].upper()}-5-3-3-0", home=self.home)
        self.assertIn("只有结果码", k["evaluation"]["note"])

    def test_process_from_ops(self):
        """提交前的操作流水：自己改对、犹豫、答得太快、离开页面；接着往后打（1 → 12）不算修改"""
        import base64
        _, out = self.build(SPEC)
        s = out["session"]
        tr = fake_trace(s, "practice", "math_3a_rjb_cpt26", [("math_3a_rjb_cpt26", True)] * 4 + [("math_3a_rjb_cpt26", False)])
        tr["items"][0].update(type="fill", keys=3, dels=1, awayMs=12000, ops=[
            {"t": 3200, "op": "type", "v": "2"}, {"t": 3500, "op": "away", "ms": 12000},
            {"t": 16100, "op": "type", "v": "1"}, {"t": 17000, "op": "submit", "v": "1", "ok": True}])
        tr["items"][1].update(type="fill", ops=[
            {"t": 2000, "op": "type", "v": "1"}, {"t": 3500, "op": "type", "v": "12"}, {"t": 4000, "op": "submit", "v": "12", "ok": True}])
        tr["items"][2].update(type="multi", ops=[
            {"t": 1000, "op": "pick", "v": "A"}, {"t": 2000, "op": "unpick", "v": "A"}, {"t": 3000, "op": "pick", "v": "A"},
            {"t": 4000, "op": "submit", "v": "A", "ok": True}])
        tr["items"][3].update(type="match", ops=[
            {"t": 1500, "op": "link", "v": "1/2 → 二分之一"}, {"t": 6000, "op": "submit", "v": "…", "ok": True}])
        tr["items"][4].update(type="choice", ops=[{"t": 1200, "op": "submit", "v": "B", "ok": False}])
        rec = "XGR0." + base64.urlsafe_b64encode(json.dumps(tr, ensure_ascii=False).encode()).decode().rstrip("=")
        _, r = run("practice.py", "result", rec, home=self.home)
        ev = r["evaluation"]
        pr = {p["qid"]: p for p in ev["process"]}
        self.assertTrue(any(f.startswith("自己改对") for f in pr["q1"]["flags"]))
        self.assertTrue(any(f.startswith("中途离开页面") for f in pr["q1"]["flags"]))
        self.assertEqual(pr["q1"]["drafts"], ["2", "1"])
        self.assertIn("输入 2", pr["q1"]["timeline"])
        self.assertNotIn("q2", pr)                      # 1 → 12 是接着打，不算改
        self.assertTrue(any(f.startswith("犹豫") for f in pr["q3"]["flags"]))
        self.assertNotIn("q4", pr)                      # 一次连好没有特点
        self.assertTrue(any(f.startswith("答得太快") for f in pr["q5"]["flags"]))
        self.assertEqual(ev["processSummary"]["自己改对"], 1)
        self.assertEqual(ev["processSummary"]["犹豫"], 1)
        s2 = self.build(SPEC)[1]["session"]   # 同一编号、内容不一样的记录不会覆盖原记录：旧版记录换一套练习编号
        old = dict(tr, session=s2, schema="xg-trace/1", items=[{k: v for k, v in it.items() if k != "ops"} for it in tr["items"]])
        _, r1 = run("practice.py", "result", "XGR0." + base64.urlsafe_b64encode(json.dumps(old).encode()).decode().rstrip("="), home=self.home)
        self.assertNotIn("process", r1["evaluation"])  # 旧版记录照样能读

    def test_build_rejects_bad_spec(self):
        bad = dict(SPEC, items=[{"type": "choice", "q": "x", "options": ["a", "a"], "answer": 9}])
        code, out = self.build(bad)
        self.assertNotEqual(code, 0)
        self.assertTrue(out["errors"])

    def test_collect_practice_and_code(self):
        _, out = self.build(SPEC)
        s = out["session"]
        tr = fake_trace(s, "practice", "math_3a_rjb_cpt26", [("math_3a_rjb_cpt26", True)] * 4 + [("math_3a_rjb_cpt26", False)])
        X.write_json_file(os.path.join(self.dl, f"xg-x-practice-{s} (1).json"), tr)
        _, c = run("practice.py", "collect", s, "--dir", self.dl, home=self.home)
        self.assertTrue(c["evaluation"]["passed"])
        self.assertTrue(os.path.exists(c["saved"]))
        _, k = run("practice.py", "code", f"XG-{s[-4:].upper()}-10-5-7-1", home=self.home)
        self.assertFalse(k["evaluation"]["passed"])
        self.assertEqual(k["evaluation"]["node"], "math_3a_rjb_cpt26")

    def test_collect_diagnose(self):
        spec = {"step": "diagnose", "items": [
            {"type": "truefalse", "q": "a", "answer": True, "node": "math_3a_rjb_cpt4"},
            {"type": "truefalse", "q": "b", "answer": True, "node": "math_3a_rjb_cpt26"},
            {"type": "truefalse", "q": "c", "answer": True, "node": "math_3a_rjb_cpt26"}]}
        code, out = self.build(spec)
        self.assertEqual(code, 0, out)
        s = out["session"]
        tr = fake_trace(s, "diagnose", None, [("math_3a_rjb_cpt4", False), ("math_3a_rjb_cpt26", True), ("math_3a_rjb_cpt26", False)])
        X.write_json_file(os.path.join(self.dl, f"xg-diagnose-diagnose-{s}.json"), tr)
        _, c = run("practice.py", "collect", s, "--dir", self.dl, home=self.home)
        self.assertEqual(c["evaluation"]["failedNodes"], ["math_3a_rjb_cpt4"])
        self.assertEqual(c["evaluation"]["knownNodes"], ["math_3a_rjb_cpt26"])

    def test_collect_missing(self):
        code, out = run("practice.py", "collect", "pnothere", "--dir", self.dl, home=self.home, ok=False)
        self.assertEqual(code, 3)
        self.assertFalse(out["found"])


class ItemCheck(unittest.TestCase):
    """图文一致、图不泄露答案、自画图不越界（实测反馈：算式印在图下、题干说左右图是上下）。"""

    def setUp(self):
        import itemcheck
        self.ic = itemcheck

    def errs(self, *items):
        return self.ic.check_items({"items": list(items)})

    def test_simultaneous_departure_needs_a_clear_reference_event(self):
        for q in ("甲车从车站出发，在终点掉头。乙车同时出发。",
                  "动点P从A出发，到B后立即返回。动点Q同时由B出发。"):
            self.assertTrue(any("同时" in e and "歧义" in e for e in self.errs({"type": "solve", "q": q})[0]))
        for q in ("t = 0 时，P、Q 分别从 A、B 同时出发。P 到达 B 后折返。Q 到达 A 时，两点同时停止。",
                  "P 从 A 出发，到达 B 后折返。P 第一次到达 B 时，Q 才从 B 出发。",
                  "P 从 A 出发，到达 B 后折返。t = 0 时，Q 从 B 出发。",
                  "甲从学校出发。乙同时从家出发。", "两人同时出发，同时到达。"):
            self.assertEqual(self.errs({"type": "solve", "q": q})[0], [], q)

    def test_sign_convention_must_be_stated(self):
        # 实测：「向东 8 米 / 向西 8 米」连 +8 / −8，题里没说哪个记正，孩子反过来连被判错
        it = {"type": "match", "q": "相反意义的量要一个记正、一个记负，把每个量和它的记法连起来",
              "pairs": [["零上 5℃", "+5"], ["零下 5℃", "−5"], ["向东 8 米", "+8"], ["向西 8 米", "−8"]], "hint": "h", "explain": "e"}
        errs = self.errs(it)[0]
        self.assertTrue(any("东 / 西" in e and "swap" in e for e in errs), errs)
        self.assertEqual(self.errs(dict(it, swap=[["向东 8 米", "向西 8 米"]]))[0], [])     # 允许整组反过来连
        self.assertEqual(self.errs(dict(it, q="规定向东为正，把每个量和它的记法连起来"))[0], [])  # 题干写清约定
        self.assertEqual(self.errs({"type": "fill", "q": "向东走 5 米记作 +5 米，向西走 3 米记作多少米？", "answer": "-3",
                                    "hint": "h", "explain": "e"})[0], [])
        self.assertEqual(self.errs({"type": "choice", "q": "小明向东走 5 步又向西走 2 步，一共走了几步？", "options": ["7", "3"],
                                    "answer": 0, "hint": "h", "explain": "e"})[0], [])      # 没用正负数，不管

    def test_up_then_down_same_percent_is_not_unchanged(self):
        # 实测：「股票第一天涨 2%、第二天跌 2%，两天不涨不跌」判成对，孩子答错（正确）反被判错
        q = "一支股票第一天涨了 2%，第二天跌了 2%，两天合起来不涨不跌，记作 0%。"
        self.assertTrue(any("0.9996" in e for e in self.errs({"type": "truefalse", "q": q, "answer": True, "hint": "h", "explain": "e"})[0]))
        self.assertEqual(self.errs({"type": "truefalse", "q": q, "answer": False, "hint": "h",
                                    "explain": "1.02 × 0.98 = 0.9996，不是不变，是少了"})[0], [])
        self.assertTrue(self.errs({"type": "fill", "q": "先提价 10%，再降价 10%，现价比原价变化了（ ）%", "answer": "0", "hint": "h", "explain": "e"})[0])

    def test_caption_matches_visuals_js(self):
        c = self.ic.caption
        self.assertEqual(c({"type": "groups", "groups": 4, "each": 2, "mode": "add", "showAnswer": False}), "2 + 2 + 2 + 2 = ?")
        self.assertEqual(c({"type": "groups", "groups": 3, "each": 4}), "3 × 4 = 12")
        self.assertEqual(c({"type": "array", "rows": 3, "cols": 5, "showAnswer": False}), "3 × 5 = ?")
        self.assertEqual(c({"type": "fraction", "parts": 4, "shade": 1}), "1/4")
        self.assertEqual(c({"type": "counters", "count": 9, "take": 3}), "9 − 3 = 6")
        self.assertIsNone(c({"type": "groups", "groups": 4, "each": 2, "label": False}))
        self.assertIsNone(c({"type": "bars", "rows": []}))

    def test_formula_printed_under_figure_is_an_error(self):
        q = {"type": "choice", "q": "每个盘子里 2 个苹果，一共 4 盘。哪个算式是对的？",
             "visual": {"type": "groups", "groups": 4, "each": 2, "mode": "add", "showAnswer": False},
             "options": ["2+2+2", "4+2", "2+2+2+2", "4+4"], "answer": 2, "hint": "h", "explain": "e"}
        errors, _ = self.errs(q)
        self.assertTrue(any("label" in e and "2+2+2+2" in e for e in errors), errors)
        q["visual"]["label"] = False
        self.assertEqual(self.errs(q), ([], []))
        frac = {"type": "fill", "q": "涂色部分是几分之几？", "visual": {"type": "fraction", "parts": 4, "shade": 1},
                "answer": ["1/4"], "hint": "h", "explain": "e"}
        self.assertTrue(self.errs(frac)[0])
        result = {"type": "fill", "q": "一共有几个？", "visual": {"type": "array", "rows": 3, "cols": 5},
                  "answer": "15", "hint": "h", "explain": "e"}
        self.assertTrue(any("showAnswer" in e for e in self.errs(result)[0]))
        result["visual"]["showAnswer"] = False
        self.assertEqual(self.errs(result)[0], [])

    def test_left_right_words_with_reflowing_figure_is_an_error(self):
        q = {"type": "choice", "q": "左边的线段比右边长多少？",
             "visual": {"type": "bars", "rows": [{"label": "小明", "value": 8}, {"label": "小红", "value": 5}]},
             "options": ["2", "3", "4"], "answer": 1, "hint": "h", "explain": "e"}
        self.assertTrue(any("上下" in e for e in self.errs(q)[0]))
        q["q"] = "小明的线段比小红的长多少？"
        self.assertEqual(self.errs(q), ([], []))
        q["q"] = "长的比短的多多少？"
        self.assertTrue(any("行名" in w for w in self.errs(q)[1]))
        # “下面哪个算式”说的是选项，不算指代图
        g = {"type": "choice", "q": "下面哪个算式是对的？", "visual": {"type": "groups", "groups": 2, "each": 3, "label": False},
             "options": ["2×3", "2+3"], "answer": 0, "hint": "h", "explain": "e"}
        self.assertEqual(self.errs(g)[0], [])

    def test_numbers_in_question_must_match_figure(self):
        q = {"type": "fill", "q": "每盘 3 个，一共 5 盘，一共几个？",
             "visual": {"type": "groups", "groups": 4, "each": 3, "showAnswer": False},
             "answer": "15", "hint": "h", "explain": "e"}
        self.assertTrue(any("组数 4" in w for w in self.errs(q)[1]))
        q["visual"]["groups"] = 5
        self.assertEqual(self.errs(q), ([], []))
        self.assertEqual(self.ic.numbers_in("三盘苹果，每盘两个，一共几个"), {3, 2})

    def test_fill_answers_a_child_cannot_type_are_rejected(self):
        ok = {"type": "fill", "q": "合并同类项：3x² + 5x² =（　）", "answer": "8x²", "hint": "h", "explain": "e"}
        self.assertEqual(self.errs(ok)[0], [])                       # ² 在练习页的算式键盘上
        bad = {"type": "fill", "q": "比大小：3（　）2", "answer": "≥", "hint": "h", "explain": "e"}
        self.assertTrue(any("打不出来" in e for e in self.errs(bad)[0]))
        bad["answer"] = ["≥", ">="]                                    # 给了能打出来的写法就行
        self.assertEqual(self.errs(bad)[0], [])

    def test_hand_drawn_svg_must_fit_its_canvas(self):
        bad = "<svg viewBox='0 0 100 60'><text x='80' y='30' font-size='16'>很长很长的标签</text></svg>"
        self.assertTrue(self.ic.svg_problems(bad))
        self.assertTrue(self.ic.svg_problems("<svg width='100'><circle cx='5' cy='5' r='3'/></svg>"))
        self.assertTrue(self.ic.svg_problems("<svg viewBox='0 0 100 100'><circle cx='95' cy='50' r='20'/></svg>"))
        ok = "<svg viewBox='0 0 200 60'><text x='10' y='35' font-size='16'>标签</text><rect x='10' y='40' width='100' height='10'/></svg>"
        self.assertEqual(self.ic.svg_problems(ok), [])


class Update(unittest.TestCase):
    """检查更新、一句话更新、退回上一版。用本地文件模拟小高老师网站。"""

    def setUp(self):
        import hashlib
        import zipfile
        self.tmp = tempfile.mkdtemp(prefix="xg-upd-")
        self.ws = os.path.join(self.tmp, "孩子的自学")
        self.site = os.path.join(self.tmp, "site")
        os.makedirs(self.site)
        # 孩子工作空间里装着当前版本的技能
        self.skill = os.path.join(self.ws, "xgteacher-self-study-skills")
        shutil.copytree(SKILL, self.skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.cur = X.read_json(os.path.join(SKILL, "version.json"))["version"]
        # 网站上放一个 9.9.9 新版本
        src = os.path.join(self.tmp, "src", "xgteacher-self-study-skills")
        shutil.copytree(SKILL, src, ignore=shutil.ignore_patterns("__pycache__"))
        v = X.read_json(os.path.join(src, "version.json"))
        v.update(version="9.9.9", notes=["测试新版本"])
        X.write_json_file(os.path.join(src, "version.json"), v, ensure_ascii=False)
        zp = os.path.join(self.site, "xgteacher-self-study-skills-9.9.9.zip")
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for d, _, files in os.walk(src):
                for f in files:
                    z.write(os.path.join(d, f), os.path.relpath(os.path.join(d, f), os.path.dirname(src)))
        self.zip = zp
        self.latest = {"name": "xgteacher-self-study-skills", "version": "9.9.9", "notes": ["测试新版本"],
                       "url": "file://" + zp, "sha256": hashlib.sha256(self._bytes(zp)).hexdigest()}
        self.write_latest()
        self.env = {"XG_UPDATE_OFF": "1", "XG_UPDATE_ALLOW_FILE": "1", "XG_UPDATE_URL": "file://" + os.path.join(self.site, "latest.json")}
        self.scripts = os.path.join(self.skill, "scripts")
        self.run_s("learner.py", "init", "--nickname", "小禾", "--birth", "2017-09", "--grade", "3", "--term", "上",
                   "--unit", "8", "--subject", "math")
        self.run_s("learner.py", "set", "math_3a_rjb_cpt26", "explained")
        self.env["XG_UPDATE_OFF"] = "0"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    @staticmethod
    def _bytes(p):
        with open(p, "rb") as f:
            return f.read()

    def write_latest(self, **kw):
        X.write_json_file(os.path.join(self.site, "latest.json"), dict(self.latest, **kw), ensure_ascii=False)

    def run_s(self, script, *args, ok=True):
        return run(script, *args, home=self.ws, ok=ok, scripts=self.scripts, env=self.env)[1 if ok else slice(None)]

    def version_installed(self):
        return X.read_json(os.path.join(self.skill, "version.json"))["version"]

    def test_notice_once_then_update_and_rollback(self):
        self.assertTrue(self.run_s("update.py", "check")["hasUpdate"])
        st = self.run_s("learner.py", "status")
        self.assertEqual(st["update"]["latest"], "9.9.9")
        self.assertIn("更新技能", st["update"]["tellParent"])
        self.assertNotIn("update", self.run_s("learner.py", "status"))   # 同一个版本只提醒一次
        self.run_s("learner.py", "map")
        self.assertTrue("\"update\":\"9.9.9\"" in X.read_text(os.path.join(self.ws, "学习档案", "闯关地图-数学.html")))
        r = self.run_s("update.py", "apply")
        self.assertEqual((r["from"], r["to"]), (self.cur, "9.9.9"))
        self.assertTrue(r["restartWorkBuddy"] and "⌘Q" in r["tellParent"])   # WorkBuddy 内存里的旧页面要完全退出才换
        self.assertIn("routes/update.md", r["next"])
        self.assertEqual(self.version_installed(), "9.9.9")
        self.assertTrue(os.path.exists(r["archiveBackup"]))
        self.assertTrue(r["mapsRefreshed"])
        st = self.run_s("learner.py", "status")                            # 进度还在
        self.assertEqual(st["skillVersion"], "9.9.9")
        self.assertEqual(st["profile"]["subjects"]["math"]["counts"].get("讲过"), 1)
        self.assertTrue("\"update\":null" in X.read_text(os.path.join(self.ws, "学习档案", "闯关地图-数学.html")))
        again = self.run_s("update.py", "apply")
        self.assertTrue(again["upToDate"] and again["justInstalled"] and "⌘Q" in again["tellParent"])   # 第一遍被打断也不漏「重开」
        r = self.run_s("update.py", "rollback")
        self.assertEqual(r["to"], self.cur)
        self.assertTrue(r["restartWorkBuddy"])
        self.assertEqual(self.version_installed(), self.cur)

    def test_apply_prints_each_step(self):
        # 实测：apply 全程不出声，家长以为卡死、中途打断。现在每一步都在 stderr 上打一行进度
        e = dict(os.environ, XG_MCP_CONFIG=os.path.join(tempfile.gettempdir(), "xg-test-no-such-mcp.json"), XG_LOG_DIR=TEST_LOG_DIR, **self.env)
        p = subprocess.run([sys.executable, os.path.join(self.scripts, "update.py"), "apply", "--home", self.ws],
                           capture_output=True, text=True, encoding="utf-8", cwd=self.ws, env=e)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for mark in ("1/6", "2/6", "已下载 100%", "校验通过", "3/6", "4/6", "5/6", "6/6", "完成："):
            self.assertIn(mark, p.stderr)
        self.assertEqual(json.loads(p.stdout)["to"], "9.9.9")     # 结果 JSON 还是干净的

    def test_unreachable_site_fails_fast_with_a_hint(self):
        self.env["XG_UPDATE_URL"] = "file://" + os.path.join(self.site, "nope.json")
        code, out = self.run_s("update.py", "apply", ok=False)
        self.assertNotEqual(code, 0)
        self.assertIn("沙箱", json.dumps(out, ensure_ascii=False))
        self.assertEqual(self.version_installed(), self.cur)

    def test_failed_check_is_recorded_and_retried_within_an_hour(self):
        import glob
        import time
        os.remove(os.path.join(self.site, "latest.json"))           # 网站暂时拿不到版本信息
        code, out = self.run_s("update.py", "check", ok=False)
        self.assertNotEqual(code, 0)
        v = self.run_s("update.py", "version")
        self.assertIn("lastError", v)                                  # 失败原因留下来，不再悄悄失败
        self.assertEqual(v["lastError"]["how"], "当场")
        log = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(TEST_LOG_DIR, "update-*.log")))
        self.assertIn("检查失败（当场）", log)
        # 上次成功是一天前、上次失败是两小时前：不用再等 20 小时，现在就该重试
        sp = os.path.join(self.ws, "学习档案", ".xg-update.json")
        st = X.read_json(sp)
        st.update(lastCheck=time.time() - 86400, lastAttempt=time.time() - 7200)
        X.write_json_file(sp, st)
        self.run_s("learner.py", "status")
        log = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(TEST_LOG_DIR, "update-*.log")))
        self.assertIn("启动后台检查新版本（上次没查成", log)
        self.write_latest()
        self.assertTrue(self.run_s("update.py", "check")["hasUpdate"])
        self.assertNotIn("lastError", self.run_s("update.py", "version"))   # 查成功了就清掉

    def test_bad_checksum_keeps_old_version(self):
        self.write_latest(sha256="0" * 64)
        code, out = self.run_s("update.py", "apply", ok=False)
        self.assertNotEqual(code, 0)
        self.assertIn("校验", out["error"] if "error" in out else json.dumps(out, ensure_ascii=False))
        self.assertEqual(self.version_installed(), self.cur)

    def test_rejects_wrong_package_and_old_version(self):
        import zipfile
        bad = os.path.join(self.tmp, "bad.zip")
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("../evil.txt", "x")
        code, _ = self.run_s("update.py", "apply", "--zip", bad, ok=False)
        self.assertNotEqual(code, 0)
        old = os.path.join(self.tmp, "same.zip")
        shutil.make_archive(old[:-4], "zip", self.ws, "xgteacher-self-study-skills")
        code, _ = self.run_s("update.py", "apply", "--zip", old, ok=False)
        self.assertNotEqual(code, 0)                                       # 不比现在新，不换
        self.assertEqual(self.version_installed(), self.cur)
        self.assertEqual(self.run_s("update.py", "apply", "--zip", self.zip)["to"], "9.9.9")

    def test_no_network_does_not_block(self):
        self.env["XG_UPDATE_URL"] = "file://" + os.path.join(self.tmp, "nothing", "latest.json")
        st = self.run_s("learner.py", "status")   # 第一次：放到后台去查，马上返回
        self.assertTrue(st["hasProfile"])
        self.assertNotIn("update", st)
        code, _ = self.run_s("update.py", "check", ok=False)
        self.assertNotEqual(code, 0)


class Panel(unittest.TestCase):
    """右侧互动面板：MCP 服务、接到 WorkBuddy、页面模板。"""

    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="xg-test-")
        run("learner.py", "init", "--nickname", "小禾", "--birth", "2017-09", "--grade", "3", "--term", "上",
            "--unit", "8", "--subject", "math", home=self.home)
        p = os.path.join(self.home, "spec.json")
        X.write_json_file(p, SPEC, ensure_ascii=False)
        self.session = run("practice.py", "build", p, home=self.home)[1]["session"]
        env = dict(os.environ, XG_UPDATE_OFF="1")
        self.p = subprocess.Popen([sys.executable, os.path.join(SCRIPTS, "mcp_server.py")], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.n = 0

    def tearDown(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)
        self.p.stdout.close()
        self.p.stderr.close()
        shutil.rmtree(self.home, ignore_errors=True)

    def rpc(self, method, params=None):
        self.n += 1
        self.p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}}, ensure_ascii=False) + "\n").encode())
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def call(self, name, **args):
        return self.rpc("tools/call", {"name": name, "arguments": args})["result"]

    def test_mistake_tool(self):
        """学习台的错题本：孩子改错因、消掉可以消的错题（直接写档案，进度版本跟着变）"""
        tr = fake_trace(self.session, "practice", "math_3a_rjb_cpt26", [("math_3a_rjb_cpt26", False)] + [("math_3a_rjb_cpt26", True)] * 4)
        self.call("xg_save_practice", workspace=self.home, record=tr)
        lr = X.Learner(self.home)
        import mistakes as M
        mid = M.load(lr, "math")["items"][0]["id"]
        v0 = self.call("xg_desk_poll", workspace=self.home)["structuredContent"]["progressVersion"]
        aid = lr.profile["archiveId"]
        old_page = self.call("xg_mistake", workspace=self.home, action="cause", id=mid, cause="reading")
        self.assertTrue(old_page.get("isError"))                 # 不带档案身份的旧页面：请它刷新，不改
        self.assertIn("重新打开", old_page["content"][0]["text"])
        self.assertTrue(self.call("xg_save_photo", workspace=self.home, data="aGVsbG8=").get("isError"))
        r = self.call("xg_mistake", workspace=self.home, archive=aid, action="cause", id=mid, cause="reading")
        self.assertFalse(r.get("isError"), r)
        it = M.load(lr, "math")["items"][0]
        self.assertEqual((it["cause"], it["causeBy"]), ("reading", "child"))
        self.assertGreaterEqual(self.call("xg_desk_poll", workspace=self.home)["structuredContent"]["progressVersion"], v0)
        jpg = base64.b64encode(b"\xff\xd8\xff\xe0" + b"0" * 100).decode()
        r = self.call("xg_save_photo", workspace=self.home, archive=aid, data=jpg, thumb=jpg)
        self.assertTrue(r["structuredContent"]["path"].startswith("错题本/照片/"))
        self.assertTrue(self.call("xg_save_photo", workspace=self.home, archive=aid, data="aGVsbG8=").get("isError"))   # 不是图片
        r = self.call("xg_mistake", workspace=self.home, archive=aid, action="clear", id=mid)
        self.assertTrue(r.get("isError"))                        # 还没做对同类题
        self.assertIn("同类题", r["content"][0]["text"])

    def test_handshake_tools_and_pages(self):
        r = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}})["result"]
        self.assertEqual(r["protocolVersion"], "2025-06-18")
        self.assertIn("io.modelcontextprotocol/ui", r["capabilities"]["extensions"])
        self.p.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        tools = {t["name"]: t for t in self.rpc("tools/list")["result"]["tools"]}
        # 学习台：只有地图（学习台）开页面；练习推到学习台，不再开新页面
        map_uri = tools["xg_open_map"]["_meta"]["ui"]["resourceUri"]
        # 地址带版本和页面指纹：WorkBuddy 会一直用同一地址留在内存里的旧页面，更新后地址要变
        self.assertRegex(map_uri, r"^ui://xgteacher/map/\d+\.\d+\.\d+-[0-9a-f]{8}$")
        listed = [r["uri"] for r in self.rpc("resources/list")["result"]["resources"]]
        self.assertIn(map_uri, listed)
        self.assertEqual(tools["xg_open_map"]["_meta"]["workbuddy"]["ui"]["launchSurface"], "panel")
        self.assertNotIn("_meta", tools["xg_open_practice"])
        self.assertNotIn("_meta", tools["xg_focus"])   # AI 用的工具
        self.assertEqual(tools["xg_desk_poll"]["_meta"]["ui"]["visibility"], ["app"])
        self.assertEqual(tools["xg_save_practice"]["_meta"]["ui"]["visibility"], ["app"])   # AI 看不到
        for uri in listed + ["ui://xgteacher/practice", "ui://xgteacher/map"]:   # 老地址也还能读
            c = self.rpc("resources/read", {"uri": uri})["result"]["contents"][0]
            self.assertEqual(c["mimeType"], "text/html;profile=mcp-app")
            html = c["text"]
            self.assertTrue("小高老师 · AI 自学 skill" in html and "data:image/jpeg;base64," in html)
            self.assertTrue("window.XGHost" in html and "XGFrame.init" in html and "地方太挤啦" in html)
            self.assertFalse("/*__XG_HOST__*/" in html or "https://" in html.split("<script>")[0])
        self.assertIn("error", self.rpc("resources/read", {"uri": "ui://xgteacher/nope"}))
        self.assertEqual(self.rpc("no/such")["error"]["code"], -32601)

    def test_focus_moves_desk_to_the_unit(self):
        self.call("xg_desk_poll", workspace=self.home)
        r = self.call("xg_focus", workspace=self.home, node="math_2b_rjb_cpt5")
        sc = r["structuredContent"]
        self.assertEqual((sc["book"], sc["chapter"], sc["name"]), ("math_2b_rjb", "math_2b_rjb_ch2", "平均分"))
        self.assertTrue(sc["deskOpen"])
        self.assertIn("从这里开始", r["content"][0]["text"])
        self.assertEqual(X.load_json(os.path.join(self.home, "学习档案", "progress.json"))["current"], "math_2b_rjb_cpt5")
        f = self.call("xg_desk_poll", workspace=self.home)["structuredContent"]["focus"]
        self.assertEqual((f["node"], f["chapter"]), ("math_2b_rjb_cpt5", "math_2b_rjb_ch2"))
        self.assertTrue(self.call("xg_focus", workspace=self.home, node="math_9z_nope").get("isError"))
        # 正在学的那关在很后面的册（家长同意提前学）：那一册也放进地图数据
        self.call("xg_focus", workspace=self.home, node="math_7a_rjb_cpt3")
        data = self.call("xg_page_data", kind="map", workspace=self.home)["structuredContent"]["data"]
        self.assertIn("math_7a_rjb", data["maps"])

    def test_old_page_left_in_workbuddy_memory_is_detected(self):
        ver = "v" + X.load_json(os.path.join(SKILL, "version.json"))["version"]
        uri = [r["uri"] for r in self.rpc("resources/list")["result"]["resources"] if "/map/" in r["uri"]][0]
        html = self.rpc("resources/read", {"uri": uri})["result"]["contents"][0]["text"]
        self.assertIn(f'"{ver}"', html)   # 页面知道自己是哪一版，取数据时报上来
        # WorkBuddy 内存里的旧页面（1.3.1 以前）取数据不报版本：算旧页面，推题不会弹，别让 AI 反复开学习台
        self.call("xg_page_data", kind="map", workspace=self.home)
        r = self.call("xg_open_practice", workspace=self.home, session=self.session)
        sc = r["structuredContent"]
        self.assertTrue(sc["stalePage"] and not sc["deskOpen"] and "⌘Q" in sc["tellParent"])
        self.assertIn("不要再调用 xg_open_map", r["content"][0]["text"])
        self.assertTrue(self.call("xg_open_map", workspace=self.home)["structuredContent"]["stalePage"])
        # 家长完全退出重开以后：新页面报上这一版，一切照常
        self.call("xg_page_data", kind="map", workspace=self.home, page=ver)
        self.assertNotIn("stalePage", self.call("xg_open_map", workspace=self.home)["structuredContent"])
        self.call("xg_desk_poll", workspace=self.home, page=ver)
        sc = self.call("xg_open_practice", workspace=self.home, session=self.session)["structuredContent"]
        self.assertTrue(sc["deskOpen"] and "stalePage" not in sc)

    def test_diagnostic_log_records_calls_and_page_lines_without_answers(self):
        self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "WorkBuddy", "version": "5.11"}})
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        self.call("xg_save_practice", workspace=self.home, record={"schema": "xg-trace/2", "session": "p000000000000zzzz", "secret": "孩子的答案"})
        r = self.call("xg_log", page="practice", lines=["10:00:00 → xg3 ui/message（发到对话，20 字）", "10:00:20 ✗ xg3 ui/message：20 秒没有回复"])
        self.assertEqual(r["structuredContent"]["logged"], 2)
        files = [f for f in os.listdir(TEST_LOG_DIR) if f.startswith("panel-")]
        self.assertTrue(files)
        text = "".join(open(os.path.join(TEST_LOG_DIR, f), encoding="utf-8").read() for f in files)
        self.assertIn("WorkBuddy", text)                              # 记下是哪个客户端
        self.assertIn("tools/call xg_open_practice", text)
        self.assertIn("✗ xg_save_practice 工具报错", text)               # 工具出错要记
        self.assertIn("[页面 practice]", text)                         # 页面那边的握手、发消息结果
        self.assertIn("20 秒没有回复", text)
        self.assertNotIn("孩子的答案", text)                            # 不记答题内容

    def test_stage_of_knowledge_point_picks_the_keypad(self):
        import practice as P
        self.assertEqual([P.stage_of(n) for n in ("math_1a_rjb_cpt1", "math_3b_rjb_cpt2", "math_6a_rjb_cpt1", "math_7a_rjb_cpt3",
                                                  "physics_9_rjb_cpt1", "math_bx1_rjb_cpt2", "math_xzxbx3_rjb_cpt1", None)],
                         ["low", "mid", "high", "junior", "junior", "senior", "senior", None])
        data = P.page_data({"session": "p202612020000abcd", "node": "math_7a_rjb_cpt3", "step": "practice", "title": "t",
                            "items": [{"type": "fill", "q": "q", "answer": "8x²"}, {"type": "fill", "q": "q", "answer": "3", "node": "math_2a_rjb_cpt1"}]})
        self.assertEqual(data["stage"], "junior")
        self.assertEqual([it["stage"] for it in data["items"]], ["junior", "low"])   # 每题按自己的知识点

    def test_key_presses_show_up_merged_in_the_timeline(self):
        import practice as P
        t = {"type": "fill", "ops": [{"t": 1000, "op": "key", "v": "8"}, {"t": 1300, "op": "key", "v": "x"},
                                     {"t": 1500, "op": "key", "v": "del"}, {"t": 1800, "op": "key", "v": "²"},
                                     {"t": 2900, "op": "type", "v": "8²"}, {"t": 4000, "op": "submit", "v": "8²", "ok": False}]}
        line = P.process_of(t)["timeline"]
        self.assertIn("1.0秒 按键 8 x 删 ²", line)
        self.assertIn("提交 8²（错）", line)

    def test_panel_state_is_read_every_time_and_says_what_to_do(self):
        import connect as C
        wb = os.path.join(self.home, ".workbuddy")
        os.makedirs(wb)
        cfg = os.path.join(wb, "mcp.json")
        old = os.environ.get("XG_MCP_CONFIG")
        os.environ["XG_MCP_CONFIG"] = cfg
        try:
            self.assertEqual(C.panel_state()["state"], "not_connected")
            X.write_json_file(cfg, {"mcpServers": {"xgteacher": {"command": "python3", "args": ["/somewhere/old/mcp_server.py"]}}})
            self.assertEqual(C.panel_state()["state"], "points_elsewhere")
            run("connect.py", "workbuddy", "--config", cfg, home=self.home)
            st = C.panel_state()
            self.assertEqual(st["state"], "trust_pending")
            self.assertIn("信任", st["tellParent"])
            X.write_json_file(os.path.join(wb, "mcp-approvals.json"), {"h::xgteacher": 1})
            self.assertEqual(C.panel_state()["state"], "ready")
        finally:
            if old is None:
                os.environ.pop("XG_MCP_CONFIG", None)
            else:
                os.environ["XG_MCP_CONFIG"] = old

    def test_status_reports_workbuddy_trust(self):
        wb = os.path.join(self.home, ".workbuddy")
        os.makedirs(wb)
        cfg = os.path.join(wb, "mcp.json")
        run("connect.py", "workbuddy", "--config", cfg, home=self.home)
        _, st = run("connect.py", "status", "--config", cfg, home=self.home)
        self.assertIs(st["trusted"], False)                            # 还没在 WorkBuddy 里信任
        self.assertIn("信任", st["next"])
        X.write_json_file(os.path.join(wb, "mcp-approvals.json"), {"abc123::xgteacher": 1796000000000})
        _, st = run("connect.py", "status", "--config", cfg, home=self.home)
        self.assertIs(st["trusted"], True)
        self.assertIsNone(st["next"])

    def test_diag_report_is_plain_text_and_shows_where_the_panel_points(self):
        cfg = os.path.join(self.home, "mcp.json")
        run("connect.py", "workbuddy", "--config", cfg, home=self.home)
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "connect.py"), "diag", "--config", cfg], capture_output=True, text=True,
                           encoding="utf-8", env=dict(os.environ, XG_UPDATE_OFF="1"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("右侧面板已接：是", p.stdout)
        self.assertIn("指向这一份技能：是", p.stdout)
        self.assertIn("服务自检：通过", p.stdout)

    def test_desk_gets_the_pushed_practice_and_sees_progress_change(self):
        r = self.call("xg_open_practice", workspace=self.home, session=self.session)
        self.assertFalse(r["structuredContent"]["deskOpen"])                    # 学习台还没开：提示 AI 先开
        self.assertIn("xg_open_map", r["content"][0]["text"])
        poll = self.call("xg_desk_poll", workspace=self.home)["structuredContent"]
        self.assertEqual(poll["pending"]["session"], self.session)              # 学习台一开就拿到这套题
        r = self.call("xg_open_practice", workspace=self.home, session=self.session)
        self.assertTrue(r["structuredContent"]["deskOpen"])                     # 学习台刚来问过：算开着
        page = self.call("xg_page_data", kind="practice_page", workspace=self.home, session=self.session)["structuredContent"]
        self.assertIn("window.XG_DESK = true", page["html"])
        self.assertIn("小高老师 · AI 自学 skill", page["html"])
        v0 = poll["progressVersion"]
        trace = fake_trace(self.session, "practice", SPEC["node"], [(SPEC["node"], True)] * len(SPEC["items"]))
        self.call("xg_save_practice", workspace=self.home, record=trace)
        poll = self.call("xg_desk_poll", workspace=self.home)["structuredContent"]
        self.assertIsNone(poll["pending"])                                      # 做完就不再弹
        self.assertTrue(poll["results"][self.session]["passed"])                # 批改结果带回学习台：「批改中」据此收尾
        self.assertGreater(poll["progressVersion"], v0)                         # 记录存了：学习台会刷新

    def test_message_with_record_clears_the_desk(self):
        # 1.4.1 起页面做完直接把 XGR 记录放进消息（不再调 xg_save_practice），AI 用 practice.py result 存档，学习台也要不再弹这套
        import base64
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        self.assertEqual(self.call("xg_desk_poll", workspace=self.home)["structuredContent"]["pending"]["session"], self.session)
        trace = fake_trace(self.session, "practice", SPEC["node"], [(SPEC["node"], True)] * len(SPEC["items"]))
        msg = "我做完练习了：「x」（练习编号 " + self.session + "）\n学习记录：XGR0." + base64.urlsafe_b64encode(json.dumps(trace).encode()).decode().rstrip("=")
        out = run("practice.py", "result", msg, home=self.home)[1]
        self.assertTrue(out["evaluation"]["passed"])
        poll = self.call("xg_desk_poll", workspace=self.home)["structuredContent"]
        self.assertIsNone(poll["pending"])
        self.assertEqual(poll["results"][self.session]["node"], SPEC["node"])
        # 没过的一套：结果里 passed 是 false（实测：没过时「批改中」一直转，收不了尾）
        p2 = os.path.join(self.home, "spec2.json")   # 同一编号不能再存一份不一样的：没过的那套用另一套练习编号
        X.write_json_file(p2, SPEC, ensure_ascii=False)
        s2 = run("practice.py", "build", p2, home=self.home)[1]["session"]
        bad = fake_trace(s2, "practice", SPEC["node"], [(SPEC["node"], False)] * len(SPEC["items"]))
        msg = "学习记录：XGR0." + base64.urlsafe_b64encode(json.dumps(bad).encode()).decode().rstrip("=")
        self.assertFalse(run("practice.py", "result", msg, home=self.home)[1]["evaluation"]["passed"])
        self.assertIs(self.call("xg_desk_poll", workspace=self.home)["structuredContent"]["results"][s2]["passed"], False)

    def test_open_load_save_review(self):
        r = self.call("xg_open_practice", workspace=self.home, session=self.session)
        self.assertFalse(r.get("isError"), r)
        self.assertEqual(r["structuredContent"]["session"], self.session)
        data = self.call("xg_page_data", kind="practice", workspace=self.home, session=self.session)["structuredContent"]["data"]
        self.assertEqual(len(data["items"]), len(SPEC["items"]))
        m = self.call("xg_page_data", kind="map", workspace=self.home)["structuredContent"]["data"]
        self.assertEqual(m["subject"], "math")
        self.assertNotIn("bg", m)   # 背景图随页面模板给，不重复传
        trace = fake_trace(self.session, "practice", SPEC["node"], [(SPEC["node"], True)] * len(SPEC["items"]))
        saved = self.call("xg_save_practice", workspace=self.home, record=trace)
        self.assertFalse(saved.get("isError"), saved)
        self.assertTrue(saved["structuredContent"]["passed"])
        self.assertTrue(os.path.exists(os.path.join(self.home, saved["structuredContent"]["saved"])))
        out = run("practice.py", "review", self.session, home=self.home)[1]
        self.assertTrue(out["evaluation"]["passed"])

    def test_rejects_bad_input_without_breaking_the_stream(self):
        for args in ({"workspace": "relative", "session": self.session},
                     {"workspace": self.home, "session": "../../etc"},
                     {"workspace": self.home, "session": "p202601010000ffff"}):
            r = self.call("xg_open_practice", **args)
            self.assertTrue(r.get("isError"), args)
        r = self.call("xg_open_map", workspace=self.home, subject="语文")   # 脚本里的 X.fail 不能把通信线路弄坏
        self.assertTrue(r.get("isError"))
        self.assertIn("只支持理科", r["content"][0]["text"])
        bad = fake_trace("p202601010000ffff", "practice", SPEC["node"], [(SPEC["node"], True)])
        self.assertTrue(self.call("xg_save_practice", workspace=self.home, record=bad).get("isError"))
        self.assertTrue(self.call("xg_save_practice", workspace=self.home, record={"schema": "x"}).get("isError"))
        self.assertEqual(self.rpc("ping")["result"], {})   # 还活着

    def test_connect_workbuddy_keeps_other_servers(self):
        cfg = os.path.join(self.home, "wb", "mcp.json")
        os.makedirs(os.path.dirname(cfg))
        X.write_json_file(cfg, {"mcpServers": {"other": {"command": "node", "args": ["x.js"]}}, "keep": 1})
        env = {"XG_MCP_CONFIG": cfg}
        self.assertFalse(run("learner.py", "status", home=self.home, env=env)[1]["panel"]["connected"])
        out = run("connect.py", "workbuddy", "--config", cfg, home=self.home)[1]
        self.assertTrue(out["changed"] and out["backup"] and out["server"]["ok"])
        d = X.read_json(cfg)
        self.assertEqual(d["keep"], 1)
        self.assertIn("other", d["mcpServers"])
        self.assertTrue(d["mcpServers"]["xgteacher"]["args"][0].endswith("mcp_server.py"))
        self.assertFalse(run("connect.py", "workbuddy", "--config", cfg, home=self.home)[1]["changed"])   # 再装一次不重复改
        self.assertTrue(run("learner.py", "status", home=self.home, env=env)[1]["panel"]["connected"])
        self.assertTrue(run("connect.py", "remove", "--config", cfg, home=self.home)[1]["changed"])
        self.assertEqual(list(X.read_json(cfg)["mcpServers"]), ["other"])
        broken = os.path.join(self.home, "wb", "broken.json")
        with open(broken, "w") as f:
            f.write("{not json")
        self.assertNotEqual(run("connect.py", "workbuddy", "--config", broken, home=self.home, ok=False)[0], 0)
        with open(broken) as f:
            self.assertEqual(f.read(), "{not json")   # 坏文件不动

    def test_file_pages_still_work_without_panel(self):
        html = X.read_text(os.path.join(self.home, "学习档案", "练习", [f for f in os.listdir(os.path.join(self.home, "学习档案", "练习")) if f.endswith(".html")][0]))
        self.assertTrue("window.XG_PRACTICE = " in html and "XGPractice(window.XG_PRACTICE, desk ?" in html)
        self.assertNotIn("window.XG_DESK = true", html)   # 网页文件不是学习台里的遮罩：照旧自己跑、复制粘贴
        self.assertTrue('html[data-shape="tall"]' in html and "复制学习记录" in html)
        m = X.read_text(os.path.join(self.home, "学习档案", "闯关地图-数学.html"))
        self.assertTrue("window.XG = " in m and "window.XGMapUpdate" in m and re.search(r'html\[data-shape="?square"?\]', m))
        self.assertIn('<script type="module">', m)   # 学习台是 Vue 构建出来的单文件页面（ui/），JS、CSS 都内联


class SkipChallenge(unittest.TestCase):
    """「我已经会了」跳关挑战：至少 5 道，过线更严（不能看提示），过了提示 AI 直接记成举一反三通过。"""

    def setUp(self):
        sys.path.insert(0, SCRIPTS)
        import practice
        self.P = practice

    def test_skip_needs_five_items_and_a_strict_pass(self):
        self.assertTrue(any("跳关挑战至少 5 道" in e for e in self.P.validate(dict(SPEC, step="skip", items=SPEC["items"][:4]))))
        self.assertFalse(any("跳关挑战" in e for e in self.P.validate(dict(SPEC, step="skip"))))
        node = SPEC["node"]
        ok = self.P.evaluate(fake_trace("p1", "skip", node, [(node, True)] * 5), None)
        self.assertTrue(ok["passed"] and "mastered" in ok["next"])
        hinted = fake_trace("p1", "skip", node, [(node, True)] * 5)
        hinted["summary"]["hints"] = 1
        self.assertFalse(self.P.evaluate(hinted, None)["passed"])          # 看了提示不算会
        one_wrong = self.P.evaluate(fake_trace("p1", "skip", node, [(node, True)] * 4 + [(node, False)]), None)
        self.assertFalse(one_wrong["passed"])                              # 5 道错 1 道：一次答对 80%、最终 80% < 90%
        self.assertIn("讲解", one_wrong["next"])


class QuestionRules(unittest.TestCase):
    """难度分档、4 个选项、按题型给机会、分问题和解答题、单元复习和一道难题、一二年级听题。"""

    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="xg-test-")
        run("learner.py", "init", "--nickname", "小禾", "--birth", "2013-09", "--grade", "8", "--term", "上",
            "--unit", "12", "--subject", "math", home=self.home)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def build(self, spec):
        p = os.path.join(self.home, "spec.json")
        X.write_json_file(p, spec, ensure_ascii=False)
        return run("practice.py", "build", p, home=self.home, ok=False)

    def spec_of(self, out):
        return X.read_json(out["page"][:-5] + ".spec.json")

    C4 = {"type": "choice", "level": 2, "q": "3 的 2 倍再加 1 是多少？", "options": ["7", "6", "5", "9"], "answer": 0, "hint": "h", "explain": "e"}
    TF = {"type": "truefalse", "level": 2, "q": "两个奇数的和一定是偶数。", "answer": True, "hint": "h", "explain": "e"}
    APPLY = {"type": "apply", "level": 2, "scene": "一本书 120 页，第一天看了全书的 1/4，第二天看了余下的 1/3。", "parts": [
        {"type": "fill", "q": "第一天看了多少页？", "answer": "30", "unit": "页", "hint": "h", "explain": "e"},
        {"type": "truefalse", "q": "两天看的一样多。", "answer": True, "hint": "h", "explain": "e"}]}
    SOLVE = {"type": "solve", "level": 3, "q": "解方程：3x + 5 = 20，x 是多少？", "answer": "5",
             "steps": ["两边减 5 得 3x = 15", "两边除以 3 得 x = 5"], "hint": "h", "explain": "e"}

    def test_choice_needs_four_options(self):
        bad = dict(self.C4, options=["7", "6", "5"])
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "practice", "items": [bad, self.TF, self.SOLVE]})
        self.assertNotEqual(code, 0)
        self.assertTrue(any("4 个选项" in e for e in out["errors"]))

    def test_transfer_is_medium_with_multi_step_items(self):
        easy = [dict(self.C4, level=1), dict(self.TF, level=1), dict(self.C4, level=1, q="2 的 3 倍？", options=["6", "5", "8", "9"]), self.APPLY]
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "transfer", "items": easy})
        self.assertNotEqual(code, 0)
        self.assertTrue(any("中等" in e for e in out["errors"]))
        self.assertTrue(any("至少 2 道" in e for e in out["errors"]))
        no_level = [{k: v for k, v in self.C4.items() if k != "level"}, self.TF, self.APPLY, self.SOLVE]
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "transfer", "items": no_level})
        self.assertTrue(any("level" in e for e in out["errors"]))
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "transfer", "items": [self.C4, self.TF, self.APPLY, self.SOLVE]})
        self.assertEqual(code, 0, out)

    def test_apply_is_split_into_parts_and_tries_follow_type(self):
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "practice", "items": [self.C4, self.TF, self.APPLY, self.SOLVE]})
        self.assertEqual(code, 0, out)
        items = self.spec_of(out)["items"]
        self.assertEqual([i["qid"] for i in items], ["q1", "q2", "q3a", "q3b", "q4"])
        self.assertEqual(items[2]["scene"], self.APPLY["scene"])
        self.assertEqual([i["tries"] for i in items], [2, 1, 2, 1, 2])   # 判断题 1 次，其他 2 次
        self.assertEqual(self.spec_of(out)["groups"], 4)

    def test_proofread_large_questions_without_answer_keys_even_with_no_warnings(self):
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "practice",
                                "items": [self.TF, self.APPLY, self.SOLVE]})
        self.assertEqual(code, 0, out)
        self.assertEqual(out["warnings"], [])
        self.assertIn("歧义", out["review"])
        a, b = out["proofread"]
        self.assertEqual([a["no"], b["no"]], [2, 3])
        self.assertEqual(a["scene"], self.APPLY["scene"])
        self.assertEqual([p["q"] for p in a["parts"]], [p["q"] for p in self.APPLY["parts"]])
        self.assertEqual(b["q"], self.SOLVE["q"])
        self.assertNotRegex(json.dumps(out["proofread"]), r'"(answer|hint|steps|explain|traps)"')
        self.assertNotIn("proofread", self.spec_of(out))
        self.assertNotIn("发题前必须复审", X.read_text(out["page"]))

    def test_ambiguous_departure_blocked_on_shared_scene_and_individual_part(self):
        spec = X.read_json(os.path.join(SKILL, "build", "examples", "junior.json"))
        item = spec["items"][0]
        code, out = self.build(spec)
        self.assertEqual(code, 0, out)
        self.assertIn("t = 0 时，P、Q 分别从 A、B 同时出发", out["proofread"][0]["scene"])
        self.assertEqual(len(out["proofread"][0]["parts"]), 4)
        self.assertTrue(out["proofread"][0]["figure"])
        first = "规定向右为正。P 从 A 出发，每秒向右走 3 个单位，到 B 后立即折返，每秒向左走 1 个单位。"
        second = "Q 同时从 B 出发，每秒向左走 1 个单位。"
        item["scene"] = first + second
        code, out = self.build(spec)
        self.assertNotEqual(code, 0)
        self.assertNotIn("page", out)
        self.assertEqual(sum("共用题干" in s and "Q 同时从 B 出发" in s for s in out["errors"]), 1)
        item["scene"] = first
        item["parts"][1]["q"] = second + item["parts"][1]["q"]
        code, out = self.build(spec)
        self.assertNotEqual(code, 0)
        self.assertTrue(any("第 1 题第 2 问" in e and "歧义" in e for e in out["errors"]))

    def test_solve_without_answer_only_in_unit_steps(self):
        proof = {k: v for k, v in self.SOLVE.items() if k != "answer"}
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "practice", "items": [self.C4, self.TF, proof]})
        self.assertTrue(any("answer" in e for e in out["errors"]))
        nosteps = {k: v for k, v in self.SOLVE.items() if k != "steps"}
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "practice", "items": [self.C4, self.TF, nosteps]})
        self.assertTrue(any("得分点" in e for e in out["errors"]))

    def test_review_uses_previous_challenge_difficulty(self):
        mix = {"uses": ["math_7a_rjb_cpt1"]}
        items = [dict(self.SOLVE, node="math_8a_rjb_cpt27", **mix), dict(self.APPLY, level=3, node="math_8a_rjb_cpt26", **mix),
                 dict({k: v for k, v in self.SOLVE.items() if k != "answer"}, node="math_8a_rjb_cpt24")]
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "explore", "items": items})
        self.assertTrue(any("单元编号" in e for e in out["errors"]))
        code, out = self.build({"node": "math_8a_rjb_ch12", "step": "review", "items": items})
        self.assertEqual(code, 0, out)
        self.assertEqual([p["no"] for p in out["proofread"]], [1, 2, 3])
        code, out = self.build({"node": "math_8a_rjb_ch12", "step": "review", "items": [dict(i, uses=[]) for i in items]})
        self.assertTrue(any("uses" in e for e in out["errors"]))
        one_node = [dict(self.C4, level=1, node="math_8a_rjb_cpt27")] * 5 + [dict(self.APPLY, node="math_8a_rjb_cpt27")]
        code, out = self.build({"node": "math_8a_rjb_ch12", "step": "review", "items": one_node})
        for phrase in ("至少 3 个不同的知识点", "3–5 道", "level 3", "至少 2 道"):
            self.assertTrue(any(phrase in e for e in out["errors"]))

    def test_review_one_lit_point_in_first_unit(self):
        run("learner.py", "init", "--force", "--nickname", "小禾", "--birth", "2019-10", "--grade", "1",
            "--term", "上", "--unit", "0", "--subject", "math", home=self.home)
        node = "math_1a_rjb_cpt1"
        run("learner.py", "set", node, "mastered", home=self.home)
        scope = run("kg.py", "scope", "math_1a_rjb_ch1", home=self.home)[1]
        self.assertEqual([n["id"] for n in scope["current"] if n["lit"]], [node])
        self.assertEqual(scope["reviewMinNodes"], 1)
        self.assertFalse(scope["earlier"])
        spec = {"node": "math_1a_rjb_ch1", "step": "review",
                "items": [dict(it, node=node, level=3) for it in [self.APPLY, self.APPLY, self.C4]]}
        code, out = self.build(spec)
        self.assertEqual(code, 0, out)
        spec["items"][0]["uses"] = ["math_1a_rjb_cpt2"]
        self.assertNotEqual(self.build(spec)[0], 0)
        spec["items"][0].update(node="math_1a_rjb_cpt2", uses=[])
        self.assertNotEqual(self.build(spec)[0], 0)

    def test_challenge_is_one_shared_problem_with_related_parts(self):
        node, unit = "math_8a_rjb_cpt27", "math_8a_rjb_ch12"
        proof = {"type": "solve", "q": "说明理由。", "steps": ["说明对应关系", "利用全等三角形的性质"]}
        item = dict(self.APPLY, level=3, node=node, uses=["math_8a_rjb_cpt1", "math_7a_rjb_cpt11"],
                    parts=[*self.APPLY["parts"], proof])
        spec = {"node": unit, "step": "explore", "items": [item]}
        code, out = self.build(spec)
        self.assertEqual(code, 0, out)
        self.assertEqual((out["groups"], out["items"]), (1, 3))
        saved = self.spec_of(out)
        self.assertIn("一道难题", saved["title"])
        self.assertEqual([p["qid"] for p in saved["items"]], ["q1a", "q1b", "q1c"])
        self.assertTrue(all(p["scene"] == item["scene"] and p["node"] == node for p in saved["items"]))
        self.assertEqual(saved["items"][2]["steps"], proof["steps"])
        for bad in ([], [item] * 3, [dict(self.SOLVE, node=node, uses=item["uses"])], [dict(item, level=2)],
                    [{k: v for k, v in item.items() if k != "parts"}], [dict(item, parts=[None, None])],
                    [dict(item, scene="")], [dict(item, parts=[proof])], [dict(item, parts=item["parts"] * 2)],
                    [dict(item, parts=[proof, proof])], [dict(item, parts=[proof, {"type": "solve", "q": "为什么？"}])]):
            self.assertNotEqual(self.build(dict(spec, items=bad))[0], 0)
        item["parts"].extend([dict(proof, q="还需要什么条件？"), dict(proof, q="结论是否依然成立？")])
        code, out = self.build(spec)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.spec_of(out)["items"][-1]["qid"], "q1e")

    def test_unit_scope_filters_future_foreign_and_duplicate_points(self):
        import practice
        unit, node, another = "math_8a_rjb_ch12", "math_8a_rjb_cpt27", "math_8a_rjb_cpt26"
        scope = run("kg.py", "scope", unit, "--limit", "2", home=self.home)[1]
        self.assertEqual(len(scope["earlier"]), 2)
        full = run("kg.py", "scope", unit, "--all-books", home=self.home)[1]
        self.assertEqual(len(full["earlier"]), scope["earlierCount"])
        self.assertIn("math_8a_rjb_cpt1", {entry["id"] for entry in full["earlier"]})
        item = dict(self.APPLY, level=3, node=node, uses=[another, "math_7a_rjb_cpt11"])
        spec = {"node": unit, "step": "explore", "items": [item]}
        for invalid in ("math_8a_rjb_cpt37", "math_9b_rjb_cpt1", "physics_8a_rjb_cpt1", "math_8a_rjb_ch11",
                        "missing", node, another):
            with self.subTest(invalid=invalid):
                self.assertTrue(practice.validate(dict(spec, items=[dict(item, uses=[another, invalid])])))
        for overrides in ({"node": "math_7a_rjb_cpt11"}, {"uses": [another]}, {"uses": another}, {"uses": [{}]},
                          {"parts": [self.TF, dict(self.TF, node="math_8a_rjb_cpt37")]},
                          {"parts": [self.TF, dict(self.TF, uses=["math_9b_rjb_cpt1"])]}):
            self.assertTrue(practice.validate(dict(spec, items=[dict(item, **overrides)])))

    def test_unit_marks_show_on_map_without_stars(self):
        before = X.read_json(os.path.join(self.home, "学习档案", "progress.json"))["items"]
        _, out = run("learner.py", "unit", "math_8a_rjb_ch12", "explored", "--evidence", "records/x.json", home=self.home)
        self.assertEqual(list(out["marks"]), ["explored"])
        code, _ = run("learner.py", "unit", "math_8a_rjb_cpt27", "explored", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        import learner
        lr = X.Learner(os.path.join(self.home, "学习档案"))
        self.assertIn("explored", learner.map_data(lr, "math")["progress"]["units"]["math_8a_rjb_ch12"])
        self.assertEqual(X.read_json(os.path.join(self.home, "学习档案", "progress.json"))["items"], before)   # 不动星星

    def test_solve_evaluation_and_teacher_items(self):
        proof = dict({k: v for k, v in self.SOLVE.items() if k != "answer"}, node="math_8a_rjb_cpt24")
        items = [dict(self.SOLVE, node="math_8a_rjb_cpt27", uses=["math_8a_rjb_cpt24"]), dict(self.APPLY, level=3, node="math_8a_rjb_cpt26", uses=["math_8a_rjb_cpt24"]), proof]
        code, out = self.build({"node": "math_8a_rjb_ch12", "step": "review", "items": items})
        self.assertEqual(code, 0, out)
        s = out["session"]
        tr = fake_trace(s, "review", "math_8a_rjb_ch12", [("math_8a_rjb_cpt27", True)] * 3)
        tr["items"][0].update(type="solve", work=["3x加5等于20", "x等于5"], workMath=["3x + 5 = 20", "x = 5"])
        tr["items"][1]["qid"], tr["items"][2]["qid"] = "q2a", "q2b"
        tr["items"].append({"qid": "q3", "type": "solve", "node": "math_8a_rjb_cpt24", "pending": True, "work": ["……"],
                            "attempts": [{"t": 1, "answer": "（过程交给小高老师批改）", "correct": None}], "hints": 0, "timeMs": 1,
                            "firstTry": False, "finalCorrect": False})
        tr["summary"]["teacher"] = 1
        _, r = run("practice.py", "result", "XGR0." + base64.urlsafe_b64encode(json.dumps(tr).encode()).decode().rstrip("="), home=self.home)
        ev = r["evaluation"]
        self.assertTrue(ev["passed"])
        self.assertEqual(ev["unit"], "math_8a_rjb_ch12")
        self.assertIn("learner.py unit math_8a_rjb_ch12 reviewed", ev["next"])
        self.assertIn("批改", ev["next"])
        self.assertEqual([x["qid"] for x in ev["solve"]], ["q1", "q3"])
        self.assertEqual(ev["solve"][0]["steps"], self.SOLVE["steps"])
        self.assertTrue(ev["solve"][1]["needsTeacher"])
        self.assertNotIn("q3", [d["qid"] for d in ev["wrongOrSlow"]])   # 等老师批改的不算错

    def test_single_problem_scoring_and_teacher_only_trace(self):
        import practice
        unit, node = "math_8a_rjb_ch12", "math_8a_rjb_cpt27"
        proof = {"type": "solve", "q": "请说明理由", "steps": ["由全等确定对应边"]}
        item = dict(self.APPLY, level=3, node=node, uses=["math_8a_rjb_cpt24", "math_8a_rjb_cpt26"],
                    parts=[*self.APPLY["parts"], proof])
        spec = {"node": unit, "step": "explore", "items": [item]}
        code, out = self.build(spec)
        self.assertEqual(code, 0, out)
        saved = self.spec_of(out)
        tr = fake_trace(out["session"], "explore", unit, [(node, True), (node, False)])
        tr["items"][0]["qid"], tr["items"][1]["qid"] = "q1a", "q1b"
        tr["items"].append({"qid": "q1c", "node": node, "type": "solve", "pending": True, "work": ["对应边相等"]})
        tr["summary"]["teacher"] = 1
        ev = practice.evaluate(tr, saved)
        self.assertFalse(ev["passed"])
        self.assertEqual(ev["total"], 2)
        self.assertEqual([d["part"] for d in ev["parts"]], [1, 2, 3])
        self.assertEqual(ev["wrongOrSlow"][0]["qid"], "q1b")
        self.assertTrue(ev["solve"][0]["needsTeacher"])
        self.assertIsNone(ev["parts"][-1]["finalCorrect"])
        tr["summary"]["finalCorrect"] = 2
        ev = practice.evaluate(tr, saved)
        self.assertTrue(ev["passed"])
        self.assertIn(f"learner.py unit {unit} explored", ev["next"])
        self.assertIn("批改", ev["next"])

        item["parts"] = [proof, dict(proof, q="对称后结论如何？")]
        code, out = self.build(spec)
        self.assertEqual(code, 0, out)
        tr = fake_trace(out["session"], "explore", unit, [])
        tr["summary"]["teacher"] = 2
        tr["items"] = [{"qid": qid, "node": node, "type": "solve", "pending": True, "work": ["证明过程"]} for qid in ("q1a", "q1b")]
        ev = practice.evaluate(tr, self.spec_of(out))
        self.assertIsNone(ev["passed"])
        self.assertIsNone(ev["finalRate"])
        self.assertFalse(ev["wrongOrSlow"])
        self.assertEqual(len(ev["solve"]), 2)
        self.assertIn("批改", ev["next"])
        short = "XG-" + out["session"][-4:].upper() + "-0-0-0-0"
        ev = run("practice.py", "code", short, home=self.home)[1]["evaluation"]
        self.assertIsNone(ev["passed"])
        self.assertNotIn("learner.py unit", ev["next"])

    def test_previous_explore_records_can_still_be_reviewed(self):
        import practice
        node, unit = "math_8a_rjb_cpt27", "math_8a_rjb_ch12"
        old = {"groups": 3, "items": [dict(self.C4, qid=f"q{i}", node=node) for i in range(1, 4)]}
        tr = fake_trace("pold", "explore", unit, [(node, True), (node, False), (node, True)])
        ev = practice.evaluate(tr, old)
        self.assertTrue(ev["passed"])
        self.assertNotIn("parts", ev)
        self.assertIn(f"learner.py unit {unit} explored", ev["next"])

    def test_geometry_without_figure_warns_and_low_grades_read_aloud(self):
        geo = dict(self.SOLVE, q="如图，AB = AD，BC = DC，∠BAD = 80°，求 ∠BAC。", answer="40")
        code, out = self.build({"node": "math_8a_rjb_cpt27", "step": "practice", "items": [self.C4, self.TF, geo]})
        self.assertEqual(code, 0, out)
        self.assertTrue(any("配图" in w for w in out["warnings"]))
        import practice
        self.assertFalse(practice.page_data(dict(self.spec_of(out)))["read"])
        low = {"node": "math_1a_rjb_cpt11", "step": "practice", "session": "p1", "title": "t",
               "items": [{"type": "truefalse", "q": "1 + 1 = 2", "answer": True}]}
        self.assertTrue(practice.page_data(low)["read"])
        self.assertFalse(practice.page_data(dict(low, read=False))["read"])


class PageScripts(unittest.TestCase):
    """页面模板里的脚本不能有语法错误（实测：改按钮时少了个引号，练习页整页空白）。没装 Node 的机器跳过。"""

    def test_template_scripts_parse(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("没有 node")
        for rel in ("assets/practice/practice.html", "assets/map/map.html"):
            html = X.read_text(os.path.join(SKILL, rel))
            for k, m in enumerate(re.finditer(r"<script([^>]*)>([\s\S]*?)</script>", html)):
                code = re.sub(r"/\*__XG_\w+__\*/", "", m.group(2))
                if not code.strip():
                    continue
                with tempfile.NamedTemporaryFile("w", suffix=".mjs" if "module" in m.group(1) else ".js", delete=False, encoding="utf-8") as f:
                    f.write(code)
                r = subprocess.run([node, "--check", f.name], capture_output=True, text=True)
                os.unlink(f.name)
                self.assertEqual(r.returncode, 0, f"{rel} 第 {k + 1} 段脚本：{r.stderr[:400]}")



class MultiSubject(unittest.TestCase):
    """v1.6：科目 tab、按科摸底、预习下一册、新学期换册。"""

    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="xg-test-")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def init(self, grade=8, term="上", unit=3, subject="math", book=None):
        args = ["init", "--nickname", "小禾", "--birth", "2012-09", "--grade", str(grade), "--term", term,
                "--unit", str(unit), "--subject", subject] + (["--book", book] if book else [])
        return run("learner.py", *args, home=self.home)[1]

    def lr(self):
        return X.Learner(self.home)

    def tabs(self):
        import learner as L
        return {t["id"]: t["state"] for t in L.subject_tabs(self.lr())}

    def edit_profile(self, **kw):
        p = os.path.join(self.home, "学习档案", "profile.json")
        d = X.load_json(p)
        d.update(kw)
        X.save_json(p, d)

    def light(self, book, frac):
        lr, g = self.lr(), X.Graph(X.subject_of(book))
        ids = X.book_stages(g, book)
        for i in ids[:int(len(ids) * frac)]:
            lr.progress["items"][i] = {"state": "mastered", "date": X.today(), "history": []}
        lr.save()

    def test_tabs_by_grade(self):
        out = self.init()
        self.assertFalse(out["profile"]["subjects"]["math"]["diagnosed"])
        self.assertEqual(self.tabs(), {"math": "diagnose", "physics": "add", "chemistry": "later", "biology": "add"})
        self.assertEqual(sorted(out["profile"]["notAdded"]), ["biology", "physics"])
        run("learner.py", "apply-diagnosis", "--book", "math_8a_rjb", "--unit", "3", home=self.home)
        self.assertEqual(self.tabs()["math"], "ready")
        # 初三没有生物课本：不显示生物；化学可以加了
        shutil.rmtree(self.home); os.makedirs(self.home)
        self.init(grade=9)
        self.assertEqual(self.tabs(), {"math": "diagnose", "physics": "add", "chemistry": "add"})
        # 初一四科都显示：物理、化学还没开课
        shutil.rmtree(self.home); os.makedirs(self.home)
        self.init(grade=7, book="math_7a_rjb")
        self.assertEqual(self.tabs(), {"math": "diagnose", "physics": "later", "chemistry": "later", "biology": "add"})
        import learner as L
        self.assertEqual({t["id"]: t.get("startText") for t in L.subject_tabs(self.lr())}["chemistry"], "初三开始学")
        # 小学只有数学（学习台上只有一个 tab 就不显示）
        shutil.rmtree(self.home); os.makedirs(self.home)
        self.init(grade=3)
        self.assertEqual(list(self.tabs()), ["math"])
        # 高中四科都能加
        shutil.rmtree(self.home); os.makedirs(self.home)
        self.init(grade=10, book="math_bx1_rjb")
        self.assertEqual(set(self.tabs().values()) - {"diagnose"}, {"add"})
        self.assertEqual(len(self.tabs()), 4)

    def test_diagnosed_flag(self):
        self.init()
        # 八上物理第一次开课、还没学到单元：不用摸底
        _, out = run("learner.py", "add-subject", "--subject", "physics", "--unit", "0", home=self.home)
        self.assertEqual(out["entry"]["diagnosed"], "notNeeded")
        # 已经学了两个单元：要摸底
        _, out = run("learner.py", "add-subject", "--subject", "biology", "--unit", "2", home=self.home)
        self.assertIsNone(out["entry"]["diagnosed"])
        # 还没开课的科目提前看看：自动用第一册
        _, out = run("learner.py", "add-subject", "--subject", "chemistry", "--unit", "0", home=self.home)
        self.assertEqual((out["entry"]["book"], out["entry"]["diagnosed"]), ("chemistry_9a_rjb", "notNeeded"))
        # 旧档案没有 diagnosed 字段：当作摸过底
        p = os.path.join(self.home, "学习档案", "profile.json")
        d = X.load_json(p)
        d["subjects"]["biology"].pop("diagnosed")
        X.save_json(p, d)
        self.assertEqual(self.tabs()["biology"], "ready")
        # 学习台数据带 tab
        import learner as L
        self.assertEqual(L.map_data(self.lr(), "math")["subjects"][0]["id"], "math")

    def test_from_start_and_browse(self):
        import learner as L
        self.init()
        # 加了物理、说学到第 2 单元（先记默认已会），又改成从头开始学：清掉那些默认，从八上第一单元起、不用摸底
        run("learner.py", "add-subject", "--subject", "physics", "--unit", "2", home=self.home)
        self.assertTrue(any(X.subject_of(i) == "physics" for i in self.lr().progress["items"]))
        _, out = run("learner.py", "add-subject", "--subject", "physics", "--from-start", home=self.home)
        self.assertEqual((out["entry"]["book"], out["entry"]["unit"], out["entry"]["diagnosed"]), ("physics_8a_rjb", 0, "notNeeded"))
        self.assertFalse(any(X.subject_of(i) == "physics" for i in self.lr().progress["items"]))
        self.assertEqual(self.tabs()["physics"], "ready")
        # 化学还没开课：从头开始学就是九上
        _, out = run("learner.py", "add-subject", "--subject", "chemistry", "--from-start", home=self.home)
        self.assertEqual(out["entry"]["book"], "chemistry_9a_rjb")
        # 没给 --unit 也没 --from-start：报错
        code, _ = run("learner.py", "add-subject", "--subject", "biology", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        # 生物还没加：只是看看的地图（八上），地图文件也生成了
        data = L.map_data(self.lr(), "biology")
        self.assertTrue(data["progress"]["browse"])
        self.assertEqual(data["progress"]["learner"]["currentBook"], "biology_8a_rjb")
        self.assertFalse(L.map_data(self.lr(), "math")["progress"]["browse"])
        names = sorted(os.path.basename(m) for m in run("learner.py", "map", home=self.home)[1]["maps"])
        self.assertEqual(names, sorted(f"闯关地图-{n}.html" for n in ("数学", "物理", "化学", "生物")))
        # 高中生从头开始学物理：高中第一册
        shutil.rmtree(self.home); os.makedirs(self.home)
        self.init(grade=10, book="math_bx1_rjb")
        _, out = run("learner.py", "add-subject", "--subject", "physics", "--from-start", home=self.home)
        self.assertEqual(out["entry"]["book"], "physics_bx1_rjb")

    def test_preview(self):
        self.init()
        run("learner.py", "apply-diagnosis", "--book", "math_8a_rjb", "--unit", "3", home=self.home)
        self.light("math_8a_rjb", 0.5)
        self.assertNotIn("previewOffer", run("learner.py", "status", home=self.home)[1])
        self.light("math_8a_rjb", 0.9)
        offer = run("learner.py", "status", home=self.home)[1]["previewOffer"]
        self.assertEqual((offer["subject"], offer["nextBook"]), ("math", "math_8b_rjb"))
        # 没开预习：下一册不推荐
        self.assertFalse(any(n.get("preview") for n in X.frontier(X.Graph("math"), self.lr(), "math_8a_rjb", 6)))
        # 孩子说先不预习：这一册不再问
        run("learner.py", "preview", "--subject", "math", "--decline", home=self.home)
        self.assertNotIn("previewOffer", run("learner.py", "status", home=self.home)[1])
        # 开预习：推荐里有下一册的关，地图带上那一册并标预习
        _, out = run("learner.py", "preview", "--subject", "math", home=self.home)
        self.assertEqual(out["preview"], "math_8b_rjb")
        self.assertTrue(any(n.get("preview") and n["why"] == "预习下一册" for n in out["next"]))
        import learner as L
        data = L.map_data(self.lr(), "math")
        self.assertEqual(data["progress"]["preview"], "math_8b_rjb")
        self.assertIn("math_8b_rjb", [b[0] for b in data["books"]])
        run("learner.py", "preview", "--subject", "math", "--off", home=self.home)
        self.assertNotIn("preview", self.lr().profile["subjects"]["math"])

    def test_term_change(self):
        from datetime import date
        import learner as L
        self.init(grade=8, term="上")
        # 8 月建档说「上学期」= 9 月开始的那一学期：12 月不提示换册
        self.edit_profile(termAt="2026-08-20")
        self.assertIsNone(L.term_change(self.lr()) if date.today() < date(2027, 2, 15) else None)
        # 去年 9 月定的初二上：今天（过了一个以上边界）要换
        self.edit_profile(termAt=str(date(date.today().year - 1, 9, 5)))
        tc = L.term_change(self.lr())
        self.assertIsNotNone(tc)
        # 摸底答错的关留成缺口
        gap = X.book_stages(X.Graph("math"), "math_8a_rjb")[0]
        lr = self.lr()
        lr.progress["items"][gap] = {"state": "none", "date": X.today(), "history": []}
        lr.save()
        _, out = run("learner.py", "new-term", home=self.home)
        ch = {c["subject"]: c for c in out["changed"]}
        self.assertEqual(ch["math"]["from"], "math_8a_rjb")
        self.assertEqual(self.lr().profile["subjects"]["math"]["book"], X.book_for_grade(X.Graph("math"), tc["grade"], tc["term"]))
        lr = self.lr()
        self.assertEqual(lr.state(gap), "none")
        self.assertEqual(lr.state(X.book_stages(X.Graph("math"), "math_8a_rjb")[-1]), "default")
        self.assertIsNone(L.term_change(lr))
        # 先不换：只更新日期
        self.edit_profile(termAt="2025-09-05")
        _, out = run("learner.py", "new-term", "--skip", home=self.home)
        self.assertTrue(out["skipped"])
        self.assertIsNone(L.term_change(self.lr()))

    def test_high_school_new_term_needs_books(self):
        self.init(grade=10, term="上", book="math_bx1_rjb")
        self.edit_profile(termAt="2025-09-05")
        code, out = run("learner.py", "new-term", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        _, out = run("learner.py", "new-term", "--book", "math=math_bx2_rjb", home=self.home)
        self.assertEqual(self.lr().profile["subjects"]["math"]["book"], "math_bx2_rjb")

class SpokenMath(unittest.TestCase):
    """解答题：孩子用语音输入法说的中文过程，页面要转成算式（中文数字、正负号、绝对值、大小写）。"""

    CASES = [
        ("已知 |a−2| 与 |b+3| 互为相反数，求 a + b 的值。", [
            ("因为 A -2的绝对值与 B 加三的绝对值互为相反数", "∵ |a − 2|与 |b + 3|互为相反数"),
            ("所以 A 等于2，B 等于负三", "∴ a = 2，b = −3"),
            ("所以a加b等于二加负三等于负一", "∴ a + b = 2 + (−3) = −1"),
            ("A减二的绝对值加上B加三的绝对值等于零", "|a − 2| + |b + 3| = 0"),
            ("x方加2x减三等于零", "x² + 2x − 3 = 0"),
            ("x的二次方减四等于零", "x² − 4 = 0"),
            ("四分之三加二分之一等于四分之五", "3/4 + 1/2 = 5/4"),
            ("十二乘三点五等于四十二", "12 × 3.5 = 42"),
            ("a等于正负三", "a = ±3"),
            ("这是一个一元二次方程", "这是一个一元二次方程"),
        ]),
        ("如图，AC = DC，∠A = ∠D，求证 △ACB ≌ △DCE", [
            ("因为角ACB等于九十度", "∵ ∠ACB = 90°"),
            ("三角形ABC全等于三角形DEF", "△ABC ≌ △DEF"),
            ("所以 A 等于2", "∴ A = 2"),
        ]),
    ]

    def test_mathify(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("没有 node")
        with open(os.path.join(SKILL, "assets", "practice", "practice.html"), encoding="utf-8") as f:
            h = f.read()
        code = h[h.index("  var TOK ="):h.index("  function workLines")]
        js = ("var CASES = " + json.dumps(self.CASES, ensure_ascii=False) + ";\n"
              "var D = {items: [{q: ''}]}, idx = 0;\n" + code +
              "\nvar out = []; CASES.forEach(function (c) { D.items[0].q = c[0];"
              " c[1].forEach(function (p) { out.push([p[0], mathify(p[0]), p[1]]); }); });"
              " console.log(JSON.stringify(out));")
        r = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr[:400])
        for said, got, want in json.loads(r.stdout):
            self.assertEqual(got, want, said)

if __name__ == "__main__":
    unittest.main()


class MistakeBook(unittest.TestCase):
    """v1.6：错题本——练习里第一次答错的题自动收、错因、消错题（同类题全对才能消）、录入卷子上的错题。"""

    NODE = "math_3a_rjb_cpt26"

    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="xg-test-")
        run("learner.py", "init", "--nickname", "小禾", "--birth", "2017-09", "--grade", "3", "--term", "上",
            "--unit", "8", "--subject", "math", home=self.home)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def build(self, spec, ok=True):
        p = os.path.join(self.home, "spec.json")
        X.write_json_file(p, spec, ensure_ascii=False)
        code, out = run("practice.py", "build", p, home=self.home, ok=False)
        if ok:
            self.assertEqual(code, 0, out)
        return out

    def paste(self, trace):
        text = "XGR0." + base64.urlsafe_b64encode(json.dumps(trace).encode()).decode().rstrip("=")
        return run("practice.py", "result", text, home=self.home)[1]

    def book(self):
        return X.load_json(os.path.join(self.home, "学习档案", "错题本", "math.json"))["items"]

    def spec_with_traps(self):
        items = [dict(SPEC["items"][0], svg="<svg viewBox='0 0 10 10'><circle r='4'/></svg>",
                      traps=["concept: 把 1/2 当成涂色部分", "reading: 数错了格子", None, "concept: 数的是空白部分"])] + SPEC["items"][1:]
        return dict(SPEC, items=items)

    def test_collect_first_wrong(self):
        s = self.build(self.spec_with_traps())["session"]
        tr = fake_trace(s, "practice", self.NODE, [(self.NODE, False), (self.NODE, True), (self.NODE, False), (self.NODE, True), (self.NODE, True)])
        tr["items"][0]["attempts"] = [{"t": 9000, "answer": "B", "correct": False}, {"t": 15000, "answer": "C", "correct": True}]
        tr["items"][0]["finalCorrect"] = True
        tr["summary"]["finalCorrect"] += 1                    # 统计跟着逐题（页面的 summary 就是从逐题算的）
        tr["summary"]["byNode"][self.NODE]["final"] += 1
        out = self.paste(tr)
        self.assertEqual(len(out["mistakes"]["added"]), 2)
        a, b = self.book()
        self.assertEqual((a["cause"], a["causeBy"], a["selfFixed"]), ("reading", "auto", True))   # 错项标的错因
        self.assertIn("数错了格子", a["why"])
        self.assertEqual(a["q"]["options"][2], "1/4")
        self.assertIn("<svg", a["q"]["svg"])
        self.assertEqual(a["from"]["label"], "练习")
        self.assertEqual(b["cause"], "rushed")              # 不到 3 秒就交了
        self.assertFalse(b["selfFixed"])
        again = self.paste(tr)                                 # 同一份记录再存：不重复收，回第一次的结果（错题备注还在）
        self.assertIn("repeat", again)
        self.assertEqual(again["mistakes"]["added"], out["mistakes"]["added"])
        self.assertEqual(len(self.book()), 2)
        st = run("learner.py", "status", home=self.home)[1]
        self.assertEqual(st["profile"]["subjects"]["math"]["mistakes"], {"open": 2, "ready": 0})
        import learner as L
        self.assertEqual(len(L.map_data(X.Learner(self.home), "math")["mistakes"]["items"]), 2)

    def test_diagnose_not_collected(self):
        tr = fake_trace("pdiag00000000001", "diagnose", None, [(self.NODE, False)] * 3)
        lr = X.Learner(self.home)
        import mistakes as M
        self.assertEqual(M.collect_from_trace(lr, tr, None), [])

    def test_traps_checked(self):
        bad = self.spec_with_traps()
        bad["items"][0]["traps"] = ["乱写", None, None, None]
        out = self.build(bad, ok=False)
        self.assertTrue(any("traps" in e for e in out["errors"]))
        out = self.build(SPEC)
        self.assertTrue(any("traps" in w for w in out["warnings"]))

    def test_redo_then_clear(self):
        s = self.build(SPEC)["session"]
        self.paste(fake_trace(s, "practice", self.NODE, [(self.NODE, False), (self.NODE, False)] + [(self.NODE, True)] * 3))
        m1, m2 = [it["id"] for it in self.book()]
        code, out = run("mistakes.py", "clear", "--id", m1, home=self.home, ok=False)
        self.assertNotEqual(code, 0)                         # 没做对同类题不能消
        q = lambda mid: {"type": "truefalse", "q": "同类题", "answer": True, "mistake": mid}
        self.build({"step": "redo", "items": [q(m1), q(m1), q("m00000000nope")]}, ok=False)   # 错题编号不存在
        rs = self.build({"step": "redo", "node": self.NODE, "items": [q(m1), q(m1), q(m2), q(m2)]})["session"]
        tr = fake_trace(rs, "redo", self.NODE, [(self.NODE, True), (self.NODE, True), (self.NODE, True), (self.NODE, False)])
        out = self.paste(tr)
        got = {r["id"]: r["passed"] for r in out["mistakes"]["redo"]}
        self.assertEqual(got, {m1: True, m2: False})
        a, b = self.book()
        self.assertEqual((a["status"], b["status"]), ("ready", "open"))
        self.assertEqual(len(b["challenges"]), 1)
        self.assertEqual(len(self.book()), 2)                # 同类题做错不再收进来
        out = run("mistakes.py", "clear", "--id", m1, home=self.home)[1]
        self.assertEqual(out["status"], "cleared")
        self.assertEqual(out["counts"], {"open": 1, "ready": 0, "cleared": 1})

    def test_cause_and_paper(self):
        s = self.build(SPEC)["session"]
        self.paste(fake_trace(s, "practice", self.NODE, [(self.NODE, False)] + [(self.NODE, True)] * 4))
        mid = self.book()[0]["id"]
        run("mistakes.py", "cause", "--id", mid, "--cause", "思路错误", "--why", "没想到先找单位 1", home=self.home)
        self.assertEqual(self.book()[0]["cause"], "approach")
        code, _ = run("mistakes.py", "cause", "--id", mid, "--cause", "不知道", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        body = {"q": {"q": "一根绳子用去 3/8，还剩几分之几？"}, "work": ["1 - 3/8", "= 4/8"], "childAnswer": "4/8", "answer": "5/8",
                "node": self.NODE, "cause": "calc", "why": "8 - 3 算成了 4", "solution": "1 = 8/8，8/8 - 3/8 = 5/8", "source": "周三作业"}
        out = run("mistakes.py", "add", "--subject", "数学", "--json", json.dumps(body, ensure_ascii=False), home=self.home)[1]
        it = self.book()[-1]
        self.assertEqual((it["origin"], it["from"]["label"], it["q"]["answer"], it["work"]), ("paper", "周三作业", "5/8", ["1 - 3/8", "= 4/8"]))
        self.assertEqual(out["counts"]["open"], 2)
        code, _ = run("mistakes.py", "add", "--subject", "math", "--json", json.dumps({"q": "x", "cause": "calc"}), home=self.home, ok=False)
        self.assertNotEqual(code, 0)                         # 没写解法不登记
        lst = run("mistakes.py", "list", home=self.home)[1]
        self.assertEqual(len(lst["subjects"]["math"]["items"]), 2)
        self.assertTrue(os.path.exists(os.path.join(self.home, "学习档案", "闯关地图-数学.html")))

    def test_photos(self):
        """录入错题的照片：学习台存进 错题本/照片/（带小图），登记时挂到错题上；对话里发的图片复制进来；不是图片不收"""
        import mistakes as M
        lr = X.Learner(self.home)
        jpg = b"\xff\xd8\xff\xe0" + b"0" * 2000
        got = M.save_photo(lr, "data:image/jpeg;base64," + base64.b64encode(jpg).decode(), base64.b64encode(jpg[:500]).decode())
        self.assertTrue(got["path"].startswith("错题本/照片/") and os.path.isfile(got["abs"]))
        with self.assertRaises(ValueError):
            M.save_photo(lr, base64.b64encode(b"<svg>").decode())
        outside = os.path.join(self.home, "拍的.png")
        with open(outside, "wb") as f:
            f.write(b"\x89PNG" + b"1" * 100)
        body = {"q": {"q": "如图，求 ∠ACB"}, "cause": "approach", "why": "没想到作辅助线", "solution": "连接 OC……",
                "photos": [got["path"], outside]}
        run("mistakes.py", "add", "--subject", "math", "--json", json.dumps(body, ensure_ascii=False), home=self.home)
        ph = self.book()[-1]["photos"]
        self.assertEqual(ph[0]["path"], got["path"])
        self.assertTrue(ph[0]["thumb"].startswith("data:image/jpeg;base64,"))
        self.assertTrue(ph[1]["path"].startswith("错题本/照片/") and ph[1]["thumb"].startswith("data:image/png"))
        code, _ = run("mistakes.py", "add", "--subject", "math", "--json", json.dumps(dict(body, photos=["nope.jpg"])), home=self.home, ok=False)
        self.assertNotEqual(code, 0)

    def test_strong_models_in_docs(self):
        """难题推荐换的模型：学习台从 STRONG_MODELS 取，文档里写的要和它一致"""
        import mistakes as M
        self.assertTrue(M.STRONG_MODELS)
        for doc in ("SKILL.md", "learn/mistakes.md", "routes/remedy.md", "使用说明书.md"):
            text = X.read_text(os.path.join(SKILL, doc))
            for m in M.STRONG_MODELS:
                self.assertIn(m, text, f"{doc} 里没写 {m}")
