"""练习记录送到小高老师：长记录（难题、写过程、第二次机会、中文和 ²√≤、emoji）要完整送到。

孩子点「发给小高老师」：完整记录由学习台存进档案，写成 学习档案/练习记录/<练习编号>.md，消息里只带这份 MD 的路径。
以前的毛病：完成页点「发给小高老师」后，完整记录只放在消息里（XGR1.<几千个 base64 字符>），AI 要一个字一个字转抄进
practice.py result，难题记录越长越容易抄坏，解不开；学习台也不再自动存档，存档里找不到。现在：
- 学习台把完整记录跟着轮询（xg_desk_poll 的 record）直接存进档案，AI 用 practice.py review <编号> --wait 30 读；
- 消息里的 XGR1 只是备份，头上带练习编号、字符数、校验码：截断、抄错都能说清楚，并去自动存档找。
运行：python3 -m unittest discover -s tests（在项目根目录）
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_skill import ROOT, SCRIPTS, SKILL, SPEC, TEST_LOG_DIR, X, fake_trace, run  # noqa: E402

PRACTICE_HTML = os.path.join(SKILL, "assets", "practice", "practice.html")
USE_DESK = os.path.join(ROOT, "ui", "desk", "src", "useDesk.js")
HAS_NODE = shutil.which("node") is not None and \
    subprocess.run(["node", "-e", "process.exit(typeof CompressionStream === 'function' ? 0 : 1)"]).returncode == 0

STEPS = ["设 x²+2x−3≤0，", "(x+3)(x−1)≤0，", "所以 −3≤x≤1。", "又因为 √(x+3) 有意义，x≥−3，", "综上 −3≤x≤1 😀", "答：解集为 [−3,1]。",
         "当 a≠0 时，Δ=b²−4ac≥0 ⇒ 方程有实根；", "∵ ∠A=60°，∴ sin A=√3/2 ≈ 0.866…", "π r² · h ÷ 3，½·底·高"]


def long_trace(session, node):
    """一道难题：4 问，前 3 问自动判分（其中 1 问用了第二次机会），第 4 问写了很长的过程（交给老师批改）。"""
    def ops(n, seed):
        out, t = [], 0
        for i in range(n):
            t += 700 + (i * seed) % 1900
            out.append({"t": t, "op": "key" if i % 3 else "type", "v": "x²√≤8½😀"[(i * seed) % 7] if i % 3 else STEPS[i % len(STEPS)][: 3 + i % 9]})
        return out, t
    items = []
    for k, (first, final) in enumerate([(True, True), (False, True), (True, True)]):
        o, t = ops(260, 7 + k * 6)
        att = [{"t": t, "answer": "−3≤x≤1" if final and first else "x≤1", "correct": first}]
        if not first:
            att.append({"t": t + 9000, "answer": "−3≤x≤1", "correct": True})
        items.append({"qid": f"q1{'abc'[k]}", "no": 1, "part": k + 1, "type": "fill", "node": node, "attempts": att, "hints": 1 - first,
                      "timeMs": att[-1]["t"], "firstTry": first, "finalCorrect": final, "keys": 260, "dels": 31, "ops": o})
    text, work_ops, t = "", [], 0
    for i in range(300):
        text += STEPS[(i * 5) % len(STEPS)] + f"（第{i}步）" + ("\n" if i % 4 == 3 else "")
        t += 4000 + (i * 13) % 3000
        work_ops.append({"t": t, "op": "work", "v": text[-400:]})
    lines = text.split("\n")
    items.append({"qid": "q1d", "no": 1, "part": 4, "type": "solve", "node": node, "pending": True, "hints": 2, "timeMs": t,
                  "attempts": [{"t": t, "answer": "见过程", "correct": None, "work": lines}], "firstTry": False, "finalCorrect": False,
                  "work": lines, "workMath": lines, "keys": 4000, "dels": 600, "ops": work_ops, "opsCut": True, "awayMs": 42000})
    return {"schema": "xg-trace/2", "session": session, "node": node, "step": "practice",
            "startedAt": "2026-12-14T07:00:00.000Z", "finishedAt": "2026-12-14T07:41:00.000Z", "items": items,
            "summary": {"total": 3, "firstTryCorrect": 2, "finalCorrect": 3, "hints": 3, "durationMs": 2460000, "teacher": 1,
                        "byNode": {node: {"total": 3, "firstTry": 2, "final": 3}}}, "resultCode": "XG-AB12-3-2-3-3"}


def page_record(trace, compress=True):
    """用练习页里真的那几段代码（b64url、crc32、recordText）在 node 里编码，和孩子点「发给小高老师」时一样。"""
    html = open(PRACTICE_HTML, encoding="utf-8").read()
    pieces = []
    for pat in (r"  function b64url\(bytes\) \{.*?\n  \}\n", r"  var CRC_T = null;\n  function crc32\(bytes\) \{.*?\n  \}\n",
                r"  function recordText\(\) \{.*?\n  \}\n"):
        m = re.search(pat, html, re.S)
        assert m, pat
        pieces.append(m.group(0))
    js = ("const trace = JSON.parse(require('fs').readFileSync(0, 'utf8')); const D = { session: trace.session };\n"
          + ("" if compress else "delete globalThis.CompressionStream; const window = {};\n")
          + ("const window = globalThis;\n" if compress else "") + "".join(pieces)
          + "recordText().then(t => process.stdout.write(t));")
    p = subprocess.run(["node", "-e", js], input=json.dumps(trace, ensure_ascii=False), capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    return p.stdout


class Base(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="xg-test-rec-")
        run("learner.py", "init", "--nickname", "小禾", "--birth", "2017-09", "--grade", "3", "--term", "上",
            "--unit", "8", "--subject", "math", home=self.home)
        p = os.path.join(self.home, "spec.json")
        X.write_json_file(p, SPEC, ensure_ascii=False)
        self.session = run("practice.py", "build", p, home=self.home)[1]["session"]
        self.node = SPEC["node"]

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def records(self):
        d = os.path.join(self.home, "学习档案", "records")
        return [f for f in os.listdir(d) if self.session in f] if os.path.isdir(d) else []


@unittest.skipUnless(HAS_NODE, "要 node 18+（有 CompressionStream）")
class PageEncoding(Base):
    def test_long_record_round_trips_exactly(self):
        tr = long_trace(self.session, self.node)
        rec = page_record(tr)
        self.assertGreater(len(rec), 3000)                      # 难题记录确实很长：几千个字符，AI 转抄最容易出错的那种
        self.assertTrue(rec.startswith(f"XGR1.{self.session}~"))
        msg = "我做完练习了：「一道难题」，共 4 问（练习编号 " + self.session + "）\n学习记录：" + rec
        out = run("practice.py", "result", msg, home=self.home)[1]
        saved = X.read_json(out["saved"])
        self.assertEqual(saved, tr)                             # 中文、²√≤、emoji、长过程一个字不差
        self.assertEqual(out["evaluation"]["finalRate"], 1.0)
        plain = page_record(tr, compress=False)                 # 不支持压缩的浏览器：几十万字符，命令行参数放不下（Linux 单个参数上限 128K），从标准输入读
        self.assertTrue(plain.startswith("XGR0."))
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "practice.py"), "result", "-", "--home", self.home], input=plain,
                           capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, XG_UPDATE_OFF="1"))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(X.read_json(json.loads(p.stdout)["saved"]), tr)

    def test_wrapped_record_still_decodes(self):
        """长串在转抄或显示时被折成几行（每 76 个字一行、行首缩进）也能解。"""
        rec = page_record(long_trace(self.session, self.node))
        wrapped = "\n    ".join(rec[i:i + 76] for i in range(0, len(rec), 76))
        out = run("practice.py", "result", "学习记录：" + wrapped + "\n", home=self.home)[1]
        self.assertTrue(out["ok"])

    def test_truncated_or_miscopied_record_says_why_and_points_to_the_archive(self):
        rec = page_record(long_trace(self.session, self.node))
        n = len(rec.split("~", 3)[3])
        cut = rec[:len(rec) - 700]                               # 消息被截断 / 漏抄了后面一截
        code, out = run("practice.py", "result", cut, "--wait", "0", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        self.assertIn(f"应该有 {n} 个字符", out["error"])
        self.assertIn(f"practice.py review {self.session} --wait 30", out["error"])   # 告诉 AI 去自动存档读，别再手抄
        k = len(rec) - 1500                                      # 抄错一个字（字符数没变）
        bad = rec[:k] + ("A" if rec[k] != "A" else "B") + rec[k + 1:]
        code, out = run("practice.py", "result", bad, "--wait", "0", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        self.assertRegex(out["error"], "抄错|损坏")
        dropped = rec[:k] + rec[k + 1:]                          # 中间漏了一个字
        code, out = run("practice.py", "result", dropped, "--wait", "0", home=self.home, ok=False)
        self.assertIn("不完整", out["error"])
        self.assertEqual(self.records(), [])                     # 坏记录不会存进档案

    def test_old_records_without_check_still_work(self):
        tr = long_trace(self.session, self.node)
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        raw = co.compress(json.dumps(tr, ensure_ascii=False).encode()) + co.flush()
        old = "XGR1." + base64.urlsafe_b64encode(raw).decode().rstrip("=")
        self.assertEqual(X.read_json(run("practice.py", "result", old + " ok", home=self.home)[1]["saved"]), tr)
        code, out = run("practice.py", "result", old[:-50], "--wait", "0", home=self.home, ok=False)
        self.assertNotEqual(code, 0)
        self.assertIn("解不开", out["error"])


class DeskArchive(Base):
    """学习台跟着轮询把完整记录直接存进档案：AI 不用转抄，消息坏了也能从存档读到完整记录。"""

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
                                        "params": {"name": name, "arguments": args}}) + "\n").encode())   # 和宿主一样：落单的代理项写成 \ud83d
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())["result"]

    def test_poll_carries_the_record_into_the_archive(self):
        self.call("xg_open_practice", workspace=self.home, session=self.session)
        self.assertEqual(self.call("xg_desk_poll", workspace=self.home)["structuredContent"]["pending"]["session"], self.session)
        tr = long_trace(self.session, self.node)
        sc = self.call("xg_desk_poll", workspace=self.home, record=tr)["structuredContent"]
        self.assertEqual(sc["savedRecord"]["session"], self.session)
        self.assertTrue(sc["savedRecord"]["saved"].startswith("学习档案/records/"))
        self.assertIsNone(sc["pending"])                                   # 存好了：学习台不再弹这套
        self.assertTrue(sc["results"][self.session]["passed"])             # 「批改中」据此收尾
        self.assertEqual(X.read_json(os.path.join(self.home, sc["savedRecord"]["saved"])), tr)
        md_rel = f"学习档案/练习记录/{self.session}.md"
        self.assertEqual(sc["savedRecord"]["markdown"], md_rel)               # 消息里带的就是这个路径
        md = open(os.path.join(self.home, md_rel), encoding="utf-8").read()
        for want in ("# 学习记录：", f"练习编号：{self.session}", "一次就对 2/3，最后答对 3/3；1 问等老师批改",
                     "第 1 题第 2 问（q1b，填空）：第二次改对", "| 2 | 414.0秒 | −3≤x≤1 | 对 |",       # 第二次机会
                     "交给老师批改", "> 设 x²+2x−3≤0，", "√(x+3)", "😀", "操作时间线", "records/xg-"):
            self.assertIn(want, md)
        self.assertNotIn("XGR", md)
        out = run("practice.py", "review", self.session, "--wait", "30", home=self.home)[1]
        self.assertEqual(out["source"], "学习台直接存进档案的记录（逐题完整）")
        self.assertEqual(out["markdown"], os.path.join(self.home, md_rel))
        self.assertEqual(out["evaluation"]["finalRate"], 1.0)
        self.assertIn("mistakes", out)                                      # 第一次答错的那问收进了错题本，review 也告诉 AI
        self.assertIsNone(self.call("xg_desk_poll", workspace=self.home)["structuredContent"]["savedRecord"])   # 不带记录就不存

    def test_bad_record_in_poll_is_reported_not_crashing(self):
        sc = self.call("xg_desk_poll", workspace=self.home, record={"schema": "xg-trace/2", "session": "p202601010000ffff"})["structuredContent"]
        self.assertIn("error", sc["savedRecord"])                           # 不是这个档案里的练习：明确说存不了，学习台就不再带
        sc = self.call("xg_desk_poll", workspace=self.home, record="XGR1.abc")["structuredContent"]
        self.assertIn("error", sc["savedRecord"])
        self.assertIn("progressVersion", sc)                                # 轮询照常

    def test_half_emoji_does_not_break_the_archive(self):
        """孩子删字只删了半个 emoji：JSON 里是落单的 \\ud83d，Python 写 UTF-8 文件会报错，整份存档就没了。"""
        tr = long_trace(self.session, self.node)
        tr["items"][3]["work"].append("答案是 \ud83d")
        sc = self.call("xg_desk_poll", workspace=self.home, record=tr)["structuredContent"]
        self.assertIn("saved", sc["savedRecord"], sc["savedRecord"])
        self.assertEqual(X.read_json(os.path.join(self.home, sc["savedRecord"]["saved"]))["items"][3]["work"][-1], "答案是 �")

    def test_review_waits_for_the_desk_and_result_falls_back_to_the_archive(self):
        tr = long_trace(self.session, self.node)
        got = {}

        def review():
            got["out"] = run("practice.py", "review", self.session, "--wait", "20", home=self.home)[1]
        th = threading.Thread(target=review)
        th.start()
        time.sleep(1.5)                                     # AI 先去读了，学习台的轮询晚一点才把记录送到
        self.call("xg_desk_poll", workspace=self.home, record=tr)
        th.join(30)
        self.assertTrue(got["out"]["ok"])
        # 消息里的那串被抄坏了：result 说明原因，并直接用自动存档里的完整记录
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        raw = json.dumps(tr, ensure_ascii=False).encode()
        b = base64.urlsafe_b64encode(co.compress(raw) + co.flush()).decode().rstrip("=")
        rec = f"XGR1.{self.session}~{len(b)}~{zlib.crc32(raw):08x}~{b}"
        out = run("practice.py", "result", rec[:-300], home=self.home)[1]
        self.assertEqual(out["source"], "自动存档（逐题完整）")
        self.assertIn("不完整", out["note"])
        self.assertEqual(X.read_json(out["saved"]), tr)
        code, none = run("practice.py", "review", "p202601010000ffff", home=self.home, ok=False)
        self.assertEqual(code, 3)
        self.assertFalse(none["found"])


class MarkdownForOldRecords(Base):
    def test_review_writes_markdown_for_a_record_saved_before(self):
        tr = fake_trace(self.session, "practice", self.node, [(self.node, True)] * 3 + [(self.node, False)] * 2)
        d = os.path.join(self.home, "学习档案", "records")
        X.save_json(os.path.join(d, f"xg-old-practice-{self.session}.json"), tr)
        out = run("practice.py", "review", self.session, home=self.home)[1]
        md = open(out["markdown"], encoding="utf-8").read()
        self.assertIn("**标准答案**：", md)                    # 从题目数据里补上题目和标准答案
        self.assertIn("没答对", md)


@unittest.skipUnless(shutil.which("node"), "要 node")
class DeskOutbox(unittest.TestCase):
    """学习台（useDesk.js）：练习页交来的记录先收着，消息发出去后跟着轮询送去存档，服务回 savedRecord 才放下。"""

    def test_outbox(self):
        src = open(USE_DESK, encoding="utf-8").read()
        src = src.replace('import { reactive } from "vue";', "const reactive = (o) => o;")
        src = src.replace('import { PAGE_VERSION } from "./bridge.js";', 'const PAGE_VERSION = "test";')
        src = src.replace("export function useDesk", "function useDesk")
        js = src + r"""
