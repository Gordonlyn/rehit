"""网球不是刚体：击球、飞行、落地三段各差多少。每一项给一个偏大的上限，再看落点动多少。"""
from world import *; import json
n = 1000; t = neutral(sample(n, 11), ALL); R = {}
from rehit_physics.flight import Ball, _accel
v, w = launch_to_vectors(t["speed"], t["elev"], t["azim"], t["spin"]); K = lambda m, d: Ball(mass=m, radius=d/2)

def land(**kw): return simulate(t["p0"], v, w, **{**dict(rho=RHO, dt=1/240), **kw})
base = land(); X = base["land"][:, 0]; dx = lambda s, ref=X: float(np.mean(np.abs(s["land"][:, 0]-ref)))
def put(k, val, note): R[k] = dict(dx_m=val, note=note); print(f"{k:30s} {val*100:8.2f} cm  {note}")
# --- 飞行
def early(mult, T, dt=1/2000):          # 离拍后 T 秒内阻力乘 mult，之后正常
    c = dict(R=.033, k=np.full(n, RHO*np.pi*.033**2/(2*.0577)), cd=np.full(n, .51*mult), cd_spin=np.zeros(n), cl_scale=np.ones(n), cl_off=np.zeros(n), shear=False, has_cdspin=False, wind=np.zeros((n, 3)))
    p, u = t["p0"].copy(), v.copy()
    for _ in range(round(T/dt)):
        a1 = _accel(p, u, w, c); a2 = _accel(p, u+dt/2*a1, w, c); p = p+dt*u+dt*dt/2*a1; u = u+dt*a2
    return simulate(p, u, w, rho=RHO, dt=1/240)
put("离拍后形变回弹", float(np.mean(np.abs(early(1.2, .01)["land"][:, 0]-early(1., .01)["land"][:, 0]))), "上限：离拍后 10 毫秒内阻力大 20%")
q = .5*RHO*.51*np.pi*.033**2*np.mean(t["speed"]**2); k = 80.07/.0065; put("飞行中被风压扁", 0., f"空气阻力 {q:.2f} N，按 ITF 压缩试验（18 磅力压 0.56–0.74 cm）的刚度算，压扁 {q/k*1000:.2f} mm")
R["飞行中被风压扁"]["squash_mm"] = float(q/k*1000)
sp = simulate(t["p0"], v, w, rho=RHO, dt=1/240, spin_tau=float(np.mean(base["t_land"])/-np.log(1-.14))); put("转速衰减", dx(sp), "整段飞行转速掉 14%（Tarnowski 2004，转引自 Spurr 2017）")
hi, lo = land(ball=K(.056, .0686)), land(ball=K(.0594, .0654)); put("球的大小和重量", dx(hi), "ITF 允许范围 56.0–59.4 g、6.54–6.86 cm；最大最轻的球和默认球比"); R["球的大小和重量"].update(other_side_m=dx(lo), between_extremes_m=dx(hi, lo["land"][:, 0]))
hi, lo = land(cd=.51*1.1), land(cd=.51*.9); put("绒毛起毛或磨秃", dx(hi, lo["land"][:, 0])/2, "阻力 ±10%（Mehta 等 2008 综述转述 Chadwick 和 Haake）")
bias = land(cd=.596); put("阻力系数取错", dx(bias), "0.51 换成 0.60。0.60 是 PhysLift 从 156 条真实球路拟合的 0.0212/m 折算")
# --- 击球：接触 4–5.5 ms，不是一个瞬间
hv = np.linalg.norm(v[:, :2], axis=1); put("击球不是一瞬间", float(np.mean(hv)*.0055/2), "接触最长 5.5 ms（Goodwill 2002），起点取错半个接触时间，球已走的距离，上限")
cam = np.array([-6.5, 0, 2.5]); D = np.linalg.norm(t["p0"]-cam, axis=1); put("声音晚到", float(np.mean(hv*D/346.)), f"手机离击球点 {D.mean():.1f} m，声音晚到 {D.mean()/346*1000:.0f} 毫秒，这段时间球已飞出的距离")
# --- 落地：落点是一片，不是一个点
p2 = land(t_max=3.5); eps = 1/240
fr = simulate(t["p0"], v, w, rho=RHO, dt=eps, frame_every=1, n_frames=600)["frames"]; i = np.floor(p2["t_land"]/eps).astype(int); j = np.arange(n); vh = np.linalg.norm((fr[j, i]-fr[j, i-1])[:, :2], axis=1)/eps; vz = np.abs((fr[j, i]-fr[j, i-1])[:, 2])/eps
put("落点其实是一道擦痕", float(np.mean(vh)*.004), f"落地水平速度 {vh.mean():.1f} m/s、竖直 {vz.mean():.1f} m/s，接触按 4 毫秒，上限（没算地面摩擦减速）")
e = .75; put("把球当完全弹性的刚体，第二落点", float(np.mean(vh*2*vz/9.81)*(1-e)), "竖直恢复系数 0.75 对 1（ITF 落球试验约 0.73–0.76），忽略空气；只影响弹起以后")
# --- 反事实：抬高 2 度时球速、转速不会原地不动（拍线和球都会变形，挥拍一改全变）
def cf(de, ds=0., dr=0.): a, b = launch_to_vectors(t["speed"]*(1+ds), t["elev"]+de, t["azim"], t["spin"]*(1+dr)); return simulate(t["p0"], a, b, rho=RHO, dt=1/240)["land"][:, 0]-X
R["counterfactual"] = {}
for name, a in [("只抬高 2 度", (2, 0, 0)), ("抬高 2 度，球速少 2%", (2, -.02, 0)), ("抬高 2 度，转速多 10%", (2, 0, .1)), ("抬高 2 度，球速少 2%、转速多 10%", (2, -.02, .1)), ("抬高 2 度，球速少 5%、转速多 20%", (2, -.05, .2))]:
    d = cf(*a); R["counterfactual"][name] = dict(mean=float(d.mean()), shorter=float(np.mean(d < 0))); print(name, round(d.mean(), 2), "反而更近的比例", np.mean(d < 0))
json.dump(R, open(OUT/"09_rigid_body.json", "w"), ensure_ascii=False, indent=1)
