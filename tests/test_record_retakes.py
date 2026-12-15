"""练习记录第五轮复查：同一套练习做两遍、断网刷新后重做、两套练习同时存档。

以前的毛病：
- 下载文件导入（practice.py collect）直接复制文件，绕过存档的冲突判断：同一编号重做一遍导进来，review 的成绩是第二遍、
  讲评 MD 还是第一遍，两个成绩互相矛盾；先导入摸底、再自动交同一份，摸底进度没写进档案。
- 学习台按练习编号认存档确认：断网刷新后又弹出同一套空白题，第二遍沿用第一遍的「存好了」，孩子看到「收到了」，存档却拒收了第二遍。
- 两套练习同时存档：错题本、进度、学习台状态是共享文件，各自读了旧的再写回去，一套的错题和证据被盖掉；临时文件同名，还会写失败。
现在：所有交卷方式都走 save_trace；同一编号、开始时间不同的是重做的一遍，另起编号 <原编号>-2…，两遍各自有记录、MD、成绩；
学习台按「编号@开始时间」认一份作答；共享文件在档案锁里重读再改，临时文件各用各的。
运行：python3 -m unittest discover -s tests（在项目根目录）
"""
import contextlib
import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_skill import SCRIPTS, TEST_LOG_DIR, X, run  # noqa: E402
from test_record_delivery import HAS_NODE, PRACTICE_HTML, USE_DESK, Base, long_trace, result_stdin  # noqa: E402

sys.path.insert(0, SCRIPTS)
import mistakes as M  # noqa: E402
import practice as P  # noqa: E402


def second_try(tr, started="2026-12-14T09:00:00.000Z"):
    """同一套重做一遍、错两问：q1a 两次都错，q2 错。一次就对 1/4，最后答对 2/4。"""
    t = json.loads(json.dumps(tr))
    t["startedAt"], t["finishedAt"] = started, started.replace("09:00", "09:30")
    for it in t["items"]:
        if it["qid"] == "q1a":
            it.update(firstTry=False, finalCorrect=False, attempts=[{"t": 900, "answer": "12", "correct": False},
                                                                    {"t": 1900, "answer": "11", "correct": False}])
        if it["qid"] == "q2":
            it.update(firstTry=False, finalCorrect=False, attempts=[{"t": 900, "answer": "9", "correct": False}])
    sm = t["summary"]
    sm.update(firstTryCorrect=1, finalCorrect=2, byNode={t["node"]: {"total": 4, "firstTry": 1, "final": 2}})
    return t


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def md_score(path):
    m = re.search(r"最后答对 (\d+)/(\d+)", read(path))
    return int(m.group(1)), int(m.group(2))


