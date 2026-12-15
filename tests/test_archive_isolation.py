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
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_skill import SCRIPTS, TEST_LOG_DIR, X, run  # noqa: E402
from test_record_delivery import HAS_NODE, USE_DESK, Base, long_trace  # noqa: E402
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
        import learner as L
        self.assertEqual(new.progress.get("diagnosisMigrationVersion"), L.DIAG_MIGRATION)   # 新建的档直接是现在的版本，不用校正

    def test_interrupted_switch_puts_the_old_archive_back(self):
        """旧档已经挪进备份、新档还没放好时断了：下次任何脚本拿工作区锁时先把旧档放回原位。"""
        lr = X.Learner(self.home)
        old = lr.profile["archiveId"]
        txn = "20261215123456-abcdef"
        backup = os.path.join(X.BACKUP_DIR, f"{old}-{txn}", "学习档案")
        os.makedirs(os.path.dirname(os.path.join(self.home, backup)))
        os.rename(lr.dir, os.path.join(self.home, backup))
        X.save_json(os.path.join(self.home, X.SWITCH_FILE),
                    {"v": 2, "txn": txn, "oldId": old, "newId": "ffffffffffffffff"})
        st = run("learner.py", "status", home=self.home)[1]
        self.assertTrue(st["ok"])
        self.assertEqual(X.Learner(self.home).profile["archiveId"], old)
        self.assertFalse(os.path.exists(os.path.join(self.home, X.SWITCH_FILE)))

    def test_windows_journal_never_deletes_outside_its_stage(self):
        """复查 5cb34dc 第 1 项：Windows 上写的第一版日志（反斜杠路径）拿到别的系统上恢复：只删 .xg-stage/<事务编号>，工作区里别的都在。"""
        lr = X.Learner(self.home)
        old, txn = lr.profile["archiveId"], "20261215123456-abcdef"
        stage = os.path.join(self.home, X.STAGE_DIR, txn, "学习档案")
        os.makedirs(stage)
        X.save_json(os.path.join(stage, "profile.json"), {"archiveId": "b" * 16})
        mine = os.path.join(self.home, "孩子自己的作文.txt")
        open(mine, "w", encoding="utf-8").write("别删我")
        X.save_json(os.path.join(self.home, X.SWITCH_FILE), {
            "oldId": old, "newId": "b" * 16, "stage": X.STAGE_DIR + "\\" + txn + "\\学习档案",
            "backup": X.BACKUP_DIR + "\\" + old + "-" + txn + "\\学习档案"})
        run("learner.py", "status", home=self.home)
        self.assertTrue(os.path.exists(mine))
        self.assertEqual(X.Learner(self.home).profile["archiveId"], old)
        self.assertFalse(os.path.exists(os.path.join(self.home, X.STAGE_DIR, txn)))   # 这次的暂存核对过，删了
        self.assertFalse(os.path.exists(os.path.join(self.home, X.SWITCH_FILE)))

    def test_unreadable_journal_keeps_everything(self):
        lr = X.Learner(self.home)
        old = lr.profile["archiveId"]
        os.makedirs(os.path.join(self.home, X.STAGE_DIR, "其他"))
        mine = os.path.join(self.home, "孩子自己的作文.txt")
        open(mine, "w", encoding="utf-8").write("别删我")
        for stage in (".", "..", "C:\\", X.STAGE_DIR, X.STAGE_DIR + "/其他/学习档案"):
            X.save_json(os.path.join(self.home, X.SWITCH_FILE), {"oldId": old, "newId": "b" * 16, "stage": stage, "backup": "x"})
            with mock.patch("shutil.rmtree", side_effect=AssertionError("不该删任何目录")):
                X.recover_switch(self.home)        # 原位置还是旧档：删日志，暂存认不出就不删
            self.assertFalse(os.path.exists(os.path.join(self.home, X.SWITCH_FILE)))
        self.assertTrue(os.path.exists(mine))
        self.assertTrue(os.path.isdir(os.path.join(self.home, X.STAGE_DIR, "其他")))
        # 原位置的档案对不上、日志也认不出：什么都不动，报忙
        os.rename(lr.dir, os.path.join(self.home, "别处"))
        X.save_json(os.path.join(self.home, X.SWITCH_FILE), {"oldId": old, "newId": "b" * 16, "stage": "..", "backup": ".."})
        with self.assertRaises(X.LockBusy):
            X.recover_switch(self.home)
        self.assertTrue(os.path.isdir(os.path.join(self.home, "别处")))

    def test_two_first_inits_do_not_overwrite_each_other(self):
        """复查 5cb34dc：工作区文件夹还不存在时两个第一次建档同时跑，以前都拿不到锁、都成功、后写的覆盖先写的。"""
        home = os.path.join(self.home, "新文件夹", "还没建")
        args = lambda name: [sys.executable, os.path.join(SCRIPTS, "learner.py"), "init", "--nickname", name, "--birth", "2017-09",  # noqa: E731
                             "--grade", "3", "--term", "上", "--unit", "8", "--subject", "math", "--home", home]
        env = dict(os.environ, XG_UPDATE_OFF="1", XG_LOG_DIR=TEST_LOG_DIR)
        ps = [subprocess.Popen(args(n), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env)
              for n in ("甲", "乙")]
        outs = [p.communicate(timeout=60) for p in ps]
        codes = sorted(p.returncode for p in ps)
        self.assertEqual(codes[0], 0, outs)
        self.assertNotEqual(codes[1], 0, outs)                             # 后到的看到已经有档案，拒绝
        won = "甲" if ps[0].returncode == 0 else "乙"
        self.assertEqual(X.Learner(home).profile["nickname"], won)
        self.assertTrue(os.path.exists(os.path.join(home, X.WORKSPACE_LOCK)))

    def test_lock_that_cannot_be_opened_refuses_to_write(self):
        home = os.path.join(self.home, "锁打不开")
        os.makedirs(os.path.join(home, X.WORKSPACE_LOCK))                  # 锁文件的位置被一个文件夹占了：打不开
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "learner.py"), "init", "--nickname", "甲", "--birth", "2017-09",
                            "--grade", "3", "--term", "上", "--unit", "8", "--subject", "math", "--home", home],
                           capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, XG_UPDATE_OFF="1", XG_LOG_DIR=TEST_LOG_DIR))
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse(json.loads(p.stdout)["ok"])
        self.assertFalse(os.path.exists(os.path.join(home, "学习档案")))     # 拿不到锁就什么都没写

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

    def test_scope_is_fixed_when_the_sheet_is_built(self):
        """复查 5cb34dc 第 5 项：适用范围在出题时定（每册一份），只测某个单元写 diagnosisScope；格式不对不出题。"""
        def build(**extra):
            spec = dict({"step": "diagnose", "items": [{"type": "truefalse", "q": f"第{k}题", "answer": True, "node": n}
                                                       for k, n in enumerate(NODES * 2)]}, **extra)
            path = os.path.join(self.home, "scope.json")
            X.save_json(path, spec)
            return subprocess.run([sys.executable, os.path.join(SCRIPTS, "practice.py"), "build", path, "--home", self.home],
                                  capture_output=True, text=True, encoding="utf-8",
                                  env=dict(os.environ, XG_UPDATE_OFF="1", XG_LOG_DIR=TEST_LOG_DIR))
        def scopes(out):
            sid = json.loads(out.stdout)["session"]
            return P.find_spec(X.Learner(self.home), sid)["diagnosisScopes"]
        self.assertEqual(scopes(build())[BOOK], {"kind": "units", "fromUnit": 1, "uptoUnit": 8})   # 建档学到第 8 单元
        self.assertEqual(scopes(build(diagnosisScope={"kind": "units", "fromUnit": 8, "uptoUnit": 8}))[BOOK],
                         {"kind": "units", "fromUnit": 8, "uptoUnit": 8, "given": True})
        bad = build(diagnosisScope={"fromUnit": 9, "uptoUnit": 3})
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("diagnosisScope", bad.stdout)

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



