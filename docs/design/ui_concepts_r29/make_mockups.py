"""R-29 UI concept mockups: three Frankenstein lab concepts x three screens, rendered at 1600x1000.

Every number on the mockups is read here from a recorded artifact in the repo (file + JSON pointer, listed in
facts_used.json). Images are recorded artifacts referenced by relative path. Nothing is invented.

Run:  python docs/design/ui_concepts_r29/make_mockups.py          (writes the HTML and renders the PNGs)
      python docs/design/ui_concepts_r29/make_mockups.py --no-render
"""
import datetime
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REL = "../../../"  # from docs/design/ui_concepts_r29/ to the repo root

FACTS = {}


def _load(rel):
    p = ROOT / rel
    if p.suffix == ".jsonl":
        return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    return json.loads(p.read_text(encoding="utf-8"))


def fact(name, rel, pointer):
    v = _load(rel)
    for part in pointer.strip("/").split("/"):
        v = v[int(part)] if isinstance(v, list) else v[part]
    FACTS[name] = dict(value=v, file=rel, pointer=pointer)
    return v


def kn(label):
    m = re.match(r"(\d+)/(\d+) runs, seed (\d+)", label)
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


PT = "experiments/playtest_report_v2/artifacts/"
J2 = PT + "drawing_rev_b_r2/db7f9b5deb644d6290c5066ee3e1e69c/"
W2 = PT + "drawing_rev_b_r2_walk/5a1a7d38b3a943368f21271237dc64e9/"
J3 = PT + "drawing_rev_b_r3/bc13ea0addc646198101b477b041df22/"
LOOP = "experiments/report_drawing_2/artifacts/revision_b/loop.json"
V2 = "experiments/rl_video_character/artifacts/revb_r2_wide_river/"
V3 = "experiments/rl_video_character/artifacts/revb_r3_bridge_fixed/"


def collect():
    d = {}
    d["walk_ppo"] = kn(fact("r2 walking ppo (learned) success", W2 + "status.json", "/aggregate/0/label"))
    d["walk_ref"] = kn(fact("r2 walking reactive (hand-written reference, not RL) success", W2 + "status.json", "/aggregate/1/label"))
    d["walk_last"] = fact("r2 walking ppo first fall: last floor", W2 + "result.json", "/summary/0/fall_points/0/last_floor")
    d["walk_into"] = fact("r2 walking ppo first fall: fell into", W2 + "result.json", "/summary/0/fall_points/0/fell_into")
    d["jump_ppo"] = kn(fact("r2 ppo_jump (learned) success", J2 + "result.json", "/summary/0/label"))
    d["jump_ref"] = kn(fact("r2 reactive_jump (hand-written reference, not RL) success", J2 + "result.json", "/summary/1/label"))
    d["jump_last"] = fact("r2 ppo_jump first fall: last floor", J2 + "result.json", "/summary/0/fall_points/0/last_floor")
    d["jitter"] = fact("r2 start jitter radius m", J2 + "result.json", "/metadata/jitter_radius_m")
    d["river_before"] = fact("river_1 width before revision m", LOOP, "/3/result/updated/0/changes/size_m/before/0")
    d["river_after"] = fact("river_1 width after revision m", LOOP, "/3/result/updated/0/changes/size_m/after/0")
    d["r2_west"] = fact("r2 bridge west end over land m", LOOP, "/3/result/bridge_checks_after/0/west_end_over_land_m")
    d["r2_east"] = fact("r2 bridge east end over land m", LOOP, "/3/result/bridge_checks_after/0/east_end_over_land_m")
    d["bridge_before"] = fact("bridge_1 length before fix m", LOOP, "/5/result/updated/0/changes/size_m/before/0")
    d["bridge_after"] = fact("bridge_1 length after fix m", LOOP, "/5/result/updated/0/changes/size_m/after/0")
    d["r3_west"] = fact("r3 bridge west end over land m", LOOP, "/5/result/bridge_checks_after/0/west_end_over_land_m")
    d["r3_east"] = fact("r3 bridge east end over land m", LOOP, "/5/result/bridge_checks_after/0/east_end_over_land_m")
    d["r3_walk_ppo"] = fact("r3 single walking run ppo result", LOOP, "/6/result/0/result")
    d["r3_walk_ref"] = fact("r3 single walking run reactive result", LOOP, "/6/result/1/result")
    d["r3_floors"] = fact("r3 single walking run ppo floors", LOOP, "/6/result/0/floor_sequence")
    d["r3_jump_ppo"] = kn(fact("r3 ppo_jump (learned) success", J3 + "result.json", "/summary/0/label"))
    d["r3_jump_ref"] = kn(fact("r3 reactive_jump (hand-written reference, not RL) success", J3 + "result.json", "/summary/1/label"))
    d["v2_result"] = fact("video r2 result", V2 + "record.json", "/result")
    d["v2_sim"] = fact("video r2 simulated s", V2 + "record.json", "/simulation_s")
    d["v3_result"] = fact("video r3 result", V3 + "record.json", "/result")
    d["v3_sim"] = fact("video r3 simulated s", V3 + "record.json", "/simulation_s")
    d["synthetic"] = fact("drawing 2 synthetic", "experiments/report_drawing_2/artifacts/scene.json", "/source_image/synthetic_image")
    d["size_note"] = fact("size note read by Gemma", "experiments/report_drawing_2/artifacts/gemma.parsed.json", "/dimension_text")
    d["material"] = fact("house_1 material kept after the revision", LOOP, "/7/result")
    for k, f in (("t_j2", J2), ("t_w2", W2), ("t_j3", J3)):
        t = fact(k + " created_at (epoch s)", f + "status.json", "/created_at")
        d[k] = datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    d["job_j2"], d["job_w2"], d["job_j3"] = J2.split("/")[-2][:8], W2.split("/")[-2][:8], J3.split("/")[-2][:8]
    assert d["synthetic"] is True
    return d


D = collect()
IMG = dict(
    drawing=REL + "experiments/report_drawing_2/artifacts/drawing.png",
    ex_v3a=REL + "experiments/drawing_v3/artifacts/drawing_v3_a.png",
    ex_1=REL + "experiments/combined_scene_route/artifacts/rectified.png",
    r2_frame=REL + V2 + "frames/frame_00068.png",
    r3_frame=REL + V3 + "frames/frame_00068.png",
    r2_map=REL + J2 + "result.png",
    r3_map=REL + J3 + "result.png",
)


def m(x):
    return f"{x:.1f} m"


# ---------------------------------------------------------------- shared plain-language text (EN, the Studio default)
FALL_H = "The tester fell into the river."
FALL_N = f"{D['walk_ppo'][0]} of {D['walk_ppo'][1]} walking runs crossed."
WHY = (f"The river is now {m(D['river_after'])} wide (it was {m(D['river_before'])}). "
       f"The {m(D['bridge_before'])} bridge no longer reaches either bank.")
JUMPS = (f"With jumps: {D['jump_ppo'][0]} of {D['jump_ppo'][1]} (learned tester) and {D['jump_ref'][0]} of {D['jump_ref'][1]} "
         f"(hand-written reference, not RL). The others fell off the bridge into the river.")
ALIVE_N = f"{D['r3_jump_ppo'][0]} of {D['r3_jump_ppo'][1]} runs crossed, for both testers."
ALIVE_SUB = (f"With jumps, before the fix: {D['jump_ppo'][0]} and {D['jump_ref'][0]} of {D['jump_ppo'][1]}. "
             f"Walking, one run each: both crossed (before: {D['walk_ppo'][0]} of {D['walk_ppo'][1]}).")
