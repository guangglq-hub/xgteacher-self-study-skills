"""练习记录第八轮复查：档案身份、重推后交卷、1.7.0 下载导入的摸底、拒收记录的做完时间。

以前的毛病：
- 学习台按文件夹路径存没存好的作答：A 的档案移走，同一个文件夹给 B 建档，B 的学习台还列着 A 的作答、能复制。
- 没做完时又推同一套，学习台接着用原页面，交卷后服务按第一次打开的时间判断，留下了那次新推送：重开学习台又弹一份空白的。
- 1.7.0 用下载文件导入的摸底只存了记录、没写进度；升级后补交更早的摸底被当成晚到的旧记录跳过，原记录再交也说「已存过」。
- 被拒收的记录重送又被拒，「做完时间」变成了重试时间。
运行：python3 -m unittest discover -s tests（在项目根目录）
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_skill import SCRIPTS, TEST_LOG_DIR, X, run  # noqa: E402
from test_record_delivery import HAS_NODE, USE_DESK, Base, long_trace  # noqa: E402
from test_record_recovery import NODES, diag_trace  # noqa: E402

sys.path.insert(0, SCRIPTS)
import practice as P  # noqa: E402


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

    def call(self, name, **args):
        self.n += 1
        self.p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.n, "method": "tools/call",
                                        "params": {"name": name, "arguments": args}}) + "\n").encode())
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())["result"]["structuredContent"]

    def test_archive_id_moves_with_the_archive_and_changes_with_a_new_child(self):
        first = self.call("xg_page_data", kind="map", workspace=self.home)["data"]["archive"]
        self.assertRegex(first, r"^[0-9a-f]{16}$")
        self.assertEqual(self.call("xg_page_data", kind="map", workspace=self.home)["data"]["archive"], first)
        self.assertEqual(self.call("xg_desk_poll", workspace=self.home)["archive"], first)
        # 同一个文件夹给另一个孩子重新建档：身份变了
        run("learner.py", "init", "--nickname", "小林", "--birth", "2016-03", "--grade", "4", "--term", "上",
            "--unit", "2", "--subject", "math", "--force", home=self.home)
        self.assertNotEqual(self.call("xg_page_data", kind="map", workspace=self.home)["data"]["archive"], first)

    def test_old_archive_gets_an_id_once(self):
        lr = X.Learner(self.home)
        prof = X.load_json(lr.profile_path)
        prof.pop("archiveId", None)                                          # 以前的版本建的档：没有身份
        X.save_json(lr.profile_path, prof)
        got = self.call("xg_page_data", kind="map", workspace=self.home)["data"]["archive"]
        self.assertEqual(X.load_json(lr.profile_path)["archiveId"], got)    # 补上以后写进 profile.json，跟着档案走
        self.assertEqual(self.call("xg_desk_poll", workspace=self.home)["archive"], got)

    def test_repush_taken_over_is_cleared_on_submit(self):
        """复查第 2 项：没做完时又推同一套，学习台接着用原页面（took）；交卷后待做清掉，重开不再弹。"""
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        s1 = self.call("xg_page_data", kind="practice_page", workspace=self.home, session=self.session)["session"]
        self.call("xg_open_practice", workspace=self.home, session=self.session)   # 第一题写了 7，老师又推了一次
        at = self.call("xg_desk_poll", workspace=self.home)["pending"]["at"]
        st = self.call("xg_desk_poll", workspace=self.home, took=[{"session": s1, "at": at}], record=long_trace(s1))
        self.assertTrue(st["savedRecord"]["saved"])
        self.assertIsNone(st["pending"])
        self.assertIsNone(self.call("xg_desk_poll", workspace=self.home)["pending"])   # 重开学习台：留在地图

    def test_took_alone_is_remembered_for_a_later_save(self):
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        s1 = self.call("xg_page_data", kind="practice_page", workspace=self.home, session=self.session)["session"]
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        at = self.call("xg_desk_poll", workspace=self.home)["pending"]["at"]
        self.call("xg_desk_poll", workspace=self.home, took=[{"session": s1, "at": at}])   # 接手时在线，交卷时走 AI 的存档
        self.call("xg_save_practice", workspace=self.home, record=long_trace(s1))
        self.assertIsNone(self.call("xg_desk_poll", workspace=self.home)["pending"])


class LegacyDiagnosis(Base):
    """1.7.0 用下载文件导入（collect）的摸底：只有 records/ 里的 JSON，没有存档步骤记录，进度里也没写摸底结果。"""
    base = "p202612151200d1a9"

    def setUp(self):
        super().setUp()
        self.lr = X.Learner(self.home)
        X.save_json(os.path.join(self.lr.dir, "练习", f"摸底-{self.base}.spec.json"),
                    {"session": self.base, "step": "diagnose", "node": None, "title": "摸底",
                     "items": [{"qid": f"q{k + 1}", "type": "truefalse", "q": f"第{k + 1}题", "answer": True, "node": n}
                               for k, n in enumerate(NODES * 2)]})
        self.imported = diag_trace(self.base, [True] * 4, "2026-12-15T12:20:00.000Z")
        X.save_json(P._record_path(self.lr, self.imported, self.base), self.imported)

    def save(self, tr):
        with contextlib.redirect_stdout(io.StringIO()):
            return P.save_trace(X.Learner(self.home), tr)

    def book_state(self):
        lr = X.Learner(self.home)
        items = {n: it for n, it in lr.progress["items"].items() if X.book_of(n) == "math_3a_rjb"}
        return lr.profile["subjects"]["math"].get("diagnosed"), items

    def test_late_earlier_diagnosis_applies_the_imported_one(self):
        self.assertFalse(self.book_state()[0])
        out = self.save(diag_trace(self.base, [True, True, False, False], "2026-12-15T12:00:00.000Z"))   # 先做的那次补交
        row = out["diagnosisApplied"][0]
        self.assertEqual(row.get("appliedFrom"), self.base)                     # 按导入的、做得更晚的那次补上
        diagnosed, items = self.book_state()
        self.assertTrue(diagnosed)
        self.assertFalse([n for n, it in items.items() if it.get("provisional")])
        self.assertTrue(all(items[n]["state"] != "none" for n in NODES))         # 先做的那次答错的不算数
        again = self.save(diag_trace(self.base, [True, True, False, False], "2026-12-15T12:00:00.000Z"))
        self.assertIn("repeat", again)

    def test_resubmitting_the_imported_diagnosis_applies_it(self):
        out = self.save(self.imported)
        self.assertNotIn("repeat", out)
        self.assertIn("markedKnown", out["diagnosisApplied"][0])
        diagnosed, items = self.book_state()
        self.assertTrue(diagnosed)
        self.assertFalse([n for n, it in items.items() if it.get("provisional")])
        self.assertIn("repeat", self.save(self.imported))                      # 写过以后再交：照旧只回第一次的结果

    def test_mastered_items_are_not_overwritten(self):
        lr = X.Learner(self.home)
        lr.progress["items"][NODES[0]] = {"state": "mastered", "date": "2026-12-01", "history": [{"state": "mastered", "note": "练习通过"}]}
        lr.save()
        self.save(diag_trace(self.base, [False] * 4, "2026-12-15T12:00:00.000Z"))
        self.assertEqual(self.book_state()[1][NODES[0]]["state"], "mastered")


@unittest.skipUnless(HAS_NODE, "要 node 18+")
class Desk(unittest.TestCase):
    """学习台：open(路径, 窗口, 档案身份)；服务回的 archive 由 reply 里的 arch 决定（模拟文件夹里现在是谁的档案）。"""

    def desk_js(self, body):
        src = open(USE_DESK, encoding="utf-8").read()
        src = src.replace('import { reactive } from "vue";', "const reactive = (o) => o;")
        src = src.replace('import { PAGE_VERSION } from "./bridge.js";', 'const PAGE_VERSION = "test";')
        src = src.replace("export function useDesk", "function useDesk")
        js = src + r"""
