"""小高老师右侧互动面板：一个 MCP 服务（只用 Python 标准库，stdio）。

在支持 MCP Apps 的 Agent 里（WorkBuddy、Claude、ChatGPT、VS Code…），右侧面板里常驻一个学习台，地图和练习都在里面，
孩子做完，学习记录自动存进学习档案，并在对话里发一句"我做完了"，AI 接着讲评——不用再复制粘贴。

    装到 WorkBuddy：python3 scripts/connect.py workbuddy      （家长同意后再装）
    自己测：        python3 scripts/mcp_server.py --selftest

「学习台」：右侧面板里常驻一个页面（闯关地图 + 关卡详情浮层 + 做题遮罩）。AI 出题后不再开新页面，
题目推到学习台，以遮罩盖在地图上；做完存档、自动发回对话，地图自动刷新。

给 AI 用的工具（visibility 含 model）：
    xg_open_map       {workspace, subject?}  在右侧打开学习台（闯关地图）。一个任务里打开一次就行
    xg_open_practice  {workspace, session}   把一套练习推到学习台（不开新页面；学习台没开着会提示先 xg_open_map）
    xg_open_demo      {workspace, spec}      推送可拖动的演示，也可以用 session 重开已有演示
    xg_clear_demo     {workspace, session}   只擦掉这次讲解的画板，不改练习或进度
    xg_demo_state     {workspace, session}   只读：画板现在的样子（涂了哪几份、滑块在哪），不判分
    xg_focus          {workspace, node, chapter?}  孩子说「我要学 XX」、确认过以后：把「我在这」挪到那一关，学习台切到那个单元并播引导动效
只给页面用的工具（visibility 只有 app，AI 看不到）：
    xg_page_data      {kind, workspace, …}   页面要的数据（地图 / 题目 / 学习台里做题用的整页）
    xg_desk_poll      {workspace, record?}   学习台每隔几秒问一次：有没有新推来的练习、进度变了没有；刚做完的完整记录跟着它存进档案
    xg_save_practice  {workspace, record}    做完自动把逐题记录存进 学习档案/records/
    xg_mistake        {workspace, action, id, cause?}  错题本：孩子改错因、消掉（可以消的）错题
    xg_save_photo     {workspace, data, thumb?}        错题本「录入错题」里拍的照片存进 学习档案/错题本/照片/
    xg_log            {page, lines, workspace?}  页面的诊断日志，追加到日志文件

诊断日志：~/.xgteacher-self-study/logs/panel-日期.log（XG_LOG_DIR 可改）。每次请求、工具调用、出错都记一行，
页面那边的握手、发消息结果也通过 xg_log 记进来；不记孩子的答题内容。看日志：python3 scripts/connect.py diag

workspace 是孩子的工作空间文件夹（里面有「学习档案/」），用绝对路径。
"""
import contextlib
import hashlib
import io
import json
import os
import re
import sys
import threading
import time
import traceback
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xglib as X  # noqa: E402
import learner as L  # noqa: E402
import practice as P  # noqa: E402
import demo as D  # noqa: E402
import mistakes as M  # noqa: E402
import update as U  # noqa: E402

NAME = "xgteacher"
UI_EXT = "io.modelcontextprotocol/ui"
UI_MIME = "text/html;profile=mcp-app"
VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]


def page_uri(name, rel):
    """页面地址带上版本和页面文件的指纹：WorkBuddy 会把同一个地址的页面留在内存里一直用（更新技能后还显示旧页面），
    地址变了它才会重新拿。"""
    try:
        with open(os.path.join(X.ASSETS_DIR, *rel), "rb") as f:
            mark = hashlib.sha256(f.read()).hexdigest()[:8]
    except OSError:
        mark = "0"
    return f"ui://xgteacher/{name}/{U.read_version().get('version') or '0'}-{mark}"


RES_PRACTICE = page_uri("practice", ("practice", "practice.html"))
RES_MAP = page_uri("map", ("map", "map.html"))
SESSION_RE = re.compile(r"p\d{12}[0-9a-f]{4}(?:-\d{1,3})?")   # 重做的一遍：<原编号>-2、-3…
DESK_FILE = ".xg-desk.json"      # 学习档案里：推给学习台的练习、学习台最近一次来问的时间（不放内存，WorkBuddy 可能起好几个服务进程）
DEMO_FILE = ".xg-demo.json"      # 画板独立存放，以免轮询或练习存档写回过期画面
DESK_ALIVE = 15                  # 学习台这么多秒内来问过，就算开着
FOCUS_KEEP = 180                 # xg_focus 之后这么多秒内打开的学习台，一打开就带过去
# WorkBuddy 会把第一次拿到的页面一直留在内存里用（技能更新了也不换），直到家长完全退出 WorkBuddy 再打开。
# 页面每次取数据都报上自己的版本（fill_page 填的 __XG_VERSION__）；1.3.2 以前的页面不报，也算旧页面。
STALE_TELL = ("右边的学习台还是更新前的旧页面：WorkBuddy 把旧页面留在了内存里，技能更新了它也不换。"
              "请家长完全退出 WorkBuddy（菜单栏 WorkBuddy → 退出，或按 ⌘Q；只关窗口不行），再打开、新建任务。")

INSTRUCTIONS = ("小高老师 · AI 自学 skill 的右侧学习台：一个任务里用 xg_open_map 打开一次（闯关地图、关卡详情、做题都在这一个页面里）。"
                "讲解时直接用 xg_open_demo(workspace, spec) 推送右侧画板，左侧只问一个短问题，等孩子回答。"
                "开不开画板看 kg.py node 的 demoPlan：open 新授讲第一个点时就主动开，不等孩子要；judge 先判断贴不贴合再开；talk 以一问一答为主。"
                "推画板前先核对画板类型、初始数值、演示的现象是否就是这一关要讲的、是否合孩子的年级；数值不对就改 spec，画板讲不了这一关就不开。"
                "1–4 年级一轮讲一个点，最多两个紧密相关的点。孩子理解后用 xg_clear_demo(workspace, session) 擦掉画板。"
                "孩子说了自己在画板上做了什么，需要对照时，用 xg_demo_state 看（只读，不判分，不要对孩子说你看到了他的操作）。"
                "练习用 practice.py build 生成后，先按 review 对 proofread 中的大题逐问复审歧义，确认无误再用 xg_open_practice 推到学习台。"
                "孩子做完会发来「我做完练习了……（练习编号 p…）」和「学习记录：学习档案/练习记录/<练习编号>.md」：学习台把完整记录直接存进档案并写成这份 MD。"
                "先用 practice.py review <练习编号> --wait 30（等学习台存好，给出评价和 MD 路径），讲评时读那份 MD。"
                "孩子说「我要学 XX」：kg.py locate 找单元，反问一句确认，确认了再用 xg_focus 把学习台带过去。")


