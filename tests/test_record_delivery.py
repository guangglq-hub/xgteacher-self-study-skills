"""练习记录送到小高老师：长记录（难题、写过程、第二次机会、中文和 ²√≤、emoji）要完整送到。

孩子点「发给小高老师」：完整记录由学习台存进档案，写成 学习档案/练习记录/<练习编号>.md，消息里只带这份 MD 的路径。
以前的毛病：完成页点「发给小高老师」后，完整记录只放在消息里（XGR1.<几千个 base64 字符>），AI 要一个字一个字转抄进
practice.py result，难题记录越长越容易抄坏，解不开；学习台也不再自动存档，存档里找不到。现在：
- 学习台把完整记录跟着轮询（xg_desk_poll 的 record）直接存进档案，AI 用 practice.py review <编号> --wait 30 读；
- 「复制学习记录」的 XGR1 头上带练习编号、字符数、校验码：截断、抄错都能说清楚，并去自动存档找；
- 练习页拿到存档确认才说「收到了」；旧学习台直接保存；学习台的待存记录按学习档案分开，拒收的也留着；
- 存档分步做、全做完才算存好；同一份记录再来返回第一次的结果，冲突记录不覆盖；讲评 MD 按原题号分组、每题带情境。
运行：python3 -m unittest discover -s tests（在项目根目录）
"""
import base64
import contextlib
import glob
import io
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
from test_skill import ROOT, SCRIPTS, SKILL, TEST_LOG_DIR, X, run  # noqa: E402

REVIEW_SPEC = os.path.join(SKILL, "build", "examples", "review.json")   # 七年级单元复习：3 道大题 5 问

PRACTICE_HTML = os.path.join(SKILL, "assets", "practice", "practice.html")
USE_DESK = os.path.join(ROOT, "ui", "desk", "src", "useDesk.js")
HAS_NODE = shutil.which("node") is not None and \
    subprocess.run(["node", "-e", "process.exit(typeof CompressionStream === 'function' ? 0 : 1)"]).returncode == 0

STEPS = ["设 x²+2x−3≤0，", "(x+3)(x−1)≤0，", "所以 −3≤x≤1。", "又因为 √(x+3) 有意义，x≥−3，", "综上 −3≤x≤1 😀", "答：解集为 [−3,1]。",
         "当 a≠0 时，Δ=b²−4ac≥0 ⇒ 方程有实根；", "∵ ∠A=60°，∴ sin A=√3/2 ≈ 0.866…", "π r² · h ÷ 3，½·底·高"]


