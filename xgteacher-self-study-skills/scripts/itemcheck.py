"""出题质量检查：题意是否明确、图文是否一致、图有没有泄露答案、自画图会不会被裁掉。

practice.py build 会调用 check_items(spec)，返回 (errors, warnings)：
- errors：一定是错的，必须改好才生成网页（例如图下方印着的算式就是正确选项）。
- warnings：很可能有问题，AI 要逐条看一遍，确认没问题再把网页给孩子。
"""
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
UNCHANGED = re.compile(r"不涨不跌|不变|没变|没有变|回到原|和原来一样|保持不变|相互抵消|抵消了|0\s*[%％]")


def same_percent_trap(it):
    """题目把「先涨 a% 再跌 a%」当成不变：是对的那一边说成了不变。返回出错的说法（没问题返回 None）。"""
    q = str(it.get("q", ""))
    if not SAME_PCT.search(q):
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


# 只拦一个高风险语序：先写一个对象出发、到达或折返，再另起一句写单个对象「同时出发」。
# 「到达 B 时，Q 从 B 出发」「P、Q 同时出发」「t = 0 时，Q …」有明确参照，不能仅凭“同时”拦题。
LATE_START = re.compile(
    r"[。！？；;!?\n]\s*((?:动?点\s*)?(?:[A-Za-zＡ-Ｚａ-ｚ]|[甲乙丙丁](?:车|队|船)?|小[\u4e00-\u9fff])"
    r"\s*也?同时\s*(?:(?:从|由)[^，。！？；;、\n]{1,12}?)?(?:出发|启程|开始运动))")
MOTION_EVENT = re.compile(r"折返|返回|掉头|调头|到达|到\s*\w{1,4}\s*(?:后|时)|相遇|停下|变速")


def ambiguous_start(text):
    """定位缺少时间参照的出发语句。其余歧义仍需根据完整题面复核。"""
    for m in LATE_START.finditer(text):
        prior = text[:m.start()]
        start = max(prior.rfind(word) for word in ("出发", "启程", "开始运动"))
        if start >= 0 and MOTION_EVENT.search(prior, start):
            return m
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
