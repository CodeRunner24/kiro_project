"""Restore our recorded Studio test session, then record its actual revision and playtest."""
import hashlib
import json
import math
from pathlib import Path
import time
import uuid
import sys

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parents[2] / 'runtime/award-evidence/frankenstein-film'  # recorded takes and edits
ROOT = Path(__file__).resolve().parents[2]
SID = '769a8db3de'
SESS = ROOT / 'runtime/studio_sessions' / SID
WORLD = ROOT / 'apps/world_mcp/worlds' / f'studio_{SID}'
NEW_STATES = ROOT / 'runtime/film-studio-states'
BROWSER = HERE / 'browser'
read = lambda path: json.loads(path.read_text(encoding='utf-8'))
original_moments = read(BROWSER / 'moments.json')
first_video, = list(BROWSER.glob('page*.webm'))
assert WORLD.is_dir() and (WORLD / 'rev_0002.json').is_file()
client = str(uuid.uuid4())  # Additional localhost browser session for our owned test data.
sys.path.insert(0, str(ROOT / 'apps/studio'))
from studio.studio import S, P, publish
from reflex.istate.manager.token import BaseStateToken
state = S(_reflex_internal_init=True)
session = P.Session(SID)
state.sid = SID
state.world_rev = 2
state.width_m, state.height_m = '80', '60'
state.drawing = publish(SID,session.path('drawing.png'))
state.revising = True
state.interp_mode = 'hybrid'
state._load_scene(session)
state._show_revision_plan(session)
state._refresh(session)
state_name = S.get_full_name()
key = hashlib.md5(f'{client}_{state_name}'.encode()).hexdigest()
NEW_STATES.mkdir(exist_ok=True)
(NEW_STATES / f'{key}.pkl').write_bytes(BaseStateToken.serialize(state))
errors = []
scene = lambda rev: read(WORLD / f'rev_{rev:04d}.json')
entity = lambda s, e: next(v for v in s['entities'] if v['id'] == e)

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width':1600,'height':940}, record_video_dir=BROWSER/'resume',
                                  record_video_size={'width':1600,'height':940})
    page = context.new_page()
    clock = time.perf_counter()
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script(f'''sessionStorage.setItem('token', {json.dumps(client)});
    window.addEventListener('DOMContentLoaded', () => {{
      const dot=document.createElement('span');
      dot.style.cssText='position:fixed;z-index:2147483647;pointer-events:none;width:18px;height:18px;border:2px solid #0c221c;border-radius:50%;background:#e9fd9a;transform:translate(-50%,-50%);display:none;box-shadow:0 0 0 3px #f3ffcb80';
      document.body.append(dot);
      window.addEventListener('pointermove', e => {{ dot.style.display='block'; dot.style.left=e.clientX+'px'; dot.style.top=e.clientY+'px'; }});
    }});''')
    page.goto('http://localhost:3043/', wait_until='networkidle')

    def mark(name):
        original_moments[name] = round(time.perf_counter()-clock,3)
        print(name, original_moments[name], flush=True)
        page.screenshot(path=str(BROWSER/f'{name}-resumed.png'))

    def glide(button):
        button.scroll_into_view_if_needed()
        box=button.bounding_box()
        x,y=box['x']+box['width']/2, box['y']+box['height']/2
        page.mouse.move(x,y,steps=24)
        page.wait_for_timeout(260)
        page.mouse.click(x,y)

    expect(page.locator('#changes')).to_be_visible(timeout=15000)
    expect(page.locator('#preserved')).to_contain_text('house_1.center_m',timeout=10000)
    no_river=page.get_by_role('button',name='No river',exact=True)
    if no_river.is_visible():
        glide(no_river)
        expect(no_river).to_have_count(0,timeout=15000)
    accept=page.locator('#matches-checked')
    if accept.is_visible():
        accept.click()
    patch=page.locator('#apply-patch')
    keep=page.get_by_role('button',name='Apply, keep my edits',exact=True)
    apply=keep if keep.is_visible() else patch
    expect(apply).to_be_enabled(timeout=16000)
    mark('review-drawing-patch')
    page.wait_for_timeout(260)
    glide(apply)
    test=page.get_by_role('button', name='Start playtest', exact=True)
    expect(test).to_be_enabled(timeout=22000)
    before,moved,after=(scene(i) for i in (1,2,3))
    assert entity(after,'house_1')['center_m']==entity(moved,'house_1')['center_m']
    assert entity(after,'stall_2')['center_m']!=entity(moved,'stall_2')['center_m']
    assert math.dist(entity(before,'house_1')['center_m'],entity(after,'house_1')['center_m'])>3
    page.evaluate('scrollTo(0,0)')
    page.locator('[data-scene-map] img').evaluate('image=>image.decode()')
    mark('new-world')
    for name,s in [('original',before),('hand-edit',moved),('redraw',after)]:
        (HERE/f'{name}.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
    page.wait_for_timeout(420)
    glide(test)
    mark('test-start')
    expect(page.locator('#gauge')).to_be_visible(timeout=180000)
    job=read(SESS/'timeline.json')[-1]['job']
    result=read(ROOT/'apps/world_mcp/runs'/job/'result.json')
    summary=[s['successes'] for s in result['summary']]
    print('Completed playtest',job,summary,'errors',errors,flush=True)
    assert summary==[10,10] and not errors
    mark('test-result')
    page.wait_for_timeout(1350)
    video=page.video
    context.close()
    video.save_as(BROWSER/'studio-revision.webm')
    (HERE/'playtest.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    (BROWSER/'session.json').write_text(json.dumps(dict(session=SID,world=WORLD.name,job=job,moments=original_moments,
        first_capture=str(first_video), second_capture=str(BROWSER/'studio-revision.webm'),
        house_before=entity(before,'house_1')['center_m'],house_after=entity(after,'house_1')['center_m'],
        summaries=summary,errors=errors),indent=2),encoding='utf-8')
