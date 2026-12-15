"""化学填空的出题检查和练习页判分，覆盖反应式中的连接符、系数和单位。"""
import shutil
import unittest

if __package__:
    from . import test_grading as grading
else:
    import test_grading as grading


class ChemistryBuild(unittest.TestCase):
    def test_spaces_do_not_change_the_meaning_of_plus(self):
        for answer in ("HCl+NaOH=NaCl+H₂O", "HCl+ NaOH=NaCl+ H₂O", "HCl +NaOH = NaCl + H₂O",
                       "MgO + 2HCl = MgCl₂ + H₂O", "H⁺ + OH⁻ = H₂O"):
            with self.subTest(answer=answer):
                item = dict(type="fill", q="写出化学方程式。", answer=answer, _subject="chemistry")
                self.assertEqual(grading.I.check_items({"items": [item]})[0], [])

    def test_plain_charges_are_still_rejected(self):
        for answer in ("Na+", "Na + ", "Fe2+", "SO₄²-", "H+ + OH- = H₂O", "H⁺+OH-=H₂O", "H 2 O", "Na+(aq)"):
            with self.subTest(answer=answer):
                item = dict(type="fill", answer=answer, _subject="chemistry")
                self.assertEqual(grading.I.chem_plain(item), answer)


@unittest.skipUnless(shutil.which("node"), "需要 Node.js 运行练习页判分函数")
class ChemistryGrading(unittest.TestCase):
    def check(self, answer, right, wrong, unit=""):
        item = dict(type="fill", node="chemistry_9b_rjb_cpt181", answer=answer, unit=unit)
        results = grading.grade([(item, v) for v in right + wrong])
        for v, result in zip(right + wrong, results):
            with self.subTest(answer=answer, unit=unit, typed=v):
                self.assertEqual(result, v in right)

    def test_coefficients_after_a_separator(self):
        self.check("MgO + 2HCl = MgCl₂ + H₂O",
                   ["MgO+2HCl=MgCl₂+H₂O", "MgO+2HCl=MgCl2+H2O"],
                   ["MgO+₂HCl=MgCl₂+H₂O", "MgO+²HCl=MgCl₂+H₂O", "MgO⁺2HCl=MgCl₂+H₂O"])
        self.check("HCl+NaOH=NaCl+H₂O", ["HCl + NaOH = NaCl + H2O"],
                   ["HCl⁺NaOH=NaCl⁺H₂O", "HCl+NaOH=NaCl⁺H₂O"])

    def test_ions_and_legacy_formulas(self):
        self.check("H⁺ + OH⁻ = H₂O", ["H++OH-=H2O", "H⁺+OH⁻=H₂O"], ["H⁺⁺OH⁻=H₂O"])
        self.check("H++OH-=H2O", ["H⁺+OH⁻=H₂O"], ["H⁺⁺OH⁻=H₂O"])
        self.check("Na+(aq)", ["Na⁺(aq)"], ["Na⁻(aq)"])
        self.check("MgO+2HCl=MgCl2+H2O", ["MgO+2HCl=MgCl₂+H₂O"], ["MgO+₂HCl=MgCl2+H2O"])
        self.check("SO42-", ["SO₄²⁻", "SO42-"], ["SO₄²⁺"])

    def test_unit_is_optional_and_can_only_appear_once(self):
        self.check("20", ["20", "20%", "２０％", "20.0 %"], ["20%%", "20%％"], unit="%")
        self.check("18", ["18", "18 g"], ["18gg", "18 g g", "¹⁸g"], unit="g")
        self.check("2.7", ["2.7", "2.7g/cm³", "2.7g/cm3"],
                   ["2.7g/cm₃", "2.7g/cm3g/cm³"], unit="g/cm³")


if __name__ == "__main__":
    unittest.main()
