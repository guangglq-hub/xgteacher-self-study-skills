"""技能版本与更新：查新版本、一句话更新、退回上一版。结果是 stdout 上的 JSON；apply 的每一步进度打在 stderr 上（「[更新] …」）。

    python3 update.py version                 当前版本、更新说明、上次查到的最新版本
    python3 update.py check                   马上联网查一次最新版本
    python3 update.py apply                   下载最新版并替换技能文件夹（先备份学习档案和旧版技能）
    python3 update.py apply --zip 新包.zip     用家长给的 zip 更新
    python3 update.py rollback                退回上一版

规则：
- 版本信息从小高老师网站的 latest.json 读，只下载公开文件，不上传任何孩子的信息。
- learner.py status 只读缓存，联网查询在后台进行，一天最多一次；没网不影响学习。
- 同一个新版本只提醒一次，7 天后家长还没更新再提醒一次，之后不再提。
- 更新只替换技能文件夹；孩子的「学习档案/」不动，更新前另存一份备份。
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xglib as X  # noqa: E402

NAME = "xgteacher-self-study-skills"
STATE_FILE = ".xg-update.json"
BACKUP_DIR = "学习档案备份"
CHECK_EVERY = 20 * 3600       # 后台查询间隔
RETRY_FAILED = 3600           # 上次没查成：1 小时后再试（不等 20 小时）
FALLBACK_AFTER = 3 * 86400    # 后台一直没查成时，改成当场查（最多等 1.5 秒）
REMIND_AGAIN = 7 * 86400
KEEP_OLD_SKILLS = 2
CONNECT_TIMEOUT = 8           # 连网站：8 秒没响应就报错（沙箱不让联网时别傻等）
STALL_TIMEOUT = 20            # 下载中途 20 秒没收到数据就报错
JUST_INSTALLED = 2 * 3600     # 2 小时内刚换过版本：再说「更新」时，提醒家长重开 WorkBuddy（上一次可能中途被打断，没来得及说）
NET_HINT = ("如果是在 Agent 的沙箱里运行，多半是沙箱不让联网：请允许这条命令联网（或在沙箱外运行）再试一次。"
            "实在连不上，就请家长从小高老师网站下载新版 zip，用 update.py apply --zip <zip 路径> 更新。")


def progress(msg):
    """apply 的进度：一步一行打在 stderr 上，家长和 AI 都看得到在做什么，不会以为卡死了。"""
    print(f"[更新] {msg}", file=sys.stderr, flush=True)


def skill_dir():
    return os.path.realpath(X.SKILL_DIR)


def read_version(base=None):
    v = X.load_json(os.path.join(base or skill_dir(), "version.json")) or {}
    return {"name": v.get("name", NAME), "version": v.get("version", "0.0.0"), "date": v.get("date"),
            "notes": v.get("notes", []), "updateUrl": os.environ.get("XG_UPDATE_URL") or v.get("updateUrl")}


def vtuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def newer(a, b):
    return vtuple(a) > vtuple(b)


# ---------------------------------------------------------------- 联网

def check_url(url, base=None):
    """只允许 https；本机测试可以用 http://localhost；file:// 只给自动测试用。下载地址必须和 latest.json 同一个网站。"""
    u = urllib.parse.urlparse(url or "")
    local = u.hostname in ("localhost", "127.0.0.1")
    ok = u.scheme == "https" or (u.scheme == "http" and local) or (u.scheme == "file" and os.environ.get("XG_UPDATE_ALLOW_FILE") == "1")
    if not ok:
        X.fail(f"不安全的更新地址：{url}")
    if base and u.scheme != "file" and u.hostname != urllib.parse.urlparse(base).hostname:
        X.fail(f"下载地址和版本信息不是同一个网站：{url}")
    return url


