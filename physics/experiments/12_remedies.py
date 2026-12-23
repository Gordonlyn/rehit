"""三个补救办法：扣掉声音传播时间；放宽阻力先验；用同场前 10 球修正。配对比较。"""
from world import *; import json, copy
g = np.random.default_rng(4); R = {}
def paired(a, b, block=1):
    m = len(a)//block; A, B = a.reshape(m, block), b.reshape(m, block); d = [rmse(B[j])-rmse(A[j]) for j in g.integers(0, m, (1000, m))]; return dict(before=stats(a), after=stats(b), diff_CI=[float(q) for q in np.quantile(d, [.025, .975])])
N = 2000; t = sample(N, 22); D = np.linalg.norm(t["p0"]-np.array([-6.5, 0, 2.5]), axis=1)
def err(t, **kw): ob = observe(t, **kw); th, _ = fit(ob); a = predict(th, rho=RHO)["land"][:, 0]; b = counterfactual(th, 2., rho=RHO)["land"][:, 0]; x = ob["truth"]["land"][:, 0]; return a-x, (b-a)-(fly(t, 2.)["land"][:, 0]-x), th[:, 3]-t["speed"], th[:, 4]-t["elev"]
for full in (False, True):
    a, b = err(t, full=full, lag_ms=D/346*1000), err(t, full=full); k = "看到落地" if full else "前 0.4 秒"
    R[f"扣掉声音传播时间｜{k}｜落点"] = {**paired(a[0], b[0]), "bias_before": float(a[0].mean()), "bias_after": float(b[0].mean()), "speed_bias_before": float(a[2].mean()), "elev_bias_before": float(a[3].mean())}; R[f"扣掉声音传播时间｜{k}｜变化量"] = paired(a[1], b[1])
old = copy.deepcopy(FT.PRIOR); new = copy.deepcopy(old); new["mean"][7], new["sd"][7] = .58, .08
worlds = {"主设定": t, "阻力更大的球": sample(N, 23, heavy=True), "阻力正好 0.51": neutral(sample(N, 24), ("aero",))}
for k, w in worlds.items():
    FT.PRIOR = old; a = err(w); FT.PRIOR = new; b = err(w); FT.PRIOR = old; R[f"放宽阻力先验｜{k}｜落点"] = {**paired(a[0], b[0]), "bias_before": float(a[0].mean()), "bias_after": float(b[0].mean())}
# 同一场：风、气温、球的阻力共用，外加阵风；前 10 球看到真实落点，用平均偏差修正第 11–15 球
S, M = 300, 15; n = S*M; w = sample(n, 31); rep = lambda x: np.repeat(x, M, 0); wd = g.normal(0, 1.5, (S, 2)); w["wind"] = np.c_[rep(wd), np.zeros(n)]; w["rho"] = rep(air_density(g.normal(25, 5, S), g.uniform(0, 100, S))); w["cd"] = rep(g.normal(.53, .03, S)); w["cd_spin"] = rep(g.uniform(0, 1, S))
w["gust"] = gusts(n, 9, .35*np.linalg.norm(w["wind"], axis=1), 5., w["speed"]); e = np.concatenate([err({k: v[i:i+1500] for k, v in w.items()}, seed=40+i)[0] for i in range(0, n, 1500)]).reshape(S, M)
for m in (3, 5, 10): R[f"同场前 {m} 球修正｜落点"] = paired(e[:, 10:].ravel(), (e[:, 10:]-e[:, :m].mean(1, keepdims=True)).ravel(), 5)
for k, v in R.items(): print(k, "RMSE %.2f -> %.2f  中位 %.2f -> %.2f  90%% %.2f -> %.2f  差 %s" % (v["before"]["rmse"], v["after"]["rmse"], v["before"]["med"], v["after"]["med"], v["before"]["p90"], v["after"]["p90"], np.round(v["diff_CI"], 3)), {a: round(b, 2) for a, b in v.items() if "bias" in a})
json.dump(R, open(OUT/"12_remedies.json", "w"), ensure_ascii=False, indent=1)
