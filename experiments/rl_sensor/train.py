"""Horizontal wall sensing + variable-obstacle PPO training in real Unreal.

Held-out geometries are locked before training and first executed afterwards.
The previous 15-input checkpoint is preserved; new policy has 31 inputs.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import html
import json
import sys
import timeit
from pathlib import Path

import gymnasium as gym
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.logger import configure
from tqdm import tqdm

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"experiments/rl_path"))
from pilot import RouteEnv, UnrealTransport, dump, background, resample

OLD=ROOT/"experiments/rl_path/artifacts"
OUT=HERE/"artifacts"
SCENE="rl_sensor.json"
TRAIN_DESIGN=dict(x_centers=[29.9,33.3],x_jitter=.12,width_range=[1.2,3.4],depth_range=[.8,1.2],
                  y_offset_range=[-.25,.25],off_route_probability=.15,seed=301)
# These cases are written to split.json BEFORE learning; no selection on them.
TEST_CASES={
    "control_off_route":dict(x=33.3,y=44.,width=2.,depth=1.),
    "unseen_position":dict(x=36.4,y=36.85,width=2.8,depth=1.),
    "unseen_width":dict(x=33.3,y=35.6,width=4.4,depth=1.),
    "unseen_position_width_depth":dict(x=36.4,y=36.85,width=4.6,depth=1.4),
    "unseen_upper_offset":dict(x=29.9,y=33.8,width=3.6,depth=1.),
    "unseen_lower_offset":dict(x=33.3,y=36.5,width=3.6,depth=1.),
}
CONTROLLERS=["old_ppo","sensor_ppo","sensor_ppo_blinded","reactive_sensor"]


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    route=np.array(json.loads((OLD/"route.json").read_text())["points_m"])
    base=json.loads((ROOT/"unreal/SketchWorld/Content/Scenes/baseline.json").read_text())
    base.update(scene_revision=2,base_revision=1)
    base["entities"].append(dict(id="obstacle_1",type="house",center_m=[33.3,35.6,0],size_m=[1.,2.,2.],
        material_type="stone",drawing_color="gray",description="Bounded variable-obstacle RL fixture"))
    dump(ROOT/"unreal/SketchWorld/Content/Scenes"/SCENE,base)
    dump(OUT/"split.json",dict(training=TRAIN_DESIGN,tests=TEST_CASES,route_m=route.tolist(),
        controllers=CONTROLLERS,training_seed=19,observation_dim=31,wall_sensor_count=16,
        wall_range_m=6,wall_angle_convention="world XY: angle i*pi/8, zero +X toward +Y",
        initial_checkpoint=sha(OLD/"policy.zip"),jump=False,
        evaluation_rule="original ordered route checkpoints, radius 1.25m, 300 action limit",
        reward_changes=dict(wall_contact_cost=.03,commanded_stall_cost=.12),
        ui_scope="No new route drawing UI in this experiment"))
    return route


class ObstacleProxy:
    def __init__(self,transport,env): self.transport=transport; self.env=env
    def request(self,cmd):
        if cmd["op"]=="reset": cmd={**cmd,"obstacle":self.env.spec}
        return self.transport.request(cmd)


class SensorEnv(RouteEnv):
    def __init__(self,transport,route):
        super().__init__(transport,route,"balanced")
        self.transport=ObstacleProxy(transport,self)
        self.observation_space=gym.spaces.Box(-10.,10.,(31,),dtype=np.float32)
        self.spec=TEST_CASES["control_off_route"].copy()
        self.fixed_spec=self.spec.copy()
        self.obstacle_rng=np.random.default_rng(TRAIN_DESIGN["seed"])
        self.scene=SCENE
        self.training=False
    def sample_spec(self):
        r=self.obstacle_rng; design=TRAIN_DESIGN
        x=float(r.choice(design["x_centers"])+r.uniform(-design["x_jitter"],design["x_jitter"]))
        y=float(np.interp(x,self.base_route[:,0],self.base_route[:,1])+r.uniform(*design["y_offset_range"]))
        if r.random()<design["off_route_probability"]: y=44.
        return dict(x=x,y=y,width=float(r.uniform(*design["width_range"])),depth=float(r.uniform(*design["depth_range"])))
    def reset(self,seed=None,options=None):
        self.spec=self.sample_spec() if self.training else self.fixed_spec.copy()
        return super().reset(seed=seed,options=options)
    def obs(self,state):
        walls=np.asarray(state["wall_distances_m"],dtype=np.float32)
        if walls.shape!=(16,) or not np.isfinite(walls).all() or walls.min()<0 or walls.max()>6.0001:
            raise RuntimeError("Invalid horizontal sensor contract")
        return np.r_[RouteEnv.obs(self,state),walls/6].astype(np.float32)
    def step(self,action):
        p=np.array(self.state["position"][:2])
        obs,reward,done,truncated,info=super().step(action)
        moved=float(np.linalg.norm(np.array(self.state["position"][:2])-p))
        wall_cost=.03 if min(self.state["wall_distances_m"])<.42 else 0.
        stall_cost=.12 if moved<.02 and np.linalg.norm(action)>.5 else 0.
        reward-=wall_cost+stall_cost
        self.episode_return-=wall_cost+stall_cost
        info.update(obstacle=self.spec.copy(),wall_contact_cost=wall_cost,commanded_stall_cost=stall_cost)
        if done or truncated: info["episode"]=dict(r=self.episode_return,l=self.steps)
        return obs,reward,done,truncated,info


class Progress(BaseCallback):
    def __init__(self,total): super().__init__(); self.total=total; self.samples=[]; self.episodes=[]
    def _on_training_start(self):
        self.start=timeit.default_timer()
        self.bar=tqdm(total=self.total,desc="Sensor PPO / real Unreal",unit="action",file=sys.stdout,mininterval=5)
    def _on_step(self):
        self.bar.update(1)
        for info in self.locals["infos"]:
            if "episode" in info:
                self.episodes.append({k:v for k,v in info.items() if k not in ("terminal_observation","TimeLimit.truncated")}|dict(training_step=self.num_timesteps))
        if self.num_timesteps%4096==0:
            recent=self.episodes[-30:]
            row=dict(step=self.num_timesteps,elapsed_s=timeit.default_timer()-self.start,episodes=len(self.episodes),
                recent_success=float(np.mean([r["success"] for r in recent])) if recent else 0.,
                recent_on_route_success=float(np.mean([r["success"] for r in recent if r["obstacle"]["y"]!=44.])) if any(r["obstacle"]["y"]!=44. for r in recent) else None)
            self.samples.append(row); tqdm.write("TRAIN "+json.dumps(row))
            dump(OUT/"training_live.json",dict(samples=self.samples,episodes=self.episodes))
        if self.num_timesteps%32768==0: self.model.save(OUT/f"checkpoint_{self.num_timesteps}")
        return True
    def _on_training_end(self):
        self.bar.close(); dump(OUT/"training_live.json",dict(samples=self.samples,episodes=self.episodes))


class ReactiveSensor:
    """Same ray/goal information; no obstacle coordinates or hidden world map."""
    def __init__(self): self.side=0; self.remaining=0
    def action(self,obs):
        goal=np.asarray(obs[:2]); distance=np.linalg.norm(goal)*10
        direction=goal/max(np.linalg.norm(goal),.001)
        walls=np.asarray(obs[15:])*6
        idx=int(np.round(np.arctan2(direction[1],direction[0])/(np.pi/8)))%16
        clearance=min(walls[(idx+i)%16] for i in [-1,0,1])
        if self.side and self.remaining<=0 and clearance>min(distance+.5,2.5): self.side=0
        if not self.side and clearance<min(distance,2.):
            self.side=1 if walls[4]>=walls[12] else -1
            self.remaining=8
        if self.side:
            self.remaining-=1
            return np.array([.12,self.side],dtype=np.float32)
        return direction


def initialize_model(env,old):
    model=PPO("MlpPolicy",env,seed=19,device="cpu",n_steps=2048,batch_size=256,n_epochs=6,
        learning_rate=3e-4,gamma=.995,gae_lambda=.95,ent_coef=.015,target_kl=.04,
        policy_kwargs=dict(net_arch=[64,64]),verbose=0)
    state=model.policy.state_dict(); original=old.policy.state_dict()
    for name,value in original.items():
        if state[name].shape==value.shape: state[name]=value.clone()
        else:
            assert name in ["mlp_extractor.policy_net.0.weight","mlp_extractor.value_net.0.weight"]
            state[name].zero_(); state[name][:,:15]=value
    model.policy.load_state_dict(state)
    probe=np.random.default_rng(5).uniform(-1,1,(32,31)).astype(np.float32)
    error=float(np.max(np.abs(model.predict(probe,deterministic=True)[0]-old.predict(probe[:,:15],deterministic=True)[0])))
    assert error<1e-6
    model.save(OUT/"sensor_initial")
    dump(OUT/"transfer_check.json",dict(max_initial_action_difference=error,old_inputs=15,new_inputs=31,
        wall_input_weights_initially_zero=True,optimizer="fresh PPO optimizer; old actor/critic weights copied"))
    return model


def evaluate(env,old,model,episodes):
    rows=[]; env.training=False
    for case,spec in TEST_CASES.items():
        env.fixed_spec=spec
        for name in CONTROLLERS:
            group_start=timeit.default_timer()
            for ep in tqdm(range(episodes),desc=f"{case}/{name}",unit="episode",file=sys.stdout,mininterval=3):
                obs,_=env.reset(seed=4000+ep); reactive=ReactiveSensor(); start=timeit.default_timer()
                while True:
                    if name=="old_ppo": action=old.predict(obs[:15],deterministic=True)[0]
                    elif name=="reactive_sensor": action=reactive.action(obs)
                    else:
                        supplied=obs.copy()
                        if name=="sensor_ppo_blinded": supplied[15:]=1.
                        action=model.predict(supplied,deterministic=True)[0]
                    obs,_,done,truncated,info=env.step(action)
                    if done or truncated: break
                rows.append(dict(case=case,controller=name,seed=4000+ep,**info,wall_s=timeit.default_timer()-start,
                    touched_bridge=any(s["floor_source_id"]=="bridge_1" and s["grounded"] for s in env.trace),
                    trace=env.trace,route_m=env.route.tolist()))
            selected=[r for r in rows if r["case"]==case and r["controller"]==name]
            print(f"TEST {case}/{name}: {sum(r['success'] for r in selected)}/{episodes} success; wall={timeit.default_timer()-group_start:.3f}s",flush=True)
            dump(OUT/"evaluation_partial.json",rows)
    return rows


def summarize(rows):
    return [dict(case=case,controller=c,trials=len(g),success=sum(r["success"] for r in g),
                 falls=sum(r["fell"] for r in g),timeouts=sum(r["result"]=="timeout" for r in g),
                 mean_deviation_m=float(np.mean([r["mean_deviation_m"] for r in g])),mean_simulation_s=float(np.mean([r["simulation_s"] for r in g])))
            for case in TEST_CASES for c in CONTROLLERS
            for g in [[r for r in rows if r["case"]==case and r["controller"]==c]]]


def report(summary,rows):
    live=json.loads((OUT/"training_live.json").read_text())
    fig,axes=plt.subplots(1,2,figsize=(12,4))
    for key,label in [("recent_success","all training episodes"),("recent_on_route_success","on-route obstacles")]:
        axes[0].plot([s["step"] for s in live["samples"]],[s[key] for s in live["samples"]],label=label)
    axes[0].legend(); axes[0].set(xlabel="Training actions",ylabel="Success / recent 30 episodes",ylim=(-.05,1.05)); axes[0].grid(alpha=.2)
    for c in CONTROLLERS:
        g=[r for r in summary["groups"] if r["controller"]==c]
        axes[1].plot(range(len(g)),[r["success"]/r["trials"] for r in g],"o-",label=c)
    axes[1].set_xticks(range(len(TEST_CASES)),list(TEST_CASES),rotation=35,ha="right",fontsize=8)
    axes[1].set(ylabel="Test success fraction",ylim=(-.05,1.05)); axes[1].legend(fontsize=7); axes[1].grid(alpha=.2)
    fig.tight_layout(); fig.savefig(OUT/"learning_and_tests.png",dpi=160); plt.close(fig)
    fig,axes=plt.subplots(len(TEST_CASES),3,figsize=(15,20))
    for i,(case,spec) in enumerate(TEST_CASES.items()):
        for j,c in enumerate(["old_ppo","sensor_ppo","reactive_sensor"]):
            ax=axes[i,j]; background(ax)
            ax.add_patch(Rectangle((spec["x"]-spec["depth"]/2,spec["y"]-spec["width"]/2),spec["depth"],spec["width"],color="#505866"))
            selected=[r for r in rows if r["case"]==case and r["controller"]==c]
            ax.plot(*np.array(selected[0]["route_m"]).T,"r--",lw=1)
            for r in selected:
                p=np.array([s["position"] for s in r["trace"]])
                ax.plot(p[:,0],p[:,1],alpha=.5,lw=1,color="#195d40" if r["success"] else "#712c91")
            ax.set_title(f"{case}\n{c}: {sum(r['success'] for r in selected)}/{len(selected)}",fontsize=9)
    fig.tight_layout(); fig.savefig(OUT/"heldout_paths.png",dpi=120); plt.close(fig)
    # Show one actual radial scan, with measured engine ray lengths.
    r=next(r for r in rows if r["case"]=="unseen_width" and r["controller"]=="sensor_ppo")
    state=min(r["trace"],key=lambda s:abs(s["position"][0]-30.5))
    spec=TEST_CASES[r["case"]]; p=np.array(state["position"][:2])
    fig,ax=plt.subplots(figsize=(8,6)); background(ax)
    ax.add_patch(Rectangle((spec["x"]-spec["depth"]/2,spec["y"]-spec["width"]/2),spec["depth"],spec["width"],color="#505866"))
    for i,d in enumerate(state["wall_distances_m"]):
        end=p+np.array([np.cos(i*np.pi/8),np.sin(i*np.pi/8)])*d
        ax.plot([p[0],end[0]],[p[1],end[1]],color="#bd403b" if d<5.99 else "#3b7aa2",alpha=.8)
    ax.scatter(*p,color="black"); ax.set(xlim=(23,40),ylim=(43,27),title="Actual 16-ray Unreal wall scan / 6 m range")
    fig.tight_layout(); fig.savefig(OUT/"wall_sensors.png",dpi=150); plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,5))
    for x in TRAIN_DESIGN["x_centers"]:
        ax.add_patch(Rectangle((x-.12,1.2),.24,2.2,color="#78b994",alpha=.4))
    samples=[r["obstacle"] for r in live["episodes"]]
    ax.scatter([s["x"] for s in samples],[s["width"] for s in samples],s=8,alpha=.25,label="actual training obstacles")
    for i,(name,spec) in enumerate(TEST_CASES.items()):
        if name=="control_off_route": continue
        ax.scatter(spec["x"],spec["width"],s=80,marker="x",label=name)
    ax.set(xlabel="Obstacle centre X (m)",ylabel="Obstacle width Y (m)",title="Training domain and locked held-out cases")
    ax.legend(fontsize=8); ax.grid(alpha=.2)
    fig.tight_layout(); fig.savefig(OUT/"train_test_split.png",dpi=150); plt.close(fig)
    body='''<!doctype html><html lang="tr"><meta charset="utf-8"><title>Yatay Sensörlü PPO / Saklı Engel Testi</title>
    <style>body{font:17px system-ui;max-width:1250px;margin:30px auto;padding:20px;background:#f3f5f8;color:#172b3c}
    table{border-collapse:collapse;width:100%}td,th{border:1px solid #bac7d0;padding:8px}img{width:100%}pre{white-space:pre-wrap;background:#e0e7ee;padding:16px}</style>
    <h1>16 yatay sensör + değişken engellerle PPO eğitimi</h1>
    <p>Gerçek Unreal CharacterMovement üzerinde eğitim ve test. 15 eski gözleme 16 yatay mesafe eklendi (31 girdi).
    Eski politika ağırlıkları aktarıldı; yeni sensör ağırlıkları sıfırdan başladı. Zıplama kapalı. Kullanıcı arayüzü eklenmedi.</p>
    <p>Test geometrileri eğitimden önce split.json'a yazıldı. Eğitim X merkezleri 29.9/33.3 m çevresi, genişlikler 1.2–3.4 m.
    Testler yeni konum, daha geniş engel, daha büyük derinlik ve farklı Y kaymaları içeriyor. Bunlar tek dünya ailesi ve tek eğitim tohumudur.
    Rota dışı kontrol sahnesi ön kontrolde de kullanıldı; diğer beş test sahnesi ilk kez eğitimden sonra çalıştırılır.</p>
    <p>Eski/yeni karşılaştırmasında sensörlerin yanında ek eğitim ve iki yeni ceza terimi de değişti.
    Bu nedenle farkı yalnızca sensörlere bağlamıyoruz. Körleme, eğitilmiş aynı model üzerinde ek bir teşhis denemesidir.</p>
    <p>old_ppo: korunmuş eski model. sensor_ppo: yeni eğitilmiş model. sensor_ppo_blinded: aynı yeni modelin engel sensörleri
    sürekli açık alan gösteriyor. reactive_sensor: aynı hedef ve sensör bilgisiyle elle yazılmış basit tepki kontrolcüsü; gizli engel koordinatı kullanmaz.</p>
    <table><tr><th>Test</th><th>Kontrolcü</th><th>Başarı</th><th>Düşme</th><th>Zaman aşımı</th><th>Ort. sapma (m)</th></tr>'''
    totals={c:(sum(g["success"] for g in summary["groups"] if g["controller"]==c and g["case"]!="control_off_route"),
               sum(g["trials"] for g in summary["groups"] if g["controller"]==c and g["case"]!="control_off_route")) for c in CONTROLLERS}
    outcome='<p><strong>Rota dışı kontrol hariç beş yeni engel durumunun toplamı:</strong> '
    outcome+='; '.join(f'{c}: {a}/{b}' for c,(a,b) in totals.items())+'.</p>'
    outcome+='<p>Bu koşuda yeni model yeni konum ve üst Y kayması testlerini tamamladı; daha geniş engel, birleşik boyut/konum değişimi ve alt Y kaymasında takıldı. '
    outcome+='Aynı sensörleri kullanan basit kontrolcü daha başarılıydı. Tek tohum ve beş geometri üzerinden genel bir RL üstünlüğü iddia edilmiyor.</p>'
    body=body.replace('<table>',outcome+'<table>',1)
    for g in summary["groups"]:
        body+="<tr>"+"".join(f"<td>{html.escape(str(v))}</td>" for v in [g["case"],g["controller"],f"{g['success']}/{g['trials']}",g["falls"],g["timeouts"],round(g["mean_deviation_m"],3)])+"</tr>"
    body+="</table>"
    for name in ["learning_and_tests.png","train_test_split.png","wall_sensors.png","heldout_paths.png"]:
        body+='<img src="data:image/png;base64,'+base64.b64encode((OUT/name).read_bytes()).decode()+'">'
    body+="<h2>Ölçülen süreler ve koşu bilgisi</h2><pre>"+html.escape(json.dumps(summary,indent=2,ensure_ascii=False))+"</pre>"
    body+='''<p>Kontrol noktaları aynı sırada ve 1.25 m yarıçapla tamamlanır. Başarısızlık yolun imkânsızlığını göstermez.
    Sensörü körleme testi tek başına nedensel/genel üstünlük kanıtı değildir. Test sonuçları görülerek bu koşuda eğitim uzatılmaz veya model seçilmez.
    Görseller kaydedilmiş fizik durumlarının çizimidir; canlı 3D video veya tarayıcı render doğrulaması değildir.</p>
    <p>Kaynaklar: <a href="https://stable-baselines3.readthedocs.io/en/master/guide/custom_policy.html">SB3 politika ağları</a>,
    <a href="https://stable-baselines3.readthedocs.io/en/master/modules/ppo.html">PPO</a>.</p></html>'''
    (HERE/"RESULTS.html").write_text(body,encoding="utf-8")


def validate(summary,rows):
    assert sha(OLD/"policy.zip")==summary["old_policy_sha256"]
    assert sha(OUT/"policy.zip")==summary["new_policy_sha256"]
    assert sha(OUT/"split.json")==summary["split_sha256"]
    initial=PPO.load(OUT/"sensor_initial.zip",device="cpu").policy.state_dict()
    final=PPO.load(OUT/"policy.zip",device="cpu").policy.state_dict()
    sensor_weights=final["mlp_extractor.policy_net.0.weight"][:,15:]
    assert torch.count_nonzero(initial["mlp_extractor.policy_net.0.weight"][:,15:])==0
    assert torch.linalg.vector_norm(sensor_weights)>0
    dump(OUT/"weight_validation.json",dict(initial_wall_weights_zero=True,
        trained_wall_weight_norm=float(torch.linalg.vector_norm(sensor_weights)),
        changed_policy_tensors=[k for k in final if not torch.equal(initial[k],final[k])]))
    route=np.array(json.loads((OUT/"split.json").read_text())["route_m"])
    waypoints=resample(route)
    sensor_errors=[]
    directions=np.array([[np.cos(i*np.pi/8),np.sin(i*np.pi/8)] for i in range(16)])
    directions=np.where(np.abs(directions)<1e-10,1e-10,directions)
    for case in TEST_CASES:
        groups=[[r for r in rows if r["case"]==case and r["controller"]==c] for c in CONTROLLERS]
        for paired in zip(*groups):
            assert len({r["seed"] for r in paired})==1
            assert all(np.allclose(r["trace"][0]["position"],paired[0]["trace"][0]["position"],atol=1e-5) for r in paired)
        for row in sum(groups,[]):
            assert row["obstacle"]==TEST_CASES[case]
            assert len(row["trace"])==row["steps"]+1
            # Independently compare actual engine rays with analytic ray/box
            # intersections, including the original house and perimeter walls.
            states=[s for s in row["trace"] if s["grounded"] and .8<s["position"][2]<1.0]
            if states:
                positions=np.array([s["position"][:2] for s in states])
                spec=TEST_CASES[case]
                center=np.array([spec["x"],spec["y"]]); half=np.array([spec["depth"],spec["width"]])/2
                colliders=[(center-half,center+half),
                    (np.array([76.,12.]),np.array([84.,18.])),
                    (np.array([-1.,-1.]),np.array([0.,76.])),
                    (np.array([100.,-1.]),np.array([101.,76.])),
                    (np.array([-1.,-1.]),np.array([101.,0.])),
                    (np.array([-1.,75.]),np.array([101.,76.]))]
                expected=np.full((len(states),16),6.)
                for lower,upper in colliders:
                    first=(lower-positions[:,None,:])/directions[None,:,:]
                    last=(upper-positions[:,None,:])/directions[None,:,:]
                    enter=np.minimum(first,last).max(axis=2); leave=np.maximum(first,last).min(axis=2)
                    distance=np.where((leave>=np.maximum(enter,0)) & (enter<=6),np.maximum(enter,0),6)
                    expected=np.minimum(expected,distance)
                observed=np.array([s["wall_distances_m"] for s in states])
                error=float(np.max(np.abs(expected-observed)))
                assert error<.003,(case,row["controller"],"ray geometry mismatch",error)
                sensor_errors.append(error)
            next_idx=1
            for a,b in zip(row["trace"],row["trace"][1:]):
                assert b["frame"]-a["frame"]==4
                assert abs(b["simulation_time_s"]-a["simulation_time_s"]-4/30)<1e-5
                assert len(b["wall_distances_m"])==16 and all(0<=d<=6 for d in b["wall_distances_m"])
                if next_idx<len(waypoints) and np.linalg.norm(np.array(b["position"][:2])-waypoints[next_idx])<1.25: next_idx+=1
            assert row["success"]==(next_idx==len(waypoints))
            if row["success"]: assert row["touched_bridge"]
    live=json.loads((OUT/"training_live.json").read_text())
    specs=[r["obstacle"] for r in live["episodes"]]
    for spec in specs:
        assert any(abs(spec["x"]-x)<=TRAIN_DESIGN["x_jitter"]+1e-8 for x in TRAIN_DESIGN["x_centers"])
        assert 1.2<=spec["width"]<=3.4 and .8<=spec["depth"]<=1.2
        assert spec not in TEST_CASES.values()
    dump(OUT/"validation.json",dict(status="passed",trials=len(rows),old_checkpoint_preserved=True,heldout_split_hash_verified=True,
        training_obstacles_checked=len(specs),paired_initial_states=True,ordered_checkpoints=True,real_bridge_contact=True,
        wall_sensor_count=16,observation_dim=31,maximum_engine_vs_analytic_ray_error_m=max(sensor_errors),browser_render_verified=False))


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--steps",type=int,default=131072)
    parser.add_argument("--episodes",type=int,default=10); parser.add_argument("--smoke",action="store_true")
    parser.add_argument("--report-only",action="store_true")
    args=parser.parse_args()
    if args.report_only:
        summary=json.loads((OUT/"summary.json").read_text()); rows=json.loads((OUT/"evaluation.json").read_text())
        validate(summary,rows); report(summary,rows); return
    if (OUT/"policy.zip").exists(): raise SystemExit("Preserve/move previous sensor results before another training run.")
    start=timeit.default_timer(); route=prepare(); split_hash=sha(OUT/"split.json"); old_hash=sha(OLD/"policy.zip")
    torch.set_num_threads(2); old=PPO.load(OLD/"policy.zip",device="cpu")
    transport=UnrealTransport(output_dir=OUT); env=SensorEnv(transport,route)
    try:
        check_env(env,warn=True)
        # Known geometric pose checks the +X ray before any learning.
        state=transport.request(dict(op="reset",scene=SCENE,x=30.,y=35.6,obstacle=dict(x=33.3,y=35.6,width=2.,depth=1.)))
        assert abs(state["wall_distances_m"][0]-2.8)<.01
        assert abs(state["wall_distances_m"][8]-6.)<.01
        dump(OUT/"sensor_sanity.json",dict(status="passed",plus_x_expected_m=2.8,plus_x_measured_m=state["wall_distances_m"][0],scan=state["wall_distances_m"]))
        print("SENSOR SANITY: +X ray distance",state["wall_distances_m"][0],"m (expected 2.8 m)",flush=True)
        model=initialize_model(env,old)
        if args.smoke: return
        env.training=True; env.fixed_spec=None
        model.set_logger(configure(str(OUT/"ppo"),["csv"]))
        callback=Progress(args.steps); train_start=timeit.default_timer()
        model.learn(total_timesteps=args.steps,callback=callback)
        train_s=timeit.default_timer()-train_start; model.save(OUT/"policy")
        loaded=PPO.load(OUT/"policy",device="cpu")
        assert sha(OUT/"split.json")==split_hash
        test_start=timeit.default_timer(); rows=evaluate(env,old,loaded,args.episodes)
        eval_s=timeit.default_timer()-test_start
        summary=dict(groups=summarize(rows),training_steps=model.num_timesteps,training_s=train_s,
            training_steps_per_wall_s=model.num_timesteps/train_s,evaluation_s=eval_s,engine_startup_s=transport.startup_s,
            elapsed_before_report_s=timeit.default_timer()-start,old_policy_sha256=old_hash,new_policy_sha256=sha(OUT/"policy.zip"),
            split_sha256=split_hash,training_seed=19,initialization="old 15-input policy expanded to 31; new wall-input weights initially zero",
            first_heldout_execution="after final policy checkpoint saved; no tuning after heldout evaluation",engine_command=transport.command)
        dump(OUT/"summary.json",summary); dump(OUT/"evaluation.json",rows)
        validate(summary,rows); report(summary,rows); (OUT/"evaluation_partial.json").unlink(missing_ok=True)
        print("FINAL\n"+json.dumps(summary,indent=2),flush=True); print("HTML:",HERE/"RESULTS.html",flush=True)
    finally: transport.close()


if __name__=="__main__": main()
