"""练习记录第六轮复查：旧队列串档、两个窗口开同一套、摸底晚到、同一套再推送、离线两遍导入、第二遍结果码、恢复入口。

以前的毛病：
- 1.7.0 中间版本不分档案的旧待存队列，新版学习台一打开就整个接过来：B 的学习台能复制出 A 没交的完整作答。
- 两个窗口先后打开同一套：两个页面都用原编号，第二份的消息指向第一份的讲评 MD。
- 同一套摸底第二遍先存，第一遍断网后补交：按到达顺序重写进度，已会的知识点变少。
- 同一个学习台做完后小高老师再推同一套：按编号永远忽略，不弹出；待存的是 p…-2、待做的是 p…，又误开 p…-3。
- 离线做两遍再导入：按「文件名包含编号的最新文件」挑，要第一遍也拿到第二遍。
- 第二遍的结果码取带后缀编号的后四位（XG-7C-2-…），解析器不认。
- 恢复入口：窄栏只有「再存一次」，拒收的不重发；复制总是最早那一份。
- 统计整个缺了会把 3/5 读成 0%；缺分知识点统计的摸底没写进度。
运行：python3 -m unittest discover -s tests（在项目根目录）
"""
import contextlib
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
from test_record_delivery import HAS_NODE, PRACTICE_HTML, Base, long_trace  # noqa: E402
from test_record_retakes import DeskRetakeClient, md_score, second_try  # noqa: E402

sys.path.insert(0, SCRIPTS)
import practice as P  # noqa: E402

NODES = ["math_3a_rjb_cpt26", "math_3a_rjb_cpt4"]


def diag_trace(session, right, started):
    """一份摸底：4 题，right 是每题对不对。"""
    items = [{"qid": f"q{k + 1}", "type": "truefalse", "node": n, "attempts": [{"t": 900, "answer": "对", "correct": f}],
              "hints": 0, "timeMs": 900, "firstTry": f, "finalCorrect": f} for k, (n, f) in enumerate(zip(NODES * 2, right))]
    return {"schema": "xg-trace/2", "session": session, "node": None, "step": "diagnose", "startedAt": started, "items": items,
            "summary": {"total": 4, "firstTryCorrect": sum(right), "finalCorrect": sum(right), "hints": 0, "durationMs": 3600,
                        "byNode": P.by_node(items)}}


