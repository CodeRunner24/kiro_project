"""One image -> model objects + model route -> calibrated combined 2D JSON.

The model sees only input.png and prompt.txt. Evaluation annotations are never
sent to it. The precise route in combined.json is explicitly sourced from CV;
the model's original route and complete answer are retained alongside it.
"""
import argparse
import base64
import hashlib
import html
import json
import math
import sys
import timeit
from pathlib import Path

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = HERE / 'artifacts'
sys.path.insert(0, str(ROOT / 'apps/route_lab'))
from photo_path import decode, detect_frame, extract, thin, ordered_line
from route_contract import RouteError

MODEL = 'gemma4:12b'
URL = 'http://127.0.0.1:11434'
KINDS = {'forest', 'river', 'bridge', 'house', 'road'}
MATERIALS = {'grass', 'water', 'wood', 'brick', 'mud', 'stone'}
PROMPT = '''Analyze this ONE overhead outdoor sketch, including BOTH the world
objects AND the thin red route. Return a single JSON object, no markdown:
{
  "world_size_m": [width, depth],
  "dimension_text": "the exact written size note, or empty if absent",
  "description": "brief description of the whole drawing",
  "objects": [
    {"type": "forest|river|bridge|house|road", "bbox": [xmin,ymin,xmax,ymax],
     "color_hex": "#RRGGBB", "material_key": "grass|water|wood|brick|mud|stone",
     "texture": "short semantic texture description", "description": "object description"}
  ],
  "route": {"points": [[x,y],...], "description": "where the red line goes"},
  "bridge_spans_river": true
}
All bbox and route coordinates must use the SAME coordinate system: BOTH x and
y normalized to 0..1000 across the ENTIRE supplied image, including its margins
and writing. Origin top-left, x right, y down. Do not use map-relative coordinates.
Detect objects actually visible; do not turn the red route into a road object.
Boxes tightly enclose the complete visible object, including a house's roof and
the entire river. Trace ONLY the thin RED line from its left endpoint to its
right endpoint, in connected order. Include enough vertices (8-25) to follow
curves and turns. Do not substitute the brown road for the red route. Read world
dimensions from the writing; if absent use null, never guess. Material keys are
semantic labels only; NEVER output Unreal paths or asset filenames.'''


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def load(name):
    return json.loads((OUT / name).read_text(encoding='utf-8'))


def say(message):
    print(message, flush=True)


def crimson_extract(image, corners):
    """Experimental explicit crimson-only filter; shared topology checks stay on.

    The legacy broad-red filter selects dark brown tree/bridge pixels here.
    This fixed rule was chosen by inspecting mask components, not route points.
    No points are supplied or hand-corrected, and the app code is unchanged.
    """
    start = timeit.default_timer()
    matrix = cv2.getPerspectiveTransform(np.float32(corners), np.float32([[0,0],[999,0],[999,749],[0,749]]))
    rectified = cv2.warpPerspective(image, matrix, (1000,750))
    hsv = cv2.cvtColor(rectified, cv2.COLOR_RGB2HSV)
    mask = cv2.inRange(hsv,(0,170,120),(5,255,255)) | cv2.inRange(hsv,(170,170,120),(179,255,255))
    mask = cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n < 2:
        raise ValueError('Crimson mask empty.')
    largest = float(stats[1:,cv2.CC_STAT_AREA].max())
    parts = [i for i in range(1,n) if stats[i,cv2.CC_STAT_AREA] >= max(25,largest*.01)]
    if len(parts) != 1:
        raise ValueError('Crimson mask still has multiple significant components.')
    mask = (labels == parts[0]).astype(np.uint8)*255
    if cv2.distanceTransform(mask,cv2.DIST_L2,3).max() > 18:
        raise ValueError('Crimson mask looks like a filled region.')
    skeleton = thin(mask)
    points, path = ordered_line(skeleton)
    overlay = rectified.copy()
    cv2.polylines(overlay,[np.int32(points)],False,(20,70,210),2,cv2.LINE_AA)
    for letter,p in zip(['A','B'],[points[0],points[-1]]):
        cv2.circle(overlay,tuple(map(int,p)),7,(10,90,60),-1)
        cv2.putText(overlay,letter,(int(p[0])+6,int(p[1])-10),cv2.FONT_HERSHEY_SIMPLEX,.6,(10,35,45),2)
    for name,data in [('rectified.png',rectified),('overlay.png',overlay),('mask.png',mask),('skeleton.png',skeleton*255)]:
        Image.fromarray(data).save(OUT/name)
    return {'points_px':points,'image_size_px':[1000,750],'world_size_m':[100,75],
            'corners_px':corners,'homography':matrix.tolist(),
            'method':'experimental_crimson_hsv_0_5_or_170_179_S170_V120_then_shared_ZhangSuen_ordered_graph',
            'llm_used':False,'skeleton_pixels':len(path),'elapsed_s':timeit.default_timer()-start,
            'filter_changed_for_this_input':True,'app_extractor_modified':False}