const calls = []; let reply = () => ({});
let saved = {};
global.document = { querySelectorAll: () => [] };
global.window = { addEventListener() {} };
const H = { log() {}, store: { get: (k) => saved[k] || null, set: (k, v) => { saved[k] = v; } },
  callTool(name, args) { calls.push({ name, args: JSON.parse(JSON.stringify(args)) }); return Promise.resolve({ structuredContent: reply(name, args) }); } };
useDesk(H, { workspace: "/ws", subject: "math" }, () => {});
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  await sleep(50);
  const trace = { schema: "xg-trace/2", session: "p202612141530ab12", items: [{ work: ["x²≤4 😀"] }] };
  window.XGDesk.keep(trace);
  const before = calls.length;
  await sleep(100);
  const early = calls.slice(before).filter((c) => c.args.record).length;   // 消息没发出去之前不催轮询
  reply = (name, args) => (args.record ? { savedRecord: { session: args.record.session, saved: "学习档案/records/x.json" } } : {});
  window.XGDesk.finished(trace.session);
  await sleep(1200);
  const withRec = calls.filter((c) => c.name === "xg_desk_poll" && c.args.record);
  console.log(JSON.stringify({ early, withRec: withRec.length, sameRecord: JSON.stringify(withRec[0] && withRec[0].args.record) === JSON.stringify(trace),
    stored: JSON.parse(saved["xg-desk-outbox"] || "{}") }));
  process.exit(0);
})();
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertEqual(r["early"], 0)
        self.assertEqual(r["withRec"], 1)          # 送一次，存好就不再带
        self.assertTrue(r["sameRecord"])
        self.assertEqual(r["stored"], {})          # 本地备份也清掉了

    def test_built_pages_use_the_archive_path(self):
        desk = open(os.path.join(SKILL, "assets", "map", "map.html"), encoding="utf-8").read()
        self.assertIn("xg-desk-outbox", desk)       # 改了 useDesk.js 要 npm run build 重建学习台
        page = open(PRACTICE_HTML, encoding="utf-8").read()
        self.assertLess(page.index('archive("before")'), page.index("return HOST.say(sendLine()"))
        self.assertIn('"xg_save_practice"', page)    # 单独的练习面板：发完消息自己存
        # 消息里只带 MD 路径，不再塞几千个字符的压缩记录；路径规则和 practice.py 一致
        say = re.search(r'return HOST\.say\((.*?)\);', page).group(1)
        self.assertIn("mdPath()", say)
        self.assertNotIn("RECORD", say)
        self.assertIn('"学习档案/练习记录/" + D.session + ".md"', page)
        import practice as P
        self.assertEqual(P.md_rel("p202612141530ab12"), "学习档案/练习记录/p202612141530ab12.md")


if __name__ == "__main__":
    unittest.main()
