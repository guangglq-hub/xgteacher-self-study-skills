"""复查 5cb34dc 的 10 个独立回归用例（复查方提供，原件 dist/检查/archive_followup_5cb34dc.py，断言没有改动）。
沿用 tests/test_archive_regression.py 的临时档案和 1.7.0 夹具；跨平台恢复只检查路径选择，所有递归清理都被替身拦截。
随 python3 -m unittest discover -s tests 一起跑。
"""
from pathlib import Path, PureWindowsPath
from unittest import mock
import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from types import SimpleNamespace

ROOT = next(p for p in [Path.cwd(), *Path(__file__).resolve().parents]
            if (p / "tests/test_archive_regression.py").is_file())
sys.path.insert(0, str(ROOT / "tests"))
import test_archive_regression as r
sys.path.insert(0, str(r.NEW))
import practice as P
import xglib as X


class Boundary(r.Case):
    scripts = r.NEW

    def setUp(self):
        super().setUp()
        self.assertTrue(self.home.name.startswith("xg-boundary-"))
        self.assertEqual(self.arc.resolve(), self.home / "学习档案")
        patch = mock.patch.dict(os.environ, self.env)
        patch.start()
        self.addCleanup(patch.stop)

    def test_recovery_limits_cleanup_to_its_own_staging_parent(self):
        # 只检查路径决策，不执行删除。允许选择不清理或停止恢复。
        owner = r.read(self.arc/"profile.json")["archiveId"]
        stamp = "20261215123456-abcdef"
        expected = (self.home/X.STAGE_DIR/stamp).resolve()
        stage = PureWindowsPath(X.STAGE_DIR,stamp,"学习档案")
        backup = PureWindowsPath(X.BACKUP_DIR,owner+"-"+stamp,"学习档案")
        journal = dict(oldId=owner, newId="b"*16, stage=str(stage), backup=str(backup))
        targets = []
        def capture(path, *args, **kwargs):
            targets.append(Path(path).resolve())
        with mock.patch.object(X,"load_json",return_value=journal), \
                mock.patch.object(X,"_archive_id_at",return_value=owner), \
                mock.patch.object(X,"_rmtree",side_effect=capture,create=True), \
                mock.patch("shutil.rmtree",side_effect=capture), mock.patch.object(os,"remove"):
            try:
                X.recover_switch(str(self.home))
            except (X.LockBusy, ValueError):
                pass
        for target in targets:
            self.assertEqual(target,expected,"若无法确定专属暂存目录，应当保留现场")

    def test_review_cannot_write_the_old_record_into_the_new_archive(self):
        rec = self.sheet(9)
        sid = rec["session"]
        src = self.arc/"records"/("xg-diagnose-diagnose-"+sid+".json")
        X.save_json(str(src),rec)
        self.assertFalse((self.arc/"练习记录"/(sid+".md")).exists())
        children = []
        orig = P.evaluate
        def interleave(*args,**kwargs):
            value = orig(*args,**kwargs)
            if not children:
                p = subprocess.Popen([sys.executable,"-B",str(r.NEW/"learner.py"),"init",
                                      "--nickname","模拟B","--birth","2017-09","--grade","3",
                                      "--term","上","--subject","math","--unit","1",
                                      "--force","--home",str(self.home)],
                                     cwd=self.home,env=self.env,stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE,text=True,encoding="utf-8")
                children.append(p)
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass  # 正确加锁时留到 review 结束后再完成换档
            return value
        try:
            with mock.patch.object(P,"evaluate",side_effect=interleave),contextlib.redirect_stdout(io.StringIO()):
                P.cmd_review(SimpleNamespace(session=sid,wait=0),X.Learner(self.home))
        except (SystemExit,X.LockBusy,P.SaveBusy):
            pass
        finally:
            for proc in children:
                out,err=proc.communicate(timeout=30)
                self.assertEqual(proc.returncode,0,(err+out)[:250])
        self.assertTrue(children, "尚未到达预定的交错点，需核对新版读取路径")
        self.assertNotEqual(r.read(self.arc/"profile.json")["archiveId"],rec["archiveId"])
        self.assertFalse((self.arc/"练习记录"/(sid+".md")).exists(), "新档案出现了旧学生的讲评")

    def test_unit_eight_does_not_override_unit_one(self):
        self.cli("practice.py","result",r.code(self.sheet(7,(0,1,1))))
        self.assertEqual(self.progress()[r.TIME]["state"], "none")
        cli=self.cli
        def fractions(file,*args,**kwargs):
            if file=="practice.py" and args[0]=="build":
                src=Path(args[1])
                spec=r.read(src)
                spec["title"]="第八单元分数专项摸底"
                spec["items"][0]["q"]="把一个圆平均分成4份，3份比2份多四分之一。"
                spec["diagnosisScope"]={"kind":"units","fromUnit":8,"uptoUnit":8}
                src.write_text(json.dumps(spec,ensure_ascii=False),encoding="utf-8")
            return cli(file,*args,**kwargs)
        with mock.patch.object(r,"TIME",r.BOOK+"_cpt27"),mock.patch.object(self,"cli",side_effect=fractions):
            later=self.sheet(9)
        self.assertNotIn(r.TIME, [x["node"] for x in later["items"]])
        self.cli("practice.py","result",r.code(later))
        self.assertEqual(self.progress()[r.TIME]["state"], "none",
                         "第8单元的专项摸底不能把第1单元的未学改成已会")

    def test_no_enlargement_when_scope_changes_to_zero(self):
        rec = self.sheet(9)
        self.cli("learner.py","add-subject","--subject","math","--unit","0")
        self.assertNotIn(r.SETS,self.progress())
        self.cli("practice.py","result",r.code(rec), allow_refusal=True)
        self.assertNotEqual(self.progress().get(r.SETS,{}).get("state"),"default",
                            "原测到第8单元，不应把第9单元集合一并点亮")

    def test_retry_after_progress_committed_before_profile(self):
        rec=self.sheet(9,(0,1,1))
        old=X.save_json
        def interrupt(path,obj,*args,**kwargs):
            if Path(path).name=="profile.json" and obj["subjects"]["math"].get("diagnosed"):
                raise OSError("模拟更新个人资料中断")
            old(path,obj,*args,**kwargs)
        with mock.patch.object(X,"save_json",side_effect=interrupt),contextlib.redirect_stdout(io.StringIO()):
            try:
                P.save_trace(X.Learner(self.home),rec)
            except (OSError,SystemExit):
                pass
        for _ in range(2):
            self.cli("practice.py","result",r.code(rec))
        result=self.cli("learner.py","status")["profile"]["subjects"]["math"]
        self.assertTrue(result["diagnosed"],"进度已写，提交成功后仍是待摸底")
        self.assertEqual(self.progress()[r.TIME]["state"],"none")

    def test_folder_with_square_brackets(self):
        self.home=self.home/"例题[班级]"
        self.home.mkdir()
        self.arc=self.home/"学习档案"
        self.init()
        rec=self.sheet(9)
        out=self.cli("practice.py","result",r.code(rec),allow_refusal=True)
        self.assertTrue(out.get("saved"),out.get("error"))

    def test_manual_none_is_not_in_reported_known_total(self):
        rec=self.sheet(9)
        self.cli("learner.py","set",r.FRACTION,"none","--note","明确未学")
        row=self.cli("practice.py","result",r.code(rec))["diagnosisApplied"][0]
        actual=sum(it.get("state") in ("mastered","default") for n,it in self.progress().items()
                   if n.startswith(r.BOOK+"_"))
        self.assertEqual(row["markedKnown"],actual)

    def test_demo_after_switch_interruption(self):
        owner=r.read(self.arc/"profile.json")["archiveId"]
        stamp="20261215123456-abcdef"
        dest=Path(X.BACKUP_DIR)/(owner+"-"+stamp)/"学习档案"
        stage=Path(X.STAGE_DIR)/stamp/"学习档案"
        (self.home/dest.parent).mkdir(parents=True)
        self.arc.rename(self.home/dest)
        X.save_json(str(self.home/X.SWITCH_FILE),dict(oldId=owner,newId="b"*16,stage=str(stage),backup=str(dest)))
        params=dict(node=r.FRACTION,type="fraction",title="八等份的纸带",parts=8,shade=1,shape="bar")
        self.cli("demo.py","build","--json",json.dumps(params),allow_refusal=True)
        out=self.cli("learner.py","status",allow_refusal=True)
        self.assertTrue(out.get("hasProfile"),out.get("error"))
        self.assertEqual(r.read(self.arc/"profile.json")["archiveId"],owner)