def prepare():
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / 'prompt.txt').write_text(PROMPT, encoding='utf-8')
    # Human visual rectangular annotations, frozen before inference. These are
    # approximate evaluation references, not pixel-perfect segmentation truth.
    if not (OUT / 'manual_reference.json').exists():
        save('manual_reference.json', {
            'source': 'Human visual annotation of generated input, before inference',
            'exact_ground_truth': False,
            'supplied_to_model': False,
            'expected_world_size_m': [50, 30],
            'objects': [
                {'type': 'forest', 'bbox_image_px': [110, 182, 456, 501]},
                {'type': 'river', 'bbox_image_px': [607, 129, 849, 970]},
                {'type': 'bridge', 'bbox_image_px': [566, 573, 903, 642]},
                {'type': 'house', 'bbox_image_px': [1203, 206, 1420, 391]},
                {'type': 'road', 'bbox_image_px': [898, 381, 1325, 609]},
            ]})
    image = decode((OUT / 'input.png').read_bytes())
    corners = detect_frame(image)
    corner_source = 'automatic_dark_frame'
    if corners is None:
        # Explicitly observed / manually marked in the actual input image.
        # The generated river interrupts the black border, so the existing
        # closed-quadrilateral detector cannot recognize this frame.
        corners = [[54,129],[1481,128],[1480,970],[53,973]]
        corner_source = 'human_visual_annotation_after_automatic_detector_failed'
        say('AUTO FRAME NOT FOUND: using explicitly inspected manual map corners (recorded, not model output).')
    start = timeit.default_timer()
    try:
        cv_result = extract(image, corners, OUT)
    except RouteError as error:
        save('legacy_extractor_failure.json', {'error':str(error),'method':'existing_app_photo_path.extract'})
        say('LEGACY FILTER REJECTED: ' + str(error))
        cv_result = crimson_extract(image, corners)
    save('cv_extraction.raw.json', cv_result)
    save('preparation.json', {
        'input_sha256': hashlib.sha256((OUT / 'input.png').read_bytes()).hexdigest(),
        'image_size_px': [image.shape[1], image.shape[0]], 'corners_px': corners,
        'corner_source': corner_source,
        'cv_elapsed_s': timeit.default_timer() - start,
        'cv_extractor_default_world_size_m_ignored': cv_result['world_size_m'],
        'note': 'Scale comes from the model-read written note, not the legacy route extractor default.'})
    say(f'PREPARED image={image.shape[1]}x{image.shape[0]}, map corners={corners}')
    say(f'CV route: {len(cv_result["points_px"])} vertices; {cv_result["elapsed_s"]:.3f}s')


