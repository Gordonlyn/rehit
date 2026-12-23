"""反事实：判断对不对、差值是否更稳、最小诚实角度。"""
from world import *; import json, sys
PART = sys.argv[1] if len(sys.argv) > 1 else "both"
res = {}; g0 = np.random.default_rng(5)
def boot(f, n, B=2000): i = g0.integers(0, n, (B, n)); v = np.array([f(j) for j in i]); return [float(q) for q in np.quantile(v, [.025, .975])]
def observed(ob, t, px, fps):
    """事后能看到的结果：过网高度（球网平面深度已知）和落点（地面平面已知），带像素误差。"""
    g = np.random.default_rng(9); s = ob["truth"]; n = len(s["clear"])
    clear = s["clear"] + g.normal(size=n)*np.hypot(px*18.4/1500, .02)
    P = np.concatenate([s["land"], np.full((n, 1), .033)], 1); C = CAMS["后方高2.5m"][0]
    uv = C.project(P[:, None])[:, 0]+px*g.normal(size=(n, 2)); land = s["land"].copy()
    for _ in range(15):                                     # 用标定出来的相机把像素反投影到地面
        f = lambda q: ob["cam"].project(np.concatenate([q, np.full((n, 1), .033)], 1)[:, None])[:, 0]
        r = f(land)-uv; J = np.stack([(f(land+e)-f(land-e))/.02 for e in np.eye(2)*.01], -1); land = land-np.linalg.solve(J, r[..., None])[..., 0]
    return clear, land
if PART in ("1", "both"):
    # ---- 1. 一般人群：抬高 1°/2° 后下网/界内/过长/出边 判断对不对 ----
    N = 2400; T = sample(N, 31)
    for fps in (30, 60, 120, 240):
        ob = observe(T, fps=fps); th, _ = fit(ob); s = ob["truth"]; oc, ol = observed(ob, T, 2., fps); p0 = predict(th, rho=RHO)
        keep = {}
        if fps in (30, 60, 240): of = observe(T, fps=fps, full=True); tf, _ = fit(of); keep["C"] = tf
        base = outcome(s["clear"], s["land"]); r = {}
        for d in (1., 2.):
            tr = fly(T, d); y = outcome(tr["clear"], tr["land"]); a = counterfactual(th, d, rho=RHO)
            A = outcome(a["clear"], a["land"]); cl = oc+a["clear"]-p0["clear"]; ld = np.where((s["clear"] >= 0)[:, None], ol+a["land"]-p0["land"], a["land"])
            M = {"直接预测": A, "观察+差值": outcome(cl, ld), "笨基线:结果不变": base}
            const = ol.copy(); const[:, 0] += d*1.0; M["观察+常数(1m/度)"] = outcome(oc+d*.2, np.where((s["clear"] >= 0)[:, None], const, a["land"]))
            if "C" in keep: c = counterfactual(keep["C"], d, rho=RHO); M["整段拟合"] = outcome(c["clear"], c["land"])
            flip = y != base; q = {k: dict(acc=float((v == y).mean()), acc_flip=float((v == y)[flip].mean())) for k, v in M.items()}
            dd = (M["观察+差值"] == y).astype(float)-(A == y); q["差值减直接_CI"] = boot(lambda j: dd[j].mean(), N); q["flip_share"] = float(flip.mean())
            e0 = p0["land"][:, 0]-s["land"][:, 0]; e1 = (a["land"]-p0["land"])[:, 0]-(tr["land"]-s["land"])[:, 0]
            q["rmse_abs"], q["rmse_diff"] = rmse(e0), rmse(e1); q["ratio_CI"] = boot(lambda j: rmse(e1[j])/rmse(e0[j]), N); q["true_shift"] = float((tr["land"]-s["land"])[:, 0].mean()); q["rmse_obs"] = rmse(ol[:, 0]-s["land"][:, 0])
            r[f"+{d:g}"] = q; print(fps, d, {k: (round(v["acc"], 3), round(v["acc_flip"], 3)) for k, v in q.items() if isinstance(v, dict)}, "flip", round(q["flip_share"], 3), "CI", np.round(q["差值减直接_CI"], 3), "ratio", round(q["rmse_diff"]/q["rmse_abs"], 3), np.round(q["ratio_CI"], 3), "obs", round(q["rmse_obs"], 2), flush=True)
        res[f"acc_{fps}"] = r
    json.dump(res, open(OUT/"04_acc.json", "w"), ensure_ascii=False, indent=1)
