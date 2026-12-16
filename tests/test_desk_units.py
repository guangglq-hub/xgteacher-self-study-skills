"""检查共享关卡的单元位置、预制题实际投递时的解锁条件以及最近记录。"""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from test_skill import ROOT, SKILL, X, run
import learner
import mcp_server as panel

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


class MapSelection(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "需要 Node.js")
    def test_all_unit_messages_and_stage_locations_keep_selected_chapter(self):
        maps = []
        for subject, name in X.SUBJECTS.items():
            g = X.Graph(subject)
            maps.append(dict(subjectName=name, books=[[b["id"], b["short"]] for b in g.books],
                             maps={b["id"]: g.book_map(b["id"]) for b in g.books},
                             progress=dict(learner=dict(grade="三年级"), items={}, defaultBooks=[])))
        result = subprocess.run(["node", "--input-type=module", "-e", """
            import { makeCore } from "./ui/desk/src/core.js";
            import { readFileSync } from "node:fs";
            import assert from "node:assert/strict";
            for (const data of JSON.parse(readFileSync(0, "utf8"))) {
              for (const [id] of data.books) {
                const core = makeCore(data, false), book = data.maps[id];
                for (const ch of book.chapters) {
                  for (const prompt of [core.unitPrompt, core.unitReviewPrompt, core.unitExplorePrompt]) {
                    const message = prompt(ch);
                    assert.ok(message.includes(ch.id) && message.includes(core.where({book, ch})), ch.id);
                  }
                  for (const s of ch.stages) assert.equal(core.findStage(s.id, ch.id).ch.id, ch.id);
                }
                data.progress.defaultBooks.push(id);
              }
            }
        """], text=True, input=json.dumps(maps), capture_output=True, cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)


