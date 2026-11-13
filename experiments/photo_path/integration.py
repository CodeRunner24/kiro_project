"""Real browser file upload -> inferred photo coordinates -> real Unreal job."""
import hashlib,json,sys,timeit
from pathlib import Path
import requests
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/'artifacts'
URL='http://127.0.0.1:17841'


def main():
    start=timeit.default_timer(); errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(viewport=dict(width=1500,height=1500))
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(URL);expect(page.locator('#scene option')).to_have_count(4)
        page.select_option('#controller','both')
        page.fill('#note','Photo route / perspective and shadow fixture')
        page.set_input_files('#photoInput',str(OUT/'perspective_shadow/input.jpg'))
        expect(page.locator('#extractPhoto')).to_be_enabled()
        expect(page.locator('#run')).to_be_disabled()
        page.click('#extractPhoto');expect(page.locator('#run')).to_be_enabled(timeout=15000)
        coordinates_url=page.locator('#photoCoordinates').get_attribute('href')
        extracted=requests.get(URL+coordinates_url).json()
        assert not extracted['llm_used']
        page.screenshot(path=str(OUT/'ui_photo_preview.png'),full_page=True)
        page.click('#run');page.wait_for_function("sessionStorage.getItem('routeLabJob')!==null")
        job=page.evaluate("sessionStorage.getItem('routeLabJob')")
        expect(page.locator('#status')).to_have_text('Test tamamlandı',timeout=90000)
        result=requests.get(URL+f'/api/jobs/{job}/result').json()
        assert result['route']['source']=='photo_red_line'
        assert result['route']['input']['photo_source']==extracted['photo_source']
        assert result['route']['input']['points_px']==extracted['points_px']
        assert result['metadata']['policy_unchanged']
        first=result['results'][0]['trace'][0]['position'][:2]
        assert all(abs(x-y/10)<.01 for x,y in zip(first,extracted['points_px'][0]))
        assert next(r for r in result['results'] if r['controller']=='reactive')['success']
        page.reload();expect(page.locator('#outcomes article')).to_have_count(2)
        expect(page.locator('#photoWork')).to_be_visible()
        page.locator('#scrub').evaluate("el=>{el.value=el.max;el.dispatchEvent(new Event('input',{bubbles:true}));}")
        page.screenshot(path=str(OUT/'ui_photo_result.png'),full_page=True)
        # A new ambiguous photograph must invalidate the old runnable preview.
        page.set_input_files('#photoInput',str(OUT/'branched/input.png'))
        expect(page.locator('#extractPhoto')).to_be_enabled()
        expect(page.locator('#run')).to_be_disabled()
        page.click('#extractPhoto');expect(page.locator('#photoMessage')).to_have_class('error')
        expect(page.locator('#run')).to_be_disabled()
        # Frame-less image: manual four-corner calibration, no guessed crop.
        page.set_input_files('#photoInput',str(OUT/'bridge/rectified.png'))
        expect(page.locator('#manualCorners')).to_be_enabled()
        page.click('#manualCorners')
        svg=page.locator('#photoCanvas');svg.scroll_into_view_if_needed()
        for x,y in [(1,1),(998,1),(998,748),(1,748)]:
            pt=svg.evaluate('(el,q)=>{const p=el.createSVGPoint();p.x=q[0];p.y=q[1];const r=p.matrixTransform(el.getScreenCTM());return [r.x,r.y];}',[x,y])
            page.mouse.click(*pt)
        expect(page.locator('#extractPhoto')).to_be_enabled()
        page.click('#extractPhoto');expect(page.locator('#run')).to_be_enabled()
        page.click('#reverse');expect(page.locator('#run')).to_be_disabled()
        page.click('#preview');expect(page.locator('#run')).to_be_enabled()
        mobile=browser.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
        mobile.on('pageerror',lambda e:errors.append(str(e)))
        mobile.goto(URL);expect(mobile.locator('#scene option')).to_have_count(4)
        mobile.set_input_files('#photoInput',str(OUT/'bridge/input.jpg'))
        expect(mobile.locator('#extractPhoto')).to_be_enabled()
        mobile.click('#extractPhoto');expect(mobile.locator('#run')).to_be_enabled()
        assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        mobile.screenshot(path=str(OUT/'ui_mobile_photo.png'),full_page=True)
        browser.close()
    assert not errors,errors
    summary=dict(status='passed',job_id=job,photo_source=extracted['photo_source'],method=extracted['method'],
        extracted_points_px=extracted['points_px'],actual_start_m=first,
        results=[{k:v for k,v in r.items() if k!='trace'} for r in result['results']],
        frame_less_manual_corners=True,reverse_preserves_photo_provenance=True,ambiguous_photo_blocks_run=True,
        reload_restores_photo=True,mobile_layout=True,javascript_errors=errors,total_s=timeit.default_timer()-start)
    (OUT/'integration.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
