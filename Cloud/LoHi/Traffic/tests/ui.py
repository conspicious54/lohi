from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium')
    tab=b.new_page(viewport={'width':1320,'height':1020})
    errors=[]
    tab.on('pageerror',lambda e:errors.append(e))
    tab.set_content((Path(__file__).resolve().parents[1]/'Umatilla.html').read_text())
    tab.screenshot(path='Umatilla.png',full_page=True)
    tab.get_by_text('60 Hz',exact=True).click()
    assert '3 / 3' in tab.locator('#metrics').inner_text()
    tab.get_by_text('Walker 491',exact=True).click()
    assert 'Visit 9' in tab.locator('#caption').inner_text()
    tab.set_viewport_size({'width':360,'height':760})
    tab.locator('#forward').click()
    assert 'Alma deck' in tab.locator('#caption').inner_text()
    assert tab.evaluate('document.documentElement.scrollWidth<=360')
    assert not errors,errors
    b.close()
