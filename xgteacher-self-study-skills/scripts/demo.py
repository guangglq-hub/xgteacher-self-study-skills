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
_GRAPHS = {}


def graph(subject):
    """图谱只读，同一个进程里读一次就够（校验、知识关系图都要用）。"""
    if subject not in _GRAPHS:
        _GRAPHS[subject] = X.Graph(subject)
    return _GRAPHS[subject]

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
    "spring": {"each", "n", "max"},
    "friction": {"surface", "weights", "pull", "fixed"},
    "pressure": {"face", "weights", "fixed"},
    "liquid": {"liquid", "depth", "dir", "fixed"},
    "buoyancy": {"liquid", "depth", "fixed"},
    "pulley": {"kind", "load", "pulleyWeight", "fixed"},
    "optics": {"mode", "medium", "from", "angle"},
    "lens": {"f", "u", "lens"},
    "ohm": {"mode", "voltage", "resistor", "rheostat", "fixed"},
    "energy": {"height", "mass"},
    "concept": {"with"},
    "cell": {"kind", "level", "focus", "fixed"},
    "particles": {"mode", "temp", "volume"},
    "atom": {"z", "n", "e", "level", "fixed"},
    "reaction": {"reaction", "balanced"},
    "wave": {"mode", "amplitude", "frequency", "wavelength", "compare"},
    "magnet": {"mode", "lines"},
    "field": {"q1", "q2"},
    "genetics": {"mode", "trait", "p1", "p2"},
    "ph": {"mode", "ph", "indicator", "volume"},
    "solution": {"mode", "solute", "mass", "water"},
    "organic": {"molecule", "family", "view"},
    "circle": {"mode", "distance"},
    "quad": {"side", "angle"},
    "vector": {"mode", "a", "b", "k"},
    "conic": {"mode", "a", "b", "p"},
    "chance": {"mode", "trials", "red", "white", "sum"},
    "stats": {"labels", "values", "chart"},
    "scatter": {"r", "residual"},
    "placevalue": {"number", "places", "decimals"},
    "column": {"op", "a", "b"},
    "position": {"mode", "center", "target", "places", "angle", "distance", "col", "row", "x", "y"},
    "angle": {"mode", "angle"},
    "views": {"heights"},
    "solid": {"shape", "a", "b", "c", "sides", "unfold"},
    "transform": {"mode", "shape", "axis", "dx", "dy", "angle"},
    "space": {"mode", "lines", "line", "plane"},
    "balance": {"a", "b", "c"},
    "measure": {"mode", "unit", "start", "end", "max", "family", "from", "value"},
    "venn": {"a", "b", "universe", "nameA", "nameB", "show"},
}
UNIT_FAMILIES = {"length": ("千米", "米", "分米", "厘米", "毫米"), "mass": ("吨", "千克", "克"),
                 "area": ("平方千米", "公顷", "平方米", "平方分米", "平方厘米"), "volume": ("立方米", "立方分米", "立方厘米"),
                 "money": ("元", "角", "分"), "time": ("时", "分", "秒")}
CUBE_LINES = ("AB", "BC", "CD", "DA", "A1B1", "B1C1", "C1D1", "D1A1", "AA1", "BB1", "CC1", "DD1", "AC", "BD", "A1C1", "B1D1",
              "AB1", "A1B", "BC1", "B1C", "AD1", "A1D", "CD1", "AC1", "BD1")
CUBE_PLANES = ("ABCD", "A1B1C1D1", "ABB1A1", "BCC1B1", "CDD1C1", "ADD1A1", "AA1C1C", "BB1D1D", "A1BD")
# 知识点名字里的关键词 → 画板用哪个模式（先对上的先用）
MODE_WORDS = {
    "circle": [("垂径|弦心距|弦|弧", "chord"), ("内接四边形", "cyclic"), ("切线|切点|相切|相离|直线和圆|直线与圆|切线长", "line")],
    "vector": [("数量积|夹角|垂直|投影|模|长度", "dot"), ("基本定理|基底|分解|坐标表示|中点|按比", "basis"), ("数乘|共线|平行", "scale"),
               ("减法|相反", "sub")],
    "conic": [("双曲线|渐近线", "hyperbola"), ("抛物线", "parabola")],
    "chance": [("样本点|样本空间|古典|基本事件|互斥|对立|并事件|交事件|包含", "two"), ("骰子", "dice"), ("摸|球|袋|可能性", "bag")],
    "stats": [("扇形", "pie"), ("正字|划记|统计表|记录|收集|整理", "table")],
    "position": [("数对|列|行", "pair"), ("方向与距离|北偏|南偏|路线|距离|比例尺", "bearing"), ("坐标|象限", "coord")],
    "angle": [("对顶角|邻补角|相交|垂直|垂线|垂足|垂线段", "cross"), ("平行|同位角|内错角|同旁内角|截线|三线八角", "parallel")],
    "column": [("减|退位", "sub"), ("乘", "mul")],
    "transform": [("平移", "translate"), ("旋转|中心对称", "rotate")],
    "space": [("直线与平面|直线和平面|线面|斜线|射影|平面的垂线|垂直于平面|平面.*平行|二面角|平面与平面|面面", "plane")],
}
# 知识点名字里的关键词 → 换算哪一类单位
UNIT_WORDS = [("平方|公顷|亩|面积单位", "area"), ("立方|升|容积单位|体积单位", "volume"), ("吨|克|质量|净含量", "mass"),
              ("人民币|元、角|角、分|元角分", "money"), ("秒|时、分、秒", "time"), ("千米|米|长度单位", "length")]
# 知识点名字里的关键词 → 画哪种立体图形
SOLID_WORDS = [("圆台", "truncone"), ("圆柱", "cylinder"), ("圆锥", "cone"), ("棱台", "frustum"), ("棱锥", "pyramid"),
               ("棱柱|平行六面体|多面体", "prism"), ("旋转体", "cylinder"), ("(?<!摸)球", "sphere"), ("正方体", "cube")]
TRAITS = {"height": "D", "color": "Y", "shape": "R", "eyelid": "A"}
MOLECULES = {"alkane": ("methane", "ethane", "propane", "butane", "isobutane", "pentane", "isopentane", "neopentane"),
             "unsat": ("ethylene", "propylene", "acetylene", "butadiene", "cis2butene", "trans2butene"),
             "aromatic": ("benzene", "toluene", "phenol", "bromobenzene", "nitrobenzene"),
             "oxygen": ("methanol", "ethanol", "glycol", "glycerol", "phenol", "formaldehyde", "acetaldehyde", "acetone", "acetic", "ester"),
             "halide": ("chloromethane", "bromoethane", "bromobenzene"), "amino": ("glycine", "acetic", "ethanol")}
# 知识点名字里的关键词 → 先画哪个分子（先对上的先用）
MOLECULE_WORDS = [("溴乙烷|卤代|卤素原子|消去", "bromoethane"), ("苯的|苯环", "benzene"), ("醛基", "acetaldehyde"), ("甘氨酸|氨基酸|氨基", "glycine"), ("新戊烷", "neopentane"), ("异戊烷", "isopentane"), ("戊烷|同分异构", "pentane"),
                  ("异丁烷", "isobutane"), ("丁烷", "butane"), ("丙烷|烷基|甲基|乙基|丙基", "propane"), ("乙烷", "ethane"),
                  ("甲烷|烷烃|饱和烃|取代反应", "methane"), ("顺式|顺反", "cis2butene"), ("反式", "trans2butene"), ("丁二烯|二烯", "butadiene"),
                  ("丙烯", "propylene"), ("炔", "acetylene"), ("乙烯|烯|双键|加成|聚合", "ethylene"), ("甲苯", "toluene"),
                  ("硝基", "nitrobenzene"), ("溴苯", "bromobenzene"), ("酚", "phenol"), ("苯|芳香", "benzene"), ("乙二醇", "glycol"),
                  ("丙三醇|甘油", "glycerol"), ("甲醇", "methanol"), ("甲醛", "formaldehyde"), ("醛|银镜", "acetaldehyde"),
                  ("酮|羰基", "acetone"), ("酯|酯化", "ester"), ("乙酸|醋酸|羧", "acetic"), ("溴乙烷|卤代|卤素原子|消去", "bromoethane"),
                  ("氯甲烷", "chloromethane"), ("乙醇|醇|羟基", "ethanol")]
REACTIONS = ("h2o", "co2", "co", "p2o5", "mgo", "fe3o4", "ch4", "c2h5oh", "h2o2", "kclo3", "kmno4", "electrolysis",
             "caco3", "fe2o3", "fecuso4", "neutral", "nah2o", "cl2naoh", "nh3")
# 知识点名字里的关键词 → 用哪个反应来配平（先对上的先用）
REACTION_WORDS = [("氢气在氯气|氯化氢|卤素|不支持燃烧|对燃烧的影响|速率|平衡|限度|反应热|焓", None), ("乙醇", "c2h5oh"), ("甲烷|天然气", "ch4"), ("过氧化氢", "h2o2"), ("氯酸钾", "kclo3"), ("高锰酸钾", "kmno4"),
                  ("电解水|水的组成|水的电解", "electrolysis"), ("大理石|石灰石|碳酸钙|二氧化碳的制取|制取二氧化碳", "caco3"),
                  ("炼铁|一氧化碳还原|氧化铁", "fe2o3"), ("硫酸铜|置换|金属活动性", "fecuso4"), ("中和|酸和碱|酸碱", "neutral"),
                  ("钠", "nah2o"), ("氯气", "cl2naoh"), ("合成氨|氨", "nh3"), ("红磷|磷", "p2o5"), ("镁", "mgo"),
                  ("铁丝|铁", "fe3o4"), ("一氧化碳|不充分燃烧", "co"), ("木炭|碳|二氧化碳", "co2")]
ELEMENTS = "氢氦锂铍硼碳氮氧氟氖钠镁铝硅磷硫氯氩钾钙"
# 细胞结构图里能点的结构：名字 → 画板里的编号（高中才有的标了 senior）
CELL_PARTS = {"细胞壁": "wall", "细胞膜": "membrane", "细胞质": "cyto", "细胞核": "nucleus", "叶绿体": "chloro",
              "线粒体": "mito", "液泡": "vacuole", "内质网": "er", "高尔基体": "golgi", "核糖体": "ribo",
              "溶酶体": "lyso", "中心体": "centro"}
CELL_SENIOR = {"er", "golgi", "ribo", "lyso", "centro"}
CELL_ANIMAL_ONLY = {"lyso", "centro"}
CELL_PLANT_ONLY = {"wall", "chloro", "vacuole"}
# 力学画板里能用 fixed 锁住（不给滑块）的量
MECH_FIXED = {"friction": ("surface", "weights"), "pressure": ("face", "weights"),
              "liquid": ("liquid", "dir"), "buoyancy": ("liquid",), "pulley": ("kind",),
              "ohm": ("voltage", "resistor")}