FIX_LINE = f"Bridge {m(D['bridge_before'])} \u2192 {m(D['bridge_after'])}. Now both ends rest on land."
FIX_HONEST = ("This recorded fix was applied by the scripted loop (revision_loop.py) through the same world-store "
              "functions that Kiro's MCP tools call.")
DETAILS_FALL = (f"Lab notes: run IDs (jobs {D['job_w2']}, {D['job_j2']}), seed {D['walk_ppo'][2]}, "
                f"{D['jitter']} m start jitter, fall points, files")
DETAILS_FIX = f"Lab notes: run ID (job {D['job_j3']}), seed {D['r3_jump_ppo'][2]}, patch, files"
V2_CAP = f"Replay: learned PPO tester walking on your revised world (version 2). Result: {D['v2_result']} after {D['v2_sim']} s."
V3_CAP = (f"Replay: learned PPO tester walking on version 3: land \u2192 bridge \u2192 other bank, "
          f"{D['v3_result']} in {D['v3_sim']:.1f} s (simulated).")
SYNTH = "Code-drawn example, not a hand drawing"
FOOT = "R-29 concept mockup \u00b7 values read from recorded artifacts (facts_used.json)"


# ---------------------------------------------------------------- SVG pieces
def bolt(color="#FFD23F", w=40, at=None):
    extra = f'style="left:{at[0]}px;top:{at[1]}px"' if at else ""
    return (f'<svg class="bolt" {extra} width="{w}" height="{int(w*1.9)}" viewBox="0 0 40 76"><path d="M26 0 L4 42 H18 L10 76 '
            f'L38 28 H23 L32 0 Z" fill="{color}" stroke="#5a4500" stroke-width="2" stroke-linejoin="round"/></svg>')


def head(w=56, skin="#7DBA5A", mood="calm"):
    eyes = {
        "asleep": '<path d="M62 136 Q75 146 88 136 M112 136 Q125 146 138 136" stroke="#23301F" stroke-width="5" fill="none" stroke-linecap="round"/>',
    }.get(mood, '<circle cx="75" cy="135" r="15" fill="#fff" stroke="#23301F" stroke-width="4"/><circle cx="78" cy="138" r="7" fill="#23301F"/>'
               '<circle cx="125" cy="135" r="15" fill="#fff" stroke="#23301F" stroke-width="4"/><circle cx="122" cy="138" r="7" fill="#23301F"/>')
    mouth = {"happy": '<path d="M70 178 Q100 206 130 178" stroke="#23301F" stroke-width="5" fill="#fff" stroke-linejoin="round"/>',
             "worried": '<path d="M74 192 Q100 176 126 192" stroke="#23301F" stroke-width="5" fill="none" stroke-linecap="round"/>'}.get(
        mood, '<path d="M74 184 L90 188 L110 184 L126 188" stroke="#23301F" stroke-width="5" fill="none" stroke-linecap="round"/>')
    return (f'<svg class="head" width="{w}" height="{int(w*1.12)}" viewBox="0 0 200 224">'
            '<rect x="8" y="150" width="28" height="18" rx="4" fill="#A7B1BC" stroke="#2B2B2B" stroke-width="4"/>'
            '<rect x="164" y="150" width="28" height="18" rx="4" fill="#A7B1BC" stroke="#2B2B2B" stroke-width="4"/>'
            f'<path d="M32 58 H168 V182 Q168 216 134 216 H66 Q32 216 32 182 Z" fill="{skin}" stroke="#23301F" stroke-width="5"/>'
            '<path d="M26 18 H174 V66 L160 82 L148 66 L134 84 L120 66 L106 84 L92 66 L78 84 L64 66 L50 84 L38 66 L26 74 Z" fill="#2F3A2C" stroke="#1E261C" stroke-width="5" stroke-linejoin="round"/>'
            '<path d="M62 104 H138 M70 96 V112 M86 96 V112 M102 96 V112 M118 96 V112 M134 96 V112" stroke="#23301F" stroke-width="4"/>'
            '<path d="M56 118 L92 113 M108 113 L144 118" stroke="#23301F" stroke-width="6" stroke-linecap="round"/>'
            f'{eyes}{mouth}'
            '<path d="M150 150 L136 174 M138 156 L150 162 M134 166 L146 172" stroke="#23301F" stroke-width="3"/>'
            '</svg>')


def bridge_svg(river, west_land, east_land, ok, w=420, h=128, span=30.0, water="#5DA9E9", bank="#9CCB6A", wood="#C98B4F",
               ink="#24322A", font="inherit"):
    """Top-down sketch along the bridge axis, lengths to scale: river from 0 to `river` m, west end at -west_land m."""
    k = (w - 20) / span
    x0 = 10 + (span - river) / 2 * k
    bx0 = x0 + (-west_land) * k
    bx1 = x0 + (river + east_land) * k
    rx1 = x0 + river * k
    y = h / 2 - 4
    marks = ""
    if not ok:
        for bx in (bx0, bx1):
            marks += (f'<g stroke="#D64541" stroke-width="5" stroke-linecap="round"><path d="M{bx-9} {y-9} L{bx+9} {y+9}"/>'
                      f'<path d="M{bx+9} {y-9} L{bx-9} {y+9}"/></g>')
    else:
        for bx in (bx0, bx1):
            marks += f'<circle cx="{bx}" cy="{y}" r="7" fill="#2E8B3E" stroke="#fff" stroke-width="2"/>'
    length = (river + east_land + west_land)
    return (f'<svg class="bridge-svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="font-family:{font}">'
            f'<rect x="0" y="14" width="{w}" height="{h-44}" rx="10" fill="{bank}"/>'
            f'<rect x="{x0}" y="14" width="{rx1-x0}" height="{h-44}" fill="{water}"/>'
            f'<rect x="{bx0}" y="{y-11}" width="{bx1-bx0}" height="22" rx="3" fill="{wood}" stroke="#6B4423" stroke-width="3"/>'
            f'{marks}'
            f'<text x="{(bx0+bx1)/2}" y="10" text-anchor="middle" font-size="13" font-weight="700" fill="{ink}">bridge {length:.1f} m</text>'
            f'<text x="{(x0+rx1)/2}" y="{h-12}" text-anchor="middle" font-size="13" font-weight="700" fill="{ink}">river {river:.1f} m</text>'
            + (f'<text x="{w-4}" y="{h-12}" text-anchor="end" font-size="10" fill="{ink}" opacity=".7">lengths to scale, tilt not shown</text>'
               if w >= 390 else "")
            + '</svg>')


def bridge_r2(**kw):
    return bridge_svg(D["river_after"], D["r2_west"], D["r2_east"], False, **kw)


def bridge_r3(**kw):
    return bridge_svg(D["river_after"], D["r3_west"], D["r3_east"], True, **kw)


