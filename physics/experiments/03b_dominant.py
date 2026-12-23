"""主导因素：2000 球、同一套随机数，逐个去掉误差来源，配对自助区间。"""
from world import *; import json
N = 2000; t0 = sample(N, 22); E = {}
def err(off, cam="后方高2.5m"):
    t = neutral(t0, off); ob = observe(t, off=off, cam=cam); th, _ = fit(ob, t, spin_known="spin" in off, px=.3 if "pixel" in off else 2.); p = predict(th, rho=RHO)
    return p["land"][:, 0]-ob["truth"]["land"][:, 0], p["net_z"]-ob["truth"]["net_z"]
g = np.random.default_rng(3); J = g.integers(0, N, (1000, N)); out = {}; base = err(())
for k, o in [("主设定", ()), ("击球点前后位置", ("x0",)), ("气动系数、侧旋、转速衰减", ("aero",)), ("风", ("wind",)), ("像素误差", ("pixel",)), ("转速", ("spin",)), ("点角点误差", ("calib",)), ("气温海拔", ("air",)),
             ("空气与旋转全部已知", ("spin", "aero", "wind", "air")), ("手机测量全部精确", ("pixel", "calib", "x0"))]:
    e = err(o) if o else base; q = [rmse(e[0][j])-rmse(base[0][j]) for j in J]
    out[k] = dict(rmse=rmse(e[0]), med=float(np.median(np.abs(e[0]))), p90=float(np.quantile(np.abs(e[0]), .9)), net_cm=rmse(e[1])*100, diff_CI=[float(v) for v in np.quantile(q, [.025, .975])]); print(k, {a: np.round(b, 3) for a, b in out[k].items()}, flush=True)
json.dump(out, open(OUT/"03b_dominant.json", "w"), ensure_ascii=False, indent=1)