const calls = []; let reply = () => ({});
const saved = {}, closed = new Set(), now = {};   // now[路径] = 这个文件夹里现在的档案身份
global.document = { querySelectorAll: () => [] };
global.window = { addEventListener() {}, isSecureContext: true };
let copiedText = null;
Object.defineProperty(global, "navigator", { value: { clipboard: { writeText: (t) => { copiedText = t; return Promise.resolve(); } } } });
const store = { get: (k) => saved[k] || null, set: (k, v) => { saved[k] = v; } };
function open(ws, tag, arch) {
  if (arch !== undefined && now[ws] === undefined) now[ws] = arch;
  const H = { log() {}, store, callTool(name, args) {
    calls.push({ ws, tag, name, args: JSON.parse(JSON.stringify(args)) });
    if (closed.has(tag)) return new Promise(() => {});
    try {
      const r = reply(ws, name, args, tag) || {};
      if (name === "xg_desk_poll" && now[ws] !== undefined) r.archive = now[ws];
      return Promise.resolve({ structuredContent: r });
    } catch (e) { return Promise.reject(e); } } };
  const d = useDesk(H, { workspace: ws, subject: "math", archive: arch }, () => {});
  return { X: window.XGDesk, desk: d.desk, d };
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const T = (s, at) => ({ schema: "xg-trace/2", session: s, startedAt: at, items: [{ qid: "q1", answer: at }] });
const keys = (k) => Object.keys(JSON.parse(saved[k] || "{}")).sort();
const owns = { A: ["pA"], B: ["pB"] };
// 服务：只收、只认领这个文件夹里现在那个档案出过的练习
const serve = (ws, name, args) => {
  if (name !== "xg_desk_poll") return { html: "<p>题</p>", session: args.session };
  const mineHere = (s) => (owns[now[ws]] || []).includes(String(s).replace(/-\d+$/, ""));
  const r = { claimed: args.claim ? args.claim.filter(mineHere) : null, savedRecord: null };
  if (args.record) r.savedRecord = mineHere(args.record.session)
    ? { session: args.record.session, startedAt: args.record.startedAt, saved: "r/" + args.record.session }
    : { session: args.record.session, startedAt: args.record.startedAt, error: "不是这个学习档案里出过的练习", retry: false };
  return r;
};
(async () => {
""" + body + """
  process.exit(0);
})();
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_reused_folder_does_not_show_previous_childs_record(self):
        """复查第 1 项：A 离线交卷后关掉；A 的档案移到 /ws2，/ws 给 B 建档。B 看不到、复制不了、送不出 A 的作答；A 在新位置能补交。"""
        r = self.desk_js("""
  reply = (ws, name, args) => { if (args.record) throw new Error("断网"); return serve(ws, name, args); };
  const A = open("/ws", "a", "A");
  await sleep(30);
  A.X.keep(T("pA", "a1")); A.X.flush("pA@a1").catch(() => {});
  await sleep(300);
  closed.add("a");
  now["/ws"] = "B"; now["/ws2"] = "A";                                       // 换人
  reply = serve;
  const B = open("/ws", "b", "B");
  await sleep(1500);
  const inB = { records: B.desk.records.length, unsaved: B.desk.unsaved, copy: await B.d.copyOne("pA@a1"), copied: copiedText };
  closed.add("b");
  const A2 = open("/ws2", "a2", "A");                                        // 原档迁移
  await sleep(800);
  console.log(JSON.stringify({ inB, carriedFromB: calls.filter((c) => c.tag === "b" && c.args.record).length,
    carriedFromA2: calls.filter((c) => c.tag === "a2" && c.args.record).map((c) => c.args.record.session),
    leftA: keys("xg-desk-outbox:@A"), rejA: keys("xg-desk-rejected:@A") }));
""")
        self.assertEqual(r["inB"], {"records": 0, "unsaved": "", "copy": False, "copied": None})
        self.assertEqual(r["carriedFromB"], 0)
        self.assertEqual(r["carriedFromA2"][:1], ["pA"])
        self.assertEqual(r["leftA"], [])
        self.assertEqual(r["rejA"], [])

    def test_folder_keyed_records_from_test_build_are_checked_first(self):
        """1.7.1 测试版按文件夹存、标着已确认的记录：本版当成归属没确认的，先问服务；不是这个档案的退回旧队列，A 认领。"""
        r = self.desk_js("""
  saved["xg-desk-rejected:/ws"] = JSON.stringify({ "pA@a1": { trace: T("pA", "a1"), at: 1, error: "不是这个学习档案里出过的练习", ok: true } });
  now["/ws"] = "B"; now["/ws2"] = "A";
  let hold = true;
  reply = (ws, name, args) => { const r = serve(ws, name, args); if (hold) r.claimed = null; return r; };
  const B = open("/ws", "b", "B");
  await sleep(50);
  const before = { records: B.desk.records.length, copy: await B.d.copyOne("pA@a1") };
  hold = false;
  await sleep(2900);
  const after = { records: B.desk.records.length, copy: await B.d.copyOne("pA@a1"), legacy: keys("xg-desk-outbox"),
                  folder: keys("xg-desk-rejected:/ws"), rejB: keys("xg-desk-rejected:@B") };
  closed.add("b");
  open("/ws2", "a", "A");
  await sleep(900);
  console.log(JSON.stringify({ before, after, carried: calls.filter((c) => c.args.record).map((c) => c.tag + ":" + c.args.record.session) }));
""")
        self.assertEqual(r["before"], {"records": 0, "copy": False})
        self.assertEqual(r["after"], {"records": 0, "copy": False, "legacy": ["pA@a1"], "folder": [], "rejB": []})
        self.assertEqual(r["carried"], ["a:pA"])

    def test_archive_swapped_while_desk_is_open(self):
        r = self.desk_js("""
  let pend = { session: "pX", at: 1 };                                     // 开着的另一套练习
  saved["xg-desk-outbox:@A"] = JSON.stringify({ "pA@a1": { trace: T("pA", "a1"), at: 1, ok: true, aid: "A" } });   // 上次没存好的
  reply = (ws, name, args) => {
    const r = serve(ws, name, args);
    if (name === "xg_desk_poll") r.pending = pend;
    if (args.record) r.savedRecord = { session: args.record.session, startedAt: args.record.startedAt, error: "正在别处存", retry: true };
    return r;
  };
  const A = open("/ws", "a", "A");
  await sleep(400);
  const before = { records: A.desk.records.length, page: !!A.desk.html };
  pend = null;
  now["/ws"] = "B";                                                          // 开着的时候，文件夹里换成 B 的档案
  await sleep(2800);
  console.log(JSON.stringify({ before, records: A.desk.records.length, copy: await A.d.copyOne("pA@a1"), page: A.desk.html,
    keptForA: keys("xg-desk-outbox:@A") }));
""")
        self.assertEqual(r["before"], {"records": 1, "page": True})
        self.assertEqual(r["records"], 0)
        self.assertFalse(r["copy"])
        self.assertEqual(r["page"], "")                                     # 上一个孩子的练习页收起来
        self.assertEqual(r["keptForA"], ["pA@a1"])                          # A 的记录还在 A 名下

    def test_repush_is_reported_as_taken_over(self):
        r = self.desk_js("""
  let pend = { session: "pA", at: 1 };
  reply = (ws, name, args) => { const r = serve(ws, name, args); if (name === "xg_desk_poll") r.pending = pend; if (args.record) throw new Error("断网"); return r; };
  const A = open("/ws", "a", "A");
  await sleep(100);
  pend = { session: "pA", at: 2 };                                         // 没做完时又推了一次
  await sleep(5300);
  const tookPoll = calls.filter((c) => c.name === "xg_desk_poll" && c.args.took).map((c) => c.args.took)[0];
  A.X.keep(T("pA", "a1"));
  console.log(JSON.stringify({ tookPoll, pages: calls.filter((c) => c.args.kind === "practice_page").length,
    stored: JSON.parse(saved["xg-desk-outbox:@A"])["pA@a1"].took }));
""")
        self.assertEqual(r["tookPoll"], [{"session": "pA", "at": 2}])
        self.assertEqual(r["pages"], 1)
        self.assertEqual(r["stored"], 2)                                     # 刷新后补交也带着它接手的那次推送

    def test_rejected_again_keeps_the_done_time(self):
        r = self.desk_js("""
  now["/ws"] = "A";
  saved["xg-desk-rejected:@A"] = JSON.stringify({ "pB@b1": { trace: T("pB", "b1"), at: 5, error: "冲突", ok: true, aid: "A" } });
  reply = serve;
  const A = open("/ws", "a", "A");
  await sleep(50);
  A.d.saveOne("pB@b1");
  await sleep(600);
  const b = JSON.parse(saved["xg-desk-rejected:@A"])["pB@b1"];
  console.log(JSON.stringify({ at: b.at, retried: b.triedAt > 5, listed: A.desk.records.map((x) => x.at) }));
""")
        self.assertEqual(r["at"], 5)
        self.assertTrue(r["retried"])
        self.assertEqual(r["listed"], [5])


class MapRoom(unittest.TestCase):
    def test_map_leaves_room_for_floating_buttons(self):
        app = open(os.path.join(os.path.dirname(USE_DESK), "App.vue"), encoding="utf-8").read()
        self.assertIn('ref="actionsEl" class="desk-actions"', app)
        self.assertIn(':room="actionsRoom"', app)
        board = open(os.path.join(os.path.dirname(USE_DESK), "components", "MapBoard.vue"), encoding="utf-8").read()
        self.assertIn("size.value.h - titleH() - reserve.value + FOOT", board)
        self.assertIn(":style=\"reserve ? { bottom: reserve + 'px' } : null\"", board)


if __name__ == "__main__":
    unittest.main()