@unittest.skipUnless(HAS_NODE, "要 node 18+")
class DeskLateReplies(unittest.TestCase):
    """复查 5cb34dc 第 4 项：先发后到的回音（换档前的地图、上一套练习页）不盖住现在的；带着别的档案身份的作答不认领、不复制。"""

    def run_js(self, body):
        src = open(USE_DESK, encoding="utf-8").read()
        src = src.replace('import { reactive } from "vue";', "const reactive = (o) => o;")
        src = src.replace('import { PAGE_VERSION } from "./bridge.js";', 'const PAGE_VERSION = "test";')
        src = src.replace("export function useDesk", "function useDesk")
        js = src + r"""
global.document = { querySelectorAll: () => [] };
global.window = { addEventListener() {}, isSecureContext: true };
Object.defineProperty(global, "navigator", { value: { clipboard: { writeText: () => Promise.resolve() } } });
const saved = {}, calls = [];
const store = { get: (k) => saved[k] || null, set: (k, v) => { saved[k] = v; } };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let reply = () => ({});
const H = { log() {}, store, callTool(name, args) {
  calls.push({ name, args: JSON.parse(JSON.stringify(args)) });
  try { return Promise.resolve(reply(name, args)).then((r) => ({ structuredContent: r || {} })); } catch (e) { return Promise.reject(e); } } };
(async () => {
""" + body + """
  process.exit(0);
})();
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_map_requested_before_the_switch_is_dropped(self):
        r = self.run_js("""
  let now = "A";
  const maps = [], a = { workspace: "/ws", subject: "physics", archive: "A" };
  reply = (name, args) => {
    if (name === "xg_desk_poll") return { archive: now, pending: null, results: {}, progressVersion: 1 };
    if (args.kind === "map") {
      const d = { archive: args.archive, subject: args.subject || "math" };
      return args.archive === "A" ? sleep(4000).then(() => ({ data: d })) : { data: d };   // A 的物理地图回得很慢
    }
    return {};
  };
  const d = useDesk(H, a, (x) => maps.push(x.archive + ":" + x.subject));
  await sleep(50);
  d.refreshMap();                                                            // A 的刷新发出去了，还没回
  now = "B";
  await sleep(5200);                                                         // 轮询发现换成 B；A 的慢回音这时才到
  const mapCalls = calls.filter((c) => c.args.kind === "map").map((c) => (c.args.archive || "") + ":" + (c.args.subject || ""));
  console.log(JSON.stringify({ maps, subject: a.subject, mapCalls }));
