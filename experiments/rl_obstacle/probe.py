"""Frozen-policy obstacle test. Runs actual Unreal; no new learning or fake physics."""
from __future__ import annotations
import argparse
import base64
import hashlib
import html
import json
import sys
import timeit
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import torch
from stable_baselines3 import PPO
from tqdm import tqdm

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"experiments/rl_path"))
from pilot import UnrealTransport, RouteEnv, background, dump, resample

OUT=HERE/"artifacts"
OLD=ROOT/"experiments/rl_path/artifacts"
POLICY=OLD/"policy.zip"
SCENES={
    "rl_obstacle_off.json":dict(center=[33.3,44.,0.],size=[1.2,2.,2.],on_route=False),
    "rl_obstacle_on.json":dict(center=[33.3,35.6,0.],size=[1.2,2.,2.],on_route=True),
    "rl_obstacle_wide.json":dict(center=[33.3,35.6,0.],size=[1.2,4.,2.],on_route=True),
}
CONTROLLERS=["frozen_ppo","scripted_reference","oracle_detour"]


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    baseline=json.loads((ROOT/"unreal/SketchWorld/Content/Scenes/baseline.json").read_text())
    for scene,cfg in SCENES.items():
        fixture=json.loads(json.dumps(baseline))
        fixture.update(scene_revision=2,base_revision=1)
        fixture["entities"].append(dict(id="obstacle_1",type="house",center_m=cfg["center"],size_m=cfg["size"],
            material_type="stone",drawing_color="gray",description="Existing solid house body used as a test obstacle; not a new semantic entity type."))
        dump(ROOT/"unreal/SketchWorld/Content/Scenes"/scene,fixture)
    route=np.array(json.loads((OLD/"route.json").read_text())["points_m"])
    dump(OUT/"design.json",dict(scenes=SCENES,controllers=CONTROLLERS,route_m=route.tolist(),
        reward="unchanged balanced profile; no training",checkpoint_radius_m=1.25,
        policy_observations="same original 15 floats; forward ray/floor telemetry is diagnostic only",
        oracle="Hand-authored geometry-aware detour verifies feasibility; not a learned/planning baseline",
        ordered_checkpoints="Original route checkpoints unchanged for every controller, including oracle"))
    return route


class OracleDetour:
    def __init__(self,cfg):
        self.cfg=cfg; self.phase=0
    def action(self,env,obs):
        p=np.array(env.state["position"][:2]); c=self.cfg["center"]; s=self.cfg["size"]
        left=c[0]-s[0]/2; right=c[0]+s[0]/2; bottom=c[1]+s[1]/2
        # Trigger only after the checkpoint before the obstacle was completed.
        if self.cfg["on_route"] and env.waypoints[env.index,0]>left and self.phase<2:
            targets=[np.array([left-1.2,bottom+.9]), np.array([right+1.2,bottom+.9])]
            if np.linalg.norm(targets[self.phase]-p)<.55: self.phase+=1
            if self.phase<2:
                d=targets[self.phase]-p
                return d/max(np.linalg.norm(d),.9)
        d=obs[:2]
        return d/max(np.linalg.norm(d),.05)


def evaluate(env,model,name,scene,episodes,seed_start):
    env.scene=scene; env.training=False
    rows=[]; start=timeit.default_timer()
    cfg=SCENES[scene]
    for ep in tqdm(range(episodes),desc=f"{name}/{scene}",unit="episode",file=sys.stdout,mininterval=2):
        obs,_=env.reset(seed=seed_start+ep)
        oracle=OracleDetour(cfg)
        begin=timeit.default_timer()
        still=0; longest_still=0
        while True:
            if name=="frozen_ppo": action=model.predict(obs,deterministic=True)[0]
            elif name=="scripted_reference":
                d=obs[:2]; action=d/max(np.linalg.norm(d),.05)
            else: action=oracle.action(env,obs)
            p=np.array(env.state["position"][:2])
            obs,_,done,truncated,info=env.step(action)
            moved=np.linalg.norm(np.array(env.state["position"][:2])-p)
            still=still+1 if moved<.02 and np.linalg.norm(action)>.5 else 0
            longest_still=max(longest_still,still)
            if done or truncated: break
        contacts=[s for s in env.trace if s["forward_obstacle_id"]=="obstacle_1"]
        sim_s=env.trace[-1]["simulation_time_s"]-env.trace[0]["simulation_time_s"]
        row=dict(controller=name,scene=scene,seed=seed_start+ep,trial=ep,**info,wall_s=timeit.default_timer()-begin,
            measured_simulation_s=sim_s,blocked_command_s=longest_still*4/30,
            obstacle_ray_hits=len(contacts),minimum_obstacle_distance_m=min((s["forward_obstacle_distance_m"] for s in contacts),default=None),
            touched_bridge=any(s["grounded"] and s["floor_source_id"]=="bridge_1" for s in env.trace),
            trace=env.trace,route_m=env.route.tolist())
        rows.append(row)
        dump(OUT/"live.json",dict(controller=name,scene=scene,completed=ep+1,total=episodes,
            elapsed_s=timeit.default_timer()-start,success=sum(r["success"] for r in rows)))
    print(f"RESULT {name}/{scene}: {sum(r['success'] for r in rows)}/{episodes} success, "
          f"{sum(r['result']=='timeout' for r in rows)} timeout, "
          f"mean commanded-but-still {np.mean([r['blocked_command_s'] for r in rows]):.2f} sim s, "
          f"wall {timeit.default_timer()-start:.3f}s",flush=True)
    return rows