class Server(Base):
    def save(self, tr):
        with contextlib.redirect_stdout(io.StringIO()):
            return P.save_trace(X.Learner(self.home), tr)

    def diag_spec(self, session):
        X.save_json(os.path.join(X.Learner(self.home).dir, "练习", f"摸底-{session}.spec.json"),
                    {"session": session, "step": "diagnose", "node": None, "title": "摸底",
                     "items": [{"qid": f"q{k + 1}", "type": "truefalse", "q": f"第{k + 1}题", "answer": True, "node": n}
                               for k, n in enumerate(NODES * 2)]})

    def test_late_older_diagnosis_does_not_roll_back_progress(self):
        """第二遍摸底（全对）先存，第一遍（一半对）断网后补交：进度按做的时间生效，晚到的旧摸底只留作历史。"""
        base = "p202612151000d1a9"
        self.diag_spec(base)
        newer = self.save(diag_trace(f"{base}-2", [True] * 4, "2026-12-15T10:20:00.000Z"))
        self.assertTrue(newer["diagnosisApplied"][0].get("markedKnown") is not None, newer)
        before = json.dumps(X.Learner(self.home).progress["items"], sort_keys=True)
        older = self.save(diag_trace(base, [True, True, False, False], "2026-12-15T10:00:00.000Z"))
        self.assertIn("skipped", older["diagnosisApplied"][0])
        self.assertEqual(json.dumps(X.Learner(self.home).progress["items"], sort_keys=True), before)   # 进度没有倒退
        self.assertTrue(os.path.exists(older["markdown"]))                                            # 旧的一遍仍然存档、有讲评
        again = self.save(diag_trace(f"{base}-2", [True] * 4, "2026-12-15T10:20:00.000Z"))
        self.assertIn("repeat", again)
        # 之后再做的第三遍照常生效
        third = self.save(diag_trace(f"{base}-3", [False] * 4, "2026-12-15T11:00:00.000Z"))
        self.assertNotIn("skipped", third["diagnosisApplied"][0])

    def test_missing_summary_is_filled_from_the_items(self):
        tr = long_trace(self.session)
        del tr["summary"]                                                       # 整个统计都没有
        out = self.save(tr)
        self.assertEqual(out["evaluation"]["finalRate"], 1.0)                   # 不再读成 0%
        self.assertEqual(X.read_json(out["saved"])["summary"]["byNode"], {self.node: {"total": 4, "firstTry": 3, "final": 4}})
        base = "p202612151100d1a9"
        self.diag_spec(base)
        tr = diag_trace(base, [True, True, False, False], "2026-12-15T11:00:00.000Z")
        del tr["summary"]["byNode"]                                             # 摸底缺分知识点统计
        out = self.save(tr)
        self.assertTrue(out["diagnosisApplied"] and "markedKnown" in out["diagnosisApplied"][0], out)

    def test_collect_takes_the_file_of_the_exact_number(self):
        """离线做了两遍，下载文件夹里两份：要第一遍拿第一遍（哪怕第二遍更新），要 -2 拿第二遍。"""
        d = tempfile.mkdtemp(prefix="xg-dl-", dir=self.home)
        first = second_try(long_trace(self.session), started="2026-12-14T07:00:00.000Z")          # 第一遍 2/4
        second = long_trace(f"{self.session}-2")
        second.update(startedAt="2026-12-14T08:00:00.000Z", attemptOf=self.session, attempt=2)    # 第二遍 4/4
        for tr, name in ((first, f"xg-7a_rjb_ch3-review-{self.session}.json"), (second, f"xg-7a_rjb_ch3-review-{self.session}-2.json")):
            X.save_json(os.path.join(d, name), tr)
            time.sleep(0.05)
        out = run("practice.py", "collect", self.session, "--dir", d, home=self.home)[1]
        self.assertEqual((out["session"], out["evaluation"]["finalRate"]), (self.session, 0.5))
        out = run("practice.py", "collect", f"{self.session}-2", "--dir", d, home=self.home)[1]
        self.assertEqual((out["session"], out["evaluation"]["finalRate"]), (f"{self.session}-2", 1.0))
        self.assertEqual(md_score(out["markdown"]), (4, 4))

    def test_result_code_of_a_second_try(self):
        tail = self.session[-4:].upper()
        out = run("practice.py", "code", f"XG-{tail}R2-4-3-4-1", home=self.home)[1]
        self.assertEqual(out["session"], f"{self.session}-2")
        self.assertIn("另一份作答", out["evaluation"]["attempt"])
        self.assertEqual(run("practice.py", "code", f"XG-{tail}-4-3-4-1", home=self.home)[1]["session"], self.session)


class DeskServer(Base):
    """服务：两个窗口开同一套各拿各的编号；旧队列只认领这个档案的练习。"""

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

    def test_two_windows_on_the_same_sheet_point_to_their_own_review(self):
        """复查第 2 项：两个窗口先打开同一套，再依次交（4/4、2/4）。每份消息里的编号读出来的就是那一份。"""
        s1 = self.call("xg_page_data", kind="practice_page", workspace=self.home, session=self.session)["structuredContent"]["session"]
        data = self.call("xg_page_data", kind="practice", workspace=self.home, session=self.session)["structuredContent"]["data"]
        s2 = data["session"]                                                     # 单独的练习面板也一样
        self.assertEqual((s1, s2, data["attemptOf"]), (self.session, f"{self.session}-2", self.session))
        for s, tr in ((s1, long_trace(s1)), (s2, second_try(long_trace(s2)))):
            sr = self.call("xg_desk_poll", workspace=self.home, record=tr)["structuredContent"]["savedRecord"]
            self.assertEqual(sr["savedAs"], s)                                   # 存的就是页面消息里的那个编号
            self.assertEqual(sr["markdown"], f"学习档案/练习记录/{s}.md")
        for s, want in ((s1, (4, 4)), (s2, (2, 4))):
            r = run("practice.py", "review", s, home=self.home)[1]
            self.assertEqual(md_score(r["markdown"]), want)
        md2 = open(os.path.join(self.home, f"学习档案/练习记录/{s2}.md"), encoding="utf-8").read()
        self.assertIn(f"之前已经交过 1 份（练习编号 {s1}", md2)

    def test_legacy_queue_is_claimed_only_by_its_own_archive(self):
        other = "p202601010000abcd"                                              # 另一个孩子档案里的练习
        sc = self.call("xg_desk_poll", workspace=self.home, claim=[self.session, other, "../x"])["structuredContent"]
        self.assertEqual(sc["claimed"], [self.session])
        self.assertIsNone(self.call("xg_desk_poll", workspace=self.home)["structuredContent"]["claimed"])