def long_trace(session, node="math_7a_rjb_ch3"):
    """按 build/examples/review.json 做完的一份长记录：q1a 一次对，q1b 用了第二次机会，q2、q3a 一次对，
    q3b 没有标准答案、写了很长的过程（交给老师批改）。每问几百条操作，中文、²√≤、emoji 都有。"""
    def ops(n, seed):
        out, t = [], 0
        for i in range(n):
            t += 700 + (i * seed) % 1900
            out.append({"t": t, "op": "key" if i % 3 else "type", "v": "x²√≤8½😀"[(i * seed) % 7] if i % 3 else STEPS[i % len(STEPS)][: 3 + i % 9]})
        return out, t
    items = []
    plan = [("q1a", 1, 1, "fill", True, "13"), ("q1b", 1, 2, "solve", False, "22"), ("q2", 2, None, "solve", True, "11"),
            ("q3a", 3, 1, "fill", True, "19")]
    for k, (qid, no, part, typ, first, ans) in enumerate(plan):
        o, t = ops(260, 7 + k * 6)
        att = [{"t": t, "answer": ans if first else "20", "correct": first}]
        if not first:
            att.append({"t": t + 9000, "answer": ans, "correct": True})
        it = {"qid": qid, "type": typ, "node": node, "attempts": att, "hints": 1 - first, "timeMs": att[-1]["t"],
              "firstTry": first, "finalCorrect": True, "keys": 260, "dels": 31, "ops": o}
        if part:
            it.update(no=no, part=part)
        if typ == "solve":
            it["work"] = it["workMath"] = [STEPS[k], STEPS[k + 3]]
        items.append(it)
    text, work_ops, t = "", [], 0
    for i in range(300):
        text += STEPS[(i * 5) % len(STEPS)] + f"（第{i}步）" + ("\n" if i % 4 == 3 else "")
        t += 4000 + (i * 13) % 3000
        work_ops.append({"t": t, "op": "work", "v": text[-400:]})
    lines = text.split("\n")
    items.append({"qid": "q3b", "no": 3, "part": 2, "type": "solve", "node": node, "pending": True, "hints": 2, "timeMs": t,
                  "attempts": [{"t": t, "answer": "（过程交给小高老师批改）", "correct": None, "work": lines}], "firstTry": False,
                  "finalCorrect": False, "work": lines, "workMath": lines, "keys": 4000, "dels": 600, "ops": work_ops, "opsCut": True,
                  "awayMs": 42000})
    return {"schema": "xg-trace/2", "session": session, "node": node, "step": "review",
            "startedAt": "2026-12-14T07:00:00.000Z", "finishedAt": "2026-12-14T07:41:00.000Z", "items": items,
            "summary": {"total": 4, "firstTryCorrect": 3, "finalCorrect": 4, "hints": 3, "durationMs": 2460000, "teacher": 1,
                        "byNode": {node: {"total": 4, "firstTry": 3, "final": 4}}}, "resultCode": "XG-AB12-4-3-4-3"}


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
        # 此夹具兼测三上摸底及七上复习投递。先点亮复习样题用到的七上单元。
        self.node = "math_7a_rjb_ch3"
        lr = X.Learner(self.home)
        for node in X.Graph("math").unit_scope(self.node)["current"]:
            lr.progress["items"][node] = {"state": "mastered"}
        lr.save()
        self.session = run("practice.py", "build", REVIEW_SPEC, home=self.home)[1]["session"]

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
        self.assertTrue(os.path.exists(out["markdown"]))         # 粘贴回来的也写讲评 MD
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
        self.call("xg_page_data", kind="practice_page", workspace=self.home, session=self.session)   # 学习台打开这套（定下作答编号）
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
        q1b = tr["items"][1]["attempts"]
        for want in ("# 学习记录：单元复习 · 一元一次方程", f"练习编号：{self.session}", "一次就对 3/4，最后答对 4/4；1 问等老师批改",
                     "### 第 1 题第 2 问（q1b，解答）：第二次改对", f"| 2 | {q1b[1]['t'] / 1000:.1f}秒 | 22 | 对 |",   # 第二次机会
                     "**孩子看过的提示**：哪些层可以放书？", "交给老师批改", "> 设 x²+2x−3≤0，", "√(x+3)", "😀", "操作时间线", "records/xg-"):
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
        self.assertIn("error", sc["savedRecord"])                           # 不是这个档案里的练习：明确说存不了
        self.assertIs(sc["savedRecord"]["retry"], False)                    # 学习台把它挪到「拒收」里留着，不再送
        sc = self.call("xg_desk_poll", workspace=self.home, record="XGR1.abc")["structuredContent"]
        self.assertIn("error", sc["savedRecord"])
        self.assertIn("progressVersion", sc)                                # 轮询照常

    def test_busy_and_conflicting_saves_tell_the_desk_whether_to_retry(self):
        tr = long_trace(self.session)
        lock = os.path.join(self.home, "学习档案", ".xg-saves", f"{self.session}.lock")
        os.makedirs(os.path.dirname(lock), exist_ok=True)
        open(lock, "w").close()                                             # 同一套正在别处存（practice.py result 正在跑）
        t0 = time.time()
        sc = self.call("xg_desk_poll", workspace=self.home, record=tr)["structuredContent"]
        self.assertLess(time.time() - t0, 8)                                # 轮询不能被卡住太久
        self.assertIs(sc["savedRecord"]["retry"], True)                     # 学习台留着，过一会儿再送
        os.remove(lock)
        sc = self.call("xg_desk_poll", workspace=self.home, record=tr)["structuredContent"]
        self.assertIn("saved", sc["savedRecord"])
        again = self.call("xg_save_practice", workspace=self.home, record=tr)["structuredContent"]   # 同一份再到：回第一次的结果
        self.assertTrue(again["repeat"])
        bad = dict(tr, items=[])
        sc = self.call("xg_desk_poll", workspace=self.home, record=bad)["structuredContent"]
        self.assertIs(sc["savedRecord"]["retry"], False)                    # 冲突：不覆盖，学习台挪到「拒收」
        self.assertIn("没有覆盖原记录", sc["savedRecord"]["error"])
        self.assertEqual(X.read_json(os.path.join(self.home, again["saved"])), tr)

    def test_half_emoji_does_not_break_the_archive(self):
        """孩子删字只删了半个 emoji：JSON 里是落单的 \\ud83d，Python 写 UTF-8 文件会报错，整份存档就没了。"""
        tr = long_trace(self.session, self.node)
        tr["items"][4]["work"].append("答案是 \ud83d")
        sc = self.call("xg_desk_poll", workspace=self.home, record=tr)["structuredContent"]
        self.assertIn("saved", sc["savedRecord"], sc["savedRecord"])
        self.assertEqual(X.read_json(os.path.join(self.home, sc["savedRecord"]["saved"]))["items"][4]["work"][-1], "答案是 \ufffd")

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