def aggregate(rows):
    result=[]
    for scene in SCENES:
        for name in CONTROLLERS:
            group=[r for r in rows if r["scene"]==scene and r["controller"]==name]
            result.append(dict(scene=scene,controller=name,trials=len(group),success=sum(r["success"] for r in group),
                timeouts=sum(r["result"]=="timeout" for r in group),falls=sum(r["fell"] for r in group),
                mean_simulation_s=float(np.mean([r["measured_simulation_s"] for r in group])),
                mean_deviation_m=float(np.mean([r["mean_deviation_m"] for r in group])),
                mean_blocked_command_s=float(np.mean([r["blocked_command_s"] for r in group])),
                obstacle_hit_trials=sum(r["obstacle_ray_hits"]>0 for r in group),
                bridge_contact_trials=sum(r["touched_bridge"] for r in group),wall_s=sum(r["wall_s"] for r in group)))
    return result


def report(summary,rows):
    fig,axes=plt.subplots(3,3,figsize=(16,12))
    for i,(scene,cfg) in enumerate(SCENES.items()):
        for j,name in enumerate(CONTROLLERS):
            ax=axes[i,j]; background(ax)
            x,y,_=cfg["center"]; sx,sy,_=cfg["size"]
            ax.add_patch(Rectangle((x-sx/2,y-sy/2),sx,sy,color="#505866",label="solid obstacle"))
            selected=[r for r in rows if r["scene"]==scene and r["controller"]==name]
            route=np.array(selected[0]["route_m"])
            ax.plot(*route.T,"r--",lw=1.5,label="original route")
            for r in selected:
                p=np.array([s["position"] for s in r["trace"]])
                ax.plot(p[:,0],p[:,1],lw=1,alpha=.7,color="#16482c" if r["success"] else "#762c90")
                ax.plot(*p[-1,:2],marker="o" if r["success"] else "x",color="black",ms=4)
            ax.set_title(f"{name}\n{scene}: {sum(r['success'] for r in selected)}/{len(selected)}")
    fig.suptitle("Frozen PPO vs waypoint controller vs privileged feasibility check / real Unreal")
    fig.tight_layout(); fig.savefig(OUT/"obstacle_paths.png",dpi=140); plt.close(fig)
    # Zoom makes collision stoppage and the verified detour visible.
    fig,axes=plt.subplots(1,2,figsize=(13,5))
    for ax,scene in zip(axes,list(SCENES)[1:]):
        cfg=SCENES[scene]; background(ax)
        x,y,_=cfg["center"]; sx,sy,_=cfg["size"]
        ax.add_patch(Rectangle((x-sx/2,y-sy/2),sx,sy,color="#505866"))
        ax.add_patch(Rectangle((x-sx/2-.34,y-sy/2-.34),sx+.68,sy+.68,fill=False,ls=":",color="gray",label="capsule clearance"))
        for name,color in zip(CONTROLLERS,["#702c90","#e29415","#154f42"]):
            r=next(r for r in rows if r["scene"]==scene and r["controller"]==name)
            p=np.array([s["position"] for s in r["trace"]])
            ax.plot(p[:,0],p[:,1],color=color,label=name)
            ax.scatter(*p[-1,:2],color=color,marker="x",s=45)
        ax.plot(*np.array(rows[0]["route_m"]).T,"r--",alpha=.5,label="original route")
        ax.set(xlim=(29,39),ylim=(41,31),title=scene); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(OUT/"obstacle_closeup.png",dpi=160); plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(14,4))
    for scene,color in zip(SCENES,["#176a40","#742d91","#e29415"]):
        r=next(r for r in rows if r["scene"]==scene and r["controller"]=="frozen_ppo")
        times=np.array([s["simulation_time_s"]-r["trace"][0]["simulation_time_s"] for s in r["trace"]])
        xyz=np.array([s["position"] for s in r["trace"]]); velocity=np.array([s["velocity"] for s in r["trace"]])
        for ax,data,label in zip(axes,[xyz[:,0],xyz[:,1],velocity[:,0]],["World X (m)","World Y (m)","X velocity (m/s)"]):
            ax.plot(times,data,label=scene,color=color); ax.set(xlim=(1.5,5.5),xlabel="Measured simulation time (s)",ylabel=label); ax.grid(alpha=.2)
    axes[0].legend(fontsize=7)
    fig.suptitle("First PPO trial: physical contact stops X motion; small obstacle permits sideways progress")
    fig.tight_layout(); fig.savefig(OUT/"obstacle_diagnostics.png",dpi=150); plt.close(fig)
    body='''<!doctype html><html lang="tr"><meta charset="utf-8"><title>Rota Üzerindeki Engel / RL Testi</title>
    <style>body{font:17px system-ui;max-width:1250px;margin:35px auto;padding:0 20px;color:#17283a;background:#f3f5f8}
    img{width:100%;background:white}table{border-collapse:collapse;width:100%}td,th{padding:9px;border:1px solid #bac5d0}
    pre{white-space:pre-wrap;background:#e1e7ed;padding:18px}</style><h1>Kırmızı rotanın üzerine engel koyduk</h1>
    <p>Mevcut PPO checkpoint'i donduruldu; ek eğitim yapılmadı. Aynı kırmızı rota, aynı kontrol noktaları,
    aynı karakter fiziği, aynı 40 saniyelik simülasyon bütçesi ve eşleştirilmiş başlangıç tohumları kullanıldı.
    Engel, mevcut house nesnesinin fiziksel gövdesidir. Tam Unreal fizik simülasyonu çalıştı; görüntü render edilmedi.</p>
    <p>Oracle detour, engel geometrisini önceden bilen elle yazılmış bir doğrulayıcıdır. RL'ye karşı adil bir rakip değildir;
    aynı orijinal kontrol noktalarının engel çevresinden tamamlanabildiğini doğrular.</p>
    <table><tr><th>Sahne</th><th>Kontrolcü</th><th>Başarı</th><th>Zaman aşımı</th><th>Ort. hareketsiz komut (sim. s)</th><th>Ort. rota sapması (m)</th></tr>'''
    for g in summary["groups"]:
        body+="<tr>"+"".join(f"<td>{html.escape(str(v))}</td>" for v in [g["scene"],g["controller"],f"{g['success']}/{g['trials']}",g["timeouts"],round(g["mean_blocked_command_s"],2),round(g["mean_deviation_m"],3)])+"</tr>"
    body+="</table>"
    for name in ["obstacle_paths.png","obstacle_closeup.png","obstacle_diagnostics.png"]:
        body+='<img src="data:image/png;base64,'+base64.b64encode((OUT/name).read_bytes()).decode()+'">'
    body+='''<h2>Sonucu nasıl yorumluyoruz?</h2><p>Küçük engelde PPO 10/10, basit rota kontrolcüsü 0/10 aldı.
    Geniş engelde ikisi de 0/10 kaldı; elle tanımlanmış detour kontrolü iki engelde de 10/10 tamamladı.
    PPO'nun ilk küçük-engel kaydında X ≈ 32,359 m konumunda ileri hız sıfıra düşerken Y değişmeye devam etti;
    karakter engelin yanından kayarak çıktı. Bu, çarpışma sonrası hareketle uyumludur; açık bir engel algısı veya
    genel engelden kaçınma becerisi kanıtı değildir. Mevcut politika engel içeren sahnelerde eğitilmedi.</p>
    <h2>Ne ölçtük?</h2><p>Yatay teşhis ışını engel kimliğini ve mesafesini kaydetti;
    bu bilgiler eski politikanın 15 girdisine eklenmedi. Zemin sensörleri duvar algılayıcısı değildir.
    Hareketsiz komut süresi, hareket komutu verilirken aksiyon başına XY hareketinin 2 cm altında kaldığı
    en uzun kesintisiz süredir. Bu bir takılma ölçüsüdür; tek başına çarpışma kanıtı değildir.
    Işın sonuçları, fiziksel konum ve ayrı detour denemeleri birlikte değerlendirilir.</p>
    <p>Özgün rotadaki hedefler engelin içine taşınmadı; oracle dahil herkes aynı sıralı hedefleri tamamlamak zorunda.
    Başarısızlık, bu dondurulmuş politikanın bu sahnelerdeki sonucudur. Eğitilmiş bir engelden kaçınma yeteneği veya
    RL'nin genel üstünlüğü/başarısızlığı hakkında sonuç çıkarılmaz. Yeni eğitim, NavMesh ve zıplama denenmedi.</p>
    <h2>Süre ve yeniden üretim bilgisi</h2><pre>'''+html.escape(json.dumps(summary,indent=2,ensure_ascii=False))+"</pre></html>"
    (HERE/"RESULTS.html").write_text(body,encoding="utf-8")