LIQUIDS = ("alcohol", "water", "brine")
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
    if subject not in X.SUBJECTS or graph(subject).nodes.get(node, {}).get("kind") not in ("concept", "skill"):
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
        option("mode", ("take", "add", "count"))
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
        step, limit = spec.get("step", 1), spec.get("max", top * 2)
        if any(row.get("move") and row["value"] <= step and row["value"] + step > limit for row in rows):
            raise ValueError("有一条可拖线段无法增减一个步长，请减小 step 或增大 max")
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
    elif kind == "spring":
        if type(spec.get("each", 100)) is not int or spec.get("each", 100) not in (50, 100, 200):
            raise ValueError("each（每个钩码多少克）写 50、100 或 200")
        if type(spec.get("max", 5)) is not int or spec.get("max", 5) not in (2, 5, 10):
            raise ValueError("max（测力计量程，牛）写 2、5 或 10")
        if "n" in spec:
            integer("n", 0, 10)
    elif kind == "optics":
        option("mode", ("reflect", "refract"))
        option("medium", ("water", "glass"))
        option("from", ("air", "medium"))
        if spec.get("mode") != "refract" and ("medium" in spec or "from" in spec):
            raise ValueError("medium、from 只用在折射 refract")
        if "angle" in spec:
            integer("angle", 0, 80)
    elif kind == "lens":
        option("lens", ("convex", "concave"))
        if type(spec.get("f", 10)) is not int or spec.get("f", 10) not in (5, 10, 15):
            raise ValueError("f（焦距，厘米）写 5、10 或 15")
        if "u" in spec:
            integer("u", 1, 4 * spec.get("f", 10))
    elif kind == "concept":
        others = spec.get("with", [])
        g = graph(subject)
        if (not isinstance(others, list) or len(others) > 4 or len(set(others)) != len(others) or node in others
                or any(g.nodes.get(o, {}).get("kind") not in ("concept", "skill") for o in others if isinstance(o, str))
                or not all(isinstance(o, str) for o in others)):
            raise ValueError("with 写最多 4 个同一学科的知识点编号，用来和这一关对比，不要重复，也不要写这一关自己")
    elif kind == "cell":
        option("kind", ("plant", "animal"))
        option("level", ("junior", "senior"))
        fixed = spec.get("fixed", [])
        if not isinstance(fixed, list) or not set(fixed) <= {"kind"}:
            raise ValueError("fixed 只能写 [\"kind\"]（不给换植物、动物细胞的滑块）")
        if "focus" in spec:
            focus = spec["focus"]
            if focus not in CELL_PARTS.values():
                raise ValueError("focus 可用 " + " / ".join(CELL_PARTS.values()))
            if focus in CELL_SENIOR and spec.get("level") != "senior":
                raise ValueError("内质网、高尔基体、核糖体、溶酶体、中心体要写 level: senior")
            animal = spec.get("kind") == "animal"
            if (animal and focus in CELL_PLANT_ONLY) or (not animal and focus in CELL_ANIMAL_ONLY):
                raise ValueError("这种细胞里没有这个结构")
    elif kind == "particles":
        option("mode", ("state", "diffuse", "gas"))
        mode = spec.get("mode", "state")
        if "temp" in spec:
            low, high, st = {"state": (-40, 140, 5), "diffuse": (0, 100, 10), "gas": (0, 200, 10)}[mode]
            t = spec["temp"]
            if type(t) is not int or not low <= t <= high or (t - low) % st:
                raise ValueError(f"temp（温度，℃）写 {low} 到 {high}，每格 {st}")
        if "volume" in spec:
            v = spec["volume"]
            if mode != "gas" or type(v) not in (int, float) or not 1 <= v <= 4 or v * 2 != int(v * 2):
                raise ValueError("volume（体积，升）只用在 mode: gas，写 1 到 4，每格 0.5")
    elif kind == "atom":
        if "z" in spec:
            integer("z", 1, 20)
        for key in ("n", "e"):
            if key in spec:
                integer(key, 0, 22)
        option("level", ("junior", "senior"))
        fixed = spec.get("fixed", [])
        if not isinstance(fixed, list) or not set(fixed) <= {"z", "n", "e"} or len(set(fixed)) == 3:
            raise ValueError("fixed 从 z、n、e 里选，至少留一个能改")
    elif kind == "reaction":
        option("reaction", REACTIONS)
        if "reaction" not in spec:
            raise ValueError("reaction 可用 " + " / ".join(REACTIONS))
        if "balanced" in spec and type(spec["balanced"]) is not bool:
            raise ValueError("balanced 写 true（一开始就是配平好的）或 false（系数都从 1 开始）")
    elif kind == "wave":
        option("mode", ("sound", "rope", "longitudinal", "spring"))
        mode = spec.get("mode", "sound")
        top = {"sound": 5, "rope": 4, "longitudinal": 2, "spring": 5}[mode]
        if "amplitude" in spec:
            integer("amplitude", 1, top)
        if "frequency" in spec:
            if mode != "sound" or type(spec["frequency"]) is not int or spec["frequency"] % 100 or not 100 <= spec["frequency"] <= 1000:
                raise ValueError("frequency 只用在 mode: sound，写 100 到 1000，每格 100（Hz）")
        if "wavelength" in spec:
            low = 15 if mode == "longitudinal" else 5
            if mode not in ("rope", "longitudinal") or type(spec["wavelength"]) is not int or spec["wavelength"] % 5 or not low <= spec["wavelength"] <= 40:
                raise ValueError("wavelength 只用在 mode: rope（5 到 40）或 longitudinal（15 到 40），每格 5（cm）")
        if "compare" in spec:
            c = spec["compare"]
            if (mode != "sound" or not isinstance(c, dict) or set(c) != {"amplitude", "frequency"}
                    or type(c["amplitude"]) is not int or not 1 <= c["amplitude"] <= 5
                    or type(c["frequency"]) is not int or c["frequency"] % 100 or not 100 <= c["frequency"] <= 1000):
                raise ValueError("compare 只用在 mode: sound，写 {\"amplitude\": 1–5, \"frequency\": 100–1000}，画一条虚线做对照")
    elif kind == "magnet":
        option("mode", ("bar", "solenoid", "wire", "induction"))
        if "lines" in spec and type(spec["lines"]) is not bool:
            raise ValueError("lines 写 true（一开始显示磁感线）或 false")
    elif kind == "field":
        for key in ("q1", "q2"):
            if key in spec:
                integer(key, -3, 3)
    elif kind == "genetics":
        option("mode", ("one", "two", "sex"))
        option("trait", tuple(TRAITS))
        mode = spec.get("mode", "one")
        if "trait" in spec and mode != "one":
            raise ValueError("trait 只用在 mode: one（一对相对性状）")
        g = TRAITS[spec.get("trait", "height")]
        allowed = {"one": ([g + g, g + g.lower(), g.lower() * 2],) * 2,
                   "two": (["YYRR", "YYRr", "YYrr", "YyRR", "YyRr", "Yyrr", "yyRR", "yyRr", "yyrr"],) * 2,
                   "sex": (["XBXB", "XBXb", "XbXb"], ["XBY", "XbY"])}[mode]
        for key, ok in zip(("p1", "p2"), allowed):
            if key in spec and spec[key] not in ok:
                raise ValueError(f"{key} 可用 " + " / ".join(ok))
    elif kind == "ph":
        option("mode", ("scale", "titration"))
        option("indicator", ("litmus", "phenol", "paper"))
        if "ph" in spec:
            integer("ph", 0, 14)
        if "volume" in spec:
            integer("volume", 0, 40)
        if spec.get("mode", "scale") == "scale" and "volume" in spec or spec.get("mode") == "titration" and {"ph", "indicator"} & set(spec):
            raise ValueError("ph、indicator 用在 mode: scale；volume 用在 mode: titration")
    elif kind == "solution":
        option("mode", ("dissolve", "dilute"))
        option("solute", ("nacl", "kno3", "sugar"))
        if "mass" in spec:
            integer("mass", 0, 60)
        if "water" in spec:
            integer("water", 50, 200)
            if spec["water"] % 10:
                raise ValueError("water（水的质量，g）每格 10")
        if spec.get("mode") == "dilute" and {"mass", "water", "solute"} & set(spec):
            raise ValueError("mode: dilute 固定是 50 g 20% 的氯化钠溶液，不写 mass、water、solute")
    elif kind == "organic":
        option("family", tuple(MOLECULES))
        names = sorted({m for ms in MOLECULES.values() for m in ms})
        option("molecule", tuple(names))
        if "family" in spec and spec.get("molecule", MOLECULES[spec["family"]][0]) not in MOLECULES[spec["family"]]:
            raise ValueError("molecule 要在 family 这一组里")
        option("view", ("formula", "ball"))
    elif kind == "circle":
        option("mode", ("inscribed", "chord", "cyclic", "line"))
        if "distance" in spec:
            if spec.get("mode") != "line":
                raise ValueError("distance 只用在 mode: line")
            integer("distance", 0, 15)
    elif kind == "quad":
        for key, low, high, st in (("side", 2, 8, .5), ("angle", 30, 150, 5)):
            v = spec.get(key, low)
            if type(v) not in (int, float) or not low <= v <= high or round(v / st, 6) % 1:
                raise ValueError(f"{key} 写 {low} 到 {high}，每格 {st}")
    elif kind == "vector":
        option("mode", ("add", "sub", "scale", "dot", "basis"))
        for key in ("a", "b"):
            v = spec.get(key, [1, 1])
            if not isinstance(v, list) or len(v) != 2 or any(type(x) is not int or not -6 <= x <= 6 for x in v):
                raise ValueError(f"{key} 写成 [x, y]，都是 −6 到 6 的整数")
        if "b" in spec and spec.get("mode") == "scale":
            raise ValueError("mode: scale 只有向量 a")
        if "k" in spec:
            k = spec["k"]
            if spec.get("mode") != "scale" or type(k) not in (int, float) or not -3 <= k <= 3 or (k * 2) % 1:
                raise ValueError("k 只用在 mode: scale，写 −3 到 3，每格 0.5")
    elif kind == "conic":
        option("mode", ("ellipse", "hyperbola", "parabola"))
        mode = spec.get("mode", "ellipse")
        for key in ("a", "b", "p"):
            if key in spec:
                v = spec[key]
                if (key == "p") != (mode == "parabola"):
                    raise ValueError("抛物线只写 p；椭圆、双曲线写 a、b")
                if type(v) not in (int, float) or not (.5 if key == "p" else 1) <= v <= 6 or (v * 2) % 1:
                    raise ValueError(f"{key} 写 {'0.5' if key == 'p' else '1'} 到 6，每格 0.5")
    elif kind == "chance":
        option("mode", ("coin", "dice", "two", "bag"))
        mode = spec.get("mode", "coin")
        if "trials" in spec:
            integer("trials", 0, 1000)
            if spec["trials"] % 10 or mode == "two":
                raise ValueError("trials（试验次数）每格 10，不用在 mode: two")
        for key in ("red", "white"):
            if key in spec:
                if mode != "bag":
                    raise ValueError("red、white 只用在 mode: bag")
                integer(key, 0, 9)
        if "sum" in spec:
            if mode != "two":
                raise ValueError("sum 只用在 mode: two")
            integer("sum", 2, 12)
    elif kind == "stats":
        option("chart", ("bar", "pie", "table"))
        labels, values = spec.get("labels"), spec.get("values")
        if labels is not None and (not isinstance(labels, list) or not 2 <= len(labels) <= 6
                                   or any(not isinstance(x, str) or not 1 <= len(x) <= 6 for x in labels)):
            raise ValueError("labels 写 2 到 6 个类别，每个最多 6 个字")
        if values is not None and (not isinstance(values, list) or any(type(v) is not int or not 0 <= v <= 30 for v in values)):
            raise ValueError("values 写 0 到 30 的整数")
        if (labels is None) != (values is None) or labels and len(labels) != len(values):
            raise ValueError("labels 和 values 要一起写，个数一样")
    elif kind == "scatter":
        if "r" in spec:
            r = spec["r"]
            if type(r) not in (int, float) or not -1 <= r <= 1 or round(r * 10, 6) % 1:
                raise ValueError("r 写 −1 到 1，每格 0.1")
        if "residual" in spec and type(spec["residual"]) is not bool:
            raise ValueError("residual 写 true 或 false")
    elif kind == "placevalue":
        places, decimals = spec.get("places", 4), spec.get("decimals", 0)
        integer("places", 1, 9) if "places" in spec else None
        integer("decimals", 0, 2) if "decimals" in spec else None
        n = spec.get("number", 0)
        if type(n) not in (int, float) or n < 0 or n >= 10 ** places or abs(round(n * 10 ** decimals) - n * 10 ** decimals) > 1e-6:
            raise ValueError(f"number 要能用 {places} 位整数、{decimals} 位小数拨出来")
    elif kind == "column":
        option("op", ("add", "sub", "mul"))
        op, a, b = spec.get("op", "add"), spec.get("a"), spec.get("b")
        for v in (a, b):
            if type(v) not in (int, float) or v < 0:
                raise ValueError("a、b 写成正数")
        if op == "mul":
            if type(a) is not int or type(b) is not int or not 1 <= a <= 9999 or not 1 <= b <= 99:
                raise ValueError("乘法竖式：a 是 1–9999 的整数，b 是 1–99 的整数")
        else:
            if max(a, b) >= 100000 or any(abs(round(v * 100) - v * 100) > 1e-6 for v in (a, b)):
                raise ValueError("加减法竖式：a、b 小于 100000，最多两位小数")
            if op == "sub" and a < b:
                raise ValueError("减法竖式：a 不能比 b 小")
    elif kind == "position":
        option("mode", ("direction", "pair", "bearing", "coord"))
        mode = spec.get("mode", "direction")
        for key in ("center", "target"):
            if key in spec and (not isinstance(spec[key], str) or not 1 <= len(spec[key]) <= 5):
                raise ValueError(f"{key} 写 1 到 5 个字的地名")
        if "places" in spec and (mode != "direction" or not isinstance(spec["places"], list) or len(spec["places"]) != 8
                                 or any(not isinstance(x, str) or not 1 <= len(x) <= 4 for x in spec["places"])):
            raise ValueError("places 只用在 mode: direction，按北、东北、东……西北写 8 个地名，每个最多 4 个字")
        allowed = {"pair": {"col": (1, 8), "row": (1, 6)}, "coord": {"x": (-6, 6), "y": (-6, 6)},
                   "bearing": {"angle": (0, 90), "distance": (100, 500)}}.get(mode, {})
        for key in ("angle", "distance", "col", "row", "x", "y"):
            if key in spec:
                if key not in allowed:
                    raise ValueError(f"{key} 不用在 mode: {mode}")
                integer(key, *allowed[key])
        if spec.get("angle", 0) % 5 or spec.get("distance", 100) % 50:
            raise ValueError("angle 每格 5°，distance 每格 50 m")
    elif kind == "angle":
        option("mode", ("measure", "cross", "parallel"))
        if "angle" in spec:
            mode = spec.get("mode", "measure")
            low, high = {"measure": (0, 360), "cross": (10, 170), "parallel": (30, 150)}[mode]
            integer("angle", low, high)
            if mode != "measure" and spec["angle"] % 5:
                raise ValueError("angle 每格 5°")
    elif kind == "views":
        hs = spec.get("heights", [[1]])
        if (not isinstance(hs, list) or not 1 <= len(hs) <= 4 or any(not isinstance(r, list) or len(r) != len(hs[0]) or not 1 <= len(r) <= 4 for r in hs)
                or any(type(v) is not int or not 0 <= v <= 3 for r in hs for v in r)):
            raise ValueError("heights 写 1–4 排、每排一样多（1–4 个）的整数 0–3，第一排是最后面的一排")
    elif kind == "solid":
        option("shape", ("cube", "cuboid", "cylinder", "cone", "truncone", "sphere", "prism", "pyramid", "frustum"))
        shape = spec.get("shape", "cuboid")
        ranges = {"cube": {"a": 6}, "cuboid": {"a": 8, "b": 6, "c": 6}, "prism": {"c": 6, "sides": 6}, "pyramid": {"c": 6, "sides": 6},
                  "frustum": {"c": 6, "sides": 6}, "sphere": {"a": 5}}.get(shape, {"a": 5, "b": 8})
        for key in ("a", "b", "c", "sides"):
            if key in spec:
                if key not in ranges:
                    raise ValueError(f"{shape} 不用 {key}")
                integer(key, 3 if key == "sides" else 1, ranges[key])
        if "unfold" in spec and (type(spec["unfold"]) is not bool or shape not in ("cube", "cuboid", "cylinder", "cone")):
            raise ValueError("unfold 写 true 或 false，只有正方体、长方体、圆柱、圆锥有展开图")
    elif kind == "transform":
        option("mode", ("reflect", "translate", "rotate"))
        option("shape", ("flag", "arrow", "triangle", "L", "house"))
        mode = spec.get("mode", "reflect")
        allowed = {"reflect": {"axis"}, "translate": {"dx", "dy"}, "rotate": {"angle"}}[mode]
        for key in ("axis", "dx", "dy", "angle"):
            if key in spec and key not in allowed:
                raise ValueError(f"{key} 不用在 mode: {mode}")
        if "axis" in spec and (type(spec["axis"]) not in (int, float) or not 0 <= spec["axis"] <= 14 or (spec["axis"] * 2) % 1):
            raise ValueError("axis 写 0 到 14，每格 0.5")
        if "dx" in spec:
            integer("dx", -4, 8)
        if "dy" in spec:
            integer("dy", -2, 4)
        if "angle" in spec:
            integer("angle", -180, 180)
            if spec["angle"] % 15:
                raise ValueError("angle 每格 15°（正数逆时针，负数顺时针）")
    elif kind == "space":
        option("mode", ("lines", "plane"))
        mode = spec.get("mode", "lines")
        if "lines" in spec and (mode != "lines" or not isinstance(spec["lines"], list) or len(spec["lines"]) != 2
                                or any(x not in CUBE_LINES for x in spec["lines"])):
            raise ValueError("lines 写两条正方体 ABCD-A1B1C1D1 里的直线，如 [\"AB\", \"C1D1\"]，可用 " + "、".join(CUBE_LINES))
        if ("line" in spec or "plane" in spec) and mode != "plane":
            raise ValueError("line、plane 用在 mode: plane")
        if "line" in spec and spec["line"] not in CUBE_LINES:
            raise ValueError("line 可用 " + "、".join(CUBE_LINES))
        if "plane" in spec and spec["plane"] not in CUBE_PLANES:
            raise ValueError("plane 可用 " + "、".join(CUBE_PLANES))
    elif kind == "balance":
        for key, low, high in (("a", 1, 5), ("b", 0, 20), ("c", 1, 40)):
            if key in spec:
                integer(key, low, high)
        a, b, c = spec.get("a", 2), spec.get("b", 3), spec.get("c", 11)
        if c <= b or (c - b) % a:
            raise ValueError("要能解出正整数 x：c 比 b 大，并且 c − b 能被 a 整除（ax + b = c）")
    elif kind == "measure":
        option("mode", ("ruler", "convert"))
        if spec.get("mode", "ruler") == "ruler":
            if any(k in spec for k in ("family", "from", "value")):
                raise ValueError("family、from、value 用在 mode: convert")
            option("unit", ("cm", "mm"))
            mm = spec.get("unit") == "mm"
            if "max" in spec:
                integer("max", 10, 20)
            top = spec.get("max", 15)
            for key in ("start", "end"):
                v = spec.get(key)
                if key in spec and (type(v) not in (int, float) or not 0 <= v <= top or abs(v * (10 if mm else 1) - round(v * (10 if mm else 1))) > 1e-9):
                    raise ValueError(f"{key} 写 0 到 {top} 厘米" + ("，可以到 0.1（毫米）" if mm else "的整数"))
            if round(spec.get("end", 7.4 if mm else 6) * 10) - round(spec.get("start", 0) * 10) < (5 if mm else 10):
                raise ValueError("end 要比 start 长一些")
        else:
            if any(k in spec for k in ("unit", "start", "end", "max")):
                raise ValueError("unit、start、end、max 用在 mode: ruler")
            option("family", tuple(UNIT_FAMILIES))
            units = UNIT_FAMILIES[spec.get("family", "length")]
            if "from" in spec and spec["from"] not in units:
                raise ValueError("from 可用 " + "、".join(units))
            if "value" in spec:
                integer("value", 1, 100)
    elif kind == "venn":
        sets = {}
        for key in ("a", "b", "universe"):
            if key in spec:
                v = spec[key]
                if (not isinstance(v, list) or not 1 <= len(v) <= 12 or len(set(map(str, v))) != len(v)
                        or any(type(x) not in (int, str) or not 1 <= len(str(x)) <= 4 for x in v)):
                    raise ValueError(f"{key} 写 1–12 个不重复的元素（数或 1–4 个字）")
                sets[key] = set(map(str, v))
        a, b = sets.get("a", set(map(str, (2, 4, 6, 8, 10, 12)))), sets.get("b", set(map(str, (3, 6, 9, 12))))
        if len(a - b) > 8 or len(b - a) > 8 or len(a & b) > 6:
            raise ValueError("每块地方的元素别太多：只在一个圈里的最多 8 个，重叠部分最多 6 个")
        if "universe" in sets and not (a | b) <= sets["universe"]:
            raise ValueError("universe 要包含 a 和 b 的所有元素")
        for key in ("nameA", "nameB"):
            if key in spec:
                text(spec, key, 6)
        option("show", ("a", "b", "intersection", "union", "complement"))
        if spec.get("show") == "complement" and "universe" not in spec:
            raise ValueError("show: complement 要给 universe")
    elif kind == "energy":
        if type(spec.get("height", 2)) is not int or spec.get("height", 2) not in (1, 2, 3):
            raise ValueError("height（释放高度，米）写 1、2 或 3")
        if type(spec.get("mass", 1)) is not int or spec.get("mass", 1) not in (1, 2):
            raise ValueError("mass（小球质量，千克）写 1 或 2")
    elif kind in MECH_FIXED:
        fixed = spec.get("fixed", [])
        allowed = MECH_FIXED[kind]
        if not isinstance(fixed, list) or not set(fixed) <= set(allowed) or len(set(fixed)) != len(fixed):
            raise ValueError("fixed 从 " + "、".join(allowed) + " 里选")
        if kind == "friction":
            option("surface", ("wood", "cloth", "towel"))
            if "weights" in spec:
                integer("weights", 0, 2)
            pull = spec.get("pull", 0)
            if type(pull) not in (int, float) or not 0 <= pull <= 12 or pull * 2 != int(pull * 2):
                raise ValueError("pull（初始拉力，牛）写 0 到 12，每格 0.5")
        elif kind == "pressure":
            option("face", ("flat", "side", "up"))
            if "weights" in spec:
                integer("weights", 0, 2)
            if len(fixed) == 2:
                raise ValueError("放法和砝码至少留一个能动")
        elif kind == "liquid":
            option("liquid", LIQUIDS)
            option("dir", ("up", "side", "down"))
            if "depth" in spec:
                integer("depth", 0, 20)
        elif kind == "buoyancy":
            option("liquid", LIQUIDS)
            if "depth" in spec:
                integer("depth", 0, 10)
        elif kind == "ohm":
            option("mode", ("basic", "rheostat"))
            v = spec.get("voltage", 3)
            if type(v) not in (int, float) or not 0 <= v <= 6 or v * 2 != int(v * 2):
                raise ValueError("voltage（电源电压，伏）写 0 到 6，每格 0.5")
            if type(spec.get("resistor", 10)) is not int or spec.get("resistor", 10) not in (5, 10, 15, 20):
                raise ValueError("resistor（定值电阻，欧）写 5、10、15 或 20")
            if "rheostat" in spec:
                if spec.get("mode") != "rheostat":
                    raise ValueError("rheostat 只用在 mode: rheostat")
                integer("rheostat", 0, 20)
            if len(fixed) == 2 and spec.get("mode") != "rheostat":
                raise ValueError("电压和电阻至少留一个能动")
        else:
            option("kind", ("fixed", "movable", "block2", "block3"))
            if "load" in spec:
                integer("load", 1, 20)
            if "pulleyWeight" in spec:
                integer("pulleyWeight", 0, 4)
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


