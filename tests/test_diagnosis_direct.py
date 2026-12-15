"""复查 997908f 第 1 项：摸底直接作答优先于单元推断。
七上第 2 单元摸底答错「合并同类项」（它也在第 3 单元里），第 3 单元的摸底只考方程、全对：
合并同类项还是没学，第 2 单元停在 12/13，不能解锁「一道难题」；第 3 单元真的重测答对了才变 13/13、移出待学清单。
先交哪份结果都一样；同一份再交不改进度。原脚本 dist/检查/单人复查-997908f/scope.py、shared.py 只打印，这里写成断言。"""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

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

    def sheet_of(self, unit, qs, hour, right, sheet_node=None):
        spec = {"step": "diagnose", "diagnosisScope": {"kind": "units", "fromUnit": unit, "uptoUnit": unit},
                "items": [dict(type="truefalse", q=q, node=n, answer=True) for n, q in qs]}
        if sheet_node:
            spec["node"] = sheet_node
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
        return dict(schema="xg-trace/2", session=sid, step="diagnose", node=sheet_node, startedAt=stamp + "00.000Z",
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

    def test_whole_sheet_node_is_not_learning(self):
        # 复查 3181754：整卷也写了答错的那个 node，摸底记录不能当成真学过的证据把「默认已会」保护起来
        a = self.sheet_of(2, UNIT2, 7, (0, 1, 1), sheet_node=NODE)
        self.submit(a)
        item = self.progress()[NODE]
        self.assertEqual(item["state"], "none")
        self.assertFalse(item.get("evidence"))
        self.assertEqual(self.need_learn(), [NODE])
        self.assertEqual(self.lit_in_unit2(), (12, 13))


class OldTestBuild(DirectAnswersFirst):
    """1.7.1 测试版（3181754）写错的进度：升级后存任何一份记录时按现在的算法重算。"""
    OLD = "3181754a4ac0e9001f1834d37d89d7259d7792b3"

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="xg-oldbuild-")
        cls.addClassCleanup(tmp.cleanup)
        data = subprocess.check_output(["git", "archive", "--format=zip", cls.OLD, R.PKG], cwd=R.ROOT, timeout=40)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            z.extractall(tmp.name)
        cls.old = Path(tmp.name) / R.PKG / "scripts"

    test_later_unit_that_did_not_ask_keeps_the_wrong_answer = None
    test_retest_right_counts = None
    test_retest_wrong_later_counts = None
    test_whole_sheet_node_is_not_learning = None

    def test_wrong_progress_is_recalculated(self):
        self.scripts = self.old
        a = self.sheet_of(2, UNIT2, 7, (0, 1, 1), sheet_node=NODE)
        self.submit(a)
        self.assertEqual(self.progress()[NODE]["state"], "default")   # 测试版的错：摸底记录当成了学习证据
        self.scripts = R.NEW
        n = UNIT3[0][0]
        src = self.home / "p.json"
        src.write_text(json.dumps({"step": "practice", "node": n, "items": [
            {"type": "truefalse", "q": q, "answer": True, "node": n} for q in ["x + 5 = 7 是一元一次方程。", "2x = 6 是一元一次方程。", "x = 2 是 x + 5 = 7 的解。"]]},
            ensure_ascii=False), encoding="utf-8")
        sid = self.cli("practice.py", "build", str(src))["session"]
        t = dict(a, step="practice", session=sid, node=n, items=[dict(it, node=n) for it in a["items"]])
        t["summary"] = dict(t["summary"], firstTryCorrect=3, finalCorrect=3, byNode={n: dict(total=3, firstTry=3, final=3)})
        for it in t["items"]:
            it.update(firstTry=True, finalCorrect=True, attempts=[{"answer": "对", "correct": True, "t": 1000}])
        self.submit(t)   # 交一份别的知识点的普通练习
        self.assertEqual(self.progress()[NODE]["state"], "none")
        self.assertEqual(self.lit_in_unit2(), (12, 13))
        self.assertEqual(R.read(self.arc / "progress.json")["diagnosisByBook"][BOOK]["algorithmVersion"], 4)


if __name__ == "__main__":
    unittest.main()
