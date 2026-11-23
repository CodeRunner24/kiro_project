"""UI race/error checks without launching any Unreal job."""
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

OUT=Path(__file__).resolve().parent/'validation'
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page(viewport={'width':1400,'height':1100})
    errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:17841/')
    expect(page.locator('#scene option')).to_have_count(4)
    page.click('#example'); page.click('#preview'); expect(page.locator('#run')).to_be_enabled()
    def delayed(route):
        response=route.fetch()
        assert response.status==200
        time.sleep(.3)
        route.fulfill(response=response)
    page.route('**/api/preview',delayed)
    page.evaluate("document.getElementById('preview').click();setTimeout(()=>document.getElementById('clear').click(),50)")
    page.wait_for_timeout(700)
    expect(page.locator('#run')).to_be_disabled()
    expect(page.locator('#previewInfo')).to_be_hidden()
    page.unroute('**/api/preview',delayed)
    page.set_input_files('#import',str(OUT/'exported_route.json'))
    expect(page.locator('#run')).to_be_enabled()
    with page.expect_download() as downloaded: page.click('#export')
    saved=downloaded.value.path()
    data=json.loads(Path(saved).read_text(encoding='utf-8'))
    assert data['input']['original_prompt']=='forward user-drawn route'
    page.set_input_files('#import',{'name':'bad.json','mimeType':'application/json','buffer':b'{bad'})
    expect(page.locator('#message')).to_have_class('error')
    expect(page.locator('#run')).to_be_enabled()  # Last valid drawing remains usable.
    assert not errors,errors
    browser.close()
    result=dict(status='passed',stale_async_preview_ignored=True,export_import_round_trip=True,
        malformed_import_does_not_destroy_valid_route=True,javascript_errors=errors)
    (OUT/'ui_edge_validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