class ReviewMarkdown(Base):
    """讲评 MD：按原题号分组，每题先写这一题的情境再写各问；缺原题文件时明说。"""

    def save(self, tr):
        import practice as P
        lr = X.Learner(self.home)
        with contextlib.redirect_stdout(io.StringIO()):
            return P.save_trace(lr, tr)

    def test_grouped_by_original_question_with_its_scene(self):
        out = self.save(long_trace(self.session))
        md = open(out["markdown"], encoding="utf-8").read()
        heads = re.findall(r"^#{2,3} .*$", md, re.M)
        self.assertEqual(heads[:7], ["## 第 1 题（2 问）", "### 第 1 题第 1 问（q1a，填空）：一次就对", "### 第 1 题第 2 问（q1b，解答）：第二次改对",
                                     "## 第 2 题（q2，解答）：一次就对",                 # 以前被标成「第 3 题」
                                     "## 第 3 题（2 问）", "### 第 3 题第 1 问（q3a，填空）：一次就对", "### 第 3 题第 2 问（q3b，解答）：交给老师批改"])
        s1, s3, q3a = md.index("## 第 1 题（2 问）"), md.index("## 第 3 题（2 问）"), md.index("### 第 3 题第 1 问")
        self.assertIn("把同一批书放到同一个书架上", md[s1:md.index("### 第 1 题第 1 问")])
        third = md[s3:q3a]                                       # 第 3 题的情境就在第 3 题下面：定义和两个原方程都在
        for want in ("互为相反数", "2(x − 3) = 3x + 1", "3x − 2 = a"):
            self.assertIn(want, third)
        self.assertIn("小林解方程 (2x − 1)/3", md[md.index("## 第 2 题"):s3])
        self.assertIn("**标准答案**：没有标准答案，看过程批改", md[md.index("### 第 3 题第 2 问"):])
        self.assertNotIn("答得太快", md[md.index("### 第 3 题第 2 问"):])     # 交给老师的题不算「交得太快而且错了」

    def test_missing_spec_is_said_out_loud(self):
        for f in glob.glob(os.path.join(self.home, "学习档案", "练习", f"*{self.session}.spec.json")):
            os.remove(f)
        tr = long_trace(self.session)
        X.save_json(os.path.join(self.home, "学习档案", "records", f"xg-old-review-{self.session}.json"), tr)   # 以前的版本存的
        out = run("practice.py", "review", self.session, home=self.home)[1]
        md = open(out["markdown"], encoding="utf-8").read()
        self.assertIn("原题文件", md)
        self.assertIn("没有题干、情境、标准答案和得分点", md)
        self.assertIn("## 第 3 题（2 问）", md)                 # 题号还是按记录里带的原题号


