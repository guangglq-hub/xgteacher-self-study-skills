"""档案隔离与摸底校正的独立回归测试（复查方提供，原件 dist/检查/archive_regression_9f839de.py，断言没有改动）。
用真实的本地 MCP 服务、Git 历史里的 1.7.0（9001de2）和临时学习档案；随 python3 -m unittest discover -s tests 一起跑。
"""
import base64
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

PKG = "xgteacher-self-study-skills"
ROOT = next(p for p in [Path.cwd(), *Path(__file__).resolve().parents] if (p/PKG/"scripts/practice.py").is_file())
NEW = ROOT / PKG / "scripts"
OLD_COMMIT = "9001de211921f562c7ea30628c8586657d79e55b"
BOOK = "math_3a_rjb"
TIME, FRACTION, SETS = (BOOK + "_cpt" + str(n) for n in [4, 26, 31])


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def code(trace):
    raw = json.dumps(trace, ensure_ascii=False).encode()
    return "XGR0." + base64.urlsafe_b64encode(raw).decode().rstrip("=")


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="xg-boundary-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.arc = self.home / "学习档案"
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        XG_UPDATE_OFF="1", XG_HOME=str(self.home), XG_LOG_DIR=str(self.home/"logs"),
                        XG_MCP_CONFIG=str(self.home/"none.json"), PYTHONDONTWRITEBYTECODE="1",
                        PYTHONUTF8="1")
        (self.home/"Downloads").mkdir()
        self.init()

    def cli(self, file, *args, scripts=None, allow_refusal=False):
        if "--force" in args:
            self.assertEqual(self.arc.resolve(), self.home/"学习档案")
            self.assertTrue(self.home.name.startswith("xg-boundary-"))
        p = subprocess.run([sys.executable, "-B", str((scripts or self.scripts)/file), *args, "--home", str(self.home)],
                           cwd=self.home, env=self.env, text=True, encoding="utf-8",
                           capture_output=True, timeout=35)
        if allow_refusal and p.returncode != 0:
            self.assertEqual(json.loads(p.stdout).get("ok"), False, p.stdout[:300])
            return json.loads(p.stdout)
        self.assertEqual(p.returncode, 0, p.stderr[-400:] + p.stdout[:400])
        return json.loads(p.stdout)

    def init(self, force=False):
        self.cli("learner.py", "init", "--nickname", "模拟B" if force else "模拟A", "--birth", "2017-09",
                 "--grade", "3", "--term", "上", "--unit", "8", "--subject", "math",
                 *(["--force"] if force else []))

    def progress(self):
        return read(self.arc/"progress.json")["items"]

    def sheet(self, hour, right=(1, 1, 1), outside=False):
        first = (SETS, "甲乙两组各有3人，有1人同时在两组，合起来共有5人。") if outside else (TIME, "一分等于六十秒。")
        qs = [first, (FRACTION, "八分之三的分母是八。"), (FRACTION, "四分之一的分子是一。")]
        spec = {"step":"diagnose", "items":[dict(type="truefalse", q=q, node=n, answer=True) for n,q in qs]}
        src = self.home/"input.json"
        src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        sid = self.cli("practice.py", "build", str(src))["session"]
        items, summary = [], {}
        for j, ((node, _), ok) in enumerate(zip(qs, right), 1):
            a = {"answer": "对" if ok else "错", "correct": bool(ok), "t": 1000}
            items.append(dict(qid=f"q{j}", node=node, type="truefalse", attempts=[a], hints=0,
                              firstTry=bool(ok), finalCorrect=bool(ok), timeMs=1000))
            by = summary.setdefault(node, dict(total=0, firstTry=0, final=0))
            by["total"] += 1
            by["firstTry"] += ok
            by["final"] += ok
        stamp = f"2026-12-14T{hour:02}:00:"
        trace = dict(schema="xg-trace/2", session=sid, step="diagnose", node=None,
                     startedAt=stamp+"00.000Z", finishedAt=stamp+"03.000Z", items=items,
                     summary=dict(total=3, firstTryCorrect=sum(right), finalCorrect=sum(right),
                                  byNode=summary, hints=0, durationMs=3000))
        own = read(self.arc/"profile.json").get("archiveId")
        if own:
            trace["archiveId"] = own
        return trace