def infer():
    show = requests.post(URL + '/api/show', json={'model': MODEL}, timeout=15)
    show.raise_for_status()
    info = show.json()
    if 'vision' not in info.get('capabilities', []):
        raise ValueError('Selected model does not advertise vision.')
    save('model_info.json', info)
    save('resident_before.json', requests.get(URL + '/api/ps', timeout=10).json())
    body = dict(model=MODEL, messages=[dict(role='user', content=PROMPT,
                images=[base64.b64encode((OUT / 'input.png').read_bytes()).decode()])],
                think=False, stream=True, format='json', keep_alive='2m',
                options=dict(temperature=0, seed=42, num_ctx=8192, num_predict=2600))
    save('request_manifest.json', {**{k: v for k, v in body.items() if k != 'messages'},
        'image_file': 'input.png', 'image_sha256': load('preparation.json')['input_sha256'],
        'prompt': PROMPT, 'annotations_or_expected_coordinates_supplied': False})
    content = ''
    final = None
    started = timeit.default_timer()
    say(f'INFERENCE START {MODEL}; one image / one request; streaming actual response:')
    try:
        with requests.post(URL + '/api/chat', json=body, stream=True, timeout=(10, 240)) as response:
            response.raise_for_status()
            with (OUT / 'model.stream.jsonl').open('w', encoding='utf-8') as stream:
                with tqdm(desc='Gemma response chunks', unit='chunk', file=sys.stdout) as bar:
                    for line in response.iter_lines():
                        if not line:
                            continue
                        part = json.loads(line)
                        stream.write(json.dumps(part, ensure_ascii=False) + '\n')
                        stream.flush()
                        if part.get('error'):
                            raise RuntimeError(part['error'])
                        delta = part.get('message', {}).get('content', '')
                        content += delta
                        if delta:
                            print(delta, end='', flush=True)
                        bar.update(1)
                        if part.get('done'):
                            final = part
        elapsed = timeit.default_timer() - started
        (OUT / 'model.content.txt').write_text(content, encoding='utf-8')
        if final is None or final.get('done_reason') != 'stop':
            raise ValueError('Model did not finish normally; inspect saved stream.')
        save('model.prediction.json', json.loads(content))
        save('model.final.json', final)
        timing = {k: final.get(k) for k in ['load_duration', 'prompt_eval_duration',
                   'eval_duration', 'eval_count', 'total_duration', 'done_reason']}
        timing['wall_s'] = elapsed
        save('timing.json', timing)
        say(f'\nINFERENCE DONE wall={elapsed:.3f}s; load={final.get("load_duration",0)/1e9:.3f}s')
    finally:
        unloaded = requests.post(URL + '/api/generate', json={'model': MODEL, 'keep_alive': 0}, timeout=45)
        unloaded.raise_for_status()
        save('resident_after.json', requests.get(URL + '/api/ps', timeout=15).json())
        say('MODEL UNLOADED; resident model list saved.')


def finite_points(value, columns):
    array = np.asarray(value, dtype=float)
    if array.ndim != 2 or array.shape[1] != columns or not np.isfinite(array).all():
        raise ValueError('Invalid coordinate shape / non-finite coordinate.')
    return array


def transform(points, matrix):
    return cv2.perspectiveTransform(np.asarray(points, np.float32).reshape(1, -1, 2), matrix)[0].astype(float)