def result_stdin(home, trace):
    """把一份记录当成粘贴回来的 XGR0 交给 practice.py result（从标准输入读：长记录放不进命令行参数）。"""
    text = "XGR0." + base64.urlsafe_b64encode(json.dumps(trace, ensure_ascii=False).encode()).decode().rstrip("=")
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "practice.py"), "result", "-", "--home", home], input=text,
                       capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, XG_UPDATE_OFF="1", XG_LOG_DIR=TEST_LOG_DIR))
    return p.returncode, json.loads(p.stdout)


class SaveSteps(Base):
    """存档分步做，全做完才算存好：重复到达返回第一次的结果，冲突记录不覆盖，中途失败重试补齐。"""

    def save(self, tr):
        import practice as P
        lr = X.Learner(self.home)
        with contextlib.redirect_stdout(io.StringIO()):
            return P.save_trace(lr, tr)

    def test_repeat_returns_the_first_result(self):
        tr = long_trace(self.session)
        tr["items"][2]["firstTry"] = False                       # q2 也错过一次：一共 2 问第一次错
        tr["items"][2]["attempts"].insert(0, {"t": 100, "answer": "9", "correct": False})
        tr["summary"]["firstTryCorrect"] = 2
        for b in (tr["summary"].get("byNode") or {}).values():
            b["firstTry"] = 2
        first = self.save(tr)
        self.assertEqual(len(first["mistakes"]["added"]), 2)
        again = self.save(json.loads(json.dumps(tr)))
        self.assertIn("repeat", again)
        self.assertEqual(again["mistakes"], first["mistakes"])    # 错题备注还在（以前重复投递后就没了）
        out = run("practice.py", "review", self.session, home=self.home)[1]
        self.assertEqual(out["mistakes"]["added"], first["mistakes"]["added"])

    def test_conflicting_record_does_not_overwrite(self):
        tr = long_trace(self.session)
        out = self.save(tr)
        empty = dict(tr, items=[], summary={"total": 0, "firstTryCorrect": 0, "finalCorrect": 0})
        code, err = result_stdin(self.home, empty)
        self.assertNotEqual(code, 0)
        self.assertIn("一道题也没有", err["error"])
        self.assertIn("没有覆盖原记录", err["error"])
        self.assertEqual(X.read_json(out["saved"]), tr)           # 原记录原样
        self.assertTrue(glob.glob(os.path.join(self.home, "学习档案", ".xg-saves", "冲突", f"{self.session}-*.json")))   # 冲突的那份另存，不丢
        other = json.loads(json.dumps(tr))
        other["summary"]["finalCorrect"] = 1                      # 统计和逐题对不上
        code, err = result_stdin(self.home, other)
        self.assertIn("统计对不上逐题", err["error"])
        self.assertEqual(X.read_json(out["saved"]), tr)
        # 第一次就交来一份题量不对的：不存
        short = dict(tr, items=tr["items"][:2], summary={"total": 2, "firstTryCorrect": 1, "finalCorrect": 2})
        import practice as P
        P2 = run("practice.py", "build", REVIEW_SPEC, home=self.home)[1]["session"]
        short["session"] = P2
        code, err = result_stdin(self.home, short)
        self.assertIn("题量不对", err["error"])
        self.assertFalse(glob.glob(os.path.join(self.home, "学习档案", "records", f"*{P2}.json")))
        self.assertTrue(P)

    def test_failure_midway_is_finished_on_retry_and_review_waits_for_it(self):
        """摸底：讲评 MD 一时写不进去，原始 JSON 已经写了。review 不能当存好了；补齐时摸底进度要写进档案。"""
        import practice as P
        lr = X.Learner(self.home)
        session = "p202612142200beef"
        nodes = ["math_3a_rjb_cpt26", "math_3a_rjb_cpt4"]
        spec = {"session": session, "step": "diagnose", "node": None, "title": "摸底",
                "items": [{"qid": f"q{k + 1}", "type": "truefalse", "q": f"第{k + 1}题", "answer": True, "node": n}
                          for k, n in enumerate(nodes * 2)]}
        X.save_json(os.path.join(lr.dir, "练习", f"摸底-{session}.spec.json"), spec)
        res = [(n, k < 2) for k, n in enumerate(nodes * 2)]          # 第一轮两题对、第二轮两题错 → 每个知识点一半对
        tr = {"schema": "xg-trace/2", "session": session, "node": None, "step": "diagnose",
              "items": [{"qid": f"q{k + 1}", "type": "truefalse", "node": n, "attempts": [{"t": 900, "answer": "对", "correct": f}],
                         "hints": 0, "timeMs": 900, "firstTry": f, "finalCorrect": f} for k, (n, f) in enumerate(res)],
              "summary": {"total": 4, "firstTryCorrect": 2, "finalCorrect": 2, "hints": 0, "durationMs": 4000,
                          "byNode": {n: {"total": 2, "firstTry": 1, "final": 1} for n in nodes}}}
        real = P.write_markdown

        def broken(*a, **k):
            raise OSError("磁盘写不进去")
        P.write_markdown = broken
        try:
            with self.assertRaises(OSError):
                self.save(tr)
        finally:
            P.write_markdown = real
        st = P.save_state(lr, session)
        self.assertFalse(st["done"])
        self.assertEqual(st["steps"], ["json"])                     # 讲评 MD 在改共享文件之前写
        self.assertTrue(glob.glob(os.path.join(lr.records_dir, f"*{session}.json")))   # JSON 已经在了，但还没存好
        out = run("practice.py", "review", session, "--wait", "1", home=self.home)[1]   # 等不到 done：用已存的 JSON 补齐
        self.assertTrue(os.path.exists(out["markdown"]))
        self.assertTrue(out.get("diagnosisApplied"), out)          # 摸底写进了档案（以前重试时被当成「不是第一次」跳过）
        st = P.save_state(lr, session)
        self.assertTrue(st["done"])
        self.assertEqual(st["steps"], list(P.SAVE_STEPS))
        again = self.save(tr)                                      # 再来一次：不重复写摸底
        self.assertEqual(again["diagnosisApplied"], out["diagnosisApplied"])
        self.assertIn("repeat", again)


