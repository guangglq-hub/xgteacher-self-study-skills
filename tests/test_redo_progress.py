"""一份档案的消错、直接重测、升级和地图计数。旧版用正式发布的 1.7.1。"""
import json
from pathlib import Path
import unittest

from test_diagnosis_direct import CHALLENGE, NODE, R, RETEST, UNIT2, DiagnosisCase, LegacyCase


class RedoSteps:
    def questions(self, ids, **kw):
        texts = ("3x² 和 6x² 合并后是 9x²。", "−4a² 和 6a² 合并后是 2a²。",
                 "3xy 和 5yx 合并后是 8xy。", "−4ab 和 6ba 合并后是 2ab。")
        items = [dict(node=NODE, q=q, mistake=mid, type="truefalse", answer=True) for mid, q in zip(ids, texts)]
        src = self.home / "redo.json"
        src.write_text(json.dumps(dict(step="redo", node=NODE, items=items), ensure_ascii=False), encoding="utf-8")
        return self.cli("practice.py", "build", str(src), **kw)

    def new_mistakes(self):
        self.submit(self.sheet_of(2, UNIT2, 7, (0, 1, 1)))
        failed = self.make_sheet("skip", CHALLENGE, 8, (1, 1, 1, 0, 0), NODE)
        return self.cli("practice.py", "result", R.code(failed))["mistakes"]["added"]

    def clear_all(self, ids):
        out = self.questions([mid for mid in ids for _ in range(2)])
        t = dict(schema="xg-trace/2", session=out["session"], step="redo", node=NODE,
                 archiveId=R.read(self.arc / "profile.json")["archiveId"],
                 startedAt="2026-12-14T09:00:00Z", finishedAt="2026-12-14T09:00:04Z",
                 items=[dict(qid=f"q{i + 1}", node=NODE, type="truefalse", firstTry=True, finalCorrect=True,
                             attempts=[{"answer": "对", "correct": True, "t": 1000}]) for i in range(out["items"])])
        result = self.cli("practice.py", "result", R.code(t))
        self.assertEqual([(m["right"], m["status"]) for m in result["mistakes"]["redo"]], [(2, "ready")] * len(ids))
        for mid in ids:
            self.cli("mistakes.py", "clear", "--id", mid)
        self.assertEqual(self.lit_in_unit2(), (12, 13))  # 仅消错不解锁
        return t


class RedoProgress(RedoSteps, DiagnosisCase):
    def test_one_mistake_and_two_variants_then_direct_retest(self):
        a, b = self.new_mistakes()
        for ids in ([a, b], [a, a, a, b], [a, {}]):
            self.assertFalse(self.questions(ids, allow_refusal=True)["ok"])
        self.clear_all([a])
        self.assertFalse(self.progress()[NODE].get("evidence"))
        self.submit(self.sheet_of(3, RETEST, 10, (1, 1, 1)))
        self.assertEqual(self.lit_in_unit2(), (13, 13))
        self.assertNotIn(NODE, self.need_learn())


class RedoUpgrade(RedoSteps, LegacyCase):
    OLD = "1b64db6f9d0a1895aa9e88689c2de9ac239dcb86"

    def setUp(self):
        self.scripts = self.old
        super().setUp()

    def test_upgrade_recomputes_retest_but_keeps_learning_and_manual_marks(self):
        redo = self.clear_all(self.new_mistakes())
        self.submit(self.sheet_of(3, RETEST, 10, (1, 1, 1)))
        self.assertEqual(self.lit_in_unit2(), (12, 13))
        learned, manual = UNIT2[1][0], RETEST[1][0]
        for _ in range(2):
            self.cli("learner.py", "set", learned, "mastered", "--evidence", "records/notes.json")
        self.cli("learner.py", "set", manual, "none", "--note", "家长确认")
        before = self.progress()
        self.assertEqual(before[learned]["evidence"], ["records/notes.json"] * 2)
        self.scripts = R.NEW
        self.submit(redo)
        self.assertEqual(self.lit_in_unit2(), (13, 13))
        self.assertEqual(self.progress()[manual], before[manual])
        self.assertEqual(self.progress()[learned], dict(before[learned], evidence=["records/notes.json"]))
        self.assertEqual(self.cli("mistakes.py", "list", "--subject", "math")["subjects"]["math"]["counts"]["cleared"], 2)
        self.assertTrue(list((self.arc / ".xg-saves").glob("progress-校正前-*.json")))
        after = R.read(self.arc / "progress.json")
        self.submit(redo)
        self.assertEqual(R.read(self.arc / "progress.json"), after)


class MapCounts(DiagnosisCase):
    def test_evidence_is_unique(self):
        self.cli("learner.py", "set", NODE, "explained")
        trace = self.make_sheet("practice", CHALLENGE, 9, (1, 1, 1, 1, 1), NODE)
        saved = self.cli("practice.py", "result", R.code(trace))["saved"]
        link = "records/" + Path(saved).name
        self.cli("learner.py", "set", NODE, "practiced", "--evidence", link)
        self.assertEqual(self.progress()[NODE]["evidence"], [link])

    def status(self):
        status = self.cli("learner.py", "status")
        raw = (self.arc / "闯关地图-数学.html").read_text(encoding="utf-8").split("window.XG = ", 1)[1]
        tab = json.JSONDecoder().raw_decode(raw)[0]["subjects"][0]
        self.assertEqual(status["profile"]["subjects"]["math"]["bookProgress"], [tab["lit"], tab["total"]])
        return tab["lit"], tab["total"], status.get("previewOffer")

    def test_shared_node_counts_once(self):
        lit, total, _ = self.status()
        self.submit(self.sheet_of(2, UNIT2, 7, (0, 1, 1)))
        self.assertEqual(self.status()[:2], (lit - 1, total))

    def test_preview_uses_visible_count(self):
        for grade, unit, expected, offer in ((2, 7, (54, 68), False), (8, 4, (84, 103), True)):
            with self.subTest(grade=grade):
                self.cli("learner.py", "init", "--force", "--nickname", "小禾", "--birth", "2015-01",
                         "--grade", str(grade), "--term", "上", "--unit", str(unit), "--subject", "math")
                self.cli("learner.py", "apply-diagnosis", "--book", f"math_{grade}a_rjb", "--unit", str(unit))
                lit, total, got = self.status()
                self.assertEqual((lit, total), expected)
                self.assertEqual(bool(got), offer)
                if got:
                    self.assertEqual((got["lit"], got["total"]), expected)


if __name__ == "__main__":
    unittest.main()
