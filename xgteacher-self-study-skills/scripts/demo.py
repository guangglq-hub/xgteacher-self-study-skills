"""生成能在浏览器和学习台中拖动的讲解演示。只保存参数和静态网页，不写答题、星星或错题记录。"""
import argparse
import json
import math
import os
import re
import secrets
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xglib as X  # noqa: E402

SESSION = re.compile(r"d[0-9a-f]{16}")
FIELDS = {
    "fraction": {"parts", "shade", "shape", "compare", "lock"},
    "array": {"rows", "cols"},
    "numberline": {"from", "to", "start", "end"},
    "motion": {"from", "to", "frames", "tick"},
    "rectangle": {"w", "h", "show", "keep"},
    "series": {"xLabel", "yLabel", "points", "mode", "index"},
    "clock": {"h", "m", "span", "step"},
    "groups": {"mode", "groups", "each", "total"},
    "counters": {"mode", "count", "n"},
    "bars": {"rows", "unit", "max", "step"},
    "function": {"form", "params", "fixed", "trace", "from", "to", "ymin", "ymax"},
    "triangle": {"points", "show"},
    "steps": {"items", "layout", "index"},
    "lever": {"left", "right", "fixed"},
    "circuit": {"layout", "bulbs", "branchSwitch", "closed", "flow"},
}
LEVER_FIXED = ("leftWeight", "leftArm", "rightWeight", "rightArm")
COMMON = {"node", "type", "title", "question", "hide"}
# 函数图像每种形式的参数：范围和步长与画板上的滑块一致
FN_PARAMS = {
    "linear": {"k": (-5, 5, 0.5), "b": (-10, 10, 1)},
    "quadratic": {"a": (-3, 3, 0.5), "b": (-6, 6, 1), "c": (-10, 10, 1)},
    "inverse": {"k": (-12, 12, 1)},
}


def text(obj, key, limit):
    s = obj.get(key)
    if not isinstance(s, str) or not s.strip() or len(s) > limit:
        raise ValueError(f"{key} 请写 1–{limit} 个字")
    return s


