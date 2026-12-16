"""1.7.2 实际答题复查。新建单人档案，覆盖出题检查、网页判分和再挑战存档。"""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

if __package__:
    from . import test_archive_regression as R, test_grading as G
else:
    import test_archive_regression as R
    import test_grading as G

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


class QuestionReview(unittest.TestCase):
    def test_sequence_and_clear_time_reference(self):
        prefix = "P 从 A 出发，到达 B 后立即折返，每秒向左走 1 个单位"
        for extra in ("。Q 同时从 B 出发", "，Q 同时从 B 出发", "。与此同时，Q 从 B 出发",
                      "。Q 从 B 同时出发", "；动点 Q 也同时由 B 开始运动"):
            it = dict(type="solve", q=prefix + extra + "。")
            self.assertTrue(any("歧义" in e for e in G.I.check_items({"items": [it]})[0]), extra)
        for extra in ("。t = 0 时，Q 同时从 B 出发", "。P 到达 B 的瞬间，Q 同时从 B 出发",
                      "。当 P 从 A 出发时，Q 也从 B 出发", "。P 折返时，Q 从 B 同时出发",
                      "。第二次实验中，P、Q 同时出发"):
            self.assertIsNone(G.I.ambiguous_start(prefix + extra + "。"), extra)

    def test_equation_limits(self):
        for q in ("已知 x > 0，解方程 x² = 9。", "设 0 < x ≤ 3，解方程 x² = 9。",
                  "解方程 x² = 9，且 x >= 3。", "解方程 x² = 9（0 < x < 4）。"):
            it = dict(type="fill", q=q, answer="3")
            self.assertEqual(G.P.answer_var(it), "x", q)
            self.assertFalse(G.I.unknown_problem(it))
            self.assertIsNone(G.P.answer_var(dict(it, answer="-3")))
            for wrong in (dict(answer="-3"), dict(answer=["3", "-3", "三"], var="x")):
                self.assertIn("取值条件", G.I.unknown_problem(dict(it, **wrong)) or "", q)
        it = dict(type="solve", q="若 x < 0，解方程 x² = 9。", answer="-3")
        self.assertEqual(G.P.answer_var(it), "x")
        self.assertIsNone(G.I.unknown_problem(dict(it, q="已知 y > 0，解方程 x² = 9。", var="x")))

    def test_alternative_answers_and_scientific_notation(self):
        for rhs, ans in (("15", ["1.5", "3/2", "一又二分之一"]), ("15", "1 1/2"),
                         ("0.000001", 1e-7), ("0.000001", "1×10⁻⁷"), ("0.000001", "x=1e-7")):
            it = dict(type="fill", q=f"解方程 10x = {rhs}。", answer=ans)
            self.assertFalse(G.I.unknown_problem(it), ans)
            self.assertEqual(G.P.answer_var(it), "x", ans)
        self.assertIn("不成立", G.I.unknown_problem(dict(it, var="x", answer=["二", "2"])) or "")

    def test_unassigned_node_keeps_legacy_summary_and_checks_counts(self):
        items = [dict(qid="q1", node=None, firstTry=True, finalCorrect=True),
                 dict(qid="q2", node=R.FRACTION, firstTry=False, finalCorrect=True)]
        trace = dict(step="redo", items=items, summary={"byNode": {
            "null": dict(total=1, firstTry=1, final=1), R.FRACTION: dict(total=1, firstTry=0, final=1)}})
        self.assertEqual(G.P.check_trace(trace, None), [])
        trace["summary"]["byNode"]["null"]["total"] = 3
        self.assertIn("分知识点的统计对不上逐题", G.P.check_trace(trace, None))


@unittest.skipUnless(shutil.which("node"), "需要 Node.js")
class AnswerPage(unittest.TestCase):
    def test_mixed_numbers(self):
        cases = [
            ("1.5", "1 1/2", True), ("1 1/2", "3/2", True), ("1 1/2", "11/2", False),
            ("5.5", "1 1/2", False), ("-3/2", "x＝−１　１／２", True),
            ("3/2", "x=1又1/2 m", True), ("3/2", "1 1 / 2", True),
            ("3/2", "1 1/0", False), ("3/2", "1 2/1", False), ("11/2", "11 / 2", True),
        ]
        self.assertEqual(G.grade([(dict(answer=a, var="x", unit="m"), v) for a, v, _ in cases]),
                         [correct for _, _, correct in cases])

    def test_order_and_retry_use_visible_labels(self):
        js = G.page_js("orderPrefix", "check") + """
        const item = {type:'order',items:['1',' 1 ',2]};
        console.log(JSON.stringify([[1,0,2],[0,1,2],[1,2,0],[0,0,2]].map(ans =>
          [check(item,ans),orderPrefix(item,ans)])));
        """
        out = subprocess.check_output(["node", "-e", js], text=True, timeout=10)
        self.assertEqual(json.loads(out), [[True, 3], [True, 3], [False, 1], [False, 1]])


@unittest.skipIf(sync_playwright is None, "需要 Playwright 和 Chromium")
class BrowserRedo(R.Case):
    scripts = R.NEW

    def test_paper_mistake_without_a_node(self):
        paper = dict(q={"q": "1+1=3，对吗？"}, cause="method", solution="1+1=2。")
        mid = self.cli("mistakes.py", "add", "--subject", "math", "--json", json.dumps(paper))["id"]
        src = self.home / "redo.json"
        items = [dict(type="truefalse", q=q, answer=True, mistake=mid) for q in ("2+4=6。", "4+7=11。")]
        src.write_text(json.dumps(dict(step="redo", items=items)), encoding="utf-8")
        sheet = self.cli("practice.py", "build", str(src))
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(reduced_motion="reduce")
            page.set_default_timeout(5000)
            page.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>{window.record=s}}})")
            page.goto(Path(sheet["page"]).as_uri())
            page.locator("#startBtn").click()
            for _ in items:
                page.locator("#questionScroll:not(.slide-out)").wait_for()
                page.locator('#area .opt[data-k="true"]').click()
                page.locator("#nextBtn").click()
            page.locator("#copyRec").click()
            page.wait_for_function("typeof window.record === 'string'")
            record = page.evaluate("window.record")
            browser.close()
        result = self.cli("practice.py", "result", record)
        redo, = result["mistakes"]["redo"]
        self.assertEqual((redo["id"], redo["right"], redo["status"]), (mid, 2, "ready"))
