"""换档时打开的错题本不能沿用前一位学生的草稿或照片（复查方提供，原件 dist/检查/photo_followup_5cb34dc.py，断言没有改动）。
需要 Playwright 和 Chromium，没装就跳过。使用测试夹具与临时档案，聊天消息只投给内存中的替身。
"""
import base64
import json
from pathlib import Path
import sys
import unittest
try:
    from playwright.sync_api import sync_playwright
except ImportError:   # 没装 Playwright：跳过这一项
    sync_playwright = None

ROOT = next(p for p in [Path.cwd(), *Path(__file__).resolve().parents]
            if (p/"tests/test_record_delivery.py").is_file())
sys.path.insert(0,str(ROOT/"tests"))
import test_record_delivery as fixtures
import xglib as X


@unittest.skipIf(sync_playwright is None, "要 Playwright 和 Chromium")
class PhotoSwitch(unittest.TestCase):
    def test_stale_draft_and_photo_after_switch(self):
        runner=fixtures.DeskArchive()
        runner.setUp()
        self.addCleanup(runner.tearDown)
        home=Path(runner.home).resolve()
        self.assertTrue(home.name.startswith("xg-test-rec-"))
        arc=home/"学习档案"
        self.assertEqual(arc.resolve(),arc)
        def rpc(n,a):
            return runner.call(n,**a)

        bridge="""window.chat=[];window.XGHost={...window.XGHost,inHost:true,log(){},setLogWorkspace(){},flushLog(){},
          say:async t=>{window.chat.push(t);return true;},connect:async()=>true,
          waitToolResult:async()=>({structuredContent:{workspace:WS,subject:'math'}}),
          callTool:async(n,a)=>{const v=await window.rpc(n,a);if(v.isError)throw Error(v.content[0].text);return v}};""".replace('WS',json.dumps(str(home)))
        html=X.fill_page((ROOT/"xgteacher-self-study-skills/assets/map/map.html").read_text(encoding="utf-8"),XG_BOOT=bridge)
        with sync_playwright() as driver:
            browser=driver.chromium.launch()
            ctx=browser.new_context(viewport={"width":1320,"height":1040})
            ctx.route("**/*",lambda req: req.fulfill(status=200,body=html,content_type="text/html") if req.request.url=="https://local-desk.test/" else req.abort())
            page=ctx.new_page()
            page.set_default_timeout(8500)
            page.expose_function('rpc',rpc)
            page.goto("https://local-desk.test/")
            page.locator('.mb-open').click()
            page.locator('.mb-head .go').click()
            page.locator('.mb-entry textarea').first.fill('A的专属草稿')
            page.locator('.ph-add input').set_input_files({'name':'A.png','mimeType':'image/png','buffer':base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')})
            page.locator('.ph-list img').wait_for()
            fixtures.run("learner.py","init","--nickname","小祺","--birth","2017-09","--grade","3","--term","上","--unit","8","--subject","math","--force",home=runner.home)
            page.locator('.kid').filter(has_text="小祺").first.wait_for()
            page.wait_for_timeout(350)
            controls=page.locator('.mb-entry textarea:visible')
            stale=controls.count()>0 and "A的专属草稿" in controls.first.input_value()
            previews=page.locator('.ph-list img:visible').count()
            if stale or previews:
                page.locator('.mb-entry .go').click()
                page.wait_for_timeout(900)
            received=page.evaluate('chat.some(t=>t.includes("A的专属草稿"))')
            files=[p.name for p in (arc/"错题本/照片").glob("*.jpg")]
            browser.close()
        self.assertEqual((stale,previews,files,received),(False,0,[],False),
                         "依次为旧草稿可见、旧图数、新档照片文件、模拟对话收到旧文本")


if __name__=="__main__":
    unittest.main(verbosity=2)
