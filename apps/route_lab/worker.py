"""One immutable user route -> existing inference -> isolated run artifacts."""
import base64
import hashlib
import html
import json
import sys
import time
import timeit
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/rl_sensor'))
from train import SensorEnv, ReactiveSensor
from pilot import UnrealTransport
import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from tqdm import tqdm
from server import write_json
from route_contract import preview


class Cancelled(Exception): pass


class UserRouteEnv(SensorEnv):
    def reset(self,seed=None,options=None):
        gym.Env.reset(self,seed=seed)
        self.spec=self.fixed_spec.copy(); self.route=self.base_route.copy()
        self.waypoints=self.user_waypoints.copy(); self.index=1; self.steps=0; self.episode_return=0.
        self.deviations=[]; self.trace=[]; self.start=self.route[0].copy()
        self.state=self.transport.request(dict(op='reset',scene=self.scene,x=float(self.start[0]),y=float(self.start[1])))
        if not self.state['grounded']: raise RuntimeError('Başlangıç noktası fizik testinde yere oturmadı.')
        self.previous_distance=np.linalg.norm(self.waypoints[1]-self.start)
        self.initial_frame=self.state['frame']; self.trace.append(self.state)
        return self.obs(self.state),{}


def make_outputs(folder,route,results,metadata):
    fig,ax=plt.subplots(figsize=(12,8)); ax.set_facecolor('#dce6cb')
    colors={'terrain':'#dce6cb','river':'#96c9dc','bridge':'#ac8962','house':'#936c5e'}
    for e in route['entities']:
        if e['type']=='terrain': continue
        x,y,_=e['center_m']; w,h,_=e['size_m']
        ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,color=colors[e['type']]))
    requested=np.array(route['points_m']); ax.plot(*requested.T,'--',color='#ce4f48',lw=3,label='User-drawn route')
    for trial,color in zip(results,['#205c89','#7a4898']):
        positions=np.array([s['position'] for s in trial['trace']])
        ax.plot(*positions[:,:2].T,color=color,lw=2,label=f"{trial['controller']}: {trial['result']}")
        ax.scatter(*positions[-1,:2],color=color,s=40)
    ax.set(xlim=(0,100),ylim=(75,0),xlabel='World X (m)',ylabel='World Y (m)',title='User route / recorded Unreal character movement')
    ax.set_aspect('equal'); ax.legend(); fig.tight_layout(); fig.savefig(folder/'result.png',dpi=140); plt.close(fig)
    data=dict(route=route,results=results,metadata=metadata)
    write_json(folder/'result.json',data)
    rows=''.join(f"<tr><td>{html.escape(r['controller'])}</td><td>{html.escape(r['result'])}</td><td>{r['simulation_s']:.2f}</td><td>{r['mean_deviation_m']:.2f}</td></tr>" for r in results)
    page='''<!doctype html><html lang="tr"><meta charset="utf-8"><title>Kullanıcı rotası test raporu</title><style>body{font:17px system-ui;max-width:1100px;margin:35px auto;padding:20px}img{width:100%}td,th{padding:12px;border:1px solid #bcc9d0}table{border-collapse:collapse}pre{white-space:pre-wrap}</style><h1>Kullanıcı rotası / Unreal testi</h1>'''
    page+='<p>Çizilen rota değişmeden kullanıldı. Eğitim yapılmadı; sonuçlar mevcut kontrolcülerin gerçek Unreal fiziğindeki hareketleridir. Başarısızlık yolun imkânsızlığını kanıtlamaz.</p>'
    page+='<table><tr><th>Kontrolcü</th><th>Sonuç</th><th>Oyun süresi (s)</th><th>Ort. sapma (m)</th></tr>'+rows+'</table>'
    page+='<img src="data:image/png;base64,'+base64.b64encode((folder/'result.png').read_bytes()).decode()+'">'
    page+='<h2>Özgün rota notu</h2><pre>'+html.escape(route['input']['original_prompt'])+'</pre><h2>Koşu bilgisi</h2><pre>'+html.escape(json.dumps(metadata,indent=2,ensure_ascii=False))+'</pre></html>'
    (folder/'report.html').write_text(page,encoding='utf-8')


