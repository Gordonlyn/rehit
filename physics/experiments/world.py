"""合成「真实世界」：比拟合模型多出转速相关阻力、逐球升力波动、转速衰减、侧旋、有切变的风、空气密度变化。"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import numpy as np
from rehit_physics import *
from rehit_physics.flight import simulate, launch_to_vectors, NET_X
from rehit_physics.camera import REAR_POINTS
from rehit_physics import fit as FT
OUT = pathlib.Path(__file__).parents[1]/"results"
RHO = float(air_density(25, 0))
ALL = ("spin", "aero", "wind", "air", "pixel", "calib", "x0")


def sample(n, seed, spin=None, speed_mult=1.0, wind=None, heavy=False, elev_sd=1.8, z=(.95, .15)):
    g = np.random.default_rng(seed); exp = g.random(n) < .5
    sp = np.where(exp, g.normal(110.8, 13.2, n), g.normal(94.3, 10., n)).clip(65, 150)/3.6*speed_mult
    rpm = np.where(exp, g.normal(2130, 432, n), g.normal(1592, 374, n)).clip(200, 4000) if spin is None else g.normal(spin, 200, n)
    p0 = np.stack([g.normal(-.3, .5, n), g.normal(-2.5, .8, n), g.normal(*z, n).clip(.4, 2.)], 1)
    az = np.degrees(np.arctan2(g.normal(2.3, .8, n)-p0[:, 1], 20.5-p0[:, 0]))
    # 球员自己的瞄准：无风、平均球条件下打到 x≈20.5 m 的仰角，再加执行误差
    lo, hi = np.full(n, -5.), np.full(n, 30.)
    for _ in range(18):
        m = (lo+hi)/2; v, w = launch_to_vectors(sp, m, az, rpm)
        far = simulate(p0, v, w, rho=RHO, cd=.53, dt=1/60)["land"][:, 0] > 20.5; hi = np.where(far, m, hi); lo = np.where(far, lo, m)
    el = (lo+hi)/2 + g.normal(0, elev_sd, n)
    t = dict(p0=p0, speed=sp, elev=el, azim=az, spin=rpm, side=g.normal(0, 300, n), cd=g.normal(.53, .03, n), cd_spin=g.uniform(0, 1, n),
             cl_scale=g.normal(1, .15, n), cl_off=g.normal(0, .02, n), rho=air_density(g.normal(25, 5, n), g.uniform(0, 100, n)), tau=np.full(n, 6.),
             wind=np.stack([g.normal(0, 1.5, n), g.normal(0, 1.5, n), np.zeros(n)], 1))
    if wind is not None: t["wind"][:, 0] = wind*np.where(g.random(n) < .5, 1, -1)
    if heavy: t["cd"] = g.normal(.62, .04, n); t["cl_scale"] = g.normal(1.3, .2, n); t["tau"][:] = 3.
    return t


def fly(t, d_elev=0., speed_factor=1., **kw):
    v, w = launch_to_vectors(t["speed"]*speed_factor, t["elev"]+d_elev, t["azim"], t["spin"], t["side"])
    wind = t["wind"]
    if "gust" in t: wind = lambda i: t["wind"]+t["gust"][:, min(i, t["gust"].shape[1]-1)]     # 只用于 dt=1/240
    return simulate(t["p0"], v, w, rho=t["rho"], cd=t["cd"], cd_spin=t["cd_spin"], cl_scale=t["cl_scale"], cl_off=t["cl_off"],
                    wind=wind, shear=True, spin_tau=t["tau"][0], **kw)


def neutral(t, off):
    """把某个因素换成拟合模型假设的样子（用来做「去掉一个误差来源」的分析）。"""
    t = {k: v.copy() for k, v in t.items()}
    if "spin" in off: pass                                     # 转速：在拟合端给真值
    if "aero" in off: t["cd"][:] = .51; t["cd_spin"][:] = 0; t["cl_scale"][:] = 1; t["cl_off"][:] = 0; t["side"][:] = 0; t["tau"][:] = 1e9
    if "wind" in off: t["wind"][:] = 0; t.pop("gust", None)
    if "air" in off: t["rho"][:] = RHO
    return t


CAMS = {"后方高2.5m": (Camera.look_at((-6.5, 0, 2.5), (11.9, 0, .4)), REAR_POINTS),
        "后方高1.2m": (Camera.look_at((-6.5, 0, 1.2), (11.9, 0, .9)), REAR_POINTS),
        "后方高4m": (Camera.look_at((-6.5, 0, 4.), (11.9, 0, -.4)), REAR_POINTS),
        # 侧面：中线右侧 11 m（双打边线外约 5.5 m）看近半场；四个点都在画面内：底线与对侧单打边线、网线与对侧单打边线、发球线与近侧单打边线、底线中点
        "侧面高2.5m": (Camera.look_at((6., -11., 2.5), (6., 0, .7)), np.array([[0, 4.115, 0], [11.885, 4.115, 0], [5.485, -4.115, 0], [0, 0, 0]], float))}


def observe(t, fps=60, px=2., corner=2., window=.4, cam="后方高2.5m", off=(), seed=1, d_elev=0., full=False, corr=.5, late=False, lag_ms=None):
    """返回拟合需要的观测。像素噪声：corr 比例的方差是 40 ms 相关的（追球误差不会逐帧独立），其余是白噪声。
    late=True：没有击球声对时，第一帧其实晚了 0–1 帧，而拟合不知道。
    lag_ms (n,)：把「听到击球声」当成「击球」，每球晚这么多毫秒（按 1/240 秒取整），而拟合不知道。"""
    g = np.random.default_rng(seed); n = len(t["speed"]); ev = int(240/fps)
    sim = fly(t, d_elev); C, pts = CAMS[cam]
    te = np.where(sim["clear"] < 0, np.where(np.isnan(sim["t_net"]), sim["t_land"], np.fmin(sim["t_net"], sim["t_land"])), sim["t_land"])
    kind = np.where((sim["clear"] < 0) & (sim["t_net"] < sim["t_land"]), 0, 1)
    tw = te if full else np.minimum(window, te)
    F = int(np.floor(tw.max()*fps+1e-6))+1; lag = g.integers(0, ev, n) if late else np.zeros(n, int)
    if lag_ms is not None: lag = np.rint(np.asarray(lag_ms)*.24).astype(int)
    fr = fly(t, d_elev, t_max=max(2.5, F/fps+.1), frame_every=1, n_frames=F*ev+int(lag.max()))["frames"]
    fr = np.take_along_axis(fr, (np.arange(F)[None]*ev+lag[:, None])[..., None], 1)
    k = np.arange(F)/fps; mask = (k[None] <= tw[:, None]+1e-9)
    pix = C.project(fr); mask &= (np.abs(pix[..., 0]-960) < 960) & (np.abs(pix[..., 1]-540) < 540)
    s = 0. if "pixel" in off else px; a = np.exp(-1/fps/.04); w = np.zeros((n, F, 2)); w[:, 0] = g.normal(size=(n, 2))
    e = g.normal(size=(n, F, 2)); white = g.normal(size=(n, F, 2))
    for i in range(1, F): w[:, i] = a*w[:, i-1]+np.sqrt(1-a*a)*e[:, i]
    pix = pix + s*(np.sqrt(corr)*w+np.sqrt(1-corr)*white)
    cp = C.project(pts[None]) + (0 if "calib" in off else corner)*g.normal(size=(n, 4, 2))
    cam_hat = calibrate(cp, pts, C.th[0]) if "calib" not in off else Camera(np.repeat(C.th, n, 0))
    x0 = t["p0"][:, 0] + g.normal(size=n)*(0.02 if "x0" in off else .3)
    end = None
    if full:   # 结束时刻只知道到最近一帧；对应的位置不确定度约 半帧×速度/√3，另加 3 cm
        tb = te + g.uniform(-.5, .5, n)/fps - (0 if lag_ms is None else lag/240); vend = np.where(kind == 0, 20., 9.); end = (kind, tb, np.sqrt((vend*.5/fps/np.sqrt(3))**2+.03**2))
    return dict(pix=pix, mask=mask, cam=cam_hat, fps=fps, x0_obs=x0, end=end, truth=sim, kind=kind, infl=np.sqrt((1-corr)+corr*(1+a)/(1-a)))


# infl：相邻帧误差相关时，多出来的帧不是独立证据，按有效样本数放大像素误差
def fit(ob, t=None, spin_known=False, spin_fixed=None, spin_sd=None, px=2., n_chunk=200):
    n = len(ob["x0_obs"]); th = np.zeros((n, 8)); cov = np.zeros((n, 8, 8))
    for i in range(0, n, n_chunk):
        s = slice(i, i+n_chunk); pr = {k: v.copy() for k, v in FT.PRIOR.items()}
        if spin_sd: pr["sd"][6] = spin_sd
        pix, x0 = ob["pix"][s], ob["x0_obs"][s]; end = None if ob["end"] is None else tuple(q[s] for q in ob["end"])
        kw = dict(sigma_px=max(px, .3)*ob["infl"], rho=RHO, end=end)
        if spin_known or spin_fixed is not None:
            pr["sd"][6] = 1.; vals = t["spin"][s] if spin_known else np.full(len(x0), float(spin_fixed))
            mu = np.repeat(pr["mean"][None], len(x0), 0); mu[:, 6] = vals; pr["mean"] = mu
        th[s], cov[s] = FT.fit_shot(pix, ob["mask"][s], Camera(ob["cam"].th[s]), ob["fps"], x0, prior=pr, **kw)
    return th, cov


rmse = lambda e: float(np.sqrt(np.mean(np.square(e))))
def stats(e): e = np.abs(e); return dict(rmse=rmse(e), med=float(np.median(e)), p90=float(np.quantile(e, .9)))


def gusts(n, seed, sd, length, speed, steps=600, dt=1/240):
    """阵风：沿球路相关的随机风。湍流尺度 length（米）按「球穿过不动的气团」换成相关时间 length/球速。
    sd (n,) 是顺风方向的标准差；侧向、竖向按 JCSS Probabilistic Model Code 式 17.17–17.18 取 0.75、0.5 倍。"""
    g = np.random.default_rng(seed); a = np.exp(-dt*np.asarray(speed)/np.broadcast_to(length, (n,)))[:, None]
    k = np.broadcast_to(sd, (n,))[:, None]*np.array([1, .75, .5]); w = np.zeros((n, steps, 3)); w[:, 0] = g.normal(size=(n, 3))
    for i in range(1, steps): w[:, i] = a*w[:, i-1]+np.sqrt(1-a*a)*g.normal(size=(n, 3))
    return w*k[:, None]
