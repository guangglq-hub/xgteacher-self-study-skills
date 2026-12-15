"""档案隔离与摸底合并（按复查方的技术方案改的那一轮）：独立回归测试 test_archive_regression.py 之外的部分。

- 重新建档：旧档案整个备份到 .xg-archives/，新档案是另一个目录；换目录中途断了，下次打开按磁盘上的档案身份收尾。
- 工作区锁：别的进程拿着锁时，存档、建档等着，等不到就明确报「忙」。
- 页面带着上一个档案的身份来：轮询回 archive_changed，取页、改错题都拒绝，什么都不写。
- 摸底合并：真学过的这次答错了列进 reviewSuggested（状态、星星不动），人工设的不改；每册采用哪一份摸底记在 diagnosisByBook。
- 学习台：收到 archive_changed 换成新档案，收起上一个档案的练习页；归属说不清的记录放回待认领，不列在这个孩子名下。
运行：python3 -m unittest discover -s tests（在项目根目录）
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_skill import SCRIPTS, TEST_LOG_DIR, X, run  # noqa: E402
from test_record_delivery import HAS_NODE, Base, long_trace  # noqa: E402
from test_record_recovery import NODES, diag_trace  # noqa: E402
from test_record_identity import Desk as _IdentityDesk  # noqa: E402

sys.path.insert(0, SCRIPTS)
import practice as P  # noqa: E402

BOOK = "math_3a_rjb"


def reinit(home):
    return run("learner.py", "init", "--nickname", "小林", "--birth", "2016-03", "--grade", "3", "--term", "上",
               "--unit", "8", "--subject", "math", "--force", home=home)[1]


class Server(Base):
    def setUp(self):
        super().setUp()
        self.p = subprocess.Popen([sys.executable, os.path.join(SCRIPTS, "mcp_server.py")], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env=dict(os.environ, XG_UPDATE_OFF="1", XG_LOG_DIR=TEST_LOG_DIR))
        self.n = 0

    def tearDown(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)
        self.p.stdout.close()
        self.p.stderr.close()
        super().tearDown()

    def raw(self, name, **args):
        self.n += 1
        self.p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.n, "method": "tools/call",
                                        "params": {"name": name, "arguments": args}}) + "\n").encode())
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())["result"]

    def test_page_of_previous_archive_writes_nothing(self):
        old = self.raw("xg_page_data", kind="map", workspace=self.home)["structuredContent"]["data"]["archive"]
        self.raw("xg_open_practice", workspace=self.home, session=self.session)
        reinit(self.home)
        lr = X.Learner(self.home)
        new = lr.profile["archiveId"]
        listing = lambda: sorted(os.path.relpath(os.path.join(d, f), lr.dir) for d, _, fs in os.walk(lr.dir) for f in fs)  # noqa: E731
        before = listing()
        st = self.raw("xg_desk_poll", workspace=self.home, archive=old, record=long_trace(self.session),
                      took=[{"session": self.session, "at": 1}])["structuredContent"]
        self.assertEqual(st["status"], "archive_changed")
        self.assertEqual(st["archive"], new)
        self.assertTrue(st["savedRecord"]["retry"])                       # 记录留在原来那个档案名下，换到那边再送
        self.assertIsNone(st["pending"])
        for name, args in (("xg_page_data", {"kind": "practice_page", "session": self.session}),
                           ("xg_save_practice", {"record": long_trace(self.session)}),
                           ("xg_mistake", {"action": "remove", "id": "m1"})):
            r = self.raw(name, workspace=self.home, archive=old, **args)
            self.assertTrue(r.get("isError"), (name, r))
            self.assertIn("学习档案已经换了", r["content"][0]["text"])
        self.assertEqual(listing(), before)                               # 新档案里一个文件都没多
        # 带着现在档案身份的照常工作
        st = self.raw("xg_desk_poll", workspace=self.home, archive=new)["structuredContent"]
        self.assertNotIn("status", st)
        self.assertEqual(st["archive"], new)

    def test_desk_record_without_sheet_here_is_left_unverified(self):
        recs = os.path.join(self.home, "学习档案", "records")
        before = sorted(os.listdir(recs)) if os.path.isdir(recs) else []
        for rec in (long_trace("p202612159999abcd"),                                  # 这个档案里没出过这套
                    dict(long_trace(self.session), archiveId="0123456789abcdef")):   # 带着别的档案身份
            st = self.raw("xg_desk_poll", workspace=self.home, record=rec)["structuredContent"]
            self.assertEqual(st["savedRecord"]["owner"], "unverified")
            self.assertFalse(st["savedRecord"]["retry"])
        self.assertEqual(sorted(os.listdir(recs)) if os.path.isdir(recs) else [], before)

    def test_practice_page_carries_its_archive(self):
        cur = X.Learner(self.home).profile["archiveId"]
        d = self.raw("xg_page_data", kind="practice_page", workspace=self.home, session=self.session)["structuredContent"]
        self.assertIn(f'"archiveId": "{cur}"', d["html"].replace('":"', '": "'))


class Rebuild(Base):
    def test_rebuild_backs_up_the_whole_archive(self):
        lr = X.Learner(self.home)
        old = lr.profile["archiveId"]
        out = reinit(self.home)
        self.assertTrue(out["backup"])
        bk = out["backup"]
        self.assertTrue(os.path.isdir(bk))
        self.assertEqual(X.load_json(os.path.join(bk, "profile.json"))["archiveId"], old)
        self.assertTrue(any(f.endswith(".spec.json") for f in os.listdir(os.path.join(bk, "练习"))))   # 旧档出的题跟着备份走
        new = X.Learner(self.home)
        self.assertNotEqual(new.profile["archiveId"], old)
        self.assertFalse(os.path.isdir(os.path.join(new.dir, "练习")) and
                         any(f.endswith(".spec.json") for f in os.listdir(os.path.join(new.dir, "练习"))))
        self.assertFalse(os.path.exists(os.path.join(self.home, X.SWITCH_FILE)))
        self.assertEqual(new.progress.get("diagnosisMigrationVersion"), 1)

    def test_interrupted_switch_puts_the_old_archive_back(self):
        """旧档已经挪进备份、新档还没放好时断了：下次任何脚本拿工作区锁时先把旧档放回原位。"""
        lr = X.Learner(self.home)
        old = lr.profile["archiveId"]
        backup = os.path.join(X.BACKUP_DIR, f"{old}-x", "学习档案")
        os.makedirs(os.path.dirname(os.path.join(self.home, backup)))
        os.rename(lr.dir, os.path.join(self.home, backup))
        X.save_json(os.path.join(self.home, X.SWITCH_FILE),
                    {"oldId": old, "newId": "ffffffffffffffff", "stage": os.path.join(X.STAGE_DIR, "x", "学习档案"), "backup": backup})
        st = run("learner.py", "status", home=self.home)[1]
        self.assertTrue(st["ok"])
        self.assertEqual(X.Learner(self.home).profile["archiveId"], old)
        self.assertFalse(os.path.exists(os.path.join(self.home, X.SWITCH_FILE)))

    def test_switch_that_finished_keeps_the_new_archive(self):
        lr = X.Learner(self.home)
        X.save_json(os.path.join(self.home, X.SWITCH_FILE),
                    {"oldId": "eeeeeeeeeeeeeeee", "newId": lr.profile["archiveId"], "stage": "s", "backup": "b"})
        run("learner.py", "status", home=self.home)
        self.assertEqual(X.Learner(self.home).profile["archiveId"], lr.profile["archiveId"])
        self.assertFalse(os.path.exists(os.path.join(self.home, X.SWITCH_FILE)))

    def test_busy_workspace_is_reported_not_overwritten(self):
        lock = os.path.join(X.workspace_root(self.home), X.WORKSPACE_LOCK)
        holder = subprocess.Popen([sys.executable, "-c", f"""