# ---------- 知识点 → 现成画板：kg.py node 带上，小高老师讲这一关时直接开图，不用等孩子要 ----------
# 每条：(学科, 适用的书（编号前缀，空表示都行）, 匹配知识点名字 / 小节 / 单元的正则, 画板种类, 用它看什么[, 换掉的参数])
# 第六项可选：同一种画板在这一类关卡要换的参数（比如折射用 optics 的 refract），盖在 EXAMPLES 上
# 先比名字，名字对不上再比小节、单元；排在前面的优先（浮力在压强前，杠杆在摩擦前）。
SERIES_SPEED = {"title": "小车每秒前进 2 米", "xLabel": "时间（秒）", "yLabel": "路程（米）", "index": 1,
                "points": [{"x": 0, "y": 0}, {"x": 1, "y": 2}, {"x": 2, "y": 4}, {"x": 3, "y": 6}, {"x": 4, "y": 8}]}
SERIES_MELT = {"title": "给碎冰加热（示例）", "xLabel": "时间（分）", "yLabel": "温度（℃）", "index": 0,
               "points": [{"x": 0, "y": -6}, {"x": 1, "y": -3}, {"x": 2, "y": 0, "note": "冰开始熔化"},
                          {"x": 3, "y": 0}, {"x": 4, "y": 0}, {"x": 5, "y": 0, "note": "冰全部熔化成水"},
                          {"x": 6, "y": 3}, {"x": 7, "y": 6}]}
