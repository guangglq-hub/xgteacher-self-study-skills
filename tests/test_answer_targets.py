"""核对题目所求、标准答案与实际页面允许的写法。"""
import json
from pathlib import Path
import shutil
import unittest

if __package__:
    from . import test_grading as G
else:
    import test_grading as G


def example(name):
    return json.loads((Path(G.SKILL) / "build" / "examples" / (name + ".json")).read_text(encoding="utf-8"))


class AnswerTargets(unittest.TestCase):
    def test_explicit_target(self):
        q = dict(type="fill", q="解方程 3x + 2 = 35。", answer="11")
        for overrides in (dict(var="y"), dict(var="", answer="12"), dict(answer="y=11"), dict(var="x", answer="y=11")):
            with self.subTest(overrides=overrides):
                self.assertTrue(G.I.unknown_problem(dict(q, **overrides)))
        self.assertIsNone(G.I.unknown_problem(dict(q, var="x")))
        self.assertIsNone(G.I.unknown_problem(dict(q, q="已知 x 是方程 3x+2=35 的解，求 x+5。", var="", answer="16")))

    def test_only_original_counts_in_correction(self):
        q = example("review")["items"][1]
        self.assertEqual(G.P.answer_var(q), "x")
        self.assertIsNone(G.I.unknown_problem(q))
        wrong = dict(q, answer="5")
        self.assertIsNone(G.P.answer_var(wrong))
        self.assertTrue(G.I.unknown_problem(wrong))
        self.assertIn("不成立", G.I.unknown_problem(dict(wrong, var="x")))

    def test_unverified_answers_require_review(self):
        for q, a in (("解方程 3x = 2，结果保留两位小数。", "0.67"), ("解方程 ∛(2x) = 2。", "4")):
            errors, warnings = G.I.check_items({"items": [dict(q=q, type="fill", var="x", answer=a)]})
            self.assertFalse(errors)
            self.assertTrue(any("未能精确代入" in w for w in warnings))

    def test_units_with_and_without_spaces(self):
        for space in ("", " "):
            q = f"向 100{space}g 水中加入 25{space}g 食盐，完全溶解后溶质的质量分数是多少？"
            self.assertIsNone(G.I.unknown_problem(dict(type="fill", q=q, answer="20", unit="%")))
        self.assertIn("m", G.I.algebra_letters("2m+3=7"))

    @unittest.skipUnless(shutil.which("node"), "需要 Node.js")
    def test_senior_final_answer(self):
        spec = example("senior")
        q = G.P.expand(spec["items"])[-1]
        self.assertEqual(G.P.answer_var(q), "L")
        errs = []
        G.P.check_one(q, "第 4 问", spec["step"], errs)
        self.assertEqual(errs, [])
        self.assertEqual(G.grade([(q, x) for x in ["6", "L=6", "Ｌ＝６", "x=6", "l=6", "L=5"]]),
                         [True, True, True, False, False, False])


if __name__ == "__main__":
    unittest.main()