import sys, time
sys.path.insert(0, {SCRIPTS!r})
import xglib as X
with X.workspace_guard({self.home!r}):
    print("held", flush=True)
    time.sleep(3)
"""], stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(holder.stdout.readline().strip(), "held")
            self.assertTrue(os.path.exists(lock))
            t = time.time()
            with self.assertRaises(X.LockBusy):
                with X.workspace_guard(self.home, wait=0.4):
                    pass
            self.assertLess(time.time() - t, 2.5)
        finally:
            holder.wait(timeout=10)
            holder.stdout.close()
        with X.workspace_guard(self.home, wait=1):    # 放开以后马上能拿到
            pass


class Diagnosis(Base):
    def setUp(self):
        super().setUp()
        lr = X.Learner(self.home)
        self.base = "p202612151300d2b8"
        X.save_json(os.path.join(lr.dir, "练习", f"摸底-{self.base}.spec.json"),
                    {"session": self.base, "step": "diagnose", "node": None, "title": "摸底",
                     "items": [{"qid": f"q{k + 1}", "type": "truefalse", "q": f"第{k + 1}题", "answer": True, "node": n}
                               for k, n in enumerate(NODES * 2)]})

    def save(self, trace):
        with contextlib.redirect_stdout(io.StringIO()):
            return P.save_trace(X.Learner(self.home), trace)

    def test_learned_node_failed_is_suggested_for_review_and_manual_is_kept(self):
        mastered, manual = NODES
        run("learner.py", "set", mastered, "mastered", "--evidence", "records/x.json", home=self.home)
        run("learner.py", "set", manual, "none", "--note", "家长说这个没学过", home=self.home)
        before = X.Learner(self.home).progress["items"]
        out = self.save(diag_trace(self.base, [False, True, False, True], "2026-12-15T13:00:00.000Z"))
        row = out["diagnosisApplied"][0]
        self.assertEqual(row["book"], BOOK)
        self.assertEqual(row["reviewSuggested"], [mastered])
        self.assertNotIn(mastered, row["needLearn"])
        items = X.Learner(self.home).progress["items"]
        self.assertEqual(items[mastered], before[mastered])               # 状态、星星、历史、证据都没动
        self.assertEqual(items[manual], before[manual])                   # 答对了，人工设的「没学」也不改
        self.assertEqual(items[manual]["source"], "manual")
        got = X.Learner(self.home).progress["diagnosisByBook"][BOOK]
        self.assertEqual(got["session"], self.base)
        self.assertEqual(got["archiveId"], X.Learner(self.home).profile["archiveId"])
        self.assertTrue(got["fingerprint"])
        self.assertEqual(got["result"]["reviewSuggested"], [mastered])

    def test_redo_diagnosis_merges_into_the_same_archive(self):
        self.save(diag_trace(self.base, [False, False, False, False], "2026-12-15T13:00:00.000Z"))
        aid = X.Learner(self.home).profile["archiveId"]
        lr = X.Learner(self.home)
        X.save_json(os.path.join(lr.dir, "练习", f"摸底-{self.base}x.spec.json"),
                    dict(X.load_json(os.path.join(lr.dir, "练习", f"摸底-{self.base}.spec.json")), session=self.base + "x"))
        out = self.save(diag_trace(self.base + "x", [True] * 4, "2026-12-15T14:00:00.000Z"))
        self.assertEqual(out["diagnosisApplied"][0]["needLearn"], [])
        lr = X.Learner(self.home)
        self.assertEqual(lr.profile["archiveId"], aid)                    # 重新摸底不换档案
        self.assertEqual({lr.progress["items"][n]["state"] for n in NODES}, {"default"})
        self.assertEqual(lr.progress["diagnosisByBook"][BOOK]["session"], self.base + "x")
        again = self.save(diag_trace(self.base + "x", [True] * 4, "2026-12-15T14:00:00.000Z"))
        self.assertIn("repeat", again)
        self.assertEqual(X.Learner(self.home).progress["items"], lr.progress["items"])


@unittest.skipUnless(HAS_NODE, "要 node 18+")
class DeskSwitch(unittest.TestCase):
    desk_js = _IdentityDesk.desk_js

    def test_archive_changed_switches_and_drops_the_old_page(self):
        r = self.desk_js("""
  let pend = { session: "pX", at: 1 };
  saved["xg-desk-outbox:@A"] = JSON.stringify({ "pA@a1": { trace: T("pA", "a1"), at: 1, ok: true, aid: "A" } });
  reply = (ws, name, args) => {
    if (args.archive && args.archive !== now[ws]) {
      if (name !== "xg_desk_poll") throw new Error("学习档案已经换了");
      return { status: "archive_changed", archive: now[ws], pending: null, results: {},
               savedRecord: args.record ? { session: args.record.session, startedAt: args.record.startedAt, retry: true, error: "换了" } : null };
    }
    const r = serve(ws, name, args);
    if (name === "xg_desk_poll") { r.pending = pend; if (args.record) r.savedRecord = { session: args.record.session, startedAt: args.record.startedAt, error: "忙", retry: true }; }
    return r;
  };
  const A = open("/ws", "a", "A");
  await sleep(400);
  const before = { page: !!A.desk.html };
  pend = null;
  now["/ws"] = "B";
  await sleep(5600);                                                         // 下一轮轮询发现换了，再下一轮按 B 轮询
  const polls = calls.filter((c) => c.name === "xg_desk_poll");
  console.log(JSON.stringify({ before, page: A.desk.html, records: A.desk.records.length,
    lastArchive: polls[polls.length - 1].args.archive, keptForA: keys("xg-desk-outbox:@A"),
    sentForB: polls.filter((c) => c.args.archive === "B" && c.args.record).length }));