def main(folder):
    start=timeit.default_timer(); original=json.loads((folder/'status.json').read_text(encoding='utf-8'))
    created_at=original['created_at']; transport=None; results=[]
    def status(phase,message,**extra):
        data=dict(phase=phase,message=message,created_at=created_at,elapsed_s=round(time.time()-created_at,2),**extra)
        write_json(folder/'status.json',data); print('STATUS',phase,message,extra.get('progress',''),flush=True)
    def cancel():
        if (folder/'cancel').exists(): raise Cancelled()
    try:
        cancel(); status('starting','Unreal hazırlanıyor',progress=0)
        route=json.loads((folder/'route.json').read_text(encoding='utf-8'))
        validated=preview(route['input'])
        if validated!=route: raise RuntimeError('Kaydedilen rota doğrulaması eşleşmedi.')
        policy_path=ROOT/'experiments/rl_sensor/artifacts/policy.zip'
        policy_hash=hashlib.sha256(policy_path.read_bytes()).hexdigest()
        torch.set_num_threads(2)
        model=PPO.load(policy_path,device='cpu') if route['input']['controller'] in ('ppo','both') else None
        cancel(); transport=UnrealTransport(output_dir=folder); cancel()
        env=UserRouteEnv(transport,np.array(route['points_m'])); env.fixed_spec=route['obstacle']; env.training=False
        env.user_waypoints=np.array(route['waypoints_m'])
        controllers=['ppo','reactive'] if route['input']['controller']=='both' else [route['input']['controller']]
        for index,controller in enumerate(controllers):
            cancel(); obs,_=env.reset(seed=0); reactive=ReactiveSensor()
            bar=tqdm(total=300,desc=f'User route / {controller}',unit='action',file=sys.stdout,mininterval=2)
            while True:
                cancel()
                action=model.predict(obs,deterministic=True)[0] if controller=='ppo' else reactive.action(obs)
                before=env.state['simulation_time_s']
                obs,_,done,truncated,info=env.step(action); bar.update()
                if abs(env.state['simulation_time_s']-before-4/30)>1e-5: raise RuntimeError('Fizik zaman adımı değişti.')
                if env.steps%16==0 or done or truncated:
                    status('running','Test oyuncusu yürüyor',controller=controller,trial=index+1,trials=len(controllers),
                        progress=round(env.index/(len(env.waypoints)-1),3),checkpoint=env.index,total_checkpoints=len(env.waypoints)-1,
                        simulation_s=info['simulation_s'],live_path=[s['position'][:2] for s in env.trace])
                if done or truncated: break
            bar.close()
            results.append(dict(controller=controller,**info,trace=env.trace,
                touched_bridge=any(s['floor_source_id']=='bridge_1' and s['grounded'] for s in env.trace)))
        status('finishing','Sonuçlar hazırlanıyor',progress=1)
        transport.close(); transport=None
        unchanged=policy_hash==hashlib.sha256(policy_path.read_bytes()).hexdigest()
        if not unchanged: raise RuntimeError('Politika dosyası test sırasında değişti.')
        metadata=dict(policy_sha256=policy_hash,policy_unchanged=True,preview_hash=route['preview_hash'],
            wall_s=round(timeit.default_timer()-start,3),training=False,controller_source='existing frozen PPO / existing reactive controller',
            coordinates='image X -> world X; image Y -> world Y; meters -> Unreal cm',engine_closed=True)
        make_outputs(folder,route,results,metadata)
        status('completed','Test tamamlandı',progress=1,results=[{k:v for k,v in r.items() if k!='trace'} for r in results])
    except Cancelled:
        status('cancelling','Motor kapatılıyor')
        if transport: transport.close(); transport=None
        status('cancelled','Test iptal edildi',progress=0)
    except Exception as error:
        import traceback
        traceback.print_exc()
        if transport: transport.close(); transport=None
        status('failed',str(error),progress=0)
    finally:
        if transport: transport.close()


if __name__=='__main__': main(Path(sys.argv[1]))