SERIES_BOIL = {"title": "给水加热（示例）", "xLabel": "时间（分）", "yLabel": "温度（℃）", "index": 0,
               "points": [{"x": 0, "y": 90}, {"x": 1, "y": 93}, {"x": 2, "y": 96}, {"x": 3, "y": 98},
                          {"x": 4, "y": 99, "note": "水开始沸腾"}, {"x": 5, "y": 99}, {"x": 6, "y": 99}, {"x": 7, "y": 99}]}
SERIES_DENSITY = {"title": "不同体积的铝块", "xLabel": "体积（cm³）", "yLabel": "质量（g）", "index": 1,
                  "points": [{"x": 0, "y": 0}, {"x": 10, "y": 27}, {"x": 20, "y": 54}, {"x": 30, "y": 81}, {"x": 40, "y": 108}]}
SUGGEST = [
    ("physics", (), r"^(?!.*(电流表|电压表|条纹)).*(长度的测量|刻度尺|长度单位|误差|测量错误|分度值)", "measure", "拖物体两端，用刻度尺量长度，读到分度值的下一位"),
    ("physics", (), r"力的合成|力的分解|合力|分力|平行四边形定则|共点力|矢量", "vector", "拖两个力的箭头，看合力怎样按平行四边形定则变化",
     {"title": "力的合成", "mode": "add"}),
    ("physics", (), r"开普勒|行星的运动|椭圆轨道|日心说|地心说", "conic", "拖行星，看它到两个焦点的距离之和不变，太阳在一个焦点上",
     {"title": "行星的椭圆轨道", "mode": "ellipse"}),
    ("physics", ("physics_bx1",), r"^位移$|^位置|一维坐标系|用坐标系描述位置|^时刻|时间间隔|^路程|^标量|^矢量$", "numberline", "在坐标轴上走一走，看位置、位移和路程",
     {"title": "位置和位移", "from": -6, "to": 6, "start": -2, "end": 4}),
    ("physics", (), r"^(?!.*(磁)).*(浮力|阿基米德|排开|浮沉|排水量|漂浮|悬浮)", "buoyancy", "测力计吊着铝块慢慢放进液体，看浮力怎么变、浸没后和深度无关"),
    ("physics", (), r"液体.*压强|液体压强|连通器|ρ ?g ?h|压强计", "liquid", "压强计探头往下放，看深度、液体密度和压强的关系"),
    ("physics", (), r"^(?!.*(大气|流体|流速|气体|液柱|体积)).*(压强|压力|受力面积|帕斯卡)", "pressure", "砖块平放、侧放、竖放压海绵，看压力和受力面积怎样影响压强"),
    ("physics", (), r"^(?!.*(功率|电)).*(滑轮|机械效率|有用功|额外功|总功)", "pulley", "拉绳子，看拉力是物重的几分之一、绳端要拉多长"),
    ("physics", (), r"^(?!.*(分子|电势|静电|碰撞)).*(动能|势能|机械能)", "energy", "拖小球在轨道上滚，看动能和重力势能怎么互相转化"),
    ("physics", (), r"杠杆|力臂|支点", "lever", "挪钩码，看两边钩码数 × 格数相等才平衡"),
    ("physics", (), r"^(?!.*(做功|碰撞|振子)).*(弹簧|弹力|弹性|测力计|重力)", "spring", "一个个挂钩码，看重力和质量成正比、弹簧伸长和拉力成正比"),
    ("physics", (), r"^(?!.*(摩擦起电|约束|圆周)).*(摩擦|二力平衡|力的平衡|平衡力|牛顿第一|惯性|受力分析)", "friction", "慢慢加大拉力，看没拉动、匀速、加速时各个力的大小"),
    ("physics", (), r"电磁感应|感应电流|感应电动势|发电机|楞次|法拉第|磁通量|动生|感生|自感|互感", "magnet",
     "把磁铁插进、拔出线圈，看电流表指针", {"mode": "induction", "title": "电磁感应"}),
    ("physics", (), r"螺线管|电磁铁|安培定则|右手螺旋", "magnet", "调转电流，看螺线管的 N、S 极和磁场", {"mode": "solenoid", "title": "通电螺线管的磁场"}),
    ("physics", (), r"电流的磁效应|奥斯特|通电导线|通电直导线|直线电流", "magnet", "调转电流，看直导线周围的磁场", {"mode": "wire", "title": "通电直导线的磁场"}),
    ("physics", (), r"^(?!.*(电磁场|电磁理论|打点|产生电场|电磁波)).*(磁(?!波)|指南针|司南)", "magnet", "挪小磁针，看磁体周围各处磁场的方向"),
    ("physics", (), r"电荷|电场|库仑|静电|电场线|试探电荷|元电荷|起电|电势|等势面|电容", "field", "挪电荷，看电场线和试探电荷受的力"),
    ("physics", ("physics_8",), r"声|音调|响度|音色|频率|振幅|振动|波形|超声|次声|回声|噪声|分贝", "wave",
     "改振幅和频率，看声音的波形怎么变"),
    ("physics", (), r"简谐|机械振动|振子|回复力|单摆|受迫振动|共振|阻尼", "wave", "看振子来回振动和它的位移—时间图像",
     {"mode": "spring", "title": "弹簧振子"}),
    ("physics", (), r"纵波|疏部|密部", "wave", "看一排质点左右振动，找密部和疏部",
     {"mode": "longitudinal", "title": "纵波：密部和疏部"}),
    ("physics", (), r"^(?!.*(辐射|纵波|疏部|密部)).*(机械波|横波|波长|波速|波峰|波谷|波的|简谐波|电磁波|干涉|衍射|多普勒)", "wave", "改波长和频率，看绳上的波怎么传、质点怎么振动",
     {"mode": "rope", "title": "绳上的横波"}),
    ("physics", (), r"欧姆|电阻|电压|变阻器|伏安|电功率|额定|实际功率", "ohm", "改电压、换电阻、拖变阻器，看电流表、电压表怎么变"),
    ("physics", (), r"凹透镜|近视|发散透镜", "lens", "拖蜡烛，看凹透镜总是成正立、缩小的虚像", {"title": "凹透镜成像", "lens": "concave"}),
    ("physics", (), r"^(?!.*对称).*(凸透镜|透镜|焦点|焦距|成像规律|照相机|投影仪|放大镜|眼睛|眼镜|近视|远视|显微镜|望远镜)", "lens", "拖蜡烛，看像在哪、正立还是倒立、放大还是缩小"),
    ("physics", (), r"^(?!.*(凸面镜|凹面镜|全反射|临界角|光导纤维|光疏|光密)).*(反射|镜面|平面镜)", "optics", "拖光源，看反射角和入射角"),
    ("physics", (), r"折射|全反射|临界角|光导纤维|光疏|光密|看起来变浅", "optics", "拖光源，看光从空气进水时怎么偏折",
     {"title": "光的折射", "mode": "refract", "angle": 40}),
    ("physics", (), r"^(?!.*路径).*(电路|串联|并联|开关|电流|通路|(?<!判)断路|短路)", "circuit", "合开关、拧灯泡，看电流怎么走、哪些灯亮"),
    ("physics", (), r"^(?!.*(力|质量|加速度|匀变速|速度变化|速度随时间|速度—时间|速度-时间|角速度|线速度|切线|平抛|分解)).*(速度|匀速直线|变速直线|运动的快慢|测量平均速度)", "series", "在路程—时间图上一个点一个点看，每秒走多远", SERIES_SPEED),
    ("physics", (), r"^(?!.*(三极管)).*(熔化|凝固|晶体|熔点|凝固点)", "series", "沿着温度—时间图看，冰熔化时温度为什么不变", SERIES_MELT),
    ("physics", (), r"沸腾|沸点|汽化", "series", "沿着温度—时间图看，水沸腾以后温度还升不升", SERIES_BOIL),
    ("physics", (), r"密度|质量与体积", "series", "看质量—体积图：同种物质，质量和体积成正比", SERIES_DENSITY),
    ("chemistry", (), r"^(?!.*(营养|人体|食物|摄入|地方病|有害|补充|丰度|海水|植物|生物细胞|方程式|离子反应|旁观|化合价|质量比|质量分数|离子积|经济性|利用率|等离子|电池|晶胞|检验|干扰|沉淀|水解|电离|迁移|交换膜|守恒|命名|偏旁|化学式|合金|价态|转化|氧化还原|成键|烃|峰|配位|空间结构|分子|化学键|离子键|共价|电子式|水合|成盐|还原性|显色|根$|根（|分子)).*(原子|质子|中子|核外电子|电子层|最外层|离子|核电荷数|相对原子质量|同位素|核素|元素符号|元素周期|电子排布|元素)",
     "atom", "改质子数、中子数、电子数，看元素、离子和核外电子排布"),
    ("physics", (), r"原子的核式结构|原子结构|原子核的组成|质子|中子|同位素|核子|核外电子", "atom", "改质子数、中子数、电子数，看原子核和核外电子"),
    ("chemistry", (), r"化学方程式|质量守恒|配平|化合反应|分解反应|置换反应|复分解反应|燃烧|氧气的化学性质|中和反应|化学反应",
     "reaction", "改系数，看反应前后每种原子的个数和总质量"),
    ("chemistry", (), r"^(?!.*(质量分数|结构|高分子|相对分子|分子式|极性|晶体|空间|手性|超分子|大分子|有机|键|质谱|膜|焓|活化|识别|修饰|导电|模型|目标)).*(分子|微观粒子|微粒|间隔|扩散|热胀冷缩|三态|物质的聚集状态)", "particles", "改温度，看分子怎么运动、间距怎么变"),
    ("physics", (), r"分子|扩散|热运动|内能|物态的微观|固态|液态|气态|布朗运动", "particles", "改温度，看分子怎么运动、间距怎么变"),
    ("physics", (), r"气体的压强|气体压强|理想气体|查理定律|盖-吕萨克|等容|等压|气体实验定律", "particles", "推活塞、改温度，看分子撞器壁的快慢和压强",
     {"mode": "gas"}),
    ("biology", ("biology_8", "biology_bx2"), r"^(?!.*(病毒|种质|变异|物质|信息|多样性|育种|病$)).*(遗传|基因型|表型|表现型|显性|隐性|相对性状|杂交|自交|测交|分离定律|自由组合|孟德尔|伴性|伴X|色盲|血友病|纯合|杂合|等位基因|性状分离|配子|F1|F2|子一代|子二代)",
     "genetics", "改亲本的基因型，看子代基因型和表型的比例"),
    ("chemistry", (), r"滴定", "ph", "滴加 NaOH 溶液，看 pH 曲线和酚酞变色"),
    ("chemistry", (), r"^(?!.*(石墨烯|富勒烯|酚酞|磷灰石|磷酸酯|糖|高分子|材料|纤维|橡胶|塑料)).*(有机|烷|烯|炔|苯|芳香|醇|酚|醛|酮|羧|酯|卤代|官能团|结构式|结构简式|同分异构|甲基|乙基|羟基|羰基|氨基酸|取代反应|加成反应|消去反应)",
     "organic", "换分子、换球棍模型，看结构和官能团"),
    ("chemistry", (), r"^(?!.*(腐蚀|安全|潮解|变质|反应|硫酸盐|硫酸钙|硫酸钡|硫酸铜|脂肪酸|核酸|核苷酸|磷酸|乳酸|高锰酸钾|重铬酸钾|电池|工业|制备|氧化性|脱水|吸水|亚硫酸|硫代|水化物|皂化|胺|甲酸|SO|次氯酸|纯碱|石灰乳|氧化物|水解|电离程度|导电)).*(酸碱性|酸碱度|pH|指示剂|石蕊|酚酞|中和|酸性|碱性|酸雨|常见的酸|常见的碱|酸$|碱$|盐酸|硫酸|氢氧化钠|氢氧化钙)", "ph",
     "改 pH、换指示剂，看颜色和酸碱性"),
    ("chemistry", (), r"^(?!.*(元素|化学式|原子|安全|浓硫酸|二氧化碳|置换|导电|丁达尔|胶体|沉淀|电解|配合物|银氨|褪色|不饱和烃|碳酸钠|漂白|硫化钠|氯化铁|共价键|氢键|蛋白质|糖|过滤|蒸发|氨的|NaCl|CuCl|电荷守恒|转移)).*(溶液|溶质|溶剂|质量分数|饱和|稀释|浓溶液|稀溶液|溶解性|溶解|配制|乳化|乳浊液|悬浊液)", "solution",
     "改溶质和水的质量，看质量分数和饱和"),
    ("biology", (), r"酸雨|pH", "ph", "改 pH，看酸碱性"),
    ("math", ("math_1", "math_2", "math_3", "math_4", "math_5", "math_6"), r"单位换算|进率|千米|厘米|毫米|分米|^米$|吨|千克|^克$|克与千克|公顷|平方千米|^亩$|面积单位|体积单位|容积单位|^升|毫升|"
     r"人民币|元、角|角、分|^秒$|时、分、秒|质量单位|长度单位|净含量|测量长度|尺子|估测长度|量长度", "measure", "拖铅笔量一量，点单位格子看换算"),
    ("math", ("math_4", "math_5", "math_7"), r"^(?!.*(次品|不等|二元|三元|方程组|图象|图像|分式|二次)).*(等式|方程|天平|等量)", "balance", "两边同时去掉、同时平均分，看天平怎样保持平衡"),
    ("math", ("math_3", "math_bx1"), r"集合|交集|并集|补集|维恩|韦恩|子集|全集|重叠", "venn", "换着看交集、并集、补集"),
    ("math", ("math_6",), r"正比例", "function", "改 k，看正比例的图像是过原点的直线",
     {"title": "正比例", "form": "linear", "params": {"k": 2, "b": 0}, "fixed": ["b"]}),
    ("math", ("math_6",), r"反比例", "function", "改 k，看 xy 的积不变、图像是曲线", {"title": "反比例", "form": "inverse", "params": {"k": 12}}),
    ("math", ("math_9",), r"一元二次方程|配方|求根公式|判别式|根与系数|因式分解法|降次", "function", "改 a、b、c，看抛物线和 x 轴有几个交点（就是方程有几个根）",
     {"title": "一元二次方程和抛物线", "form": "quadratic", "params": {"a": 1, "b": -2, "c": -3}}),
    ("math", ("math_3", "math_6"), r"^比$|比的|比值|化简比|按比|^倍|倍的|几倍", "bars", "拖线段，看两个量的比、几倍"),
    ("math", ("math_2", "math_4", "math_5", "math_9"), r"观察物体|从.*面看|三视图|视图|主视图|俯视图|左视图|搭建|拼搭|搭成|搭出|从不同方向观察|不同方向观察", "views",
     "加减小正方体，看从三个方向看到的形状"),
    ("math", ("math_1", "math_5", "math_6", "math_bx2"), r"长方体|正方体|圆柱|圆锥|棱柱|棱锥|棱台|圆台|(?<!摸)球|立体图形|多面体|旋转体|展开图|表面积|体积|容积|几何体",
     "solid", "转一转立体图形，看展开图、表面积和体积"),
    ("math", ("math_2", "math_4", "math_5", "math_8", "math_9"), r"^(?!.*(函数|图象|图像)).*(轴对称|对称轴|平移|旋转|中心对称|图形的运动|对折|翻折)", "transform",
     "拖对称轴、平移、旋转，看图形怎么动"),
    ("math", ("math_bx2", "math_xzxbx1"), r"空间向量|法向量|方向向量|向量共面|异面|空间.*直线|直线与平面|直线和平面|平面与平面|线面|面面|二面角|空间点|位置关系|平行公理|基本事实|斜线|射影|平面的垂线|直线与直线", "space",
     "在正方体里选两条直线，看位置关系和所成的角"),
    ("math", ("math_9",), r"^(?!.*(正弦|余弦|正切|三角函数)).*(圆周角|圆心角|垂径|弦|弧|圆内接|切线|切点|相切|相交|相离|直线和圆|点和圆|圆的有关性质|外接圆|内切圆|等圆|半径|直径|圆心)", "circle",
     "拖圆上的点，看圆周角、圆心角、弦"),
    ("math", ("math_8",), r"平行四边形|矩形|菱形|正方形|对角线|中点四边形", "quad", "改邻边和角，看特殊平行四边形和对角线"),
    ("math", ("math_bx2",), r"余弦定理|正弦定理|解三角形", "triangle", "拖三角形的顶点，看三条边和三个角怎样互相确定"),
    ("math", ("math_bx2",), r"向量", "vector", "拖向量的终点，看坐标运算"),
    ("math", ("math_xzxbx1",), r"^(?!.*二次函数).*(椭圆|双曲线|抛物线|离心率|焦点|准线|渐近线|圆锥曲线|焦距|长轴|短轴|实轴|虚轴)", "conic",
     "拖曲线上的点，看它到焦点的距离"),
    ("math", (), r"^(?!.*(角频率|频率分布|直方图|分布表)).*(概率|可能性|随机事件|必然事件|不可能事件|古典概型|频率|样本点|样本空间|互斥|对立事件|相互独立|摸球|硬币|骰子|等可能|基本事件|并事件|交事件)",
     "chance", "做很多次试验，看频率怎么靠近概率"),
    ("math", (), r"相关|散点图|回归|残差|最小二乘|决定系数|成对数据", "scatter", "改相关程度，看散点图和回归直线"),
    ("math", (), r"统计表|统计图|条形图|扇形图|数据收集|收集数据|整理数据|调查|划记|正字|频数|复式统计|数据的", "stats", "改数量，换条形图、扇形图、统计表"),
    # 一年级上册认数（20 以内）：数一数圆片，不用数位珠子
    ("math", ("math_1a",), r"^(?!.*(古埃及|算筹|十进制|位值|数位|加|减)).*(数字.{0,4}的认识|数字0|数一数|数物体|^数数|数数技能|数数方法|10以内的数|通过数数|使用数数)",
     "counters", "点空格一个一个放圆片，边放边数", {"mode": "count", "title": "数一数"}),
    # 竖式板只会加、减、乘，除法竖式不硬套
    ("math", ("math_2", "math_3", "math_4", "math_5"), r"^(?!.*除).*(竖式|笔算|进位|退位|验算|数位对齐|从个位算起|多位数乘|多位数加减|两位数乘|三位数乘)", "column", "一步一步算竖式，看进位和退位"),
    ("math", ("math_1", "math_2", "math_3", "math_4", "math_5"), r"^(?!.*(竖式|乘|秤|试商)).*(计数单位|数位|数级|读法|写法|读数|写数|多位数|以内的数|万以内|亿以内|认识.*数|四舍五入|近似数|满十进一|十进制|数的组成|个位|十位|百位|千位|万位|小数的意义|小数的读|小数的写|计数器|数一数|数数|数字)",
     "placevalue", "拨珠子，看数的组成和读写"),
    ("math", ("math_1", "math_2", "math_3", "math_5", "math_6", "math_7"), r"^(?!.*(小数点|数轴|缩放|不等|符号)).*(位置|方向|东南西北|东北|西北|东南|西南|指南针|上北下南|数对|第几列|第几行|列和行|路线|平面直角坐标系|象限|坐标|参照物)",
     "position", "看方向、数对或坐标怎么描述位置"),
    ("math", ("math_2", "math_4", "math_7"), r"^(?!.*(三角形|梯形|边形)).*((?<!三)角(?!形)|直线|射线|线段|量角器|垂直|平行|相交|垂线|截线|余角|补角)", "angle", "拖角的边，看度数和角的关系"),
    # 函数图只会画一次、二次、反比例；指数、对数、三角函数等不硬套，交给知识关系图和对话
    ("math", (), r"^(?!.*(指数|对数|三角|正弦|余弦|正切|幂函数|sin|cos|tan|导数|导函数|数列)).*函数", "function", "改一个参数看图像怎么变"),
    ("math", (), r"分数|分母|分子|几分之", "fraction", "在纸带或圆饼上涂一涂"),
    ("math", (), r"^(?!.*(导数|指数|幂)).*(数轴|相反数|绝对值|负数|有理数)", "numberline", "在数轴上走一走"),
    ("math", (), r"三角形", "triangle", "拖顶点，看内角和、边长、面积"),
    ("math", (), r"^(?!.*(圆|梯形|平行四边形|三角形|扇形|组合图形|表面积|压强)).*(长方形|正方形|周长|面积)", "rectangle", "拉长边，看面积和周长怎么变"),
    ("math", ("math_1", "math_2", "math_3", "math_4"), r"^(?!.*(速度|路程|安排|优化|单位换算)).*(钟|时、分|几时|经过的时间|时间)", "clock", "拖分针，看时针跟着走多少"),
    ("math", ("math_1",), r"^(?!.*(整十|100 ?以内)).*(加法|减法|加减|一共|还剩|合起来|分与合|几和几|得数)", "counters", "点圆片，一个个放进来（或划掉），看合起来、还剩几个"),
    ("math", ("math_1", "math_2"), r"凑十|破十|进位加|退位减|20 ?以内|十几", "counters", "点圆片，看凑十、破十"),
    ("math", ("math_1", "math_2", "math_3", "math_4"), r"(?<!排)除法|平均分|余数", "groups", "平均分，看每份几个、剩下几个"),
    ("math", ("math_1", "math_2", "math_3", "math_4"), r"乘法|几个几|口诀", "array", "几排几个，看乘法"),
    ("math", (), r"和差|和倍|差倍|线段图|比多少|多多少|少多少", "bars", "拖线段，看多多少、几倍"),
    ("math", (), r"相遇|追及|行程", "motion", "拖时间，看两个点怎么走"),
    ("math", (), r"统计|折线|条形", "series", "在数据图上一个个点过去看"),
    ("biology", (), r"消化|循环|呼吸|光合|蒸腾|发育|生殖|反射|食物链|过程", "steps", "一步亮一块，看过程"),
    ("chemistry", (), r"实验|操作|步骤|过滤|蒸发|制取|过程", "steps", "一步亮一块，看操作顺序"),
]
LABELS = {"fraction": "分数", "array": "点阵", "numberline": "数轴", "motion": "双点运动", "rectangle": "长方形",
          "series": "数据图", "clock": "钟面", "groups": "分组", "counters": "计数圆片", "bars": "线段图",
          "function": "函数图像", "triangle": "三角形", "steps": "逐步标注图", "lever": "杠杆", "circuit": "电路",
          "spring": "弹簧测力计", "friction": "摩擦与二力平衡", "pressure": "压强", "liquid": "液体压强",
          "buoyancy": "浮力", "pulley": "滑轮", "optics": "光的反射和折射", "lens": "凸透镜成像",
          "ohm": "欧姆定律", "energy": "动能和势能", "concept": "知识关系图", "cell": "细胞结构",
          "particles": "分子运动", "atom": "原子结构", "reaction": "化学方程式配平",
          "wave": "波和振动", "magnet": "磁场", "field": "电场",
          "genetics": "遗传图解", "ph": "酸碱度", "solution": "溶液的浓度", "organic": "有机物结构",
          "circle": "圆的性质", "quad": "平行四边形", "vector": "平面向量", "conic": "圆锥曲线",
          "chance": "概率和频率", "stats": "统计图表", "scatter": "散点图和回归",
          "placevalue": "计数器和数位", "column": "竖式计算", "position": "位置和方向", "angle": "角和平行线",
          "views": "观察物体", "solid": "立体图形", "transform": "图形的运动", "space": "空间的线和面",
          "balance": "天平和方程", "measure": "测量和单位", "venn": "集合和维恩图"}
