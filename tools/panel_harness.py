"""开发用：在浏览器里模拟 Agent 的三栏界面（左文件 / 中对话 / 右面板），测右侧互动面板。

    python3 tools/panel_harness.py --workspace <孩子的工作空间> [--port 8770]
    打开 http://localhost:8770/?open=practice&session=p…   或   /?open=map

右栏是真的 MCP Apps 宿主：页面和 scripts/mcp_server.py 之间的 JSON-RPC 都会走一遍；
页面发到对话里的话显示在中间栏。中间和右边之间的分隔线可以左右拖，用来看三种版式和"太挤啦"提示。
不进技能包。
"""
import argparse
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "xgteacher-self-study-skills", "scripts", "mcp_server.py")
HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "panel_harness.html")


class Mcp:
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.lock = threading.Lock()
        self.n = 0
        self.rpc("initialize", {"protocolVersion": "2025-11-25", "clientInfo": {"name": "panel-harness", "version": "1"},
                                "capabilities": {"extensions": {"io.modelcontextprotocol/ui": {"mimeTypes": ["text/html;profile=mcp-app"]}}}})
        self.p.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        self.p.stdin.flush()

    def rpc(self, method, params):
        with self.lock:
            self.n += 1
            self.p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}, ensure_ascii=False) + "\n").encode())
            self.p.stdin.flush()
            return json.loads(self.p.stdout.readline())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--port", type=int, default=8770)
    a = ap.parse_args()
    mcp = Mcp()
    ws = os.path.realpath(a.workspace)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path.startswith("/files"):
                d = os.path.join(ws, "学习档案")
                files = []
                for r, _, fs in os.walk(d):
                    files += [os.path.relpath(os.path.join(r, f), ws) for f in fs]
                return self.send(200, json.dumps({"workspace": ws, "files": sorted(files)}, ensure_ascii=False).encode(), "application/json")
            with open(HTML, "rb") as f:
                self.send(200, f.read().replace(b"__WS__", json.dumps(ws).encode()), "text/html; charset=utf-8")

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(n) or b"{}")
            out = mcp.rpc(req.get("method"), req.get("params") or {})
            self.send(200, json.dumps(out, ensure_ascii=False).encode(), "application/json")

    print(f"http://localhost:{a.port}/  workspace={ws}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()


if __name__ == "__main__":
    main()
