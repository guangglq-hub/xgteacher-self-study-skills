"""出题质量检查：题意是否明确、图文是否一致、图有没有泄露答案、自画图会不会被裁掉。

practice.py build 会调用 check_items(spec)，返回 (errors, warnings)：
- errors：一定是错的，必须改好才生成网页（例如图下方印着的算式就是正确选项）。
- warnings：很可能有问题，AI 要逐条看一遍，确认没问题再把网页给孩子。
"""
import ast
from fractions import Fraction
from math import isqrt
import re

# 和 assets/common/visuals.js 保持一致：这些组件默认在图下方印一行算式或分数
FORMULA_VISUALS = {"fraction", "array", "groups", "counters"}
# 这些组件的排法跟栏宽、数量有关（线段图总是上下排；分组超过 4 组换行；点阵、计数按行排），题干不能用左右指代
REFLOW_VISUALS = {"bars", "groups", "array", "counters"}
LEFT_RIGHT = re.compile(r"左边|右边|左侧|右侧|左面|右面|左上|右上|左下|右下|最左|最右|靠左|靠右")
CN_NUM = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def _int(v, d, lo, hi):
    try:
        v = round(float(v))
    except (TypeError, ValueError):
        v = d
    return max(lo, min(hi, v))


def caption(v):
    """组件在图下方印出来的那行字（和 visuals.js 一致）；不印字时返回 None。"""
    if not isinstance(v, dict) or v.get("label") is False:
        return None
    t, hide = v.get("type"), v.get("showAnswer") is False
    if t == "fraction":
        parts = _int(v.get("parts"), 4, 1, 24)
        return f"{_int(v.get('shade'), 1, 0, parts)}/{parts}"
    if t == "array":
        r, c = _int(v.get("rows"), 3, 1, 10), _int(v.get("cols"), 4, 1, 12)
        return f"{r} × {c} = " + ("?" if hide else str(r * c))
    if t == "groups":
        g, e = _int(v.get("groups"), 3, 1, 8), _int(v.get("each"), 4, 0, 12)
        mode = v.get("mode")
        if mode == "add":
            return " + ".join([str(e)] * g) + " = " + ("?" if hide else str(g * e))
        if mode == "divide":
            return f"{g * e} ÷ {g} = " + ("?" if hide else str(e))
        return f"{g} × {e} = " + ("?" if hide else str(g * e))
    if t == "counters":
        count = _int(v.get("count"), 8, 0, 30)
        take = _int(v.get("take"), 0, 0, count)
        add = _int(v.get("add"), 0, 0, 20)
        if take:
            return f"{count} − {take} = " + ("?" if hide else str(count - take))
        if add:
            return f"{count} + {add} = " + ("?" if hide else str(count + add))
        return str(count)
    return None


def norm(s):
    """比较用：去空白，全角转半角，乘号、减号写法统一。"""
    s = str(s)
    s = "".join(chr(ord(ch) - 0xFEE0) if "！" <= ch <= "～" else ch for ch in s)
    s = re.sub(r"\s+", "", s)
    s = s.replace("x", "×").replace("X", "×").replace("*", "×").replace("−", "-").replace("－", "-").replace("（", "(").replace("）", ")")
    return s


def correct_texts(it):
    """这道题的正确答案文字（可能有几种写法）。"""
    t, ans = it.get("type"), it.get("answer")
    opts = it.get("options") or []
    if t == "choice" and isinstance(ans, int) and 0 <= ans < len(opts):
        return [str(opts[ans])]
    if t == "multi" and isinstance(ans, list):
        return [str(opts[a]) for a in ans if isinstance(a, int) and 0 <= a < len(opts)]
    if t == "fill":
        return [str(a) for a in (ans if isinstance(ans, list) else [ans])]
    return []


def leaks(cap, answers):
    """图下方的字是否把答案直接写出来了。"""
    c = norm(cap)
    result = c.split("=", 1)[1] if "=" in c else None
    left = c.split("=", 1)[0]
    for a in answers:
        a = norm(a)
        if not a:
            continue
        if a == c or (result is not None and a == result) or a == left:
            return a
        # 算式、分数这类带运算符号的答案，出现在图下方就算泄露
        if re.search(r"[+\-×÷/]", a) and a in c:
            return a
    return None


def numbers_in(text):
    found = {int(x) for x in re.findall(r"\d+", str(text))}
    # 只认后面跟量词的中文数（「两盘」「三个」），避免把「一共」「一起」当成 1
    for ch in re.findall(r"([零一二两三四五六七八九十])(?=[个盘只组行列条根块朵颗张份排堆袋包本支瓶杯次])", str(text)):
        found.add(CN_NUM[ch])
    return found


