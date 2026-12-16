"""七上动点、百分数和化学标准答案的出题回归。"""
import json
from pathlib import Path
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1] / "xgteacher-self-study-skills"
sys.path.insert(0, str(SKILL / "scripts"))
import itemcheck as I
import practice as P


class MotionCheck(unittest.TestCase):
    @staticmethod
    def question(q, answer, var="t"):
        spec = json.loads((SKILL / "build/examples/junior.json").read_text(encoding="utf-8"))
        first = P.expand(spec["items"])[0]
        return dict(first, q=first["scene"] + "\n" + q, answer=answer, var=var)

    def test_initial_time_is_a_condition_not_the_answer(self):
        for text in ("P、Q 第一次相遇时，t 的值是多少？", "两点表示的数分别为 −6 + 3t 和 6 − t。第一次相遇时 t = （ ）。"):
            q = self.question(text, "3")
            errors, warnings = I.check_items({"items": [q]})
            self.assertFalse(errors)
            self.assertTrue(any("复核" in w for w in warnings))
            self.assertIsNone(I.verified_var(dict(q, answer="0")))

    def test_only_meeting_equation_can_verify_t(self):
        q = self.question("P、Q 第一次相遇时，满足方程 3t + t = 12，解出 t。", "3")
        self.assertEqual(I.check_items({"items": [q]}), ([], []))
        self.assertEqual(I.verified_var(q), "t")
        for ans in ("0", "t=0", "1", ["3", "0"]):
            with self.subTest(ans=ans):
                err = I.unknown_problem(dict(q, answer=ans))
                self.assertIn("3t + t = 12", err or "")
                self.assertNotIn("t = 0", err)
        self.assertIn('"var": "t"', I.unknown_problem(dict(q, var="x")) or "")

    def test_fixed_input_cannot_be_the_expression_value(self):
        for given in ("已知 x = 3", "当 x = 3 时"):
            it = dict(type="fill", q=given + "，求 2x + 1 的值。", answer="7", var="x")
            self.assertIn("不成立", I.unknown_problem(it) or "")
            self.assertIsNone(I.unknown_problem(dict(it, var="")))


class PercentCheck(unittest.TestCase):
    def test_complete_percentage(self):
        for pct in ("10%", "20％", "10.0%", "0.50%"):
            q = f"某商品先上涨 {pct}，再下降 {pct}，"
            with self.subTest(pct=pct):
                self.assertIsNone(I.same_percent_trap(dict(type="truefalse", q=q + "最终比原价低。", answer=True)))
                for tail in ("最终价格不变。", "最终变化 0%。", "最终变化 0.0％。"):
                    self.assertTrue(I.same_percent_trap(dict(type="truefalse", q=q + tail, answer=True)))
        self.assertIsNone(I.same_percent_trap(dict(type="truefalse", q="先上涨 10%，再下降 10%，最后比原价低 1%。", answer=True)))
        self.assertIsNone(I.same_percent_trap(dict(type="truefalse", q="上涨 0% 再下降 0% 后不变。", answer=True)))


class ChemistryCheck(unittest.TestCase):
    @staticmethod
    def errors(kind, answer, unit=""):
        item = dict(type=kind, q="写出结果。", _subject="chemistry", answer=answer, unit=unit)
        return I.check_items({"items": [item]})[0]

    def test_chemical_answers_including_solve_and_alternatives(self):
        for kind in ("fill", "solve"):
            for ans in ("H2O", "Na+", "Al2O3", "H²O", "CO²", "Al²O³", "HCl⁺NaOH=NaCl⁺H₂O",
                        "MgO+₂HCl=MgCl₂+H₂O", ["二氧化碳", "CO²"]):
                with self.subTest(kind=kind, ans=ans):
                    self.assertTrue(any("角标" in e for e in self.errors(kind, ans)))
            for ans in ("H₂O", "SO₄²⁻", "Fe²⁺", "NH₄⁺", "MgO + 2HCl = MgCl₂ + H₂O",
                        "H⁺ + OH⁻ = H₂O", "Fe³⁺ + 3OH⁻ = Fe(OH)₃", "Na⁺(aq)", "O₂⁻", ["CO₂", "二氧化碳"]):
                with self.subTest(kind=kind, ans=ans):
                    self.assertFalse(self.errors(kind, ans))

    def test_units_and_scientific_notation(self):
        for kind in ("fill", "solve"):
            for unit in ("g/cm3", "g/cm₃", "cm2"):
                with self.subTest(unit=unit):
                    self.assertTrue(any(unit in e and "角标" in e for e in self.errors(kind, "2.7", unit)))
            for ans, unit in (("2.7", "g/cm³"), ("1e-10", "mol/L"), (1e-10, "mol/L"),
                              ("6.02E23", "mol⁻¹"), ("1E+3", "mL"), ("0", "cm²")):
                with self.subTest(ans=ans, unit=unit):
                    self.assertFalse(self.errors(kind, ans, unit))
        self.assertFalse(I.chem_plain(dict(type="solve", _subject="chemistry")))
        self.assertFalse(I.chem_plain(dict(type="fill", _subject="math", answer="H²")))


if __name__ == "__main__":
    unittest.main()