def validate(spec):
    if not isinstance(spec, dict):
        raise ValueError("演示要写成 JSON 对象")
    kind = text(spec, "type", 16)
    if kind not in FIELDS:
        raise ValueError("type 可用 " + " / ".join(FIELDS))
    unexpected = spec.keys() - FIELDS[kind] - COMMON
    if unexpected:
        raise ValueError("这个演示不用这些字段：" + "、".join(sorted(unexpected)))
    text(spec, "title", 36)
    if "question" in spec:
        text(spec, "question", 70)
    if "hide" in spec and type(spec["hide"]) is not bool:
        raise ValueError("hide 写 true（先猜后看，读数先盖住）或 false")
    node = text(spec, "node", 80)
    subject = X.subject_of(node)
    if subject not in X.SUBJECTS or X.Graph(subject).nodes.get(node, {}).get("kind") not in ("concept", "skill"):
        raise ValueError("node 要写图谱中的知识点编号")

    def integer(key, low, high, obj=spec):
        n = obj.get(key)
        if type(n) is not int or n < low or n > high:
            raise ValueError(f"{key} 要用 {low} 到 {high} 之间的整数")
        return n

    def option(key, values):
        if key in spec and spec[key] not in values:
            raise ValueError(f"{key} 可用 " + " / ".join(values))

    if kind == "fraction":
        integer("shade", 0, integer("parts", 2, 24))
        option("shape", ("circle", "bar"))
        if "compare" in spec:
            other = spec["compare"]
            if not isinstance(other, dict) or set(other) != {"parts", "shade"}:
                raise ValueError("compare 写第二个分数：{\"parts\": 总份数, \"shade\": 涂几份}")
            integer("shade", 0, integer("parts", 2, 24, other), other)
        option("lock", ("first", "second"))
        if "lock" in spec and "compare" not in spec:
            raise ValueError("lock（把一个图锁成参考图）只在并排比大小 compare 时用")
    elif kind == "array":
        integer("rows", 1, 10)
        integer("cols", 1, 10)
    elif kind in ("numberline", "motion"):
        a, b = integer("from", -100, 100), integer("to", -100, 100)
        if not 2 <= b - a <= 20:
            raise ValueError("数轴右端比左端大 2 到 20")
        if kind == "numberline":
            integer("start", a, b)
            integer("end", a, b)
        else:
            frames = spec.get("frames")
            if not isinstance(frames, list) or not 2 <= len(frames) <= 12:
                raise ValueError("frames 要给 2–12 组时间和位置")
            last = -1
            for frame in frames:
                if not isinstance(frame, dict) or set(frame) != {"t", "p", "q"}:
                    raise ValueError("每组写时间 t 和两个动点的位置 p、q")
                last = integer("t", last + 1, 0 if last < 0 else 120, frame)
                integer("p", a, b, frame)
                integer("q", a, b, frame)
            if "tick" in spec:
                integer("tick", 0, last * 10)
    elif kind == "rectangle":
        w, h = integer("w", 1, 12), integer("h", 1, 12)
        option("show", ("area", "perimeter", "both"))
        option("keep", ("perimeter", "area"))
        if spec.get("keep") == "perimeter" and not 3 <= w + h <= 23:
            raise ValueError("周长不变时，横边加竖边要在 3 到 23 之间，才有别的长方形可以变")
        if spec.get("keep") == "area" and sum(1 for d in range(1, 13) if w * h % d == 0 and w * h // d <= 12) < 2:
            raise ValueError("面积不变时，这个面积在 12×12 的方格里只能摆出一种长方形，换一个面积")
    elif kind == "clock":
        integer("h", 1, 12)
        integer("m", 0, 59)
        step = integer("step", 1, 5) if "step" in spec else 5
        if step not in (1, 5):
            raise ValueError("step 写 1（每格 1 分钟）或 5（每格 5 分钟）")
        span = integer("span", step, 720) if "span" in spec else 120
        if span % step:
            raise ValueError("span（最多经过几分钟）要是 step 的整数倍")
    elif kind == "groups":
        option("mode", ("multiply", "add", "divide"))
        integer("groups", 1, 10)
        if spec.get("mode") == "divide":
            integer("total", 1, 60)
            if "each" in spec:
                raise ValueError("平均分（divide）给 total 和 groups，不用 each")
        else:
            integer("each", 1, 10)
            if "total" in spec:
                raise ValueError("total 只在平均分（divide）时用")
    elif kind == "counters":
        option("mode", ("take", "add"))
        count = integer("count", 1, 20)
        top = 20 - count if spec.get("mode") == "add" else count
        if top < 1:
            raise ValueError("再来几个（add）时 count 要小于 20")
        if "n" in spec:
            integer("n", 0, top)
    elif kind == "bars":
        rows = spec.get("rows")
        if not isinstance(rows, list) or not 2 <= len(rows) <= 4:
            raise ValueError("rows 要给 2–4 条线段")
        for row in rows:
            if not isinstance(row, dict) or row.keys() - {"label", "value", "move", "parts"} or not {"label", "value"} <= row.keys():
                raise ValueError("每条线段写 label、value，可选 move（能拖）、parts（平均分几段）")
            text(row, "label", 6)
            integer("value", 1, 1000, row)
            if "move" in row and type(row["move"]) is not bool:
                raise ValueError("move 写 true 或 false")
            if "parts" in row:
                integer("parts", 2, 12, row)
        if not any(row.get("move") for row in rows):
            raise ValueError("至少一条线段写 move: true，孩子才有东西可拖")
        top = max(row["value"] for row in rows)
        if "max" in spec:
            integer("max", top, 1000)
        elif top > 500:
            raise ValueError("数值超过 500 时请写 max（横轴最长到多少，不超过 1000）")
        if "step" in spec:
            integer("step", 1, 100)
        if "unit" in spec:
            text(spec, "unit", 4)
    elif kind == "function":
        option("form", tuple(FN_PARAMS))
        form = spec.get("form")
        if form is None:
            raise ValueError("form 可用 " + " / ".join(FN_PARAMS))
        params = spec.get("params")
        if not isinstance(params, dict) or set(params) != set(FN_PARAMS[form]):
            raise ValueError(f"{form} 的 params 要写 " + "、".join(FN_PARAMS[form]))
        for key, (low, high, step) in FN_PARAMS[form].items():
            n = params[key]
            if type(n) not in (int, float) or not low <= n <= high or abs(round((n - low) / step) * step + low - n) > 1e-9:
                raise ValueError(f"{key} 要在 {low} 到 {high} 之间，每格 {step}")
        fixed = spec.get("fixed", [])
        if not isinstance(fixed, list) or not set(fixed) <= set(FN_PARAMS[form]) or len(set(fixed)) == len(FN_PARAMS[form]) and "trace" not in spec:
            raise ValueError("fixed 列出不给滑块的参数，至少留一个能拖的参数，或者给 trace")
        lo, hi = integer("from", -50, 50) if "from" in spec else -10, integer("to", -50, 50) if "to" in spec else 10
        if not 4 <= hi - lo <= 60:
            raise ValueError("横轴右端比左端大 4 到 60")
        ylo, yhi = integer("ymin", -100, 100) if "ymin" in spec else lo, integer("ymax", -100, 100) if "ymax" in spec else hi
        if not 4 <= yhi - ylo <= 120:
            raise ValueError("纵轴上端比下端大 4 到 120")
        if "trace" in spec:
            integer("trace", lo, hi)
    elif kind == "triangle":
        points = spec.get("points")
        if not isinstance(points, list) or len(points) != 3:
            raise ValueError("points 写三个顶点 A、B、C，比如 [[1,1],[9,1],[4,6]]")
        for p in points:
            if not isinstance(p, list) or len(p) != 2 or any(type(v) is not int for v in p) or not (0 <= p[0] <= 12 and 0 <= p[1] <= 8):
                raise ValueError("每个顶点写 [x, y]，x 是 0–12、y 是 0–8 的整数")
        (ax, ay), (bx, by), (cx, cy) = points
        if (bx - ax) * (cy - ay) - (cx - ax) * (by - ay) == 0:
            raise ValueError("三个顶点不能在一条直线上")
        show = spec.get("show", ["angles"])
        if not isinstance(show, list) or not show or not set(show) <= {"angles", "sides", "area"} or len(set(show)) != len(show):
            raise ValueError("show 从 angles、sides、area 里选，至少一项")
    elif kind == "steps":
        items = spec.get("items")
        if not isinstance(items, list) or not 2 <= len(items) <= 8:
            raise ValueError("items 要给 2–8 步")
        for it in items:
            if not isinstance(it, dict) or it.keys() - {"label", "note"} or "label" not in it:
                raise ValueError("每一步写 label（10 字以内），可选 note（说明，60 字以内）")
            text(it, "label", 10)
            if "note" in it:
                text(it, "note", 60)
        option("layout", ("line", "cycle"))
        if "index" in spec:
            integer("index", 1, len(items))
    elif kind == "lever":
        for side in ("left", "right"):
            arm = spec.get(side)
            if not isinstance(arm, dict) or set(arm) != {"weight", "arm"}:
                raise ValueError(f"{side} 写 {{\"weight\": 几个钩码, \"arm\": 挂在第几格}}")
            integer("weight", 1, 10, arm)
            integer("arm", 1, 10, arm)
        fixed = spec.get("fixed", [])
        if (not isinstance(fixed, list) or not set(fixed) <= set(LEVER_FIXED) or len(set(fixed)) != len(fixed)
                or len(fixed) == len(LEVER_FIXED)):
            raise ValueError("fixed 从 " + "、".join(LEVER_FIXED) + " 里选，至少留一个能动的")
    elif kind == "circuit":
        option("layout", ("series", "parallel"))
        integer("bulbs", 1, 3)
        for key in ("branchSwitch", "closed", "flow"):
            if key in spec and type(spec[key]) is not bool:
                raise ValueError(f"{key} 写 true 或 false")
        if spec.get("branchSwitch") and spec.get("layout") != "parallel":
            raise ValueError("branchSwitch（每条支路一个开关）只用在并联 parallel")
    else:
        text(spec, "xLabel", 12)
        text(spec, "yLabel", 12)
        option("mode", ("line", "bar"))
        points = spec.get("points")
        if not isinstance(points, list) or not 2 <= len(points) <= 40:
            raise ValueError("points 要给 2–40 组数据")
        if "index" in spec:
            integer("index", 0, len(points) - 1)
        for i, point in enumerate(points):
            if not isinstance(point, dict) or point.keys() - {"x", "y", "note"}:
                raise ValueError("每组数据只写 x、y 和可选的 note")
            for key in ("x", "y"):
                n = point.get(key)
                if (type(n) not in (int, float) or abs(n) > 100000 or not math.isfinite(n)
                        or n != round(n, 3)):
                    raise ValueError(f"第 {i+1} 组 {key} 要用绝对值不超过 100000 的数，最多三位小数")
            if i and point["x"] <= points[i - 1]["x"]:
                raise ValueError("各组的 x 要严格递增")
            if "note" in point:
                text(point, "note", 48)


def render(spec):
    tpl = X.read_text(os.path.join(X.ASSETS_DIR, "demo", "demo.html"))
    # 观察问题只给对话中的 Agent。旧版参数重开时也不要把问题带进画板。
    board = {k: v for k, v in spec.items() if k != "question"}
    data = json.dumps(board, ensure_ascii=True, allow_nan=False).replace("<", r"\u003c")
    return X.fill_page(tpl, XG_DEMO="window.XG_DEMO = " + data + ";")


def load(lr, session):
    if not isinstance(session, str) or not SESSION.fullmatch(session):
        raise ValueError("互动演示编号不对")
    spec = X.load_json(os.path.join(lr.dir, "讲解演示", session + ".json"))
    if spec is None:
        raise ValueError("找不到互动演示，请先用 demo.py build 生成")
    validate(spec)
    return spec


def prepare(lr, spec):
    """面板按需渲染，这里只校验并保存参数。"""
    validate(spec)
    session = "d" + secrets.token_hex(8)
    X.save_json(os.path.join(lr.dir, "讲解演示", session + ".json"), spec)
    return session


ACTIONS = {
    "clock": "拖分针，让时间往后走",
    "triangle": "拖三角形的顶点",
    "steps": "点下一块方块，一步一步往下看",
    "lever": "拖钩码挂的位置，或用滑块改钩码个数",
    "circuit": "点开关合上或断开，点灯泡把它拧下来或装回去",
}


def interaction_prompt(spec):
    if spec["type"] == "fraction":
        shape = "纸带" if spec.get("shape") == "bar" else "圆饼"
        action = f"直接点{shape}上的任意一份涂色，再点擦掉，也可以划过多份"
        if "compare" in spec:
            if spec.get("lock"):
                names = ("上面", "下面") if spec.get("shape") == "bar" else ("左边", "右边")
                ref, own = names if spec["lock"] == "first" else names[::-1]
                action += f"。{ref}的图是参考图，锁住了不能改，只在{own}的图上涂"
            else:
                action += "，两个图都能涂"
    elif spec["type"] == "circuit":
        action = ACTIONS["circuit"]
        if spec.get("flow") is False:
            action += "。电流方向的小三角先关着：先请孩子说电流从哪里出发、往哪边走，再让他打开下面的「电流方向」开关看"
        else:
            action += "，下面的「电流方向」开关能关掉流动的小三角"
    elif spec["type"] == "counters":
        action = "直接点圆片，点一个划掉一个，再点一次放回来" if spec.get("mode") != "add" else "点空格放进一个圆片，再点一次拿走"
    else:
        action = ACTIONS.get(spec["type"], "拖动图形或滑块试一试")
    ask = f"请在左侧对话里让孩子{action}，只问一个短问题，等孩子回答。"
    if spec.get("hide"):
        ask += "读数先盖着：先请孩子在对话里说出猜想，再让他点「看结果」核对。"
    return ask


def build(lr, spec):
    session = prepare(lr, spec)
    base = os.path.join(os.path.abspath(lr.dir), "讲解演示", session)
    html = render(spec)
    with open(base + ".html", "w", encoding="utf-8") as f:
        f.write(html)
    return {"ok": True, "session": session, "page": base + ".html", "question": spec.get("question"),
            "panel": {"tool": "xg_open_demo",
                      "args": {"workspace": os.path.dirname(os.path.abspath(lr.dir)), "session": session}},
            "next": "右侧只展示图。" + interaction_prompt(spec) + "演示不评分。"}


def main():
    X.utf8_stdout()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build"])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file")
    source.add_argument("--json")
    parser.add_argument("--home")
    args = parser.parse_args()
    try:
        spec = X.read_json(args.file) if args.file else json.loads(args.json)
        X.emit(build(X.Learner(args.home), spec))
    except (OSError, ValueError) as e:
        X.fail(str(e))


if __name__ == "__main__":
    main()
