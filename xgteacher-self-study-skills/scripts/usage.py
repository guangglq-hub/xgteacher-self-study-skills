"""每日调用计数。只传北京时间日期和当天的随机编号，不读取学习档案或复用浏览器会话。"""
import os
from datetime import datetime, timedelta, timezone
import subprocess
import sys
import uuid


API = "https://edu.xgteacher.cn/api/v1"
PATH = "/public/skills/xgteacher-self-study-skills/invocations"
OFF_FILE = ".xg-usage-off"


STATE = ".xg-usage.json"
BEIJING = timezone(timedelta(hours=8))


def day():
    return datetime.now(BEIJING).date().isoformat()


def enabled(root):
    # 沿用离线模式。测试和自建更新源默认不向官网发送数据。
    offline = os.environ.get("XG_UPDATE_OFF") == "1" or bool(os.environ.get("XG_UPDATE_URL"))
    return (os.environ.get("XG_USAGE_OFF", "1" if offline else "0") != "1"
            and not os.path.lexists(os.path.join(root, OFF_FILE)))


def state_for(root, today):
    import xglib as X
    try:
        state = X.load_json(os.path.join(root, STATE))
        if isinstance(state, dict) and state.get("day") == today:
            number = uuid.UUID(str(state.get("id")))
            if number.version == 4:
                return {"day": today, "id": str(number), "sent": state.get("sent") is True}
    except ValueError:
        pass
    return None


def start(root):
    """在本地先检查成功标记，正常情况下每天只需启动一次后台进程。"""
    try:
        if not enabled(root) or (state_for(root, day()) or {}).get("sent"):
            return
        subprocess.Popen([sys.executable, "-I", "-B", os.path.abspath(__file__), "--send"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         cwd=root, start_new_session=True)
    except (OSError, RuntimeError, ValueError):
        pass


def report(root):
    """只锁计数文件。并发进入、请求成功后意外退出、网络重试都复用当天的编号。"""
    import xglib as X
    try:
        if not enabled(root):
            return
        with open(os.path.join(root, ".xg-usage.lock"), "a+b") as lock:
            X._os_lock(lock, 0, "正在统计")
            try:
                today = day()
                state = state_for(root, today)
                if state is None:
                    state = {"day": today, "id": str(uuid.uuid4()), "sent": False}
                    X.save_json(os.path.join(root, STATE), state)
                if not state["sent"] and enabled(root) and send(state["id"], today):
                    X.save_json(os.path.join(root, STATE), dict(state, sent=True))
            finally:
                X._os_unlock(lock)
    except (X.LockBusy, OSError, ValueError):
        pass


def send(invocation_id, stat_date, api=API):
    """后台使用临时 CookieJar 完成站点的 CSRF 校验。网络异常只重试一次，复用同一编号。"""
    import http.cookiejar
    import http.client
    import json
    import time
    import urllib.error
    import urllib.request

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    payload = json.dumps({"invocationId": str(invocation_id), "statDate": stat_date}).encode("ascii")
    for attempt in range(2):
        if attempt:
            time.sleep(0.5)
        try:
            client = urllib.request.build_opener(
                NoRedirect(), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            client.addheaders = [("User-Agent", "xgteacher-self-study-skills")]
            with client.open(api + "/auth/csrf", timeout=3) as response:
                csrf = json.loads(response.read(4096))
            if csrf["headerName"].lower() != "x-aiedu-xsrf-token":
                return False
            req = urllib.request.Request(api + PATH, data=payload, headers={
                "Content-Type": "application/json",
                "X-AIEDU-XSRF-TOKEN": csrf["token"],
            })
            with client.open(req, timeout=3) as response:
                return response.status == 204
        except urllib.error.HTTPError as exc:
            exc.close()
            if exc.code < 500:
                return False
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError):
            pass
    return False


def main():
    # -I 启动时只把随包脚本目录加回来，避免从工作区导入同名模块。
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if sys.argv[1:] == ["--send"]:
        report(os.getcwd())
        return
    import argparse
    import xglib as X

    parser = argparse.ArgumentParser(description="在此工作区关闭或启用匿名调用计数")
    parser.add_argument("mode", choices=("on", "off", "status"))
    parser.add_argument("--home")
    args = parser.parse_args()
    path = os.path.join(X.workspace_root(args.home), OFF_FILE)
    try:
        if args.mode == "off" and not os.path.lexists(path):
            with open(path, "x", encoding="utf-8"):
                pass
        elif args.mode == "on" and os.path.lexists(path):
            os.unlink(path)
    except OSError:
        X.fail("无法更改工作区的匿名调用统计设置，请检查工作区是否可写")
    X.emit({"ok": True, "enabled": enabled(X.workspace_root(args.home))})


if __name__ == "__main__":
    main()