def key_numbers(v):
    """图上能数出来的数（题干里提到图的时候应该对得上）。"""
    t = v.get("type")
    if t == "groups":
        return {"组数": _int(v.get("groups"), 3, 1, 8), "每组": _int(v.get("each"), 4, 0, 12)}
    if t == "array":
        return {"行": _int(v.get("rows"), 3, 1, 10), "列": _int(v.get("cols"), 4, 1, 12)}
    if t == "counters":
        out = {"个数": _int(v.get("count"), 8, 0, 30)}
        if v.get("take"):
            out["划掉"] = _int(v.get("take"), 0, 0, 30)
        if v.get("add"):
            out["再来"] = _int(v.get("add"), 0, 0, 20)
        return out
    return {}


def _viewbox(svg):
    m = re.search(r"viewBox\s*=\s*[\"']\s*([-\d.]+)[\s,]+([-\d.]+)[\s,]+([-\d.]+)[\s,]+([-\d.]+)", svg)
    return tuple(float(x) for x in m.groups()) if m else None


def _attr(tag, name):
    m = re.search(r"\s" + name + r"\s*=\s*[\"']?\s*(-?[\d.]+)", tag)
    return float(m.group(1)) if m else None


def svg_problems(svg):
    """自画图：没有 viewBox，或者文字、图形跑到 viewBox 外面（会被裁掉、显示不全）。"""
    if not svg:
        return []
    box = _viewbox(svg)
    if not box:
        return ["自画图缺少 viewBox，在窄屏上会显示不全"]
    x0, y0, w, h = box
    x1, y1 = x0 + w, y0 + h
    out = []
    for m in re.finditer(r"<text\b([^>]*)>([^<]*)", svg, re.I):
        tag, words = m.group(1), m.group(2).strip()
        x, y = _attr(tag, "x"), _attr(tag, "y")
        size = _attr(tag, "font-size") or 16
        if x is None or y is None:
            continue
        anchor = re.search(r"text-anchor\s*=\s*[\"']?(\w+)", tag)
        width = size * max(1, len(words)) * 0.9
        left = {"middle": x - width / 2, "end": x - width}.get(anchor.group(1) if anchor else "", x)
        if left < x0 - 1 or left + width > x1 + 1 or y - size < y0 - 1 or y > y1 + 1:
            out.append(f"自画图里的文字「{words[:12]}」超出了画布（viewBox {w:g}×{h:g}），会被裁掉")
        if size < 12:
            out.append(f"自画图里的文字「{words[:12]}」字号 {size:g} 太小，至少 12")
    for m in re.finditer(r"<rect\b([^>]*)>", svg, re.I):
        x, y = _attr(m.group(1), "x") or 0, _attr(m.group(1), "y") or 0
        rw, rh = _attr(m.group(1), "width"), _attr(m.group(1), "height")
        if rw is not None and rh is not None and (x < x0 - 1 or y < y0 - 1 or x + rw > x1 + 1 or y + rh > y1 + 1):
            out.append("自画图里有矩形超出了画布，会被裁掉")
            break
    for m in re.finditer(r"<circle\b([^>]*)>", svg, re.I):
        cx, cy, r = _attr(m.group(1), "cx"), _attr(m.group(1), "cy"), _attr(m.group(1), "r") or 0
        if cx is not None and cy is not None and (cx - r < x0 - 1 or cy - r < y0 - 1 or cx + r > x1 + 1 or cy + r > y1 + 1):
            out.append("自画图里有圆超出了画布，会被裁掉")
            break
    return out


# 填空题孩子能打出来的字：键盘上的、输入法打得出的中文，加上练习页算式键盘上的 ² ³ √ π − × ÷，
# 化学题角标条上的下标、⁺ ⁻（下标判分时和普通数字一样，打 H2O 也算对）
PAD_CHARS = set("²³√π−×÷₀₁₂₃₄₅₆₇₈₉⁺⁻")


def typeable(ch):
    return (" " <= ch <= "~") or ("\u4e00" <= ch <= "\u9fff") or ch in PAD_CHARS or ch in "，。：；、（）？！“”‘’　" \
        or ("\uff01" <= ch <= "\uff5e")


# 方向、收支这类相反的量：哪个记正是「约定」，题里没说的话，孩子反过来约定也是对的
OPPOSITES = [("东", "西"), ("南", "北"), ("收入", "支出"), ("上升", "下降"), ("前进", "后退"), ("存入", "取出"),
             ("盈利", "亏损"), ("增加", "减少"), ("运进", "运出"), ("买入", "卖出"), ("向上", "向下"), ("向左", "向右")]
