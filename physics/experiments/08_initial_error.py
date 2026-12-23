"""初始误差怎么传到落点：是否混沌；三维坐标测到多准、落点能多准；加速度能不能直接量。"""
from world import *; import json
from rehit_physics.fit import run, PRIOR, _H
R = {}; n = 1000; t = neutral(sample(n, 11), ALL)
# ---- 1. 小扰动：斜率约等于 1 就不是混沌
def land(**d):
    v, w = launch_to_vectors(t["speed"]*(1+d.get("speed", 0)), t["elev"]+d.get("elev", 0), t["azim"], t["spin"]*(1+d.get("spin", 0)))
    return simulate(t["p0"]+[d.get("x", 0), 0, d.get("z", 0)], v, w, rho=RHO, dt=1/240)["land"]
b = land(); R["linearity"] = {}
for k, unit, eps in [("elev", "度", [.001, .01, .1, 1.]), ("speed", "比例", [.0001, .001, .01, .1]), ("spin", "比例", [.001, .01, .1, 1.]), ("z", "米", [.0001, .001, .01, .1])]:
    y = [float(np.median(np.abs(land(**{k: e})[:, 0]-b[:, 0]))) for e in eps]; sl = float(np.polyfit(np.log(eps), np.log(y), 1)[0])
    R["linearity"][k] = dict(eps=eps, dx=y, slope=sl, unit=unit); print(k, np.round(y, 5), "slope", round(sl, 3))
# ---- 2. 单靠一项，把落点误差压到 0.5 m 需要多准（中位斜率）
g1 = {k: float(np.mean(np.abs(land(**{k: e})[:, 0]-land(**{k: -e})[:, 0])/(2*e))) for k, e in [("elev", .1), ("speed", .003), ("z", .01), ("x", .01)]}
v0 = float(np.mean(t["speed"])); R["per_unit"] = dict(elev_per_deg=g1["elev"], speed_per_mps=g1["speed"]/v0, z_per_m=g1["z"], x_per_m=g1["x"], mean_speed=v0)
R["need_for_0.5m"] = dict(elev_deg=.5/g1["elev"], speed_mps=.5*v0/g1["speed"], z_m=.5/g1["z"], x_m=.5/g1["x"]); print(R["per_unit"], R["need_for_0.5m"])
# ---- 3. 加速度：逐帧差分 vs 用一段轨迹拟合（解析式，再用随机数核对）
s, fps, T = .02, 60, .4; g = np.random.default_rng(0); z = g.normal(0, s, (20000, int(T*fps)+1)); tt = np.arange(z.shape[1])/fps
dec = float(np.mean(RHO*np.pi*.033**2/(2*.0577)*.51*t["speed"]**2)); A = np.stack([np.ones_like(tt), tt, tt**2/2], 1); P = np.linalg.pinv(A)
R["accel"] = dict(sigma_pos_m=s, fps=fps, diff_v=float(np.std((z[:, 2:]-z[:, :-2])*fps/2)), diff_a=float(np.std((z[:, 2:]-2*z[:, 1:-1]+z[:, :-2])*fps**2)), fit_v0=float(np.std(z@P[1])), fit_a=float(np.std(z@P[2])), true_drag_decel=dec); print(R["accel"])
# ---- 4. 三维坐标误差 -> 落点误差。直接拟合三维点，不经过相机
def fit3d(obs, sig, x_prior_sd=3., iters=12, every=4):
    m, F = obs.shape[:2]; mu = np.repeat(PRIOR["mean"][None], m, 0); mu[:, :3] = obs[:, 0]; sd = PRIOR["sd"].copy(); sd[:3] = x_prior_sd; th = mu.copy()
    d = obs[:, 6]-obs[:, 0]; th[:, 3] = np.linalg.norm(d, axis=1)*10; th[:, 4] = np.degrees(np.arcsin(np.clip(d[:, 2]/np.linalg.norm(d, axis=1), -1, 1)))+1; th[:, 5] = np.degrees(np.arctan2(d[:, 1], d[:, 0])); lam = np.full(m, 1e-3)
    res = lambda q, r=1: np.concatenate([((run(q, rho=RHO, t_max=(F-1)/60+1e-9, dt=1/60, frame_every=1)["frames"][:, :F]-np.repeat(obs, r, 0))/sig).reshape(len(q), -1), (q-np.repeat(mu, r, 0))/sd], 1)
    r = res(th); c = (r*r).sum(1)
    for _ in range(iters):
        J = ((res(np.repeat(th, 8, 0)+np.tile(np.diag(_H), (m, 1)), 8).reshape(m, 8, -1)-r[:, None])/_H[None, :, None]).transpose(0, 2, 1); A = np.einsum("nki,nkj->nij", J, J); D = np.einsum("nii->ni", A)
        q = th-np.linalg.solve(A+(lam[:, None]*D)[..., None]*np.eye(8), np.einsum("nki,nk->ni", J, r)[..., None])[..., 0]; q[:, 7] = q[:, 7].clip(.2, 1); q[:, 3] = q[:, 3].clip(8, 70); r2 = res(q); c2 = (r2*r2).sum(1); ok = c2 < c
        th[ok], r[ok], c[ok] = q[ok], r2[ok], c2[ok]; lam = np.where(ok, lam*.2, lam*8)
    return th