# 能直接用的参数（换上这一关的 node，数值按要讲的内容改）。steps、series 要按这一关的内容写，不给现成的。
EXAMPLES = {
    "fraction": {"type": "fraction", "title": "平均分成八份", "parts": 8, "shade": 1, "shape": "bar"},
    "array": {"type": "array", "title": "一排有四个", "rows": 2, "cols": 4},
    "numberline": {"type": "numberline", "title": "在数轴上走", "from": -6, "to": 6, "start": -2, "end": 0},
    "motion": {"type": "motion", "title": "两点相向而行", "from": 0, "to": 12,
               "frames": [{"t": 0, "p": 0, "q": 12}, {"t": 4, "p": 4, "q": 4}]},
    "rectangle": {"type": "rectangle", "title": "长方形", "w": 5, "h": 3, "show": "both"},
    "clock": {"type": "clock", "title": "钟面", "h": 3, "m": 0},
    "groups": {"type": "groups", "title": "平均分", "mode": "divide", "total": 13, "groups": 4},
    "counters": {"type": "counters", "title": "凑十", "count": 9, "mode": "add", "n": 0},
    "bars": {"type": "bars", "title": "比一比", "rows": [{"label": "甲", "value": 30}, {"label": "乙", "value": 18, "move": True}]},
    "function": {"type": "function", "title": "一次函数", "form": "linear", "params": {"k": 1, "b": 0}},
    "triangle": {"type": "triangle", "title": "拖一拖三角形", "points": [[1, 1], [9, 1], [4, 6]]},
    "lever": {"type": "lever", "title": "让杠杆平衡", "left": {"weight": 3, "arm": 4}, "right": {"weight": 2, "arm": 3},
              "fixed": ["leftWeight", "leftArm"]},
    "circuit": {"type": "circuit", "title": "串联电路", "layout": "series", "bulbs": 2, "closed": True},
    "spring": {"type": "spring", "title": "挂钩码", "n": 0},
    "friction": {"type": "friction", "title": "拉木块"},
    "pressure": {"type": "pressure", "title": "砖块压海绵"},
    "liquid": {"type": "liquid", "title": "液体内部的压强", "depth": 0},
    "buoyancy": {"type": "buoyancy", "title": "浮力"},
    "pulley": {"type": "pulley", "title": "滑轮", "kind": "fixed"},
    "optics": {"type": "optics", "title": "光的反射", "mode": "reflect", "angle": 40},
    "lens": {"type": "lens", "title": "凸透镜成像", "f": 10, "u": 30},
    "ohm": {"type": "ohm", "title": "电流和电压、电阻的关系", "voltage": 3, "resistor": 10},
    "energy": {"type": "energy", "title": "动能和势能的转化", "height": 2},
    "particles": {"type": "particles", "title": "分子在不停地运动", "mode": "state", "temp": 20},
    "atom": {"type": "atom", "title": "原子的结构", "z": 11},
    "reaction": {"type": "reaction", "title": "配平化学方程式", "reaction": "h2o"},
    "wave": {"type": "wave", "title": "声音的波形", "mode": "sound"},
    "magnet": {"type": "magnet", "title": "条形磁体的磁场", "mode": "bar"},
    "field": {"type": "field", "title": "两个点电荷的电场", "q1": 2, "q2": -2},
    "genetics": {"type": "genetics", "title": "一对相对性状的杂交", "p1": "Dd", "p2": "Dd"},
    "ph": {"type": "ph", "title": "溶液的酸碱度", "ph": 7},
    "solution": {"type": "solution", "title": "溶质的质量分数", "mass": 10, "water": 100},
    "organic": {"type": "organic", "title": "乙醇的结构", "molecule": "ethanol"},
    "circle": {"type": "circle", "title": "圆周角和圆心角"},
    "quad": {"type": "quad", "title": "平行四边形的对角线", "side": 3, "angle": 60},
    "vector": {"type": "vector", "title": "向量的加法", "mode": "add", "a": [3, 1], "b": [1, 3]},
    "conic": {"type": "conic", "title": "椭圆的定义", "mode": "ellipse", "a": 5, "b": 3},
    "chance": {"type": "chance", "title": "抛硬币的频率", "mode": "coin", "trials": 100},
    "stats": {"type": "stats", "title": "最喜欢的水果", "chart": "bar"},
    "scatter": {"type": "scatter", "title": "成对数据的相关性", "r": 0.8},
    "placevalue": {"type": "placevalue", "title": "数的组成", "places": 4, "number": 2305},
    "column": {"type": "column", "title": "笔算加法", "op": "add", "a": 47, "b": 38},
    "position": {"type": "position", "title": "认识方向", "mode": "direction"},
    "angle": {"type": "angle", "title": "角的度量", "mode": "measure", "angle": 60},
    "views": {"type": "views", "title": "从三个方向观察", "heights": [[1, 1, 0], [2, 1, 1]]},
    "solid": {"type": "solid", "title": "长方体", "shape": "cuboid"},
    "transform": {"type": "transform", "title": "轴对称图形", "mode": "reflect"},
    "space": {"type": "space", "title": "空间两条直线的位置关系", "mode": "lines", "lines": ["AB", "CC1"]},
    "balance": {"type": "balance", "title": "用天平解方程", "a": 2, "b": 3, "c": 11},
    "measure": {"type": "measure", "title": "量一量", "mode": "ruler"},
    "venn": {"type": "venn", "title": "两个圈的重叠", "a": [2, 4, 6, 8, 10, 12], "b": [3, 6, 9, 12]},
}


