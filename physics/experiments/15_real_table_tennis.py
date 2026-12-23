"""检验 A：真实乒乓球。只看飞行前一段，预测第一次弹跳的位置，和真实弹跳比；再用模拟造同样条件的球做一遍。
数据：Achterhold 等 (L4DC 2023)，CC BY 4.0，https://keeper.mpdl.mpg.de/d/da55cfe1cafa4a40b6cd/ 的 trajectory_data.tgz。
用法：python 15_real_table_tennis.py <解压后的文件夹>（要装 h5py；数据不放进仓库）"""
import sys, json, glob, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import numpy as np, h5py
from rehit_physics.flight import simulate, Ball, RPM
OUT = pathlib.Path(__file__).parents[1]/"results"; TT = Ball(.0027, .02); FPS, RHO = 180, 1.2; H = np.array([1e-3]*3+[1e-2]*3+[5., 5., 1e-3])
D = []
for f in sorted(glob.glob(sys.argv[1]+"/lp7.hdf5")+glob.glob(sys.argv[1]+"/lp9[1-5].hdf5")):
    g = h5py.File(f)["processed"]
    for k in g:
        p = g[k]["positions"][:]; i = g[k]["frame_indices"][:]; D.append((k, p, i-i[0], int(g[k].attrs["first_up_idx"])))
# ---- 真实弹跳点：弹跳前 12 点、弹跳后 12 点各拟合一条抛物线，交点就是弹跳
def bounce(p, i, u):
    a, b = slice(u-13, u-1), slice(u+1, u+13); t = i/FPS; f = lambda s, c: np.polyfit(t[s]-t[u], p[s, c], 2)
    A, B = f(a, 2), f(b, 2); r = np.roots(A-B); r = r[np.isreal(r)].real; tb = r[np.argmin(np.abs(r))]
    return np.array([np.polyval(f(a, 0), tb), np.polyval(f(a, 1), tb), np.polyval(A, tb), tb+t[u]])
Bn = np.array([bounce(p, i, u) for _, p, i, u in D]); zt = float(np.median(Bn[:, 2])); print("球数", len(D), "弹跳时球心高", zt, "离散 mm", np.std(Bn[:, 2])*1e3, "飞行秒", np.quantile(Bn[:, 3], [.05, .5, .95]).round(3))
N = len(D); F = max(int(i[u-1]) for _, _, i, u in D)+1; Y = np.full((N, F, 3), np.nan)
for n, (_, p, i, u) in enumerate(D): Y[n, i[:u-1]] = p[:u-1]
Y[..., 2] += TT.radius-zt; test = np.arange(N) % 2 == 1; T = Bn[:, 3]


def vec(q):
    h = q[:, 3:5]/np.linalg.norm(q[:, 3:5], axis=1)[:, None]                 # 上旋轴：水平面内垂直于前进方向；侧旋轴：竖直
    return q[:, 3:6], np.stack([-h[:, 1]*q[:, 6], h[:, 0]*q[:, 6], q[:, 7]], 1)*RPM
def fly(q, frames=None, t_max=1.3):
    v, w = vec(q); return simulate(q[:, :3], v, w, rho=RHO, cd=q[:, 8], ball=TT, dt=1/FPS, t_max=t_max, frame_every=1 if frames else None, n_frames=frames)
