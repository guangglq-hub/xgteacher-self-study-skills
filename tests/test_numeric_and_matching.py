"""单人复查 1b64db6。直接运行网页里的数值、单位和连线判分代码。"""
import json
import shutil
import subprocess
import unittest

if __package__:
    from . import test_grading as G
else:
    import test_grading as G


@unittest.skipUnless(shutil.which("node"), "需要 Node.js")
class NumericAndMatching(unittest.TestCase):
    def answers(self, key, right, wrong, **fields):
        item = dict(type="fill", answer=key, **fields)
        actual = G.grade([(item, v) for v in right + wrong])
        self.assertEqual(actual, [True] * len(right) + [False] * len(wrong))

    def test_signs_and_fractions(self):
        self.answers("5", ["+5", "＋５", "x=+5", "X＝＋10/2", "5.000", "-10/-2"],
                     ["-5", "5/0", "++5", "5e1", "x=-5", "y=5", "5.0000000001"], var="x")
        self.answers("+3/8", [".375", "0.375", "6/16", "+1.5/4"], ["3/80", "-3/8", "0/0"])
        self.answers("9007199254740993", ["9007199254740993.0"], ["9007199254740992"])

    def test_tiny_concentrations(self):
        for key in ("1×10⁻³", "1e-3", 0.001):
            self.answers(key, ["1×10⁻³", "1×10^-3", "1*10**-3", "1e-3 mol/L", "0.001", "1/1000"],
                         ["1×10³", "1×10₋₃", "1×10⁻³2", "0", "0.0001"], unit="mol/L", node="chemistry_bx1_rjb_cpt116")
        self.answers("6.02×10²³", ["6.02E23", "6.02 * 10^23", "6.02×10²³"], ["6.02×10⁻²³", "6.02×10²"])
        for answer in (1e-10, "1e-10", "0.0000000001", ["1e-10", "十亿分之零点一"]):
            with self.subTest(answer=answer):
                self.answers(answer, ["0.0000000001", "1/10000000000", "1E−10 mol/L", "10e-11"],
                             ["0", "0.0000000009", "1e-11", "1e-10 mol/l", "1e-10 mol/L mol/L", "1e999999999"],
                             node="chemistry_xzxbx1_rjb_cpt129", unit="mol/L")
        self.answers(0, ["+0", "-0.0"], ["1e-12", "1e-1000", "1/0", "0/0"])

    def test_units_keep_case_independently_of_the_variable(self):
        self.answers("0.5", ["1÷2", "1÷2g", "1/2 g", "0.5g"], ["1÷2G", "1÷2gg", "1÷0g"],
                     node="chemistry_9a_rjb_cpt262", unit="g")
        for node in ("chemistry_9a_rjb_cpt262", "physics_8a_rjb_cpt11"):
            self.answers("50", ["50", "50mL", "X=50 mL"], ["50ML", "50ml", "50mLmL"], node=node, unit="mL", var="x")
        self.answers("2.7", ["2.7g/cm³", "2.7g/cm3"], ["2.7g/cm₃", "2.7G/cm3"], node="chemistry_9a_rjb_cpt262", unit="g/cm3")

    def test_matching_visible_labels_and_swap_groups(self):
        pairs = [["−3", "3"], ["+3", "3"], ["−5", "5"]]
        reverse = [p[::-1] for p in pairs]
        swap = [["向东", "正"], ["向西", "负"], ["原点", "0"]]
        cases = [
            (dict(pairs=pairs), [1, 0, 2], []),
            (dict(pairs=reverse), [1, 0, 2], []),
            (dict(pairs=pairs), [1, 2, 0], ["1", "2"]),
            (dict(pairs=swap, swap=[["向东", "向西"]]), [1, 0, 2], []),
            (dict(pairs=swap), [1, 0, 2], ["0", "1"]),
            (dict(pairs=swap, swap=[[0, 1]]), [1, 2, 0], ["1", "2"]),
        ]
        js = (G.page_js("swapGroups", "matchBad")
              + "const tests = JSON.parse(require('fs').readFileSync(0,'utf8'));"
              + "console.log(JSON.stringify(tests.map(([it,ans])=>matchBad(it,ans))));")
        raw = subprocess.check_output(["node", "-e", js], input=json.dumps(cases), text=True, timeout=10)
        self.assertEqual(json.loads(raw), [expected for _, _, expected in cases])
