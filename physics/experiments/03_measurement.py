"""手机测量条件对绝对预测与反事实差值的影响；以及逐个去掉误差来源。"""
from world import *; import json, sys
N = 600; t0 = sample(N, 21); res = {}
ONLY = sys.argv[1:]              # 可只跑指定几行，结果并入已有 json
if ONLY: res = json.load(open(OUT/"03_measurement.json"))
def one(name, t=t0, spin_known=False, spin_fixed=None, px=2., **k):
    if ONLY and name not in ONLY: return
    ob = observe(t, px=px, **k); th, cov = fit(ob, t, spin_known, spin_fixed, px=0.3 if "pixel" in k.get("off", ()) else px)
    p, s = predict(th, rho=RHO), ob["truth"]; r = dict(land_x=stats(p["land"][:, 0]-s["land"][:, 0]), land_y=stats(p["land"][:, 1]-s["land"][:, 1]), net_z=stats(p["net_z"]-s["net_z"]),
        elev=stats(th[:, 4]-t["elev"]), speed=stats(th[:, 3]-t["speed"]), spin=stats(th[:, 6]-t["spin"]), frames=float(ob["mask"].sum(1).mean()))
    for tag, kw in dict(d1=dict(d_elev=1.), d2=dict(d_elev=2.), v5=dict(speed_factor=1.05)).items():
        a, b = counterfactual(th, rho=RHO, **kw), fly(t, **kw); td = b["land"][:, 0]-s["land"][:, 0]
        r[tag] = dict(err=stats(a["land"][:, 0]-p["land"][:, 0]-td), true=float(td.mean()), const=stats(td-td.mean()), net=stats((a["net_z"]-p["net_z"])-(b["net_z"]-s["net_z"])))
    res[name] = r; print(f"{name:26s} 落点x rmse {r['land_x']['rmse']:.2f} med {r['land_x']['med']:.2f} p90 {r['land_x']['p90']:.2f} | y {r['land_y']['rmse']:.2f} | 网高 {r['net_z']['rmse']*100:.1f}cm | 仰角 {r['elev']['rmse']:.2f} 速 {r['speed']['rmse']:.2f} 转 {r['spin']['rmse']:.0f} | Δ+2° err {r['d2']['err']['rmse']:.2f} 真 {r['d2']['true']:.2f} 常数法 {r['d2']['const']['rmse']:.2f}", flush=True)
one("主设定")
for f in (30, 120, 240): one(f"帧率{f}", fps=f)
for p in (1., 4., 8.): one(f"像素误差{p:g}", px=p)
for c in (0.01, 5., 10.): one(f"角点误差{c:g}", corner=c)
for w in (.15, .25, .6, .8): one(f"只看前{w}s", window=w)
one("看完整段飞行", full=True)
for f in (30, 120, 240): one(f"整段+帧率{f}", full=True, fps=f)
for c in ("后方高1.2m", "后方高4m"): one("整段+"+c, full=True, cam=c)
one("整段+无击球声对时", full=True, late=True)
for c in list(CAMS)[1:]: one(c, cam=c)
one("转速固定1700", spin_fixed=1700); one("转速固定0", spin_fixed=1)
for o in ("spin", "aero", "wind", "air", "pixel", "calib", "x0"):
    one("去掉:"+o, t=neutral(t0, (o,)), off=(o,), spin_known=o == "spin")
one("去掉:spin+aero", t=neutral(t0, ("aero",)), off=("aero",), spin_known=True)
one("去掉:pixel+calib+x0", off=("pixel", "calib", "x0"))
for f in (30, 60, 240): one(f"帧率{f}+噪声逐帧独立", fps=f, corr=0.)
for f in (30, 60, 120, 240): one(f"帧率{f}+无击球声对时", fps=f, late=True)
one("强风5m/s", t=sample(N, 21, wind=5.))
one("30帧+像素4", fps=30, px=4.); one("240帧+像素4", fps=240, px=4.)
json.dump(res, open(OUT/"03_measurement.json", "w"), ensure_ascii=False, indent=1)