ICONS = {
    "eye": '<ellipse cx="0" cy="0" rx="20" ry="12" fill="#fff" stroke="#23301F" stroke-width="3"/><circle r="7" fill="#3A7BD5"/><circle r="3" fill="#111"/>',
    "brain": '<path d="M-18 4 C-25 -10 -10 -22 0 -15 C10 -22 25 -10 18 4 C22 15 7 20 0 13 C-7 20 -22 15 -18 4 Z" fill="#F2A7C3" stroke="#8A3B5C" stroke-width="3"/>'
             '<path d="M0 -14 V12 M-10 -6 Q-4 0 -10 6 M10 -6 Q4 0 10 6" stroke="#8A3B5C" stroke-width="2.5" fill="none"/>',
    "heart": '<path d="M0 16 C-26 -2 -16 -22 0 -9 C16 -22 26 -2 0 16 Z" fill="#E0524F" stroke="#7A1F1D" stroke-width="3"/>',
    "legs": '<path d="M-14 -18 H-3 V8 H-14 Z M3 -18 H14 V8 H3 Z" fill="#3B4A63" stroke="#1D2533" stroke-width="2.5"/>'
            '<path d="M-17 8 H-1 V16 H-17 Z M1 8 H19 V16 H1 Z" fill="#2B2B2B"/>',
    "arm": '<path d="M-20 10 L-4 -6" stroke="#6E7F91" stroke-width="10" stroke-linecap="round"/>'
           '<path d="M-6 -4 L10 -18 A8 8 0 1 1 18 -6 L4 8 Z" fill="#A7B1BC" stroke="#2B2B2B" stroke-width="2.5"/>',
    "paper": '<rect x="-16" y="-14" width="32" height="28" rx="2" fill="#FBF6EA" stroke="#5A4A3A" stroke-width="2.5" transform="rotate(-8)"/>'
             '<path d="M-4 -14 Q2 0 -2 14" stroke="#3A8DDE" stroke-width="5" fill="none"/><path d="M-14 4 L14 -2" stroke="#D64541" stroke-width="2.5"/>',
}

PARTS = [  # the six technologies as the monster's parts (as in docs/frankenstein_en.png)
    ("eye", "Eyes", "Computer vision (OpenCV)"),
    ("brain", "Brain", "Gemma 4 + SAM 3.1"),
    ("heart", "Heart", "Unreal Engine 5.8"),
    ("legs", "Legs", "PPO tester (RL)"),
    ("arm", "Arms", "Kiro MCP tools"),
]


def icon(name, size=44):
    return f'<svg width="{size}" height="{size}" viewBox="-26 -26 52 52">{ICONS[name]}</svg>'


def details(summary, cls="details"):
    return (f'<details class="{cls}"><summary><span class="chev">\u25b8</span> {summary}</summary>'
            '<div>Run IDs, seeds, files and every evidence label stay here, one click away.</div></details>')


def lang(cls="lang"):
    return f'<div class="{cls}"><b>EN</b><span>TR</span></div>'


def page(css, body, title):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<title>{title}</title><link rel="stylesheet" href="{css}"></head><body>{body}'
            f'<div class="mock-foot">{FOOT}</div></body></html>')


# ================================================================= Concept A: The Lab Bench (light)
def a_steps(active):
    names = ["Draw", "Bring to life", "Test", "Fix"]
    out = ['<div class="rail"><div class="wire"></div>']
    for i, n in enumerate(names):
        st = "done" if i < active else ("now" if i == active else "todo")
        mark = "\u2713" if st == "done" else str(i + 1)
        out.append(f'<div class="bulb {st}"><span class="glass">{mark}</span><span class="lbl">{n}</span></div>')
    out.append("</div>")
    return "".join(out)


def a_header(active):
    return (f'<header class="a-head"><div class="brand">{head(52)}<div><h1>Sketch World</h1>'
            '<p>The lab that brings your drawing to life</p></div></div>'
            f'{a_steps(active)}{lang()}</header>')


def a_jar(icon_name, part, tech, state):
    liquid = {"on": "#B6F27A", "now": "#FFE45C", "fail": "#F59A8F", "off": "#DDE4DA"}[state]
    return (f'<div class="jar {state}"><svg width="92" height="104" viewBox="0 0 92 104">'
            '<rect x="22" y="2" width="48" height="12" rx="3" fill="#C9A44A" stroke="#7D6326" stroke-width="2"/>'
            f'<rect x="10" y="14" width="72" height="86" rx="16" fill="rgba(225,245,250,.7)" stroke="#8FA7A0" stroke-width="3"/>'
            f'<rect x="14" y="44" width="64" height="52" rx="12" fill="{liquid}" opacity=".85"/>'
            '<circle cx="24" cy="38" r="3" fill="#fff" opacity=".9"/><circle cx="66" cy="30" r="2" fill="#fff" opacity=".9"/>'
            f'<g transform="translate(46 62)">{ICONS[icon_name]}</g></svg>'
            f'<div class="jl"><b>{part}</b><span>{tech}</span></div></div>')


def a_shelf(states):
    jars = "".join(a_jar(i, p, t, states.get(i, "off")) for i, p, t in PARTS)
    return (f'<footer class="shelf"><div class="shelf-title">The monster\'s parts<br><small>six technologies, one creature</small></div>'
            f'{jars}</footer>')


def knife_switch():
    return ('<svg class="knife" width="230" height="280" viewBox="0 0 240 300">'
            '<rect x="16" y="8" width="208" height="284" rx="20" fill="#8A5A3B" stroke="#5C3A24" stroke-width="6"/>'
            '<rect x="38" y="28" width="164" height="244" rx="12" fill="#F3EEE4" stroke="#C9B9A0" stroke-width="3"/>'
            '<rect x="66" y="44" width="30" height="46" rx="5" fill="#D9A441" stroke="#8C6A23" stroke-width="3"/>'
            '<rect x="144" y="44" width="30" height="46" rx="5" fill="#D9A441" stroke="#8C6A23" stroke-width="3"/>'
            '<polyline points="81,92 72,104 88,112 76,124" fill="none" stroke="#FFD23F" stroke-width="4" stroke-linejoin="round"/>'
            '<polyline points="159,92 168,104 152,112 164,124" fill="none" stroke="#FFD23F" stroke-width="4" stroke-linejoin="round"/>'
            '<rect x="75" y="128" width="12" height="112" fill="#B8662E" stroke="#6B3A15" stroke-width="2"/>'
            '<rect x="153" y="128" width="12" height="112" fill="#B8662E" stroke="#6B3A15" stroke-width="2"/>'
            '<rect x="58" y="122" width="124" height="20" rx="10" fill="#2B2B2B"/>'
            '<circle cx="81" cy="240" r="14" fill="#D9A441" stroke="#8C6A23" stroke-width="3"/>'
            '<circle cx="159" cy="240" r="14" fill="#D9A441" stroke="#8C6A23" stroke-width="3"/>'
            '<path d="M120 116 V70 M108 82 L120 68 L132 82" stroke="#2F6B2A" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            '<text x="120" y="190" text-anchor="middle" font-size="22" font-weight="900" fill="#5C3A24" letter-spacing="3">PULL</text>'
            '</svg>')


def a_start():
    ex = "".join(
        f'<div class="ex {"sel" if sel else ""}"><img src="{src}"><div><b>{name}</b><span>{tag}</span></div></div>'
        for src, name, tag, sel in [(IMG["drawing"], "Drawing 2", "code-drawn", True),
                                    (IMG["ex_v3a"], "Drawing v3-A", "code-drawn", False),
                                    (IMG["ex_1"], "Drawing 1", "image-generated", False)])
    body = (f'{a_header(0)}<main class="a-main start">'
            '<section class="card pick"><h2>Choose a drawing</h2>'
            '<div class="drop"><div class="drop-ico">\u2191</div><b>Drop a photo of your map</b>'
            '<span>Top-down, red pen route, size note in a corner</span></div>'
            f'<p class="or">or try an example (none is a real hand drawing)</p>{ex}</section>'
            '<section class="table"><div class="table-top">'
            '<span class="clamp l"></span><span class="clamp r"></span>'
            f'<img class="specimen" src="{IMG["drawing"]}"><span class="tag">{SYNTH}</span></div>'
            '<div class="table-legs"><i></i><i></i></div>'
            '<p class="table-cap">On the table: <b>Drawing 2</b>. River, tilted bridge, two houses, forest, road and a red route.</p></section>'
            f'<section class="card lever"><div class="sparks">{bolt("#FFE14D", 26)}{bolt("#FFE14D", 34)}{bolt("#FFE14D", 26)}</div>'
            f'{knife_switch()}<button class="primary">{bolt("#FFE14D", 18)} Bring it to life</button>'
            '<p class="hint">Reads the drawing, then builds the world in Unreal Engine.</p></section>'
            f'</main>{a_shelf({"eye": "off"})}')
    return page("a.css", body, "Concept A: start")


