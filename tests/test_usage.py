"""每日匿名调用。所有请求仅送往测试进程内的回环 HTTP 服务。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "xgteacher-self-study-skills" / "scripts"))
import usage
import kg
import mcp_server as mcp


class DailyUsage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        env = patch.dict(os.environ, XG_USAGE_OFF="0")
        env.start()
        self.addCleanup(env.stop)

    def test_beijing_midnight(self):
        with patch.object(usage, "datetime", wraps=datetime) as clock:
            for hour, expected in ((15, "2026-12-31"), (16, "2027-01-01")):
                clock.now.side_effect = lambda tz: datetime(2026, 12, 31, hour, tzinfo=timezone.utc).astimezone(tz)
                self.assertEqual(usage.day(), expected)

    def test_concurrent_requests_and_new_day(self):
        with patch.object(usage, "send", return_value=True) as send, patch.object(usage, "day") as day:
            day.return_value = "2026-12-15"
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(usage.report, [self.root] * 12))
            send.assert_called_once()
            with patch.object(usage.subprocess, "Popen") as launch:
                usage.start(self.root)
                launch.assert_not_called()
            day.return_value = "2026-12-16"
            usage.report(self.root)
            self.assertEqual(send.call_count, 2)
            self.assertNotEqual(send.call_args_list[0].args[0], send.call_args_list[1].args[0])
            self.assertEqual(send.call_args.args[1], "2026-12-16")

    def test_retry_reuses_id_and_opt_out_does_not_reset_daily_count(self):
        with patch.object(usage, "send", side_effect=[False, True]) as send:
            usage.report(self.root)
            usage.report(self.root)
            self.assertEqual(send.call_args_list[0], send.call_args_list[1])
            flag = self.root / usage.OFF_FILE
            flag.touch()
            self.assertFalse(usage.enabled(self.root))
            flag.unlink()
            usage.report(self.root)
            self.assertEqual(send.call_count, 2)

    def test_opt_out_and_background_errors_do_not_block_learning(self):
        with patch.object(usage.subprocess, "Popen", side_effect=OSError) as launch:
            with patch.dict(os.environ, XG_USAGE_OFF="1"):
                usage.start(self.root)
            (self.root / usage.OFF_FILE).touch()
            usage.start(self.root)
            launch.assert_not_called()
            (self.root / usage.OFF_FILE).unlink()
            usage.start(self.root)
            launch.assert_called_once()

    def test_poll_does_not_count(self):
        args = {"workspace": str(self.root)}
        with patch.object(mcp, "archive_mismatch", return_value=None), patch.object(mcp, "_call_tool", return_value={}), \
                patch.object(usage, "start") as start:
            for name in ("xg_log", "xg_page_data", "xg_desk_poll"):
                mcp.call_tool(name, args)
            start.assert_not_called()
            mcp.call_tool("xg_open_demo", args)
            start.assert_called_once_with(str(self.root))

    def test_direct_node_and_scope_calls_also_count(self):
        for cmd, arg in [("node", "math_3a_rjb_cpt26"), ("scope", "math_7a_rjb_ch3")]:
            args = ["kg.py", cmd, arg, "--home", str(self.root)]
            with patch.object(sys, "argv", args), patch.object(kg.X, "emit"), patch.object(usage, "start") as start:
                kg.main()
                start.assert_called_once_with(str(self.root))

    def test_http_retry_contains_only_day_and_random_id(self):
        requests = []

        class Stub(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200 if self.path == "/auth/csrf" else 404)
                self.send_header("Set-Cookie", "csrf=local; Path=/")
                self.end_headers()
                self.wfile.write(b'{"headerName":"X-AIEDU-XSRF-TOKEN","token":"test"}')

            def do_POST(self):
                requests.append((self.path, self.headers.get("Cookie"), self.headers.get("X-AIEDU-XSRF-TOKEN"),
                                 json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(503 if len(requests) == 1 else 204)
                self.end_headers()

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        number = str(uuid.uuid4())
        with patch.dict(os.environ, no_proxy="127.0.0.1"):
            self.assertTrue(usage.send(number, "2026-12-16", f"http://127.0.0.1:{server.server_port}"))
        expected = (usage.PATH, "csrf=local", "test", {"invocationId": number, "statDate": "2026-12-16"})
        self.assertEqual(requests, [expected, expected])
