"""一个学生一个工作区的摸底和面板参数（复查方提供，原件 dist/检查/archive_followup_27da37d.py，断言没有改动）。
只收了单个学生正常学习会遇到的几项：两份专项摸底先后交、只测了第 1 单元、隔两个学期的旧卷、--home .、家长备注以「摸底」开头。
同一工作区换学生的几项（复查方已撤回）没有收。使用仓库测试夹具和临时学习档案，旧版用例依赖本地 Git 历史。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

ROOT = next(p for p in [Path.cwd(), *Path(__file__).resolve().parents] if (p/"tests/test_archive_regression.py").is_file())
sys.path.insert(0, str(ROOT/"tests"))
import test_archive_regression as r
sys.path.insert(0, str(r.NEW))
import xglib as X


class Boundary(r.Case):
    scripts = r.NEW

    def setUp(self):
        super().setUp()
        self.assertTrue(self.home.name.startswith("xg-boundary-"))
        self.assertEqual(self.arc.resolve(), self.home/"学习档案")
        env = mock.patch.dict(os.environ, self.env)
        env.start()
        self.addCleanup(env.stop)

    def submit(self, trace):
        return self.cli("practice.py", "result", r.code(trace))["diagnosisApplied"]

    def scoped(self, unit, hour, score):
        a,b,qs = {
            1: (r.TIME, r.BOOK+"_cpt2", ["一分等于六十秒。","分针走一小格是一分钟。","分针走五小格是五分钟。"]),
            8: (r.BOOK+"_cpt27",r.FRACTION,["八分之三的分子是三。","八分之三的分母是八。","四分之一的分子是一。"])
        }[unit]
        cli = self.cli
        def inputs(file, *args, **kwargs):
            if file == "practice.py" and args[0] == "build":
                src = Path(args[1])
                spec = r.read(src)
                spec["diagnosisScope"] = dict(kind="units", fromUnit=unit, uptoUnit=unit)
                for it,q in zip(spec["items"],qs):
                    it["q"] = q
                src.write_text(json.dumps(spec,ensure_ascii=False),encoding="utf-8")
            return cli(file,*args,**kwargs)
        with mock.patch.object(r,"TIME",a), mock.patch.object(r,"FRACTION",b), mock.patch.object(self,"cli",side_effect=inputs):
            return self.sheet(hour,score)

    def test_disjoint_reverse_order(self):
        self.submit(self.sheet(7))
        one = self.scoped(1,8,(0,1,1))
        eight = self.scoped(8,9,(1,1,1))
        self.submit(eight)
        receipt = self.submit(one)
        self.assertEqual(self.progress()[r.TIME]["state"], "none", str(receipt)[:300])

    def test_more_units_since_issue(self):
        self.cli("learner.py","add-subject","--subject","math","--unit","1")
        first = self.scoped(1,8,(1,1,1))
        self.cli("learner.py","add-subject","--subject","math","--unit","8")
        self.submit(first)
        pending = sum(1 for x in self.progress().values() if x.get("provisional"))
        done = self.cli("learner.py","status")["profile"]["subjects"]["math"]["diagnosed"]
        self.assertFalse(done and pending, f"只有第一单元测过，仍有 {pending} 个预估，当前范围却已标完成")

    def test_two_terms_apart(self):
        old = self.sheet(8)
        for grade,term in [("3","下"),("4","上")]:
            self.cli("learner.py","new-term","--grade",grade,"--term",term)
        self.submit(old)
        self.assertFalse(self.cli("learner.py","status")["profile"]["subjects"]["math"]["diagnosed"],
                         "四年级刚开学，三上卷不能当成三下摸底")

    def test_relative_home_panel_arg(self):
        self.sheet(8)
        p = subprocess.run([sys.executable,"-B",str(r.NEW/"practice.py"),"build","input.json","--home","."],
                           cwd=self.home,env=self.env,capture_output=True,text=True,timeout=25,check=True)
        self.assertEqual(Path(json.loads(p.stdout)["panel"]["args"]["workspace"]),self.home,
                         "面板需要工作区绝对路径")


class Legacy(r.Case):
    @classmethod
    def setUpClass(cls):
        r.Upgrade.setUpClass()
        cls.addClassCleanup(r.Upgrade.doClassCleanups)
        cls.scripts = r.Upgrade.scripts

    def test_legacy_family_note(self):
        early = self.sheet(8)
        r.Upgrade.collect(self,self.sheet(9))
        self.cli("learner.py","set",r.TIME,"none","--note","摸底后家长确认时间换算仍需补学")
        self.cli("practice.py","result",r.code(early),scripts=r.NEW)
        self.assertEqual(self.progress()[r.TIME]["state"],"none","人工备注以摸底开头也要保留")


if __name__ == "__main__":
    unittest.main(verbosity=2)

