"""讲解演示、单元样题和学习台的集成检查。只读样例，学习档案使用临时目录。"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "xgteacher-self-study-skills"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
import demo
import mcp_server as panel
import practice
import xglib as X


class Demo(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve()
        env = patch.dict(os.environ, XG_LOG_DIR=str(self.home / "logs"), XG_UPDATE_OFF="1",
                         XG_MCP_CONFIG=str(self.home / "no-config"))
        env.start()
        self.addCleanup(env.stop)
        self.lr = X.Learner(str(self.home))
        self.spec = dict(node="math_3a_rjb_cpt26", title="八等份", question="涂了几份？",
                         type="fraction", parts=8, shade=1)

    def run_cli(self, script, *args):
        r = subprocess.run([sys.executable, str(SCRIPTS / script), *args, "--home", str(self.home)],
                           text=True, capture_output=True, cwd=self.home)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def call(self, name, **args):
        r = panel.call_tool(name, dict(workspace=str(self.home), **args))
        return r["structuredContent"]

    def test_offline_page_and_examples(self):
        out = self.run_cli("demo.py", "build", "--json", json.dumps(self.spec))
        self.assertIn("点圆饼", out["next"])
        self.assertNotIn("滑块", out["next"])
        self.assertIn("点纸带", demo.interaction_prompt(dict(self.spec, shape="bar")))
        self.assertIn("滑块", demo.interaction_prompt(dict(type="motion")))
        self.assertEqual(out["panel"]["tool"], "xg_open_demo")
        self.assertEqual(out["panel"]["args"]["workspace"], str(self.home))
        html = Path(out["page"]).read_text()
        self.assertIn("window.XG_DEMO =", html)
        self.assertNotIn("/*__XG_DEMO__*/", html)
        self.assertIn("data:image/jpeg;base64,", html)
        self.assertEqual(self.spec, demo.load(self.lr, out["session"]))
        self.assertFalse(Path(self.lr.progress_path).exists())
        docs = (SKILL / "build/demo.md").read_text()
        examples = [json.loads(s) for s in re.findall(r"```json\s+(.*?)```", docs, re.S)]
        for example in examples:
            demo.validate(example)
        self.assertEqual({spec["type"] for spec in examples} | {self.spec["type"]}, set(demo.FIELDS))

    def test_questions_stay_in_agent_chat_for_new_and_existing_boards(self):
        legacy = demo.build(self.lr, self.spec)
        no_question = {k: v for k, v in self.spec.items() if k != "question"}
        html = Path(legacy["page"]).read_text()
        self.assertEqual(legacy["question"], self.spec["question"])
        self.assertEqual(html, demo.render(no_question))
        self.assertNotIn('id="question"', html)
        self.assertNotRegex(html, r"<(?:textarea|form)\b|XGHost\.say|xg_save_practice")
        self.assertIn('id="board"', html)
        self.assertIn('id="reset"', html)

    def test_invalid_specs_and_text(self):
        params = [
            dict(shade=9), dict(shade=False), dict(parts=1), dict(shape="pie"), dict(extra=8),
            dict(node="math_3a_rjb_ch8"), dict(node="no_subject"), dict(title=""), dict(question=" ")]
        for invalid in params:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                demo.validate(dict(self.spec, **invalid))
        common = dict(node=self.spec["node"], title="试一试", question="哪里变了？")
        for invalid in [dict(type="array", rows=11, cols=2), dict(type="rectangle", w=0, h=1),
                        {"type":"numberline", "from":-10, "to":6, "start":7, "end":4},
                        dict(type="series", xLabel="甲", yLabel="乙", points=[dict(x=0,y=1),dict(x=0,y=2)]),
                        dict(type="series", xLabel="甲", yLabel="乙", points=[dict(x=0,y=1),dict(x=1,y=float("nan"))])]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                demo.validate(dict(common, **invalid))
        motion = {**common, "type":"motion", "from":-6, "to":6,
                  "frames":[dict(t=0,p=-6,q=6),dict(t=4,p=6,q=2),dict(t=12,p=-2,q=-6)]}
        demo.validate(motion)
        for bad in [dict(tick=121), dict(to=3), dict(frames=list(reversed(motion["frames"])))]:
            with self.assertRaises(ValueError):
                demo.validate(dict(motion, **bad))
        rendered = demo.render(dict(self.spec, title="</script><b>"))
        self.assertNotIn("</script><b>", rendered)
        with self.assertRaises(panel.ToolError):
            self.call("xg_open_demo", session="absent")

    def test_demo_delivery_preserves_exercise_and_stars(self):
        self.run_cli("learner.py", "init", "--nickname", "小禾", "--birth", "2018-03", "--grade", "3",
                     "--term", "上", "--unit", "8", "--subject", "math")
        progress = Path(self.lr.progress_path).read_bytes()
        sample = SKILL / "build/examples/primary.json"
        lesson = self.run_cli("practice.py", "build", str(sample))
        exercise = self.call("xg_open_practice", session=lesson["session"])
        self.assertEqual(exercise["items"], 1)
        demo_out = demo.build(self.lr, self.spec)
        session = demo_out["session"]
        self.call("xg_desk_poll", page=panel.current_page_version())
        self.assertTrue(self.call("xg_open_demo", session=session)["deskOpen"])
        s = self.call("xg_desk_poll")
        self.assertEqual(s["demo"]["session"], session)
        self.assertEqual(s["pending"]["session"], lesson["session"])
        html = self.call("xg_page_data", kind="demo_page", session=session)["html"]
        self.assertEqual(html, Path(demo_out["page"]).read_text())
        active = self.call("xg_desk_poll")
        self.assertIsNone(active["demo"])
        self.assertEqual((active["demoSession"], active["demoAt"]), (session, s["demo"]["at"]))
        before = panel.desk_state(self.lr)
        for _ in range(2):
            self.assertTrue(self.call("xg_clear_demo", session=session)["cleared"])
        self.assertEqual(panel.desk_state(self.lr), before)
        for _ in range(2):
            cleared = self.call("xg_desk_poll")
            self.assertEqual([cleared[k] for k in ("demo", "demoSession", "demoAt")], [None] * 3)
            self.assertEqual(cleared["pending"], s["pending"])
            self.assertEqual(cleared["progressVersion"], s["progressVersion"])
        self.call("xg_open_demo", session=session)
        self.call("xg_open_practice", session=lesson["session"])
        self.assertIsNone(self.call("xg_desk_poll")["demoSession"])
        self.call("xg_desk_poll", page="v1.6.2")
        old = self.call("xg_open_demo", session=session)
        self.assertTrue(old["stalePage"])
        self.assertEqual(old["page"], demo_out["page"])
        offline = self.call("xg_open_demo", spec=self.spec)
        self.assertTrue(offline["stalePage"] and Path(offline["page"]).is_file())
        self.assertIsNone(self.call("xg_desk_poll")["demo"])
        self.assertEqual(progress, Path(self.lr.progress_path).read_bytes())
        self.assertFalse(list(Path(self.lr.records_dir).glob("*.json")))

    def test_direct_demo_only_renders_on_demand(self):
        spec = self.spec.copy()
        spec.pop("question")
        # 还没建档时也可以使用离线画板。
        offline = self.call("xg_open_demo", spec=spec)
        self.assertTrue(Path(offline["page"]).is_file())
        self.assertFalse(Path(self.lr.progress_path).exists())
        self.run_cli("learner.py", "init", "--nickname", "小禾", "--birth", "2018-03", "--grade", "3",
                     "--term", "上", "--unit", "8", "--subject", "math")
        self.call("xg_desk_poll", page=panel.current_page_version())
        with patch.object(demo, "render", wraps=demo.render) as render:
            out = self.call("xg_open_demo", spec=spec)
            self.assertTrue(out["deskOpen"])
            self.assertIsNone(out["question"])
            session = out["session"]
            self.assertEqual(demo.load(self.lr, session), spec)
            self.assertFalse((Path(self.lr.dir) / "讲解演示" / (session + ".html")).exists())
            pending = self.call("xg_desk_poll")
            self.assertEqual((pending["demoSession"], pending["demoAt"]), (session, out["demoAt"]))
            render.assert_not_called()
            html = self.call("xg_page_data", kind="demo_page", session=session, demoAt=out["demoAt"])["html"]
            self.assertIn("window.XG_DEMO =", html)
            render.assert_called_once_with(spec)
        for args in [{}, dict(spec=spec, session=session), dict(spec=dict(spec, shade=99))]:
            with self.subTest(args=args), self.assertRaises(panel.ToolError):
                self.call("xg_open_demo", **args)
        with self.assertRaises(panel.ToolError):
            self.call("xg_clear_demo", session="../")
        self.assertEqual(self.call("xg_desk_poll")["demoSession"], session)
        self.assertNotIn(self.spec["question"], panel.brief({"spec": self.spec}))

    def test_stale_demo_requests_cannot_erase_or_consume_a_new_board(self):
        self.run_cli("learner.py", "init", "--nickname", "小禾", "--birth", "2018-03", "--grade", "3",
                     "--term", "上", "--unit", "8", "--subject", "math")
        first = self.call("xg_open_demo", spec=self.spec)
        second = self.call("xg_open_demo", spec=dict(self.spec, shade=2))
        session = second["session"]
        latest = self.call("xg_open_demo", session=session)
        self.assertFalse(self.call("xg_clear_demo", session=first["session"])["cleared"])
        self.assertFalse(self.call("xg_clear_demo", session=session, demoAt=second["demoAt"])["cleared"])
        for stale in [first, second]:
            with self.assertRaises(panel.ToolError):
                self.call("xg_page_data", kind="demo_page", session=stale["session"], demoAt=stale["demoAt"])
        pending = self.call("xg_desk_poll")["demo"]
        self.assertEqual((pending["session"], pending["at"]), (session, latest["demoAt"]))
        # 页面数据还在渲染时老师擦掉了画板，返回的旧图不能再次弹出。
        def clear_during_render(spec):
            self.call("xg_clear_demo", session=session)
            return "late"
        with patch.object(demo, "render", clear_during_render), self.assertRaises(panel.ToolError):
            self.call("xg_page_data", kind="demo_page", session=session, demoAt=latest["demoAt"])
        self.assertIsNone(self.call("xg_desk_poll")["demoSession"])

    def test_new_board_types_reject_bad_params(self):
        common = dict(node="math_3a_rjb_cpt26", title="试一试")
        bad = [
            dict(type="optics", mode="mirror"),
            dict(type="optics", mode="reflect", medium="water"),
            dict(type="optics", angle=85),
            dict(type="lens", f=12),
            dict(type="lens", f=5, u=21),
            dict(type="ohm", voltage=6.5),
            dict(type="ohm", resistor=8),
            dict(type="ohm", rheostat=5),
            dict(type="ohm", fixed=["voltage", "resistor"]),
            dict(type="energy", height=4),
            dict(type="energy", mass=1.5),
            dict(type="fraction", parts=4, shade=1, compare={"parts": 1, "shade": 0}),
            dict(type="fraction", parts=4, shade=1, compare={"parts": 8}),
            dict(type="fraction", parts=4, shade=1, hide="yes"),
            dict(type="rectangle", w=12, h=12, keep="perimeter"),
            dict(type="rectangle", w=1, h=1, keep="area"),
            dict(type="rectangle", w=3, h=3, keep="volume"),
            dict(type="clock", h=13, m=0),
            dict(type="clock", h=3, m=0, step=2),
            dict(type="clock", h=3, m=0, step=5, span=62),
            dict(type="clock", h=3, m=0, step=True),
            dict(type="groups", groups=3, each=11),
            dict(type="groups", mode="divide", total=61, groups=4),
            dict(type="groups", mode="divide", total=12, groups=4, each=3),
            dict(type="counters", count=20, mode="add"),
            dict(type="counters", count=5, n=6),
            dict(type="bars", rows=[dict(label="甲", value=3), dict(label="乙", value=4)]),
            dict(type="bars", rows=[dict(label="甲", value=600, move=True), dict(label="乙", value=4)]),
            dict(type="bars", rows=[dict(label="名字太长了一点", value=3, move=True), dict(label="乙", value=4)]),
            dict(type="function", form="cubic", params={"k": 1}),
            dict(type="function", form="linear", params={"k": 1}),
            dict(type="function", form="linear", params={"k": 0.3, "b": 0}),
            dict(type="function", form="linear", params={"k": 1, "b": 0}, fixed=["k", "b"]),
            dict(type="function", form="inverse", params={"k": 6}, trace=20),
            dict(type="triangle", points=[[0, 0], [2, 2], [4, 4]]),
            dict(type="triangle", points=[[0, 0], [13, 0], [4, 4]]),
            dict(type="triangle", points=[[0, 0], [3, 0], [0, 4]], show=[]),
            dict(type="steps", items=[dict(label="只有一步")]),
            dict(type="steps", items=[dict(label="甲"), dict(label="乙")], layout="tree"),
            dict(type="steps", items=[dict(label="甲"), dict(label="乙")], index=3),
            dict(type="lever", left={"weight": 3, "arm": 4}, right={"weight": 2}),
            dict(type="lever", left={"weight": 11, "arm": 4}, right={"weight": 2, "arm": 3}),
            dict(type="lever", left={"weight": 3, "arm": 4}, right={"weight": 2, "arm": 3},
                 fixed=["leftWeight", "leftArm", "rightWeight", "rightArm"]),
            dict(type="lever", left={"weight": 3, "arm": 4}, right={"weight": 2, "arm": 3}, fixed=["leftForce"]),
            dict(type="circuit", layout="series", bulbs=4),
            dict(type="circuit", layout="mixed", bulbs=2),
            dict(type="circuit", layout="series", bulbs=2, branchSwitch=True),
            dict(type="circuit", layout="parallel", bulbs=2, closed="yes"),
            dict(type="circuit", layout="series", bulbs=2, flow="off"),
            dict(type="fraction", parts=4, shade=1, lock="first"),
            dict(type="fraction", parts=4, shade=1, compare={"parts": 8, "shade": 0}, lock="top"),
            dict(type="spring", each=150),
            dict(type="spring", max=3),
            dict(type="spring", n=11),
            dict(type="friction", surface="ice"),
            dict(type="friction", pull=12.5),
            dict(type="friction", pull=1.2),
            dict(type="friction", fixed=["pull"]),
            dict(type="pressure", face="tilt"),
            dict(type="pressure", fixed=["face", "weights"]),
            dict(type="liquid", liquid="oil"),
            dict(type="liquid", depth=21),
            dict(type="buoyancy", depth=11),
            dict(type="buoyancy", fixed=["depth"]),
            dict(type="pulley", kind="block4"),
            dict(type="pulley", load=0),
            dict(type="pulley", pulleyWeight=5),
            dict(type="spring", fixed=["n"]),
        ]
        for invalid in bad:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                demo.validate(dict(common, **invalid))
        # 函数图把所有参数都锁住时，还能靠 trace 拖 x。
        demo.validate(dict(common, type="function", form="inverse", params={"k": 6}, fixed=["k"], trace=2))
        hidden = dict(common, type="clock", h=3, m=0, hide=True)
        self.assertIn("看结果", demo.interaction_prompt(hidden))
        self.assertIn("拖分针", demo.interaction_prompt(hidden))
        self.assertIn("两个图都能涂", demo.interaction_prompt(dict(self.spec, compare={"parts": 8, "shade": 0})))
        self.assertIn('"hide": true', demo.render(hidden))
        self.assertIn("拧下来", demo.interaction_prompt(dict(common, type="circuit", layout="series", bulbs=2)))
        self.assertIn("电流方向", demo.interaction_prompt(dict(common, type="circuit", layout="series", bulbs=2)))
        self.assertIn("先请孩子说电流", demo.interaction_prompt(dict(common, type="circuit", layout="series", bulbs=2, flow=False)))
        self.assertIn("钩码", demo.interaction_prompt(dict(common, type="lever")))
        # 参考图锁住：提示里说清楚哪个不能改、该涂哪个
        locked = dict(self.spec, shape="bar", compare={"parts": 8, "shade": 0}, lock="first")
        demo.validate(locked)
        self.assertIn("上面的图是参考图", demo.interaction_prompt(locked))
        self.assertIn("只在下面的图上涂", demo.interaction_prompt(locked))
        # 计数、钟面、逐步图只在图上直接操作，提示里不再让孩子去拖滑块
        for spec in (dict(common, type="counters", count=12), dict(common, type="clock", h=3, m=0),
                     dict(common, type="steps", items=[dict(label="甲"), dict(label="乙")])):
            self.assertNotIn("滑块", demo.interaction_prompt(spec))
        self.assertIn("点圆片", demo.interaction_prompt(dict(common, type="counters", count=12)))

    def test_mechanics_boards_and_proactive_suggestions(self):
        common = dict(node="physics_8b_rjb_cpt51", title="试一试")
        for spec in (dict(type="spring", each=200, max=10, n=4), dict(type="friction", surface="towel", weights=2, pull=7.5, fixed=["surface"]),
                     dict(type="pressure", face="up", weights=1, fixed=["face"]), dict(type="liquid", liquid="brine", depth=20, dir="side"),
                     dict(type="buoyancy", liquid="alcohol", depth=10, fixed=["liquid"]),
                     dict(type="pulley", kind="block3", load=20, pulleyWeight=4, fixed=["kind"])):
            with self.subTest(spec=spec["type"]):
                demo.validate(dict(common, **spec))
                self.assertIn('"type": "' + spec["type"] + '"', demo.render(dict(common, **spec)))
                self.assertIn(demo.ACTIONS[spec["type"]], demo.interaction_prompt(dict(common, **spec)))
        # 知识点 → 现成画板：力学各章都能找到对应的图，参数能直接用
        g = X.Graph("physics")
        want = {"physics_8b_rjb_cpt16": "spring", "physics_8b_rjb_cpt26": "friction", "physics_8b_rjb_cpt33": "pressure",
                "physics_8b_rjb_cpt37": "liquid", "physics_8b_rjb_cpt59": "buoyancy", "physics_8b_rjb_cpt90": "pulley",
                "physics_8b_rjb_cpt84": "lever", "physics_9_rjb_cpt47": "circuit"}
        for node, kind in want.items():
            with self.subTest(node=node):
                got = demo.suggest(g, node)
                self.assertEqual(got[0]["type"], kind)
                demo.validate(got[0]["spec"])
                self.assertEqual(got[0]["spec"]["node"], node)
        self.assertEqual(demo.suggest(X.Graph("math"), "math_3a_rjb_cpt26")[0]["type"], "fraction")
        self.assertEqual(demo.suggest(g, "physics_8b_rjb_exe1"), [])   # 习题不给画板
        for kind, example in demo.EXAMPLES.items():
            demo.validate(dict(example, node="physics_8b_rjb_cpt51"))
        # 光学、电学、能量：新画板；速度、熔化、沸腾、密度用现成的数据图；折射关卡拿到的是折射参数
        for spec in (dict(type="optics", mode="refract", medium="glass", **{"from": "medium"}, angle=80),
                     dict(type="optics", mode="reflect", angle=0), dict(type="lens", f=15, u=60), dict(type="lens", f=5, u=1),
                     dict(type="ohm", mode="rheostat", voltage=0, resistor=20, rheostat=20, fixed=["voltage", "resistor"]),
                     dict(type="ohm", voltage=5.5, fixed=["resistor"]), dict(type="energy", height=3, mass=2)):
            with self.subTest(spec=spec):
                demo.validate(dict(common, **spec))
                self.assertIn('"type": "' + spec["type"] + '"', demo.render(dict(common, **spec)))
        self.assertIn("滑动变阻器", demo.interaction_prompt(dict(common, type="ohm", mode="rheostat")))
        want = {"physics_8a_rjb_cpt73": ("optics", "reflect"), "physics_8a_rjb_cpt86": ("optics", "refract"),
                "physics_8a_rjb_cpt106": ("lens", None), "physics_8a_rjb_cpt116": ("lens", None),
                "physics_9_rjb_cpt76": ("ohm", None), "physics_8b_rjb_cpt72": ("energy", None),
                "physics_8a_rjb_cpt11": ("series", None), "physics_8a_rjb_cpt51": ("series", None),
                "physics_8a_rjb_cpt59": ("series", None), "physics_8a_rjb_cpt129": ("series", None)}
        for node, (kind, mode) in want.items():
            with self.subTest(node=node):
                got = demo.suggest(g, node)[0]
                self.assertEqual(got["type"], kind)
                demo.validate(got["spec"])
                if mode:
                    self.assertEqual(got["spec"]["mode"], mode)
        self.assertEqual(set(demo.LABELS), set(demo.FIELDS))

    def test_every_lesson_has_a_ready_board(self):
        """全覆盖：四科每一个知识点和技能都有至少一张参数现成、能通过校验的画板。"""
        missing = []
        for subject in X.SUBJECTS:
            g = demo.graph(subject)
            for node, n in g.nodes.items():
                if n["kind"] not in ("concept", "skill"):
                    continue
                ready = [s["spec"] for s in demo.suggest(g, node) if s["spec"]]
                if not ready:
                    missing.append(node)
                for spec in ready:
                    demo.validate(spec)
        self.assertEqual(missing, [])
        # 知识关系图：卡片从图谱来，第 0 张是这一关本身；with 加进来的排在最前面做对比
        spec = {"node": "chemistry_9a_rjb_cpt3", "type": "concept", "title": "物理变化"}
        cards = demo.concept_cards(spec)
        self.assertEqual(cards[0]["name"], "物理变化")
        self.assertIn(("同类", "化学变化"), [(c["rel"], c["name"]) for c in cards])
        self.assertTrue(any("how" in c for c in cards))
        self.assertLessEqual(len(cards), 9)
        withed = dict(spec, **{"with": ["chemistry_9a_rjb_cpt5"]})
        demo.validate(withed)
        self.assertEqual(demo.concept_cards(withed)[1]["rel"], "对比")
        page = demo.render(withed)
        self.assertIn('"cards"', page)
        self.assertNotIn('"with"', page)
        # 细胞结构图：讲哪个结构就选中哪个，动物细胞才有的换成动物细胞
        bio = demo.graph("biology")
        got = demo.suggest(bio, "biology_7a_rjb_cpt51")[0]["spec"]
        self.assertEqual((got["type"], got["focus"], got["level"]), ("cell", "mito", "junior"))
        self.assertEqual(demo.suggest(bio, "biology_bx1_rjb_cpt100")[0]["spec"]["kind"], "animal")
        for bad_cell in (dict(focus="golgi"), dict(kind="animal", focus="chloro"), dict(level="senior", focus="lyso"),
                         dict(focus="eye"), dict(fixed=["level"])):
            with self.assertRaises(ValueError):
                demo.validate(dict({"node": "biology_7a_rjb_cpt51", "type": "cell", "title": "细胞"}, **bad_cell))
        # 分子运动、原子结构、方程式配平：按知识点名字选好反应、元素和模式
        chem = demo.graph("chemistry")
        by_name = {n["name"]: i for i, n in chem.nodes.items() if n["kind"] in ("concept", "skill")}
        self.assertEqual(demo.suggest(chem, by_name["钠原子的结构"])[0]["spec"]["z"], 11)
        self.assertEqual(demo.suggest(chem, by_name["质量守恒定律"])[0]["spec"]["type"], "reaction")
        for bad_spec in (dict(type="reaction"), dict(type="reaction", reaction="h2so4"), dict(type="atom", z=21),
                         dict(type="atom", fixed=["z", "n", "e"]), dict(type="particles", mode="state", temp=7),
                         dict(type="particles", mode="state", volume=2), dict(type="particles", mode="gas", volume=5)):
            with self.subTest(bad=bad_spec), self.assertRaises(ValueError):
                demo.validate(dict({"node": "chemistry_9a_rjb_cpt3", "title": "试一试"}, **bad_spec))
        for ok_spec in (dict(type="reaction", reaction="kmno4", balanced=True), dict(type="atom", z=17, e=18, level="senior"),
                        dict(type="particles", mode="gas", volume=1.5, temp=200), dict(type="particles", mode="diffuse", temp=100)):
            demo.validate(dict({"node": "chemistry_9a_rjb_cpt3", "title": "试一试"}, **ok_spec))
        # 波和振动、磁场、电场：按知识点名字选好模式
        phys = demo.graph("physics")
        by_name = {n["name"]: i for i, n in phys.nodes.items() if n["kind"] in ("concept", "skill")}
        for name, kind, mode in (("音调", "wave", "sound"), ("横波", "wave", "rope"), ("简谐运动", "wave", "spring"),
                                 ("通电螺线管", "magnet", "solenoid"), ("楞次定律", "magnet", "induction"), ("磁感线", "magnet", "bar"),
                                 ("库仑定律", "field", None)):
            spec = demo.suggest(phys, by_name[name])[0]["spec"]
            self.assertEqual((spec["type"], spec.get("mode")), (kind, mode), name)
        for bad_spec in (dict(type="wave", mode="rope", frequency=300), dict(type="wave", frequency=150),
                         dict(type="wave", compare={"amplitude": 2}), dict(type="magnet", mode="horseshoe"),
                         dict(type="field", q1=4), dict(type="magnet", lines="yes")):
            with self.subTest(bad=bad_spec), self.assertRaises(ValueError):
                demo.validate(dict({"node": "physics_8a_rjb_cpt23", "title": "试一试"}, **bad_spec))
        # 遗传图解、酸碱度、溶液、有机物结构
        for subject, name, kind, field, want in (("biology", "性状分离", "genetics", "p1", "Dd"), ("biology", "红绿色盲（X连锁隐性遗传病）", "genetics", "mode", "sex"),
                                                 ("chemistry", "中和滴定", "ph", "mode", "titration"), ("chemistry", "溶液稀释时溶质质量不变", "solution", "mode", "dilute"),
                                                 ("chemistry", "苯酚", "organic", "molecule", "phenol"), ("chemistry", "新戊烷", "organic", "molecule", "neopentane")):
            g = demo.graph(subject)
            node = next(i for i, n in g.nodes.items() if n["name"] == name and n["kind"] in ("concept", "skill"))
            spec = next(x["spec"] for x in demo.suggest(g, node) if x["type"] == kind)
            self.assertEqual(spec.get(field), want, name)
        for bad_spec in (dict(type="genetics", p1="DD", trait="color"), dict(type="genetics", mode="two", trait="height"),
                         dict(type="genetics", mode="sex", p2="XBXb"), dict(type="ph", ph=15), dict(type="ph", mode="titration", ph=3),
                         dict(type="solution", water=55), dict(type="solution", mode="dilute", mass=10),
                         dict(type="organic", molecule="dna"), dict(type="organic", family="alkane", molecule="ethanol")):
            with self.subTest(bad=bad_spec), self.assertRaises(ValueError):
                demo.validate(dict({"node": "chemistry_9a_rjb_cpt3", "title": "试一试"}, **bad_spec))
        # 圆、平行四边形、向量、圆锥曲线：按知识点名字选好模式
        for name, kind, mode in (("垂径定理", "circle", "chord"), ("圆内接四边形对角互补", "circle", "cyclic"), ("圆周角定理", "circle", None),
                                 ("菱形", "quad", None), ("向量的数量积", "vector", "dot"), ("平面向量基本定理", "vector", "basis"),
                                 ("椭圆", "conic", "ellipse"), ("双曲线的渐近线", "conic", "hyperbola")):
            g = demo.graph("math")
            node = next(i for i, n in g.nodes.items() if n["name"] == name and n["kind"] in ("concept", "skill"))
            spec = demo.suggest(g, node)[0]["spec"]
            self.assertEqual((spec["type"], spec.get("mode")), (kind, mode), name)
        for bad_spec in (dict(type="circle", mode="sector"), dict(type="circle", distance=5), dict(type="quad", angle=92),
                         dict(type="quad", side=9), dict(type="vector", a=[7, 0]), dict(type="vector", mode="scale", b=[1, 1]),
                         dict(type="vector", k=2), dict(type="conic", mode="parabola", a=2), dict(type="conic", p=2), dict(type="conic", a=6.3)):
            with self.subTest(bad=bad_spec), self.assertRaises(ValueError):
                demo.validate(dict({"node": "math_9a_rjb_cpt1", "title": "试一试"}, **bad_spec))
        # 概率、统计图表、散点图
        for name, kind, field, want in (("古典概型", "chance", "mode", "two"), ("扇形图", "stats", "chart", "pie"),
                                        ("最小二乘法", "scatter", "type", "scatter"), ("正字记录法", "stats", "chart", "table")):
            g = demo.graph("math")
            node = next(i for i, n in g.nodes.items() if n["name"] == name and n["kind"] in ("concept", "skill"))
            spec = next(x["spec"] for x in demo.suggest(g, node) if x["type"] == kind)
            self.assertEqual(spec.get(field), want, name)
        for bad_spec in (dict(type="chance", trials=15), dict(type="chance", mode="two", trials=10), dict(type="chance", red=3),
                         dict(type="chance", mode="two", sum=13), dict(type="stats", labels=["甲"], values=[1]),
                         dict(type="stats", labels=["甲", "乙"], values=[1]), dict(type="stats", values=[1, 2]),
                         dict(type="scatter", r=1.5), dict(type="scatter", r=0.75)):
            with self.subTest(bad=bad_spec), self.assertRaises(ValueError):
                demo.validate(dict({"node": "math_9a_rjb_cpt1", "title": "试一试"}, **bad_spec))
        # 计数器、竖式、位置和方向、角
        for name, kind, field, want in (("数级", "placevalue", "places", 9), ("两位数减法的竖式计算", "column", "op", "sub"),
                                        ("数对", "position", "mode", "pair"), ("对顶角", "angle", "mode", "cross"),
                                        ("同位角", "angle", "mode", "parallel"), ("八个方向", "position", "mode", "direction")):
            g = demo.graph("math")
            node = next((i for i, n in g.nodes.items() if n["name"] == name and n["kind"] in ("concept", "skill")), None)
            self.assertIsNotNone(node, name)
            spec = next(x["spec"] for x in demo.suggest(g, node) if x["type"] == kind)
            self.assertEqual(spec.get(field, "direction" if field == "mode" else None), want, name)
        for bad_spec in (dict(type="placevalue", places=2, number=123), dict(type="placevalue", number=1.5),
                         dict(type="column", a=12), dict(type="column", op="sub", a=5, b=8), dict(type="column", op="mul", a=12, b=123),
                         dict(type="column", a=1.234, b=1), dict(type="position", mode="pair", x=3), dict(type="position", mode="bearing", angle=42),
                         dict(type="position", places=["北"]), dict(type="angle", mode="cross", angle=5), dict(type="angle", angle=400)):
            with self.subTest(bad=bad_spec), self.assertRaises(ValueError):
                demo.validate(dict({"node": "math_4a_rjb_cpt1", "title": "试一试"}, **bad_spec))
        demo.validate(dict(node="math_4a_rjb_cpt1", title="小数", type="column", op="sub", a=8.5, b=2.76))
        # 观察物体、立体图形、图形的运动、空间的线和面
        for name, kind, field, want in (("从不同方向观察物体", "views", "type", "views"), ("圆柱的侧面展开图", "solid", "unfold", True),
                                        ("圆锥体积", "solid", "shape", "cone"), ("旋转", "transform", "mode", "rotate"),
                                        ("二面角", "space", "mode", "plane"), ("异面直线所成的角", "space", "mode", "lines")):
            g = demo.graph("math")
            node = next((i for i, n in g.nodes.items() if n["name"] == name and n["kind"] in ("concept", "skill")), None)
            self.assertIsNotNone(node, name)
            spec = demo.suggest(g, node)[0]["spec"]
            self.assertEqual((spec["type"], spec.get(field)), (kind, want), name)
        for bad_spec in (dict(type="views", heights=[[4]]), dict(type="views", heights=[[1, 2], [1]]), dict(type="solid", shape="torus"),
                         dict(type="solid", shape="sphere", b=3), dict(type="solid", shape="prism", unfold=True),
                         dict(type="transform", mode="rotate", angle=20), dict(type="transform", dx=2),
                         dict(type="space", lines=["AB", "XY"]), dict(type="space", plane="ABCD")):
            with self.subTest(bad=bad_spec), self.assertRaises(ValueError):
                demo.validate(dict({"node": "math_4a_rjb_cpt1", "title": "试一试"}, **bad_spec))
        # 天平和方程、测量和单位、集合；已有的画板接上更多知识点
        for subject, name, kind, field, want in (("math", "等式的性质", "balance", "type", "balance"), ("math", "使用尺子测量长度", "measure", "mode", "ruler"),
                                                 ("math", "质量单位换算", "measure", "family", "mass"), ("math", "人民币单位换算技能", "measure", "family", "money"),
                                                 ("math", "交集", "venn", "show", "intersection"), ("math", "补集", "venn", "show", "complement"),
                                                 ("math", "正比例", "function", "form", "linear"), ("math", "判别式", "function", "form", "quadratic"),
                                                 ("physics", "使用刻度尺测量长度", "measure", "unit", "mm"), ("physics", "平行四边形定则", "vector", "mode", "add"),
                                                 ("physics", "开普勒第一定律", "conic", "mode", "ellipse"), ("physics", "位移", "numberline", "type", "numberline")):
            g = demo.graph(subject)
            node = next((i for i, n in g.nodes.items() if n["name"] == name and n["kind"] in ("concept", "skill")), None)
            self.assertIsNotNone(node, name)
            spec = demo.suggest(g, node)[0]["spec"]
            self.assertEqual((spec["type"], spec.get(field)), (kind, want), name)
        for bad_spec in (dict(type="balance", a=2, b=3, c=10), dict(type="balance", b=12, c=11), dict(type="measure", unit="m"),
                         dict(type="measure", start=1.5), dict(type="measure", start=6, end=6), dict(type="measure", family="mass"),
                         dict(type="measure", mode="convert", family="mass", **{"from": "米"}), dict(type="measure", mode="convert", value=0),
                         dict(type="venn", a=[1, 1]), dict(type="venn", a=[1, 2], b=[2], universe=[1]), dict(type="venn", show="complement")):
            with self.subTest(bad=bad_spec), self.assertRaises(ValueError):
                demo.validate(dict({"node": "math_4a_rjb_cpt1", "title": "试一试"}, **bad_spec))
        # 过程类现成的逐步标注图、规律类现成的数据图
        for node, kind, title in (("biology_bx1_rjb_cpt212", "steps", "有丝分裂"), ("chemistry_9a_rjb_cpt3", "concept", None)):
            got = [s["spec"] for s in demo.suggest(demo.graph(X.subject_of(node)), node) if s["spec"]]
            self.assertIn(kind, [g["type"] for g in got])
            if title:
                self.assertTrue(any(g.get("title") == title for g in got))
        for bad in (["chemistry_9a_rjb_cpt3"], ["math_1a_rjb_cpt1"], ["x"] * 2, ["chemistry_9a_rjb_cpt5"] * 5):
            with self.assertRaises(ValueError):
                demo.validate(dict(spec, **{"with": bad}))
        out = self.run_cli("kg.py", "node", "physics_8b_rjb_cpt59")
        self.assertEqual(out["demo"][0]["type"], "buoyancy")
        self.assertIn("不用等孩子要", out["demoHint"])
        self.assertEqual(out["demoPlan"], "open")
        self.assertIn(demo.CHECK, out["demoHint"])
        self.assertIn("demoPlan", panel.INSTRUCTIONS)
        # 每一关都返回 demo，所以任何给 AI 的说明都不能写成「返回 demo 就开图」，只能看 demoPlan
        for path in [SKILL / "SKILL.md", SKILL / "learn/explain.md", SKILL / "build/demo.md", SCRIPTS / "mcp_server.py"]:
            text = path.read_text()
            self.assertNotRegex(text, r"返回 ?`?demo`? ?(的关卡|时)", path.name)
            self.assertIn("demoPlan", text, path.name)
            self.assertIn("核对", text, path.name)   # 开图前核对类型、初始数值和现象，open 也一样
        # 地图上的画板名字跟着参数走：凹透镜叫凹透镜，不叫凸透镜
        concave = demo.suggest(X.Graph("physics"), "physics_8a_rjb_cpt96")
        self.assertEqual(demo.plan(concave), ("open", "凹透镜成像"))
        self.assertEqual(demo.plan(demo.suggest(X.Graph("math"), "math_1b_rjb_cpt49"))[0], "talk")

    def test_teacher_can_read_board_state_without_grading(self):
        self.run_cli("learner.py", "init", "--nickname", "小禾", "--birth", "2018-03", "--grade", "3",
                     "--term", "上", "--unit", "8", "--subject", "math")
        progress = Path(self.lr.progress_path).read_bytes()
        self.call("xg_desk_poll", page=panel.current_page_version())
        out = self.call("xg_open_demo", spec=self.spec)
        session, at = out["session"], out["demoAt"]
        with patch.object(panel, "DEMO_STATE_WAIT", 0):
            empty = self.call("xg_demo_state", session=session)
            self.assertTrue(empty["onBoard"])
            self.assertIsNone(empty["state"])
            state = {"type": "fraction", "values": {}, "shaded": [[0, 2, 5]], "text": "涂了 3 份，占 3/8",
                     "revealed": True, "moves": 4}
            # 别的图（推送时间对不上）带来的状态不算数。
            self.call("xg_desk_poll", demoState=dict(session=session, at=at + 1, state=state))
            self.assertIsNone(self.call("xg_demo_state", session=session)["state"])
            self.call("xg_desk_poll", demoState=dict(session=session, at=at, state=state,
                                                     sentAt=__import__("time").time() * 1000))
            seen = self.call("xg_demo_state", session=session)
            self.assertEqual(seen["state"], state)
            self.assertTrue(seen["fresh"])
            r = panel.call_tool("xg_demo_state", dict(workspace=str(self.home), session=session))
            self.assertIn("涂了 3 份", r["content"][0]["text"])
            self.assertIn("不要对孩子说", r["content"][0]["text"])
            # 太大的状态直接丢掉。
            self.call("xg_desk_poll", demoState=dict(session=session, at=at, state=dict(state, text="长" * 7000)))
            self.assertEqual(self.call("xg_demo_state", session=session)["state"], state)
            self.call("xg_clear_demo", session=session)
            self.assertFalse(self.call("xg_demo_state", session=session)["onBoard"])
        # 学习台没在快速轮询（AI 空闲时 WorkBuddy 不放行页面调用）：不干等，立刻给手上最新的并注明几秒前
        out = self.call("xg_open_demo", spec=self.spec)
        session, at = out["session"], out["demoAt"]
        self.call("xg_desk_poll", demoState=dict(session=session, at=at, state=state,
                                                 sentAt=(__import__("time").time() - 30) * 1000))
        st = panel.desk_state(self.lr)
        st["seenAt"] -= 30
        panel.save_desk(self.lr, st)
        t0 = __import__("time").time()
        r = panel.call_tool("xg_demo_state", dict(workspace=str(self.home), session=session))
        self.assertLess(__import__("time").time() - t0, 1)
        self.assertFalse(r["structuredContent"]["fresh"])
        self.assertEqual(r["structuredContent"]["state"], state)
        self.assertIn("秒前", r["content"][0]["text"])
        with self.assertRaises(panel.ToolError):
            self.call("xg_demo_state", session="../")
        self.assertEqual(progress, Path(self.lr.progress_path).read_bytes())
        self.assertFalse(list(Path(self.lr.records_dir).glob("*.json")))

    def test_challenge_review_and_keyboard(self):
        sample = SKILL / "build/examples/review.json"
        r = self.run_cli("practice.py", "build", str(sample))
        self.assertEqual((r["groups"], r["items"]), (3, 5))
        self.assertFalse(r["warnings"])
        spec = practice.find_spec(self.lr, r["session"])
        self.assertTrue(all(it["level"] == 3 for it in spec["items"]))
        spec["items"][0]["node"] = "math_5a_rjb_cpt24"
        self.assertEqual(practice.page_data(spec)["items"][0]["stage"], "junior")

    def test_original_capstones(self):
        for level in ("primary", "junior", "senior"):
            with self.subTest(level=level):
                sample = SKILL / "build/examples" / (level + ".json")
                r = self.run_cli("practice.py", "build", str(sample))
                self.assertEqual(r["warnings"], [])
                self.assertEqual((r["groups"], r["items"]), (1, 4))
                spec = practice.find_spec(self.lr, r["session"])
                self.assertEqual([q["qid"] for q in spec["items"]], ["q1a", "q1b", "q1c", "q1d"])
                self.assertEqual(len({q["scene"] for q in spec["items"]}), 1)
                if level != "primary":
                    self.assertTrue(any(q["type"] == "solve" for q in spec["items"]))


def first_board(subject, name):
    """按知识点名字找到节点，返回图谱给它配的第一张画板（有现成参数的那张）。"""
    g = demo.graph(subject)
    ids = [i for i, n in g.nodes.items() if n["name"] == name and n["kind"] in ("concept", "skill")]
    assert ids, "图谱里没有：" + name
    return next(t for t in demo.suggest(g, ids[0]) if t["spec"])


class BoardChoice(unittest.TestCase):
    """选图准不准：对照表里每一条都是审阅或自查时发现配错过的知识点。"""
    # (学科, 知识点名字, 应该配的画板, 画板参数里必须有的键值, 标题里必须有的字)
    GOLDEN = [
        ("math", "加法的含义", "counters", {"mode": "add"}, "合起来"),
        ("math", "减法的含义", "counters", {"mode": "take"}, "还剩"),
        ("math", "反比例函数", "function", {"form": "inverse"}, "反比例"),
        ("math", "二次函数", "function", {"form": "quadratic"}, "二次"),
        ("math", "正比例函数", "function", {"form": "linear"}, "正比例"),
        ("math", "指数函数", "concept", {}, ""),
        ("math", "余弦定理", "triangle", {}, ""),
        ("physics", "凹透镜", "lens", {"lens": "concave"}, "凹透镜"),
        ("biology", "卵细胞的形成（卵子发生）", "steps", {}, "卵细胞"),
        ("biology", "无氧呼吸", "steps", {}, "无氧呼吸"),
        ("biology", "细胞分裂素", "concept", {}, ""),
        ("biology", "病毒的结构（蛋白质外壳+遗传物质，无细胞结构）", "concept", {}, ""),
        ("biology", "泡菜发酵", "steps", {}, "无氧呼吸"),
        ("biology", "果醋发酵", "steps", {}, "果醋"),
        ("chemistry", "溴乙烷", "organic", {"molecule": "bromoethane"}, ""),
        ("chemistry", "复分解反应", "concept", {}, ""),
        ("chemistry", "相对分子质量", "concept", {}, ""),
        # 第二轮复查
        ("physics", "纵波", "wave", {"mode": "longitudinal"}, "纵波"),
        ("physics", "加速度", "series", {}, "速度每秒增加"),
        ("physics", "速度", "series", {}, "每秒前进"),
        ("chemistry", "化学反应速率", "series", {}, "浓度"),
        ("math", "不等式", "concept", {}, ""),
        ("math", "不等式的性质3", "concept", {}, ""),
        ("math", "二元一次方程组", "concept", {}, ""),
        ("math", "解一元一次方程", "balance", {}, ""),
        ("math", "列竖式计算小数乘法", "concept", {}, ""),
        ("math", "列竖式计算小数加减法", "column", {"a": 8.5, "b": 2.76}, "小数"),
        ("math", "导数绝对值与函数图象陡峭程度", "concept", {}, ""),
        ("math", "二项式展开式的通项", "concept", {}, ""),
        ("chemistry", "元素质量分数", "concept", {}, ""),
        ("chemistry", "根据质量分数计算分子中原子个数", "concept", {}, ""),
        # 第三轮复查：类型对了还要参数对
        ("math", "不等式方向改变规则", "concept", {}, ""),
        ("math", "数字1到5的认识", "counters", {"mode": "count", "count": 5, "n": 0}, ""),
        ("math", "数字6和7的认识", "counters", {"mode": "count", "count": 7, "n": 5}, ""),
        ("math", "减法：从10减", "counters", {"mode": "take", "count": 10}, "10"),
        ("biology", "筛管运输有机物", "steps", {}, "有机物"),
        ("physics", "放大镜成像", "lens", {"u": 6}, "放大镜"),
        ("physics", "投影仪成像", "lens", {"u": 15}, "投影仪"),
    ]

    def test_golden_table(self):
        for subject, name, kind, keys, title in self.GOLDEN:
            with self.subTest(name=name):
                got = first_board(subject, name)
                self.assertEqual(got["type"], kind)
                demo.validate(got["spec"])
                for k, v in keys.items():
                    self.assertEqual(got["spec"].get(k), v)
                self.assertIn(title, got["spec"].get("title", ""))
        # 有氧呼吸只有三个阶段，无氧呼吸不能算成第四步
        aerobic = first_board("biology", "有氧呼吸")["spec"]
        self.assertEqual(len(aerobic["items"]), 3)
        self.assertFalse(any("无氧" in s["label"] + s["note"] for s in aerobic["items"]))

    def test_unsure_matches_are_left_to_the_agent(self):
        """名字只是沾边的（电磁波拿绳上的横波、函数建模拿一次函数）不自动开，交给 AI 判断；字面撞上的直接不配。"""
        for subject, name in [("physics", "电磁波通信"), ("math", "函数建模"), ("physics", "密度随温度变化"),
                              ("math", "二面角"), ("biology", "发酵工程"), ("biology", "融合遗传"), ("biology", "兴奋剂/毒品对神经系统的作用位点（突触）")]:
            with self.subTest(name=name):
                g = demo.graph(subject)
                i = next(i for i, n in g.nodes.items() if n["name"] == name)
                self.assertEqual(demo.plan(demo.suggest(g, i))[0], "judge")
        # 「判断路径」里的「断路」、「对称成像规律」里的「成像规律」不能当成电路、凸透镜
        self.assertNotEqual(first_board("physics", "分解位移并用功的叠加判断路径无关")["type"], "circuit")
        self.assertNotEqual(first_board("physics", "对称成像规律")["type"], "lens")

    def test_only_name_matches_open_by_themselves(self):
        """按知识点名字配上的专门画板才让 AI 主动开；按小节、单元配的让 AI 判断；只有知识关系图的以对话为主。"""
        self.assertEqual(first_board("math", "加法的含义")["match"], "name")
        for subject in ("math", "biology"):
            g = demo.graph(subject)
            levels = {t["match"] for i, n in list(g.nodes.items())[:400] if n["kind"] in ("concept", "skill")
                      for t in demo.suggest(g, i)[:1]}
            self.assertLessEqual(levels, {"name", "weak", "section", "unit", "fallback"})


@unittest.skipUnless(subprocess.run(["node", "--version"], capture_output=True).returncode == 0 if
                     __import__("shutil").which("node") else False, "需要 node")
class BoardMath(unittest.TestCase):
    """画板算得对不对：在 node 里真的跑一遍页面脚本，读画板上显示的数。"""
    def board(self, spec, *steps):
        spec = dict(dict(title="试一试", node="math_bx2_rjb_cpt1"), **spec)
        demo.validate(spec)
        with tempfile.TemporaryDirectory() as d:
            page = Path(d) / "board.html"
            page.write_text(demo.render(spec))
            r = subprocess.run(["node", str(Path(__file__).with_name("demo_dom.js")), str(page)],
                               input=json.dumps([{"set": s} for s in steps]), text=True, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        return json.loads(r.stdout)

    def test_every_example_board_runs_without_nan(self):
        for kind, example in demo.EXAMPLES.items():
            with self.subTest(kind=kind):
                value = self.board(example)[0]["value"]
                self.assertTrue(value.strip())
                for bad in ("NaN", "undefined", "Infinity", "null"):
                    self.assertNotIn(bad, value)

    def test_titration_ph(self):
        # 20 mL 0.1 mol/L 盐酸，用 0.1 mol/L NaOH 滴定
        r = self.board(dict(type="ph", mode="titration", volume=10, node="chemistry_xzxbx1_rjb_cpt1"), {"V": 20}, {"V": 30})
        self.assertIn("pH = 1.48", r[0]["value"])   # 剩 1 mmol H⁺，在 30 mL 里
        self.assertIn("pH = 7", r[1]["value"])
        self.assertIn("pH = 12.3", r[2]["value"])   # 多 1 mmol OH⁻，在 50 mL 里

    def test_space_angles_never_nan(self):
        r = self.board(dict(type="space", mode="plane", line="AA1", plane="ABCD"))
        self.assertIn("垂直", r[0]["value"])
        self.assertIn("90°", r[0]["value"])
        steps = [{"l1": i, "p": j} for i in range(len(demo.CUBE_LINES)) for j in range(len(demo.CUBE_PLANES))]
        for out in self.board(dict(type="space", mode="plane"), *steps):
            self.assertNotIn("NaN", out["value"])
        steps = [{"l1": i, "l2": j} for i in range(len(demo.CUBE_LINES)) for j in range(len(demo.CUBE_LINES))]
        for out in self.board(dict(type="space"), *steps):
            self.assertNotIn("NaN", out["value"])

    def test_lens_images(self):
        node = dict(node="physics_8a_rjb_cpt96")
        concave = self.board(dict(type="lens", lens="concave", u=30, **node))[0]["value"]
        self.assertIn("7.5", concave)                    # 1/v = 1/30 + 1/10
        for word in ("正立", "缩小", "虚像"):
            self.assertIn(word, concave)
        self.assertNotIn("倒立", concave)
        convex = [self.board(dict(type="lens", u=u, **node))[0] for u in (30, 15, 5)]   # 物距靠拖蜡烛改，没有滑块
        self.assertIn("v = 15 cm", convex[0]["value"])
        self.assertIn("倒立、缩小的实像", convex[0]["value"])
        self.assertIn("v = 30 cm", convex[1]["value"])
        self.assertIn("倒立、放大的实像", convex[1]["value"])
        self.assertIn("正立、放大的虚像", convex[2]["value"])

    def test_balance_solves_equation(self):
        r = self.board(dict(type="balance", a=2, b=3, c=11, node="math_5a_rjb_cpt1"), {"k": 1}, {"k": 3}, {"k": 4})
        self.assertIn("2x + 3 = 11", r[0]["value"])
        self.assertIn("2x + 2 = 10", r[1]["value"])
        self.assertIn("2x = 8", r[2]["value"])
        self.assertIn("x = 4", r[3]["value"])
        self.assertIn("2×4 + 3 = 11", r[3]["value"])

    def test_functions_and_chance(self):
        self.assertIn("y = 6/x", self.board(first_board("math", "反比例函数")["spec"])[0]["value"])
        quad = self.board(first_board("math", "二次函数")["spec"])[0]
        self.assertIn("y = x² − 2x − 3", quad["value"])
        self.assertIn("顶点 (1, −4)", quad["note"])
        dice = self.board(dict(type="chance", mode="two"), {"s": 2}, {"s": 12})
        self.assertIn("6/36 = 1/6", dice[0]["value"])
        self.assertIn("1/36", dice[1]["value"])
        self.assertIn("1/36", dice[2]["value"])

    def test_balance_only_moves_on_the_right_object(self):
        """先点砝码（两边各拿走一个），砝码拿完点 x 盒子（两边平均分）；点错了不动，不能连点同一个盒子得到答案。"""
        box = {"click": {"tag": "rect", "attr": {"fill": "#9fd3c7"}}}
        weight = lambda nth=0: {"click": {"tag": "circle", "attr": {"fill": "#ffd447", "stroke-width": "1.2"}, "nth": nth}}
        r = self._clicks(dict(type="balance", a=2, b=3, c=11, node="math_7b_rjb_cpt66"),
                         box, box, box, box, weight(), weight(), weight(), weight(), weight(5), box, box)
        ks = [x["values"]["k"] for x in r]
        self.assertEqual(ks, [0, 0, 0, 0, 0, 1, 2, 3, 3, 3, 4, 4])
        self.assertIn("x = 4", r[-1]["value"])

    def _clicks(self, spec, *steps, size=None):
        spec = dict(dict(title="试一试"), **spec)
        demo.validate(spec)
        env = dict(os.environ, DEMO_BOARD=",".join(map(str, size))) if size else None
        with tempfile.TemporaryDirectory() as d:
            page = Path(d) / "board.html"
            page.write_text(demo.render(spec))
            r = subprocess.run(["node", str(Path(__file__).with_name("demo_dom.js")), str(page)],
                               input=json.dumps(list(steps)), text=True, capture_output=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        return json.loads(r.stdout)

    def test_magnet_needle_follows_the_poles(self):
        opposite = {"向右": "向左", "向左": "向右", "向上": "向下", "向下": "向上",
                    "右上": "左下", "左下": "右上", "左上": "右下", "右下": "左上"}
        for x, y in [(130, 120), (500, 160), (310, 520), (60, 300), (560, 420)]:   # 画板 620 × 600 上的几个位置
            r = self._clicks(dict(type="magnet", mode="bar", node="physics_9_rjb_cpt129"),
                             {"drag": {"knob": "px", "to": [x, y]}}, {"set": {"dir": 1}})
            before, after = (x["value"].split("：")[1] for x in r[1:])
            self.assertEqual(after, opposite[before], (x, y))

    def test_genetics_gametes_follow_the_parents(self):
        node = dict(node="biology_bx2_rjb_cpt19")
        cross = self.board(dict(type="genetics", p1="Dd", p2="dd", **node))[0]
        self.assertIn("Dd 产生 D、d 两种配子", cross["note"])
        self.assertIn("dd 只产生 d 一种配子", cross["note"])
        self.assertIn("测交", cross["note"])
        self.assertIn("1:1", cross["value"])
        self.assertIn("两个亲本都产生 D、d 两种配子", self.board(dict(type="genetics", p1="Dd", p2="Dd", **node))[0]["note"])
        two = self.board(dict(type="genetics", mode="two", p1="YyRr", p2="yyrr", **node))[0]
        self.assertIn("yyrr 只产生 yr 一种配子", two["note"])
        self.assertIn("1:1:1:1", two["value"])
        self.assertNotIn("9 : 3 : 3 : 1", two["note"])

    def test_ellipse_a_is_the_long_semi_axis(self):
        tall = self.board(dict(type="conic", mode="ellipse", a=5, b=6, node="math_xzxbx1_rjb_cpt1"))[0]["value"]
        self.assertIn("y²/36 + x²/25 = 1", tall)
        self.assertIn("= 2a（a = 6）", tall)
        self.assertIn("|PF₁| + |PF₂| = 12", tall)
        wide = self.board(dict(type="conic", mode="ellipse", a=5, b=3, node="math_xzxbx1_rjb_cpt1"))[0]["value"]
        self.assertIn("x²/25 + y²/9 = 1", wide)
        self.assertIn("e = c/a = 0.8", wide)

    def test_decimal_column_writes_every_place(self):
        """0.07 + 0.02 的竖式要写出个位和十分位的 0，7 才在百分位。"""
        def rows(out):
            got = {}
            for x, y, t in out["texts"]:
                got.setdefault(y, []).append((x, t))
            return ["".join(t for _, t in sorted(v)) for _, v in sorted(got.items())]
        r = self.board(dict(type="column", op="add", a=0.07, b=0.02, node="math_4b_rjb_cpt1"), {"step": 3})
        self.assertIn("0.07 + 0.02 = 0.09", r[1]["value"])
        lines = rows(r[1])
        for want in ("0.07", "+0.02", "0.09"):
            self.assertTrue(any(want in line for line in lines), lines)
        sub = self.board(dict(type="column", op="sub", a=8.5, b=2.76, node="math_5a_rjb_cpt1"), {"step": 3})
        self.assertIn("8.5 − 2.76 = 5.74", sub[1]["value"])
        self.assertTrue(any("8.50" in line for line in rows(sub[1])))
        self.assertIn("末尾添 0", sub[1]["note"])

    def test_new_presets_are_physically_right(self):
        accel = first_board("physics", "加速度")["spec"]
        vs = [p["y"] for p in accel["points"]]
        self.assertEqual({b - a for a, b in zip(vs, vs[1:])}, {2})          # 每秒增加 2 m/s
        rate = first_board("chemistry", "化学反应速率")["spec"]
        cs = [p["y"] for p in rate["points"]]
        drops = [a - b for a, b in zip(cs, cs[1:])]
        self.assertTrue(all(d > 0 for d in drops) and drops == sorted(drops, reverse=True))   # 浓度减小，越来越慢
        self.assertIn("0.6 mol/(L·min)", rate["points"][1]["note"])
        wave = self.board(first_board("physics", "纵波")["spec"])[0]
        self.assertIn("密部", wave["note"])
        self.assertIn("同一直线", wave["note"])

    def test_current_magnetic_field_follows_right_hand_rule(self):
        """通电直导线：电流垂直纸面向外，磁感线逆时针——导线正右边向上、正上边向左；电流反过来全反。"""
        wire = dict(type="magnet", mode="wire", node="physics_9_rjb_cpt133")
        # 画板 620 × 600，导线在中心 (310, 300)；拖动后小磁针中心比松手处高 42
        for (x, y), out, inward in [((450, 342), "向上", "向下"), ((310, 242), "向左", "向右"), ((170, 342), "向下", "向上"), ((310, 442), "向右", "向左")]:
            r = self._clicks(wire, {"drag": {"knob": "px", "to": [x, y]}}, {"set": {"dir": 1}})
            self.assertEqual(r[1]["value"].split("：")[1], out, (x, y))
            self.assertEqual(r[2]["value"].split("：")[1], inward, (x, y))
        # 螺线管：右端标 N 时，正面导线上的电流箭头要朝下（右手螺旋定则）
        for flip, right_pole, down in [(0, "N", True), (1, "S", False)]:
            sol = self._clicks(dict(type="magnet", mode="solenoid", node="physics_9_rjb_cpt133"), {"set": {"dir": flip}})[1]
            right = max(sol["texts"], key=lambda t: t[0] if t[2] in ("N", "S") else -1)
            self.assertEqual(right[2], right_pole)
            shafts = [l for l in sol["lines"] if l[4] == "#a53b32" and abs(l[2] - l[0]) < 10 and abs(l[3] - l[1]) > 10]
            self.assertTrue(shafts)
            self.assertTrue(all((l[3] > l[1]) == down for l in shafts), shafts)

    def test_solenoid_inside_points_from_s_to_n(self):
        """螺线管内部磁感线从 S 极指向 N 极（和外部相反）；把小磁针拖到线圈正中间看读数。"""
        sol = dict(type="magnet", mode="solenoid", node="physics_9_rjb_cpt133")
        r = self._clicks(sol, {"drag": {"knob": "px", "to": [310, 342]}}, {"set": {"dir": 1}})
        self.assertEqual(r[1]["value"].split("：")[1], "向右")   # 右端是 N
        self.assertEqual(r[2]["value"].split("：")[1], "向左")   # 调换电流，左端是 N

    def test_tiny_unit_conversions_are_not_zero(self):
        r = self._clicks(dict(type="measure", mode="convert", family="area", node="math_5a_rjb_cpt1"), {"set": {"u": 4, "v": 3}})
        texts = [t for _, _, t in r[1]["texts"]]
        self.assertIn("0.00000003", texts)       # 公顷
        self.assertIn("0.0000000003", texts)     # 平方千米
        self.assertNotIn("0", texts)

    def test_column_answer_fits_short_boards(self):
        """矮窗口（画板只有 160 多像素高）里竖式算完，最后一行答案也在画板里。"""
        for spec, size in [(dict(op="sub", a=8.5, b=2.76), (279, 161)), (dict(op="mul", a=23, b=15), (600, 183)),
                           (dict(op="mul", a=1234, b=56), (279, 182)), (dict(op="add", a=47, b=38), (829, 156))]:
            spec = dict(type="column", node="math_5a_rjb_cpt1", **spec)
            r = self._clicks(spec, {"set": {"step": 9}}, size=size)[-1]
            ys = [y for _, y, t in r["texts"] if t.strip() and t != "."]
            self.assertLessEqual(max(ys), size[1] - 2, (spec, size))
            self.assertGreaterEqual(min(ys), 10, (spec, size))
            self.assertNotIn("？", r["value"], spec)

    def test_counting_board_for_first_grade(self):
        r = self._clicks(dict(type="counters", mode="count", count=5, n=0, node="math_1a_rjb_cpt7"),
                         {"click": {"tag": "circle", "nth": 0}}, {"click": {"tag": "circle", "nth": 1}}, {"click": {"tag": "circle", "nth": 2}})
        self.assertEqual([x["value"] for x in r], ["一共 0 个", "一共 1 个", "一共 2 个", "一共 3 个"])
        self.assertNotIn("+", "".join(x["value"] for x in r))
        ten = self.board(first_board("math", "减法：从10减")["spec"])[0]
        self.assertEqual(ten["value"], "10 − 0 = 10")

    def test_parameters_match_the_lesson(self):
        magnifier = self.board(first_board("physics", "放大镜成像")["spec"])[0]["value"]
        self.assertIn("正立、放大的虚像", magnifier)
        projector = self.board(first_board("physics", "投影仪成像")["spec"])[0]["value"]
        self.assertIn("倒立、放大的实像", projector)
        sub = self.board(dict(type="column", op="sub", a=8.5, b=2.76, node="math_5a_rjb_cpt1"))[0]
        self.assertIn("从百分位减起", sub["note"])
        self.assertIn("从个位加起", self.board(dict(type="column", op="add", a=47, b=38, node="math_5a_rjb_cpt1"))[0]["note"])
        self.assertIn("e = c/a ≈ 0.55", self.board(dict(type="conic", mode="ellipse", a=5, b=6, node="math_xzxbx1_rjb_cpt1"))[0]["value"])
        self.assertIn("e = c/a = 0.8", self.board(dict(type="conic", mode="ellipse", a=5, b=3, node="math_xzxbx1_rjb_cpt1"))[0]["value"])

    def test_low_grade_boards_keep_explanations_short(self):
        """一到四年级的画板只留短的操作提示，规律和公式交给左边的老师一步步讲。"""
        spec = demo.EXAMPLES["placevalue"]
        self.assertEqual(self.board(dict(spec, node="math_2b_rjb_cpt1"))[0]["note"], "")
        self.assertIn("满十进一", self.board(dict(spec, node="math_bx2_rjb_cpt1"))[0]["note"])
        ruler = dict(type="measure", mode="ruler", node="math_2a_rjb_cpt1")
        self.assertEqual(self.board(ruler)[0]["note"], "拖两端试试")
        self.assertEqual(self.board(dict(type="balance", a=1, b=2, c=5, node="math_3a_rjb_cpt1"))[0]["note"],
                         "点一个砝码，两边各拿走一个")