def fetch(url, timeout, binary=False, report=None):
    """下载。timeout 是连接和每次读数据的等待上限（不是总时长）；report(已下, 总数) 用来报下载进度。"""
    req = urllib.request.Request(check_url(url), headers={"User-Agent": f"{NAME}/{read_version()['version']}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        total = int(r.headers.get("Content-Length") or 0)
        buf, got = bytearray(), 0
        while True:
            chunk = r.read(64 * 1024)
            if not chunk:
                break
            buf += chunk
            got += len(chunk)
            if report:
                report(got, total)
    data = bytes(buf)
    return data if binary else json.loads(data.decode("utf-8"))


def query_latest(timeout):
    cur = read_version()
    if not cur["updateUrl"]:
        X.fail("技能包里没有写更新地址")
    m = fetch(cur["updateUrl"], timeout)
    if m.get("name") != NAME or not m.get("version"):
        X.fail("网站上的版本信息不是这个技能的")
    return {k: m.get(k) for k in ("version", "date", "notes", "url", "sha256", "size")}


# ---------------------------------------------------------------- 缓存与提醒（learner.py status 调用）

def state_path(lr):
    return os.path.join(lr.dir, STATE_FILE)


def load_state(lr):
    return X.load_json(state_path(lr)) or {}


def save_state(lr, st):
    if os.path.isdir(lr.dir):
        X.save_json(state_path(lr), st)


def refresh(lr, timeout, how="当场"):
    """查一次网站上的版本。成功记 lastCheck；失败把原因记进 lastError 和诊断日志（以前失败是悄悄的，查不出原因）。"""
    st = load_state(lr)
    st["lastAttempt"] = time.time()
    save_state(lr, st)
    X.diag_log("update", f"开始检查新版本（{how}，pid {os.getpid()}，Python {sys.version.split()[0]}，当前 {read_version()['version']}）")
    try:
        latest = query_latest(timeout)
    except BaseException as e:  # noqa: BLE001  包括 X.fail 的 SystemExit
        msg = f"{type(e).__name__}: {e}"[:300] if not isinstance(e, SystemExit) else "网站上的版本信息不对"
        st = load_state(lr)
        st["lastError"] = {"at": time.time(), "how": how, "error": msg}
        save_state(lr, st)
        X.diag_log("update", f"检查失败（{how}）：{msg}")
        raise
    st = load_state(lr)
    st.update(lastCheck=time.time(), latest=latest)
    st.pop("lastError", None)
    save_state(lr, st)
    X.diag_log("update", f"检查成功（{how}）：网站上是 {latest.get('version')}")
    return latest


def spawn_background_check(lr):
    try:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "check", "--quiet", "--home", lr.dir],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, cwd=lr.dir)
    except OSError:
        pass


def notice(lr):
    """status 用：读缓存，需要时让后台去查；有没提醒过的新版本才返回提醒内容。不联网等待（兜底时最多 1.5 秒）。"""
    if not lr.exists or os.environ.get("XG_UPDATE_OFF") == "1":
        return None
    st, now = load_state(lr), time.time()
    last_ok, last_try = st.get("lastCheck", 0), st.get("lastAttempt", 0)
    failed = last_try > last_ok    # 上次尝试没成功（失败了，或者后台进程被结束了）
    if last_try and now - last_ok > FALLBACK_AFTER and now - last_try > RETRY_FAILED:
        try:
            refresh(lr, 1.5, "当场（后台一直没查成）")
        except (Exception, SystemExit):  # noqa: BLE001  没网、超时都不影响学习（失败原因 refresh 已经记好）
            pass
        st = load_state(lr)
    elif now - max(last_ok, last_try) > (RETRY_FAILED if failed else CHECK_EVERY):
        st["lastAttempt"] = now
        save_state(lr, st)
        X.diag_log("update", "启动后台检查新版本" + ("（上次没查成，1 小时后重试）" if failed else ""))
        spawn_background_check(lr)
    cur, latest = read_version()["version"], st.get("latest") or {}
    if not newer(latest.get("version"), cur):
        return None
    told = st.setdefault("notified", {}).get(latest["version"])
    if told and (told["count"] >= 2 or now - told["at"] < REMIND_AGAIN):
        return None
    st["notified"][latest["version"]] = {"count": (told or {}).get("count", 0) + 1, "at": now}
    save_state(lr, st)
    return {"current": cur, "latest": latest["version"], "notes": latest.get("notes") or [],
            "tellParent": f"小高老师技能有新版本 {latest['version']}（现在是 {cur}）。家长说「更新技能」就能升级，孩子的学习进度不会丢。",
            "when": "等这一段学完、或开始新一关之前，对家长说一次；不要在讲解、复述、做题中间说"}


