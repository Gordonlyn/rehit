"""从像素轨迹反推出球参数（带先验的最小二乘，批量 LM），再预测落点和「改一点会怎样」。"""
import numpy as np
from .flight import simulate, launch_to_vectors, NET_X

# 参数顺序：x0, y0, z0, 球速, 仰角(度), 方位角(度), 上旋(rpm), CD
NAMES = ["x0", "y0", "z0", "speed", "elev", "azim", "spin", "cd"]
PRIOR = dict(mean=np.array([0, -2.5, 0.95, 28., 8., 12., 1700., 0.51]),
             sd=np.array([0.3, 3., 0.4, 8., 8., 15., 500., 0.05]))
_H = np.array([1e-3, 1e-3, 1e-3, 1e-2, 1e-2, 1e-2, 5., 1e-3])


def run(th, rho=1.20, **kw):
    v, om = launch_to_vectors(th[:, 3], th[:, 4], th[:, 5], th[:, 6])
    return simulate(th[:, :3], v, om, rho=rho, cd=th[:, 7], **kw)


def fit_shot(pix, mask, cam, fps, x0_obs, sigma_px=2.0, prior=PRIOR, end=None, rho=1.20, iters=14):
    """pix (N,F,2)、mask (N,F)：第 k 帧对应触球后 k/fps 秒（触球时刻由击球声给出）。

    x0_obs：由球员站位估计的击球点 x。
    end：可选，(kind, t_obs, sigma)。kind 0 = t_obs 时刻球碰网（x=网），1 = 落地（z=半径）。看完整段视频时用。
    返回 (theta (N,8), 协方差 (N,8,8))。
    """
    n, F = mask.shape; dt = 1/max(fps, 60); every = int(round(1/fps/dt))   # RK4 步长取帧间隔，误差远小于 1 mm
    mu = np.array(np.broadcast_to(prior["mean"], (n, 8)), float); mu[:, 0] = x0_obs
    sd = prior["sd"]; free = sd > 1e-9; idx = np.where(free)[0]; sdf = sd[idx]
    # 初值取先验均值
    th = mu.copy(); lam = np.full(n, 1e-2)
    tmax = (F-1)/fps + 1e-9
    if end is not None: kind, te, se = end; tmax = max(tmax, te.max()+2*dt)

    soft = 10.0                                       # 前几步把像素误差放大 10 倍，避免一开始走错方向

    def res(q, rep=1):
        s = run(q, rho=np.repeat(np.broadcast_to(rho, (n,)), rep), t_max=tmax, dt=dt, frame_every=every if end is None else 1)
        fr = s["frames"]
        f2 = fr[:, ::every][:, :F] if end is not None else fr[:, :F]
        from .camera import Camera
        c = Camera(np.repeat(cam.th, rep, 0)) if len(cam.th) == n else Camera(np.repeat(cam.th, n*rep, 0))
        r = (c.project(f2) - np.repeat(pix, rep, 0))/(sigma_px*soft)
        r = np.where(np.repeat(mask, rep, 0)[..., None], r, 0.0).reshape(len(q), -1)
        parts = [r, (q[:, idx]-np.repeat(mu, rep, 0)[:, idx])/sdf]
        if end is not None:
            t = np.repeat(te, rep)/dt; i = np.minimum(t.astype(int), fr.shape[1]-2); w = (t-i)[:, None]; k = np.arange(len(q))
            pe = fr[k, i]*(1-w)+fr[k, i+1]*w; kd = np.repeat(kind, rep)
            parts.append((np.where(kd == 0, pe[:, 0]-NET_X, pe[:, 2]-0.033)/np.repeat(se, rep)/soft)[:, None])
        return np.concatenate(parts, 1)

    P = len(idx); r = res(th); cost = (r*r).sum(1)
    for it in range(iters):
        if it == 4: soft = 1.0; r = res(th); cost = (r*r).sum(1); lam[:] = 1e-2
        Q = np.repeat(th, P, 0); Q[np.arange(n*P), np.tile(idx, n)] += np.tile(_H[idx], n)
        J = ((res(Q, P).reshape(n, P, -1) - r[:, None])/_H[idx][None, :, None]).transpose(0, 2, 1)
        A = np.einsum("nki,nkj->nij", J, J); g = np.einsum("nki,nk->ni", J, r)
        D = np.einsum("nii->ni", A)
        step = np.linalg.solve(A + (lam[:, None]*D)[..., None]*np.eye(P), g[..., None])[..., 0]
        cand = th.copy(); cand[:, idx] -= step
        cand[:, 3] = np.clip(cand[:, 3], 8, 70); cand[:, 4] = np.clip(cand[:, 4], -20, 50); cand[:, 7] = np.clip(cand[:, 7], .2, 1.)
        r2 = res(cand); c2 = (r2*r2).sum(1); ok = c2 < cost
        th[ok] = cand[ok]; r[ok] = r2[ok]; cost[ok] = c2[ok]
        lam = np.where(ok, lam*0.2, lam*8)
    cov = np.zeros((n, 8, 8)); cov[np.ix_(range(n), idx, idx)] = np.linalg.inv(A)
    return th, cov


def predict(th, rho=1.20):
    return run(th, rho=rho)


def counterfactual(th, d_elev=0.0, speed_factor=1.0, rho=1.20):
    """同一拍只改仰角或球速，返回新的飞行结果。"""
    q = th.copy(); q[:, 4] += d_elev; q[:, 3] *= speed_factor
    return run(q, rho=rho)