def validate(summary,rows):
    assert summary["checkpoint_sha256_before"]==summary["checkpoint_sha256_after"]
    assert summary["checkpoint_sha256_after"]==hashlib.sha256(POLICY.read_bytes()).hexdigest()
    original_route=np.array(json.loads((OLD/"route.json").read_text())["points_m"])
    waypoints=resample(original_route)
    minimum_clearance=float("inf"); measured_states=0
    for scene in SCENES:
        groups=[[r for r in rows if r["scene"]==scene and r["controller"]==c] for c in CONTROLLERS]
        for paired in zip(*groups):
            assert len({r["seed"] for r in paired})==1
            assert all(np.allclose(r["trace"][0]["position"],paired[0]["trace"][0]["position"],atol=1e-5) for r in paired)
        for row in sum(groups,[]):
            assert row["trace"][0]["grounded"]
            assert np.array_equal(np.array(row["route_m"]),original_route)
            assert row["steps"]<=300
            assert len(row["trace"])==row["steps"]+1
            cfg=SCENES[scene]
            center=np.array(cfg["center"][:2]); half=np.array(cfg["size"][:2])/2
            positions=np.array([s["position"][:2] for s in row["trace"]])
            distances=np.linalg.norm(np.maximum(np.abs(positions-center)-half,0),axis=1)
            minimum_clearance=min(minimum_clearance,float(distances.min()))
            assert np.all(distances>.33), "Character capsule penetrated the obstacle body"
            next_index=1
            for position in positions[1:]:
                if next_index<len(waypoints) and np.linalg.norm(position-waypoints[next_index])<1.25:
                    next_index+=1
            assert row["success"]==(next_index==len(waypoints))
            measured_states+=len(row["trace"])
            for a,b in zip(row["trace"],row["trace"][1:]):
                assert b["frame"]-a["frame"]==4
                assert abs(b["simulation_time_s"]-a["simulation_time_s"]-4/30)<1e-5
                assert b["scene"]==scene
            if row["success"]: assert row["touched_bridge"]
    dump(OUT/"validation.json",dict(status="passed",trials=len(rows),paired_starts=True,checkpoint_unchanged=True,
        frame_and_measured_simulation_time="passed",successful_trials_touch_actual_bridge=True,
        original_ordered_waypoints_independently_checked=True,observed_states=measured_states,
        minimum_capsule_center_distance_to_obstacle_body_m=minimum_clearance,
        browser_render_verified=False,rendered_unreal_video=False))


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--episodes",type=int,default=10)
    parser.add_argument("--seed-start",type=int,default=2000)
    parser.add_argument("--report-only",action="store_true")
    args=parser.parse_args()
    if args.report_only:
        summary=json.loads((OUT/"summary.json").read_text()); rows=json.loads((OUT/"evaluation.json").read_text())
        validate(summary,rows); report(summary,rows); return
    if (OUT/"summary.json").exists(): raise SystemExit("Existing completed results: preserve/move this artifact directory before another run.")
    start=timeit.default_timer(); route=prepare(); torch.set_num_threads(2)
    sha=hashlib.sha256(POLICY.read_bytes()).hexdigest()
    model=PPO.load(POLICY,device="cpu")
    transport=UnrealTransport(output_dir=OUT)
    env=RouteEnv(transport,route,"balanced"); rows=[]
    evaluation_start=timeit.default_timer()
    try:
        for scene in SCENES:
            for controller in CONTROLLERS:
                rows+=evaluate(env,model,controller,scene,args.episodes,args.seed_start)
                dump(OUT/"evaluation_partial.json",rows)
    finally: transport.close()
    summary=dict(groups=aggregate(rows),episodes_per_group=args.episodes,seed_start=args.seed_start,
        evaluation_and_shutdown_s=timeit.default_timer()-evaluation_start,
        engine_startup_s=transport.startup_s,total_before_report_s=timeit.default_timer()-start,
        checkpoint_sha256_before=sha,checkpoint_sha256_after=hashlib.sha256(POLICY.read_bytes()).hexdigest(),
        training_steps=0,observations_unchanged=True,engine_command=transport.command)
    dump(OUT/"summary.json",summary); dump(OUT/"evaluation.json",rows)
    validate(summary,rows); report(summary,rows)
    (OUT/"evaluation_partial.json").unlink(missing_ok=True)
    print("FINAL\n"+json.dumps(summary,indent=2),flush=True)
    print("HTML:",HERE/"RESULTS.html",flush=True)


if __name__=="__main__": main()
