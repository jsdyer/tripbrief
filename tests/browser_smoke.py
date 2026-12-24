"""Exercise the built application at its real project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def main():
    screenshots=ROOT/'browser-checks';screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT/'dist',Path(temporary)/'tripbrief')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=temporary))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                executable=os.environ.get('CHROMIUM_PATH')
                browser=p.chromium.launch(**({'executable_path':executable} if executable else {}))
                page=browser.new_page(viewport={'width':1280,'height':1000});errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto('http://127.0.0.1:'+str(server.server_port)+'/tripbrief/')
                expect(page.locator('#result-count')).to_contain_text(str(len(json.loads((ROOT/'web/data/index.json').read_text())['countries'])))
                expect(page.locator('#world-map svg')).to_be_visible()
                expect(page.locator('#world-map .available[data-place="JP"]')).to_have_count(1)
                current=page.url
                page.locator('#world-map select').select_option('Caribbean')
                atlas=page.locator('#world-map svg')
                prior=atlas.get_attribute('viewBox')
                atlas.press('ArrowRight')
                assert atlas.get_attribute('viewBox')!=prior
                atlas.press('Home')
                assert atlas.get_attribute('viewBox')=='0 0 1080 540'
                # Select a point inside Brazil on the real SVG, independent of its advice level.
                box=atlas.bounding_box()
                atlas.click(position={'x':box['width']*128/360,'y':box['height']*100/180})
                expect(page.locator('#detail h2')).to_have_text('Brazil')
                assert page.url==current
                page.locator('#legend button').last.click()
                expect(page.locator('#level')).to_have_value('3')
                assert page.locator('#countries .country').count()==int(page.locator('#legend strong').last.inner_text())
                page.locator('#reset-filters').click()
                page.locator('#regional').check()
                assert page.locator('#world-map .available').count()<=page.locator('#countries .country').count()
                page.locator('#reset-filters').click()
                page.locator('#search').fill('Açores')
                expect(page.locator('#countries .country')).to_have_count(1)
                page.locator('#countries .country').click()
                expect(page.locator('#detail h2')).to_have_text('Azores')
                page.get_by_role('button',name='Add to my trip').click()
                page.locator('#tab-trip').click()
                expect(page.locator('#trip-map .pin')).to_have_count(1)
                page.locator('#stop-links button').click()
                expect(page.locator('#stop-PT-20')).to_be_focused()
                page.locator('#trip-title').fill('My trip <script>alert(1)</script>')
                page.get_by_label('Arrival date for Azores',exact=True).fill('2027-06-03')
                page.get_by_label('Departure date for Azores',exact=True).fill('2027-06-08')
                page.get_by_label('Notes for Azores').fill('<img src=x onerror=alert(1)> Meet at the ferry')
                page.locator('#save').click()
                expect(page.locator('#trip-status')).to_contain_text('Saved on this device')
                page.locator('#clear').click()
                expect(page.locator('#stops .stop')).to_have_count(0)
                expect(page.locator('#trip-overview')).to_be_hidden()
                page.locator('#load').click()
                expect(page.locator('#stops .stop')).to_have_count(1)
                expect(page.get_by_label('Arrival date for Azores',exact=True)).to_have_value('2027-06-03')
                assert page.locator('img').count()==1
                assert page.locator('.ticket img').get_attribute('src')=='./trip.svg'
                with page.expect_download() as event: page.locator('#download-json').click()
                exported=json.loads(Path(event.value.path()).read_text())
                assert exported['stops'][0]['code']=='PT-20'
                with page.expect_download() as event: page.locator('#download-brief').click()
                html=Path(event.value.path()).read_text()
                assert '&lt;img' in html and '<img' not in html and '2027-06-08' in html
                page.locator('#import').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"schema":3}'})
                expect(page.locator('#trip-status')).to_contain_text('Use a Trip Brief export')
                expect(page.locator('#stops .stop')).to_have_count(1)
                exported['title']='Imported trip'
                page.locator('#import').set_input_files({'name':'trip.json','mimeType':'application/json','buffer':json.dumps(exported).encode()})
                expect(page.locator('#trip-title')).to_have_value('Imported trip')
                expect(page.locator('#trip-status')).to_contain_text('Imported 1 destinations')
                page.screenshot(path=str(screenshots/'desktop.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.screenshot(path=str(screenshots/'mobile.png'),full_page=True)
                page.locator('#forget').click()
                assert page.evaluate("localStorage.getItem('coolcode:tripbrief:trip')") is None
                page.goto('http://127.0.0.1:'+str(server.server_port)+'/tripbrief/entry/japan/')
                page.get_by_role('link',name='Open Japan in my trip planner').click()
                expect(page.locator('#detail h2')).to_have_text('Japan')
                expect(page.locator('#detail .entry-links')).to_contain_text('90 days')
                expect(page.locator('#detail .entry-links a').first).to_have_attribute('href','https://travel.gc.ca/destinations/japan#entryexit')
                expect(page.locator('#detail .entry-links a').last).to_have_attribute('href','https://www.canada.ca/en/immigration-refugees-citizenship/services/visit-canada/check-visa-eta.html')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                expect(page.locator('#world-map svg')).to_be_visible()
                assert page.locator('#world-map svg').get_attribute('viewBox')!='0 0 1080 540'
                page.locator('#reset-filters').click()
                page.locator('#world-map select').select_option('Caribbean')
                page.locator('#world-map .pin[data-place="LC"]').click()
                expect(page.locator('#detail h2')).to_have_text('Saint Lucia')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.route('**/data/map.json',lambda r:r.fulfill(status=404))
                page.reload()
                expect(page.locator('#world-map')).to_contain_text('map could not load')
                page.locator('#search').fill('Japan')
                page.locator('#countries .country').click()
                expect(page.locator('#detail h2')).to_have_text('Japan')
                page.locator('#detail').get_by_role('button',name='Travel money').click()
                expect(page.locator('#first-currency')).to_have_value('JPY')
                expect(page.locator('#money-result svg')).to_have_count(2)
                page.locator('#budget').fill('350')
                page.locator('#trip-days').fill('5')
                expect(page.locator('#money-summary')).to_contain_text('70.00 per day')
                page.locator('#second-currency').select_option('NOK')
                page.locator('#money-result button').last.click()
                expect(page.locator('#base-currency')).to_have_value('NOK')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.locator('#tab-explore').click()
                expect(page.locator('#detail h2')).to_have_text('Japan')
                page.goto('http://127.0.0.1:'+str(server.server_port)+'/tripbrief/#money')
                expect(page.locator('#money-result svg')).to_have_count(2)
                page.screenshot(path=str(ROOT/'browser-checks'/'money.png'),full_page=True)
                for width in (1280, 320):
                    page.set_viewport_size({'width':width,'height':880})
                    page.goto(f'http://127.0.0.1:{server.server_port}/tripbrief/#passports')
                    page.click('#tab-passports')
                    page.select_option('#passport-year','2025-2026')
                    expect(page.locator('.visa')).to_have_count(10)
                    page.select_option('#passport-rank','2')
                    page.locator('#passport-deck').get_by_text('Italy').click()
                    expect(page.locator('#passport-score')).to_contain_text('You found it')
                    expect(page.locator('#passport-compare')).to_contain_text('958')
                    expect(page.locator('#passport-compare')).to_contain_text('1,322')
                    page.locator('#passport-results summary').click()
                    assert page.locator('#passport-rows tr').count()==10
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    page.select_option('#passport-year','2023-2024')
                    page.reload()
                    expect(page.locator('.visa')).to_have_count(5)
                    page.click('#passport-reveal')
                    expect(page.locator('#passport-compare')).to_contain_text('No comparison')
                    expect(page.locator('#passport-compare')).to_contain_text('2,124')
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    page.click('#tab-explore')
                    assert 'report=' not in page.url
                assert not errors,errors
                browser.close()
            print('Browser passed: catalogue, territories, dates, save/load, validated imports, safe offline export and mobile layout')
        finally: server.shutdown()

if __name__=='__main__': main()
