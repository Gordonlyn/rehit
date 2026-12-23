"""对照：不用模型，所有失误球一律改同一个角度，效果如何；以及加上球员执行误差后的进界率。只看长度方向（网与底线）。"""
from world import *; import json
pool = sample(12000, 41, elev_sd=3.); s = fly(pool); o = outcome(s["clear"], s["land"]); g = np.random.default_rng(8); out = {}
cl = lambda t, d: (lambda r: (r["clear"] >= 0) & (r["land"][:, 0] <= 23.77))(fly(t, d))
for kind, code, D in (("下网球", 0, np.arange(0, 9.1, .5)), ("过长球", 2, -np.arange(0, 9.1, .5))):
    i = np.where(o == code)[0][:350]; t = {k: v[i] for k, v in pool.items()}; n = len(i); ob = observe(t, full=True); th, _ = fit(ob)
    fine = np.arange(-16, 18.01, .5); p = np.stack([(lambda r: (r["clear"] >= 0) & (r["land"][:, 0] <= 23.77))(counterfactual(th, d, rho=RHO)) for d in fine], 1); mid = np.array([fine[q].mean() if q.any() else 0. for q in p])
    z = g.normal(0, 1.8, n); best = max(D, key=lambda d: cl(t, d).mean())
    out[kind] = dict(n=n, fixed={f"{d:g}": float(cl(t, d).mean()) for d in D}, best_fixed=float(best), best_fixed_exec=float(cl(t, best+z).mean()), model_mid=float(cl(t, mid).mean()), model_mid_exec=float(cl(t, mid+z).mean()), nothing_exec=float(cl(t, z).mean()), mid_q=[float(v) for v in np.quantile(mid, [.1, .5, .9])]); print(kind, out[kind], flush=True)
json.dump(out, open(OUT/"04b_fixed_rule.json", "w"), ensure_ascii=False, indent=1)