class Identity(Case):
    scripts = NEW

    def setUp(self):
        super().setUp()
        self.rpc = subprocess.Popen([sys.executable, "-B", str(NEW/"mcp_server.py")], cwd=self.home,
                                    env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.addCleanup(self.close_rpc)
        self.seq = 0
        self.rec = self.sheet(7)
        self.owner = self.rec["archiveId"]
        self.sid = self.rec["session"]
        self.call("xg_open_practice", session=self.sid)
        res = self.call("xg_page_data", kind="practice_page", session=self.sid, archive=self.owner)
        self.assertEqual(res["session"], self.sid)

    def close_rpc(self):
        self.rpc.stdin.close()
        try:
            self.rpc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.rpc.kill()
            self.rpc.wait()
        self.rpc.stdout.close()

    def call(self, name, *, allow_refusal=False, **kwargs):
        self.seq += 1
        args = dict(workspace=str(self.home), **kwargs)
        req = dict(jsonrpc="2.0", id=self.seq, method="tools/call", params=dict(name=name, arguments=args))
        self.rpc.stdin.write(json.dumps(req)+"\n")
        self.rpc.stdin.flush()
        resp = json.loads(self.rpc.stdout.readline())
        self.assertIn("result", resp)
        result = resp["result"]
        if result.get("isError"):
            if allow_refusal:
                return {"refused": True}
            self.fail(str(result)[:300])
        return result["structuredContent"]

    def assert_no_save(self, res):
        fresh = self.call("xg_desk_poll", archive=read(self.arc/"profile.json")["archiveId"])
        files = [str(p.relative_to(self.arc)) for folder in ("records","练习记录")
                 for p in (self.arc/folder).glob("*"+self.sid+"*")]
        self.assertEqual((files, self.sid in (fresh.get("results") or {}),
                          bool(res.get("saved") or (res.get("savedRecord") or {}).get("saved"))),
                         ([], False, False), "跨档案的作答不应留下文件、成绩或成功回执")

    def test_normal_submit_twice(self):
        for _ in range(2):
            r = self.call("xg_desk_poll", archive=self.owner, record=self.rec)
            self.assertTrue(r["savedRecord"].get("saved"))
        self.assertEqual(len(list((self.arc/"records").glob("*.json"))), 1)
        self.assertEqual(len(list((self.arc/"练习记录").glob("*.md"))), 1)

    def test_force_while_record_pending(self):
        self.init(force=True)
        self.assertNotEqual(self.owner, read(self.arc/"profile.json")["archiveId"])
        before = self.progress()
        r = self.call("xg_desk_poll", archive=self.owner, record=self.rec, allow_refusal=True)
        self.assert_no_save(r)
        self.assertEqual(self.progress(), before)

    def test_force_no_previous_pending_on_reopen(self):
        self.init(force=True)
        new_id = read(self.arc/"profile.json")["archiveId"]
        self.assertNotEqual(self.owner, new_id)
        self.assertIsNone(self.call("xg_desk_poll", archive=new_id).get("pending"))
        self.assertFalse(list((self.arc/"练习").glob("*"+self.sid+"*.spec.json")))

    def test_direct_save_wrong_owner_same_session(self):
        other = "a"*16 if self.owner != "a"*16 else "b"*16
        r = self.call("xg_save_practice", archive=other, record=dict(self.rec, archiveId=other), allow_refusal=True)
        self.assert_no_save(r)

    def test_foreign_paste_without_original_sheet(self):
        # 新目录没有同一张试卷。粘贴导入不经过 MCP，单独验证。
        self.arc.rename(self.home/"original-A")
        self.init()
        self.assertNotEqual(self.owner, read(self.arc/"profile.json")["archiveId"])
        self.assertFalse(list((self.arc/"练习").glob("*"+self.sid+"*.spec.json")))
        before = self.progress()
        r = self.cli("practice.py", "result", code(self.rec), allow_refusal=True)
        self.assert_no_save(r)
        self.assertEqual(self.progress(), before)

    def test_confirmed_learning_is_not_an_enrollment_guess(self):
        self.cli("learner.py", "set", FRACTION, "mastered", "--note", "练习通过")
        before = self.progress()[FRACTION]
        self.cli("learner.py", "add-subject", "--subject", "math", "--unit", "8")
        after = self.progress()[FRACTION]
        self.assertEqual(after["state"], "mastered")
        self.assertEqual(after.get("history"), before.get("history"))
        self.assertFalse(after.get("provisional"))


class Upgrade(Case):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="xg-legacy-")
        cls.addClassCleanup(tmp.cleanup)
        archive = subprocess.check_output(["git","archive","--format=zip",OLD_COMMIT,PKG],
                                          cwd=ROOT, timeout=40)
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            z.extractall(tmp.name)
        cls.scripts = Path(tmp.name)/PKG/"scripts"

    def collect(self, rec):
        name = "xg-diagnose-diagnose-" + rec["session"] + ".json"
        (self.home/"Downloads"/name).write_text(json.dumps(rec, ensure_ascii=False),encoding="utf-8")
        self.cli("practice.py", "collect", rec["session"])
        self.assertTrue((self.arc/"records"/name).is_file())

    def submit(self, rec):
        return self.cli("practice.py", "result", code(rec), scripts=NEW)

    def known(self):
        return sum(1 for k,v in self.progress().items()
                   if k.startswith(BOOK+"_") and v["state"]=="default" and not v.get("provisional"))

    def test_already_applied_late_submission(self):
        earlier = self.sheet(7, (0,1,1))
        latest = self.sheet(9)
        self.cli("practice.py","result",code(latest))
        before = self.progress()
        self.assertEqual(self.known(), 47)
        self.submit(earlier)
        self.assertEqual(self.progress(), before)

    def test_one_legacy_collect(self):
        middle = self.sheet(8, (0,1,1))
        latest = self.sheet(9)
        self.collect(latest)
        self.submit(middle)
        self.assertEqual(self.known(), 47)
        before = self.progress()
        self.submit(latest)
        self.assertEqual(self.progress(), before)

    def test_result_then_collect_same_book(self):
        early = self.sheet(7, (0,1,1))
        middle = self.sheet(8, (0,1,1))
        latest = self.sheet(9)
        self.assertEqual(len({r["session"] for r in [early,middle,latest]}), 3)
        self.cli("practice.py","result",code(early))
        self.assertEqual(self.known(), 45)
        self.collect(latest)
        self.submit(middle)
        first = self.known()
        before = self.progress()
        self.submit(latest)
        self.assertEqual((first, self.known()), (47,47), "全对记录应生效且不会重复修改")
        self.assertEqual(self.progress(), before)

    def test_outside_scope_mastered_history(self):
        earlier = self.sheet(8)
        latest = self.sheet(9, (0,1,1), outside=True)
        self.collect(latest)
        for node in (SETS,FRACTION):
            self.cli("learner.py", "set", node, "mastered", "--note", "练习通过", "--evidence", "case/proof.json")
        before = self.progress()
        self.submit(earlier)
        actual = self.progress()
        for node in (SETS,FRACTION):
            with self.subTest(node=node):
                for key in ("state","history","evidence"):
                    self.assertEqual(actual[node].get(key), before[node].get(key), key)


if __name__ == "__main__":
    unittest.main()

