"""模拟、统计、混合三种做法比较。合成球带有拟合模型没有的效应；另用偏差更大的「重偏差」世界再比一次。"""
from world import *; import json
from scipy.interpolate import RegularGridInterpolator
SIZES = (10, 20, 50, 100, 300, 1000); SEEDS = 20; FPS = 60; W = .4
DS = np.array([-1000, -500, 0, 500, 1000.]); DC = np.array([-.1, 0, .1, .2])

def prepare(t, seed):
    ob = observe(t, fps=FPS, window=W, seed=seed); th, _ = fit(ob); s = ob["truth"]; n = len(th); k = np.arange(ob["mask"].shape[1])/FPS/W
    A = np.stack([np.ones_like(k), k, k*k], 1); px = np.zeros((n, 6))
    for i in range(n): m = ob["mask"][i]; px[i] = np.linalg.lstsq(A[m], ob["pix"][i][m], rcond=None)[0].ravel()
    def grid(q0): 
        out = np.zeros((n, len(DS), len(DC), 2))
        for a, d in enumerate(DS):
            for b, c in enumerate(DC):
                q = q0.copy(); q[:, 6] = np.maximum(q[:, 6]+d, 1); q[:, 7] += c; r = run_(q); out[:, a, b, 0] = r["land"][:, 0]; out[:, a, b, 1] = r["net_z"]
        return out
    run_ = lambda q: FT.run(q, rho=RHO, dt=1/60)
    up = th.copy(); up[:, 4] += 2; tr = fly(t, 2.)
    y = np.stack([s["land"][:, 0], s["net_z"]], 1)
    return dict(px=np.c_[px, ob["x0_obs"]], th=th[:, :6], th2=up[:, :6], g=grid(th), g2=grid(up), y=y, dy=tr["land"][:, 0]-s["land"][:, 0], ok=s["clear"] >= 0)

FS, FC = np.linspace(-1000, 1000, 41), np.linspace(-.1, .2, 31)
def interp(G, ds, dc):      # 双线性插值：全体球共用一组 (转速修正, CD 修正)
    i = min(int(np.searchsorted(DS, ds, "right"))-1, len(DS)-2); j = min(int(np.searchsorted(DC, dc, "right"))-1, len(DC)-2)
    a, b = (ds-DS[i])/(DS[i+1]-DS[i]), (dc-DC[j])/(DC[j+1]-DC[j]); return (1-a)*(1-b)*G[:, i, j]+a*(1-b)*G[:, i+1, j]+(1-a)*b*G[:, i, j+1]+a*b*G[:, i+1, j+1]
def calib_phys(G, y):       # 用训练球校准两个全局物理参数，带先验
    best = None
    for ds in FS:
        for dc in FC:
            e = interp(G, ds, dc)-y; c = np.sum(e[:, 0]**2)+np.sum((e[:, 1]/.1)**2)+(ds/500)**2+(dc/.05)**2
            if best is None or c < best[0]: best = (c, ds, dc)
    return best[1:]

def quad(X): i, j = np.triu_indices(X.shape[1]); return np.c_[X, X[:, i]*X[:, j]]
class Reg:
    """线性岭回归、二次岭回归、RBF 核回归里用交叉验证选一个；allow_zero 时还可以选「不修正」。"""
    def __init__(s, X, y, allow_zero=False):
        s.m, s.s = X.mean(0), X.std(0)+1e-9; Z = (X-s.m)/s.s; s.Z = Z; s.ym = y.mean(); n = len(y); r = y-s.ym
        f = np.arange(n) % min(5, n); cand = []
        for kind in ("lin", "quad", "rbf.03", "rbf.1"):
            K = s.K(kind, Z, Z)
            for lam in (.01, .1, 1., 10., 100.):
                e = 0
                for q in range(f.max()+1):
                    a, b = f != q, f == q; mu = r[a].mean(); e += np.sum((K[np.ix_(b, a)]@np.linalg.solve(K[np.ix_(a, a)]+lam*np.eye(a.sum()), r[a]-mu)+mu-r[b])**2)
                cand.append((e, kind, lam))
        if allow_zero: cand.append((np.sum(y**2), "zero", 0))
        _, s.kind, s.lam = min(cand); s.a = None if s.kind == "zero" else np.linalg.solve(s.K(s.kind, Z, Z)+s.lam*np.eye(n), r)
    def K(s, kind, A, B):
        if kind == "lin": return A@B.T
        if kind == "quad": return quad(A)@quad(B).T/4
        g = float(kind[3:]); return 30*np.exp(-g*((A**2).sum(1)[:, None]+(B**2).sum(1)-2*A@B.T))
    def __call__(s, X):
        if s.kind == "zero": return np.zeros(len(X))
        return s.K(s.kind, (X-s.m)/s.s, s.Z)@s.a+s.ym