@unittest.skipUnless(shutil.which("node"), "要 node")
class DeskOutbox(unittest.TestCase):
    """学习台（useDesk.js）：练习页交来的记录先收着，消息发出去后跟着轮询送去存档，服务回 savedRecord 才放下。"""

    def desk_js(self, body):
        src = open(USE_DESK, encoding="utf-8").read()
        src = src.replace('import { reactive } from "vue";', "const reactive = (o) => o;")
        src = src.replace('import { PAGE_VERSION } from "./bridge.js";', 'const PAGE_VERSION = "test";')
        src = src.replace("export function useDesk", "function useDesk")
        js = src + r"""
const calls = []; let reply = () => ({});
const saved = {};
global.document = { querySelectorAll: () => [] };
global.window = { addEventListener() {} };
const store = { get: (k) => saved[k] || null, set: (k, v) => { saved[k] = v; } };   // 同源的学习台共用一份本地存储
function open(ws) {
  const H = { log() {}, store, callTool(name, args) { calls.push({ ws, name, args: JSON.parse(JSON.stringify(args)) });
    try { return Promise.resolve({ structuredContent: reply(ws, name, args) }); } catch (e) { return Promise.reject(e); } } };
  useDesk(H, { workspace: ws, subject: "math" }, () => {});
  return window.XGDesk;
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const T = (s) => ({ schema: "xg-trace/2", session: s, items: [{ qid: "q1", work: ["x²≤4 😀"] }] });
(async () => {
""" + body + """
  process.exit(0);
})();
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_flush_confirms_only_after_the_archive_says_saved(self):
        r = self.desk_js("""
  const A = open("/ws/A");
  await sleep(50);
  A.keep(T("p1"));
  const before = calls.length;
  await sleep(100);
  const early = calls.slice(before).filter((c) => c.args.record).length;   // 消息没发出去之前不催轮询
  reply = (ws, name, args) => (args.record ? { savedRecord: { session: args.record.session, saved: "学习档案/records/x.json", markdown: "学习档案/练习记录/p1.md" } } : {});
  const got = await A.flush("p1");
  await sleep(700);
  const withRec = calls.filter((c) => c.name === "xg_desk_poll" && c.args.record);
  console.log(JSON.stringify({ early, got, withRec: withRec.length, stored: JSON.parse(saved["xg-desk-outbox:/ws/A"] || "{}"),
    again: await A.flush("p1") }));