def a_result():
    body = (f'{a_header(2)}<main class="a-main result">'
            f'<section class="monitor"><div class="screen"><img src="{IMG["r2_frame"]}"><span class="play">\u25b6</span>'
            '<span class="live">VERSION 2</span></div>'
            f'<div class="cap"><span>{V2_CAP}</span><div class="seg"><b>Video</b><span>Where they fell</span></div></div></section>'
            '<section class="card verdict fail"><span class="kicker">Test result</span>'
            f'<h2>{FALL_H}</h2><p class="big">{FALL_N}</p>'
            f'<div class="why"><b>Why</b><p>{WHY}</p>{bridge_r2(w=400, h=118)}</div>'
            f'<p class="small">{JUMPS}</p>'
            f'<button class="primary">{bolt("#FFE14D", 18)} Ask Kiro to fix it</button>'
            f'{details(DETAILS_FALL)}</section>'
            f'</main>{a_shelf({"eye": "on", "brain": "on", "heart": "on", "legs": "fail", "arm": "off"})}')
    return page("a.css", body, "Concept A: result")


def a_fix():
    body = (f'{a_header(3)}<main class="a-main fix">'
            f'<div class="alive">{bolt("#FFE14D", 34)}<h2>It\'s alive!</h2>{bolt("#FFE14D", 34)}<p>{ALIVE_N}</p></div>'
            f'<section class="monitor"><div class="screen"><img src="{IMG["r3_frame"]}"><span class="play">\u25b6</span>'
            '<span class="live ok">VERSION 3</span></div>'
            f'<div class="cap"><span>{V3_CAP}</span><div class="seg"><b>Video</b><span>Where they walked</span></div></div></section>'
            '<section class="card verdict ok"><span class="kicker">Kiro\'s fix</span>'
            f'<h3>Make the bridge longer</h3><p>{FIX_LINE}</p>'
            f'<div class="ba"><div><small>before</small>{bridge_r2(w=196, h=96, span=30)}</div>'
            f'<div><small>after</small>{bridge_r3(w=196, h=96, span=30)}</div></div>'
            f'<div class="score"><span class="num">{D["r3_jump_ppo"][0]}/{D["r3_jump_ppo"][1]}</span><span>learned tester (PPO)</span>'
            f'<span class="num">{D["r3_jump_ref"][0]}/{D["r3_jump_ref"][1]}</span><span>hand-written reference, not RL</span></div>'
            f'<p class="small">{ALIVE_SUB}</p>'
            f'<button class="primary">Draw the next version</button>'
            f'<p class="honest">{FIX_HONEST}</p>{details(DETAILS_FIX)}</section>'
            f'</main>{a_shelf({"eye": "on", "brain": "on", "heart": "on", "legs": "on", "arm": "now"})}')
    return page("a.css", body, "Concept A: fix and re-test")


# ================================================================= Concept B: The Monster is the map (light)
def monster(state):
    """Full-body monster; its parts are the pipeline. state: asleep | worried | happy."""
    mood = {"asleep": "asleep", "worried": "worried", "happy": "happy"}[state]
    eyes = (
        '<path d="M164 226 Q180 238 196 226 M224 226 Q240 238 256 226" stroke="#23301F" stroke-width="5" fill="none" stroke-linecap="round"/>'
        if mood == "asleep" else
        '<circle cx="180" cy="225" r="17" fill="#fff" stroke="#23301F" stroke-width="4"/><circle cx="183" cy="228" r="8" fill="#23301F"/>'
        '<circle cx="240" cy="225" r="17" fill="#fff" stroke="#23301F" stroke-width="4"/><circle cx="237" cy="228" r="8" fill="#23301F"/>')
    mouth = {"asleep": '<ellipse cx="210" cy="276" rx="9" ry="7" fill="#23301F"/>',
             "worried": '<path d="M182 284 Q210 266 238 284" stroke="#23301F" stroke-width="5" fill="none" stroke-linecap="round"/>',
             "happy": '<path d="M178 266 Q210 300 242 266 Z" stroke="#23301F" stroke-width="5" fill="#fff" stroke-linejoin="round"/>'}[mood]
    zz = ('<text x="300" y="150" font-size="34" font-weight="700" fill="#7B5EA7">z</text>'
          '<text x="324" y="120" font-size="26" font-weight="700" fill="#7B5EA7">z</text>') if mood == "asleep" else ""
    return f'''<svg class="monster" viewBox="0 0 420 860" width="384" height="786">
<g class="part brain"><ellipse cx="210" cy="80" rx="72" ry="52" fill="rgba(220,240,255,.75)" stroke="#8AA0B0" stroke-width="4"/>
<g transform="translate(210 88) scale(2.2)">{ICONS["brain"]}</g><rect x="136" y="118" width="148" height="14" rx="5" fill="#C9A44A" stroke="#7D6326" stroke-width="3"/></g>
<rect x="150" y="300" width="30" height="18" rx="4" fill="#A7B1BC" stroke="#2B2B2B" stroke-width="4"/>
<rect x="240" y="300" width="30" height="18" rx="4" fill="#A7B1BC" stroke="#2B2B2B" stroke-width="4"/>
<path d="M120 330 H300 L290 604 H130 Z" fill="#6E7F91" stroke="#2E3640" stroke-width="5" stroke-linejoin="round"/>
<path d="M180 330 L210 392 L240 330 Z" fill="#E6DFD0" stroke="#2E3640" stroke-width="4"/>
<path d="M150 520 H270 M160 512 V528 M180 512 V528 M200 512 V528 M220 512 V528 M240 512 V528 M260 512 V528" stroke="#2E3640" stroke-width="3"/>
<g class="part heart"><circle cx="176" cy="430" r="34" fill="rgba(255,190,180,.55)"/><g transform="translate(176 430) scale(1.5)">{ICONS["heart"]}</g></g>
<path d="M128 350 L72 462 L62 560" stroke="#6E7F91" stroke-width="44" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
<g class="part hand"><circle cx="60" cy="584" r="24" fill="#8CC152" stroke="#23301F" stroke-width="4"/>
<g transform="translate(64 640) rotate(-6)"><rect x="-58" y="-38" width="116" height="84" rx="4" fill="#FBF6EA" stroke="#5A4A3A" stroke-width="3"/>
<path d="M-8 -38 Q6 0 -4 46" stroke="#3A8DDE" stroke-width="14" fill="none"/><rect x="-22" y="-10" width="34" height="10" fill="#C98B4F" transform="rotate(-8)"/>
<path d="M-54 -2 L-20 -8 L20 0 L50 22" stroke="#D64541" stroke-width="4" fill="none"/><circle cx="-36" cy="26" r="11" fill="#5DAA4A"/></g></g>
<g class="part arms"><path d="M292 350 L350 452 L362 540" stroke="#6E7F91" stroke-width="44" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="364" cy="562" r="24" fill="#8CC152" stroke="#23301F" stroke-width="4"/>
<path d="M372 548 L398 500 A16 16 0 1 1 414 518 L388 566 Z" fill="#A7B1BC" stroke="#2B2B2B" stroke-width="4"/></g>
<g class="part legs"><rect x="150" y="604" width="52" height="180" fill="#3B4A63" stroke="#1D2533" stroke-width="4"/>
<rect x="218" y="604" width="52" height="180" fill="#3B4A63" stroke="#1D2533" stroke-width="4"/>
<rect x="136" y="780" width="72" height="36" rx="12" fill="#2B2B2B"/><rect x="212" y="780" width="72" height="36" rx="12" fill="#2B2B2B"/></g>
<path d="M140 148 H280 V264 Q280 300 246 300 H174 Q140 300 140 264 Z" fill="#8CC152" stroke="#23301F" stroke-width="5"/>
<path d="M132 120 H288 V160 L274 176 L260 160 L246 178 L232 160 L218 178 L204 160 L190 178 L176 160 L162 178 L148 160 L132 172 Z" fill="#2F3A2C" stroke="#1E261C" stroke-width="5" stroke-linejoin="round"/>
<path d="M166 196 H254 M176 188 V204 M194 188 V204 M212 188 V204 M230 188 V204 M248 188 V204" stroke="#23301F" stroke-width="4"/>
<g class="part eyes">{eyes}</g>{mouth}{zz}
</svg>'''


