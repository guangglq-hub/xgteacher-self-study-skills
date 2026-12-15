"""练习记录第七轮复查：同一档案两个学习台窗口、答题中重复推送、从 1.7.0 升级的摸底、测试版错放的拒收记录。

以前的毛病：
- 两个学习台窗口各自启动时读一次待存记录，之后整个写回同一个键：两窗都断网交卷，重开只剩后写的那一份。
- 存档把成绩同时写到原编号和这一份的编号下：两窗同时做同一套，第二份没过，第一窗的地图也显示「这次没过」；
  旧作答存好时还会把更晚的新推送当成做完了清掉。
- 孩子正在答（第一题写了 7 还没确定），小高老师又推了同一套：学习台换成新编号的开始页，写了一半的答案没了。
- 从 1.7.0 升级：没有「现在生效的摸底」记录，补交的早一次摸底把后做的那次的进度改回去。
- 1.7.1 测试版把旧队列里别的档案的记录挪进了这个档案的拒收列表：本版照样显示、能复制。
- 恢复入口：窄栏底部品牌压住「收起」；被拒收的点「重新送去存」后一直存不上，入口消失。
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
from test_skill import ROOT, SCRIPTS, TEST_LOG_DIR, X  # noqa: E402
from test_record_delivery import HAS_NODE, USE_DESK, Base, long_trace  # noqa: E402
from test_record_recovery import NODES, diag_trace  # noqa: E402
from test_record_retakes import second_try  # noqa: E402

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

    def open_page(self):
        return self.call("xg_page_data", kind="practice_page", workspace=self.home, session=self.session)["session"]

    def test_each_window_gets_its_own_result_on_the_map(self):
        """复查第 2 项：两窗同时做同一套，第一份过、第二份没过：地图上各看各的。"""
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        s1, s2 = self.open_page(), self.open_page()
        first = self.call("xg_desk_poll", workspace=self.home, record=long_trace(s1))
        self.assertTrue(first["results"][s1]["passed"])
        self.assertIsNone(first["pending"])                                 # 这次推送之后打开的作答存好了：待做收掉
        res = self.call("xg_desk_poll", workspace=self.home, record=second_try(long_trace(s2)))["results"]
        self.assertTrue(res[s1]["passed"])                                  # 第二份没过，不写到第一份头上
        self.assertFalse(res[s2]["passed"])

    def test_an_old_attempt_does_not_clear_a_newer_push(self):
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        s1 = self.open_page()                                               # 孩子开始做
        self.call("xg_open_practice", workspace=self.home, session=self.session)   # 小高老师又推了一次（让他再做一遍）
        st = self.call("xg_desk_poll", workspace=self.home, record=long_trace(s1))
        self.assertEqual(st["pending"]["session"], self.session)            # 旧作答存好了，新推送还在

    def test_upgrade_from_170_keeps_the_newer_diagnosis(self):
        """复查第 4 项：1.7.0 存的后做的摸底（没有「现在生效」记录），升级后补交早做的那次：进度不变。"""
        base = "p202612151200d1a9"
        lr = X.Learner(self.home)
        X.save_json(os.path.join(lr.dir, "练习", f"摸底-{base}.spec.json"),
                    {"session": base, "step": "diagnose", "node": None, "title": "摸底",
                     "items": [{"qid": f"q{k + 1}", "type": "truefalse", "q": f"第{k + 1}题", "answer": True, "node": n}
                               for k, n in enumerate(NODES * 2)]})
        with contextlib.redirect_stdout(io.StringIO()):
            P.save_trace(lr, diag_trace(f"{base}-2", [True] * 4, "2026-12-15T12:20:00.000Z"))
        # 当成 1.7.0 存的：那时没有存档步骤记录，progress.json 里也没有「每册现在采用哪一份摸底」
        os.remove(os.path.join(lr.dir, ".xg-saves", f"{base}-2.json"))
        lr = X.Learner(self.home)
        for k in ("diagnosisByBook", "diagnosisMigrationVersion"):
            lr.progress.pop(k, None)
        lr.save()
        before = json.dumps(X.Learner(self.home).progress["items"], sort_keys=True)
        older = self.call("xg_save_practice", workspace=self.home, record=diag_trace(base, [True, True, False, False], "2026-12-15T12:00:00.000Z"))
        self.assertTrue(older["saved"])
        self.assertEqual(json.dumps(X.Learner(self.home).progress["items"], sort_keys=True), before)
        state = P.save_state(X.Learner(self.home), base)
        self.assertIn("skipped", state["out"]["diagnosisApplied"][0])


@unittest.skipUnless(HAS_NODE, "要 node 18+")
class Desk(unittest.TestCase):
    """学习台：可以开好几个实例（同一浏览器的几个窗口，共用本地存储），关掉的窗口用 close(tag) 让它的请求都失败。"""

    def desk_js(self, body):
        src = open(USE_DESK, encoding="utf-8").read()
        src = src.replace('import { reactive } from "vue";', "const reactive = (o) => o;")
        src = src.replace('import { PAGE_VERSION } from "./bridge.js";', 'const PAGE_VERSION = "test";')
        src = src.replace("export function useDesk", "function useDesk")
        js = src + r"""