def pending_version(lr):
    """地图角落用：有新版本就返回版本号（不计提醒次数）。"""
    if not lr.exists:
        return None
    v = (load_state(lr).get("latest") or {}).get("version")
    return v if newer(v, read_version()["version"]) else None


# ---------------------------------------------------------------- 更新与退回

def backup_root(lr):
    return os.path.join(os.path.dirname(lr.dir), BACKUP_DIR)


def backup_archive(lr, tag):
    if not os.path.isdir(lr.dir):
        return None
    root = backup_root(lr)
    os.makedirs(root, exist_ok=True)
    out = os.path.join(root, f"学习档案-{time.strftime('%Y%m%d-%H%M%S')}-{tag}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, files in os.walk(lr.dir):
            for f in files:
                p = os.path.join(d, f)
                z.write(p, os.path.relpath(p, os.path.dirname(lr.dir)))
    return out


def check_package(zpath):
    """确认是小高老师技能包：路径都在 xgteacher-self-study-skills/ 下，有 SKILL.md 和 version.json。返回新版本信息。"""
    try:
        z = zipfile.ZipFile(zpath)
    except zipfile.BadZipFile:
        X.fail("这个文件不是 zip 包")
    with z:
        names = z.namelist()
        for n in names:
            parts = n.replace("\\", "/").split("/")
            if n.startswith("/") or ".." in parts or parts[0] != NAME:
                X.fail(f"技能包里有不该有的路径：{n}")
        if f"{NAME}/SKILL.md" not in names or f"{NAME}/version.json" not in names:
            X.fail("这不是小高老师 AI 自学技能包（缺 SKILL.md 或 version.json）")
        v = json.loads(z.read(f"{NAME}/version.json").decode("utf-8"))
    if v.get("name") != NAME:
        X.fail("这不是小高老师 AI 自学技能包")
    return v


def writable_or_fail():
    sd = skill_dir()
    if not (os.access(sd, os.W_OK) and os.access(os.path.dirname(sd), os.W_OK)):
        X.fail("这个技能是通过 WorkBuddy「上传技能」安装的，脚本改不了它。请家长从小高老师网站下载新版 zip，"
               "在 WorkBuddy 的技能页删掉旧版、重新上传。")
    return sd


def swap_in(new_dir, old_dest):
    """把旧技能文件夹挪到备份处，新文件夹放到原位；中途出错就挪回去。"""
    sd = skill_dir()
    shutil.move(sd, old_dest)
    try:
        shutil.move(new_dir, sd)
    except Exception:
        if os.path.exists(sd):
            shutil.rmtree(sd, ignore_errors=True)
        shutil.move(old_dest, sd)
        raise
    return sd


def prune_old_skills(lr):
    olds = sorted(glob.glob(os.path.join(glob.escape(backup_root(lr)), "技能旧版-v*")), key=os.path.getmtime)
    for p in olds[:-KEEP_OLD_SKILLS]:
        shutil.rmtree(p, ignore_errors=True)


def refresh_maps_with(sd, lr):
    if not lr.exists:
        return None
    p = subprocess.run([sys.executable, os.path.join(sd, "scripts", "learner.py"), "map", "--home", lr.dir],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode == 0


# WorkBuddy 把右侧页面留在内存里，技能文件换了它也接着用旧页面，只有完全退出再打开才换（routes/update.md）
RESTART_TELL = ("技能文件已经换好了。还差一步：请完全退出 WorkBuddy（菜单栏 WorkBuddy → 退出，或按 ⌘Q；只关窗口、新建对话都不行），"
                "再打开 WorkBuddy、新建一个任务。不然右边的学习台还会显示更新前的旧页面。")


def cmd_apply(a, lr):
    cur = read_version()
    t0 = time.time()
    sd = writable_or_fail()
    tmpd = tempfile.mkdtemp(prefix=".xg-new-", dir=os.path.dirname(sd))
    try:
        if a.zip:
            zpath = os.path.abspath(a.zip)
            notes = None
            progress(f"用本地的技能包：{zpath}")
        else:
            progress(f"1/6 查小高老师网站上的最新版本（现在是 {cur['version']}）…")
            try:
                latest = query_latest(CONNECT_TIMEOUT)
            except SystemExit:
                raise
            except Exception as e:  # noqa: BLE001
                X.fail(f"连不上小高老师网站（{CONNECT_TIMEOUT} 秒没响应：{e}），没有更新。" + NET_HINT)
            if not newer(latest["version"], cur["version"]) and not a.force:
                X.emit(up_to_date(lr, cur))
                return
            size = latest.get("size") or 0
            progress(f"2/6 下载 {latest['version']}（{size / 1048576:.1f} MB）…")
            shown = [0]

            def report(got, total):
                pct = int(got * 100 / (total or size or got or 1))
                if pct // 20 > shown[0]:   # 每 20% 报一次
                    shown[0] = pct // 20
                    progress(f"    已下载 {pct}%")
            try:
                data = fetch(check_url(latest["url"], cur["updateUrl"]), STALL_TIMEOUT, binary=True, report=report)
            except Exception as e:  # noqa: BLE001
                X.fail(f"下载新版本时断了（{e}），没有更新，技能还是 {cur['version']}。" + NET_HINT)
            if not latest.get("sha256") or hashlib.sha256(data).hexdigest() != latest["sha256"]:
                X.fail("下载的技能包校验不对（可能没下完整），没有更新，请稍后再试")
            progress("    下载完成，校验通过")
            zpath = os.path.join(tmpd, "new.zip")
            with open(zpath, "wb") as f:
                f.write(data)
            notes = latest.get("notes")
        new = check_package(zpath)
        if not newer(new["version"], cur["version"]) and not a.force:
            X.fail(f"这个包是 {new['version']}，不比现在的 {cur['version']} 新；确实要换，加 --force")
        progress(f"3/6 解压并检查新版本 {new['version']}…")
        with zipfile.ZipFile(zpath) as z:
            z.extractall(tmpd)
        staged = os.path.join(tmpd, NAME)
        t = subprocess.run([sys.executable, os.path.join(staged, "scripts", "update.py"), "version", "--home", lr.dir],
                           capture_output=True, text=True, encoding="utf-8")
        if t.returncode != 0:
            X.fail("新版本自检没通过，没有更新：" + (t.stdout + t.stderr)[-300:])
        progress("4/6 备份学习档案（进度不会丢）…")
        backup = backup_archive(lr, "v" + cur["version"])
        old_dest = os.path.join(backup_root(lr), f"技能旧版-v{cur['version']}-{time.strftime('%Y%m%d-%H%M%S')}")
        os.makedirs(backup_root(lr), exist_ok=True)
        progress("5/6 换上新版本的技能文件夹…")
        sd = swap_in(staged, old_dest)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    prune_old_skills(lr)
    st = load_state(lr)
    st["installedAt"] = time.time()
    st["installedVersion"] = new["version"]
    save_state(lr, st)
    progress("6/6 用新版本重新生成闯关地图…")
    maps = refresh_maps_with(sd, lr)
    progress(f"完成：{cur['version']} → {new['version']}，用时 {time.time() - t0:.0f} 秒")
    X.emit({"ok": True, "from": cur["version"], "to": new["version"], "notes": notes or new.get("notes", []),
            "archiveBackup": backup, "oldSkill": old_dest, "mapsRefreshed": maps,
            "restartWorkBuddy": True, "tellParent": RESTART_TELL,
            "next": "按 routes/update.md 第 3 步：告诉家长更新好了、新版本有什么变化，然后请家长把 tellParent 照做（完全退出 WorkBuddy 再打开），"
                    "重开后新建一个任务继续学习。有问题说「退回上一版」"})


def up_to_date(lr, cur):
    """已经是最新：如果是刚刚（2 小时内）才换上的，多半是上一次更新中途被打断、其实已经换好了——照样提醒家长重开 WorkBuddy。"""
    out = {"ok": True, "upToDate": True, "version": cur["version"], "say": f"已经是最新版本 {cur['version']}"}
    st = load_state(lr)
    if st.get("installedVersion") == cur["version"] and time.time() - st.get("installedAt", 0) < JUST_INSTALLED:
        out.update({"justInstalled": True, "restartWorkBuddy": True, "tellParent": RESTART_TELL,
                    "say": f"已经是最新版本 {cur['version']}（刚才那次更新其实已经换好了）",
                    "next": "告诉家长技能已经是新版；如果更新以后还没有完全退出过 WorkBuddy，请把 tellParent 照做（routes/update.md 第 3 步）"})
    return out


def cmd_rollback(a, lr):
    cur = read_version()
    writable_or_fail()
    olds = sorted(glob.glob(os.path.join(glob.escape(backup_root(lr)), "技能旧版-v*")), key=os.path.getmtime)
    if not olds:
        X.fail("没有找到旧版本，没法退回")
    target = olds[-1]
    old_v = read_version(target)["version"]
    backup = backup_archive(lr, "before-rollback")
    keep = os.path.join(backup_root(lr), f"技能旧版-v{cur['version']}-{time.strftime('%Y%m%d-%H%M%S')}-退回前")
    sd = swap_in(target, keep)
    X.emit({"ok": True, "from": cur["version"], "to": old_v, "archiveBackup": backup, "mapsRefreshed": refresh_maps_with(sd, lr),
            "restartWorkBuddy": True, "tellParent": RESTART_TELL,
            "next": "已退回上一版；请家长把 tellParent 照做（完全退出 WorkBuddy 再打开），再新建一个任务继续学习。想再升级就说「更新技能」"})


def cmd_check(a, lr):
    try:
        latest = refresh(lr, a.timeout, "后台" if a.quiet else "当场") if lr.exists else query_latest(a.timeout)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        if a.quiet:
            return
        X.fail(f"连不上小高老师网站：{e}")
    if a.quiet:
        return
    cur = read_version()["version"]
    X.emit({"ok": True, "current": cur, "latest": latest["version"], "hasUpdate": newer(latest["version"], cur),
            "notes": latest.get("notes") or []})


def cmd_version(a, lr):
    v = read_version()
    out = {"ok": True, "name": v["name"], "version": v["version"], "date": v["date"], "notes": v["notes"]}
    if lr.exists:
        st = load_state(lr)
        if st.get("latest"):
            out["latestKnown"] = st["latest"]["version"]
            out["hasUpdate"] = newer(st["latest"]["version"], v["version"])
        fmt = lambda t: time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else None  # noqa: E731
        out["lastCheck"] = fmt(st.get("lastCheck"))
        out["lastAttempt"] = fmt(st.get("lastAttempt"))
        if st.get("lastError"):
            out["lastError"] = dict(st["lastError"], at=fmt(st["lastError"].get("at")))
    X.emit(out)


def main():
    X.utf8_stdout()
    p = argparse.ArgumentParser(description="技能版本与更新")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("version", "check", "apply", "rollback"):
        sub.add_parser(name).add_argument("--home")
    sub.choices["check"].add_argument("--quiet", action="store_true")
    sub.choices["check"].add_argument("--timeout", type=float, default=5)
    sub.choices["apply"].add_argument("--zip")
    sub.choices["apply"].add_argument("--force", action="store_true")
    a = p.parse_args()
    lr = X.Learner(a.home)
    {"version": cmd_version, "check": cmd_check, "apply": cmd_apply, "rollback": cmd_rollback}[a.cmd](a, lr)


if __name__ == "__main__":
    main()
