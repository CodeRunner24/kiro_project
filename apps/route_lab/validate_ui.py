"""Actual local Chromium input + real Unreal jobs; no browser/API mocks."""
import json
import time
import timeit
from pathlib import Path
import requests
from playwright.sync_api import sync_playwright, expect

HERE=Path(__file__).resolve().parent
OUT=HERE/'validation'
URL='http://127.0.0.1:17841'


def draw(page,points):
    box=page.locator('#map').bounding_box()
    scale=lambda p:(box['x']+p[0]/1000*box['width'],box['y']+p[1]/750*box['height'])
    page.mouse.move(*scale(points[0])); page.mouse.down()
    for point in points[1:]: page.mouse.move(*scale(point),steps=22)
    page.mouse.up()


def run():
    start=timeit.default_timer(); rows=[]; errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(viewport={'width':1500,'height':1300},device_scale_factor=1)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(URL); expect(page.locator('#scene option')).to_have_count(4)
        page.screenshot(path=str(OUT/'ui_empty.png'),full_page=True)
        for name,points in [('forward',[[222,311],[380,375],[619,375],[719,438.5]]),
                            ('reverse',[[740,480],[620,375],[380,375],[220,280]])]:
            page.select_option('#controller','both')
            page.fill('#note',name+' user-drawn route')
            draw(page,points)
            expect(page.locator('#run')).to_be_disabled()
            page.click('#preview'); expect(page.locator('#run')).to_be_enabled()
            page.screenshot(path=str(OUT/f'{name}_preview.png'),full_page=True)
            page.click('#run'); expect(page.locator('#preview')).to_be_disabled()
            # Refresh during startup must resume the same route/job.
            page.wait_for_function("sessionStorage.getItem('routeLabJob') !== null")
            key=page.evaluate("sessionStorage.getItem('routeLabJob')")
            if name=='forward':
                page.reload(); expect(page.locator('#preview')).to_be_disabled()
                # The real manager must reject a concurrent second engine job.
                saved=requests.get(URL+f'/api/jobs/{key}/route').json()
                conflict=requests.post(URL+'/api/jobs',json={'input':saved['input'],'preview_hash':saved['preview_hash']})
                assert conflict.status_code==409,conflict.text
            expect(page.locator('#status')).to_have_text('Test tamamlandı',timeout=90000)
            expect(page.locator('#outcomes article')).to_have_count(2)
            expect(page.locator('#previewInfo')).to_be_visible()
            result=requests.get(URL+f'/api/jobs/{key}/result').json()
            assert result['route']['input']['original_prompt']==name+' user-drawn route'
            actual_first=result['results'][0]['trace'][0]['position'][:2]
            assert all(abs(v-w/10)<.01 for v,w in zip(actual_first,points[0]))
            assert result['metadata']['policy_unchanged']
            page.select_option('#trial','1'); page.click('#play')
            page.wait_for_function("Number(document.getElementById('scrub').value)>3")
            page.click('#play')
            assert page.locator('#actual').get_attribute('points')
            page.screenshot(path=str(OUT/f'{name}_result.png'),full_page=True)
            page.locator('#terminal').evaluate('(el)=>el.open=true')
            expect(page.locator('#terminalText')).to_contain_text('ENGINE COMMAND',timeout=10000)
            rows.append(dict(route=name,job_id=key,results=[{k:v for k,v in r.items() if k!='trace'} for r in result['results']],
                requested_start_px=points[0],actual_start_m=actual_first,worker_wall_s=result['metadata']['wall_s']))
            page.locator('#terminal').evaluate('(el)=>el.open=false')
            if name=='forward':
                with page.expect_download() as downloaded: page.click('#export')
                exported=downloaded.value
                exported.save_as(str(OUT/'exported_route.json'))
                assert json.loads((OUT/'exported_route.json').read_text())['input']['original_prompt']==name+' user-drawn route'
                page.reload(); expect(page.locator('#outcomes article')).to_have_count(2)
        # Route edits must invalidate successful previous previews/results.
        page.click('#reverse'); expect(page.locator('#run')).to_be_disabled(); expect(page.locator('#playback')).to_be_hidden()
        page.click('#example'); page.click('#preview'); expect(page.locator('#run')).to_be_enabled()
        page.click('#run'); page.wait_for_function("sessionStorage.getItem('routeLabJob') !== null")
        key=page.evaluate("sessionStorage.getItem('routeLabJob')")
        page.wait_for_function("fetch('/api/jobs/'+sessionStorage.getItem('routeLabJob')).then(r=>r.json()).then(s=>s.phase==='starting')",timeout=30000)
        page.click('#cancel'); expect(page.locator('#status')).to_have_text('Test iptal edildi',timeout=45000)
        rows.append(dict(route='cancelled_startup',job_id=key,status=requests.get(URL+f'/api/jobs/{key}').json()['phase']))
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        mobile.goto(URL); expect(mobile.locator('#scene option')).to_have_count(4)
        mobile.click('#example'); mobile.click('#preview'); expect(mobile.locator('#run')).to_be_enabled()
        assert mobile.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1')
        mobile.screenshot(path=str(OUT/'ui_mobile.png'),full_page=True)
        mobile.set_input_files('#import',str(OUT/'exported_route.json'))
        expect(mobile.locator('#run')).to_be_enabled()
        expect(mobile.locator('#note')).to_have_value('forward user-drawn route')
        browser.close()
    assert not errors,errors
    data=dict(status='passed',tests=rows,javascript_errors=errors,desktop_render_verified=True,mobile_layout_verified=True,
        actual_pointer_drawing=True,refresh_resumes_job=True,stale_preview_disabled=True,cancellation_verified=True,
        elapsed_s=timeit.default_timer()-start)
    (OUT/'ui_validation.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(json.dumps(data,indent=2))


if __name__=='__main__': run()