""")
        self.assertEqual(r["before"], {"page": True})
        self.assertEqual(r["page"], "")
        self.assertEqual(r["records"], 0)
        self.assertEqual(r["lastArchive"], "B")                         # 之后按新档案轮询
        self.assertEqual(r["keptForA"], ["pA@a1"])
        self.assertEqual(r["sentForB"], 0)                              # A 的作答不会带着 B 的身份送出去

    def test_unverified_owner_goes_back_to_the_claim_queue(self):
        r = self.desk_js("""
  reply = (ws, name, args) => {
    const r = serve(ws, name, args);
    if (args.record) r.savedRecord = { session: args.record.session, startedAt: args.record.startedAt, retry: false,
                                       owner: "unverified", error: "这个学习档案里没有出过这套练习" };
    return r;
  };
  const A = open("/ws", "a", "A");
  await sleep(30);
  A.X.keep(T("pA", "a1"));
  await sleep(3200);
  console.log(JSON.stringify({ outbox: keys("xg-desk-outbox:@A"), rejected: keys("xg-desk-rejected:@A"),
    legacy: keys("xg-desk-outbox"), records: A.desk.records.length }));
""")
        self.assertEqual(r["outbox"], [])
        self.assertEqual(r["rejected"], [])                             # 不列在这个孩子的拒收里
        self.assertEqual(r["legacy"], ["pA@a1"])                        # 留给它真正的档案认领
        self.assertEqual(r["records"], 0)

    def test_late_trace_of_another_archive_is_not_adopted(self):
        r = self.desk_js("""
  reply = serve;
  const A = open("/ws", "a", "A");
  await sleep(30);
  A.X.keep(Object.assign(T("pZ", "z1"), { archiveId: "Z" }));
  await sleep(100);
  console.log(JSON.stringify({ outbox: keys("xg-desk-outbox:@A"), legacy: keys("xg-desk-outbox") }));
""")
        self.assertEqual(r["outbox"], [])
        self.assertEqual(r["legacy"], ["pZ@z1"])


if __name__ == "__main__":
    unittest.main()