def b_tags(states):
    pos = {"brain": (256, 8), "eyes": (0, 212), "heart": (232, 378), "hand": (0, 654), "arms": (290, 578), "legs": (266, 694)}
    names = {"brain": ("Brain", "Gemma 4 + SAM 3.1"), "eyes": ("Eyes", "Computer vision"), "heart": ("Heart", "Unreal Engine 5.8"),
             "hand": ("Hand", "your drawing"), "arms": ("Arms", "Kiro MCP tools"), "legs": ("Legs", "PPO tester")}
    out = []
    for k, (x, y) in pos.items():
        st = states.get(k, "off")
        out.append(f'<div class="ptag {st}" style="left:{x}px;top:{y}px"><i></i><div><b>{names[k][0]}</b>'
                   f'<span>{names[k][1]}</span></div></div>')
    return "".join(out)


def b_left(state, states):
    cls = " ".join(f"{k}-{v}" for k, v in states.items())
    return (f'<aside class="b-left {cls}"><div class="b-brand"><h1>Sketch World</h1><p>Bring a drawing to life</p></div>'
            f'<div class="body-wrap">{monster(state)}{b_tags(states)}</div></aside>')


def b_top(step, label):
    dots = "".join(f'<i class="{"done" if i < step else ("now" if i == step else "")}"></i>' for i in range(4))
    return (f'<div class="b-top"><div class="stepline"><span class="dots">{dots}</span>Step {step+1} of 4 \u00b7 <b>{label}</b></div>'
            f'{lang()}</div>')


def b_start():
    states = {"hand": "now"}
    ex = "".join(f'<div class="bx {"sel" if s else ""}"><img src="{src}"><b>{n}</b><span>{t}</span></div>'
                 for src, n, t, s in [(IMG["drawing"], "Drawing 2", "code-drawn", True), (IMG["ex_v3a"], "Drawing v3-A", "code-drawn", False),
                                      (IMG["ex_1"], "Drawing 1", "image-generated", False)])
    body = (f'<div class="b-root">{b_left("asleep", states)}<main class="b-main">{b_top(0, "Draw")}'
            '<h2>Give the monster its map</h2><p class="lead">Drop a top-down drawing with a red route. The monster wakes up when you pull the switch.</p>'
            '<div class="b-start"><div class="paper">'
            f'<span class="tape t1"></span><span class="tape t2"></span><img src="{IMG["drawing"]}"><span class="ptag2">{SYNTH}</span></div>'
            f'<div class="b-side"><button class="upload">\u2191 Upload a photo</button><p class="or">or pick an example</p>{ex}</div></div>'
            f'<div class="b-action"><button class="primary">{bolt("#FFE14D", 22)} Bring it to life</button>'
            '<span>Next: the eyes and brain read the drawing, the heart builds it in Unreal Engine.</span></div>'
            '</main></div>')
    return page("b.css", body, "Concept B: start")


def b_result():
    states = {"hand": "on", "eyes": "on", "brain": "on", "heart": "on", "legs": "fail"}
    body = (f'<div class="b-root">{b_left("worried", states)}<main class="b-main">{b_top(2, "Test")}'
            f'<div class="bubble fail"><b>{FALL_H}</b> {FALL_N}</div>'
            f'<div class="b-grid"><div class="vid"><img src="{IMG["r2_frame"]}"><span class="play">\u25b6</span>'
            f'<p>{V2_CAP}</p></div>'
            f'<div class="why"><h3>Why</h3><p>{WHY}</p>{bridge_r2(w=350, h=118)}<p class="small">{JUMPS}</p></div></div>'
            f'<div class="b-action"><button class="primary">{bolt("#FFE14D", 22)} Kiro, fix my bridge</button>{details(DETAILS_FALL)}</div>'
            '</main></div>')
    return page("b.css", body, "Concept B: result")


def b_fix():
    states = {"hand": "on", "eyes": "on", "brain": "on", "heart": "on", "legs": "on", "arms": "now"}
    body = (f'<div class="b-root alive-bg">{b_left("happy", states)}<main class="b-main">{b_top(3, "Fix")}'
            f'<div class="bubble ok">{bolt("#FFD23F", 22)}<b>It\'s alive!</b> {ALIVE_N}</div>'
            f'<div class="b-grid"><div class="vid"><img src="{IMG["r3_frame"]}"><span class="play">\u25b6</span><p>{V3_CAP}</p></div>'
            f'<div class="why"><h3>Kiro\'s fix</h3><p>{FIX_LINE}</p><small>before</small>{bridge_r2(w=350, h=104)}'
            f'<small>after</small>{bridge_r3(w=350, h=104)}<p class="small">{ALIVE_SUB}</p><p class="honest">{FIX_HONEST}</p></div></div>'
            f'<div class="b-action"><button class="primary">Draw the next version</button>{details(DETAILS_FIX)}</div>'
            '</main></div>')
    return page("b.css", body, "Concept B: fix and re-test")


# ================================================================= Concept C: Storm Tower control panel (contrast, darker)
def c_lamps(active):
    names = ["Draw", "Alive", "Test", "Fix"]
    return '<div class="lamps">' + "".join(
        f'<div class="lamp {"done" if i < active else ("now" if i == active else "")}"><i></i>{n}</div>' for i, n in enumerate(names)) + "</div>"


def c_header(active):
    return (f'<header class="c-head"><div class="c-brand">{head(50)}<h1>Sketch World</h1></div>{c_lamps(active)}'
            f'{lang()}<div class="contrast">Contrast option: darker</div></header>')