""")
        self.assertEqual(r["early"], 0)
        self.assertEqual(r["got"], {"session": "p1", "saved": "学习档案/records/x.json", "markdown": "学习档案/练习记录/p1.md"})
        self.assertEqual(r["withRec"], 1)          # 送一次，存好就不再带
        self.assertEqual(r["stored"], {})          # 本地备份也清掉了
        self.assertEqual(r["again"], r["got"])     # 练习页再问：直接回

    def test_records_stay_with_their_workspace_and_rejected_ones_are_kept(self):
        r = self.desk_js("""
  // A 留两条还没存的记录（服务一直没回音：比如 AI 没在回复）
  reply = () => { throw new Error("没回音"); };
  let A = open("/ws/A");
  await sleep(30);
  A.keep(T("pa1")); A.keep(T("pa2"));
  // 换到 B 的学习台（同源，共用本地存储）：B 的轮询不能把 A 的记录带走
  reply = (ws, name, args) => ({});
  const B = open("/ws/B");
  B.keep(T("pb1"));
  reply = (ws, name, args) => (args.record ? { savedRecord: { session: args.record.session, saved: "学习档案/records/" + args.record.session + ".json" } } : {});
  await B.flush("pb1");
  const bCarried = calls.filter((c) => c.ws === "/ws/B" && c.args.record).map((c) => c.args.record.session);
  // 再换回 A：两条都还在
  reply = () => ({});
  A = open("/ws/A");
  const aBox = Object.keys(JSON.parse(saved["xg-desk-outbox:/ws/A"] || "{}")).sort();
  // A 的一条被服务明确拒收：不再送，但留在「拒收」里；另一条一时存不上：留在待存里接着送
  reply = (ws, name, args) => !args.record ? {} : args.record.session === "pa1"
    ? { savedRecord: { session: "pa1", error: "对不上这套练习", retry: false } }
    : { savedRecord: { session: "pa2", error: "存档没做完：磁盘满", retry: true } };
  let rejectedMsg = null;
  await A.flush("pa1").catch((e) => { rejectedMsg = e.message; });
  A.flush("pa2").catch(() => {});
  await sleep(800);
  const box = JSON.parse(saved["xg-desk-outbox:/ws/A"] || "{}"), rej = JSON.parse(saved["xg-desk-rejected:/ws/A"] || "{}");
  console.log(JSON.stringify({ bCarried, aBox, rejectedMsg, outbox: Object.keys(box), rejected: Object.keys(rej),
    rejectedKeepsTrace: !!(rej["pa1@"] && rej["pa1@"].trace && rej["pa1@"].trace.items.length) }));