def ui_meta(resource, model=True):
    # launchSurface=panel：WorkBuddy 在右侧面板打开（不认识这个字段的 Agent 会忽略，照常显示在对话里）
    return {"ui": {"resourceUri": resource, "visibility": ["model", "app"] if model else ["app"]},
            "workbuddy": {"ui": {"launchSurface": "panel"}}}


WS = {"type": "string", "description": "孩子的工作空间文件夹的绝对路径（里面有「学习档案/」）"}
DEMO_SESSION = {"type": "string", "description": "演示编号 d…"}
ARCH = {"type": "string", "description": "页面认得的学习档案身份（profile.json 的 archiveId），服务先核对，换了档案就不写"}
DEMO_AT = {"type": "number", "description": "推送时间，区分同一演示的不同次推送"}
TOOLS = [
    {"name": "xg_open_demo", "title": "把互动演示推到学习台",
     "description": "直接传 spec 推送画板，或传已生成的 session，二选一。右侧只演示，左侧问一个短问题并等孩子回答。"
                    "kg.py node 的 demoPlan 是 open 时新授一开始就推（judge 先判断，talk 以对话为主）。"
                    "推之前核对 demo[].spec 的类型、初始数值和演示现象是否合这一关和孩子的年级，不合适就改数值或不推。"
                    "孩子理解后用返回的 session 调 xg_clear_demo。不判分，不覆盖练习。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "session": DEMO_SESSION,
                         "spec": {"type": "object", "description": "按 build/demo.md 给 node、title、type 和该类型的参数。question 可省略。"}},
                     "required": ["workspace"]}},
    {"name": "xg_clear_demo", "title": "擦掉这次演示",
     "description": "孩子理解后，传 xg_open_demo 返回的 session。只擦这次演示，重复调用安全，不影响练习和进度。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "session": DEMO_SESSION, "demoAt": DEMO_AT},
                     "required": ["workspace", "session"]}},
    {"name": "xg_demo_state", "title": "看画板现在的样子",
     "description": "只读。返回学习台上这张画板此刻的状态：读数文字、涂了哪几份、滑块和顶点的位置、孩子动了几下（按下到松手算一下）、读数是否已点开。"
                    "用来对照孩子在对话里说的和他在图上做的是否一致，不判分、不改任何记录。不要对孩子说你看到了他的操作。"
                    "学习台没在回话时不等待，直接给最近一次带回来的样子并注明是几秒前的。离线网页没有这项功能。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "session": DEMO_SESSION}, "required": ["workspace", "session"]}},
    {"name": "xg_open_practice", "title": "把练习推到学习台",
     "description": "把一套练习推到右侧的学习台，题目以遮罩弹在闯关地图上（不开新页面）。先用 practice.py build 生成练习，大题按 review 复审无歧义后再传入对应的 session。"
                    "学习台没开着时结果会说，先用 xg_open_map 打开，题目会自动弹出。孩子做完会自动发回结果。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "session": {"type": "string", "description": "练习编号，比如 p202612021030ab12"}},
                     "required": ["workspace", "session"]}},
    {"name": "xg_focus", "title": "把学习台带到要学的那一关",
     "description": "孩子说「我要学 XX」，用 kg.py locate 找到单元、反问一句确认是这个以后调用：把「我在这」挪到那一关（同 learner.py current），"
                    "右侧学习台切到那一册那个单元，从「出发」沿路亮到那一关，标上「从这里开始」。没确认不要调。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS,
                         "node": {"type": "string", "description": "关卡编号：kg.py locate 结果里 start.id"},
                         "chapter": {"type": "string", "description": "请传 kg.py locate 中已确认单元的 chapter，避免共享关卡跳到别的单元"}},
                     "required": ["workspace", "node"]}},
    {"name": "xg_open_map", "title": "在右侧打开学习台",
     "description": "在右侧面板打开孩子的学习台：闯关地图（点亮的关卡、下一关，点一关浮出详情，可以直接把要学的内容发给小高老师），"
                    "推过来的练习也在这里做。一个任务里打开一次就行，之后出题用 xg_open_practice 推过去。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "subject": {"type": "string", "description": "math / physics / chemistry / biology（或中文），不填用正在学的那一科"}},
                     "required": ["workspace"]},
     "_meta": ui_meta(RES_MAP)},
    {"name": "xg_page_data", "title": "页面数据（页面自己用）",
     "description": "右侧页面打开后取数据用，AI 不用调。",
     "inputSchema": {"type": "object", "properties": {"kind": {"type": "string", "enum": ["practice", "practice_page", "demo_page", "map", "archive"]}, "workspace": WS, "archive": ARCH,
                                                      "session": {"type": "string"}, "subject": {"type": "string"}, "demoAt": DEMO_AT,
                                                      "demoState": {"type": "object", "description": "刷新前最后一次画板读数，只用于恢复同一次演示"},
                                                      "page": {"type": "string", "description": "页面自己的版本"},
                                                      "taken": {"type": "array", "items": {"type": "string"},
                                                                "description": "学习台手上还没存好的练习编号（再打开同一套时换新编号）"}},
                     "required": ["kind", "workspace"]},
     "_meta": {"ui": {"visibility": ["app"]}}},
    {"name": "xg_desk_poll", "title": "学习台轮询（页面自己用）",
     "description": "学习台每隔几秒问一次有没有新练习、进度变了没有，AI 不用调。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "page": {"type": "string"}, "archive": ARCH,
                                                      "demoState": {"type": "object", "description": "画板此刻的状态（页面自己带上）"},
                                                      "record": {"type": "object", "description": "刚做完、还没存进档案的一份练习记录（页面自己带上，存好了回 savedRecord）"},
                                                      "claim": {"type": "array", "items": {"type": "string"},
                                                                "description": "归属还没确认的待存记录的练习编号：服务回 claimed（属于这个档案的）"},
                                                      "took": {"type": "array", "items": {"type": "object"},
                                                               "description": "[{session: 这一份作答的编号, at: 它接手的那次推送的时间}]"}},
                     "required": ["workspace"]},
     "_meta": {"ui": {"visibility": ["app"]}}},
    {"name": "xg_log", "title": "诊断日志（页面自己用）",
     "description": "右侧页面把握手、发消息的结果写进诊断日志，AI 不用调。",
     "inputSchema": {"type": "object", "properties": {"page": {"type": "string"}, "workspace": {"type": "string"},
                                                      "lines": {"type": "array", "items": {"type": "string"}}}, "required": ["lines"]},
     "_meta": {"ui": {"visibility": ["app"]}}},
    {"name": "xg_mistake", "title": "错题本（页面自己用）",
     "description": "学习台的错题本里，孩子改错因、把做对过同类题的错题消掉，AI 不用调（AI 用 mistakes.py）。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "archive": ARCH, "action": {"type": "string", "enum": ["cause", "clear"]},
                                                      "id": {"type": "string"}, "cause": {"type": "string"}},
                     "required": ["workspace", "action", "id"]},
     "_meta": {"ui": {"visibility": ["app"]}}},
    {"name": "xg_save_photo", "title": "保存错题照片（页面自己用）",
     "description": "学习台错题本「录入错题」里拍的照片存进学习档案，AI 不用调（录入的消息里会给照片路径）。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "archive": ARCH, "data": {"type": "string", "description": "照片（base64，JPG / PNG）"},
                                                      "thumb": {"type": "string", "description": "卡片上显示的小图（base64 JPG）"}},
                     "required": ["workspace", "data"]},
     "_meta": {"ui": {"visibility": ["app"]}}},
    {"name": "xg_save_practice", "title": "保存练习记录（页面自己用）",
     "description": "右侧练习页做完自动保存逐题记录，AI 不用调。",
     "inputSchema": {"type": "object", "properties": {"workspace": WS, "record": {"type": "object"}}, "required": ["workspace", "record"]},
     "_meta": {"ui": {"visibility": ["app"]}}},
]