def gauge(k, n, label, color, w=338):
    import math
    ang = math.pi * (1 - k / n)
    cx, cy, r = 130, 130, 104
    nx, ny = cx + 88 * math.cos(ang), cy - 88 * math.sin(ang)
    ticks = ""
    for i in range(n + 1):
        a = math.pi * (1 - i / n)
        ticks += (f'<line x1="{cx + 92*math.cos(a):.1f}" y1="{cy - 92*math.sin(a):.1f}" x2="{cx + 106*math.cos(a):.1f}" '
                  f'y2="{cy - 106*math.sin(a):.1f}" stroke="#1F2630" stroke-width="3"/>')
    return (f'<svg class="gauge" width="{w}" height="{int(w * 168 / 260)}" viewBox="0 0 260 168">'
            f'<path d="M{cx-r} {cy} A{r} {r} 0 0 1 {cx+r} {cy}" fill="none" stroke="#D9D2C0" stroke-width="18"/>'
            f'<path d="M{cx-r} {cy} A{r} {r} 0 0 1 {cx} {cy-r}" fill="none" stroke="#F2A49B" stroke-width="18"/>'
            f'<path d="M{cx} {cy-r} A{r} {r} 0 0 1 {cx+r} {cy}" fill="none" stroke="#B9E59A" stroke-width="18"/>'
            f'{ticks}<line x1="{cx}" y1="{cy}" x2="{nx:.1f}" y2="{ny:.1f}" stroke="{color}" stroke-width="7" stroke-linecap="round"/>'
            f'<circle cx="{cx}" cy="{cy}" r="12" fill="#1F2630"/>'
            f'<text x="{cx}" y="{cy+34}" text-anchor="middle" font-size="26" font-weight="700" fill="#1F2630">{k} of {n}</text>'
            f'<text x="{cx}" y="20" text-anchor="middle" font-size="13" font-weight="700" fill="#5B6472" letter-spacing="2">{label}</text></svg>')


def master_switch():
    return ('<svg class="master" width="190" height="300" viewBox="0 0 190 300">'
            '<rect x="20" y="10" width="150" height="280" rx="18" fill="#C8BFA8" stroke="#6E6656" stroke-width="5"/>'
            '<rect x="80" y="40" width="30" height="210" rx="15" fill="#2E3846" stroke="#11161C" stroke-width="4"/>'
            '<rect x="40" y="198" width="110" height="34" rx="17" fill="#B8462F" stroke="#5A1F12" stroke-width="4"/>'
            '<rect x="88" y="212" width="14" height="40" fill="#555"/>'
            '<text x="95" y="32" text-anchor="middle" font-size="15" font-weight="700" fill="#2E3846" letter-spacing="2">ON</text>'
            '<text x="95" y="280" text-anchor="middle" font-size="15" font-weight="700" fill="#2E3846" letter-spacing="2">OFF</text>'
            '</svg>')


def c_start():
    ex = "".join(f'<div class="cx {"sel" if s else ""}"><img src="{src}"><b>{n}</b><span>{t}</span></div>'
                 for src, n, t, s in [(IMG["drawing"], "Drawing 2", "code-drawn", True), (IMG["ex_v3a"], "Drawing v3-A", "code-drawn", False),
                                      (IMG["ex_1"], "Drawing 1", "image-generated", False)])
    body = (f'<div class="storm">{bolt("#BFF4FF", 34, (990, 12))}{bolt("#BFF4FF", 44, (1120, 4))}{bolt("#BFF4FF", 30, (1260, 16))}</div>'
            f'{c_header(0)}<main class="c-main start">'
            f'<section class="panel drawer"><h2>Specimens</h2><button class="upload">\u2191 Upload your drawing</button>'
            f'<p class="or">or an example (none is a real hand drawing)</p>{ex}</section>'
            f'<section class="panel slab"><h2>On the slab: Drawing 2</h2><img src="{IMG["drawing"]}"><span class="tag">{SYNTH}</span></section>'
            f'<section class="panel console"><h2>Master switch</h2><div class="sparks">{bolt("#FFC94D", 24)}{bolt("#FFC94D", 32)}{bolt("#FFC94D", 24)}</div>{master_switch()}'
            f'<button class="primary">{bolt("#FFE14D", 18)} Bring it to life</button>'
            '<p class="hint">Lightning runs through the tower while each step works.</p></section></main>')
    return page("c.css", body, "Concept C: start")


def c_result():
    body = (f'<div class="storm">{bolt("#BFF4FF", 34, (990, 12))}{bolt("#BFF4FF", 44, (1120, 4))}{bolt("#BFF4FF", 30, (1260, 16))}</div>{c_header(2)}<main class="c-main result">'
            f'<section class="monitor"><img src="{IMG["r2_frame"]}"><span class="play">\u25b6</span><p>{V2_CAP}</p></section>'
            f'<section class="panel console verdict">{gauge(D["walk_ppo"][0], D["walk_ppo"][1], "CROSSING METER", "#D64541")}'
            f'<h2>{FALL_H}</h2><p class="big">{FALL_N}</p><div class="why"><p>{WHY}</p>{bridge_r2(w=420, h=112)}</div>'
            f'<p class="small">{JUMPS}</p><button class="primary">{bolt("#FFE14D", 18)} Call Kiro to fix it</button>'
            f'{details(DETAILS_FALL)}</section></main>')
    return page("c.css", body, "Concept C: result")


def c_fix():
    body = (f'<div class="storm bright">{bolt("#FFF3A0", 40, (970, 6))}{bolt("#FFF3A0", 48, (1080, 2))}{bolt("#FFF3A0", 40, (1190, 6))}{bolt("#FFF3A0", 34, (1300, 14))}</div>'
            f'{c_header(3)}<main class="c-main result">'
            f'<section class="monitor"><div class="alive">It\'s alive!</div><img src="{IMG["r3_frame"]}"><span class="play">\u25b6</span><p>{V3_CAP}</p></section>'
            f'<section class="panel console verdict ok">{gauge(D["r3_jump_ppo"][0], D["r3_jump_ppo"][1], "CROSSING METER", "#2E8B3E")}'
            f'<h2>Kiro\'s fix worked.</h2><p class="big">{ALIVE_N}</p><p>{FIX_LINE}</p>'
            f'<div class="ba"><div><small>before</small>{bridge_r2(w=208, h=92)}</div><div><small>after</small>{bridge_r3(w=208, h=92)}</div></div>'
            f'<p class="small">{ALIVE_SUB}</p><button class="primary">Draw the next version</button>'
            f'<p class="honest">{FIX_HONEST}</p>{details(DETAILS_FIX)}</section></main>')
    return page("c.css", body, "Concept C: fix and re-test")


# ================================================================= Concept M: the user's mix (B monster + A lab + C gauge)
def m_left(state, states, bolts=False):
    cls = " ".join(f"{k}-{v}" for k, v in states.items())
    sparks = (bolt("#FFE14D", 34, (40, 40)) + bolt("#FFE14D", 44, (330, 250)) + bolt("#FFE14D", 30, (70, 430))) if bolts else ""
    return f'<aside class="m-left b-left {cls}"><div class="body-wrap">{monster(state)}{b_tags(states)}{sparks}</div></aside>'


def m_page(active, left, main, title):
    return page("m.css", f'{a_header(active)}<div class="m-root">{left}<main class="m-main">{main}</main></div>', title)


def m_kn(k_ppo, k_ref, what):
    return (f'<div class="kn"><span class="num">{k_ppo[0]}/{k_ppo[1]}</span><span>{what}, learned tester (PPO)</span>'
            f'<span class="num">{k_ref[0]}/{k_ref[1]}</span><span>{what}, hand-written reference, not RL</span></div>')