CONVENTION = re.compile(r"规定|约定|记作|记为|表示为|为正|为负|是正|是负")


def convention_missing(it):
    """题里同时出现一对相反的量、又要用正负数表示，但题干没说哪个记正。返回那一对（没问题返回 None）。"""
    texts = [str(it.get("q", ""))] + [str(o) for o in it.get("options") or []] + \
            [str(x) for p in it.get("pairs") or [] for x in (p if isinstance(p, list) else [p])]
    allt = " ".join(texts)
    if not re.search(r"[+＋\-−－]\s*\d|正数|负数|正负", allt) or CONVENTION.search(str(it.get("q", ""))):
        return None
    if it.get("type") == "match" and it.get("swap"):
        return None
    for a, b in OPPOSITES:
        if a in allt and b in allt:
            return a, b
    return None


# 经典错题：先涨（增加）百分之几、再跌（减少）同样的百分之几，结果不是不变（1.02 × 0.98 = 0.9996）
UP = r"(?:涨|上涨|增加|增长|提高|提价|升高|多了)"
DOWN = r"(?:跌|下跌|减少|下降|降低|降价|少了)"
SAME_PCT = re.compile(rf"{UP}了?\s*(\d+(?:\.\d+)?)\s*[%％].*?{DOWN}了?\s*\1\s*[%％]|{DOWN}了?\s*(\d+(?:\.\d+)?)\s*[%％].*?{UP}了?\s*\2\s*[%％]")
UNCHANGED = re.compile(r"不涨不跌|不变|没变|没有变|回到原|和原来一样|保持不变|相互抵消|抵消了|(?<![\d.])0+(?:\.0+)?\s*[%％]")


def same_percent_trap(it):
    """题目把「先涨 a% 再跌 a%」当成不变：是对的那一边说成了不变。返回出错的说法（没问题返回 None）。"""
    q = str(it.get("q", ""))
    change = SAME_PCT.search(q)
    if not change or not re.search(r"[1-9]", change[1] or change[2]):
        return None
    t, ans, opts = it.get("type"), it.get("answer"), [str(o) for o in it.get("options") or []]
    if t == "truefalse" and ans is True and UNCHANGED.search(q):
        return "判断题把「不变」判成了对"
    if t == "fill" and any(str(a).strip() in ("0", "0%", "0％", "不变") for a in (ans if isinstance(ans, list) else [ans])):
        return "填空题答案写成了不变 / 0"
    if t == "choice" and isinstance(ans, int) and 0 <= ans < len(opts) and UNCHANGED.search(opts[ans]):
        return "选择题把「不变」当成了正确选项"
    if t == "multi" and isinstance(ans, list) and any(isinstance(a, int) and 0 <= a < len(opts) and UNCHANGED.search(opts[a]) for a in ans):
        return "多选题把「不变」当成了正确选项"
    return None


# 前文已有出发和后续事件时，单个对象的「同时」要有明确参照。
MOVER = r"(?:动?点\s*)?(?:[A-Za-zＡ-Ｚａ-ｚ]|[甲乙丙丁](?:车|队|船)?|小[\u4e00-\u9fff])"
ORIGIN = r"(?:从|由)[^，,。！？；;、\n]{1,12}?"
LATE_START = re.compile(
    rf"[，,。！？；;!?\n]\s*((?:(?:与此)?同时\s*[，,]?\s*{MOVER}\s*也?(?:{ORIGIN})?"
    rf"|{MOVER}\s*也?\s*(?:同时\s*(?:{ORIGIN})?|{ORIGIN}同时))\s*(?:出发|启程|开始运动))")
MOTION_EVENT = re.compile(r"折返|返回|掉头|调头|到达|到\s*\w{1,4}\s*(?:后|时)|相遇|停下|变速")
TIME_REF = re.compile(r"(?:时|时刻|瞬间|一刻|到达?\s*\w{1,4}\s*后|[tT]\s*[=＝]\s*\d+(?:\.\d+)?(?:\s*秒)?)\s*$")


def ambiguous_start(text):
    """定位缺少时间参照的出发语句。其余歧义仍需根据完整题面复核。"""
    for m in LATE_START.finditer(text):
        prior = text[:m.start()]
        if TIME_REF.search(prior):  # 「P 到达 B 时，Q 同时出发」「t=0 时，Q …」
            continue
        start = max(prior.rfind(word) for word in ("出发", "启程", "开始运动"))
        if start >= 0 and MOTION_EVENT.search(prior, start):
            return m
    return None


