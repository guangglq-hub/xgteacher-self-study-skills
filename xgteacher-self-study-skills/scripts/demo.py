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
    "fraction": {"parts", "shade", "shape"},
    "array": {"rows", "cols"},
    "numberline": {"from", "to", "start", "end"},
    "motion": {"from", "to", "frames", "tick"},
    "rectangle": {"w", "h", "show"},
    "series": {"xLabel", "yLabel", "points", "mode", "index"},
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
    unexpected = spec.keys() - FIELDS[kind] - {"node", "type", "title", "question"}
    if unexpected:
        raise ValueError("这个演示不用这些字段：" + "、".join(sorted(unexpected)))
    text(spec, "title", 36)
    if "question" in spec:
        text(spec, "question", 70)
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
        integer("w", 1, 12)
        integer("h", 1, 12)
        option("show", ("area", "perimeter", "both"))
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


def interaction_prompt(spec):
    if spec["type"] == "fraction":
        shape = "纸带" if spec.get("shape") == "bar" else "圆饼"
        action = f"直接点{shape}上的任意一份涂色，再点擦掉，也可以划过多份"
    else:
        action = "拖动图形或滑块试一试"
    return f"请在左侧对话里让孩子{action}，只问一个短问题，等孩子回答。"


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