m = 1500; full = sample(m, 81); R["precision"] = {}
for name, w in [("真实世界（风、旋转、空气都不知道）", full), ("理想世界（无风、空气系数已知，转速不知道）", neutral(full, ("aero", "wind", "air")))]:
    sim = fly(w, frame_every=4, n_frames=25, t_max=3.5); base = fly(w)["land"][:, 0]; R["precision"][name] = {}
    for sg in (.001, .003, .01, .03, .1):
        g = np.random.default_rng(5); th = fit3d(sim["frames"][:, :25]+g.normal(0, sg, (m, 25, 3)), sg); e = predict(th, rho=RHO)["land"][:, 0]-base
        R["precision"][name][str(sg)] = dict(**stats(e), speed=rmse(th[:, 3]-w["speed"]), elev=rmse(th[:, 4]-w["elev"]), spin=rmse(th[:, 6]-w["spin"])); print(name[:4], sg, {k: round(v, 3) for k, v in R["precision"][name][str(sg)].items()}, flush=True)
# ---- 5. 手机单机位：各个状态量测到多准；误差之间互相抵消多少
t2 = sample(2000, 22); R["phone"] = {}
for name, kw in [("后方 2.5 m，前 0.4 秒", {}), ("后方 4 m，前 0.4 秒", dict(cam="后方高4m")), ("侧面，前 0.4 秒", dict(cam="侧面高2.5m")), ("后方 2.5 m，看到落地", dict(full=True))]:
    ob = observe(t2, **kw); th, _ = fit(ob); p = predict(th, rho=RHO); e = p["land"][:, 0]-ob["truth"]["land"][:, 0]
    d = dict(x0=th[:, 0]-t2["p0"][:, 0], z0=th[:, 2]-t2["p0"][:, 2], speed=th[:, 3]-t2["speed"], elev=th[:, 4]-t2["elev"], spin=th[:, 6]-t2["spin"])
    R["phone"][name] = dict(land=stats(e), **{k: rmse(v) for k, v in d.items()}, corr_speed_elev=float(np.corrcoef(d["speed"], d["elev"])[0, 1]), corr_x0_speed=float(np.corrcoef(d["x0"], d["speed"])[0, 1]),
        naive=float(np.sqrt((d["x0"].std()*g1["x"])**2+(d["z0"].std()*g1["z"])**2+(d["speed"].std()*g1["speed"]/v0)**2+(d["elev"].std()*g1["elev"])**2))); print(name, json.dumps(R["phone"][name], ensure_ascii=False, default=float), flush=True)
json.dump(R, open(OUT/"08_initial_error.json", "w"), ensure_ascii=False, indent=1)