# ---- 所求的未知数（var）：答案代回题里的方程验算，验不出来就要出题的人自己写明 ----
LETTER = re.compile(r"(?<![A-Za-z])([A-Za-z])(?![A-Za-z])")
# 题干按中文和句读分段，不能在不认识的数学符号处断开，否则会把「2x = 50%」验成「2x = 50」。
MATH_RUN = re.compile(r"[^\u3400-\u9fff，。！？；、“”‘’\r\n]+")
APPROXIMATE = re.compile(r"四舍五入|精确[至到]|保留(?:到|至)?(?:小数|整数|有效数字|[0-9０-９一二三四五六七八九十两]+位)"
                         r"|近似值|取近似|约等于|约为|估算|取整|≈")
BOUND = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
INTERVAL = re.compile(rf"(?:({BOUND})([<>≤≥]))?([A-Za-z])(?:([<>≤≥])({BOUND}))?")
ALGEBRA_BEFORE = set("0123456789+-−×÷*=＝(（^·<>≤≥")
ALGEBRA_AFTER = set("+-−×÷*=＝)）^<>≤≥")
GIVEN = re.compile(r"\s*[=＝]\s*[-−+]?\d+(?:\.\d+)?(?!\s*[+\-−×÷*/^²³(（\d.])(?![a-z])")
SOLVE_ASK = re.compile(r"解(?:下列|这个|一元一次)?方程|解出\s*[A-Za-z]|方程[^，。；\n]*的解(?:是|为)?[（()）＿_？?。\s]*$")