def iou(a, b):
    intersection = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    return intersection / ((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection)


def dense(points, spacing=1.0):
    # Uniform arc-length sampling avoids overweighting vertices / short segments.
    points = np.asarray(points, float)
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    samples = np.linspace(0, distance[-1], max(2, int(math.ceil(distance[-1]/spacing))+1))
    return np.column_stack([np.interp(samples, distance, points[:,i]) for i in range(2)])


def route_disagreement(model_points, cv_points, spacing=1.0):
    a, b = dense(model_points, spacing), dense(cv_points, spacing)
    def nearest(x, y):
        return np.concatenate([np.linalg.norm(p[:, None] - y[None], axis=2).min(axis=1)
                               for p in np.array_split(x, max(1, len(x)//80))])
    distances = np.r_[nearest(a, b), nearest(b, a)]
    return {'mean_px': float(distances.mean()), 'p95_px': float(np.percentile(distances, 95)),
            'max_px': float(distances.max()), 'reference': 'CV-extracted centerline, not manually labeled truth'}


def line_intersects_box(points, bbox):
    x0,y0,x1,y1 = map(int,bbox)
    return any(cv2.clipLine((x0,y0,x1-x0+1,y1-y0+1),tuple(np.rint(a).astype(int)),tuple(np.rint(b).astype(int)))[0]
               for a,b in zip(points,points[1:]))


def analyze():
    started = timeit.default_timer()
    pred, cv_result, prep, ref = [load(n) for n in ['model.prediction.json', 'cv_extraction.raw.json', 'preparation.json', 'manual_reference.json']]
    size = np.asarray(pred['world_size_m'], float)
    if size.shape != (2,) or not np.isfinite(size).all() or np.any(size <= 0):
        raise ValueError('Missing / invalid model-read dimensions; no fallback scale.')
    w, h = prep['image_size_px']
    image_scale = np.array([w-1, h-1]) / 1000
    matrix = np.asarray(cv_result['homography'], np.float32)
    world_scale = size / [999, 749]
    objects = []
    counts = {}
    metrics = []
    for obj in pred['objects']:
        bbox = np.asarray(obj['bbox'], float)
        if bbox.shape != (4,) or not np.isfinite(bbox).all() or np.any(bbox < 0) or np.any(bbox > 1000) or not (bbox[0] < bbox[2] and bbox[1] < bbox[3]):
            raise ValueError(f'Invalid model bbox: {obj}')
        if obj['type'] not in KINDS or obj['material_key'] not in MATERIALS:
            raise ValueError(f'Unknown semantic kind/material (no asset path accepted): {obj}')
        bbox_image = bbox * np.tile(image_scale, 2)
        x0, y0, x1, y1 = bbox_image
        quad = transform([[x0,y0],[x1,y0],[x1,y1],[x0,y1]], matrix)
        map_bbox = np.r_[quad.min(axis=0), quad.max(axis=0)]
        world_bbox = map_bbox * np.tile(world_scale, 2)
        kind = obj['type']; counts[kind] = counts.get(kind, 0) + 1
        result = {**obj, 'id': f'{kind}_{counts[kind]}',
                  'bbox_image_px': bbox_image.round(3).tolist(),
                  'bbox_map_px': map_bbox.round(3).tolist(),
                  'bbox_world_xy_m': world_bbox.round(4).tolist(),
                  'center_world_xy_m': ((world_bbox[:2]+world_bbox[2:])/2).round(4).tolist(),
                  'size_world_xy_m': (world_bbox[2:]-world_bbox[:2]).round(4).tolist(),
                  'geometry_source': 'model_bbox', 'height_m': None,
                  'asset_path': None}
        objects.append(result)
        candidates = [r for r in ref['objects'] if r['type'] == kind]
        metrics.append({'type': kind, 'iou_manual_reference': max((iou(bbox_image, r['bbox_image_px']) for r in candidates), default=0)})
    model_norm = finite_points(pred['route']['points'], 2)
    if len(model_norm) < 2 or np.any(model_norm < 0) or np.any(model_norm > 1000):
        raise ValueError('Invalid model route.')
    model_image = model_norm * image_scale
    model_map = transform(model_image, matrix)
    model_world = model_map * world_scale
    cv_map = finite_points(cv_result['points_px'], 2)
    cv_world = cv_map * world_scale
    length = float(np.linalg.norm(np.diff(cv_world, axis=0), axis=1).sum())
    combined = {
        'schema_version': 'combined-2d-probe/1',
        'source_image': {'file': 'input.png', 'sha256': prep['input_sha256'], 'size_px': [w, h],
                         'synthetic_image': True, 'real_phone_photo': False},
        'original_prompt': PROMPT,
        'description': pred.get('description'),
        'coordinate_system': {'origin': 'map_top_left', 'x_axis': 'right', 'y_axis': 'down',
                              'map_size_px': [1000, 750], 'map_coordinate_extents': [999, 749],
                              'model_raw_coordinates': 'entire_image_both_axes_normalized_0_1000',
                              'map_corners_image_px': prep['corners_px'], 'map_corners_source': prep['corner_source'],
                              'homography': matrix.tolist()},
        'world_size_m': size.tolist(), 'dimension_text': pred.get('dimension_text'),
        'scale_source': 'model_read_written_note',
        'objects': objects,
        'route': {'points_map_px': cv_map.tolist(), 'points_world_xy_m': cv_world.round(4).tolist(),
                  'length_m': round(length, 4), 'geometry_source': cv_result['method'], 'llm_used_for_geometry': False,
                  'description_from_model': pred['route'].get('description'),
                  'direction': 'left_endpoint_to_right_endpoint; user_reversible'},
        'model_route': {'points_image_normalized': model_norm.tolist(),
                        'points_map_px': model_map.round(3).tolist(), 'points_world_xy_m': model_world.round(4).tolist(),
                        'geometry_source': MODEL},
        'model_claims': {'bridge_spans_river': pred.get('bridge_spans_river'),
                         'physically_verified_in_this_run': False},
        'ready_for_unreal': False,
        'preprocessing': {'automatic_map_frame_succeeded': prep['corner_source']=='automatic_dark_frame',
                          'map_corners_manually_marked': prep['corner_source']!='automatic_dark_frame',
                          'legacy_red_filter_succeeded': not cv_result.get('filter_changed_for_this_input', False),
                          'experimental_red_filter_used': cv_result.get('filter_changed_for_this_input', False),
                          'model_boxes_manually_corrected': False, 'route_points_manually_corrected': False},
        'limitations': ['2D boxes are not full terrain/river polygons or 3D meshes.',
                       'No Unreal or RL run in this combined extraction experiment.',
                       'Object boxes are model predictions, not CV-corrected.',
                       'Semantic material labels require catalog mapping; no generated asset paths.',
                       'IDs are single-image type counters, not revision identity matching.']}
    save('combined.json', combined)
    disagreement = route_disagreement(model_map, cv_map)
    world_disagreement = route_disagreement(model_world, cv_world, spacing=.025)
    bridge_reference = next(r['bbox_image_px'] for r in ref['objects'] if r['type']=='bridge')
    cv_image = transform(cv_map, np.linalg.inv(matrix))
    bridge_checks = {'reference': 'approximate manually marked visible bridge bbox in original image',
                     'model_route_intersects_reference_bridge_box': line_intersects_box(model_image, bridge_reference),
                     'cv_route_intersects_reference_bridge_box': line_intersects_box(cv_image, bridge_reference),
                     'physical_passability_proven': False}
    summary = {'model': MODEL, 'input_images': 1, 'model_calls': 1,
               'found_types': sorted(counts), 'expected_types': sorted(KINDS),
               'all_five_types_found': set(counts) == KINDS,
               'dimensions_read_correctly': size.tolist() == ref['expected_world_size_m'],
               'world_size_m': size.tolist(), 'objects': metrics,
               'mean_iou_manual_reference': float(np.mean([m['iou_manual_reference'] for m in metrics])),
               'reference_boxes_are_approximate': True,
               'model_route_vertices': len(model_map), 'cv_route_vertices': len(cv_map),
               'cv_route_length_m': length, 'model_vs_cv_route_map_pixels': disagreement,
               'model_vs_cv_route_world_m': {k.replace('_px', '_m'): v for k,v in world_disagreement.items()},
               'distance_sampling': {'uniform_arc_length':True,'map_spacing_px':1.0,'world_spacing_m':.025},
               'bridge_route_2d_checks': bridge_checks,
               'preprocessing': combined['preprocessing'],
               'timing': load('timing.json'), 'cv_elapsed_s': cv_result['elapsed_s'],
               'image_generation_s': load('image_generation.json')['elapsed_s'],
               'analysis_s': timeit.default_timer()-started,
               'resident_models_after': load('resident_after.json').get('models', [])}
    save('summary.json', summary)
    render(combined, ref, summary)
    report(combined, summary)
    say('\nCOMBINED RESULT ' + json.dumps(summary, ensure_ascii=False, indent=2))
    say(f'REPORT {HERE / "RESULTS.html"}')


def render(combined, ref, summary):
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20)
    image = Image.open(OUT/'input.png').convert('RGB')
    draw = ImageDraw.Draw(image)
    for obj in combined['objects']:
        b = obj['bbox_image_px']
        draw.rectangle(b, outline='#dc20a2', width=4)
        draw.text((b[0], max(0, b[1]-23)), obj['id'], fill='#9b0066', font=font, stroke_width=1, stroke_fill='white')
    model = np.array(combined['model_route']['points_image_normalized']) * ((np.array(image.size)-1)/1000)
    draw.line([tuple(p) for p in model], fill='#274bd6', width=4)
    for i, p in enumerate(model):
        draw.ellipse((p[0]-4,p[1]-4,p[0]+4,p[1]+4), fill='#274bd6')
    image.save(OUT/'model_overlay.png')
    compare = image.copy(); d = ImageDraw.Draw(compare)
    for obj in ref['objects']:
        d.rectangle(obj['bbox_image_px'], outline='#159348', width=3)
    compare.save(OUT/'reference_comparison.png')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    size = combined['world_size_m']
    fig, ax = plt.subplots(figsize=(12, 7.6))
    ax.set_facecolor('#f8f5ec')
    palette = {'forest': '#77b45d', 'river': '#67b9e7', 'bridge': '#caa46a', 'house': '#efd372', 'road': '#bc906b'}
    for obj in combined['objects']:
        x0,y0,x1,y1 = obj['bbox_world_xy_m']
        ax.add_patch(Rectangle((x0,y0), x1-x0, y1-y0, facecolor=palette[obj['type']], alpha=.5, edgecolor='#b41d88', linewidth=1.8))
        ax.text(x0, y0-.35, obj['id'], fontsize=10, color='#7b1f60')
    for key, color, label, style in [('model_route','#264bdd','Gemma route','--'),('route','#ef2341','CV red-line centerline','-')]:
        p = np.array(combined[key]['points_world_xy_m'])
        ax.plot(p[:,0], p[:,1], style, color=color, linewidth=2.2, label=label)
    route = np.array(combined['route']['points_world_xy_m'])
    for letter, p in zip(['A','B'], route[[0,-1]]):
        ax.scatter(*p, s=50, color='#263a38', zorder=8); ax.annotate(letter, p, xytext=(6,-12), textcoords='offset points')
    ax.set_xlim(0,size[0]); ax.set_ylim(size[1],0); ax.set_aspect('equal')
    ax.set_xlabel('X (m)'); ax.set_ylabel('Y (m), down from map top'); ax.grid(alpha=.22)
    ax.set_title(f'ONE image -> model boxes + route | {size[0]:g} x {size[1]:g} m | 2D extraction only')
    ax.legend(loc='upper center', bbox_to_anchor=(.5,-.09), ncol=2)
    fig.tight_layout(); fig.savefig(OUT/'world_coordinates.png', dpi=160); plt.close(fig)


def report(combined, summary):
    def embed(name):
        return '<img src="data:image/png;base64,' + base64.b64encode((OUT/name).read_bytes()).decode() + '">'
    def pre(value):
        return '<pre>' + html.escape(value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)) + '</pre>'
    timing = summary['timing']
    rows = ''
    for obj, metric in zip(combined['objects'], summary['objects']):
        rows += '<tr>' + ''.join('<td>'+html.escape(str(v))+'</td>' for v in [
            obj['id'], obj['bbox'], [round(x,2) for x in obj['center_world_xy_m']],
            [round(x,2) for x in obj['size_world_xy_m']], obj['color_hex'], obj['material_key'],
            round(metric['iou_manual_reference'],3)]) + '</tr>'
    body = '''<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Tek çizim: nesneler + kırmızı rota — birleşik test</title>
    <style>body{font:16px/1.6 system-ui,sans-serif;margin:0;background:#f4f2ec;color:#243a3a}main{max-width:1240px;margin:auto;padding:28px}h1{font-size:32px;line-height:1.2}h2{margin-top:38px}img{width:100%;height:auto;border-radius:10px;border:1px solid #d4d8d0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}.card{background:white;padding:18px;border:1px solid #d8ddd7;border-radius:12px}.stats{display:flex;gap:14px;flex-wrap:wrap}.stats div{padding:15px 22px;background:#fff;border-radius:12px}.stats strong{font-size:25px;display:block}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #cbd4cd;padding:9px;text-align:left}pre{background:#152b2b;color:#e5f0e8;padding:18px;overflow:auto;max-height:650px;font:13px/1.5 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}a{color:#166a63}.tablewrap{overflow:auto}.note{padding:14px;border-left:5px solid #cd9a42;background:#fff8e8}@media(max-width:800px){.grid{grid-template-columns:1fr}main{padding:14px}h1{font-size:26px}}</style><main>
    <p>13 Kasım 2026 · Yerel Ollama / Gemma 12B · Tek görsel, tek model çağrısı</p>
    <h1>Aynı çizimden dünya nesneleri ve kırmızı rota</h1>
    <p>Görseldeki nesneler, yazılı dünya ölçüsü ve kırmızı rota Gemma'dan <b>tek JSON yanıtında</b> istendi. Nesne kutuları değiştirilmedi. Daha hassas rota için mevcut kırmızı çizgi çıkarıcısı ayrıca çalıştırıldı; iki kaynak ayrı tutulup aynı koordinat düzleminde birleştirildi.</p>
    <p class="note">Bu çalışma 2D koordinat çıkarma deneyidir. Bu turda Unreal sahnesi üretilmedi ve RL çalıştırılmadı. Girdi imagegen ile üretildi; gerçek telefon fotoğrafı veya insan eliyle çizilmiş kağıt değildir.</p>'''
    body += '<div class="stats">' + ''.join('<div><strong>'+str(v)+'</strong>'+k+'</div>' for k,v in [
        ('Bulunan nesne türü',str(len(summary['found_types']))+'/5'),
        ('Görselden okunan dünya',f'{combined["world_size_m"][0]:g} × {combined["world_size_m"][1]:g} m'),
        ('CV rota uzunluğu',f'{summary["cv_route_length_m"]:.2f} m'),
        ('Model çağrısı / yükleme dahil',f'{timing["wall_s"]:.2f} s')]) + '</div>'
    body += '<h2>Sonuç: birlikte çıkarabiliyor, hassas konumlandırma henüz yeterli değil</h2><p>Gemma beş nesne türünü adlandırdı ve yazılı ölçüyü doğru okudu. Ancak yolun kutusu gerçek yolla çok az örtüşüyor (IoU '+f'{next(m["iou_manual_reference"] for m in summary["objects"] if m["type"]=="road"):.3f}'+'). Modelin mavi rotası çizimdeki kırmızı rotadan aşağı kayıyor; elle işaretlenen görünür köprü kutusuna değmiyor. CV rotası aynı kutudan geçiyor. Bu bir 2D kesişim kontrolüdür, fiziksel geçiş kanıtı değildir.</p><p>Akış tamamen otomatik tamamlanmadı: harita köşeleri elle işaretlendi ve bu görsel için kırmızı filtre daraltıldı. Nesne kutuları ve rota noktaları elle düzeltilmedi. Tek görselde hem dünya hem rota çıkarma gösterildi; kusursuz geometri veya genel telefon fotoğrafı başarısı gösterilmedi.</p>'
    body += '<h2>1. Modele verilen gerçek girdi</h2><p>Model bu PNG dosyasını gördü. Elle işaretlediğimiz referans kutular, beklenen koordinatlar ve CV rota noktaları modele verilmedi.</p>' + embed('input.png')
    body += '<h2>2. Model ne çıkardı?</h2><div class="grid"><div><h3>Ham model kutuları ve rotası</h3><p>Pembe: model kutuları. Mavi: modelin döndürdüğü rota. Alttaki kırmızı çizgi orijinal çizimdir.</p>'+embed('model_overlay.png')+'</div><div><h3>Bağımsız görsel karşılaştırma</h3><p>Yeşil: çıkarımdan önce elle işaretlenen yaklaşık referans kutular. Pembe: aynı model kutuları. Referanslar kesin segmentasyon değildir.</p>'+embed('reference_comparison.png')+'</div></div>'
    body += '<h2>3. Metre düzleminde birleşik sonuç</h2><p>Üst sol (0,0); X sağa, Y aşağı. Nehir siyah çerçeveyi kestiği için mevcut otomatik çerçeve bulucu bu girdide başarısız oldu. Dört harita köşesi orijinal görselden elle işaretlendi ve JSON’a kaynak bilgisiyle kaydedildi. Bu köşelerle harita 1000 × 750 piksele hizalandı. Model yine köşeler işaretlenmemiş orijinal resmi gördü. Bu ara görüntünün koordinat sınırları X=0…999, Y=0…749. Metreye dönüşüm: <b>x / 999 × genişlik, y / 749 × derinlik</b>. Ölçü modelin resimde okuduğu nottan alındı; rota çıkarıcının eski 100 × 75 m varsayılanı kullanılmadı.</p>'+embed('world_coordinates.png')
    body += '<h2>4. Nesnelerin ölçüleri ve kutuları</h2><p>İlk kutu sütunu modelin değiştirilmemiş, tüm resme göre 0…1000 koordinatlarıdır. Diğer konum ve boyutlar bu kutulardan hesaplanır. Nehir/yol için bunlar dış sınırlardır; şeklin kendisi veya geçerli 3D geometri değildir.</p><div class="tablewrap"><table><tr><th>Nesne</th><th>Ham bbox</th><th>Merkez X,Y (m)</th><th>Boyut X,Y (m)</th><th>Renk</th><th>Malzeme etiketi</th><th>Yaklaşık referansa IoU</th></tr>'+rows+'</table></div>'
    body += '<p>IoU, kutuların kesişiminin birleşimine oranıdır; 1 tam örtüşme demektir. Ortalama: <b>'+f'{summary["mean_iou_manual_reference"]:.3f}'+'</b>. Bu tek sentetik örnek bir genel başarı oranı değildir.</p>'
    body += '<h2>5. Kırmızı rota: model ve CV</h2><p>Mevcut uygulamanın geniş kırmızı filtresi kahverengi nesnelerden de parçalar seçip bu resmi reddetti. Bu deneyde dar bir parlak kırmızı filtresi kullanıldı: HSV H=0…5 veya 170…179, S≥170, V≥120. Mevcut iskelet/sıralama kodu kullanıldı; rota noktaları elle verilmedi veya düzeltilmedi. Bu filtre bu görsel incelendikten sonra seçildi; bağımsız test başarısı olarak sunulmaz. Uygulamanın kodu değiştirilmedi.</p><p>Gemma '+str(summary['model_route_vertices'])+' nokta; görüntü işleme '+str(summary['cv_route_vertices'])+' nokta döndürdü. İki rotanın ortalama çift yönlü en yakın çizgi uzaklığı <b>'+f'{summary["model_vs_cv_route_map_pixels"]["mean_px"]:.2f} piksel / {summary["model_vs_cv_route_world_m"]["mean_m"]:.3f} m'+'</b>. CV bir karşılaştırma referansıdır; elle etiketlenmiş kesin doğru kabul edilmez. Birleşik JSON’un <code>route</code> alanı CV, <code>model_route</code> alanı Gemma sonucudur.</p>'
    body += '<div class="grid"><div><h3>Kırmızı piksel maskesi</h3>'+embed('mask.png')+'</div><div><h3>CV rota çıkarımı</h3>'+embed('overlay.png')+'</div></div>'
    body += '<h2>6. Dönen ham model JSON’u</h2><p>Aşağıdaki cevap doğrudan yerel modelden geldi; uygulamanın birleştirdiği JSON ile karıştırılmamalıdır.</p>'+pre(load('model.prediction.json'))
    body += '<h2>7. Birleşik JSON</h2><p>Nesneler + rota + ölçü + açıklamalar + renk/malzeme etiketleri + özgün analiz promptu + kaynak bilgisi aynı dosyada. Gerçek Unreal materyalini uygulamanın asset eşleme sistemi seçer; modelden dosya yolu alınmaz.</p>'+pre(combined)
    body += '<h2>8. Süreler, doğrulama ve kaynaklar</h2>'+pre(summary)
    body += '<p>Süreler bu tek çalıştırmanın ölçümleridir. Görsel üretimi '+f'{summary["image_generation_s"]:.3f}'+' s; model yükleme '+f'{timing.get("load_duration",0)/1e9:.3f}'+' s; görüntü işleme '+f'{summary["cv_elapsed_s"]:.3f}'+' s. Rapor yazma ve insan inceleme süreleri bu sayıların toplamına dahil değildir.</p>'
    body += '<p>Modelin <code>bridge_spans_river</code> ifadesi ham iddia olarak saklandı; bu turda fiziksel geçiş doğrulanmadı. Fotoğraftan yükseklik çıkarılmadı. Malzeme etiketleri semantiktir; Unreal asset seçimi yapılmadı.</p>'
    body += '<details><summary>Görseli üretmekte kullanılan tam prompt</summary>'+pre(load('image_generation.json')['prompt'])+'</details>'
    body += '<details><summary>Modele gönderilen tam analiz promptu</summary>'+pre(PROMPT)+'</details>'
    body += '<p><a href="artifacts/input.png">Girdi PNG</a> · <a href="artifacts/model.prediction.json">Ham model JSON</a> · <a href="artifacts/combined.json">Birleşik JSON</a> · <a href="artifacts/summary.json">Ölçümler</a> · <a href="artifacts/terminal.log">Terminal kaydı</a></p></main></html>'
    (HERE/'RESULTS.html').write_text(body, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--analyze-only', action='store_true')
    args = parser.parse_args()
    start = timeit.default_timer()
    stages = [('prepare',prepare),('infer',infer),('analyze+report',analyze)] if not args.analyze_only else [('analyze+report',analyze)]
    for name, fn in tqdm(stages, desc='Combined probe stages', file=sys.stdout):
        say(f'\nSTAGE {name} | elapsed={timeit.default_timer()-start:.2f}s')
        fn()
    say(f'TOTAL PIPELINE {timeit.default_timer()-start:.3f}s (image generation measured separately)')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
