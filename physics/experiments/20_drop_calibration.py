"""打球前拍几下球，能把落地反弹校准多少。判据见 ../05_判据_拍球校准_跑之前写定.md。约 20 秒。"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
from rehit_physics import launch_to_vectors, outcome
from rehit_physics.bounce import (bounce, second_bounce, restitution_from_times, fall_speed, rebound_height, flight_time, CONTACT)
rng = np.random.default_rng(20261226); R = {}

# ---- 检查 1：和网页 v2.6 的 bounce() 比 ----
JS = r"""
const fs=require('fs'),h=fs.readFileSync(process.argv[1],'utf8'),g=(a,b)=>h.slice(h.indexOf(a),h.indexOf(b,h.indexOf(a)));
const PY=JSON.parse(h.match(/id="py">([\s\S]*?)<\/script>/)[1]);const {radius:R,inertia_k:SHELL}=PY.constants;
eval(g('const len=','function forces').replace('const len','var len').replace(/,cross=/,';var cross=').replace(/,plus=/,';var plus='));
eval(g('function rub(','function bounce(')+g('function bounce(','const lying').replace(/$/,'')+';globalThis.B=bounce');
const q=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(q.map(c=>{const o=B({p:[0,0,R],v:c.v,w:c.w},{bounce:c.e,grip:c.mu,gravity:9.81});return [...o.v,...o.w]})));
"""
n = 500
v = np.column_stack([rng.uniform(5, 35, n), rng.uniform(-8, 8, n), -rng.uniform(1, 12, n)])
w = rng.uniform(-300, 300, (n, 3)); e = rng.uniform(.6, .9, n); mu = rng.uniform(.4, .9, n)
js = json.loads(subprocess.run(["node", "-e", JS, os.path.join(HERE, "../../frontend/index.html")], text=True, capture_output=True, check=True,
     input=json.dumps([dict(v=a.tolist(), w=b.tolist(), e=c, mu=d) for a, b, c, d in zip(v, w, e, mu)])).stdout)
a, b = bounce(v, w, e, mu); R["js_max_diff"] = float(np.abs(np.hstack([a, b]) - js).max())

# ---- 检查 2：ITF 2.54 米落下 ----
f = fall_speed(2.54)
R["itf"] = dict(rebound_cm_for_e_0728_0762=[round(100*float(rebound_height(x*f)), 1) for x in (.728, .762)],
                e_true_for_135_147cm=[round(float(np.interp(h, 100*rebound_height(np.linspace(.6, .9, 3001)*f), np.linspace(.6, .9, 3001))), 4) for h in (135, 147)],
                e_height_ratio=[round(float(np.sqrt(h/254)), 4) for h in (135, 147)])

# ---- A：量得准不准 ----
def drops(e0, k, sig_t, bounces=4, h=1.5, sig_e=.01):
    """k 次落下，每次听 bounces 次落地，返回 e 的估计（各次平均）。"""
    est = []
    for _ in range(k):
        s = fall_speed(h); t = [0.]
        for _ in range(bounces - 1):
            T, s2 = flight_time(s*(e0 + sig_e*rng.standard_normal())); t.append(t[-1] + T + CONTACT); s = s2
        est.append(restitution_from_times(np.array(t) + sig_t*rng.standard_normal(bounces))[1].mean())
    return float(np.mean(est))

def by_height(e0, k, h=1.5, sig_h=.02, sig_e=.01, drag=True):
    r = rebound_height(fall_speed(h)*(e0 + sig_e*rng.standard_normal(k))) + sig_h*rng.standard_normal(k); H = h + sig_h*rng.standard_normal(k)
    if not drag: return float(np.sqrt(r/H).mean())
    grid = np.linspace(.4, 1, 601); return float(np.mean([np.interp(a, rebound_height(grid*fall_speed(b)), grid) for a, b in zip(r, H)]))

M = {"声音 1 毫秒": lambda x, k: drops(x, k, .001), "声音 5 毫秒": lambda x, k: drops(x, k, .005),
     "视频量高度，扣阻力": by_height, "视频量高度，直接开方": lambda x, k: by_height(x, k, drag=False)}
R["A"] = {}
for name, fn in M.items():
    for k in (1, 3, 5, 10):
        x = rng.uniform(.70, .85, 400); err = np.array([fn(q, k) for q in x]) - x
        R["A"][f"{name}｜拍 {k} 次"] = dict(p90=round(float(np.quantile(abs(err), .9)), 4), bias=round(float(err.mean()), 4), ok=bool(np.quantile(abs(err), .9) <= .02))

# ---- B、C：第二次落地 ----
n = 6000
p0 = np.column_stack([np.zeros(n), rng.uniform(-3, 3, n), rng.uniform(.8, 1.1, n)])
v0, om = launch_to_vectors(rng.uniform(20, 30, n), rng.uniform(4, 12, n), rng.uniform(-8, 8, n), rng.uniform(800, 2500, n))
s = second_bounce(p0, v0, om); keep = outcome(np.ones(n), s["land1"]) == 1
p0, v0, om = p0[keep], v0[keep], om[keep]; n = int(keep.sum())
e_drop = rng.uniform(.70, .85, n); mu = rng.uniform(.55, .80, n)
e_hat = np.array([drops(q, 5, .001) for q in e_drop])
land = lambda ee, mm: second_bounce(p0, v0, om, ee, mm)["land2"]
def stat(a, b): d = np.linalg.norm(a - b, axis=1); return dict(median=round(float(np.median(d)), 3), p90=round(float(np.quantile(d, .9)), 3))
R["B"] = {}
for name, gap in (("理想", 0.), ("现实", rng.uniform(0, .10, n))):
    truth = land(e_drop + gap, mu)
    off, on = stat(land(.75, mu), truth), stat(land(e_hat, mu), truth)
    R["B"][name] = dict(不校准=off, 校准后=on, 中位误差降=round(1 - on["median"]/off["median"], 3), ok=bool(on["median"] <= .7*off["median"]))
fit_gap = e_hat + .05          # 事后补做：竖直的 e 统一加 0.05 再用
R["B"]["现实，统一加 0.05（事后补做）"] = stat(land(fit_gap, mu), truth)
truth = land(e_drop, mu)
vin = second_bounce(p0, v0, om)["v_in"]; slip = np.hypot(vin[:, 0] - om[:, 1]*.033, vin[:, 1] + om[:, 0]*.033)/(1 + 1/.55)
R["C"] = dict(只不知道mu=stat(land(e_drop, .675), truth), 只不知道e=stat(land(.775, mu), truth),
              落地时一直在滑的比例=round(float(np.mean(slip > mu*(1 + e_drop)*-vin[:, 2])), 3), 落地角中位数度=round(float(np.median(np.degrees(np.arctan2(-vin[:, 2], vin[:, 0])))), 1))
R["n_strokes"] = n
json.dump(R, open(os.path.join(HERE, "../results/20_drop_calibration.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(R, ensure_ascii=False, indent=1))