CONCEPT_USE = "看这一关属于什么、包括什么、和哪些知识点容易混，点卡片看定义和例子"
REL_ORDER = ("对比", "属于", "同类", "包括", "所在整体", "组成部分", "相关", "先学", "后学", "同一节")


def concept_cards(spec):
    """知识关系图的卡片：这一关 + 最多 8 张相关的（从图谱的 is_a、is_part_of、relates_to、先修和同一节里挑）。"""
    node = spec["node"]
    g = graph(X.subject_of(node))

    def card(j, rel):
        n = g.nodes[j]
        c = {"name": n["name"], "rel": rel, "def": (n.get("definition") or n.get("description") or "").strip()[:160]}
        if n.get("formula"):
            c["formula"] = str(n["formula"])[:80]
        if n.get("examples"):
            c["ex"] = [str(e)[:40] for e in n["examples"][:4]]
        how = g.rel_text.get((node, j)) or g.rel_text.get((j, node))
        if how and j != node:
            c["how"] = how[:120]
        return c

    cards, seen = [card(node, "")], {node}

    def add(ids, rel, limit):
        k = 0
        for j in ids:
            if len(cards) >= 9 or k >= limit:
                return
            if j in seen or g.nodes.get(j, {}).get("kind") not in ("concept", "skill"):
                continue
            seen.add(j)
            cards.append(card(j, rel))
            k += 1

    parents = g.out["is_a"].get(node, [])
    wholes = g.out["is_part_of"].get(node, [])
    add(spec.get("with", []), "对比", 4)
    add(parents, "属于", 1)
    add([s for p in parents for s in g.inn["is_a"].get(p, [])], "同类", 3)
    add(g.inn["is_a"].get(node, []), "包括", 3)
    add(wholes, "所在整体", 1)
    add(g.inn["is_part_of"].get(node, []), "组成部分", 3)
    add(g.out["relates_to"].get(node, []) + g.inn["relates_to"].get(node, []), "相关", 3)
    add(g.inn["prerequisites_for"].get(node, []), "先学", 2)
    add(g.out["prerequisites_for"].get(node, []), "后学", 1)
    if len(cards) < 5:
        sec = g.nodes[node].get("section")
        add([j for j, n in g.nodes.items() if sec and n.get("section") == sec], "同一节", 5 - len(cards))
    return cards