class Retakes(Base):
    def save(self, tr):
        with contextlib.redirect_stdout(io.StringIO()):
            return P.save_trace(X.Learner(self.home), tr)

    def downloaded(self, tr, name=None):
        d = tempfile.mkdtemp(prefix="xg-dl-", dir=self.home)
        path = os.path.join(d, name or f"xg-7a_rjb_ch3-review-{self.session}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(tr, f, ensure_ascii=False)
        return d

    def test_imported_second_try_gets_its_own_number_and_never_contradicts(self):
        """复查第 1 项：同一编号做两遍，第二遍从下载文件导入。review 的成绩和同一次给的讲评 MD 必须是同一遍。"""
        first = self.save(long_trace(self.session))                          # 学习台正常交：4/4
        tr2 = second_try(long_trace(self.session))
        out = run("practice.py", "collect", self.session, "--dir", self.downloaded(tr2), home=self.home)[1]
        s2 = f"{self.session}-2"
        self.assertEqual(out["session"], s2)                                 # 重做的一遍另起编号
        self.assertEqual(out["attemptOf"], self.session)
        self.assertEqual(out["evaluation"]["finalRate"], 0.5)
        self.assertEqual(md_score(out["markdown"]), (2, 4))
        self.assertIn(f"之前已经交过 1 份（练习编号 {self.session}", read(out["markdown"]))
        self.assertEqual(X.read_json(first["saved"]), long_trace(self.session))   # 第一遍原样
        self.assertEqual(md_score(first["markdown"]), (4, 4))
        # 两遍各自 review：成绩和讲评 MD 对得上
        for s, want in ((self.session, (4, 4)), (s2, (2, 4))):
            r = run("practice.py", "review", s, home=self.home)[1]
            ev = r["evaluation"]
            self.assertEqual(md_score(r["markdown"]), want, s)
            self.assertEqual(round(want[0] / want[1], 2), ev["finalRate"], s)
            self.assertEqual(X.read_json(r["saved"])["summary"]["finalCorrect"], want[0])
        r = run("practice.py", "review", self.session, home=self.home)[1]
        self.assertEqual([o["session"] for o in r["otherAttempts"]], [s2])    # 读第一遍时告诉 AI 后来还有第 2 遍
        self.assertIn("最后答对 2/4", r["otherAttempts"][0]["result"])
        self.assertIn(s2, r["attemptNote"])
        # 第二遍的错题按第二遍的编号收进错题本，第一遍的错题还在
        froms = {(it["from"]["session"], it["from"]["qid"]) for it in M.load(X.Learner(self.home), "math")["items"]}
        self.assertIn((self.session, "q1b"), froms)
        self.assertTrue({(s2, "q1a"), (s2, "q2")} <= froms)
        # 同一个文件再导入一次：返回第一次导入的结果，不会再多出第 3 遍
        again = run("practice.py", "collect", self.session, "--dir", self.downloaded(tr2), home=self.home)[1]
        self.assertEqual(again["session"], s2)
        self.assertIn("repeat", again)
        self.assertEqual(again["mistakes"], out["mistakes"])
        self.assertFalse(P.save_state(X.Learner(self.home), f"{self.session}-3"))
        # 开始时间一样、内容不一样：同一遍被改坏了，不当成重做——报冲突，不覆盖，另存一份
        bad = second_try(long_trace(self.session), started=long_trace(self.session)["startedAt"])
        code, err = run("practice.py", "collect", self.session, "--dir", self.downloaded(bad), home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        self.assertIn("没有覆盖原记录", err["error"])
        self.assertEqual(X.read_json(first["saved"]), long_trace(self.session))
        self.assertTrue(glob.glob(os.path.join(self.home, "学习档案", ".xg-saves", "冲突", f"{self.session}-*.json")))

    def test_imported_diagnosis_is_applied_and_auto_save_of_the_same_record_repeats(self):
        """先手动导入摸底，再自动交同一份：导入那次就把摸底写进档案，自动交的那次回第一次的结果。"""
        lr = X.Learner(self.home)
        session = "p202612150900cafe"
        nodes = ["math_3a_rjb_cpt26", "math_3a_rjb_cpt4"]
        X.save_json(os.path.join(lr.dir, "练习", f"摸底-{session}.spec.json"),
                    {"session": session, "step": "diagnose", "node": None, "title": "摸底",
                     "items": [{"qid": f"q{k + 1}", "type": "truefalse", "q": f"第{k + 1}题", "answer": True, "node": n}
                               for k, n in enumerate(nodes * 2)]})
        res = [(n, k < 2) for k, n in enumerate(nodes * 2)]
        tr = {"schema": "xg-trace/2", "session": session, "node": None, "step": "diagnose", "startedAt": "2026-12-15T01:00:00Z",
              "items": [{"qid": f"q{k + 1}", "type": "truefalse", "node": n, "attempts": [{"t": 900, "answer": "对", "correct": f}],
                         "hints": 0, "timeMs": 900, "firstTry": f, "finalCorrect": f} for k, (n, f) in enumerate(res)],
              "summary": {"total": 4, "firstTryCorrect": 2, "finalCorrect": 2, "hints": 0, "durationMs": 4000,
                          "byNode": {n: {"total": 2, "firstTry": 1, "final": 1} for n in nodes}}}
        out = run("practice.py", "collect", session, "--dir", self.downloaded(tr, f"xg-diagnose-diagnose-{session}.json"), home=self.home)[1]
        self.assertTrue(out.get("diagnosisApplied"), out)
        self.assertTrue(os.path.exists(out["markdown"]))
        auto = self.save(tr)
        self.assertIn("repeat", auto)
        self.assertEqual(auto["diagnosisApplied"], out["diagnosisApplied"])
        self.assertEqual(P.save_state(X.Learner(self.home), session)["steps"], list(P.SAVE_STEPS))

    def test_records_that_do_not_add_up_are_refused(self):
        """统计缺项、分知识点统计和逐题对不上、阶段或知识点不是这套练习的：不存（摸底结论会偏高）。"""
        tr = long_trace(self.session)
        tr["summary"]["byNode"] = {self.node: {"total": 4, "firstTry": 4, "final": 4}}
        code, err = result_stdin(self.home, tr)
        self.assertIn("分知识点的统计对不上逐题", err["error"])
        tr = dict(long_trace(self.session), node="math_7a_rjb_ch2")
        tr["summary"] = dict(tr["summary"], byNode={"math_7a_rjb_ch2": tr["summary"]["byNode"][self.node]})
        for it in tr["items"]:
            it["node"] = "math_7a_rjb_ch2"
        code, err = result_stdin(self.home, tr)
        self.assertIn("知识点 / 单元对不上", err["error"])
        self.assertFalse(self.records())

    def test_markdown_counts_tries_and_says_what_is_still_pending(self):
        tr = long_trace(self.session)
        q1b = tr["items"][1]
        q1b["attempts"] = [{"t": 900, "answer": "12", "correct": False}, {"t": 1900, "answer": "20", "correct": False},
                           {"t": 2900, "answer": "22", "correct": True}]
        md = read(self.save(tr)["markdown"])
        self.assertIn("### 第 1 题第 2 问（q1b，解答）：第 3 次改对", md)   # 三次才对，不再写「第二次改对」
        self.assertIn("判定：自动判分部分通过，还有 1 问待老师批改", md)    # 不再单写「通过」


class ConcurrentSaves(Base):
    """复查第 3 项：同一档案、同一关的两套练习同时存档，各错 2 题。错题、证据、学习台结果两边都要在。"""

    def test_two_sheets_saved_at_once_keep_both_sets_of_mistakes(self):
        lr = X.Learner(self.home)
        lr.progress["items"][self.node] = {"state": "learning"}
        lr.save()
        script = ("import json, sys, time; sys.path.insert(0, sys.argv[1]); import xglib as X, practice as P\n"
                  "tr = json.load(open(sys.argv[3], encoding='utf-8')); t0 = float(sys.argv[4])\n"
                  "time.sleep(max(0, t0 - time.time()))\n"
                  "P.save_trace(X.Learner(sys.argv[2]), tr)\n")
        sessions = []
        for _ in range(5):
            pair = [run("practice.py", "build", os.path.join(os.path.dirname(P.__file__), "..", "build", "examples", "review.json"),
                        home=self.home)[1]["session"] for _ in range(2)]
            t0 = time.time() + 0.8
            procs = []
            for s in pair:
                path = os.path.join(self.home, f"{s}.json")
                X.save_json(path, second_try(long_trace(s)))   # 每套错两问：q1a、q2（q1b 用第二次机会改对，也算第一次错）
                procs.append(subprocess.Popen([sys.executable, "-c", script, SCRIPTS, self.home, path, str(t0)],
                                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                              env=dict(os.environ, XG_UPDATE_OFF="1", XG_LOG_DIR=TEST_LOG_DIR)))
            for p in procs:
                out, err = p.communicate(timeout=60)
                self.assertEqual(p.returncode, 0, err[-800:])
            sessions += pair
        lr = X.Learner(self.home)
        book = M.load(lr, "math")["items"]
        for s in sessions:
            got = sorted(it["from"]["qid"] for it in book if it["from"]["session"] == s)
            self.assertEqual(got, ["q1a", "q1b", "q2"], s)                   # 两边的错题都在
        evs = lr.progress["items"][self.node]["evidence"]
        for s in sessions:
            self.assertEqual(sum(1 for e in evs if e.endswith(f"-{s}.json")), 1, s)   # 两边的证据都在，不重复
        desk = X.read_json(os.path.join(lr.dir, ".xg-desk.json"))
        self.assertTrue(set(sessions[-2:]) <= set(desk["results"]))
        self.assertFalse(glob.glob(os.path.join(lr.dir, "**", "*.tmp"), recursive=True))   # 没有落下的临时文件
        for s in sessions:
            self.assertTrue(P.save_state(lr, s)["done"])


class DeskRetakeServer(Base):
    """学习台再开一套已经交过（或手上还没存好）的练习：服务给新编号；带新编号的记录照常存，确认里带回开始时间。"""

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
        return json.loads(self.p.stdout.readline())["result"]

    def page(self, **extra):
        sc = self.call("xg_page_data", kind="practice_page", workspace=self.home, session=self.session, **extra)["structuredContent"]
        data = json.loads(re.search(r"window\.XG_PRACTICE = (\{.*?\});", sc["html"], re.S).group(1))
        return sc["session"], data

    def test_reopened_sheet_gets_a_new_number_and_saves_apart(self):
        self.assertEqual(self.page()[0], self.session)                           # 第一次打开：原编号
        s, data = self.page()                                                   # 第二个窗口也打开同一套（第一份还没交）：另一个编号
        self.assertEqual((s, data["attemptOf"]), (f"{self.session}-2", self.session))
        self.assertIn(f"{self.session}-2", data["fileName"])
        self.assertEqual(self.page(taken=[f"{self.session}-3"])[0], f"{self.session}-4")   # 学习台手上有没存好的：也不用它的编号
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        first = long_trace(self.session)
        sc = self.call("xg_desk_poll", workspace=self.home, record=first)["structuredContent"]["savedRecord"]
        self.assertEqual(sc["startedAt"], first["startedAt"])                   # 确认里带回开始时间：学习台按这一份作答认
        self.assertEqual(self.page()[0], f"{self.session}-3")                   # 交过、开过的编号都不再给（-3 只是那一次学习台手上有）
        tr2 = second_try(long_trace(f"{self.session}-2"))
        tr2["attemptOf"], tr2["attempt"] = self.session, 2
        st = self.call("xg_desk_poll", workspace=self.home, record=tr2)["structuredContent"]
        sr = st["savedRecord"]
        self.assertEqual((sr["session"], sr["savedAs"]), (f"{self.session}-2", f"{self.session}-2"))
        self.assertEqual(sr["markdown"], f"学习档案/练习记录/{self.session}-2.md")
        self.assertEqual(md_score(os.path.join(self.home, sr["markdown"])), (2, 4))
        self.assertEqual(md_score(os.path.join(self.home, sc["markdown"])), (4, 4))   # 第一遍的 MD 没被改
        self.assertIn(f"{self.session}-2", st["results"])                        # 「批改中」按第 2 遍的编号收尾
        # 页面没换编号、学习台也不知道（最坏的情况）：同一编号、开始时间不同，存档自己另起第 3 遍，不拒收、不覆盖
        tr3 = second_try(long_trace(self.session), started="2026-12-14T11:00:00.000Z")
        sr = self.call("xg_desk_poll", workspace=self.home, record=tr3)["structuredContent"]["savedRecord"]
        self.assertEqual((sr["session"], sr["savedAs"]), (self.session, f"{self.session}-5"))   # 不占别的窗口已经拿到的编号
        self.assertIn("saved", sr)


@unittest.skipUnless(HAS_NODE, "要 node 18+")
class DeskRetakeClient(unittest.TestCase):
    """复查第 2 项：断网、刷新、又弹出同一套空白题、第二遍换了答案。孩子只能在第二遍真的存好时看到「收到了」。"""

    def desk_js(self, body):
        src = open(USE_DESK, encoding="utf-8").read()
        src = src.replace('import { reactive } from "vue";', "const reactive = (o) => o;")
        src = src.replace('import { PAGE_VERSION } from "./bridge.js";', 'const PAGE_VERSION = "test";')
        src = src.replace("export function useDesk", "function useDesk")
        js = src + r"""
const calls = []; let reply = () => ({});
const saved = {};
global.document = { querySelectorAll: () => [] };
global.window = { addEventListener() {}, isSecureContext: true };
let copiedText = null;
Object.defineProperty(global, "navigator", { value: { clipboard: { writeText: (t) => { copiedText = t; return Promise.resolve(); } } } });
const store = { get: (k) => saved[k] || null, set: (k, v) => { saved[k] = v; } };
function open(ws) {
  const H = { log() {}, store, callTool(name, args) { calls.push({ ws, name, args: JSON.parse(JSON.stringify(args)) });
    try { return Promise.resolve({ structuredContent: reply(ws, name, args) }); } catch (e) { return Promise.reject(e); } } };
  const d = useDesk(H, { workspace: ws, subject: "math" }, () => {});
  return { X: window.XGDesk, desk: d.desk, d };
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const T = (s, at) => ({ schema: "xg-trace/2", session: s, startedAt: at, items: [{ qid: "q1", answer: at }] });
const settled = (p) => p.then((r) => ({ ok: r }), (e) => ({ err: e.message }));
(async () {
""".replace("(async () {", "(async () => {") + body + """
  process.exit(0);
})();
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_second_try_after_offline_refresh_waits_for_its_own_confirmation(self):
        r = self.desk_js("""
  // 第一遍做完：消息发出去了，存档一时存不上（断网）
  reply = (ws, name, args) => { if (args.record) throw new Error("断网"); return { pending: { session: "p1", title: "复习" } }; };
  let A = open("/ws");
  await sleep(30);
  A.X.keep(T("p1", "s1"));
  A.X.flush(T("p1", "s1").session + "@s1").catch(() => {});
  await sleep(100);
  // 补送之前刷新：学习台重开，服务那边这套还在「待做」里
  const before = calls.length;
  A = open("/ws");
  await sleep(400);
  const reopened = calls.slice(before).filter((c) => c.name === "xg_page_data" && c.args.kind === "practice_page").length;
  const chip = A.desk.unsaved;
  // 网通了：第一遍补送成功
  reply = (ws, name, args) => args.record ? { savedRecord: { session: args.record.session, startedAt: args.record.startedAt,
    saved: "学习档案/records/" + args.record.startedAt + ".json", markdown: "md" } } : {};
  A.d.saveOne("p1@s1");
  await sleep(500);
  const firstSaved = Object.keys(JSON.parse(saved["xg-desk-outbox:/ws"] || "{}")).length === 0;
  // 第二遍（同一编号、不同的开始时间和答案）：服务先回了一条第一遍的确认（迟到的），又明确拒收第二遍
  // （node 里刷新前那个学习台的轮询还在跑，只数第二遍被带去了几次）
  let n = 0;
  reply = (ws, name, args) => !args.record ? {} : args.record.startedAt !== "s2"
    ? { savedRecord: { session: "p1", startedAt: args.record.startedAt, saved: "学习档案/records/s1.json" } }
    : (++n === 1 ? { savedRecord: { session: "p1", startedAt: "s1", saved: "学习档案/records/s1.json" } }
      : { savedRecord: { session: "p1", startedAt: "s2", error: "和已经存好的那份冲突", retry: false } });
  A.X.keep(T("p1", "s2"));
  const second = await settled(A.X.flush("p1@s2"));
  const first = await settled(A.X.flush("p1@s1"));
  console.log(JSON.stringify({ reopened, chip, firstSaved, second, first, tries: n,
    rejected: Object.keys(JSON.parse(saved["xg-desk-rejected:/ws"] || "{}")) }));
""")
        self.assertEqual(r["reopened"], 0)                     # 还没存好的那套：刷新后不再弹出空白题
        self.assertIn("份学习记录没存好", r["chip"])                # 地图上告诉孩子有记录没存好（可以再存一次、复制）
        self.assertTrue(r["firstSaved"])
        self.assertEqual(r["second"], {"err": "和已经存好的那份冲突"})   # 不拿第一遍的确认说「收到了」
        self.assertEqual(r["first"]["ok"]["saved"], "学习档案/records/s1.json")
        self.assertEqual(r["tries"], 2)                        # 迟到的第一遍确认没有算到第二遍头上，接着送
        self.assertEqual(r["rejected"], ["p1@s2"])             # 拒收的第二遍留着，不丢

    def test_reopening_a_sheet_tells_the_server_what_is_still_unsaved(self):
        r = self.desk_js("""
  // 上次没存好的一份留在本地；这次一打开，服务一时存不上它，同时小高老师推来了一套新的
  saved["xg-desk-outbox:/ws"] = JSON.stringify({ "p1@s1": { trace: T("p1", "s1"), at: 1, ok: true } });
  reply = (ws, name, args) => name === "xg_desk_poll"
    ? { pending: { session: "p2" }, savedRecord: args.record ? { session: "p1", startedAt: "s1", error: "正在存", retry: true } : null }
    : { html: "<p>", session: args.session };
  const A = open("/ws");
  await sleep(300);
  const open2 = calls.find((c) => c.name === "xg_page_data" && c.args.kind === "practice_page");
  const copied = await A.d.copyOne("p1@s1").catch((e) => "err:" + e.message);
  console.log(JSON.stringify({ taken: open2 && open2.args.taken, session: open2 && open2.args.session, copied, copiedText }));
""")
        self.assertEqual(r["session"], "p2")
        self.assertEqual(r["taken"], ["p1"])
        self.assertTrue(r["copied"])                                    # 地图上「复制学习记录」：复制出来的 practice.py result 能解
        self.assertEqual(P.decode_record(r["copiedText"]), {"schema": "xg-trace/2", "session": "p1", "startedAt": "s1",
                                                            "items": [{"qid": "q1", "answer": "s1"}]})

    def test_offline_page_starts_a_new_number_when_redone(self):
        html = open(PRACTICE_HTML, encoding="utf-8").read()
        fn = re.search(r"  function newAttempt\(\) \{.*?\n  \}\n", html, re.S).group(0)
        js = """
const out = [];
function run(panel, done) {
  const keys = {}; done.forEach((s) => { keys["xg-trace-" + s] = JSON.stringify({ finishedAt: "x" }); });
  const STORE = { get: (k) => keys[k] || null }, PANEL = panel;
  const D = { session: "p9", fileName: "xg-u-review-p9.json" }, trace = { session: "p9" };
  """ + fn + """
  newAttempt();
  out.push([D.session, D.fileName, trace.session, trace.attemptOf || null, trace.attempt || null]);
}
run(null, []); run(null, ["p9"]); run(null, ["p9", "p9-2"]); run({}, ["p9"]);
console.log(JSON.stringify(out));
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout), [
            ["p9", "xg-u-review-p9.json", "p9", None, None],                 # 第一次做
            ["p9-2", "xg-u-review-p9-2.json", "p9-2", "p9", 2],              # 这个浏览器里做完过一遍：第 2 遍
            ["p9-3", "xg-u-review-p9-3.json", "p9-3", "p9", 3],
            ["p9", "xg-u-review-p9.json", "p9", None, None]])                # 右侧面板里由服务给编号，页面不自己改


if __name__ == "__main__":
    unittest.main()
