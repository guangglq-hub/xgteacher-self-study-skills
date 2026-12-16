"""演示的初值、可操作范围、图形和发给老师的读数应一致。只使用本地页面。"""
from pathlib import Path
import sys
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

SKILL = Path(__file__).resolve().parents[1] / "xgteacher-self-study-skills"
sys.path.insert(0, str(SKILL / "scripts"))
import demo

BARS = dict(type="bars", title="比一比", node="math_2b_rjb_cpt4", max=20, step=5,
            rows=[dict(label="黄花", value=20), dict(label="红花", value=10, move=True)])
RULER = dict(type="measure", title="量铅笔", node="math_4a_rjb_cpt1", unit="mm", start=1, end=8.4)


class ValueLimits(unittest.TestCase):
    def test_reject_immovable_bars(self):
        with self.assertRaisesRegex(ValueError, "step"):
            demo.validate(dict(BARS, step=15))

    def test_ruler_gap_uses_whole_millimetres(self):
        demo.validate(dict(RULER, start=0.3, end=0.8))
        with self.assertRaises(ValueError):
            demo.validate(dict(RULER, start=0.3, end=0.7))
        with self.assertRaises(ValueError):
            demo.validate(dict(RULER, start=None))


@unittest.skipIf(sync_playwright is None, "需要 Playwright 和 Chromium")
class DemoReadings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def board(self, spec):
        demo.validate(spec)
        self.page = self.browser.new_page(viewport=dict(width=320, height=432), reduced_motion="reduce")
        self.addCleanup(self.page.close)
        self.page.set_default_timeout(5000)
        self.page.route("**/*", lambda route: route.abort())
        self.page.set_content("""
        <iframe sandbox="allow-scripts" style="position:fixed;inset:0;width:100%;height:100%;border:0"></iframe>
        <script>window.onmessage = e => { if(e.data.xgDemo === "state") window.reading=e.data.state; }</script>
        """)
        self.page.locator("iframe").evaluate("(f,html)=>f.srcdoc=html", demo.render(spec))
        f = self.page.frame_locator("iframe")
        f.locator("#board").wait_for()
        return f

    def reading(self, text):
        self.page.wait_for_function("s=>window.reading?.text.includes(s)", arg=text)
        return self.page.evaluate("window.reading")

    def test_bar_step_and_reset(self):
        f = self.board(BARS)
        slider = f.locator("#range-v1")
        self.assertEqual(slider.input_value(), "10")
        self.assertEqual(self.reading("合计 30")["moves"], 0)
        f.get_by_role("button", name="增大红花").click()
        self.assertEqual(slider.input_value(), "15")
        slider.press("End")
        self.assertEqual(self.reading("一样多")["values"]["v1"], 20)
        slider.press("Home")
        self.assertEqual(slider.input_value(), "5")
        f.locator("#reset").click()
        self.assertEqual(slider.input_value(), "10")

    def test_ruler_endpoints_keyboard_and_drag(self):
        for unit, end, gap in [("mm", 8.4, 5), ("cm", 8, 10)]:
            with self.subTest(unit=unit):
                f = self.board(dict(RULER, unit=unit, end=end))
                a, b = (f.locator(f'[data-knob="{k}"]') for k in ("s", "e"))
                self.assertEqual(int(b.get_attribute("aria-valuemin")), 10 + gap)
                b.press("Home")
                b.press("ArrowLeft")
                self.assertEqual(int(b.get_attribute("aria-valuenow")), 10 + gap)
                self.assertEqual(int(a.get_attribute("aria-valuemax")), 10)
                b.press("End")
                a.press("End")
                self.assertEqual(int(a.get_attribute("aria-valuenow")), 150 - gap)
                self.assertEqual(int(b.get_attribute("aria-valuemin")), 150)
                f.locator("#reset").click()
                box = b.bounding_box()
                self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                self.page.mouse.down()
                self.page.mouse.move(15, box["y"])
                self.page.mouse.up()
                self.assertEqual(int(b.get_attribute("aria-valuenow")), 10 + gap)
                self.assertNotIn("−1 厘米", f.locator("#value").inner_text())

    def test_series_keeps_thousandths(self):
        f = self.board(dict(type="series", title="小车", node="physics_8a_rjb_cpt11", xLabel="时间（秒）",
                            yLabel="路程（米）", points=[dict(x=0, y=0), dict(x=.001, y=.002), dict(x=.002, y=.004)]))
        f.locator("#range-index").press("End")
        self.assertEqual(self.reading("路程（米） = 0.004")["values"]["index"], 2)
        self.assertEqual(f.locator(".readout output").inner_text(), "0.002")
        self.assertIn("0.004", f.locator("#plot text").all_text_contents())
        self.assertIn("0.002", f.locator("#plot text").all_text_contents())

    def test_tally_strokes_per_row(self):
        values = [30, 25, 29, 1, 0, 16]
        f = self.board(dict(type="stats", chart="table", title="统计表", node="math_9a_rjb_cpt1",
                            labels=list("甲乙丙丁戊己"), values=values))
        strokes = f.locator("#plot").evaluate("""plot => {
            const cells=[...plot.querySelectorAll('rect')].map(r=>r.getBBox());
            const lines=[...plot.querySelectorAll('line')].map(l=>l.getBBox());
            return cells.filter((_,i)=>i%3===1).slice(1,-1).map(c=>lines.filter(l=>
              l.x>=c.x && l.y>=c.y && l.x+l.width<=c.x+c.width && l.y+l.height<=c.y+c.height).length);
        }""")
        self.assertEqual(strokes, values)

    def test_pie_approximation_and_zero_total(self):
        for values, expected in [([8, 5, 6, 3], "占比 ≈ 36.4%"), ([1, 1], "占比 = 50%"), ([0, 0], "无法计算占比")]:
            with self.subTest(values=values):
                f = self.board(dict(type="stats", chart="pie", title="扇形图", node="math_9a_rjb_cpt1",
                                    labels=list("甲乙丙丁")[:len(values)], values=values))
                self.assertIn(expected, f.locator("#value").inner_text())
                if len(values) == 4:
                    self.assertIn("圆心角 ≈ 130.9°", f.locator("#value").inner_text())

    def test_chart_changes_preserve_ties_and_small_categories(self):
        labels = list("甲乙丙丁戊己")
        f = self.board(dict(type="stats", chart="bar", title="统计图", node="math_9a_rjb_cpt1",
                            labels=labels, values=[30, 30, 20, 19, 1, 0]))
        self.assertIn("甲、乙", f.locator("#value").inner_text())
        f.locator("#range-chart").press("ArrowRight")
        texts = f.locator("#plot text").all_text_contents()
        for name in labels:
            self.assertIn(name, texts)
        self.assertIn("1%", texts)
        self.assertIn("0%", texts)
        f.locator("#range-chart").press("End")
        self.assertEqual(f.locator("#plot line").count(), 100)

    def test_empty_bag_pauses_then_resumes(self):
        f = self.board(dict(type="chance", mode="bag", title="摸球", node="math_9a_rjb_cpt1", trials=20))
        f.locator("#range-red").press("Home")
        f.locator("#range-white").press("Home")
        self.assertNotIn("白球20", self.reading("先放入至少一个球")["text"])
        self.assertEqual(f.locator("#plot polyline").count(), 0)
        f.locator("#range-red").press("ArrowRight")
        self.assertIn("频率 = 1", self.reading("红球20")["text"])
        self.assertEqual(f.locator("#plot polyline").count(), 1)
