"""方程验算要覆盖完整等式，不能在根号、绝对值或百分号处只取一截。"""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "xgteacher-self-study-skills" / "scripts"))
import itemcheck as I


class Equations(unittest.TestCase):
    def check_pair(self, formula, right, wrong, var="x"):
        q = f"解方程 {formula}。"
        item = dict(type="fill", q=q, answer=right, var=var)
        self.assertEqual(I.verified_var(item), var)
        self.assertIsNone(I.unknown_problem(item))
        item["answer"] = wrong
        self.assertIsNone(I.verified_var(item))
        self.assertIn("不成立", I.unknown_problem(item) or "")

    def test_percent_is_not_discarded(self):
        self.check_pair("2x = 50%", "0.25", "25")
        self.check_pair("20％x + 3 = 9", "30", "6")
        self.check_pair("x + 20%x = 60", "50", "60")
        self.check_pair("12.5% × x = 4", "32", "0.32")

    def test_square_root_including_non_square_substitutions(self):
        self.check_pair("√(x + 1) = 3", "8", "2")
        self.check_pair("3 = √x", "9", "3")
        self.check_pair("2√(x + 1) = 6", "8", "3")
        self.check_pair("√(x+2) = x", "2", "-1")
        self.check_pair("√(2x + 1) = √(x + 2)", "1", "-3")

    def test_absolute_value_and_range(self):
        self.check_pair("|x − 1| + 2x = 5", "2", "2.5")
        self.check_pair("2｜x − 1｜ = 6（x < 0）", "-2", "4")
        self.check_pair("x² = 9（x > 0）", "3", "-3")

    def test_uppercase_unknown_and_function_notation(self):
        self.check_pair("2L − 4 = 8", "6", "2", var="L")
        for q in ("f(2) = 6", "D(2) = 6"):
            self.assertIsNone(I.verified_var(dict(q=q, answer="3")))

    def test_unsupported_equations_require_review(self):
        for q in ("πx + 2x = 6", "2x = 6‰", "∛(2x) = 6", "2x = 6°", "sin(x) + 2x = 6"):
            with self.subTest(q=q):
                eq, = I.equations(q)
                self.assertEqual(eq[0], q)
                self.assertIsNone(I.holds(eq, "x", Fraction(3)))
                self.assertIsNone(I.verified_var(dict(q=q, answer="3")))

    def test_rounded_values_are_not_exact_substitutions(self):
        for instruction in ("结果保留两位小数", "保留 2 位小数", "四舍五入到百分位", "精确到 0.01", "取近似值"):
            q = "解方程 3x = 2，" + instruction + "。"
            with self.subTest(q=q):
                self.assertTrue(I.is_approximate(q))
                self.assertEqual(I.equations(q), [])
                self.assertIsNone(I.unknown_problem(dict(type="fill", q=q, var="x", answer="0.67")))
        self.assertFalse(I.is_approximate("保留原方程 3x=2，求精确值。"))
        self.check_pair("3x = 2", "2/3", "0.67")


if __name__ == "__main__":
    unittest.main()