""")
        self.assertEqual(r["bCarried"], ["pb1"])               # B 只送了自己的
        self.assertEqual(r["aBox"], ["pa1@", "pa2@"])          # 切回 A：两条都还在（按「编号@开始时间」存）
        self.assertEqual(r["rejectedMsg"], "对不上这套练习")
        self.assertEqual(r["outbox"], ["pa2@"])                # 一时存不上的：接着送
        self.assertEqual(r["rejected"], ["pa1@"])              # 拒收的：留着，可以恢复
        self.assertTrue(r["rejectedKeepsTrace"])

    def page_save(self, setup):
        """在 node 里跑练习页真的 keepInDesk / withTimeout / saveRecord，换不同的学习台。"""
        html = open(PRACTICE_HTML, encoding="utf-8").read()
        m = re.search(r"  var kept = false, savedRec = null, saveTries = 0;\n.*?\n  function saveRecord\(ms\) \{.*?\n  \}\n", html, re.S)
        self.assertTrue(m)
        js = ("const calls = []; const trace = { session: 'p9', items: [{ qid: 'q1' }] }; const D = { session: 'p9' };\n" + setup + "\n" + m.group(0) + """
keepInDesk();
saveRecord(300).then((r) => console.log(JSON.stringify({ ok: r, calls })), (e) => console.log(JSON.stringify({ err: e.message, calls })));
""")
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_page_picks_the_save_path_by_what_the_desk_can_do(self):
        call = """const HOST = { log() {}, callTool(name, args, ms) { calls.push(name + ':' + args.workspace); return %s; } };"""
        ok = "Promise.resolve({ structuredContent: { saved: 'records/x.json', markdown: '学习档案/练习记录/p9.md' } })"
        # 旧学习台：没有 keep / flush，练习页自己调 xg_save_practice
        r = self.page_save(call % ok + "const PANEL = { workspace: '/ws', desk: { workspace: '/ws', finished() {}, close() {} } };")
        self.assertEqual(r["calls"], ["xg_save_practice:/ws"])
        self.assertEqual(r["ok"]["saved"], "records/x.json")
        # 旧学习台、保存一直没回音：不能说存好了
        r = self.page_save(call % "new Promise(() => {})" + "const PANEL = { workspace: '/ws', desk: { finished() {} } };")
        self.assertIn("没有回音", r["err"])
        # 保存报错
        r = self.page_save(call % "Promise.reject(new Error('不是这个档案的练习'))" + "const PANEL = { workspace: '/ws' };")
        self.assertEqual(r["err"], "不是这个档案的练习")
        # 新学习台：交给它，等它确认，不自己调工具
        r = self.page_save(call % ok + """const PANEL = { workspace: '/ws', desk: { keep(t) { calls.push('keep:' + t.session); },
          flush(s) { calls.push('flush:' + s); return Promise.resolve({ saved: 'records/y.json' }); } } };""")
        self.assertEqual(r["calls"], ["keep:p9", "flush:p9"])
        self.assertEqual(r["ok"]["saved"], "records/y.json")
        # 单独的练习面板
        r = self.page_save(call % ok + "const PANEL = { workspace: '/ws2' };")
        self.assertEqual(r["calls"], ["xg_save_practice:/ws2"])

    def test_built_pages_use_the_archive_path(self):
        desk = open(os.path.join(SKILL, "assets", "map", "map.html"), encoding="utf-8").read()
        self.assertIn('"xg-desk-outbox:"', desk)    # 改了 useDesk.js 要 npm run build 重建学习台
        page = open(PRACTICE_HTML, encoding="utf-8").read()
        self.assertLess(page.index("keepInDesk();   // 新学习台"), page.index("return HOST.say(sendLine()"))
        # 只有存档确认以后才说「收到了」
        step = page[page.index("  function saveStep(t0) {"):page.index("  // ---------- 交互")]
        self.assertLess(step.index("saveRecord(30000)"), step.index("小高老师收到了"))
        self.assertNotIn("小高老师收到了", page[page.index("  function sendToTeacher() {"):page.index("  function saveStep(t0) {")])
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