def m_start():
    ex = "".join(f'<div class="bx {"sel" if s else ""}"><img src="{src}"><b>{n}</b><span>{t}</span></div>'
                 for src, n, t, s in [(IMG["drawing"], "Drawing 2", "code-drawn", True), (IMG["ex_v3a"], "Drawing v3-A", "code-drawn", False),
                                      (IMG["ex_1"], "Drawing 1", "image-generated", False)])
    main = ('<div class="bubble"><b>Zzz\u2026</b> Give me a map and pull the switch.</div>'
            '<div class="b-start"><div class="paper">'
            f'<span class="tape t1"></span><span class="tape t2"></span><img src="{IMG["drawing"]}"><span class="ptag2">{SYNTH}</span></div>'
            f'<div class="b-side"><button class="upload">\u2191 Upload a photo of your map</button><p class="or">or pick an example '
            f'(none is a real hand drawing)</p>{ex}</div></div>'
            f'<div class="b-action"><button class="primary">{bolt("#FFE14D", 22)} Bring it to life</button>'
            '<span>The eyes and brain read the drawing, then the heart builds the world in Unreal Engine.</span></div>')
    return m_page(0, m_left("asleep", {"hand": "now"}), main, "Mix: start")


def m_result():
    states = {"hand": "on", "eyes": "on", "brain": "on", "heart": "on", "legs": "fail"}
    main = (f'<div class="bubble fail"><b>{FALL_H}</b> {FALL_N}</div>'
            f'<div class="b-grid"><div class="vid"><img src="{IMG["r2_frame"]}"><span class="play">\u25b6</span><p>{V2_CAP}</p></div>'
            f'<div class="why">{gauge(D["walk_ppo"][0], D["walk_ppo"][1], "CROSSING METER", "#D64541", w=250)}'
            f'{m_kn(D["walk_ppo"], D["walk_ref"], "walking")}'
            f'<h3>Why</h3><p>{WHY}</p>{bridge_r2(w=350, h=104)}<p class="small">{JUMPS}</p></div></div>'
            f'<div class="b-action"><button class="primary">{bolt("#FFE14D", 22)} Kiro, fix my bridge</button>{details(DETAILS_FALL)}</div>')
    return m_page(2, m_left("worried", states), main, "Mix: result")


def m_fix():
    states = {"hand": "on", "eyes": "on", "brain": "on", "heart": "on", "legs": "on", "arms": "now"}
    main = (f'<div class="bubble ok">{bolt("#FFD23F", 24)}<em>It\'s alive!</em> {ALIVE_N}</div>'
            f'<div class="b-grid"><div class="vid"><img src="{IMG["r3_frame"]}"><span class="play">\u25b6</span><p>{V3_CAP}</p></div>'
            f'<div class="why">{gauge(D["r3_jump_ppo"][0], D["r3_jump_ppo"][1], "CROSSING METER", "#2E8B3E", w=250)}'
            f'{m_kn(D["r3_jump_ppo"], D["r3_jump_ref"], "with jumps")}'
            f'<h3>Kiro\'s fix</h3><p>{FIX_LINE}</p>'
            f'<div class="ba"><div><small>before</small>{bridge_r2(w=170, h=84)}</div><div><small>after</small>{bridge_r3(w=170, h=84)}</div></div>'
            f'<p class="small">{ALIVE_SUB}</p><p class="honest">{FIX_HONEST}</p></div></div>'
            f'<div class="b-action"><button class="primary">Draw the next version</button>{details(DETAILS_FIX)}</div>')
    return m_page(3, m_left("happy", states, bolts=True), main, "Mix: fix and re-test")


CONCEPTS = [
    dict(key="a", name="A \u00b7 The Lab Bench", tone="light",
         palette="tiled lab wall #EEF2E6 (grid #DCE3D2), ink #24322A, monster green #5DA94A / #2F6B2A, copper pipe #B8662E, "
                 "brass #D9A441, shelf wood #C9A27A / #8A5A3B, spark #FFE14D, fail red #D64541, white cards",
         fonts="Creepster (title and \"It's alive!\", SIL OFL 1.1), Nunito (all UI text, SIL OFL 1.1)",
         text="A bright mad-scientist laboratory. The header is a copper pipe with the cute monster-head logo and the title in "
              "Creepster; the four steps (Draw, Bring to life, Test, Fix) are glass bulbs on a copper wire, and the current bulb "
              "glows yellow. Along the bottom, a wooden shelf holds five specimen jars: the six technologies as the monster's "
              "parts (Eyes = computer vision, Brain = Gemma 4 + SAM 3.1, Heart = Unreal Engine 5.8, Legs = PPO tester, "
              "Arms = Kiro MCP). Jars light up green when their part has worked, yellow while it works and red when it failed. "
              "The start screen puts the drawing on an operating table with brass clamps next to a big knife switch and one "
              "primary button, \"Bring it to life\". The result screen is a large brass-framed monitor with the replay and one "
              "verdict card in plain words, a to-scale bridge sketch and one button (\"Ask Kiro to fix it\"). The fix screen "
              "opens with \"It's alive!\" between two lightning bolts. Run IDs, seeds and files sit behind a \"Lab notes\" expander."),
    dict(key="b", name="B \u00b7 The Monster Is the Map", tone="light",
         palette="bone background #F6F3EA, white cards, ink #26302A, monster skin #8CC152 / #4E8A2F, jacket #6E7F91, "
                 "electric purple #7B5EA7, spark #FFD23F, fail red #E0524F, ok green #3E9B4F",
         fonts="Fredoka (UI and titles, SIL OFL 1.1), Patrick Hand (the monster's speech bubble, SIL OFL 1.1)",
         text="A big friendly Frankenstein's monster fills the left third of every screen. Its body is the progress bar: the hand "
              "holds your drawing, the eyes are computer vision, the brain in a glass dome is Gemma 4 + SAM 3.1, the heart is "
              "Unreal Engine 5.8, the legs are the PPO tester and the arm with the wrench is Kiro's MCP tools. Each part is grey "
              "until it has run, then lights up green; the active part glows yellow and a failed part glows red. On the start "
              "screen the monster is asleep (closed eyes, \"z z\"), on the fall result it is awake and worried with red legs, "
              "and after Kiro's fix it grins with every part lit. The right side shows one step at a time: a short step line, a "
              "taped paper drawing or a large replay, the result as the monster's speech bubble in plain words, a \"Why\" card "
              "with the to-scale bridge sketch, and a single pill-shaped primary button. Details sit behind a \"Lab notes\" expander."),
    dict(key="c", name="C \u00b7 Storm Tower Control Panel (contrast option, darker)", tone="contrast: darker slate wall, light panels",
         palette="storm slate wall #2E3846 to #46556A, cream panels #ECE6D6, ink #1F2630, glow green #9BE15D / #3E7A22, "
                 "copper bezel #D08C4A, brass lamp bar #D6B06A / #9C7434, volt cyan #6FE7FF, amber #FFC94D, fail red #D64541",
         fonts="Metal Mania (title and \"It's alive!\", SIL OFL 1.1), Atkinson Hyperlegible (UI, SIL OFL 1.1)",
         text="The contrast option, labelled as such on every screen: a stormy tower lab at night with lightning bolts in the "
              "header, but every working surface is a light cream control panel so text stays readable. The steps are four "
              "indicator lamps on a brass bar (Draw, Alive, Test, Fix). The start screen has a specimen drawer of examples, the "
              "drawing on a slab, and a master switch with one primary button. The result screen is a large copper-framed monitor "
              "and a console with a \"Crossing meter\" gauge whose needle shows k of N runs, the plain-language verdict, the "
              "to-scale bridge sketch and one button (\"Call Kiro to fix it\"). The fix screen stamps \"It's alive!\" over the "
              "replay and the gauge swings to 10 of 10. Details sit behind a \"Lab notes\" expander."),
]
COMMON = ("All three concepts share the same simplification: one step on screen at a time (four steps instead of twelve "
          "panels), one primary action per screen, a large world view or replay, a plain-language result with the real k of N "
          "count, and a \"Lab notes\" expander that holds run IDs, seeds, start jitter, fall points, file links and every "
          "evidence label that does not fit in the one-line captions. Evidence labels kept on screen: \"code-drawn example, not "
          "a hand drawing\", \"learned tester (PPO)\" vs \"hand-written reference, not RL\", and the note that the recorded "
          "drawing_rev_b fix was applied by the scripted loop through the same functions Kiro's MCP tools call. The recorded "
          "demo would use the same look with its 9 recorded steps grouped under these 4 steps, the \"Recorded demo\" banner kept "
          "at the top and run IDs inside the expander.")