@unittest.skipUnless(HAS_NODE, "要 node 18+")
class DeskClient(unittest.TestCase):
    desk_js = DeskRetakeClient.desk_js

    def test_legacy_records_stay_out_of_other_archives(self):
        """复查第 1 项：旧版不分档案的队列里有 A 没交的记录。先开 B：不接、不显示、不复制、不送；再开 A 才接过去。"""
        r = self.desk_js("""
  saved["xg-desk-outbox"] = JSON.stringify({ pA: { trace: T("pA", "a1"), at: 1 }, pB: { trace: T("pB", "b1"), at: 2 } });
  const mine = { "/ws/A": ["pA"], "/ws/B": ["pB"] };
  reply = (ws, name, args) => name !== "xg_desk_poll" ? {} : {
    claimed: args.claim ? args.claim.filter((s) => mine[ws].includes(s)) : null,
    savedRecord: args.record ? (mine[ws].includes(args.record.session)
      ? { session: args.record.session, startedAt: args.record.startedAt, saved: "r/" + args.record.session }
      : { session: args.record.session, startedAt: args.record.startedAt, error: "不是这个档案的练习", retry: false }) : null };
  const B = open("/ws/B");
  await sleep(900);
  const bRecords = B.desk.records.map((x) => x.session), bCopy = await B.d.copyOne("pA@a1");
  const legacyAfterB = Object.keys(JSON.parse(saved["xg-desk-outbox"]));
  const A = open("/ws/A");
  await sleep(900);
  console.log(JSON.stringify({ bRecords, bCopy, legacyAfterB,
    carried: calls.filter((c) => c.args.record).map((c) => c.ws + ":" + c.args.record.session),
    legacyAfterA: Object.keys(JSON.parse(saved["xg-desk-outbox"])),
    rejectedB: Object.keys(JSON.parse(saved["xg-desk-rejected:/ws/B"] || "{}")) }));
""")
        self.assertNotIn("pA", r["bRecords"])
        self.assertFalse(r["bCopy"])                                   # B 那边复制不到 A 的作答
        self.assertEqual(r["legacyAfterB"], ["pA@a1"])                 # A 的留在原处
        self.assertNotIn("/ws/B:pA", r["carried"])                     # 也没被 B 送去存
        self.assertIn("/ws/B:pB", r["carried"])
        self.assertIn("/ws/A:pA", r["carried"])                        # 回到 A：接过去补交
        self.assertEqual(r["legacyAfterA"], [])
        self.assertEqual(r["rejectedB"], [])

    def test_same_sheet_pushed_again_opens_again(self):
        r = self.desk_js("""
  let pend = { session: "p1", at: 1 };
  reply = (ws, name, args) => name === "xg_desk_poll" ? { pending: pend } : { html: "<p>", session: args.session };
  const A = open("/ws");
  await sleep(100);
  A.X.finished("p1");                                            // 第一遍做完、存好了（服务一时还没清掉待做）
  await sleep(2700);
  const afterDone = calls.filter((c) => c.args.kind === "practice_page").length;
  pend = { session: "p1", at: 2 };                               // 小高老师又推了一次同一套
  await sleep(2700);
  const afterPush = calls.filter((c) => c.args.kind === "practice_page").length;
  console.log(JSON.stringify({ afterDone, afterPush }));
""")
        self.assertEqual(r["afterDone"], 1)                            # 同一次推送做完了：不再弹
        self.assertEqual(r["afterPush"], 2)                            # 再推一次：弹出来做第二遍

    def test_unsaved_second_try_blocks_reopening_its_sheet(self):
        r = self.desk_js("""
  saved["xg-desk-outbox:/ws"] = JSON.stringify({ "p1-2@s2": { trace: T("p1-2", "s2"), at: 1, ok: true } });
  reply = (ws, name, args) => name === "xg_desk_poll"
    ? { pending: { session: "p1", at: 5 }, savedRecord: args.record ? { session: "p1-2", startedAt: "s2", error: "忙", retry: true } : null }
    : { html: "<p>", session: args.session };
  open("/ws");
  await sleep(600);
  console.log(JSON.stringify({ opened: calls.filter((c) => c.args.kind === "practice_page").length }));
""")
        self.assertEqual(r["opened"], 0)                               # 待存的是 p1-2：p1 不再弹出（以前误开 p1-3）

    def test_each_unsaved_record_can_be_retried_or_copied(self):
        r = self.desk_js("""
  saved["xg-desk-outbox:/ws"] = JSON.stringify({ "p1@s1": { trace: T("p1", "s1"), at: 1, ok: true } });
  saved["xg-desk-rejected:/ws"] = JSON.stringify({ "p2@s2": { trace: T("p2", "s2"), at: 2, error: "冲突", ok: true },
                                                   "p3@s3": { trace: T("p3", "s3"), at: 3, error: "冲突", ok: true } });
  reply = (ws, name, args) => name !== "xg_desk_poll" || !args.record ? {} :
    { savedRecord: { session: args.record.session, startedAt: args.record.startedAt, error: "断网", retry: true } };
  const A = open("/ws");
  await sleep(200);
  const list = A.desk.records.map((x) => x.key + ":" + x.state);
  await A.d.copyOne("p3@s3");
  const copied = copiedText;
  reply = (ws, name, args) => name !== "xg_desk_poll" || !args.record ? {} :
    { savedRecord: { session: args.record.session, startedAt: args.record.startedAt, saved: "r/" + args.record.session } };
  A.d.saveOne("p2@s2");                                          // 被拒收的那份：家长处理好以后重新送去存
  await sleep(1500);
  console.log(JSON.stringify({ list, copied, left: A.desk.records.map((x) => x.key + ":" + x.state) }));
""")
        self.assertEqual(r["list"], ["p1@s1:waiting", "p2@s2:rejected", "p3@s3:rejected"])
        self.assertEqual(P.decode_record(r["copied"])["session"], "p3")       # 复制的是选中的那一份，不是最早那份
        self.assertNotIn("p2@s2:rejected", r["left"])
        self.assertIn("p3@s3:rejected", r["left"])


@unittest.skipUnless(HAS_NODE, "要 node 18+")
class Page(unittest.TestCase):
    def test_second_try_result_code_keeps_four_hex_and_the_try(self):
        html = open(PRACTICE_HTML, encoding="utf-8").read()
        fn = re.search(r"  function shortCode\(s\) \{.*?\n  \}\n", html, re.S).group(0)
        js = ("const out = []; for (const session of ['p202612150349b67c', 'p202612150349b67c-2']) { const D = { session };\n" + fn +
              "out.push(shortCode({ total: 4, firstTryCorrect: 3, finalCorrect: 4, hints: 0 })); }\nconsole.log(JSON.stringify(out));")
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout), ["XG-B67C-4-3-4-0", "XG-B67CR2-4-3-4-0"])

    def test_page_corrects_the_path_when_the_archive_renamed_it(self):
        html = open(PRACTICE_HTML, encoding="utf-8").read()
        step = html[html.index("  function saveStep(t0) {"):html.index("  // ---------- 交互")]
        self.assertIn("r.savedAs || r.session", step)
        self.assertLess(step.index("更正：刚才这次练习存成了练习编号"), step.index("小高老师收到了"))


if __name__ == "__main__":
    unittest.main()