# 带内容的现成画板（过程、变化规律）排在通用规则前面
import demo_presets as P  # noqa: E402
SUGGEST = [(subject, books, pattern, spec["type"], use, spec) for subject, books, pattern, use, spec in P.PRESETS] + SUGGEST


def cell_spec(example, name):
    """细胞结构图：这一关讲的是哪个结构就先选中它；动物细胞才有的就换成动物细胞。"""
    out = dict(example)
    if "动物细胞" in name:
        out["kind"] = "animal"
    for word, key in CELL_PARTS.items():
        if word in name:
            if key in CELL_ANIMAL_ONLY:
                out["kind"] = "animal"
            if key in CELL_PLANT_ONLY:
                out["kind"] = "plant"
            if key in CELL_SENIOR:
                out["level"] = "senior"
            out["focus"] = key
            break
    return out


# 一年级认数：(知识点里的词, 空格数, 一开始放好的个数)
COUNT_WORDS = [(r"1 ?(到|～|~|-) ?5", 5, 0), (r"数字 ?0", 5, 0), (r"6", 7, 5), (r"7", 7, 5), (r"8|9", 9, 7), (r"10", 10, 0)]

# 开图前的核对：图谱只按名字配图，默认参数不一定合这一关（放大镜默认是照相机的物距、一年级认数默认 36），
# 每次推画板前 AI 都要自己核对一遍。kg.py、技能说明、工具说明都引用这一句
CHECK = ("开图前先核对三件事：①画板类型讲的就是这一关的内容吗；②初始数值合不合这一关和孩子的年级"
         "（比如讲放大镜，物体要在焦点以内；一年级认 1 到 5，就给 5 个以内的东西）；③演示出来的现象和要讲的一致吗。"
         "数值不对就按 build/demo.md 改 spec 再开；画板讲不了这一关，就不开，继续在左侧一问一答。")

def plan(tips):
    """这一关怎么用画板，三档：
    open  按知识点名字配上的专门画板，新授一开始就主动打开；
    judge 按小节、单元名字配上的，不一定贴合，AI 先判断合不合适；
    talk  只有知识关系图，以一问一答为主。
    返回 (档, 画板名字)。名字用画板标题（凹透镜就叫「凹透镜成像」），没有标题用画板种类名。"""
    first = next((t for t in tips if t["spec"]), None)
    if not first or first["type"] == "concept":
        return "talk", ""
    name = first["spec"].get("title") or LABELS[first["type"]]
    return ("open" if first["match"] == "name" else "judge"), name


# 知识点名字对上了规则，但画板只是沾边（电磁波拿绳上的横波、函数建模拿一次函数图）：降成「AI 先判断」，不自动开
WEAK = {
    "physics": r"电磁波|磁浮|磁悬浮|磁记录|磁性材料|电磁现象|交变电流|射频|热效应|家庭电路|空气开关|总开关|惯性参考系|非惯性|日心说|地心说|重力加速度|密度随温度",
    "math": r"古埃及|方程的图象|模型|建模|复合函数|链式法则|正态|零点存在|分段函数|二面角",
    "chemistry": r"乳浊液|悬浊液|乳化|植物激素|聚丙烯|聚氯乙烯|氨基酸|蛋白质|温室效应|危险|爆炸|水解|物理性质|工业应用",
    "biology": r"融合遗传|染色体组|倍性|多倍体|基因型频率|发酵工程|工业|食品添加剂|微生物培养|混合菌种|条件优化|过程监测|"
               r"疫苗|HIV|免疫缺陷|基于证据|兴奋剂|毒品|记忆|进化研究的证据|进化的大致历程|乙烯利|缓冲|衰老|红外|数量特征|酶制剂",
}