def answer_numbers(it):
    """取可验算的数值写法。文字别名不参与代入，也不能让其他数值免检。"""
    ans = it.get("answer")
    out = []
    for a in (ans if isinstance(ans, list) else [ans]):
        if a is None or not str(a).strip():
            continue
        t = re.sub(r"^\s*[A-Za-z]\s*[=＝]\s*", "", str(a)).strip().replace("−", "-").replace("÷", "/")
        if len(t) > 4096 or "_" in t:  # 与网页的数字长度和计数法一致
            continue
        mixed = re.fullmatch(r"([+-]?)(\d+)(?:\s+|\s*又\s*)(\d+)\s*/\s*(\d+)", t)
        if mixed:
            top, bottom = int(mixed[3]), int(mixed[4])
            if 0 < top < bottom:
                out.append((-1 if mixed[1] == "-" else 1) * (int(mixed[2]) + Fraction(top, bottom)))
            continue
        t = re.sub(r"\s+", "", t)
        sci = re.fullmatch(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+))[×*]10(?:(?:\^|\*\*)([+-]?\d+)|([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+))", t)
        if sci:
            exp = sci[2] or sci[3].translate(str.maketrans("⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "+-0123456789"))
            t = sci[1] + "e" + exp
        exponent = re.search(r"[Ee]([+-]?\d+)$", t)
        if exponent and abs(int(exponent[1])) > 4096:
            continue
        try:
            out.append(Fraction(t))
        except (ValueError, ZeroDivisionError):
            continue
    return out or None


def is_approximate(q):
    """题目要求的是舍入结果，不能把近似值代入原式要求精确相等。"""
    return bool(APPROXIMATE.search(re.sub(r"\s+", "", str(q))))


def _function(node):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1 and not node.keywords:
        return node.func.id
    return None


def _value(node, env):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return Fraction(str(node.value))
    if isinstance(node, ast.Name) and node.id in env:
        return env[node.id]
    if _function(node) in ("abs", "sqrt"):
        v = _value(node.args[0], env)
        if node.func.id == "abs":
            return abs(v)
        if node.func.id == "sqrt" and v >= 0:
            root = Fraction(isqrt(v.numerator), isqrt(v.denominator))
            if root * root == v:
                return root
        raise ValueError("不能精确代入")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _value(node.operand, env)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        a, b = _value(node.left, env), _value(node.right, env)
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        if isinstance(node.op, ast.Div):
            return a / b
        if isinstance(node.op, ast.Pow) and b.denominator == 1 and abs(b) <= 6:
            return a ** int(b)
    raise ValueError("算不了")


def _side(text):
    """整边转成语法树，交给 _value 只计算支持的运算。"""
    t = text.strip().replace("−", "-").replace("×", "*").replace("÷", "/").replace("（", "(").replace("）", ")")
    t = re.sub(r"\s+", "", t.replace("·", "*").replace("｜", "|").replace("∣", "|"))
    t = re.sub(r"(\d+(?:\.\d+)?|\.\d+)[%％]", r"(\1/100)", t)
    t = re.sub(r"\|([^|]+)\|", r"∣(\1)", t)
    t = re.sub(r"√([A-Za-z]|\d+(?:\.\d+)?)(?![A-Za-z\d.²³^])", r"√(\1)", t)
    t = t.replace("^", "**").replace("²", "**2").replace("³", "**3")
    if not re.fullmatch(r"[0-9A-Za-z+\-*/().√∣]+", t):
        raise ValueError("等式含未支持的符号")
    # 允许 2x、3(x+1)，但不把 f(2)、D(a) 当成两个因子相乘。
    t = re.sub(r"(?<=[\d)])(?=[A-Za-z(√∣])|(?<=[A-Za-z])(?=[√∣])", "*", t)
    t = t.replace("√", "sqrt").replace("∣", "abs")
    return ast.parse(t, mode="eval").body


def interval(text):
    """完整的取值限制，例如 x > 0、0 ≤ x < 2。统一转为字母在左边的比较。"""
    t = re.sub(r"\s+", "", text).replace("−", "-").replace(">=", "≥").replace("<=", "≤")
    m = INTERVAL.fullmatch(t)
    bounds = []
    if m and m[1]:
        bounds.append((m[3], {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}[m[2]], m[1]))
    if m and m[5]:
        bounds.append((m[3], m[4], m[5]))
    return bounds


def equations(q):
    """题干里的等式：[(原文, 左边, 右边, 字母, 是否给定条件, 取值限制)]。只认只有一个等号、两边都写了的。"""
    if is_approximate(q):
        return []
    out, limits = [], []
    q = str(q)
    for m in MATH_RUN.finditer(q):
        run = m.group(0).strip().lstrip(":：").rstrip(",;?").strip().replace("（", "(").replace("）", ")")
        # 只取明确给出的范围，避免把待判断的结论（如「判断 x > 0 是否正确」）当条件。
        if (re.search(r"(?:^|[，,。；;\n]|已知|其中|满足|且|若|设|当)\s*$", q[:m.start()])
                and re.match(r"\s*(?:$|[，,。；;\n]|时|且)", q[m.end():])):
            limits.extend(interval(run))
        cond = re.search(r"\(([^()]*[<>≤≥][^()]*)\)$", run)
        inline = interval(cond[1]) if cond else []
        formula = run[:cond.start()] if inline else run
        sides = re.split(r"(?<![<>])[=＝]", formula)
        if len(sides) != 2 or not re.search(r"[0-9A-Za-z]", sides[0]) or not re.search(r"[0-9A-Za-z]", sides[1]):
            continue
        given = bool(re.fullmatch(r"\s*[A-Za-z]\s*[=＝]\s*[-−+]?\d+(?:\.\d+)?\s*", run))
        out.append((run, sides[0], sides[1], set(LETTER.findall(run)), given, inline))
    # 情境里有多个方程时，不能把某一问的限制套到所有方程上。
    targets = [e for e in out if not e[4]]
    if len(targets) == 1:
        targets[0][5].extend(limits)
    return out


def failed_bound(eq, var, value):
    """单独指出不满足的取值条件，避免把正确的等式本身报成错误。"""
    for letter, op, limit in eq[5]:
        if letter != var:
            continue
        bound = Fraction(limit)
        if not {"<": value < bound, ">": value > bound, "≤": value <= bound, "≥": value >= bound}[op]:
            return f"{letter} {op} {limit}"
    return None


def holds(eq, var, value):
    """value 代进这个只含 var 的等式成立吗；算不了返回 None。"""
    try:
        if failed_bound(eq, var, value):
            return False
        a, b, env = _side(eq[1]), _side(eq[2]), {var: value}
        if _function(b) == "sqrt":
            a, b = b, a
        if _function(a) == "sqrt":
            # √A = B 要求 B 非负且 A = B²。不先开平方，避免 √3 之类因算不尽而漏掉错解。
            radicand = _value(a.args[0], env)
            if _function(b) == "sqrt":
                return radicand >= 0 and radicand == _value(b.args[0], env)
            other = _value(b, env)
            return other >= 0 and radicand == other * other
        return _value(a, env) == _value(b, env)
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, TypeError, RecursionError):
        return None


def problem_equations(q):
    """纠错题只验原式，不能拿题目中给学生辨错的变形证明答案正确。"""
    q = str(q)
    if re.search(r"找出.{0,8}错误|改错|纠错|错在|错了", q):
        original = re.split(r"第[一二三四五六七八九\d]+步写成|误写成|错写成|错误地写成", q, maxsplit=1)[0]
        if original != q:
            return equations(original)
    return equations(q)


def verified_var(it):
    """答案代回题里只含这个字母的方程（不算「t = 2」这种给定条件）成立的那个字母：孩子写「x = 答案」是对的。
    纠错题先排除让孩子辨错的变形，再代回原题。
    「已知 x 满足方程 2x + 3 = 9，求 x + 5」答案 8 代进去不成立，不是 x；验不出来、有两个字母都成立的返回 None。"""
    nums = answer_numbers(it)
    if not nums:
        return None
    eqs = problem_equations(it.get("q"))
    found = []
    for x in sorted({x for e in eqs for x in e[3]}):
        if any(all(holds(e, x, n) is True for n in nums) for e in eqs if e[3] == {x} and not e[4]):
            found.append(x)
    return found[0] if len(found) == 1 else None


def algebra_letters(q):
    """当代数式用的字母（2x、x + 5、= x、x =、x/3、6/x），不算「t = 2」这种给了值的、「时间为 t 秒」这种文字里的、
    「5 m」「m²」「m/s」这种单位（数和字母中间空了一格的、带 ² ³ 后面不接运算的、斜杠两边是字母的）。"""
    q = str(q)
    out = set()
    for m in LETTER.finditer(q):
        raw, after = q[:m.start()], q[m.end():]
        before = raw.rstrip()
        b = before[-1:] if before else ""
        b_alg = (b in ALGEBRA_BEFORE and not (b.isdigit() and raw != before)) or \
            (b == "/" and before[:-1].rstrip()[-1:] in set("0123456789)）"))
        if not b_alg and GIVEN.match(after):   # 「t = 2 时」给了值；「2x + m = 5」里的 m 不是
            continue
        a = re.sub(r"^[²³]+", "", after.lstrip()).lstrip()
        a_alg = (a[:1] in ALGEBRA_AFTER and a[:1] != "") or bool(re.match(r"/\s*[\d(（]", a))
        # 单位前有无空格都可以。2m+1、3m=6 中的 m 仍参与运算。
        if b.isdigit() and m[1] in "gmshLtVANWJKC" and not a_alg:
            continue
        if b_alg or a_alg:
            out.add(m.group(1))
    return out


def unknown_problem(it, warnings=None):
    """明确求解时，先核对变量，再代入完整原式。近似值和算不了的等式交由出题者核对。"""
    if it.get("type") not in ("fill", "solve"):
        return None
    nums = answer_numbers(it)
    if not nums:
        return None
    q, var = str(it.get("q", "")), it.get("var")
    answers = it["answer"] if isinstance(it["answer"], list) else [it["answer"]]
    named = {m[1] for a in answers if (m := re.match(r"^\s*([A-Za-z])\s*[=＝]", str(a)))}
    if named:
        if len(named) != 1 or (var is not None and var not in named):
            return "答案等号前的字母要和 var 一致。"
        var = next(iter(named))
    shown = "、".join(map(str, answers))
    equations_in_text = problem_equations(q)
    # 共用情境的「t = 0 时出发」不能用来检验另一个时刻。与 verified_var 采用同一口径。
    eqs = [e for e in equations_in_text if not e[4]]
    # 只限制明确要求解一个未知数的题。给出方程求另一个式子时仍允许 var 为空。
    if SOLVE_ASK.search(q) and len(eqs) == 1 and len(eqs[0][3]) == 1:
        target = next(iter(eqs[0][3]))
        if var is not None and var != target and not re.search(r"(?:求|计算|算出)(?!解|方程)[^，。；]*[+−\-*/×÷²³]", q):
            return f'方程求的是 {target}，请写 "var": "{target}" 并核对答案。'
        if var in (None, target):
            for n in nums:
                bound = failed_bound(eqs[0], target, n)
                if bound:
                    return f"答案 {target} = {n} 代入取值条件「{bound}」不成立，请核对范围和答案。"
    if isinstance(var, str) and var:
        mine = [e for e in eqs if e[3] == {var}]
        given = [e for e in equations_in_text if e[4] and e[3] == {var}]
        if not mine and given:
            # 「已知 x = 3，求 2x + 1」里 x 固定不变。「t = 0 时出发」只给了时刻，
            # 即使题里另写了位置表达式 3t − 6，也不能把所有 t 都固定在出发时刻。
            timed = any(re.search(re.escape(e[0]) + r"\s*(?:秒|分钟?|小时)?时", q) for e in given) and (
                MOTION_EVENT.search(q) or re.search(r"出发|启程|开始运动", q))
            if not timed and var in algebra_letters(q) and not any(all(holds(e, var, n) for n in nums) for e in given):
                return f'var 写的是 {var}，可答案 {shown} 代入已知条件不成立。求式子的值请写 "var": ""。'
            if warnings is not None:
                warnings.append(f'{it.get("_where", "本题")}：{given[0][0]} 是题中给出的条件，请按完整题意复核 {var}={shown}。')
            return None
        outcomes = [[holds(e, var, n) for n in nums] for e in mine]
        if outcomes and all(None not in row for row in outcomes) and not any(all(row) for row in outcomes):
            return (f"var 写的是 {var}，可答案 {shown} 代入「{'」「'.join(e[0] for e in mine)}」不成立。"
                    '核对所求量和答案，求式子的值请写 "var": ""。')
        # 多变量应用题、最值题本来就要逐问复审。只为实际遇到的近似值和无法解析的单变量等式另作提醒。
        if warnings is not None and (is_approximate(q) or any(None in row for row in outcomes)):
            why = "按题目要求的精度核对舍入结果" if is_approximate(q) else "按完整题意和原式另行验算"
            warnings.append(f'{it.get("_where", "本题")}：未能精确代入验证 {var}={shown}，请{why}。')
        return None
    if var == "":
        return None
    found = verified_var(it)
    letters = algebra_letters(q)
    if var is None and letters and not found:
        xs, x = "、".join(sorted(letters)), sorted(letters)[0]
        return (f"题里有字母 {xs}、答案是一个数，要写明问的是什么：问的就是某个字母的值，写那个字母，比如 \"var\": \"{x}\""
                f"（孩子写 {x}={shown} 也算对，答案会代回题里的方程验算）；问的是式子的值、距离这类别的量，写 \"var\": \"\"")
    return None


# 忽略空格后，离子电荷在式末或连接符之前（Na+ + Cl-）。HCl + NaOH 中的 + 是连接符。
CHEM_PLAIN = re.compile(r"[A-Za-z)\]₀-₉]\d|[A-Za-z)\]\d₀-₉⁰¹²³⁴⁵⁶⁷⁸⁹][+\-−](?=$|[+=＝→⇌]|\((?:aq|[slg])\))")
# 元素或原子团右上角的数字应带电荷符号。离子 Fe²⁺、SO₄²⁻ 和单位 cm³ 都应通过。
CHEM_BAD_MARK = re.compile(
    r"(?:[A-Z][a-z]?|[)\]₀-₉])[⁰¹²³⁴⁵⁶⁷⁸⁹]+(?![⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻])"
    r"|(?:^|[+=→⇌·])[₀-₉]|⁺(?=[A-Z\d])"
)
SCIENTIFIC = re.compile(r"[+\-−]?(?:\d+(?:\.\d*)?|\.\d+)[Ee][+\-−]?\d+")


def chem_plain(it):
    """检查化学填空和解答题结果栏的每个标准答案、单位。学生用键盘打普通数字的规则不变。"""
    if it.get("_subject") != "chemistry" or it.get("type") not in ("fill", "solve") or it.get("answer") is None:
        return None
    answers = it["answer"] if isinstance(it["answer"], list) else [it["answer"]]
    for a in answers:
        s = re.sub(r"\s+", "", str(a))
        if not SCIENTIFIC.fullmatch(s) and (CHEM_PLAIN.search(s) or CHEM_BAD_MARK.search(s)):
            return str(a)
    unit = re.sub(r"\s+", "", str(it.get("unit") or ""))
    if CHEM_PLAIN.search(unit) or re.search(r"m[₀-₉]", unit):
        return str(it["unit"])
    return None


def check_items(spec):
    errors, warnings = [], []
    for k, it in enumerate(spec.get("items") or [], 1):
        where = it.get("_where") or f"第 {k} 题"
        v = it.get("visual") if isinstance(it.get("visual"), dict) else None
        q = str(it.get("q", ""))
        words = " ".join([q, str(it.get("hint", ""))] + [str(o) for o in it.get("options") or []])

        # build 传入的 q 已包含共用题干。共用题干只报一次，小问里的问题标明是第几问。
        hit = ambiguous_start(q)
        if hit:
            shared = it.get("part") and hit.end() <= len(str(it.get("scene", "")).strip())
            if not shared or it["part"] == 1:
                label = f"第 {it['no']} 题共用题干" if shared else where
                errors.append(f"{label}：「{hit.group(1)}」的“同时”有歧义，指最初出发还是后来的事件？"
                              "一起出发就把各自的起点和共同出发时刻写在同一句，分时出发就点明触发事件或具体时刻。")

        if v:
            cap = caption(v)
            hit = leaks(cap, correct_texts(it)) if cap else None
            if hit:
                only_result = "=" in cap and norm(hit) == norm(cap).split("=", 1)[1]
                how = ("给 visual 加 \"showAnswer\": false 把得数换成「?」，或加 \"label\": false 整行不印" if only_result else
                       "给 visual 加 \"label\": false 把这一行整个藏起来（showAnswer: false 只藏得数，藏不住算式）")
                errors.append(f"{where}：图下方会印出「{cap}」，正确答案「{hit}」就写在图上了。{how}")
            if v.get("type") in REFLOW_VISUALS and LEFT_RIGHT.search(words):
                lay = "线段图的各行总是上下排" if v.get("type") == "bars" else "这个图的排法会随数量和屏幕宽度换行"
                errors.append(f"{where}：题干说了「{LEFT_RIGHT.search(words).group(0)}」，但{lay}，图上不一定是左右。"
                              "用图上的名字、颜色或标签指代（例如「小明那一行」「红色的盘子」）")
            nums = key_numbers(v)
            said = numbers_in(q)
            if nums and said:
                missing = [f"{name} {n}" for name, n in nums.items() if n not in said]
                if missing:
                    warnings.append(f"{where}：图上是 {('、'.join(f'{a} {b}' for a, b in nums.items()))}，"
                                    f"题干里没提到 {'、'.join(missing)}，确认题干和图说的是同一件事")
            if v.get("type") == "bars":
                labels = [str(r.get("label", "")) for r in v.get("rows") or [] if r.get("label")]
                if labels and not any(lb and lb in words for lb in labels):
                    warnings.append(f"{where}：线段图的行名是 {'、'.join(labels)}，题干里一个都没提到，孩子不知道哪条对应谁")
            if cap and "?" not in cap and it.get("type") in ("fill", "choice") and re.search(r"多少|几|算式", q):
                warnings.append(f"{where}：图下方印着完整的「{cap}」，确认它没有替孩子把题做了")

        for p in svg_problems(it.get("svg") or ""):
            errors.append(f"{where}：{p}")
        if it.get("svg") and LEFT_RIGHT.search(words):
            warnings.append(f"{where}：题干用了「{LEFT_RIGHT.search(words).group(0)}」，确认自画图里确实是这样摆的")

        bad_var = unknown_problem(it, warnings)
        if bad_var:
            errors.append(f"{where}：{bad_var}")
        plain = chem_plain(it)
        if plain:
            errors.append(f"{where}：化学答案「{plain}」要写规范角标：下标 H₂O、CO₂，电荷 Na⁺、Fe²⁺、SO₄²⁻，单位 cm³；系数照常写普通数字（2H₂O）。"
                          "孩子直接打 H2O、Fe2+ 照样算对，用了角标的按位置判，普通数字分不清是下标、电荷还是系数")
        if it.get("type") == "fill":
            answers = [str(a) for a in (it.get("answer") if isinstance(it.get("answer"), list) else [it.get("answer")])]
            if answers and all(any(not typeable(c) for c in a) for a in answers):
                bad = "".join(sorted({c for a in answers for c in a if not typeable(c)}))
                errors.append(f"{where}：答案里的「{bad}」孩子在键盘和算式键盘上都打不出来。改成选择题，或者再给一种能打出来的写法"
                              "（平方写 ² 或 ^2 都行，练习页有算式键盘）")
        trap = same_percent_trap(it)
        if trap:
            errors.append(f"{where}：先涨（增加）百分之几再跌（减少）同样的百分之几，结果不是不变——比如 1.02 × 0.98 = 0.9996，"
                          f"是少了。{trap}，答案错了。改答案和讲解，或者换一道题")
        pair = convention_missing(it)
        if pair:
            fix = ("连线题也可以加 \"swap\": [[\"" + "\", \"".join(str(p[0]) for p in (it.get("pairs") or []) if pair[0] in str(p[0]) or pair[1] in str(p[0])) + "\"]]，"
                   "孩子整组反过来连也算对" if it.get("type") == "match" else "或者把题改成先给出一个的记法、再问另一个")
            errors.append(f"{where}：题里有「{pair[0]} / {pair[1]}」这类相反的量，但没说哪个记正——反过来约定也是对的，"
                          f"孩子会被判错。在题干里写清约定（例如「规定向{pair[0]}为正」），{fix}")
        if it.get("type") in ("choice", "multi"):
            opts = [norm(o) for o in it.get("options") or []]
            if q and any(o and len(o) >= 3 and o in norm(q) for o in opts):
                warnings.append(f"{where}：有选项原样出现在题干里，确认题干没有把答案说出来")
        if not str(it.get("hint", "")).strip():
            warnings.append(f"{where}：没有 hint（提示）")
        if not str(it.get("explain", "")).strip():
            warnings.append(f"{where}：没有 explain（做完后的讲解）")
    return errors, warnings
