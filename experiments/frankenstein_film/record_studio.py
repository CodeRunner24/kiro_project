"""Capture an actual two-sketch session in the latest local Studio."""
import hashlib
import json
import math
from pathlib import Path
import sys
import time

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parents[2] / 'runtime/award-evidence/frankenstein-film'  # recorded takes and edits
ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / 'runtime/studio_sessions/97b39533f6'
SESSIONS = ROOT / 'runtime/studio_sessions'
WORLDS = ROOT / 'apps/world_mcp/worlds'
before = {p.name for p in SESSIONS.iterdir()}
read = lambda path: json.loads(path.read_text(encoding='utf-8'))
moments = {}
errors = []
(HERE / 'browser').mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width': 1600, 'height': 940}, device_scale_factor=1,
                                  record_video_dir=HERE / 'browser', record_video_size={'width': 1600, 'height': 940})
    page = context.new_page()
    clock = time.perf_counter()
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script('''window.addEventListener('DOMContentLoaded', () => {
      const dot = document.createElement('span');
      dot.style.cssText = 'position:fixed;z-index:2147483647;pointer-events:none;width:18px;height:18px;border:2px solid #0c221c;border-radius:50%;background:#e9fd9a;transform:translate(-50%,-50%);display:none;box-shadow:0 0 0 3px #f3ffcb80';
      document.body.append(dot);
      window.addEventListener('pointermove', e => { dot.style.display='block'; dot.style.left=e.clientX+'px'; dot.style.top=e.clientY+'px'; });
      window.addEventListener('pointerdown', () => { dot.style.transform='translate(-50%,-50%) scale(.72)'; });
      window.addEventListener('pointerup', () => { dot.style.transform='translate(-50%,-50%)'; });
    });''')
    page.goto('http://localhost:3042/', wait_until='networkidle')

    def mark(name, element=None):
        moments[name] = round(time.perf_counter() - clock, 3)
        print(f'{moments[name]:7.2f} s  {name}', flush=True)
        (element or page).screenshot(path=str(HERE / 'browser' / f'{name}.png'))
        (HERE / 'browser/moments.json').write_text(json.dumps(moments, indent=2), encoding='utf-8')

    def button(name):
        return page.get_by_role('button', name=name, exact=True)

    def glide(control):
        control.scroll_into_view_if_needed()
        rect = control.bounding_box()
        page.mouse.move(rect['x'] + rect['width'] / 2, rect['y'] + rect['height'] / 2, steps=20)
        page.wait_for_timeout(210)
        page.mouse.click(rect['x'] + rect['width'] / 2, rect['y'] + rect['height'] / 2)

    source = SAVED / 'upload.png'
    page.locator('input[type=file]').first.set_input_files(source)
    expect(button('Bring it to life')).to_be_visible(timeout=20000)
    mark('paper-in-studio')
    page.locator('#lab-notes-toggle').click()
    dims = page.get_by_text('World size (m)', exact=True).locator('..').locator('input')
    dims.nth(0).fill('80')
    dims.nth(1).fill('60')
    page.locator('#method').get_by_role('radio', name='Hybrid SAM 3.1').click()
    page.locator('#lab-notes-toggle').click()
    mark('before-interpret')
    glide(button('Bring it to life'))
    mark('started-interpret')
    ready = button('Build the world')
    expect(ready).to_be_visible(timeout=340000)
    ink = page.locator('[data-scene-map] img')
    ink.evaluate('image => image.decode()')
    if button('No river').count():
        glide(button('No river'))
    expect(ready).to_be_enabled()
    mark('interpreted')
    fingerprint = hashlib.sha256(source.read_bytes()).digest()
    session, = [s for s in SESSIONS.iterdir() if s.name not in before and (s / 'scene.json').exists()
                and (s / 'upload.png').exists() and hashlib.sha256((s / 'upload.png').read_bytes()).digest() == fingerprint]
    world = WORLDS / f'studio_{session.name}'
    assert read(session / 'scene.json')['world_size_m'] == [80, 60]
    glide(ready)
    test = button('Start playtest')
    expect(test).to_be_visible(timeout=40000)
    expect(page.locator('[data-entity="house_1"]')).to_have_attribute('data-movable', '1', timeout=15000)
    r1 = read(world / 'rev_0001.json')
    pick = lambda scene, eid: next(e for e in scene['entities'] if e['id'] == eid)
    house_before = pick(r1, 'house_1')
    orig = house_before['center_m'][:2]
    target = [orig[0] + 3.55, orig[1] + 1.8]
    marker = page.locator('[data-entity="house_1"]')
    marker.scroll_into_view_if_needed()
    page.locator('[data-scene-map] img').evaluate('image => image.decode()')
    box, map_rect = marker.bounding_box(), page.locator('[data-scene-map]').bounding_box()
    x, y = box['x']+box['width']/2, box['y']+box['height']/2
    end_x, end_y = map_rect['x'] + target[0]/80*map_rect['width'], map_rect['y'] + target[1]/60*map_rect['height']
    page.mouse.move(x, y, steps=15)
    mark('pickup-house')
    page.wait_for_timeout(450)
    page.mouse.down()
    for i in range(1, 22):
        page.mouse.move(x + (end_x-x)*i/21, y + (end_y-y)*i/21)
        page.wait_for_timeout(22)
    page.mouse.up()
    deadline = time.monotonic() + 15
    while not (world / 'rev_0002.json').is_file() and time.monotonic() < deadline:
        page.wait_for_timeout(100)
    if not (world / 'rev_0002.json').is_file():
        marker.click()
        form = page.locator('#transform-form')
        form.locator('[name=x]').fill(str(round(target[0], 3)))
        form.locator('[name=y]').fill(str(round(target[1], 3)))
        glide(button('Apply transform'))
        page.wait_for_function('() => document.querySelector("#transform-form") !== null')
        page.wait_for_timeout(400)
    moved = read(world / 'rev_0002.json')
    assert math.dist(pick(moved, 'house_1')['center_m'][:2], target) < .28
    page.evaluate('scrollTo(0,0)')
    page.locator('[data-scene-map] img').evaluate('image => image.decode()')
    mark('house-moved')
    revise = page.locator('#revise-link')
    if not revise.is_visible():
        page.locator('#lab-notes-toggle').click()
    glide(revise)
    page.locator('input[type=file]').first.set_input_files(SAVED / 'rev_upload.png')
    mark('upload-second-drawing')
    expect(page.locator('#changes')).to_be_visible(timeout=340000)
    if button('No river').count():
        glide(button('No river'))
    if page.locator('#matches-checked').count():
        page.locator('#matches-checked').click()
    mark('review-drawing-patch')
    apply = page.locator('#apply-patch')
    if not apply.is_enabled():
        apply = button('Apply, keep my edits')
    glide(apply)
    expect(test).to_be_enabled(timeout=22000)
    changed = read(world / 'rev_0003.json')
    assert pick(changed, 'house_1')['center_m'] == pick(moved, 'house_1')['center_m']
    assert pick(changed, 'stall_2')['center_m'] != pick(moved, 'stall_2')['center_m']
    page.evaluate('scrollTo(0,0)')
    page.locator('[data-scene-map] img').evaluate('image => image.decode()')
    mark('new-world')
    for name, scene in [('original', r1), ('hand-edit', moved), ('redraw', changed)]:
        (HERE / f'{name}.json').write_text(json.dumps(scene, ensure_ascii=False, indent=2), encoding='utf-8')
    glide(test)
    mark('test-start')
    expect(page.locator('#gauge')).to_be_visible(timeout=180000)
    mark('test-result')
    job = read(session / 'timeline.json')[-1]['job']
    source_run = ROOT / 'apps/world_mcp/runs' / job / 'result.json'
    report = read(source_run)
    summary = [s['successes'] for s in report['summary']]
    assert summary == [10, 10] and not errors, (summary, errors)
    (HERE / 'playtest.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    page.wait_for_timeout(650)
    video = page.video
    context.close()
    video.save_as(HERE / 'browser/studio-session.webm')
    (HERE / 'browser/session.json').write_text(json.dumps(dict(session=session.name, world=world.name, job=job, moments=moments,
       house_before=house_before['center_m'], house_after=pick(changed, 'house_1')['center_m'], summaries=summary, errors=errors), indent=2), encoding='utf-8')
    print('Verified browser world:', world.name, 'job:', job, 'scores:', summary, flush=True)
