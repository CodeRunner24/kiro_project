"""Red route -> Gymnasium -> actual Unreal CharacterMovement -> PPO pilot.

No Python substitute physics. The engine reports every observation after four
fixed 1/30 s physics frames. Python supplies only actions and the task/reward.
"""
from __future__ import annotations
import argparse
import base64
import csv
import hashlib
import html
import json
import os
import platform
import socket
import subprocess
import sys
import time
import timeit
from types import SimpleNamespace
from pathlib import Path

import cv2
import gymnasium as gym
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image, ImageDraw
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.logger import configure
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = HERE / "artifacts"
PROJECT = ROOT / "unreal/SketchWorld/SketchWorld.uproject"
ENGINE = Path(os.environ.get("SKETCHWORLD_ENGINE_ROOT") or "D:/epic/UE_5.8") / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
WORLD = np.array([100., 75.])
PRESETS = {
    "balanced": dict(progress=1., waypoint=2., success=25., fall=25., time=.02, deviation=.015),
    "safe": dict(progress=1., waypoint=2., success=25., fall=50., time=.01, deviation=.04),
    "fast": dict(progress=1., waypoint=2., success=25., fall=25., time=.08, deviation=.005),
}


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def background(ax, scene="baseline.json"):
    ax.set_facecolor("#b8d5a4")
    river_width = 26 if scene == "rl_broken.json" else 12
    bridge_width = 1.4 if scene == "rl_narrow.json" else 4
    ax.add_patch(Rectangle((50-river_width/2, 0), river_width, 75, color="#80c9ea"))
    ax.add_patch(Rectangle((41, 37.5-bridge_width/2), 18, bridge_width, color="#ad8757"))
    ax.add_patch(Rectangle((76, 12), 8, 6, color="#9c6553"))
    ax.set(xlim=(15, 80), ylim=(52, 23), xlabel="World X (m)", ylabel="World Y (m)")
    ax.set_aspect("equal")
    ax.grid(alpha=.2)


def extract_route(path, start="left", save_mask=None):
    """Restricted MVP: one connected, x-monotone red stroke. Ambiguity rejects.

    Input has no margins: full raster maps to explicit WORLD. No guessed crop.
    This deliberately does not claim general loop/branch handwriting support.
    """
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError("Cannot read route image")
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (0, 130, 90), (10, 255, 255)) | cv2.inRange(hsv, (170, 130, 90), (179, 255, 255))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    candidates = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= 30]
    if len(candidates) != 1:
        raise ValueError("Expected exactly one connected red route; remove branches/noise")
    ys, xs = np.where(labels == candidates[0])
    columns = np.unique(xs)
    if len(columns) < 20:
        raise ValueError("Route is too short or vertical for x-monotone pilot")
    if any(np.ptp(ys[xs == x]) > 18 for x in columns):
        raise ValueError("Loop, branch, or non-monotone stroke requires user correction")
    line = np.array([(x, np.median(ys[xs == x])) for x in columns], dtype=np.float32)
    # Ignore half the stroke thickness at the endpoints.
    line = line[3:-3]
    reduced = cv2.approxPolyDP(line.reshape(-1, 1, 2), 1.8, False).reshape(-1, 2)
    points = reduced / np.array([image.shape[1], image.shape[0]]) * WORLD
    if start == "right": points = points[::-1]
    elif start != "left": raise ValueError("Explicit start must be left or right")
    if save_mask is not None: cv2.imwrite(str(save_mask), mask)
    return points


