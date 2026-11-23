"""Check saved engine evidence independently of training; no engine required."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
OUT=HERE/"artifacts"


def main():
    summary=json.loads((OUT/"summary.json").read_text(encoding="utf-8"))
    rows=json.loads((OUT/"evaluation.json").read_text(encoding="utf-8"))
    assert summary["policy_sha256"]==hashlib.sha256((OUT/"policy.zip").read_bytes()).hexdigest()
    # Reconstruct the original seed/architecture to check that the checkpoint
    # is learned, rather than merely a saved randomly initialized network.
    import gymnasium as gym
    import numpy as np
    import torch
    from stable_baselines3 import PPO
    torch.set_num_threads(2)
    class SpacesOnly(gym.Env):
        observation_space=gym.spaces.Box(-10.,10.,(15,),dtype=np.float32)
        action_space=gym.spaces.Box(-1.,1.,(2,),dtype=np.float32)
    original=PPO("MlpPolicy",SpacesOnly(),seed=summary["seed"],device="cpu",
        policy_kwargs=dict(net_arch=[64,64]),verbose=0)
    loaded=PPO.load(OUT/"policy.zip",device="cpu")
    initial,final=original.policy.state_dict(),loaded.policy.state_dict()
    changed=[k for k in initial if not torch.equal(initial[k],final[k])]
    assert len(changed)>0
    weights=dict(changed_tensor_count=len(changed),total_tensor_count=len(initial),changed_tensors=changed)
    (OUT/"weight_validation.json").write_text(json.dumps(weights,indent=2),encoding="utf-8")
    assert len(rows)==70
    frame_count=0
    for row in rows:
        trace=row["trace"]
        assert trace[0]["grounded"]
        assert len(trace)==row["steps"]+1
        for a,b in zip(trace,trace[1:]):
            assert b["frame"]-a["frame"]==4
            assert all(math.isfinite(v) for v in b["position"]+b["velocity"])
            frame_count+=4
        assert abs(row["simulation_s"]-row["steps"]*4/30)<1e-6
        if row["success"]:
            # Each successful trace actually crossed the river on the deck,
            # stayed grounded at the sampled crossing points, and reached end.
            crossing=[s for s in trace if 44<s["position"][0]<56]
            assert len(crossing)>10
            half_width=.7 if row["scene"]=="rl_narrow.json" else 2.
            assert all(abs(s["position"][1]-37.5)<half_width+.34 for s in crossing)
            assert all(s["grounded"] and abs(s["position"][2]-.9015)<.05 for s in crossing)
            end=row["route_m"][-1]
            assert math.dist(end,trace[-1]["position"][:2])<1.25
        if row["fell"]: assert trace[-1]["position"][2]<-.5
    for name in ["route_extraction.png","evaluation_paths.png","learning.png","red_route_input.png","red_mask.png"]:
        with Image.open(OUT/name) as im: im.verify()
        with Image.open(OUT/name) as im:
            assert im.width>100 and im.height>100
            assert sum(maximum-minimum for minimum,maximum in im.convert("RGB").getextrema())>100
    text=(HERE/"RESULTS.html").read_text(encoding="utf-8")
    assert text.count("data:image/png;base64,")==3
    assert '<canvas id="replay"' in text and 'id="play"' in text
    assert 'https://stable-baselines3.readthedocs.io' in text
    result=dict(status="passed",evaluation_episodes=len(rows),recorded_states=sum(len(r["trace"]) for r in rows),
        checked_evaluation_physics_frames=frame_count,policy_hash="matched",changed_policy_tensors=len(changed),png_files=5,
        browser_render_verified=False,html_checks="embedded images, controls and source links present")
    (OUT/"artifact_validation.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))


if __name__=="__main__": main()