class Desk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.realpath(tmp.name)
        env = patch.dict(os.environ, XG_MCP_CONFIG=self.home + "/no-config", XG_UPDATE_OFF="1")
        env.start()
        self.addCleanup(env.stop)
        run("learner.py", "init", "--nickname", "小禾", "--birth", "2013-09", "--grade", "7",
            "--term", "上", "--unit", "0", "--subject", "math", home=self.home)

    def tool(self, name, **kw):
        return panel.call_tool(name, dict(workspace=self.home, **kw))["structuredContent"]

    def test_confirmed_topic_keeps_the_chapter_returned_by_locate(self):
        node = "math_5a_rjb_cpt24"  # 五上、六下、七上都有这关，七上《一元一次方程》从它开始。
        lr = X.Learner(self.home)
        lr.progress["items"][node] = {"state": "practiced"}
        lr.save()
        result = run("kg.py", "locate", "--subject", "math", "一元一次方程", home=self.home)[1]
        choice = result["units"][0]
        chapter = choice["chapter"]
        self.assertEqual((chapter, choice["start"]["id"]), ("math_7a_rjb_ch3", node))
        focus = self.tool("xg_focus", node=choice["start"]["id"], chapter=chapter)
        self.assertEqual((focus["book"], focus["chapter"]), ("math_7a_rjb", chapter))
        with self.assertRaisesRegex(panel.ToolError, "单元和关卡不匹配"):
            self.tool("xg_focus", node=node, chapter="math_7a_rjb_ch1")
        self.assertEqual(self.tool("xg_desk_poll")["focus"]["chapter"], chapter)
        progress = self.tool("xg_page_data", kind="map")["data"]["progress"]
        self.assertEqual((progress["current"], progress["currentChapter"]), (node, chapter))
        run("learner.py", "current", "math_7a_rjb_cpt3", home=self.home)
        self.assertIsNone(self.tool("xg_page_data", kind="map")["data"]["progress"]["currentChapter"])

    def test_unlock_checked_at_push_open_and_badge(self):
        chapter = "math_7a_rjb_ch3"
        stages = X.Graph("math").unit_scope(chapter)["current"]

        def light(count):
            lr = X.Learner(self.home)
            for i, node in enumerate(stages):
                lr.progress["items"][node] = {"state": "mastered" if i < count else "practiced"}
            lr.save()

        def build(name):
            path = Path(SKILL) / "build" / "examples" / name
            return run("practice.py", "build", str(path), home=self.home)[1]["session"]

        def badge(mark, allowed):
            code, data = run("learner.py", "unit", chapter, mark, home=self.home, ok=allowed)
            if allowed:
                self.assertIn(mark, data["marks"])
            else:
                self.assertNotEqual(code, 0)
                self.assertIn("还没解锁", data["error"])

        light(0)
        review, challenge = build("review.json"), build("junior.json")
        for session in [review, challenge]:
            with self.assertRaisesRegex(panel.ToolError, "还没解锁"):
                self.tool("xg_open_practice", session=session)
            for kind in ["practice", "practice_page"]:
                with self.assertRaisesRegex(panel.ToolError, "还没解锁"):
                    self.tool("xg_page_data", session=session, kind=kind)
        badge("reviewed", False)
        light(1)
        with self.assertRaisesRegex(panel.ToolError, "已点亮"):
            self.tool("xg_open_practice", session=review)
        # 只用已点亮的一关和前面章节的复习题仍然能发。
        sample = X.read_json(Path(SKILL) / "build/examples/review.json")
        for item in sample["items"]:
            item.update(node=stages[0], uses=["math_7a_rjb_cpt11"])
        path = Path(self.home) / "review-one.json"
        X.save_json(str(path), sample)
        one = run("practice.py", "build", str(path), home=self.home)[1]["session"]
        self.tool("xg_open_practice", session=one)
        badge("reviewed", True)
        light(len(stages) - 1)
        with self.assertRaisesRegex(panel.ToolError, "还差 1 关"):
            self.tool("xg_open_practice", session=challenge)
        badge("explored", False)
        light(len(stages))
        self.tool("xg_open_practice", session=review)
        self.tool("xg_open_practice", session=challenge)
        light(1)  # 推送后到真正取题之间进度发生变化，不能照旧打开，也不能让学习台反复重试。
        with self.assertRaisesRegex(panel.ToolError, "还没解锁"):
            self.tool("xg_page_data", session=challenge, kind="practice_page")
        self.assertFalse(self.tool("xg_desk_poll").get("pending"))
        light(len(stages))
        self.tool("xg_open_practice", session=challenge)
        self.assertTrue(self.tool("xg_page_data", session=challenge, kind="practice_page")["html"])
        badge("explored", True)

    def test_same_second_records_survive_and_sort_with_practice(self):
        lr = X.Learner(self.home)
        for i in range(5):
            old = Path(lr.records_dir) / f"xg-{i}.json"
            X.save_json(str(old), {})
            os.utime(old, (100 + i, 100 + i))
        names = []
        with patch.object(X, "now_iso", return_value="2026-12-15T12:13:14"):
            for i in range(2):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    learner.cmd_record(SimpleNamespace(kind="retell", node="math_7a_rjb_cpt8",
                                                       json=json.dumps({"index": i})), lr)
                path = Path(json.loads(output.getvalue())["path"])
                os.utime(path, (110 + i, 110 + i))
                names.append(path.name)
        self.assertNotEqual(*names)
        self.assertEqual([X.read_json(Path(lr.records_dir) / n)["index"] for n in names], [0, 1])
        self.assertEqual(learner.summary(lr)["recentRecords"], ["xg-2.json", "xg-3.json", "xg-4.json", *names])

    def test_demo_draft_only_applies_to_the_same_push(self):
        spec = dict(type="fraction", parts=8, shade=0)
        board = dict(session="d1", at=10, delivered=True, sentAt=12, state=dict(type="fraction", shaded=[[2]]))
        local = dict(session="d1", at=10, sentAt=13000, state=dict(type="fraction", shaded=[[4]], text="旧文字"))
        args = dict(session="d1", demoAt=10, demoState=local)
        self.assertEqual(panel.resume_demo(board, args, spec)["resume"], {"shaded": [[4]]})
        for stale in [dict(at=9), dict(session="d2"), dict(sentAt=11000)]:
            args["demoState"] = dict(local, **stale)
            self.assertEqual(panel.resume_demo(board, args, spec)["resume"], {"shaded": [[2]]})
        self.assertEqual(panel.resume_demo(dict(board, delivered=False), args, spec), spec)
        self.assertEqual(panel.resume_demo(dict(board, at=20), args, spec), spec)

    @unittest.skipIf(sync_playwright is None, "需要 Playwright 和 Chromium")
    def test_reloading_reopens_the_board_with_its_reading_and_original_reset(self):
        # 在本地模拟宿主的 MCP 转发。刷新后服务已不再推送 demo，只保留其 session、at 和最新读数。
        harness = (Path(ROOT) / "tools/panel_harness.html").read_text(encoding="utf-8")
        spec = dict(type="fraction", parts=8, shade=0, shape="bar", node="math_3a_rjb_cpt26", title="八等份")
        opened = self.tool("xg_open_demo", spec=spec)

        def relay(route):
            rq = route.request
            if rq.url == "https://class.test/rpc":
                route.fulfill(json={"result": panel.handle(rq.post_data_json)})
            elif rq.url == "https://class.test/files":
                route.fulfill(json={"files": []})
            elif rq.url == "https://class.test/":
                route.fulfill(body=harness.replace("__WS__", json.dumps(self.home)), content_type="text/html;charset=utf-8")
            else:
                route.abort()

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.set_default_timeout(7000)
            page.route("**/*", relay)
            page.goto("https://class.test/")
            frame = page.frame_locator("#right > iframe")
            demo = frame.frame_locator("iframe[data-demo]")
            for i in [1, 3, 5]:
                demo.locator(f'[data-part="0-{i}"]').click()
            for _ in range(55):
                page.wait_for_timeout(100)
                state = panel.current_demo(X.Learner(self.home)).get("state") or {}
                if state.get("shaded") == [[1, 3, 5]]:
                    break
            self.assertEqual(state.get("shaded"), [[1, 3, 5]])
            # 清空标签页缓存，只用 MCP 保存的读数恢复。
            page.evaluate("sessionStorage.clear()")
            page.reload()
            self.assertIn("3/8", demo.locator("#value").inner_text())
            self.assertEqual(demo.locator('[data-on="true"]').evaluate_all("els=>els.map(e=>e.dataset.part)"),
                             ["0-1", "0-3", "0-5"])
            demo.locator("#reset").click()
            self.assertEqual(demo.locator('[data-on="true"]').count(), 0)
            self.tool("xg_clear_demo", session=opened["session"], demoAt=opened["demoAt"])
            frame.locator("iframe[data-demo]").wait_for(state="detached")
            browser.close()