def experiment(heavy):
    P = prepare(sample(2500, 51, heavy=heavy), 1); T = {"同分布": prepare(sample(1200, 61, heavy=heavy), 2), "转速3300": prepare(sample(800, 62, heavy=heavy, spin=3300), 3),
         "球速+25%": prepare(sample(800, 63, heavy=heavy, speed_mult=1.25), 4), "风5m/s": prepare(sample(800, 64, heavy=heavy, wind=5.), 5)}
    pool = np.where(P["ok"])[0]; R = {}
    for name, D in T.items(): o = D["ok"]; R[name] = {"物理(不校准)": [rmse(interp(D["g"], 0, 0)[o, 0]-D["y"][o, 0])], "标准差": float(D["y"][o, 0].std())}
    for n in SIZES:
        for seed in range(SEEDS):
            i = np.random.default_rng(1000*n+seed).choice(pool, n, replace=False); y = P["y"][i]; ds, dc = calib_phys(P["g"][i], y)
            base = interp(P["g"][i], ds, dc); s1 = Reg(P["px"][i], y[:, 0]); s2 = Reg(P["th"][i], y[:, 0]); h = Reg(np.c_[P["th"][i], base], y[:, 0]-base[:, 0], True); hz = Reg(P["px"][i], y[:, 1])
            for name, D in T.items():
                o = D["ok"]; b = interp(D["g"], ds, dc); b2 = interp(D["g2"], ds, dc); e = lambda v: rmse(v[o]-D["y"][o, 0]); d = lambda v: rmse(v[o]-D["dy"][o])
                put = lambda k, v: R[name].setdefault(k, {}).setdefault(str(n), []).append(v); hy = lambda th, bb: h(np.c_[th, bb])
                put("物理+校准", e(b[:, 0])); put("统计(像素特征)", e(s1(D["px"]))); put("统计(出球参数特征)", e(s2(D["th"]))); put("混合", e(b[:, 0]+hy(D["th"], b)))
                put("Δ物理+校准", d(b2[:, 0]-b[:, 0])); put("Δ统计", d(s2(D["th2"])-s2(D["th"]))); put("Δ混合", d(b2[:, 0]-b[:, 0]+hy(D["th2"], b2)-hy(D["th"], b))); put("Δ常数", d(np.full(len(o), 2.0)))
                put("网高物理", rmse(b[:, 1]-D["y"][:, 1])); put("网高统计", rmse(hz(D["px"])-D["y"][:, 1]))
        print(("重偏差 " if heavy else "轻偏差 ")+f"n={n}", flush=True)
        for name in T: print("   ", name, "sd %.2f 不校准 %.2f" % (R[name]["标准差"], R[name]["物理(不校准)"][0]), {k: round(float(np.mean(v[str(n)])), 2) for k, v in R[name].items() if isinstance(v, dict)}, flush=True)
    return R
json.dump({"轻偏差": experiment(False), "重偏差": experiment(True)}, open(OUT/"05_sim_vs_stat.json", "w"), ensure_ascii=False)