class ToolError(Exception):
    pass


def log_dir():
    return os.environ.get("XG_LOG_DIR") or os.path.join(os.path.expanduser("~"), ".xgteacher-self-study", "logs")


def log(line):
    """诊断日志：写不进去也不影响服务。"""
    try:
        d = log_dir()
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "panel-" + datetime.now().strftime("%Y-%m-%d") + ".log"), "a", encoding="utf-8") as f:
            f.write(datetime.now().strftime("%H:%M:%S.%f")[:-3] + "  [服务] " + line + "\n")
    except OSError:
        pass


def brief(args):
    """工具参数只记有什么，不记孩子的答题内容。"""
    out = []
    for k, v in (args or {}).items():
        if k in ("data", "thumb"):
            out.append(f"{k}=<照片 {len(str(v))} 字符>")
        elif k == "record":
            out.append(f"record=<{len(json.dumps(v, ensure_ascii=False))} 字节>")
        elif k == "spec":
            out.append("spec=<演示参数>")
        elif k == "lines":
            out.append(f"lines=<{len(v) if isinstance(v, list) else 0} 行>")
        else:
            out.append(f"{k}={str(v)[:80]}")
    return " ".join(out)


@contextlib.contextmanager
def captured():
    """脚本里的 X.fail 会往标准输出打 JSON 再退出：在 MCP 服务里标准输出是通信线路，必须接住，变成工具错误。"""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            yield buf
    except SystemExit:
        try:
            msg = json.loads(buf.getvalue()).get("error")
        except (ValueError, AttributeError):
            msg = None
        raise ToolError(msg or buf.getvalue().strip() or "出错了")


def learner_at(workspace, allow_new=False):
    if not workspace or not isinstance(workspace, str) or not os.path.isabs(workspace):
        raise ToolError("workspace 要给孩子工作空间文件夹的绝对路径")
    ws = os.path.realpath(workspace)
    if os.path.basename(ws) == "学习档案":
        ws = os.path.dirname(ws)
    lr = X.Learner(ws)
    if not os.path.isdir(lr.dir) and not (allow_new and os.path.isdir(ws)):
        raise ToolError(f"这个文件夹里没有「学习档案/」：{ws}")
    return ws, lr


def practice_spec(lr, session):
    if not isinstance(session, str) or not SESSION_RE.fullmatch(session):
        raise ToolError("练习编号不对（应该像 p202612021030ab12）")
    spec = P.find_spec(lr, session)
    if not spec:
        raise ToolError(f"学习档案里找不到练习 {session}，先用 practice.py build 生成")
    return spec


def pick_subject(lr, subject, last=None):
    if not lr.exists:
        raise ToolError("还没有学习档案：先建档（learner.py init）")
    subs = list(lr.profile.get("subjects", {}).keys())
    if subject:
        with captured():
            s = L.resolve_subject(subject)
        if s not in subs and s not in [t["id"] for t in L.subject_tabs(lr)]:
            raise ToolError(f"档案里还没有{X.SUBJECTS[s]}（已有：{'、'.join(X.SUBJECTS[x] for x in subs)}）")
        return s   # 还没开始、但学习台上有 tab 的科目：只是看看地图
    # 没指定：正在学的那关属于哪科就开哪科，其次是孩子在学习台上最后看的那科
    cur = X.subject_of(lr.progress.get("current") or "")
    return cur if cur in subs else last if last in subs else subs[0]


def text_result(text, structured=None, error=False):
    r = {"content": [{"type": "text", "text": text}]}
    if structured is not None:
        r["structuredContent"] = structured
    if error:
        r["isError"] = True
    return r


def desk_state(lr):
    return X.load_json(os.path.join(lr.dir, DESK_FILE)) or {}


def save_desk(lr, st):
    X.save_json(os.path.join(lr.dir, DESK_FILE), st)


@contextlib.contextmanager
def edit_desk(lr, wait=10.0):
    """改学习台状态（.xg-desk.json）：和存档时改它的 practice.py 用同一把档案锁，进锁后重新读，免得互相盖掉。"""
    try:
        with X.archive_lock(lr, wait):
            st = desk_state(lr)
            yield st
            save_desk(lr, st)
    except X.LockBusy as e:
        raise ToolError(str(e)) from None


def current_page_version():
    return "v" + (U.read_version().get("version") or "")


def note_page(lr, st, version):
    """记下右侧现在显示的页面是哪一版；是旧页面就写进诊断日志。返回是不是旧页面。"""
    stale = version != current_page_version()
    if stale and not (st.get("page") or {}).get("stale"):
        log(f"右侧显示的是旧页面（{version or '1.3.1 或更早'}，技能是 {current_page_version()}）：WorkBuddy 内存里的旧页面，要完全退出 WorkBuddy 再打开")
    st["page"] = {"version": version or None, "stale": stale, "at": time.time()}
    return stale


def page_stale(st):
    """最近一次打开的页面是旧的（上次记下的版本和现在的技能不一样）。"""
    pg = st.get("page") or {}
    return bool(pg) and (pg.get("version") or None) != current_page_version()


def progress_version(lr):
    """进度有没有变：progress.json、records/ 和错题本的修改时间。学习台看到变了就重画地图。"""
    v = 0
    for f in [os.path.join(lr.dir, "progress.json"), lr.records_dir] + [M.book_path(lr, s) for s in M.subjects_with_books(lr)]:
        try:
            v = max(v, os.path.getmtime(f))
        except OSError:
            pass
    return round(v, 3)


def demo_spec(lr, session):
    try:
        return D.load(lr, session)
    except (ValueError, OSError) as e:
        raise ToolError(str(e))


def current_demo(lr):
    d = X.load_json(os.path.join(lr.dir, DEMO_FILE)) or {}
    # 未取走的推送只保留几分钟。已展示的画板由老师主动擦除。
    return d if d.get("delivered") or time.time() - d.get("at", 0) < FOCUS_KEEP else {}