if PART in ("2", "both"):
    res = {}
    # ---- 2. 失误球：刚好救回来要改几度 ----
    pool = sample(12000, 41, elev_sd=3.); s = fly(pool); o = outcome(s["clear"], s["land"])
    D = np.arange(-16, 18.01, .5)
    def curves(f): z = [f(d) for d in D]; return np.stack([q["clear"] for q in z], 1), np.stack([q["land"][:, 0] for q in z], 1)
    def cross(Y, lev):  # 每行单调递增，求 Y(D)=lev
        out = np.full(len(Y), np.nan)
        for i, y in enumerate(Y):
            k = np.where((y[:-1] < lev) & (y[1:] >= lev))[0]
            if len(k): j = k[-1] if lev == 0 else k[0]; out[i] = D[j]+.5*(lev-y[j])/(y[j+1]-y[j])
        return out
    for kind, code in (("下网球", 0), ("过长球", 2)):
        i = np.where(o == code)[0][:350]; t = {k: v[i] for k, v in pool.items()}; tc, tl = curves(lambda d: fly(t, d))
        lo, hi = cross(tc, 0.), cross(tl, 23.77); need = lo if code == 0 else hi; width = hi-lo
        print(kind, len(i), "需要改", np.round(np.nanquantile(need, [.1, .5, .9]), 2), "可用角度窗口宽", np.round(np.nanquantile(width, [.1, .5, .9]), 2)); res[kind] = dict(n=len(i), need=[float(q) for q in np.nanquantile(need, [.1, .5, .9])], width=[float(q) for q in np.nanquantile(width, [.1, .5, .9])])
        for fps in (30, 60, 120, 240):
            ob = observe(t, fps=fps); th, _ = fit(ob); pc, pl = curves(lambda d: counterfactual(th, d, rho=RHO)); oc, ol = observed(ob, t, 2., fps)
            of = observe(t, fps=fps, full=True); tf, _ = fit(of); fc, fl = curves(lambda d: counterfactual(tf, d, rho=RHO)); z = int(np.where(D == 0)[0][0])
            est = {"直接预测": cross(pc, 0.) if code == 0 else cross(pl, 23.77), "观察+差值": cross(pc-pc[:, z:z+1]+oc[:, None], 0.) if code == 0 else cross(pl-pl[:, z:z+1]+ol[:, :1], 23.77), "整段拟合": cross(fc, 0.) if code == 0 else cross(fl, 23.77)}
            # 建议打到可用窗口正中：真实结果进界（只看长度方向）的比例
            mid = {"直接预测": (cross(pc, 0.)+cross(pl, 23.77))/2, "整段拟合": (cross(fc, 0.)+cross(fl, 23.77))/2,
                   "观察+差值": (cross(pc-pc[:, z:z+1]+oc[:, None], 0.)+(cross(pl, 23.77) if code == 0 else cross(pl-pl[:, z:z+1]+ol[:, :1], 23.77)))/2}
            r = {}
            for k, e in est.items():
                er = e-need; m = np.isfinite(er); ok = (mid[k] > lo) & (mid[k] < hi); p90 = float(np.quantile(np.abs(er[m]), .9))
                r[k] = dict(p50=float(np.median(np.abs(er[m]))), p90=p90, bias=float(er[m].mean()), min_honest=float(np.ceil(p90*2-1e-9)/2), valid=float(m.mean()), mid_in=float(ok.mean()), mid_change=float(np.nanmedian(np.abs(mid[k]))), p90_CI=boot(lambda j: np.quantile(np.abs(er[m][j]), .9), int(m.sum()), 1000))
            res[f"{kind}_{fps}"] = r; print(kind, fps, {k: {a: np.round(b, 2).tolist() for a, b in v.items()} for k, v in r.items()}, flush=True)
    json.dump(res, open(OUT/"04_angle.json", "w"), ensure_ascii=False, indent=1)
