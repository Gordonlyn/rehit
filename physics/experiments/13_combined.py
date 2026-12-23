"""三个办法合起来；外加对阵风代码和公开风效应的核对。"""
from world import *; import json, copy
g = np.random.default_rng(4); R = {}; S, M = 300, 15; n = S*M; w = sample(n, 131); rep = lambda x: np.repeat(x, M, 0); wd = g.normal(0, 1.5, (S, 2))
w["wind"] = np.c_[rep(wd), np.zeros(n)]; w["rho"] = rep(air_density(g.normal(25, 5, S), g.uniform(0, 100, S))); w["cd"] = rep(g.normal(.53, .03, S)); w["cd_spin"] = rep(g.uniform(0, 1, S)); w["gust"] = gusts(n, 19, .35*np.linalg.norm(w["wind"], axis=1), 5., w["speed"])
lag = np.linalg.norm(w["p0"]-np.array([-6.5, 0, 2.5]), axis=1)/346*1000; old = copy.deepcopy(FT.PRIOR); new = copy.deepcopy(old); new["mean"][7], new["sd"][7] = .58, .08
def err(use_lag, prior):
    FT.PRIOR = prior; out = []
    for i in range(0, n, 1500):
        t = {k: v[i:i+1500] for k, v in w.items()}; ob = observe(t, seed=140+i, lag_ms=lag[i:i+1500] if use_lag else None); th, _ = fit(ob); out.append(predict(th, rho=RHO)["land"][:, 0]-ob["truth"]["land"][:, 0])
    FT.PRIOR = old; return np.concatenate(out).reshape(S, M)
a, b = err(True, old), err(False, new); c = b[:, 10:]-b[:, :10].mean(1, keepdims=True); ca = a[:, 10:]-a[:, :10].mean(1, keepdims=True)
R["什么都不修"] = stats(a[:, 10:]); R["只做同场 10 球修正"] = stats(ca); R["扣声音 + 放宽阻力"] = stats(b[:, 10:]); R["三个都做"] = stats(c); J = g.integers(0, S, (1000, S)); R["三个都做 对 什么都不修"] = [float(q) for q in np.quantile([rmse(c[j])-rmse(a[j, 10:]) for j in J], [.025, .975])]; R["三个都做 对 只做同场修正"] = [float(q) for q in np.quantile([rmse(c[j])-rmse(ca[j]) for j in J], [.025, .975])]
for k, v in R.items(): print(k, v)
# 如果风不是整场不变，而是每球重抽
w["wind"][:, :2] = g.normal(0, 1.5, (n, 2)); w["gust"] = gusts(n, 19, .35*np.linalg.norm(w["wind"], axis=1), 5., w["speed"]); d = err(False, old); R["每球风都不同：修正前"] = stats(d[:, 10:]); R["每球风都不同：同场 10 球修正后"] = stats(d[:, 10:]-d[:, :10].mean(1, keepdims=True)); print({k: v for k, v in R.items() if "每球" in k})
# 核对 1：恒定的「阵风」函数应与恒定风完全一致
t = sample(200, 5); v, o = launch_to_vectors(t["speed"], t["elev"], t["azim"], t["spin"]); R["check_const_gust_mm"] = float(np.abs(simulate(t["p0"], v, o, wind=[2., 1., 0], shear=True)["land"]-simulate(t["p0"], v, o, wind=lambda i: np.tile([2., 1., 0], (200, 1)), shear=True)["land"]).max()*1000)
# 核对 2：Robinson & Robinson 2020 摘要：150 km/h 平击、满场、飞行 0.765 s，5 km/h 顺逆风移动约 0.425×1.06 m = 0.45 m
el = np.linspace(-6, 6, 241); v, o = launch_to_vectors(150/3.6, el, 0., 0.); p = np.tile([0., 0, 1.], (241, 1)); s = simulate(p, v, o, rho=1.2, cd=.55); i = int(np.nanargmin(np.abs(s["t_land"]-.765))); d = [simulate(p, v, o, rho=1.2, cd=.55, wind=[q, 0, 0])["land"][i, 0]-s["land"][i, 0] for q in (5/3.6, -5/3.6)]
R["check_robinson"] = dict(range_m=float(s["land"][i, 0]), elev=float(el[i]), tail=float(d[0]), head=float(d[1]), paper=.425*.765*5/3.6); print(R["check_const_gust_mm"], R["check_robinson"])
json.dump(R, open(OUT/"13_combined.json", "w"), ensure_ascii=False, indent=1)
