"""Independent artifact, calibration, preservation and rendered-report checks."""
import hashlib
import json
import subprocess
import sys
import timeit
from pathlib import Path

import cv2
import numpy as np
import requests
from PIL import Image
from playwright.sync_api import sync_playwright
from tqdm import tqdm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE/'artifacts'


def read(name):
    return json.loads((OUT/name).read_text(encoding='utf-8'))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    start = timeit.default_timer()
    combined, raw, prep = read('combined.json'), read('model.prediction.json'), read('preparation.json')
    checks = []
    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)
        print('PASS', name, flush=True)

    digest = hashlib.sha256((OUT/'input.png').read_bytes()).hexdigest()
    check('Same original image hash in request, combined output and preparation',
          digest == combined['source_image']['sha256'] == prep['input_sha256'] == read('request_manifest.json')['image_sha256'])
    check('Saved prediction exactly equals parsed original model text',
          raw == json.loads((OUT/'model.content.txt').read_text(encoding='utf-8')))
    check('Every model object bbox preserved unchanged',
          [o['bbox'] for o in combined['objects']] == [o['bbox'] for o in raw['objects']])
    check('Model route preserved unchanged', combined['model_route']['points_image_normalized'] == raw['route']['points'])
    check('Written dimensions used; legacy extractor 100x75 default not used',
          combined['world_size_m'] == raw['world_size_m'] == [50,30] and read('cv_extraction.raw.json')['world_size_m'] == [100,75])
    w,h = combined['world_size_m']
    route = np.array(combined['route']['points_world_xy_m'])
    pixels = np.array(combined['route']['points_map_px'])
    expected = pixels / [999,749] * [w,h]
    check('Independent 2-axis scale calculation within 0.0001m', np.max(np.abs(expected-route)) < .0001)
    check('Route length independently recomputed within 0.001m',
          abs(np.linalg.norm(np.diff(route,axis=0),axis=1).sum()-combined['route']['length_m']) < .001)
    check('All route points within 50x30m world', np.all(route>=0) and np.all(route<=[w,h]))
    matrix = np.array(combined['coordinate_system']['homography'],np.float64)
    corners = np.array(combined['coordinate_system']['map_corners_image_px'],np.float32)
    mapped = cv2.perspectiveTransform(corners[None],matrix)[0]
    check('Recorded corners map to all four calibrated image corners',
          np.max(np.abs(mapped-np.array([[0,0],[999,0],[999,749],[0,749]]))) < .001)
    ends = sum(json.loads(line).get('done',False) for line in (OUT/'model.stream.jsonl').read_text(encoding='utf-8').splitlines())
    check('One complete, normally stopped model response recorded', ends==1 and read('timing.json')['done_reason']=='stop')
    check('Manual preprocessing disclosed in final JSON',
          combined['preprocessing']['map_corners_manually_marked'] and combined['preprocessing']['experimental_red_filter_used'])
    check('No model-generated asset path assigned', all(o['asset_path'] is None for o in combined['objects']))
    check('Output explicitly marked 2D, not engine-ready', combined['ready_for_unreal'] is False)
    for path in tqdm(sorted(OUT.glob('*.png')), desc='Verify PNGs', file=sys.stdout):
        with Image.open(path) as im:
            im.verify()
    check('Every PNG decodes', True)
    tracked = subprocess.run(['git','diff','--exit-code','HEAD','--'],cwd=ROOT,capture_output=True,text=True)
    check('All previously tracked project files unchanged', tracked.returncode==0)

    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width':1440,'height':1080}, device_scale_factor=1)
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.goto((HERE/'RESULTS.html').as_uri(),wait_until='load')
        page.wait_for_function('Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0)')
        check('All six embedded report images rendered', page.locator('img').count()==6)
        check('Raw model JSON visible in report', raw['dimension_text'] in page.locator('pre').first.inner_text())
        check('Full combined JSON visible in report', json.loads(page.locator('pre').nth(1).inner_text())==combined)
        check('Desktop report has no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        page.screenshot(path=str(OUT/'report_desktop.png'))
        page.locator('.grid').first.screenshot(path=str(OUT/'report_boxes.png'))
        page.locator('.tablewrap').screenshot(path=str(OUT/'report_measurements.png'))
        page.locator('h2').filter(has_text='6. Dönen ham').evaluate('(e)=>e.scrollIntoView()')
        page.screenshot(path=str(OUT/'report_raw_json.png'))
        page.set_viewport_size({'width':390,'height':844})
        page.goto((HERE/'RESULTS.html').as_uri(),wait_until='load')
        check('Mobile report has no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        page.screenshot(path=str(OUT/'report_mobile.png'))
        check('No browser page errors',not errors)
        browser.close()
    resident = requests.get('http://127.0.0.1:11434/api/ps',timeout=15).json()
    check('Ollama has no resident models after test',resident.get('models')==[])
    result = {'passed':True,'checks':checks,'elapsed_s':timeit.default_timer()-start,
              'browser_errors':errors,'resident_after_verification':resident}
    (OUT/'verification.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':
    main()