def suggest(graph, node):
    """这一关有没有现成的画板：最多两种，带能直接用的参数。"""
    n = graph.nodes.get(node) or {}
    if n.get("kind") not in ("concept", "skill"):
        return []
    where = graph.where(node)
    texts = [n.get("name", ""), where.get("section") or "", where.get("unitName") or ""]
    out = []
    for level, text in zip(("name", "section", "unit"), texts):
        for subject, books, pattern, kind, use, *extra in SUGGEST:
            if (subject == graph.subject and (not books or node.startswith(books))
                    and re.search(pattern, text) and kind not in [o["type"] for o in out]):
                example = dict(EXAMPLES.get(kind) or {}, **(extra[0] if extra else {}))
                if example:
                    example["type"] = kind
                if kind == "cell":
                    example = cell_spec(example, n.get("name", ""))
                elif kind == "reaction":
                    hit = next(((w, r) for w, r in REACTION_WORDS if re.search(w, n.get("name", ""))), None)
                    if hit and hit[1] is None:
                        continue
                    word = hit[1] if hit else None
                    if word is None:
                        # 画板里没有这个反应（比如硫燃烧、蜡烛燃烧）就不硬套；只有讲一般规律时才拿氢气燃烧当例子
                        if not re.search(r"质量守恒|化学方程式|化学反应|化合反应|反应物|生成物|配平|微观|化学变化|重新组合|分子.*原子", n.get("name", "")):
                            continue
                        word = "h2o"
                        example["title"] = "例：氢气燃烧的微观过程"
                    example["reaction"] = word
                elif kind in MODE_WORDS and not (kind == "vector" and graph.subject == "physics"):
                    word = next((m for w, m in MODE_WORDS[kind] if re.search(w, n.get("name", ""))), None)
                    if word:
                        example["mode"] = word
                        if word == "scale":
                            example.pop("b", None)
                        if kind == "transform":
                            example = {"type": "transform", "title": {"translate": "平移", "rotate": "旋转"}[word], "mode": word}
                            if "中心对称" in n.get("name", ""):
                                example.update(angle=180, title="中心对称")
                        if kind == "space":
                            example = {"type": "space", "title": "直线和平面的位置关系", "mode": "plane", "line": "AC1", "plane": "ABCD"}
                        if kind == "column":
                            example = {"type": "column", "title": {"sub": "笔算减法", "mul": "笔算乘法"}[word], "op": word, **({"a": 62, "b": 27} if word == "sub" else {"a": 124, "b": 23})}
                            if word == "mul" and "一位数" in n.get("name", ""):
                                example["b"] = 3
                            if "小数" in n.get("name", ""):
                                if word == "mul":
                                    continue   # 竖式板的乘法只算整数，小数乘法不拿整数乘法凑数
                                example.update(a=8.5, b=2.76, title="小数减法竖式")
                        if kind == "position" and word in ("pair", "coord"):
                            example["title"] = "用数对表示位置" if word == "pair" else "平面直角坐标系"
                        if kind == "chance" and word == "two":
                            example.pop("trials", None)
                        if kind == "stats":
                            example["chart"] = word
                            del example["mode"]
                        if kind == "conic":
                            example = {"type": "conic", "title": {"hyperbola": "双曲线", "parabola": "抛物线"}[word], "mode": word}
                elif kind == "function" and not extra:
                    src = n.get("name", "") + "｜" + text
                    if "反比例" in src:
                        example = {"type": "function", "title": "反比例函数", "form": "inverse", "params": {"k": 6}}
                    elif re.search(r"二次|抛物线", src):
                        simple = re.search(r"ax\^?2(?!\s*\+)|y\s*=\s*ax²(?!\s*\+)", n.get("name", ""))
                        example = {"type": "function", "title": "二次函数", "form": "quadratic", "params": {"a": 1, "b": 0 if simple else -2, "c": 0 if simple else -3}}
                    elif "正比例" in src:
                        example = {"type": "function", "title": "正比例函数", "form": "linear", "params": {"k": 2, "b": 0}, "fixed": ["b"]}
                    elif "一次" not in src:
                        example["title"] = (n.get("name", "") or "函数的图像")[:20]
                elif kind == "counters" and re.search(r"退位|破十", n.get("name", "")):
                    example = {"type": "counters", "title": "破十法", "mode": "take", "count": 13}
                elif kind == "counters" and example.get("mode") == "count":
                    # 一年级认数：按这一关的数给空格，不从 36 开始
                    name = n.get("name", "")
                    top, have = next(((t, h) for w, t, h in COUNT_WORDS if re.search(w, name)), (10, 0))
                    example.update(count=top, n=have, title=name[:20] or "数一数")
                elif kind == "counters" and node.startswith("math_1") and not re.search(r"凑十|进位", n.get("name", "")):
                    if re.search(r"从 ?10 ?减|10 ?减|十减", n.get("name", "")):
                        example = {"type": "counters", "title": "从 10 里减", "mode": "take", "count": 10}
                    elif re.search(r"减|还剩|去掉", n.get("name", "")):
                        example = {"type": "counters", "title": "还剩几个", "mode": "take", "count": 6}
                    else:
                        example = {"type": "counters", "title": "合起来是几", "mode": "add", "count": 3, "n": 0}
                elif kind == "solid":
                    name = n.get("name", "")
                    shape = next((m for w, m in SOLID_WORDS if re.search(w, name)), "cuboid")
                    example = {"type": "solid", "title": name[:20] or "立体图形", "shape": shape}
                    if shape in ("cube", "cuboid", "cylinder", "cone") and re.search(r"展开|表面积|侧面", name):
                        example["unfold"] = True
                elif kind == "measure":
                    name = n.get("name", "")
                    fam = next((f for w, f in UNIT_WORDS if re.search(w, name)), None)
                    if "时间" in name:
                        fam = "time"
                    if graph.subject == "physics" or re.search(r"测量|尺|估测|估计|量长|^厘米$|^毫米$", name) or (fam is None and not re.search(r"单位|进率|换算", name)):
                        example = {"type": "measure", "title": name[:20] or "量一量", "mode": "ruler"}
                        if graph.subject == "physics" or "毫米" in name or node.split("_")[1][:1] in "3456":
                            example.update(unit="mm", end=7.4)
                    else:
                        example = {"type": "measure", "title": name[:20], "mode": "convert", "family": fam or "length"}
                elif kind == "venn":
                    name = n.get("name", "")
                    show = next((m for w, m in (("补集|全集", "complement"), ("并集", "union"), ("交集", "intersection")) if re.search(w, name)), None)
                    if node.split("_")[1].startswith(("bx", "xzx")):
                        example = {"type": "venn", "title": name[:20] or "集合", "a": [1, 2, 3, 4], "b": [3, 4, 5, 6], "universe": [1, 2, 3, 4, 5, 6, 7, 8],
                                   "show": show or "intersection"}
                    else:
                        example = {"type": "venn", "title": "两项都参加的同学", "nameA": "跳绳", "nameB": "踢毽子", "a": ["小明", "小红", "小刚", "小丽", "小军"],
                                   "b": ["小红", "小丽", "小华", "小强"], "show": "union" if show == "union" or "重叠" in name else show or "intersection"}
                elif kind == "placevalue":
                    name, book = n.get("name", ""), node.split("_")[1][:1]
                    if "小数" in name or book == "5":
                        example.update(places=2, decimals=2, number=3.25, title="小数的组成")
                    elif re.search(r"亿|多位数|数级|分级", name) or book == "4":
                        example.update(places=9, number=302400000, title="多位数的读写")
                    elif re.search(r"万", name) or book in "23":
                        example.update(places=5, number=40506 if book != "2" else 3050, title="万以内的数")
                        if book == "2":
                            example["places"] = 4
                    elif book == "1":
                        example.update(places=2, number=36, title="100 以内的数")
                elif kind == "column" and "小数" in n.get("name", ""):
                    # 竖式板的乘法只算整数，小数乘法不拿整数乘法凑数
                    if example.get("op") == "mul":
                        continue
                    example.update(a=3.45, b=1.8, title="小数加法竖式")
                elif kind == "lens" and example.get("lens") != "concave":
                    # 凸透镜默认物距 30 cm 是照相机；讲放大镜要放在焦点以内，讲投影仪放在 1 倍和 2 倍焦距之间
                    name = n.get("name", "")
                    for word, u, title in (("放大镜", 6, "放大镜成像"), ("投影仪|幻灯", 15, "投影仪成像"), ("照相机", 30, "照相机成像")):
                        if re.search(word, name):
                            example.update(u=u, title=title)
                            break
                elif kind == "organic":
                    molecule = next((m for w, m in MOLECULE_WORDS if re.search(w, n.get("name", ""))), None)
                    if molecule is None:
                        # 塑料、纤维、白色污染这类关卡没有对应的分子，不拿甲烷凑数
                        if not re.search(r"有机物|有机化合物|结构式|碳骨架|碳链|碳环|烃|同分异构|官能团|球棍|空间结构", n.get("name", "")):
                            continue
                        molecule = "methane"
                    example["molecule"] = molecule
                    example["title"] = n.get("name", "")[:20] or example["title"]
                elif kind == "genetics":
                    name = n.get("name", "")
                    if re.search(r"伴性|伴X|色盲|血友病|性染色体", name):
                        example = {"type": "genetics", "title": "红绿色盲的遗传", "mode": "sex", "p1": "XBXb", "p2": "XBY"}
                    elif re.search(r"两对|自由组合|9\s*[:：]\s*3|非等位|重组", name):
                        example = {"type": "genetics", "title": "两对相对性状的杂交", "mode": "two", "p1": "YyRr", "p2": "YyRr"}
                    elif re.search(r"测交", name):
                        example["p2"] = "dd"
                elif kind == "ph" and re.search(r"滴定", n.get("name", "")):
                    example = {"type": "ph", "title": "酸碱中和滴定", "mode": "titration", "volume": 10}
                elif kind == "solution" and re.search(r"稀释", n.get("name", "")):
                    example = {"type": "solution", "title": "溶液的稀释", "mode": "dilute"}
                elif kind == "particles" and "扩散" in n.get("name", ""):
                    example.update(mode="diffuse", title="扩散")
                elif kind == "atom":
                    z = next((i + 1 for i, c in enumerate(ELEMENTS) if c + "原子" in n.get("name", "")
                              or c + "元素" in n.get("name", "")), None)
                    if z:
                        example["z"] = z
                    if graph.subject == "chemistry" and not node.startswith("chemistry_9"):
                        example["level"] = "senior"
                out.append({"type": kind, "use": use, "match": level,
                            "spec": dict({"node": node}, **example) if example else None})
            if len(out) == 2:
                break
        if out:
            break
    if out and out[0]["match"] == "name" and graph.subject in WEAK and re.search(WEAK[graph.subject], n.get("name", "")):
        out[0]["match"] = "weak"
    # 没有现成参数的（逐步图、一般数据图要按这一关的内容写）或者什么都没对上：保底给知识关系图，参数图谱自己填
    if not any(o["spec"] for o in out):
        out = out[:1] + [{"type": "concept", "use": CONCEPT_USE, "match": "fallback",
                          "spec": {"node": node, "type": "concept", "title": n.get("name", "")[:30] or "知识关系图"}}]
    return out


def render(spec):
    tpl = X.read_text(os.path.join(X.ASSETS_DIR, "demo", "demo.html"))
    # 观察问题只给对话中的 Agent。旧版参数重开时也不要把问题带进画板。
    board = {k: v for k, v in spec.items() if k not in ("question", "with")}
    if spec.get("type") == "concept":
        board["cards"] = concept_cards(spec)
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
    "spring": "用下面的加减号一个一个挂钩码，看指针往下走多少",
    "friction": "用下面的滑块慢慢加大拉力，看木块什么时候开始动",
    "pressure": "换砖块的放法、加砝码，看海绵陷多深",
    "liquid": "拖探头上的黄点往下放，看 U 形管两边液面的高度差",
    "buoyancy": "拖铝块上的黄点，把它慢慢放进液体里，看测力计读数怎么变",
    "pulley": "拖绳子末端的黄点拉绳子，看拉力多大、绳端要拉多长",
    "optics": "拖光源上的黄点改变入射角，看反射光、折射光往哪走",
    "lens": "拖蜡烛顶上的黄点，左右移动改变物距，看像的位置和大小",
    "ohm": "用下面的滑块改电压、换电阻，看电流表、电压表的读数",
    "energy": "拖小球上的黄点，让它沿轨道滚，看重力势能和动能怎么此消彼长",
    "concept": "点一张张卡片，看它和这一关是什么关系、定义和例子",
    "cell": "直接点细胞里的结构，看它叫什么、有什么用；下面的滑块换植物细胞、动物细胞",
    "particles": "用下面的滑块改温度，看分子运动得多快、排列得多紧",
    "atom": "用下面的滑块改质子数、中子数、电子数，看是哪种元素，是原子还是离子，核外电子怎么排",
    "reaction": "用下面的加减号改每种物质前面的系数，看两边各种原子的个数是不是相等",
    "wave": "用下面的滑块改振幅、频率（或波长、周期），看波形怎么变",
    "magnet": "拖黄点挪小磁针，看各处磁场的方向；下面的开关调转磁体或电流方向、显示磁感线",
    "field": "拖黄点挪电荷和试探电荷，下面的滑块改电荷的正负和大小，看电场线和受力",
    "genetics": "用下面的滑块改两个亲本的基因型，看棋盘里子代的基因型和表型比例",
    "ph": "用下面的滑块改 pH 和指示剂（或滴加的 NaOH 溶液），看颜色和酸碱性",
    "solution": "用下面的滑块改溶质和水的质量，看溶质质量分数，加多了会溶不了",
    "organic": "用下面的滑块换分子、换成球棍模型，看分子式、结构简式和官能团",
    "circle": "拖圆上的黄点（或下面的滑块），看角、弦和距离怎么变、哪些不变",
    "quad": "拖顶点 D 或用下面的滑块改邻边和角，看什么时候变成矩形、菱形、正方形，对角线有什么性质",
    "vector": "拖向量终点的黄点，看坐标和运算结果",
    "conic": "拖曲线上的点 P，下面的滑块改 a、b（或 p），看到焦点的距离",
    "chance": "用下面的滑块加试验次数、换一组试验，看频率怎么靠近概率；两个骰子时点格子选点数之和",
    "stats": "拖直条的顶端改数量，下面的滑块换条形图、扇形图、统计表",
    "scatter": "用下面的滑块改相关程度、显示残差、换一组数据，看相关系数和回归直线",
    "placevalue": "拖每一档上面的黄点拨珠子，看这个数怎么写、怎么读",
    "column": "用下面的滑块一步一步往下算，看每一位怎么算、哪里进位或退位",
    "position": "拖黄点或点地点，看方向、数对或坐标怎么说",
    "angle": "拖角的边（或截线），看度数和角的关系",
    "views": "点「从上面看」里的格子加一层小正方体，看三个方向看到的形状",
    "solid": "拖黄点转一转，下面的滑块改尺寸、换成展开图，看表面积和体积",
    "transform": "拖对称轴（或用下面的滑块平移、旋转），看图形怎么动、哪些不变",
    "space": "用下面的滑块在正方体里选两条直线（或一条直线和一个平面），看位置关系和所成的角",
    "balance": "两边同时去掉砝码、同时平均分，看天平怎样一直保持平衡，解出 x",
    "measure": "拖铅笔两端量长度（或点单位格子），看读数和单位换算",
    "venn": "换着看交集、并集、补集，看哪些元素被选中",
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
    elif spec["type"] == "ohm" and spec.get("mode") == "rheostat":
        action = "拖滑动变阻器上的黄点左右移动，也可以用下面的滑块改电压、换电阻，看电流表、电压表怎么变"
    elif spec["type"] == "counters":
        action = {"add": "点空格放进一个圆片，再点一次拿走", "count": "点空格一个一个放圆片，边放边数"}.get(
            spec.get("mode"), "直接点圆片，点一个划掉一个，再点一次放回来")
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
        X.note_usage(args.home)
    except (OSError, ValueError) as e:
        X.fail(str(e))


if __name__ == "__main__":
    main()