@contextlib.contextmanager
def edit_demo(lr):
    """取图、换图、擦图可能来自不同的 MCP 进程。比较编号和写回必须在同一把锁里。"""
    path = os.path.join(lr.dir, DEMO_FILE)
    with open(path + ".lock", "a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        old = current_demo(lr)
        updated = old.copy()
        yield updated
        if old != updated:
            X.save_json(path, updated)


def open_demo(args):
    if ("spec" in args) == ("session" in args):
        raise ToolError("请传 spec 或 session，二选一")
    ws, lr = learner_at(args.get("workspace"), allow_new="spec" in args)
    st = desk_state(lr)
    session = args.get("session")
    spec = args["spec"] if "spec" in args else demo_spec(lr, session)
    stale = page_stale(st)
    offline = stale or not lr.exists
    try:
        if offline:
            # 兼容已有离线页。直接传参数时只在不能用学习台的情况下生成 HTML。
            page = os.path.join(lr.dir, "讲解演示", session + ".html") if session else None
            if not page or not os.path.isfile(page):
                with captured():
                    built = D.build(lr, spec)
                session, page = built["session"], built["page"]
        elif "spec" in args:
            session = D.prepare(lr, spec)
    except (ValueError, OSError) as e:
        raise ToolError(str(e))
    out = {"kind": "demo", "workspace": ws, "session": session, "title": spec["title"],
           "question": spec.get("question"), "deskOpen": time.time() - st.get("seenAt", 0) < DESK_ALIVE}
    ask = D.interaction_prompt(spec)
    if offline:
        out.update(page=page, deskOpen=False)
        if stale:
            out.update(stalePage=True, tellParent=STALE_TELL)
        return text_result(f"当前学习台无法接收演示，请打开离线画板 {page}。" + ask + "孩子理解后关闭离线画板。", out)
    with edit_demo(lr) as board:
        board.clear()
        board.update(session=session, title=spec["title"], node=spec["node"], at=time.time())
        out["demoAt"] = board["at"]
    msg = "已推送到学习台。" if out["deskOpen"] else "请用 xg_open_map 打开学习台，演示会自动出现。"
    return text_result(msg + ask + f"孩子理解后用 xg_clear_demo 擦掉演示，session 为 {session}。", out)


DEMO_STATE_MAX = 6000     # 画板状态的 JSON 长度上限（涂色下标、滑块值、读数文字）
DEMO_STATE_WAIT = 3       # 学习台正在快速轮询时，读画板最多等几秒，等一次在这之后发出的轮询
DESK_FAST = 6             # 学习台最近一次轮询在这么多秒内，算它正在快速轮询（AI 回复中，每 2.5 秒一次）


def note_demo_state(lr, report):
    """学习台轮询带来的画板状态：只认当前这张图（session 和推送时间都对上），写进 .xg-demo.json。"""
    if not isinstance(report, dict) or not report.get("session") or not isinstance(report.get("state"), dict):
        return
    if len(json.dumps(report["state"], ensure_ascii=False)) > DEMO_STATE_MAX:
        return
    with edit_demo(lr) as board:
        if board.get("session") != report.get("session") or board.get("at") != report.get("at"):
            return
        board["seenAt"] = time.time()
        sent = report.get("sentAt")
        board["sentAt"] = sent / 1000 if isinstance(sent, (int, float)) else board["seenAt"]
        board["state"] = report["state"]


def resume_demo(board, args, spec):
    """只恢复同一次推送的交互参数。题目、原始数值和重置目标始终取原始 spec。"""
    if (not board.get("delivered") or board.get("session") != args.get("session")
            or board.get("at") != args.get("demoAt")):
        return spec
    state = board.get("state")
    local = args.get("demoState")
    if (isinstance(local, dict) and local.get("session") == board["session"] and local.get("at") == board["at"]
            and isinstance(local.get("sentAt"), (int, float)) and local["sentAt"] / 1000 > board.get("sentAt", 0)
            and isinstance(local.get("state"), dict) and len(json.dumps(local["state"], ensure_ascii=False)) <= DEMO_STATE_MAX):
        state = local["state"]
    if not isinstance(state, dict) or state.get("type") != spec["type"]:
        return spec
    return dict(spec, resume={k: state[k] for k in ("values", "moves", "revealed", "points", "shaded",
                                                    "marked", "closed", "flow", "removed") if k in state})


def demo_state(args):
    ws, lr = learner_at(args.get("workspace"))
    session = args.get("session")
    if not isinstance(session, str) or not D.SESSION.fullmatch(session):
        raise ToolError("互动演示编号不对")
    start = time.time()
    board = current_demo(lr)
    # 学习台正在快速轮询（几秒前刚来过）：最多等几秒，拿一次「在这之后发出」的轮询带来的最新样子。
    # 学习台没在快速轮询（WorkBuddy 还没放行页面的调用）时干等也等不来，直接给手上最新的，并说明是几秒前的。
    polling = time.time() - desk_state(lr).get("seenAt", 0) < DESK_FAST
    while (polling and board.get("session") == session and board.get("sentAt", 0) < start - 1
           and time.time() - start < DEMO_STATE_WAIT):
        time.sleep(0.2)
        board = current_demo(lr)
    out = {"kind": "demoState", "workspace": ws, "session": session}
    if board.get("session") != session:
        out["onBoard"] = False
        return text_result("学习台上现在不是这张画板（已经擦掉或换成别的图了）。", out)
    state = board.get("state")
    if not state:
        out.update(onBoard=True, state=None)
        return text_result("学习台还没把这张画板的状态带回来（可能还没打开，或页面是旧版本）。按孩子在对话里说的继续。", out)
    age = round(time.time() - board.get("sentAt", board.get("seenAt", start)), 1)
    out.update(onBoard=True, state=state, ageSeconds=age, fresh=board.get("sentAt", 0) >= start - 1)
    text = f"画板现在：{state.get('text') or '（没有读数）'}。孩子动了 {state.get('moves', 0)} 下"
    if state.get("revealed") is False:
        text += "，读数还盖着（孩子还没点「看结果」）"
    text += "。" if out["fresh"] else f"。这是 {age} 秒前的样子，孩子之后可能又动过；和孩子说的对不上时，以孩子说的为准。"
    return text_result(text + "只用来对照孩子说的，不判分，也不要对孩子说你看到了他的操作。", out)


def playable_spec(lr, session):
    """只在实际发题、取题时核对进度。已开始的作答仍允许存档、补交。"""
    spec = practice_spec(lr, session)
    step = spec.get("step")
    if step in P.UNIT_STEPS:
        with captured():
            _, scope = L.require_unit(lr, spec.get("node"), "reviewed" if step == "review" else "explored")
        if step == "review":
            # 预制卷可能在零进度时生成。已解锁复习，仍不能夹带本单元尚未点亮的关。
            errors = []
            for i, item in enumerate(spec.get("source") or spec["items"], 1):
                P.check_unit_item(item, step, scope, f"第 {i} 题", errors)
            if errors:
                raise ToolError("请按当前已点亮的关卡重新出复习题。" + errors[0])
    return spec


def attempt_page_data(lr, session, taken=None):
    """打开一套练习的页面数据：先给这一次作答定好编号（P.reserve_attempt），页面发的消息、讲评 MD 都用它。"""
    try:
        spec = playable_spec(lr, session)
    except ToolError:
        # 推题后、打开前重新摸底，可能未解锁。撤下失效推送，避免每轮重复取同一套。
        if (desk_state(lr).get("pending") or {}).get("session") == session:
            with edit_desk(lr) as st:
                if (st.get("pending") or {}).get("session") == session:
                    st.pop("pending", None)
        raise
    data = P.page_data(spec)
    try:
        got = P.reserve_attempt(lr, session, taken if isinstance(taken, list) else [])
    except P.SaveBusy:
        raise ToolError("这套练习正在存档，请稍后再打开") from None
    if got != data["session"]:
        data["fileName"] = data["fileName"].replace(data["session"], got)
        data["attemptOf"], data["session"] = data["session"], got
    # 作答记录带着出题档案的身份。以前出的题（原题里没记）就在这个档案里，记成这个档案的
    data.setdefault("archiveId", current_archive(lr))
    return data


def save_record(lr, ws, rec, from_poll=False):
    """页面直接交来的一份完整练习记录 → 学习档案/records/（和 practice.py result 同一套存法）。"""
    if not isinstance(rec, dict) or rec.get("schema") not in P.TRACE_SCHEMAS:
        raise ToolError("这不是练习页的学习记录")
    practice_spec(lr, rec.get("session"))   # 只收这个学习档案里出过的练习
    try:
        with captured():
            out = P.save_trace(lr, rec, lock_wait=3 if from_poll else 10)
    except P.SaveBusy:
        if from_poll:
            raise
        raise ToolError("这套练习正在存档，请稍后再试")
    ev = out["evaluation"]   # save_trace 已经把这套从学习台的待做里去掉了
    return {"session": out["session"], "attemptOf": out.get("attemptOf"), "saved": os.path.relpath(out["saved"], ws), "markdown": os.path.relpath(out["markdown"], ws), "passed": ev.get("passed"),
            "firstTryRate": ev.get("firstTryRate"), "finalRate": ev.get("finalRate"), "repeat": bool(out.get("repeat"))}


def call_tool(name, args):
    """每次调用都在工作区锁里做（和重新建档、AI 跑的脚本互斥），锁里才读档案；页面带着它的档案身份（archive）来的，
    先和现在的档案比，对不上就什么都不写（档案换了：重新建档、换了孩子）。"""
    args = args or {}
    ws = args.get("workspace")
    if name == "xg_log" or not isinstance(ws, str) or not os.path.isabs(ws):
        return _call_tool(name, args)
    try:
        with X.workspace_guard(os.path.realpath(ws), wait=8):
            changed = archive_mismatch(name, args)
            if changed is not None:
                return changed
            if name not in WAIT_OUTSIDE:
                result = _call_tool(name, args)
    except X.LockBusy as e:
        raise ToolError(str(e)) from None
    # 读画板只读文件，还可能等学习台下一次轮询带来新样子：在锁外面等，轮询才能进来写
    if name in WAIT_OUTSIDE:
        result = _call_tool(name, args)
    # 不把常驻面板自身的轮询、资源加载和日志当成使用。
    if name in {"xg_open_map", "xg_focus", "xg_open_demo", "xg_open_practice", "xg_demo_state",
                "xg_clear_demo", "xg_mistake", "xg_save_photo", "xg_save_practice"}:
        X.note_usage(ws)
    return result


WAIT_OUTSIDE = {"xg_demo_state"}   # 只读、会等一会儿的工具：不占工作区锁；同一个服务里另开线程，等的时候照样处理轮询


def current_archive(lr):
    try:
        return X.archive_id(lr) if lr.exists else None
    except X.LockBusy as e:
        raise ToolError(str(e)) from None


def archive_mismatch(name, args):
    """页面说它是档案 A 的（archive），现在这个文件夹里是档案 B：轮询回 archive_changed（学习台换成 B 的，A 的作答留在 A 名下），
    别的调用（取题、存记录、改错题、存照片）直接拒绝。错题本改动和照片一定要带：不带的是旧版本的页面，分不清是哪个孩子的，请它刷新。"""
    want = args.get("archive")
    if not want or not isinstance(want, str):
        if name in ("xg_mistake", "xg_save_photo") and learner_at(args.get("workspace"))[1].exists:
            raise ToolError("这个学习台页面是旧版本，分不清是哪个孩子的档案：没有改动错题本。请关掉学习台重新打开")
        return None
    ws, lr = learner_at(args.get("workspace"))
    cur = current_archive(lr)
    if not cur or cur == want:
        return None
    if name == "xg_desk_poll":
        rec = args.get("record") if isinstance(args.get("record"), dict) else None
        return text_result("学习档案换了", {
            "status": "archive_changed", "archive": cur, "pending": None, "results": {},
            "savedRecord": {"session": rec.get("session"), "startedAt": rec.get("startedAt"), "retry": True,
                            "error": "学习档案换了：这份作答留在原来那个档案名下，没有存进现在的档案"} if rec else None})
    raise ToolError("学习档案已经换了（重新建过档或换了孩子）：这个页面是上一个档案的，没有改动现在的档案。请关掉学习台重新打开")


def record_owner_problem(lr, rec):
    """学习台带来的作答是不是这个档案的：带着别的档案身份、原题属于别的档案、这个档案里根本没出过这套题，都说不清归属。"""
    if not isinstance(rec, dict):
        return None
    cur = current_archive(lr)
    session = rec.get("session")
    spec = P.find_spec(lr, session) if isinstance(session, str) and SESSION_RE.fullmatch(session) else None
    if rec.get("archiveId") and rec["archiveId"] != cur:
        return "这份作答是另一个学习档案出的练习：没有存进现在的档案"
    if spec is not None and spec.get("archiveId") and spec["archiveId"] != cur:
        return "这套练习的原题属于另一个学习档案：没有存"
    if spec is None and isinstance(session, str) and SESSION_RE.fullmatch(session):
        return "这个学习档案里没有出过这套练习：可能是别的档案的作答，没有存"
    return None


def _call_tool(name, args):
    if name == "xg_demo_state":
        return demo_state(args)
    if name == "xg_open_demo":
        return open_demo(args)
    if name == "xg_clear_demo":
        ws, lr = learner_at(args.get("workspace"))
        session = args.get("session")
        if not isinstance(session, str) or not D.SESSION.fullmatch(session):
            raise ToolError("互动演示编号不对")
        with edit_demo(lr) as board:
            if board.get("session") == session and args.get("demoAt", board["at"]) == board["at"]:
                board.clear()
        return text_result("这次演示已擦掉。" if not board else "当前是另一张画板，已保留。",
                           {"kind": "demoCleared", "workspace": ws, "session": session, "cleared": not board})
    if name == "xg_open_practice":
        ws, lr = learner_at(args.get("workspace"))
        spec = playable_spec(lr, args.get("session"))
        n = spec.get("groups") or len(spec.get("items", []))
        with edit_demo(lr) as board:
            board.clear()
        with edit_desk(lr) as st:
            st["pending"] = {"session": spec["session"], "title": spec.get("title"), "node": spec.get("node"), "at": time.time()}
        alive = time.time() - st.get("seenAt", 0) < DESK_ALIVE
        stale = page_stale(st)
        if stale and not alive:
            # 旧页面不会来取推过去的题：别再让 AI 反复打开学习台，先用网页文件
            msg = (f"练习「{spec.get('title')}」已经准备好，但{STALE_TELL}这一次先把 practice.py build 输出的练习网页文件给孩子做"
                   f"（做完点「复制学习记录」粘贴回来，用 practice.py result 读取）。不要再调用 xg_open_map。")
            return text_result(msg, {"kind": "practice", "workspace": ws, "session": spec["session"], "title": spec.get("title"),
                                     "items": n, "deskOpen": False, "stalePage": True, "tellParent": STALE_TELL})
        if alive:
            msg = (f"练习「{spec.get('title')}」（{n} 道题）已经推到学习台，题目会盖在地图上弹出。孩子做完，学习台会把完整记录直接存进档案，并在对话里说"
                   "「我做完练习了……（练习编号 p…）」和学习记录 MD 的路径，收到用 practice.py review <练习编号> --wait 30 读取，讲评时读那份 MD。孩子做题时别催，等消息。")
        else:
            msg = (f"练习「{spec.get('title')}」（{n} 道题）已经准备好，但右侧的学习台现在没开着：请调用 xg_open_map 打开学习台，"
                   "题目会自动弹出（不用再调 xg_open_practice）。孩子做完会自动存档并发回，收到用 practice.py review <练习编号> --wait 30 读取。")
        return text_result(msg, {"kind": "practice", "workspace": ws, "session": spec["session"], "title": spec.get("title"),
                                 "items": n, "deskOpen": alive})
    if name == "xg_focus":
        ws, lr = learner_at(args.get("workspace"))
        node = args.get("node")
        if not isinstance(node, str) or not node:
            raise ToolError("node 要给关卡编号（kg.py locate 结果里的 start.id）")
        subject = X.subject_of(node)
        if subject not in lr.profile.get("subjects", {}):
            raise ToolError(f"档案里还没有这一科：{node}")
        g = X.Graph(subject)
        chapter = args.get("chapter")
        if chapter is not None:
            if not isinstance(chapter, str) or chapter not in g.chapter or node not in g.unit_scope(chapter)["current"]:
                raise ToolError("单元和关卡不匹配，请用 kg.py locate 同一条结果的 chapter 和 start.id")
            ch = g.chapter[chapter]
            b = g.book[ch["book"]]
        else:  # 老调用只有 node
            hit = next(((b, ch) for b in g.books for ch in (g.book_map(b["id"]) or {}).get("chapters", [])
                        if any(st["id"] == node for st in ch["stages"])), None)
            if not hit:
                raise ToolError(f"地图上没有这一关：{node}（用 kg.py locate 结果里的 start.id）")
            b, ch = hit
        lr.progress["current"] = node
        lr.progress["currentChapter"] = ch["id"]
        lr.save()
        with captured():
            L.refresh_maps(lr, [subject])
        name_ = g.nodes[node]["name"]
        with edit_demo(lr) as board:
            board.clear()
        with edit_desk(lr) as st:
            st["focus"] = {"node": node, "chapter": ch["id"], "book": b["id"], "at": time.time()}
        alive = time.time() - st.get("seenAt", 0) < DESK_ALIVE
        out = {"kind": "focus", "workspace": ws, "node": node, "name": name_, "book": b["id"], "bookName": b["name"],
               "chapter": ch["id"], "unitName": ch["name"], "deskOpen": alive}
        where = f"{b['name']}《{ch['name']}》的「{name_}」"
        if page_stale(st):
            out.update({"stalePage": True, "tellParent": STALE_TELL})
            return text_result(f"已经把「我在这」挪到{where}。但{STALE_TELL}这一次地图用 learner.py map 生成的网页文件看。", out)
        if alive:
            msg = f"学习台正切到{where}：从「出发」沿路亮到这一关，标着「从这里开始」。接着就从这一关开始讲。"
        else:
            msg = f"已经把「我在这」挪到{where}。右侧学习台没开着：调用 xg_open_map 打开，一打开就会带到这一关。"
        return text_result(msg, out)
    if name == "xg_desk_poll":
        ws, lr = learner_at(args.get("workspace"))
        saved = None
        cur = current_archive(lr)
        took = args.get("took")
        if isinstance(took, list):
            # 同一套没做完时又推了一次，学习台接着用原来那一页：记下这一份作答接手了哪次推送，交卷时把那次推送一起收掉
            for t in took[:5]:
                if isinstance(t, dict) and isinstance(t.get("session"), str) and SESSION_RE.fullmatch(t["session"]) \
                        and isinstance(t.get("at"), (int, float)) and P.find_spec(lr, t["session"]) \
                        and (P.find_spec(lr, t["session"]).get("archiveId") or cur) == cur:
                    try:
                        P.note_took(lr, t["session"], t["at"])
                    except P.SaveBusy:
                        pass   # 下一轮再记
        if "record" in args:
            # 孩子点了「发给小高老师」：完整记录跟着轮询直接存进档案，不靠 AI 从消息里转抄那一长串（很长时最容易抄坏）。
            # 先存（save_trace 会改 .xg-desk.json），再读学习台状态
            rec = args.get("record")
            # session + startedAt 认出是哪一份作答：学习台只拿和这一份对得上的确认告诉练习页「存好了」
            saved = {"session": rec.get("session") if isinstance(rec, dict) else None,
                     "startedAt": rec.get("startedAt") if isinstance(rec, dict) else None}
            owner = record_owner_problem(lr, rec)
            if owner:
                # 归属说不清：不存、不写任何文件；学习台把它放回「归属待确认」，不列在这个孩子的拒收里
                saved.update(error=owner, retry=False, owner="unverified")
            else:
                try:
                    got = save_record(lr, ws, rec, from_poll=True)
                    saved.update(saved=got["saved"], markdown=got["markdown"], savedAs=got["session"])
                except ToolError as e:   # 记录本身有问题（对不上题目、和已存的冲突）：再送也没用
                    saved.update(error=str(e), retry=False)
                except P.SaveBusy as e:  # 同一套正在别处存：学习台过一会儿再送
                    saved.update(error=str(e), retry=True)
                except Exception as e:  # noqa: BLE001  写文件失败之类：学习台留着记录，过一会儿再送，存档接着没做完的步骤
                    log("学习台带来的学习记录没存完：" + traceback.format_exc().replace("\n", " | ")[-400:])
                    saved.update(error=f"存档没做完：{e}", retry=True)
            log(f"学习台带来的学习记录：{saved}")
        try:
            with edit_desk(lr, wait=3) as st:
                st["seenAt"] = time.time()
                if args.get("page"):
                    note_page(lr, st, args.get("page"))
        except ToolError:   # 档案正被别处更新：这一轮只读，下一轮再记
            st = desk_state(lr)
        if "demoState" in args:
            note_demo_state(lr, args.get("demoState"))
        pend = st.get("pending")
        board = current_demo(lr)
        return text_result("ok", {"pending": pend if pend and P.find_spec(lr, pend.get("session")) else None,
                                  "demo": board if board and not board.get("delivered") else None,
                                  "demoSession": board.get("session"), "demoAt": board.get("at"),
                                  "progressVersion": progress_version(lr),
                                  # AI 刚用 xg_focus 指的那一关：学习台切过去、播引导动效（同一个 at 只播一次）
                                  "focus": st.get("focus") if time.time() - (st.get("focus") or {}).get("at", 0) < FOCUS_KEEP else None,
                                  # 最近批改完的几套：学习台用来给「批改中」收尾（没过就停转提示，过了等星星）
                                  "results": {k: {"node": v.get("node"), "passed": v.get("passed"), "at": v.get("at")}
                                              for k, v in (st.get("results") or {}).items() if time.time() - v.get("at", 0) < 600},
                                  "savedRecord": saved,
                                  "archive": cur,
                                  # 1.7.0 中间版本不分档案的旧待存队列：只认领这个档案里出过的练习，别的留在原处
                                  "claimed": [x for x in (args.get("claim") or [])[:50]
                                              if isinstance(x, str) and SESSION_RE.fullmatch(x) and P.find_spec(lr, x)]
                                  if isinstance(args.get("claim"), list) else None})
    if name == "xg_open_map":
        ws, lr = learner_at(args.get("workspace"))
        subject = pick_subject(lr, args.get("subject"), desk_state(lr).get("subject"))
        msg = (f"{X.SUBJECTS[subject]}学习台已经在右侧打开（闯关地图）。孩子点一关会浮出详情，点「发给小高老师」，选好的学习内容会直接发到对话里。"
               "之后出题用 xg_open_practice 推到这里，不用再开新页面；进度变了地图会自己刷新。")
        out = {"kind": "map", "workspace": ws, "subject": subject}
        if page_stale(desk_state(lr)):
            # 上一次打开时右边是旧页面：这次多半还是（WorkBuddy 没完全退出过）
            msg += "注意：上一次打开时" + STALE_TELL + "家长重开以前，地图用 learner.py map 生成的网页文件看，练习用网页文件做。"
            out.update({"stalePage": True, "tellParent": STALE_TELL})
        return text_result(msg, out)
    if name == "xg_page_data":
        ws, lr = learner_at(args.get("workspace"))
        if args.get("kind") == "archive":   # 只问现在是哪个档案（带着 archive 来，对不上前面就报错了）
            return text_result("学习档案身份", {"archive": current_archive(lr)})
        if args.get("kind") == "practice":
            data = attempt_page_data(lr, args.get("session"), args.get("taken"))
        elif args.get("kind") == "demo_page":
            session = args.get("session")
            spec = demo_spec(lr, session)
            with captured():
                html = D.render(resume_demo(current_demo(lr), args, spec))
            # 渲染期间也可能收到擦图或换图请求。旧版客户端不传 demoAt，仍可直接取页。
            with edit_demo(lr) as board:
                matches = board.get("session") == session
                if "demoAt" in args and (not matches or board["at"] != args["demoAt"]):
                    raise ToolError("这次演示已被擦掉或替换，请重新轮询")
                if matches:
                    board["delivered"] = True
            return text_result("ok", {"html": html, "session": session, "title": spec["title"]})
        elif args.get("kind") == "practice_page":
            # 学习台里做题：整页练习（题目打包进页面），学习台放进遮罩里的 iframe
            # 每次打开都定一个这次作答的编号：第一次用原编号；交过、别的窗口开着、学习台手上有没存好的（taken），
            # 就用 <原编号>-2、-3…。两份作答的消息、记录、讲评 MD、学习台确认各归各的
            data = attempt_page_data(lr, args.get("session"), args.get("taken"))
            boot = ("window.XG_DESK = true; window.XG_PRACTICE = " + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + ";")
            tpl = X.read_text(os.path.join(X.ASSETS_DIR, "practice", "practice.html"))
            return text_result("ok", {"html": X.fill_page(tpl, XG_PRACTICE=boot), "session": data["session"]})
        elif args.get("kind") == "map":
            subject = pick_subject(lr, args.get("subject"), desk_state(lr).get("subject"))
            with captured():
                data = L.map_data(lr, subject)
            data.pop("bg", None)   # 背景图随页面模板给（window.XG_BG），不重复传
            try:
                data["archive"] = X.archive_id(lr)   # 学习台按档案身份分开存没存好的作答（不按文件夹路径）
            except X.LockBusy as e:
                raise ToolError(str(e)) from None
            data["archiveBinding"] = 1   # 这个服务会核对页面带来的档案身份（新旧页面混用时页面据此判断）
            with edit_desk(lr) as st:
                st["subject"] = subject   # 记住孩子最后看的科目（切 tab 也会记）
                note_page(lr, st, args.get("page"))
        else:
            raise ToolError("kind 只能是 practice、practice_page、demo_page 或 map")
        return text_result("ok", {"data": data})
    if name == "xg_log":
        lines = args.get("lines") if isinstance(args.get("lines"), list) else []
        page = re.sub(r"[^\w-]", "", str(args.get("page") or "page"))[:20]
        for ln in lines[:400]:
            log(f"[页面 {page}] " + str(ln).replace("\n", " ")[:500])
        return text_result("ok", {"logged": min(len(lines), 400)})
    if name == "xg_save_practice":
        ws, lr = learner_at(args.get("workspace"))
        out = save_record(lr, ws, args.get("record"))
        return text_result(f"学习记录已保存：{out['saved']}", out)
    if name == "xg_save_photo":
        ws, lr = learner_at(args.get("workspace"))
        try:
            got = M.save_photo(lr, args.get("data"), args.get("thumb"))
        except ValueError as e:
            raise ToolError(str(e))
        return text_result("照片已保存：" + got["path"], {"path": got["path"], "abs": got["abs"]})
    if name == "xg_mistake":
        ws, lr = learner_at(args.get("workspace"))
        try:
            with captured():
                if args.get("action") == "cause":
                    it = M.set_cause(lr, str(args.get("id")), args.get("cause"), by="child")
                elif args.get("action") == "clear":
                    it = M.clear(lr, str(args.get("id")))
                else:
                    raise ToolError("action 只能是 cause 或 clear")
                M.refresh(lr)
        except ValueError as e:
            raise ToolError(str(e))
        return text_result("ok", {"id": it["id"], "status": it["status"], "cause": it.get("cause")})
    raise ToolError(f"没有这个工具：{name}")


def resource_html(uri):
    # 老地址（不带版本）也认：WorkBuddy 可能还拿着之前的工具列表
    uri = {"ui://xgteacher/practice": RES_PRACTICE, "ui://xgteacher/map": RES_MAP}.get(uri, uri)
    if uri == RES_PRACTICE:
        tpl = X.read_text(os.path.join(X.ASSETS_DIR, "practice", "practice.html"))
        return X.fill_page(tpl)
    if uri == RES_MAP:
        tpl = X.read_text(os.path.join(X.ASSETS_DIR, "map", "map.html"))
        # 背景图随页面给（window.XG_BG），地图数据由 xg_page_data 给
        return X.fill_page(tpl, XG_BOOT="window.XG_BG = " + json.dumps(X.map_backgrounds()) + ";")
    return None


RESOURCES = [
    {"uri": RES_PRACTICE, "name": "xgteacher-practice", "title": "小高老师 · 闯关练习", "mimeType": UI_MIME,
     "description": "练习网页（题目由 xg_page_data 给）"},
    {"uri": RES_MAP, "name": "xgteacher-map", "title": "小高老师 · 闯关地图", "mimeType": UI_MIME,
     "description": "闯关地图（地图数据由 xg_page_data 给）"},
]
RES_META = {"ui": {"prefersBorder": False, "permissions": {"clipboardWrite": {}}}}


def capabilities():
    return {"tools": {"listChanged": False}, "resources": {"listChanged": False, "subscribe": False},
            "extensions": {UI_EXT: {}}}


def server_info():
    return {"name": NAME, "title": "小高老师 · AI 自学", "version": U.read_version().get("version", "0")}


def handle(msg):
    """处理一条 JSON-RPC 请求，返回 result（dict）；通知返回 None。出错抛 RpcError。"""
    method, params = msg.get("method"), msg.get("params") or {}
    if method == "initialize":
        want = params.get("protocolVersion")
        return {"protocolVersion": want if want in VERSIONS else VERSIONS[0], "capabilities": capabilities(),
                "serverInfo": server_info(), "instructions": INSTRUCTIONS}
    if method == "server/discover":
        return {"supportedVersions": VERSIONS, "capabilities": capabilities(), "serverInfo": server_info(), "instructions": INSTRUCTIONS}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        try:
            return call_tool(params.get("name"), params.get("arguments"))
        except ToolError as e:
            return text_result(str(e), error=True)
    if method == "resources/list":
        return {"resources": RESOURCES}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        uri = params.get("uri")
        html = resource_html(uri)
        if html is None:
            raise RpcError(-32002, f"没有这个页面：{uri}")
        return {"contents": [{"uri": uri, "mimeType": UI_MIME, "text": html, "_meta": RES_META}]}
    if method == "prompts/list":
        return {"prompts": []}
    if method in ("logging/setLevel",):
        return {}
    raise RpcError(-32601, f"不支持：{method}")


class RpcError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def serve():
    log(f"服务启动：版本 {server_info()['version']}，Python {sys.version.split()[0]}，pid {os.getpid()}")
    wire = sys.stdout.buffer
    sys.stdout = sys.stderr   # 任何零散 print 都去标准错误，通信线路只走 JSON-RPC
    lock, waiting = threading.Lock(), []

    def send(out):
        with lock:
            wire.write(json.dumps(out, ensure_ascii=False).encode("utf-8") + b"\n")
            wire.flush()

    for raw in sys.stdin.buffer:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line.decode("utf-8"))
        except ValueError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "不是 JSON"}})
            continue
        if not isinstance(msg, dict) or "method" not in msg:
            continue   # 回复或者乱码：服务端不发请求，忽略
        if "id" not in msg:
            log(f"通知 {msg.get('method')}")
            continue   # 通知（notifications/initialized、cancelled…）不用回
        params = msg.get("params") or {}
        if msg.get("method") == "tools/call" and params.get("name") in WAIT_OUTSIDE:
            # 读画板最多等几秒：另开线程回，这几秒里学习台的轮询（带着新画板状态）照样处理，不排在它后面
            t = threading.Thread(target=lambda m=msg: send(respond(m)), daemon=True)
            t.start()
            waiting.append(t)
            waiting[:] = [x for x in waiting if x.is_alive()]
            continue
        send(respond(msg))
    for t in waiting:
        t.join(timeout=DEMO_STATE_WAIT + 5)


