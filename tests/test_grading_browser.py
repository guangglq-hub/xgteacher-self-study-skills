"""填空判分：x=11 和 11 同分、元素符号分大小写（复查方提供，原件 dist/检查/单人复查-27da37d/grading.py，断言没有改动）。
真实 Chromium，临时学生档案，不向对话发送消息。需要 Playwright 和 Chromium，没装就跳过（同样的判分在 test_grading.py 里用 node 测）。
"""
from pathlib import Path
import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
try:
    from playwright.sync_api import sync_playwright
except ImportError:   # 没装 Playwright：跳过这一项
    sync_playwright = None

SKILL = Path(__file__).resolve().parents[1] / "xgteacher-self-study-skills"


@unittest.skipIf(sync_playwright is None, "要 Playwright 和 Chromium")
class Grading(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="practice-grade-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()

    def cli(self, script, *args):
        env = dict(os.environ, HOME=str(self.home), XG_HOME=str(self.home),
                   XG_UPDATE_OFF="1", XG_LOG_DIR=str(self.home/"logs"),
                   XG_MCP_CONFIG=str(self.home/"none.json"))
        res = subprocess.run([sys.executable,"-B",str(SKILL/"scripts"/script),*args,"--home",str(self.home)],
                             cwd=self.home, env=env, text=True, capture_output=True, timeout=30)
        self.assertEqual(res.returncode, 0, (res.stdout+res.stderr)[:400])
        return json.loads(res.stdout)

    def init(self, grade, subject, unit):
        self.cli("learner.py","init","--nickname","模拟练习","--grade",str(grade),
                 "--term","上","--birth",f"{2020-grade}-09","--unit",str(unit),"--subject",subject)

    def grade(self, source, answers):
        out = self.cli("practice.py","build",str(source))
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                p = browser.new_page(viewport={"width":910,"height":870},reduced_motion="reduce")
                p.set_default_timeout(6000)
                p.goto(Path(out["page"]).as_uri())
                p.locator("#startBtn").click()
                items = p.evaluate("window.XG_PRACTICE.items")
                self.assertEqual(len(items),len(answers))
                for i,(item,value) in enumerate(zip(items,answers)):
                    p.locator("#questionScroll:not(.slide-out)").wait_for()
                    if item["type"] == "solve":
                        p.locator("#workIn").fill("\n".join(item["steps"]))
                    if value is not None:
                        p.locator("#fillIn").fill(value)
                    p.locator("#okBtn").click()
                    if p.locator("#okBtn").is_visible():
                        p.locator("#fillIn").fill(value)
                        p.locator("#okBtn").click()
                    if i+1 == len(items):
                        with p.expect_download() as dl:
                            p.locator("#nextBtn").click()
                        rec = json.loads(dl.value.path().read_text())
                    else:
                        p.locator("#nextBtn").click()
            finally:
                browser.close()
        code = "XGR0."+base64.urlsafe_b64encode(json.dumps(rec,ensure_ascii=False).encode()).decode().rstrip("=")
        self.cli("practice.py","result",code)
        rev = self.cli("practice.py","review",rec["session"])["evaluation"]
        return rec["summary"]["firstTryCorrect"], rec["summary"]["finalCorrect"], rev["passed"]

    def test_review_equation(self):
        self.init(7,"math",3)
        source = SKILL/"build/examples/review.json"
        baseline = self.grade(source,["13","22","11","19",None])
        self.assertEqual(baseline,(4,4,True))
        actual = self.grade(source,["13","22","x=11","19",None])
        mistakes = self.cli("mistakes.py","list","--subject","math")["subjects"]["math"]["counts"]["open"]
        self.assertEqual((actual,mistakes),(baseline,0),"正确的 x=11 应和 11 同分，不应新增错题")

    def test_element_case(self):
        self.init(9,"chemistry",4)
        pairs = [("钴","Co"),("钠","Na"),("氯","Cl")]
        spec = dict(step="practice",title="元素符号",node="chemistry_9a_rjb_cpt181",
                    items=[dict(type="fill",q=f"请写出{q}元素的符号。",answer=a) for q,a in pairs])
        source = self.home/"elements.json"
        source.write_text(json.dumps(spec,ensure_ascii=False),encoding="utf-8")
        self.assertEqual(self.grade(source,["Co","Na","Cl"]),(3,3,True))
        self.assertEqual(self.grade(source,["CO","NA","CL"]),(0,0,False),"元素符号大小写有意义")


if __name__ == "__main__":
    unittest.main(verbosity=2)