def fit(Y, sig, mu, sd, iters=15):
    n, F = Y.shape[:2]; ok = ~np.isnan(Y); Z = np.where(ok, Y, 0); q = np.zeros((n, 9)); q[:, 6:] = mu
    for j in range(n):
        m = np.where(ok[j, :, 0])[0]; m = m[:max(12, len(m)//2)]; q[j, :3], q[j, 3:6] = (np.polynomial.polynomial.polyfit(m/FPS, Y[j, m], 2)[:2])
    P = 9; lam = np.full(n, 1e-3)
    def res(q, r=1):
        fr = fly(q, F, t_max=(F-1)/FPS+1e-9)["frames"][:, :F]; e = np.where(np.repeat(ok, r, 0), (fr-np.repeat(Z, r, 0))/sig, 0)
        return np.concatenate([e.reshape(len(q), -1), (q[:, 6:]-mu)/sd], 1)
    r = res(q); c = (r*r).sum(1)
    for _ in range(iters):
        J = ((res(np.repeat(q, P, 0)+np.tile(np.diag(H), (n, 1)), P).reshape(n, P, -1)-r[:, None])/H[None, :, None]).transpose(0, 2, 1)
        A = np.einsum("nki,nkj->nij", J, J); d = np.einsum("nii->ni", A); s = np.linalg.solve(A+(lam[:, None]*d)[..., None]*np.eye(P), np.einsum("nki,nk->ni", J, r)[..., None])[..., 0]
        q2 = q-s; q2[:, 8] = q2[:, 8].clip(.05, 1.5); r2 = res(q2); c2 = (r2*r2).sum(1); g = c2 < c; q[g], r[g], c[g] = q2[g], r2[g], c2[g]; lam = np.where(g, lam*.2, lam*8)
    return q, c
cut = lambda Y, s: np.where((np.arange(Y.shape[1]) <= round(s*FPS))[None, :, None], Y, np.nan)[:, :int(round(s*FPS))+1]
S = np.array([.0005, .0012, .0007])                                              # 逐点噪声：三次多项式局部残差的中位数（米）
# ---- 用一半球的完整飞行，估计旋转和阻力的「群体分布」，当作另一半球的先验
q, c = fit(Y[~test], S, np.array([0, 0, .45]), np.array([3000., 3000., .3])); good = np.abs(q[:, 6]) < 6000
mu, sd = np.median(q[:, 6:], 0), 1.4826*np.median(np.abs(q[:, 6:]-np.median(q[:, 6:], 0)), 0); print("训练半：上旋、侧旋、CD 中位", mu.round(2), "散布", sd.round(2), "残差/自由度", float(np.median(c/(np.isfinite(Y[~test]).sum((1, 2))-6))))
def stats(e): return dict(med=float(np.median(e)), rmse=float(np.sqrt(np.mean(e**2))), p90=float(np.quantile(e, .9)), n=int(len(e)))
Yt, Bt, Tt = Y[test], Bn[test], T[test]; R = dict(n=N, n_test=int(test.sum()), noise_mm=(S*1e3).tolist(), flight_s=float(np.median(T)), prior=dict(mean=mu.tolist(), sd=sd.tolist()), runs=[])
qf, _ = fit(Yt, S, mu, sd); g = np.random.default_rng(0)                          # 模拟孪生：同样的出球条件，旋转和阻力从同一分布抽
qs = qf.copy(); qs[:, 6:] = mu+sd*g.normal(size=(len(qf), 3)); qs[:, 8] = qs[:, 8].clip(.1); sim = fly(qs, F)
print("看完整段的弹跳点还原误差 mm", stats(np.linalg.norm(fly(qf)["land"]-Bt[:, :2], axis=1)*1e3))
# 第二种模拟：噪声不用白噪声，而是搬用训练半真实球完整拟合后剩下的残差曲线（带相关性）
fr = fly(q, F)["frames"][:, :F]; E = Y[~test]-fr; E = np.stack([np.stack([np.interp(np.arange(F), np.where(np.isfinite(e[:, k]))[0], e[np.isfinite(e[:, k]), k]) for k in range(3)], 1) for e in E])
ac = float(np.mean([np.corrcoef(e[:-9, k], e[9:, k])[0, 1] for e in E for k in range(3)])); R["resid"] = dict(rms_mm=(np.sqrt(np.mean(E**2, (0, 1)))*1e3).tolist(), autocorr_50ms=ac); print("完整拟合残差 mm", R["resid"])
pick = E[g.integers(0, len(E), len(qf))]
for w in (.1, .2, .3, .4):
    sg = np.maximum(S, .003); Ys = np.where(np.isnan(Yt), np.nan, sim["frames"][:, :F])+pick
    e = np.linalg.norm(fly(fit(cut(Yt, w), sg, mu, sd)[0])["land"]-Bt[:, :2], axis=1); es = np.linalg.norm(fly(fit(cut(Ys, w), sg, mu, sd)[0])["land"]-sim["land"], axis=1)
    R.setdefault("runs_resid", []).append(dict(seen_s=w, seen_frac=float(np.median(w/Tt)), real=stats(e), sim=stats(es))); print("残差搬用", w, "真实", {k: round(v*100, 1) for k, v in stats(e).items() if k != "n"}, "模拟", {k: round(v*100, 1) for k, v in stats(es).items() if k != "n"}, flush=True)
for extra in (0, .003, .01, .03):
    s = np.sqrt(S**2+extra**2); nz = g.normal(size=Yt.shape)
    Yr = Yt+extra*nz; Ys = np.where(np.isnan(Yt), np.nan, sim["frames"][:, :F])+s*nz
    for w in (.1, .2, .3, .4):
        e = np.linalg.norm(fly(fit(cut(Yr, w), s, mu, sd)[0])["land"]-Bt[:, :2], axis=1); es = np.linalg.norm(fly(fit(cut(Ys, w), s, mu, sd)[0])["land"]-sim["land"], axis=1)
        R["runs"].append(dict(extra_m=extra, seen_s=w, seen_frac=float(np.median(w/Tt)), real=stats(e), sim=stats(es), ratio_med=float(np.median(e)/np.median(es)), ratio_rmse=float(np.sqrt(np.mean(e**2)/np.mean(es**2)))))
        z = R["runs"][-1]; print(f"加噪 {extra*1e3:.0f} mm 看 {w}s ({z['seen_frac']:.0%}) 真实 中位 {z['real']['med']*100:.1f} 均方根 {z['real']['rmse']*100:.1f} cm | 模拟 {z['sim']['med']*100:.1f} {z['sim']['rmse']*100:.1f} | 比 {z['ratio_med']:.2f} {z['ratio_rmse']:.2f}", flush=True)
json.dump(R, open(OUT/"15_real_table_tennis.json", "w"), ensure_ascii=False, indent=1)
