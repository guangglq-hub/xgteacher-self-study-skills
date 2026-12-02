"""把小高老师的右侧互动面板（scripts/mcp_server.py）接到 Agent 上。所有输出都是 JSON。

    python3 connect.py status       看接好了没有（并自检一遍服务）
    python3 connect.py workbuddy    接到 WorkBuddy：在 ~/.workbuddy/mcp.json 里加一条 xgteacher（原文件先备份）
    python3 connect.py remove       从 WorkBuddy 拿掉
    python3 connect.py show         打印通用的 MCP 配置，给别的 Agent（Claude、Cursor、VS Code…）照着填

改的是家长电脑上 WorkBuddy 的设置：先问家长同意再运行 workbuddy / remove。
接好后要在 WorkBuddy 里新开一个任务（或者在 MCP 设置里刷新）才生效。
测试时可以用 --config（或环境变量 XG_MCP_CONFIG）指定别的配置文件。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xglib as X  # noqa: E402

KEY = "xgteacher"
SERVER = os.path.join(os.path.dirname(os.path.realpath(__file__)), "mcp_server.py")


def entry():
    return {"type": "stdio", "command": os.path.realpath(sys.executable), "args": [SERVER],
            "env": {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}}


def default_config():
    return os.environ.get("XG_MCP_CONFIG") or os.path.join(os.path.expanduser("~"), ".workbuddy", "mcp.json")


def panel_state():
    """status 用：右侧互动面板接到 WorkBuddy 了没有（只读配置，不启动服务）。"""
    try:
        with open(default_config(), encoding="utf-8") as f:
            cur = (json.load(f).get("mcpServers") or {}).get(KEY)
    except (OSError, ValueError, AttributeError):
        cur = None
    return {"connected": bool(cur), "agent": "WorkBuddy"}


def load(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        return json.loads(text) if text.strip() else {}
    except ValueError:
        X.fail(f"{path} 不是合法的 JSON，我不敢改它。请家长打开看看，或者在 WorkBuddy 的 MCP 设置里手动添加")


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    backup = None
    if os.path.exists(path):
        backup = path + ".bak-" + datetime.now().strftime("%Y%m%d%H%M%S")
        shutil.copy2(path, backup)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    return backup


def selftest():
    try:
        r = subprocess.run([sys.executable, SERVER, "--selftest"], capture_output=True, text=True, timeout=30,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        out = json.loads(r.stdout)
        return {"ok": bool(out.get("ok")), "tools": out.get("tools")}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


def main():
    X.utf8_stdout()
    p = argparse.ArgumentParser(description="接右侧互动面板")
    p.add_argument("cmd", choices=["status", "workbuddy", "remove", "show"])
    p.add_argument("--config", help="MCP 配置文件（默认 ~/.workbuddy/mcp.json）")
    p.add_argument("--home", help="和别的脚本一样可以带，这里用不到（配置是整台电脑的，不分工作空间）")
    a = p.parse_args()
    path = a.config or default_config()

    if a.cmd == "show":
        X.emit({"ok": True, "mcpServers": {KEY: entry()},
                "note": "支持 MCP Apps 的 Agent（Claude、ChatGPT、VS Code、Cursor…）把这段加进它的 MCP 设置就行"})
        return
    data = load(path)
    servers = data.get("mcpServers") if isinstance(data.get("mcpServers"), dict) else {}
    if a.cmd == "status":
        cur = servers.get(KEY)
        X.emit({"ok": True, "connected": bool(cur), "config": path,
                "pointsHere": bool(cur) and SERVER in (cur.get("args") or []),
                "server": selftest(),
                "next": None if cur else "还没接：问家长同意后运行 connect.py workbuddy"})
        return
    if a.cmd == "workbuddy":
        same = servers.get(KEY) == entry()
        if not same:
            servers[KEY] = entry()
            data["mcpServers"] = servers
            backup = save(path, data)
        else:
            backup = None
        X.emit({"ok": True, "changed": not same, "config": path, "backup": backup, "server": selftest(),
                "tellParent": "右侧互动面板接好了。请在 WorkBuddy 里新开一个任务（第一次用时 WorkBuddy 可能会问要不要允许，选允许），"
                              "以后闯关地图和练习页会在右侧打开，孩子做完不用再复制粘贴。"})
        return
    if a.cmd == "remove":
        if KEY not in servers:
            X.emit({"ok": True, "changed": False, "config": path})
            return
        del servers[KEY]
        data["mcpServers"] = servers
        X.emit({"ok": True, "changed": True, "config": path, "backup": save(path, data),
                "tellParent": "已经拿掉右侧互动面板。以后练习页还是用复制学习记录、粘贴回来的办法。"})


if __name__ == "__main__":
    main()
