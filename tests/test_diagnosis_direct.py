"""复查 997908f 第 1 项：摸底直接作答优先于单元推断。
七上第 2 单元摸底答错「合并同类项」（它也在第 3 单元里），第 3 单元的摸底只考方程、全对：
合并同类项还是没学，第 2 单元停在 12/13，不能解锁「一道难题」；第 3 单元真的重测答对了才变 13/13、移出待学清单。
先交哪份结果都一样；同一份再交不改进度。原脚本 dist/检查/单人复查-997908f/scope.py、shared.py 只打印，这里写成断言。"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_archive_regression as R  # noqa: E402

BOOK = "math_7a_rjb"
NODE = BOOK + "_cpt39"   # 合并同类项：第 2、3 单元都有
UNIT2 = [(NODE, "2x 和 3x 合并后得到 5x。"), (BOOK + "_cpt38", "2x 和 3x 是同类项。"), (BOOK + "_cpt38", "2x 和 3y 不是同类项。")]
UNIT3 = [(BOOK + "_cpt41", "x + 5 = 7 是一元一次方程。"), (BOOK + "_cpt43", "x = 2 是 x + 5 = 7 的解。"),
         (BOOK + "_cpt43", "x = 4 是 x − 1 = 3 的解。")]
RETEST = [(NODE, "2x 和 4x 合并后得到 6x。")] + UNIT3[1:]


class DirectAnswersFirst(R.Case):
    scripts = R.NEW

    def init(self):
        self.cli("learner.py", "init", "--nickname", "小禾", "--birth", "2013-09", "--grade", "7", "--term", "上",
                 "--unit", "3", "--subject", "math")

    def sheet_of(self, unit, qs, hour, right):
        spec = {"step": "diagnose", "diagnosisScope": {"kind": "units", "fromUnit": unit, "uptoUnit": unit},
                "items": [dict(type="truefalse", q=q, node=n, answer=True) for n, q in qs]}
        src = self.home / "input.json"
        src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        sid = self.cli("practice.py", "build", str(src))["session"]
        items, by = [], {}
        for j, ((node, _), ok) in enumerate(zip(qs, right), 1):
            items.append(dict(qid=f"q{j}", node=node, type="truefalse", hints=0, timeMs=1000, firstTry=bool(ok),
                              finalCorrect=bool(ok), attempts=[{"answer": "对" if ok else "错", "correct": bool(ok), "t": 1000}]))
            s = by.setdefault(node, dict(total=0, firstTry=0, final=0))
            s["total"] += 1
            s["firstTry"] += ok
            s["final"] += ok
        stamp = f"2026-12-14T{hour:02}:00:"
        return dict(schema="xg-trace/2", session=sid, step="diagnose", node=None, startedAt=stamp + "00.000Z",
                    finishedAt=stamp + "03.000Z", items=items, archiveId=R.read(self.arc / "profile.json")["archiveId"],
                    summary=dict(total=3, firstTryCorrect=sum(right), finalCorrect=sum(right), byNode=by, hints=0,
                                 durationMs=3000))

    def submit(self, *traces):
        for t in traces:
            self.cli("practice.py", "result", R.code(t))

    def lit_in_unit2(self):
        pts = self.cli("kg.py", "scope", BOOK + "_ch2")["current"]
        return sum(1 for x in pts if x["lit"]), len(pts)

    def need_learn(self):
        return R.read(self.arc / "progress.json")["diagnosisByBook"][BOOK]["result"]["needLearn"]

    def test_later_unit_that_did_not_ask_keeps_the_wrong_answer(self):
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                if reverse:
                    self.setUp()
                a = self.sheet_of(2, UNIT2, 7, (0, 1, 1))
                b = self.sheet_of(3, UNIT3, 8, (1, 1, 1))
                self.submit(*([b, a] if reverse else [a, b]))
                self.assertEqual(self.progress()[NODE]["state"], "none")
                self.assertIn(NODE, self.need_learn())
                self.assertEqual(self.lit_in_unit2(), (12, 13))   # 不解锁「一道难题」
                before = R.read(self.arc / "progress.json")
                self.submit(a, b)
                self.assertEqual(R.read(self.arc / "progress.json"), before)   # 同一份再交不改进度

    def test_retest_right_counts(self):
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                if reverse:
                    self.setUp()
                a = self.sheet_of(2, UNIT2, 7, (0, 1, 1))
                b = self.sheet_of(3, RETEST, 8, (1, 1, 1))
                self.submit(*([b, a] if reverse else [a, b]))
                self.assertEqual(self.progress()[NODE]["state"], "default")
                self.assertNotIn(NODE, self.need_learn())
                self.assertEqual(self.lit_in_unit2(), (13, 13))

    def test_retest_wrong_later_counts(self):
        a = self.sheet_of(2, UNIT2, 7, (1, 1, 1))
        b = self.sheet_of(3, RETEST, 8, (0, 1, 1))
        self.submit(b, a)   # 晚做的那份先到
        self.assertEqual(self.progress()[NODE]["state"], "none")
        self.assertIn(NODE, self.need_learn())
        self.assertEqual(self.lit_in_unit2(), (12, 13))


if __name__ == "__main__":
    unittest.main()