CHOICE = ("User's choice: a MIX of all three. (1) Concept B's monster as the main element: the big friendly Frankenstein "
          "monster on the left whose body parts are the progress/status (sleeping at start, legs red and worried face when the "
          "test fails, all parts lit and smiling after Kiro's fix), result text in the monster's speech bubble. (2) Concept A's "
          "light lab background and setting (light tiled lab, copper pipe step bulbs or equivalent light step indicator, light "
          "palette; not dark). (3) Concept C's crossing meter gauge (0/10 \u2192 10/10 needle) for the playtest result, shown "
          "with the k/N text. Keep the shared simplifications (one step, one primary action, big video, plain sentence, Lab "
          "notes expander with run IDs/seed). Do NOT use C's dark slate wall. Apply this to both the Studio and the recorded "
          "demo. Proceed to Phase 2.")
MIX_TEXT = ("Light tiled lab wall from A with A's white header, copper pipe and four step bulbs (Draw, Bring to life, Test, "
            "Fix). B's monster fills the left 450 px column on every screen; its parts are the status (grey = not run, green = "
            "done, yellow glow = running, red glow = failed); asleep at start, worried with red legs on the fall, grinning with "
            "every part lit and lightning bolts after the fix. The right column shows one step: the monster's speech bubble "
            "(Patrick Hand) with the plain result, a big brass-framed replay, one white card with C's crossing meter (needle at "
            "k of N) plus the k/N lines for the learned tester and the hand-written reference, the Why/fix text and the to-scale "
            "bridge sketch, then one green primary button and the Lab notes expander. No dark wall anywhere.")


def write_docs():
    rows = []
    md = ["# R-29 UI concepts (Frankenstein lab redesign)", "",
          "Mockups at 1600x1000, rendered by `make_mockups.py` (headless Chromium via Playwright). Every number is read from a "
          "recorded artifact (see `facts_used.json`: file + JSON pointer per value); images are recorded artifacts referenced "
          "by relative path. Data shown: world drawing_rev_b, version 2 (wider river) and version 3 (longer bridge).", "",
          COMMON, ""]
    for c in CONCEPTS:
        shots = [f"{c['key']}_1_start.png", f"{c['key']}_2_result.png", f"{c['key']}_3_fix.png"]
        md += [f"## {c['name']}", "", c["text"], "", f"- Tone: {c['tone']}", f"- Palette: {c['palette']}", f"- Fonts: {c['fonts']}",
               "- Screens: " + ", ".join(f"`{s}`" for s in shots), ""]
        imgs = "".join(f'<figure><img src="{s}" loading="lazy"><figcaption>{s}</figcaption></figure>' for s in shots)
        rows.append(f'<section><h2>{c["name"]}</h2><p>{c["text"]}</p><p class="m"><b>Palette:</b> {c["palette"]}<br>'
                    f'<b>Fonts:</b> {c["fonts"]}</p><div class="g">{imgs}</div></section>')
    md += ["## Chosen: M · Mix (B's monster + A's light lab + C's crossing meter)", "",
           "User's answer (relayed by the parent session, 19 Nov 2026):", "", "> " + CHOICE, "",
           MIX_TEXT, "", "- Screens: `m_1_start.png`, `m_2_result.png`, `m_3_fix.png` (stylesheet `m.css`)", ""]
    rows.insert(0, f'<section><h2>Chosen: M · Mix</h2><blockquote>{CHOICE}</blockquote><p>{MIX_TEXT}</p><div class="g">'
                + "".join(f'<figure><img src="{s}"><figcaption>{s}</figcaption></figure>'
                          for s in ("m_1_start.png", "m_2_result.png", "m_3_fix.png")) + "</div></section>")
    md += ["## Fonts", "", "All fonts are from github.com/google/fonts (`ofl/`), SIL Open Font License 1.1; license texts are in "
           "`fonts/OFL-*.txt`. Download script: `fetch_fonts.py`.", ""]
    (HERE / "README.md").write_text("\n".join(md), encoding="utf-8")
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>R-29 UI concepts</title><style>'
            'body{font-family:system-ui,sans-serif;max-width:1700px;margin:24px auto;padding:0 24px;color:#222;background:#f6f6f2}'
            'h1{margin-bottom:4px}.m{font-size:14px;color:#444}.g{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}'
            'figure{margin:0}img{width:100%;border:1px solid #ccc;border-radius:6px}figcaption{font-size:12px;color:#666}'
            'section{margin:28px 0;padding-top:8px;border-top:2px solid #ddd}</style></head><body>'
            f'<h1>R-29 UI concepts: Frankenstein lab redesign</h1><p>{COMMON}</p>{"".join(rows)}'
            '<p class="m">Every number is read from a recorded artifact (facts_used.json). Fonts: SIL OFL 1.1 (fonts/OFL-*.txt).</p>'
            '</body></html>')
    (HERE / "index.html").write_text(html, encoding="utf-8")


SCREENS = {
    "a_1_start": a_start, "a_2_result": a_result, "a_3_fix": a_fix,
    "b_1_start": b_start, "b_2_result": b_result, "b_3_fix": b_fix,
    "c_1_start": c_start, "c_2_result": c_result, "c_3_fix": c_fix,
    "m_1_start": m_start, "m_2_result": m_result, "m_3_fix": m_fix,
}


def main():
    for name, fn in SCREENS.items():
        (HERE / f"{name}.html").write_text(fn(), encoding="utf-8")
    (HERE / "facts_used.json").write_text(json.dumps(FACTS, indent=2, ensure_ascii=False), encoding="utf-8")
    write_docs()
    if "--no-render" in sys.argv:
        return
    from playwright.sync_api import sync_playwright
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page_ = browser.new_page(viewport=dict(width=1600, height=1000))
        page_.on("pageerror", lambda e: errors.append(str(e)))
        page_.on("requestfailed", lambda r: errors.append("request failed: " + r.url))
        for name in SCREENS:
            page_.goto((HERE / f"{name}.html").as_uri())
            page_.wait_for_load_state("networkidle")
            page_.evaluate("document.fonts.ready")
            page_.screenshot(path=str(HERE / f"{name}.png"), clip=dict(x=0, y=0, width=1600, height=1000))
            over = page_.evaluate("[document.documentElement.scrollWidth, document.documentElement.scrollHeight]")
            print(name, "page size", over)
        browser.close()
    print("errors:", errors or "none")


if __name__ == "__main__":
    main()
