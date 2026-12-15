"""填空判分（练习页 practice.html 里的 caseOn / normAns / toNum / fillCorrect，在 node 里原样跑）和 build 认出的所求未知数（var）。
浏览器里从头做一遍的版本是 test_grading_browser.py（要 Playwright）。"""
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
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import practice as P

PRACTICE_HTML = os.path.join(SKILL, "assets", "practice", "practice.html")


def page_js(*names):
    """练习页里真的那几段代码（函数、键盘常量），原样取出来在 node 里跑。"""
    with open(PRACTICE_HTML, encoding="utf-8") as f:
        html = f.read()
    pieces = []
    for name in names:
        m = (re.search(r"  function " + name + r"\([^\n]*\}\n", html)                 # 一行写完的
             or re.search(r"  function " + name + r"\(.*?\n  \}\n", html, re.S)
             or re.search(r"  var " + name + r" = .*?;\n", html, re.S))
        assert m, name
        pieces.append(m.group(0))
    return "".join(pieces)


def grade(cases):
    """cases: [(题目, 孩子写的)] → [对不对]。用练习页里真的判分代码。"""
    js = ("const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          + page_js("subjectOf", "caseOn", "normAns", "toNum", "chemTokens", "chemSame", "chemMatch", "fillCorrect")
          + "process.stdout.write(JSON.stringify(cases.map(c => fillCorrect(c[0], c[1]))));")
    p = subprocess.run(["node", "-e", js], input=json.dumps(cases, ensure_ascii=False), capture_output=True, text=True,
                       encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


@unittest.skipUnless(shutil.which("node"), "要 node")
class FillGrading(unittest.TestCase):
    def check(self, item, right, wrong):
        got = grade([(item, v) for v in right + wrong])
        self.assertEqual(got, [True] * len(right) + [False] * len(wrong), (item, right, wrong))

    def test_unknown_written_with_its_letter(self):
        item = {"type": "solve", "answer": "11", "var": "x"}
        self.check(item, ["11", "x=11", "x＝11", "x = 11", "X=11", "x=22/2"], ["y=11", "2x=22", "x=", "x=12", "11=x"])

    def test_without_var_only_the_number(self):
        self.check({"type": "fill", "answer": "11"}, ["11", "11.0"], ["x=11"])

    def test_author_wrote_the_letter(self):
        self.check({"type": "fill", "answer": "x=11", "var": "x"}, ["11", "x=11"], ["y=11"])

    def test_unit_after_the_letter(self):
        self.check({"type": "fill", "answer": "13", "unit": "层", "var": "x"}, ["13", "13层", "x=13层"], ["x=12层"])

    def test_element_symbols_keep_case(self):
        for sym, bad in (("Co", ["CO", "co", "cO"]), ("Na", ["NA", "na"]), ("Cl", ["CL", "cl"])):
            self.check({"type": "fill", "answer": sym}, [sym, "Ｃｏ" if sym == "Co" else sym], bad)

    def test_formula_subscripts(self):
        self.check({"type": "fill", "answer": "H₂O"}, ["H2O", "H₂O"], ["h2o", "H2o"])
        self.check({"type": "fill", "answer": "CO2"}, ["CO₂", "CO2"], ["Co2", "co2"])

    def test_ion_charges_in_chemistry(self):
        chem = "chemistry_9a_rjb_cpt181"
        self.check({"type": "fill", "answer": "Na⁺", "node": chem}, ["Na+", "Na⁺"], ["Na", "NA+", "Na-"])
        self.check({"type": "fill", "answer": "SO₄²⁻", "node": chem}, ["SO42-", "SO₄²⁻", "SO4²⁻"], ["SO4", "SO42+"])
        self.check({"type": "fill", "answer": "x²", "node": "math_7a_rjb_cpt8"}, ["x²", "x^2"], ["x2"])   # 数学的 ² 不当普通数字

    def test_misplaced_marks_in_chemistry(self):
        # 复查 997908f：直接打的数字、+、- 不管位置；用了角标就得放对（上标、下标写反不算）
        chem = "chemistry_9a_rjb_cpt181"
        self.check({"type": "fill", "answer": "H₂O", "node": chem}, ["H2O", "H₂O"], ["H²O", "H₂O₂", "H2"])
        self.check({"type": "fill", "answer": "Fe²⁺", "node": chem}, ["Fe2+", "Fe²⁺", "Fe²+", "Fe2⁺"], ["Fe₂⁺", "Fe₂+", "Fe+2"])
        self.check({"type": "fill", "answer": "SO₄²⁻", "node": chem}, ["SO42-", "SO₄2-", "SO4²⁻"], ["SO₄₂⁻", "SO⁴²⁻", "SO₄²⁺"])
        self.check({"type": "fill", "answer": "H2O", "node": chem}, ["H2O", "H₂O"], ["HO", "H3O"])   # 题库写普通数字的比不了位置（出题按规范写角标）
        self.check({"type": "fill", "answer": ["CO₂", "二氧化碳"], "node": chem}, ["CO2", "二氧化碳"], ["CO²", "Co2"])
        self.check({"type": "fill", "answer": "18", "node": chem}, ["18", "18.0"], ["¹⁸", "₁₈"])   # 纯数字照常比数值
        self.check({"type": "fill", "answer": "44", "unit": "g/mol", "node": chem}, ["44", "44g/mol"], ["4₄"])

    def test_lowercase_answers_still_lenient(self):
        self.check({"type": "fill", "answer": "8x²"}, ["8x²", "8X²", "8x^2", "8*x**2"], ["8x"])

    def test_case_override(self):
        self.check({"type": "fill", "answer": "Tom", "case": False}, ["tom", "TOM"], [])
        self.check({"type": "fill", "answer": "abc", "case": True}, ["abc"], ["ABC"])


@unittest.skipUnless(shutil.which("node"), "要 node")
class FillKeys(unittest.TestCase):
    """填空键盘：化学题不配算式键盘，只在输入框下面给角标；初高中不按答案加字母键（免得把答案摆出来）。"""

    def pad(self, item, stage):
        js = ("const D = {stage: " + json.dumps(stage) + "};\n"
              + page_js("STAGE_KEYS", "CHEM_SUBS", "subjectOf", "caseOn", "fillPad")
              + "const it = " + json.dumps(item, ensure_ascii=False) + ";\n"
              + "process.stdout.write(JSON.stringify(fillPad(it, [].concat(it.answer).map(String))));")
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_chemistry_types_on_the_keyboard(self):
        got = self.pad({"type": "fill", "answer": "Co", "node": "chemistry_9a_rjb_cpt181"}, "junior")
        self.assertIsNone(got["keys"])
        self.assertTrue(got["chem"])
        number = self.pad({"type": "fill", "answer": "18", "node": "chemistry_9a_rjb_cpt181"}, "junior")
        self.assertEqual((number["keys"], number["chem"], number["numeric"]), (None, False, True))

    def test_junior_keys_do_not_spell_the_answer(self):
        got = self.pad({"type": "fill", "answer": "a+b", "node": "math_7a_rjb_cpt8"}, "junior")
        self.assertFalse({"a", "b", "A", "B"} & set(got["keys"]))
        self.assertIn("x", got["keys"])   # 学段键盘本来就有的照旧

    def test_primary_still_gets_the_letters_it_needs(self):
        got = self.pad({"type": "fill", "answer": "A", "node": "math_4a_rjb_cpt8"}, "mid")
        self.assertTrue({"A", "a"} <= set(got["keys"]))


class AnswerVar(unittest.TestCase):
    def var(self, q, answer, **kw):
        return P.answer_var(dict(kw, type=kw.pop("type", "fill"), q=q, answer=answer))

    def test_asked_letter(self):
        self.assertEqual(self.var("小林解方程 (2x − 1)/3 − (x + 1)/2 = 1，找出他的错误，解出 x 并检验。", "11", type="solve"), "x")
        self.assertEqual(self.var("要使这两个方程成为一对，a 应等于多少？", "19"), "a")
        self.assertEqual(self.var("若关于 x 的方程 2x + m = 5 的解是 x = 1，求 m 的值。", "3"), "m")
        self.assertEqual(self.var("x =（　）时，2x + 1 = 7", "3"), "x")
        self.assertEqual(self.var("解方程 3x+2=35", "x=11"), "x")
        self.assertEqual(self.var("解方程 3x + 2 = 35。", "11"), "x")
        self.assertEqual(self.var("已知 x + 1 = 4，求 x 的值。", "3"), "x")
        self.assertEqual(self.var("方程 2x − 4 = 0 的解是（　）。", "2"), "x")
        self.assertEqual(self.var("当 t 为何值时，P、Q 两点相遇？", "3"), "t")
        self.assertEqual(self.var("x = 2 是方程 3x + a = 10 的解，求 a 的值。", "4"), "a")

    def test_given_value_is_not_the_unknown(self):
        # 复查 997908f：给了值的字母是已知量，问的是距离、式子的值；写 t=4、x=7 不能算对
        self.assertIsNone(self.var("当 t = 2 时，P、Q 两点相距几个单位？", "4"))
        self.assertIsNone(self.var("已知 x = 3，求 2x + 1 的值。", "7"))
        self.assertIsNone(self.var("当 x = 2 时，求 x + 5 的值。", "7"))
        self.assertIsNone(self.var("求 x + y 的值", "5"))
        with open(os.path.join(SKILL, "build", "examples", "junior.json"), encoding="utf-8") as f:
            part = json.load(f)["items"][0]["parts"][0]
        self.assertIsNone(P.answer_var(part))

    def test_not_an_unknown(self):
        self.assertIsNone(self.var("书架共有几层？", "13", unit="层"))
        self.assertIsNone(self.var("长方形长 5 m，宽 3 m，面积是多少 m²？", "15"))
        self.assertIsNone(self.var("合并同类项：3x² + 5x² =（　）", "8x²"))
        self.assertIsNone(self.var("求 x、y 的值之和", "5"))
        self.assertIsNone(self.var("请写出钴元素的符号。", "Co"))
        self.assertIsNone(self.var("5x = 20，x = ?", "4", var=""))
        self.assertEqual(self.var("x 的值？", "4", var="y"), "y")

    def test_build_writes_var(self):
        home = tempfile.mkdtemp(prefix="xg-test-grade-")
        self.addCleanup(shutil.rmtree, home, True)
        env = dict(os.environ, XG_HOME=home, XG_UPDATE_OFF="1", XG_LOG_DIR=os.path.join(home, "logs"),
                   XG_MCP_CONFIG=os.path.join(home, "none.json"))

        def cli(script, *args):
            p = subprocess.run([sys.executable, "-B", os.path.join(SKILL, "scripts", script), *args, "--home", home],
                               cwd=home, env=env, capture_output=True, text=True, encoding="utf-8", timeout=30)
            self.assertEqual(p.returncode, 0, (p.stdout + p.stderr)[:400])
            return json.loads(p.stdout)
        cli("learner.py", "init", "--nickname", "模拟", "--grade", "7", "--term", "上", "--birth", "2013-09",
            "--unit", "3", "--subject", "math")
        out = cli("practice.py", "build", os.path.join(SKILL, "build", "examples", "review.json"))
        with open(out["page"][:-5] + ".spec.json", encoding="utf-8") as f:
            spec = json.load(f)
        self.assertEqual([it.get("var") for it in spec["items"]], [None, None, "x", "a", None])
        self.assertTrue(os.path.isabs(out["panel"]["args"]["workspace"]))


if __name__ == "__main__":
    unittest.main()