def resample(points, spacing=4.):
    result = [points[0]]
    for a, b in zip(points[:-1], points[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b-a)/spacing)))
        result.extend(a+(b-a)*t for t in np.linspace(0, 1, n+1)[1:])
    return np.array(result)


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1000, 750), "#b8d5a4")
    d = ImageDraw.Draw(image)
    d.rectangle((440, 0, 560, 749), fill="#80c9ea")
    d.rectangle((410, 355, 590, 395), fill="#ad8757")
    d.rectangle((760, 120, 840, 180), fill="#9c6553")
    intended = np.array([[22., 31.], [38., 37.5], [62., 37.5], [72., 44.]])
    d.line([tuple(p*10) for p in intended], fill=(225, 20, 35), width=7)
    image.save(OUT / "red_route_input.png")
    route = extract_route(OUT / "red_route_input.png", save_mask=OUT / "red_mask.png")
    dump(OUT / "route.json", {"units":"meters", "world_size_m":WORLD.tolist(),
        "origin":"top_left", "image_x_to_world":"X", "image_y_to_world":"Y", "start":"left",
        "source":"synthetic red pen fixture; not a real user drawing", "points_m":route.tolist(),
        "waypoints_m":resample(route).tolist(), "restriction":"single x-monotone connected red stroke"})
    dump(OUT / "reward_presets.json", PRESETS)
    base = json.loads((PROJECT.parent / "Content/Scenes/baseline.json").read_text())
    for name, entity, axis, size in [("rl_broken", "river_1", 0, 26.), ("rl_narrow", "bridge_1", 1, 1.4)]:
        fixture = json.loads(json.dumps(base))
        fixture.update(scene_revision=2, base_revision=1)
        next(e for e in fixture["entities"] if e["id"] == entity)["size_m"][axis] = size
        dump(PROJECT.parent / f"Content/Scenes/{name}.json", fixture)
    fig, ax = plt.subplots(figsize=(12, 5))
    background(ax)
    ax.plot(*intended.T, "r--", lw=4, alpha=.4, label="drawn stroke centre")
    ax.plot(*route.T, "k.-", label="extracted route (metres)")
    wp = resample(route)
    ax.scatter(*wp.T, s=16, color="yellow", label="ordered checkpoints")
    ax.legend(loc="upper left"); ax.set_title("Red stroke -> ordered route; explicit 100 x 75 m scale")
    fig.tight_layout(); fig.savefig(OUT / "route_extraction.png", dpi=150); plt.close(fig)
    return route


