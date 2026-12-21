from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import subprocess,sys,json,os
cloud=os.getenv('CODESPACES')=='true'
server=subprocess.Popen([sys.executable,'server.py','--no-browser'])
static=subprocess.Popen([sys.executable,'-m','http.server','8766','--bind','127.0.0.1','--directory','docs'])
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        for local in [False,True]:
            p=browser.new_page(viewport={'width':390,'height':844})
            p.on('pageerror',lambda e:print(e,flush=True))
            p.goto('http://127.0.0.1:8765/' if local else 'http://127.0.0.1:8766/compare.html')
            if local and cloud:
                expect(p.locator('h1')).to_have_text('Rootbit Cloud')
                expect(p.locator('#launch')).to_be_hidden()
            p.click('#demo')
            expect(p.locator('#msg')).to_have_text('Demo results use bundled Memo files only.')
            expect(p.locator('#cu')).to_contain_text('8791')
            for k,n in zip('abc',['memo1.so','memo4.so','memo.json']):
                p.set_input_files('#'+k,n)
            p.click('#run')
            expect(p.locator('#out')).to_be_visible()
            assert p.locator('#compute').is_visible()==local
            with p.expect_download() as dl:
                p.click('#save')
            result=json.loads(Path(dl.value.path()).read_bytes())
            assert result['before']['bytes']==17280 and result['after']['bytes']==2304
            if local:
                assert result['measurement']==json.loads(Path('report.json').read_bytes())
            else: assert 'measurement' not in result
            p.set_input_files('#a','memo.json')
            p.click('#run')
            expect(p.locator('#msg')).to_contain_text('ELF64')
            expect(p.locator('#out')).to_be_hidden()
            print('UI passed',local,cloud)
            p.close()
        browser.close()
finally:
    for proc in [server,static]:
        proc.terminate()
        proc.wait()