def respond(msg):
    """一条请求的 JSON-RPC 回复（带 id）。"""
    method, params, t0 = msg.get("method"), msg.get("params") or {}, time.time()
    what = method + (f" {params.get('name')} {brief(params.get('arguments'))}" if method == "tools/call" else
                     f" {params.get('uri')}" if method == "resources/read" else "")
    quiet = method == "tools/call" and params.get("name") in ("xg_log", "xg_desk_poll")   # 轮询、日志本身不记，免得刷屏
    if not quiet:
        log(f"→ {what}" + (f"（客户端 {json.dumps(params.get('clientInfo'), ensure_ascii=False)[:120]}，"
                            f"能力 {','.join((params.get('capabilities') or {}).keys())}）" if method == "initialize" else ""))
    try:
        out = {"jsonrpc": "2.0", "id": msg["id"], "result": handle(msg)}
        res = out["result"]
        if method == "tools/call" and res.get("isError"):
            log(f"✗ {params.get('name')} 工具报错：{res['content'][0]['text'][:200]}")
        elif not quiet:
            log(f"✓ {method} {int((time.time() - t0) * 1000)}ms")
    except RpcError as e:
        log(f"✗ {what}：{e}")
        out = {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": e.code, "message": str(e)}}
    except Exception as e:  # noqa: BLE001
        traceback.print_exc(file=sys.stderr)
        log(f"✗ {what} 内部错误：{e!r}")
        out = {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32603, "message": f"内部错误：{e}"}}
    return out


def selftest():
    """不连 Agent，自己把握手、工具列表、两个页面模板跑一遍。"""
    X.utf8_stdout()
    init = handle({"method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {"extensions": {UI_EXT: {"mimeTypes": [UI_MIME]}}}}})
    names = [t["name"] for t in handle({"method": "tools/list"})["tools"]]
    pages = {r["uri"]: len(handle({"method": "resources/read", "params": {"uri": r["uri"]}})["contents"][0]["text"]) for r in RESOURCES}
    X.emit({"ok": True, "server": init["serverInfo"], "protocol": init["protocolVersion"], "tools": names, "pageBytes": pages})


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        serve()