class UnrealTransport:
    def __init__(self, output_dir=None):
        log_dir = Path(output_dir) if output_dir is not None else OUT
        log_dir.mkdir(parents=True, exist_ok=True)
        self.server = socket.socket()
        self.server.bind(("127.0.0.1", 0)); self.server.listen(1); self.server.settimeout(90)
        port = self.server.getsockname()[1]
        self.log = open(log_dir / "engine_stdout.log", "w", encoding="utf-8")
        self.command = [str(ENGINE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-NullRHI",
            "-unattended", "-nosound", "-nop4", "-nosplash", "-NoVSync", "-benchmark", "-fps=30",
            f"-SketchRLPort={port}", f"-abslog={log_dir / 'engine.log'}"]
        print("ENGINE COMMAND:", subprocess.list2cmdline(self.command), flush=True)
        t = timeit.default_timer()
        env = os.environ.copy()
        if not env.get("UE-LocalDataCachePath"):
            cache = ROOT / "runtime" / "ue_ddc"
            cache.mkdir(parents=True, exist_ok=True)
            env["UE-LocalDataCachePath"] = str(cache)
        self.process = subprocess.Popen(self.command, stdout=self.log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW, env=env)
        try:
            self.conn, _ = self.server.accept()
        except Exception:
            self.process.terminate(); self.process.wait(timeout=15); self.log.close(); self.server.close()
            raise
        self.conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.conn.settimeout(60)
        self.reader = self.conn.makefile("rb")
        self.state = self.receive()
        self.startup_s = timeit.default_timer()-t
        print(f"Unreal connected in {self.startup_s:.3f}s; initial state={self.state}", flush=True)

    def receive(self):
        raw = self.reader.readline(16385)
        if not raw or not raw.endswith(b"\n"): raise RuntimeError("Unreal disconnected or invalid framing")
        return json.loads(raw)

    def request(self, cmd):
        self.conn.sendall((json.dumps(cmd, allow_nan=False)+"\n").encode())
        self.state = self.receive()
        return self.state

    def close(self):
        try: self.conn.sendall(b'{"op":"close"}\n')
        except OSError: pass
        self.reader.close(); self.conn.close(); self.server.close()
        try: self.process.wait(timeout=15)
        except subprocess.TimeoutExpired: self.process.terminate(); self.process.wait(timeout=10)
        self.log.close()


def distance_to_path(p, points):
    a, b = points[:-1], points[1:]
    delta = b-a
    t = np.clip(np.sum((p-a)*delta, axis=1) / np.maximum(np.sum(delta*delta, axis=1), 1e-9), 0, 1)
    return float(np.min(np.linalg.norm(p-(a+t[:, None]*delta), axis=1)))


class RouteEnv(gym.Env):
    metadata = {"render_modes": []}
    def __init__(self, transport, route, preset="balanced"):
        super().__init__()
        self.transport = transport; self.base_route = route.copy(); self.route = route.copy()
        self.action_space = gym.spaces.Box(-1., 1., (2,), dtype=np.float32)
        self.observation_space = gym.spaces.Box(-10., 10., (15,), dtype=np.float32)
        self.weights = PRESETS[preset]; self.preset = preset
        self.training = False; self.scene = "baseline.json"; self.test_route = None
        self.total_engine_steps = 0
        self.frames_per_action = getattr(transport, "frames_per_action", 4)
        self.engine_hz = getattr(transport, "engine_hz", 30)

    def obs(self, state):
        p = np.array(state["position"][:2])
        following = self.waypoints[min(self.index+1, len(self.waypoints)-1)]
        return np.clip(np.r_[
            (self.waypoints[self.index]-p)/10, (following-p)/10,
            np.array(state["velocity"][:2])/5, float(state["grounded"]), state["supports"]
        ], -10, 10).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.route = (self.test_route if self.test_route is not None else self.base_route).copy()
        if self.training:
            self.route[0, 1] += self.np_random.uniform(-3, 3)
            self.route[-1, 1] += self.np_random.uniform(-3, 3)
        self.waypoints = resample(self.route)
        self.index = 1; self.steps = 0; self.episode_return = 0.; self.deviations = []; self.trace = []
        self.start = self.route[0]+self.np_random.uniform(-.4, .4, 2)
        self.state = self.transport.request(dict(op="reset", x=float(self.start[0]), y=float(self.start[1]), scene=self.scene))
        if not self.state["grounded"]: raise RuntimeError(f"Reset did not settle on ground: {self.state}")
        self.previous_distance = np.linalg.norm(self.waypoints[self.index]-np.array(self.state["position"][:2]))
        self.initial_frame = self.state["frame"]
        self.trace.append(self.state)
        return self.obs(self.state), {}

    def step(self, action):
        a = np.asarray(action, dtype=float)
        if a.shape != (2,) or not np.all(np.isfinite(a)): raise ValueError("Invalid action")
        old_frame = self.state["frame"]
        self.state = self.transport.request(dict(op="action", x=float(a[0]), y=float(a[1])))
        if self.state["frame"]-old_frame != self.frames_per_action: raise RuntimeError("Physics frame/action contract broken")
        self.total_engine_steps += 1
        self.steps += 1
        self.trace.append({**self.state, "action":a.tolist()})
        p = np.array(self.state["position"][:2]); w = self.weights
        dist = np.linalg.norm(self.waypoints[self.index]-p)
        dev = distance_to_path(p, self.route); self.deviations.append(dev)
        reward = w["progress"]*(self.previous_distance-dist)-w["time"]-w["deviation"]*dev
        success = False
        if dist < 1.25:
            reward += w["waypoint"]
            if self.index == len(self.waypoints)-1:
                success = True; reward += w["success"]
            else: self.index += 1
        self.previous_distance = np.linalg.norm(self.waypoints[self.index]-p)
        fell = self.state["position"][2] < -.5
        if fell: reward -= w["fall"]
        terminated = bool(success or fell)
        truncated = self.steps >= 300 and not terminated
        self.episode_return += reward
        info = dict(success=success, fell=fell, checkpoints=self.index, steps=self.steps,
            mean_deviation_m=float(np.mean(self.deviations)), max_deviation_m=float(np.max(self.deviations)),
            simulation_s=(self.state["frame"]-self.initial_frame)/self.engine_hz,
            result="success" if success else "fall" if fell else "timeout" if truncated else "running")
        if terminated or truncated: info["episode"] = dict(r=self.episode_return, l=self.steps)
        return self.obs(self.state), float(reward), terminated, truncated, info


class Progress(BaseCallback):
    def __init__(self, total):
        super().__init__(); self.total=total; self.episodes=[]; self.samples=[]
    def _on_training_start(self):
        self.bar=tqdm(total=self.total, desc="PPO / real Unreal steps", unit="step", mininterval=3, file=sys.stdout)
        self.start=timeit.default_timer()
    def _on_step(self):
        self.bar.update(1)
        for info in self.locals["infos"]:
            if "episode" in info:
                row={k:v for k,v in info.items() if k not in ("terminal_observation", "TimeLimit.truncated")}
                row["training_step"]=self.num_timesteps
                self.episodes.append(row)
        if self.num_timesteps%2048==0:
            recent=self.episodes[-20:]
            success=float(np.mean([e["success"] for e in recent])) if recent else 0.
            elapsed=timeit.default_timer()-self.start
            row=dict(step=self.num_timesteps, elapsed_s=elapsed, recent_success=success,
                episodes=len(self.episodes), steps_per_wall_s=self.num_timesteps/elapsed)
            self.samples.append(row)
            tqdm.write("PROGRESS "+json.dumps(row))
            dump(OUT/"training_live.json", dict(samples=self.samples, episodes=self.episodes))
        return True
    def _on_training_end(self):
        self.bar.close()
        dump(OUT/"training_live.json", dict(samples=self.samples, episodes=self.episodes))


def evaluate(env, model, name, scene, episodes=10, route=None):
    env.training=False; env.scene=scene; env.test_route=route
    rows=[]; rng=np.random.default_rng(987)
    for i in tqdm(range(episodes), desc=f"Evaluate {name}/{scene}", unit="episode", mininterval=2, file=sys.stdout):
        obs,_=env.reset(seed=1000+i)
        start=timeit.default_timer()
        while True:
            if name=="random": action=rng.uniform(-1, 1, 2)
            elif name=="scripted_reference":
                d=obs[:2]; action=d/max(np.linalg.norm(d), .05)
            else: action=model.predict(obs, deterministic=True)[0]
            obs,r,terminated,truncated,info=env.step(action)
            if terminated or truncated: break
        rows.append(dict(policy=name, scene=scene, evaluation_episode=i, seed=1000+i, wall_s=timeit.default_timer()-start,
            **info, trace=env.trace, route_m=env.route.tolist()))
    env.test_route=None
    print(f"EVAL {name} / {scene}: success={sum(r['success'] for r in rows)}/{episodes}, "
        f"falls={sum(r['fell'] for r in rows)}, mean steps={np.mean([r['steps'] for r in rows]):.1f}", flush=True)
    return rows


def report(summary, rows, callback):
    dump(OUT/"summary.json", summary); dump(OUT/"evaluation.json", rows)
    fig, axes=plt.subplots(2, 2, figsize=(15, 10))
    groups=[("untrained", "baseline.json"), ("trained", "baseline.json"),
            ("trained", "rl_narrow.json"), ("trained", "rl_broken.json")]
    for ax,(name,scene) in zip(axes.ravel(), groups):
        background(ax, scene)
        selected=[r for r in rows if r["policy"]==name and r["scene"]==scene]
        route=np.array(selected[0]["route_m"])
        ax.plot(*route.T, "r--", lw=2, label="red reference route")
        for i,r in enumerate(selected):
            p=np.array([s["position"] for s in r["trace"]])
            ax.plot(p[:,0], p[:,1], alpha=.65, lw=1.5, color="#16482c" if r["success"] else "#6c2880")
            ax.scatter(p[-1,0],p[-1,1],marker="o" if r["success"] else "x", color="black",s=30)
        ax.set_title(f"{name} / {scene}: {sum(r['success'] for r in selected)}/{len(selected)} success")
        ax.legend(loc="upper left")
    fig.suptitle("Measured trajectories from actual Unreal CharacterMovement; no jump action")
    fig.tight_layout(); fig.savefig(OUT/"evaluation_paths.png", dpi=150); plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4))
    samples=callback.samples
    axes[0].plot([s["step"] for s in samples],[s["recent_success"] for s in samples],".-")
    axes[0].set(xlabel="Actual Unreal action steps",ylabel="Success / recent 20 training episodes",ylim=(-.05,1.05))
    episodes=callback.episodes
    axes[1].plot([e["training_step"] for e in episodes],[e["episode"]["r"] for e in episodes],alpha=.6)
    axes[1].set(xlabel="Training step",ylabel="Training episode reward")
    fig.tight_layout(); fig.savefig(OUT/"learning.png",dpi=150); plt.close(fig)
    def embedded(name):
        return f'<img src="data:image/png;base64,{base64.b64encode((OUT/name).read_bytes()).decode()}">'
    body="""<!doctype html><html lang="tr"><meta charset="utf-8"><title>Kırmızı Rota / Unreal RL Pilotu</title>
    <style>body{font:17px system-ui;max-width:1200px;margin:32px auto;padding:0 20px;background:#f5f6f8;color:#192635}
    img{width:100%;background:white;border-radius:12px}pre{white-space:pre-wrap;background:#e3e8ee;padding:20px}
    table{border-collapse:collapse;width:100%;background:white}td,th{padding:12px;border:1px solid #ccd2da}</style>
    <h1>Kırmızı rota → gerçek Unreal fiziği → PPO</h1>
    <p>Kontrollü sentetik kırmızı çizgi kullanıldı. Görsel model çağrısı yok. Policy, iki eksende hareket komutu üretiyor;
    konum, hız, zemin teması ve sekiz zemin sensörü Unreal'dan geliyor. Her aksiyon 4 × 1/30 saniyelik fizik adımıdır.
    Zıplama bu pilotta kapalı. Tek eğitim tohumu; genel başarı veya yolun imkânsızlığı iddiası değildir.</p>"""
    body+='<p><a href="../rl_obstacle/RESULTS.html">Devam deneyi: rota üzerinde engel ve kontrolcü karşılaştırması</a></p>'
    body+=embedded("route_extraction.png")+"<h2>Ölçülen sonuçlar</h2><table><tr><th>Politika</th><th>Sahne</th><th>Başarı</th><th>Düşme</th><th>Ort. süre (sim.)</th></tr>"
    for group in summary["evaluation"]:
        body+="<tr>"+"".join(f"<td>{html.escape(str(group[k]))}</td>" for k in ("policy","scene","success","falls","mean_simulation_s"))+"</tr>"
    scripted=next(g for g in summary["evaluation"] if g["policy"]=="scripted_reference")
    trained=next(g for g in summary["evaluation"] if g["policy"]=="trained" and g["scene"]=="baseline.json")
    body+="</table><p><strong>Karşılaştırma:</strong> Basit rota kontrolcüsü de normal sahneyi tamamladı. "
    body+=f"Ortalama rota sapması kontrolcüde {scripted['mean_deviation_m']:.3f} m, PPO'da {trained['mean_deviation_m']:.3f} m. "
    body+="Bu deney RL entegrasyonunu ve öğrenmeyi gösteriyor; basit rota takibine üstünlük göstermiyor.</p>"
    body+=embedded("evaluation_paths.png")+embedded("learning.png")
    replay=[]
    for name,scene in dict.fromkeys((r["policy"],r["scene"]) for r in rows):
        replay.append(next(r for r in rows if r["policy"]==name and r["scene"]==scene))
    body+='''<h2>Kaydedilmiş Unreal denemelerini oynat</h2>
    <p>Bu görünüm canlı simülasyon değil, motorun kaydettiği gerçek konumların tekrar oynatımıdır.
    Her gruptan ilk deneme gösterilir. Kırmızı: istenen rota; mor: gerçekleşen yol; siyah: karakter.</p>
    <select id="trial"></select> <button id="play">Oynat / durdur</button>
    <input id="frame" type="range" min="0" value="0" style="width:100%"><p id="state"></p>
    <canvas id="replay" width="1100" height="550" style="width:100%;background:#b8d5a4"></canvas>'''
    body+='<script>const trials='+json.dumps(replay,allow_nan=False)+''';
    const choice=document.getElementById('trial'),slider=document.getElementById('frame');
    const canvas=document.getElementById('replay'),ctx=canvas.getContext('2d');
    const tx=x=>(x-15)/65*1100,ty=y=>(y-23)/29*550;
    let playing=false;
    trials.forEach((r,i)=>{const o=document.createElement('option');o.value=i;
      o.textContent=r.policy+' / '+r.scene+' / '+r.result;choice.appendChild(o)});
    function rect(x,y,w,h,color){ctx.fillStyle=color;ctx.fillRect(tx(x),ty(y),w/65*1100,h/29*550)}
    function path(points,color,dashed){ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=3;
      ctx.setLineDash(dashed?[10,7]:[]);points.forEach((p,i)=>i?ctx.lineTo(tx(p[0]),ty(p[1])):ctx.moveTo(tx(p[0]),ty(p[1])));ctx.stroke()}
    function draw(){const r=trials[choice.value||0];slider.max=r.trace.length-1;
      const n=Math.min(+slider.value,r.trace.length-1),s=r.trace[n];
      ctx.clearRect(0,0,1100,550);rect(15,23,65,29,'#b8d5a4');
      const width=r.scene==='rl_broken.json'?26:12,bw=r.scene==='rl_narrow.json'?1.4:4;
      rect(50-width/2,23,width,29,'#80c9ea');rect(41,37.5-bw/2,18,bw,'#ad8757');
      path(r.route_m,'#d21b32',true);path(r.trace.slice(0,n+1).map(s=>s.position),'#702c90',false);
      ctx.beginPath();ctx.fillStyle='black';ctx.arc(tx(s.position[0]),ty(s.position[1]),7,0,2*Math.PI);ctx.fill();
      document.getElementById('state').textContent='Kare '+n+'/'+(r.trace.length-1)+' | simülasyon '+
        ((s.frame-r.trace[0].frame)/30).toFixed(2)+' s | XYZ (m): '+s.position.map(v=>v.toFixed(2)).join(', ')+
        ' | yerde: '+s.grounded+' | sonuç: '+(n===r.trace.length-1?r.result:'devam ediyor');}
    choice.onchange=()=>{slider.value=0;playing=false;draw()};slider.oninput=draw;
    document.getElementById('play').onclick=()=>{if(+slider.value>=+slider.max)slider.value=0;playing=!playing};
    setInterval(()=>{if(playing){slider.value=Math.min(+slider.value+1,+slider.max);if(+slider.value>=+slider.max)playing=false;draw()}},40);
    draw();</script>'''
    body+="<h2>Süreler ve tekrar bilgisi</h2><pre>"+html.escape(json.dumps(summary,indent=2,ensure_ascii=False))+"</pre>"
    body+="""<h2>Yorum sınırları</h2><p>Dar/kopuk sahneler eğitime dahil edilmedi. Yeni rota testi aynı dünyada sınırlı bir rota değişikliğidir.
    Eğitimde başlangıç ve bitiş Y konumları değiştirildi. Test başlangıçları eşleştirilmiş tohumlarla küçük miktarda değişir.
    Rastgele ve eğitimsiz kontroller başarı karşılaştırması içindir; basit hedef kontrolcüsü ayrı bir referanstır.
    Ödül ayarları dosyada üç profil olarak tanımlıdır; bu koşu yalnız seçilen profili eğitir. Profil değiştirmek otomatik politika değişimi değildir.
    Genel kullanıcı arayüzü, serbest biçimli çizgi, zıplama, paketlenmiş oyun ve çoklu eğitim tohumu henüz sınanmadı.</p>
    <p>Kaynaklar: <a href="https://stable-baselines3.readthedocs.io/en/master/guide/custom_env.html">Gymnasium ortam bağlantısı</a>,
    <a href="https://stable-baselines3.readthedocs.io/en/master/modules/ppo.html">PPO uygulaması</a>.</p></html>"""
    (HERE/"RESULTS.html").write_text(body,encoding="utf-8")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--steps",type=int,default=65536)
    parser.add_argument("--episodes",type=int,default=10)
    parser.add_argument("--preset",choices=PRESETS,default="balanced")
    parser.add_argument("--smoke",action="store_true")
    parser.add_argument("--report-only",action="store_true",help="Offline report from saved real observations; no engine or training")
    args=parser.parse_args()
    if args.report_only:
        summary=json.loads((OUT/"summary.json").read_text(encoding="utf-8"))
        rows=json.loads((OUT/"evaluation.json").read_text(encoding="utf-8"))
        live=json.loads((OUT/"training_live.json").read_text(encoding="utf-8"))
        report(summary,rows,SimpleNamespace(**live)); print(HERE/"RESULTS.html"); return
    total_start=timeit.default_timer(); route=prepare()
    torch.set_num_threads(2)
    transport=UnrealTransport(); env=RouteEnv(transport,route,args.preset)
    try:
        check_start=timeit.default_timer()
        check_env(env, warn=True)
        env.reset(seed=42)
        before=env.state.copy()
        for _ in range(10): env.step(np.array([1.,0.],dtype=np.float32))
        displacement=env.state["position"][0]-before["position"][0]
        assert displacement>3, ("Character did not move",displacement)
        sanity=dict(gymnasium_check="passed", ten_action_x_displacement_m=displacement,
            frames=env.state["frame"]-before["frame"], wall_s=timeit.default_timer()-check_start)
        dump(OUT/"sanity.json",sanity); print("PHYSICS SANITY:",sanity,flush=True)
        if args.smoke: return
        model=PPO("MlpPolicy",env,seed=7,device="cpu",n_steps=1024,batch_size=128,n_epochs=8,
            learning_rate=3e-4,gamma=.99,gae_lambda=.95,ent_coef=.01,policy_kwargs=dict(net_arch=[64,64]),verbose=0)
        rows=[]
        rows+=evaluate(env,None,"random","baseline.json",args.episodes)
        rows+=evaluate(env,model,"untrained","baseline.json",args.episodes)
        rows+=evaluate(env,None,"scripted_reference","baseline.json",args.episodes)
        env.training=True; env.scene="baseline.json"
        model.set_logger(configure(str(OUT/"ppo"),["csv"]))
        callback=Progress(args.steps)
        start=timeit.default_timer()
        model.learn(total_timesteps=args.steps,callback=callback)
        train_s=timeit.default_timer()-start
        model.save(OUT/"policy")
        # A separate loaded checkpoint drives all final tests.
        loaded=PPO.load(OUT/"policy",device="cpu")
        evaluation_start=timeit.default_timer()
        for scene in ["baseline.json","rl_narrow.json","rl_broken.json"]:
            rows+=evaluate(env,loaded,"trained",scene,args.episodes)
        changed=route.copy(); changed[0,1]-=5; changed[-1,1]+=4
        rows+=evaluate(env,loaded,"trained_new_route","baseline.json",args.episodes,changed)
        eval_s=timeit.default_timer()-evaluation_start
        groups=[]
        for name,scene in dict.fromkeys((r["policy"],r["scene"]) for r in rows):
            selected=[r for r in rows if r["policy"]==name and r["scene"]==scene]
            groups.append(dict(policy=name,scene=scene,episodes=len(selected),
                success=f"{sum(r['success'] for r in selected)}/{len(selected)}",falls=sum(r["fell"] for r in selected),
                mean_simulation_s=round(float(np.mean([r["simulation_s"] for r in selected])),3),
                mean_deviation_m=float(np.mean([r["mean_deviation_m"] for r in selected]))))
        summary=dict(sanity=sanity, training_steps=model.num_timesteps,training_s=train_s,
            training_steps_per_wall_s=model.num_timesteps/train_s,engine_startup_s=transport.startup_s,
            final_evaluation_s=eval_s,elapsed_before_report_s=timeit.default_timer()-total_start,
            preset=args.preset,reward_weights=PRESETS[args.preset],seed=7,physics_fps=30,frames_per_action=4,
            evaluation=groups,python=platform.python_version(),torch=torch.__version__,
            policy_sha256=hashlib.sha256((OUT/"policy.zip").read_bytes()).hexdigest(),
            engine_command=transport.command,controller="trained PPO MLP; actual Unreal CharacterMovement")
        report(summary,rows,callback)
        print("FINAL SUMMARY\n"+json.dumps(summary,indent=2),flush=True)
        print(f"HTML: {HERE/'RESULTS.html'}",flush=True)
    finally:
        transport.close()


if __name__=="__main__": main()