const calls = []; let reply = () => ({});
const saved = {}, closed = new Set();
global.document = { querySelectorAll: () => [] };
global.window = { addEventListener() {}, isSecureContext: true };
let copiedText = null;
Object.defineProperty(global, "navigator", { value: { clipboard: { writeText: (t) => { copiedText = t; return Promise.resolve(); } } } });
const store = { get: (k) => saved[k] || null, set: (k, v) => { saved[k] = v; } };
function open(ws, tag) {
  const H = { log() {}, store, callTool(name, args) {
    calls.push({ ws, tag, name, args: JSON.parse(JSON.stringify(args)) });
    if (closed.has(tag)) return new Promise(() => {});                     // 关掉的窗口：什么都不会再发生
    try { return Promise.resolve({ structuredContent: reply(ws, name, args, tag) }); } catch (e) { return Promise.reject(e); } } };
  const d = useDesk(H, { workspace: ws, subject: "math" }, () => {});
  return { X: window.XGDesk, desk: d.desk, d };
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const T = (s, at) => ({ schema: "xg-trace/2", session: s, startedAt: at, items: [{ qid: "q1", answer: at }] });
const keys = (k) => Object.keys(JSON.parse(saved[k] || "{}")).sort();
(async () => {
""" + body + """
  process.exit(0);
})();
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_two_windows_offline_both_records_survive(self):
        """复查第 1 项：同档案两个窗口都断网交卷、都关掉，重开：两份都补交。交换先后顺序也一样。"""
        r = self.desk_js("""
  const out = {};
  for (const order of [["w1", "w2"], ["w2", "w1"]]) {
    for (const k of Object.keys(saved)) delete saved[k];
    reply = (ws, name, args) => { if (args.record) throw new Error("断网"); return {}; };
    const w = { w1: open("/ws", order[0] + "a"), w2: open("/ws", order[1] + "b") };   // 两个窗口都开着
    await sleep(30);
    w.w1.X.keep(T("p1", "s1")); w.w1.X.flush("p1@s1").catch(() => {});
    w.w2.X.keep(T("p1-2", "s2")); w.w2.X.flush("p1-2@s2").catch(() => {});
    await sleep(400);
    const stored = keys("xg-desk-outbox:/ws");
    closed.add(order[0] + "a"); closed.add(order[1] + "b");                 // 两窗都关掉
    const got = [];
    reply = (ws, name, args) => args.record ? (got.push(args.record.session),
      { savedRecord: { session: args.record.session, startedAt: args.record.startedAt, saved: "r/" + args.record.session } }) : {};
    open("/ws", "again" + order[0]);                                         // 网通了，重开学习台
    await sleep(1500);
    out[order.join(",")] = { stored, got: [...new Set(got)].sort(), left: keys("xg-desk-outbox:/ws") };
  }
  console.log(JSON.stringify(out));
""")
        for order, v in r.items():
            self.assertEqual(v["stored"], ["p1-2@s2", "p1@s1"], order)            # 两份都在本地存储里
            self.assertEqual(v["got"], ["p1", "p1-2"], order)                      # 重开后两份都补交了
            self.assertEqual(v["left"], [], order)

    def test_push_again_while_answering_keeps_the_page(self):
        """复查第 3 项：孩子正在答，小高老师又推了同一套：接着显示原来的页面，不重新加载。"""
        r = self.desk_js("""
  let pend = { session: "p1", at: 1 };
  reply = (ws, name, args) => name === "xg_desk_poll" ? { pending: pend } : { html: "<p>第一份</p>", session: args.session };
  const A = open("/ws", "w");
  await sleep(100);
  const html = A.desk.html;
  pend = { session: "p1", at: 2 };                                         // 第一题写了一半，又推了一次
  await sleep(2700);
  const pages = calls.filter((c) => c.args.kind === "practice_page").length;
  A.X.finished("p1");                                                       // 做完了
  await sleep(1700);
  pend = { session: "p1", at: 3 };                                         // 做完以后再推：才开新的一份
  await sleep(2700);
  console.log(JSON.stringify({ pages, same: A.desk.html === html, after: calls.filter((c) => c.args.kind === "practice_page").length }));
""")
        self.assertEqual(r["pages"], 1)
        self.assertTrue(r["same"])
        self.assertEqual(r["after"], 2)

    def test_misplaced_rejected_record_is_sent_back_not_shown(self):
        """复查第 5 项：测试版把 A 的记录放进了 B 的拒收列表。本版先问归属：B 不显示、不能复制、不送，退回旧队列，A 再认领。"""
        r = self.desk_js("""
  saved["xg-desk-rejected:/ws/B"] = JSON.stringify({ "pA@a1": { trace: T("pA", "a1"), at: 1, error: "不是这个档案的练习" } });
  saved["xg-desk-outbox:/ws/B"] = JSON.stringify({ "pB@b1": { trace: T("pB", "b1"), at: 2 } });   // B 自己的，也是测试版存的（没标归属）
  const mine = { "/ws/A": ["pA"], "/ws/B": ["pB"] };
  let hold = true;
  reply = (ws, name, args) => name !== "xg_desk_poll" ? {} : {
    claimed: args.claim && !hold ? args.claim.filter((s) => mine[ws].includes(s)) : null,
    savedRecord: args.record ? { session: args.record.session, startedAt: args.record.startedAt, saved: "r/" + args.record.session } : null };
  const B = open("/ws/B", "b");
  await sleep(50);
  const before = { records: B.desk.records.length, copy: await B.d.copyOne("pA@a1"), copyB: await B.d.copyOne("pB@b1") };   // 归属没确认：什么都不给
  hold = false;
  await sleep(2900);
  const bRecords = B.desk.records.map((x) => x.session), bCopy = await B.d.copyOne("pA@a1");
  const legacy = keys("xg-desk-outbox"), rejB = keys("xg-desk-rejected:/ws/B");
  closed.add("b");
  open("/ws/A", "a");
  await sleep(900);
  console.log(JSON.stringify({ before, bRecords, bCopy, legacy, rejB, legacyAfterA: keys("xg-desk-outbox"),
    carried: calls.filter((c) => c.args.record).map((c) => c.ws + ":" + c.args.record.session) }));
""")
        self.assertEqual(r["before"], {"records": 0, "copy": False, "copyB": False})
        self.assertNotIn("pA", r["bRecords"])
        self.assertFalse(r["bCopy"])
        self.assertEqual(r["rejB"], [])
        self.assertEqual(r["legacy"], ["pA@a1"])                             # 退回旧队列，留给 A
        self.assertIn("/ws/B:pB", r["carried"])                              # B 自己的照常补交
        self.assertNotIn("/ws/B:pA", r["carried"])
        self.assertIn("/ws/A:pA", r["carried"])                              # A 认领后补交
        self.assertEqual(r["legacyAfterA"], [])

    def test_resent_rejected_record_stays_listed_while_it_keeps_failing(self):
        r = self.desk_js("""
  saved["xg-desk-rejected:/ws"] = JSON.stringify({ "p2@s2": { trace: T("p2", "s2"), at: 2, error: "冲突", ok: true } });
  reply = (ws, name, args) => { if (args.record) throw new Error("断网"); return {}; };
  const A = open("/ws", "w");
  await sleep(100);
  A.d.saveOne("p2@s2");
  await sleep(50);
  const right = A.desk.records.map((x) => x.key + ":" + x.state);
  await sleep(1200);
  console.log(JSON.stringify({ right, later: A.desk.records.map((x) => x.key + ":" + x.state) }));
""")
        self.assertEqual(r["right"], ["p2@s2:waiting"])                      # 点了重送：还在列表里
        self.assertEqual(r["later"], ["p2@s2:waiting"])                      # 一直存不上：也不消失

    def test_narrow_brand_does_not_cover_the_rescue_button(self):
        css = open(os.path.join(ROOT, "ui", "desk", "src", "desk.css"), encoding="utf-8").read()
        self.assertIn(".narrow:has(.rescue) .narrow-brand { position: static; }", css)
        built = open(os.path.join(ROOT, "xgteacher-self-study-skills", "assets", "map", "map.html"), encoding="utf-8").read()
        self.assertIn(".narrow:has(.rescue)", built)                         # 改了样式要 npm run build


if __name__ == "__main__":
    unittest.main()