""")
        self.assertEqual(r["maps"], ["B:math"])                              # 只显示 B 的地图
        self.assertEqual(r["subject"], "math")                              # 不再向 B 要上一个孩子的物理
        self.assertIn("B:", r["mapCalls"])

    def test_older_practice_page_does_not_cover_the_newer_one(self):
        r = self.run_js("""
  let pend = { session: "p1", at: 1 };
  reply = (name, args) => {
    if (name === "xg_desk_poll") return { archive: "A", pending: pend, results: {} };
    if (args.kind === "practice_page") {
      const page = { html: "<p>" + args.session + "</p>", session: args.session };
      return args.session === "p1" ? sleep(4000).then(() => page) : page;   // 第一套回得慢
    }
    return {};
  };
  const d = useDesk(H, { workspace: "/ws", subject: "math", archive: "A" }, () => {});
  await sleep(100);
  pend = { session: "p2", at: 2 };                                          // 第一套还没回来，又推了另一套
  await sleep(5000);
  console.log(JSON.stringify({ html: d.desk.html }));
""")
        self.assertEqual(r["html"], "<p>p2</p>")

    def test_legacy_record_of_another_archive_is_not_claimed(self):
        r = self.run_js("""
  const T = (s, at, aid) => ({ schema: "xg-trace/2", session: s, startedAt: at, archiveId: aid, items: [{ qid: "q1", answer: at }] });
  saved["xg-desk-outbox"] = JSON.stringify({ "pA@a1": { trace: T("pA", "a1", "A"), at: 1 } });            // 旧队列里 A 的作答
  saved["xg-desk-outbox:@B"] = JSON.stringify({ "pA@a2": { trace: T("pA", "a2", "A"), at: 2, ok: true, aid: "B" } });   // 错标成 B 的
  reply = (name, args) => name === "xg_desk_poll" ? { archive: "B", claimed: args.claim || [], results: {} } : {};   // 服务说 B 也有 pA
  const d = useDesk(H, { workspace: "/ws", subject: "math", archive: "B" }, () => {});
  await sleep(3000);
  const claims = calls.filter((c) => c.args.claim).map((c) => c.args.claim);
  const sent = calls.filter((c) => c.args.record).length;
  console.log(JSON.stringify({ claims, sent, copy: await d.copyOne("pA@a2"), records: d.desk.records.length,
    mine: Object.keys(JSON.parse(saved["xg-desk-outbox:@B"] || "{}")), legacy: Object.keys(JSON.parse(saved["xg-desk-outbox"] || "{}")).sort() }));
""")
        self.assertEqual(r["claims"], [])                                    # 带着 A 身份的不用问 B
        self.assertEqual(r["sent"], 0)
        self.assertFalse(r["copy"])
        self.assertEqual(r["records"], 0)
        self.assertEqual(r["mine"], [])
        self.assertEqual(r["legacy"], ["pA@a1", "pA@a2"])                   # 都退回旧队列，留给 A


if __name__ == "__main__":
    unittest.main()