class Legacy(r.Case):
    @classmethod
    def setUpClass(cls):
        r.Upgrade.setUpClass()
        cls.addClassCleanup(r.Upgrade.doClassCleanups)
        cls.scripts = r.Upgrade.scripts

    def test_legacy_manual_reset_survives_migration(self):
        earlier=self.sheet(8)
        latest=self.sheet(9)
        r.Upgrade.collect(self,latest)
        self.cli("learner.py","set",r.FRACTION,"none","--note","家长确认分数没学过")
        self.assertEqual(self.progress()[r.FRACTION]["state"],"none")
        self.cli("practice.py","result",r.code(earlier),scripts=r.NEW)
        self.assertEqual(self.progress()[r.FRACTION]["state"],"none")

    def test_previous_book_does_not_mark_current_diagnosed(self):
        earlier=self.sheet(8)
        r.Upgrade.collect(self,self.sheet(9))
        self.cli("learner.py","add-subject","--subject","math","--term","下","--unit","4",scripts=r.NEW)
        self.assertFalse(r.read(self.arc/"profile.json")["subjects"]["math"].get("diagnosed"))
        self.cli("practice.py","result",r.code(earlier),scripts=r.NEW)
        self.assertFalse(self.cli("learner.py","status",scripts=r.NEW)["profile"]["subjects"]["math"]["diagnosed"])


if __name__=="__main__":
    unittest.main(verbosity=2)
