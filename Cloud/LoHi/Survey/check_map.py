"""Exercise the saved HTML in a headless browser. Requires Playwright and Chromium."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import csv, os, shutil
html=Path('Atlas.html').read_text()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    for w,h in [(1366,900),(390,844)]:
        page=browser.new_page(viewport={'width':w,'height':h},accept_downloads=True)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(html);page.wait_for_timeout(300)
        print(w,'opening',page.locator('#seen').inner_text(),errors)
        assert not errors
        if os.environ.get('CAPTURE'):page.screenshot(path=f'check-{w}.png')
        if w<500:page.click('#mobile')
        page.check('#commons')
        print('Commons in view',page.locator('#seen').inner_text())
        if w>500:
            assert page.locator('#seen').inner_text()=='674'
        page.select_option('#jump',index=6)
        assert page.locator('#seen').inner_text()=='674'
        page.select_option('#filter','review')
        assert page.locator('#seen').inner_text()=='382'
        page.check('#status');page.check('#patch')
        page.fill('#search','Ponderosa')
        if w<500:page.click('#dismiss')
        expect=page.evaluate('visible.map(s=>s.site_id)')
        with page.expect_download() as dl:page.click('#download')
        file=dl.value.path()
        with open(file) as f:assert [r['site_id'] for r in csv.DictReader(f)]==expect
        print('CSV verified',len(expect))
        page.click('#plus');page.wait_for_timeout(100)
        page.click('#reset');page.wait_for_timeout(100)
        if w<500:page.click('#mobile')
        page.select_option('#jump',index=0)
        if w<500:page.click('#dismiss')
        pos=page.evaluate('''()=>visible.map(s=>screenPoint(s.x,s.y)).find(([x,y])=>x>40&&x<W-50&&y>130&&y<H-100)''')
        page.locator('#canvas').click(position={'x':pos[0],'y':pos[1]})
        assert 'Ponderosa' in page.inner_text('#record')
        if os.environ.get('CAPTURE'):page.screenshot(path=f'pick-{w}.png')
        page.click('#close')
        assert page.locator('#info').is_hidden()
        assert not errors,errors
        print('Record selection verified')
        if w<500:page.click('#mobile')
        page.select_option('#jump',index=1)
        assert page.is_checked('#bridge')
        page.uncheck('#status')
        page.uncheck('#commons')
        page.uncheck('#patch')
        page.fill('#search','')
        page.select_option('#filter','all')
        if w<500:page.click('#dismiss')
        if os.environ.get('CAPTURE'):page.screenshot(path=f'deck-{w}.png')
        if w<500:page.click('#mobile')
        page.select_option('#filter','none')
        if w<500:page.click('#dismiss')
        pos=page.evaluate('screenPoint(...A.bridge.intersections[0].xy)')
        page.locator('#canvas').click(position={'x':pos[0],'y':pos[1]})
        assert '2869' in page.inner_text('#record')
        page.click('#close')
        pos=page.evaluate('screenPoint(142.99,556.24)')
        page.locator('#canvas').click(position={'x':pos[0],'y':pos[1]})
        assert 'D-02-PR-070A' in page.inner_text('#record')
        print('Bridge overlay and trail hit tests passed')
        assert not errors,errors
        page.close()
    browser.close()
