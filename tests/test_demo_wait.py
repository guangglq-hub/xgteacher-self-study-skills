"""读画板（xg_demo_state）等学习台下一次轮询时，轮询要能进来：等待不占工作区锁，同一个服务里另开线程。
复查 27da37d（单人）第 4 项：孩子已涂到 3/8，查询等了约 3 秒仍读到旧的 1/8。用真实的本地 MCP 服务进程和临时学习档案。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "xgteacher-self-study-skills"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
import mcp_server as panel

ONE = {"type": "fraction", "values": {}, "shaded": [[0]], "text": "涂了 1 份，占 1/8", "revealed": True, "moves": 0}
THREE = {"type": "fraction", "values": {}, "shaded": [[0, 1, 2]], "text": "涂了 3 份，占 3/8", "revealed": True, "moves": 2}


class DemoReadWait(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="xg-test-wait-")
        self.addCleanup(t.cleanup)
        self.home = str(Path(t.name).resolve())
        self.env = dict(os.environ, XG_LOG_DIR=os.path.join(self.home, "logs"), XG_UPDATE_OFF="1",
                        XG_MCP_CONFIG=os.path.join(self.home, "no-config"))
        p = patch.dict(os.environ, self.env)
        p.start()
        self.addCleanup(p.stop)
        r = subprocess.run([sys.executable, str(SCRIPTS / "learner.py"), "init", "--nickname", "小禾", "--birth", "2018-03",
                            "--grade", "3", "--term", "上", "--unit", "8", "--subject", "math", "--home", self.home],
                           capture_output=True, text=True, env=self.env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.call("xg_desk_poll", page=panel.current_page_version())
        out = self.call("xg_open_demo", spec=dict(node="math_3a_rjb_cpt26", title="八等份", question="涂了几份？",
                                                    type="fraction", parts=8, shade=1))
        self.session, self.at = out["session"], out["demoAt"]
        # 学习台几秒前带来过 1/8（之后孩子又涂了两份）
        self.call("xg_desk_poll", demoState=dict(session=self.session, at=self.at, state=ONE, sentAt=(time.time() - 4) * 1000))

    def call(self, name, **args):
        return panel.call_tool(name, dict(workspace=self.home, **args))["structuredContent"]

    def server(self):
        p = subprocess.Popen([sys.executable, str(SCRIPTS / "mcp_server.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, env=self.env, cwd=self.home)
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.wait, 10)
        self.addCleanup(p.stdin.close)
        p.seen = []   # 收到的回复编号，按到达先后
        p.got = {}
        return p

    @staticmethod
    def send(p, rid, name, **args):
        req = {"jsonrpc": "2.0", "id": rid, "method": "tools/call", "params": {"name": name, "arguments": args}}
        p.stdin.write((json.dumps(req, ensure_ascii=False) + "\n").encode("utf-8"))
        p.stdin.flush()

    @staticmethod
    def reply(p, rid):
        while rid not in p.got:
            msg = json.loads(p.stdout.readline())
            p.seen.append(msg.get("id"))
            p.got[msg.get("id")] = msg["result"]["structuredContent"]
        return p.got[rid]

    def ask_then_report(self, asker, reporter):
        t0 = time.time()
        self.send(asker, 1, "xg_demo_state", workspace=self.home, session=self.session)
        time.sleep(0.32)
        self.send(reporter, 2, "xg_desk_poll", workspace=self.home,
                  demoState=dict(session=self.session, at=self.at, state=THREE, sentAt=time.time() * 1000))
        if reporter is not asker:
            self.reply(reporter, 2)
        got = self.reply(asker, 1)
        return got, time.time() - t0

    def test_same_server_handles_the_poll_while_waiting(self):
        p = self.server()
        got, took = self.ask_then_report(p, p)
        self.assertEqual(got["state"]["text"], THREE["text"])
        self.assertTrue(got["fresh"])
        self.assertLess(took, 2.5)
        self.assertEqual(p.seen, [2, 1])   # 轮询没排在读画板后面：先回了轮询，读画板才拿到新样子

    def test_poll_from_another_server_is_not_blocked(self):
        got, took = self.ask_then_report(self.server(), self.server())
        self.assertEqual(got["state"]["text"], THREE["text"])
        self.assertTrue(got["fresh"])
        self.assertLess(took, 2.5)

    def test_nothing_new_gives_the_old_reading_with_its_age(self):
        p = self.server()
        t0 = time.time()
        self.send(p, 1, "xg_demo_state", workspace=self.home, session=self.session)
        got = self.reply(p, 1)
        self.assertEqual(got["state"]["text"], ONE["text"])
        self.assertFalse(got["fresh"])
        self.assertLess(time.time() - t0, panel.DEMO_STATE_WAIT + 1.5)


if __name__ == "__main__":
    unittest.main()
