"""去掉某一组误差时，拟合也知道这一组已经准了（先验同时收紧），否则会低估去掉它的好处。
误差总账：测量、球和空气参数、环境三组各占多少（Shapley），分「直接报落点」和「抬高 2 度的变化量」两问。"""
from world import *; import json, copy
from itertools import combinations; from math import factorial
N = 2000; t0 = sample(N, 22); GR = {"测量": ("pixel", "calib", "x0"), "球和空气参数": ("spin", "aero"), "环境": ("wind", "air")}; names = list(GR); g = np.random.default_rng(3); J = g.integers(0, N, (1000, N)); R = {}
def run_one(off_groups, full):
    off = sum((GR[k] for k in off_groups), ()); t = neutral(t0, off); ob = observe(t, off=off, full=full); keep = copy.deepcopy(FT.PRIOR)
    if "x0" in off: FT.PRIOR["sd"][0] = .02
    if "aero" in off: FT.PRIOR["sd"][7] = .002
    th, _ = fit(ob, t, spin_known="spin" in off, px=.3 if "pixel" in off else 2.); FT.PRIOR = keep
    a = predict(th, rho=RHO)["land"][:, 0]; b = counterfactual(th, 2., rho=RHO)["land"][:, 0]; x = ob["truth"]["land"][:, 0]; y = fly(t, 2.)["land"][:, 0]
    return a-x, (b-a)-(y-x), y-x
import sys
CASES = [("直接报落点（只看前 0.4 秒）", False, 0), ("抬高 2 度落点变多少（看完整段）", True, 1)]; pick = int(sys.argv[1]) if len(sys.argv) > 1 else None
for q, full, col in CASES if pick is None else [CASES[pick]]:
    E = {s: run_one([k for k in names if k not in s], full) for r in range(4) for s in combinations(names, r)}; f = lambda s, i: E[s][col][i]**2
    def shap(i):
        v = {s: float(np.mean(f(s, i))) for s in E}; out = {}
        for k in names: out[k] = sum(factorial(len(s))*factorial(2-len(s))/6*(v[tuple(m for m in names if m in s or m == k)]-v[s]) for s in E if k not in s)
        return out, v
    o, v = shap(slice(None)); bs = [shap(j)[0] for j in J[:300]]; tot = v[tuple(names)]; e = E[tuple(names)][col]
    R[q] = dict(**stats(e), always_same_change=stats(E[tuple(names)][2]-np.mean(E[tuple(names)][2])), rmse_none=v[()]**.5, share={k: o[k]/tot for k in names}, share_CI={k: [float(z) for z in np.quantile([b[k]/sum(b.values()) for b in bs], [.025, .975])] for k in names}, rmse_subset={"+".join(s) or "都没有": v[s]**.5 for s in v}, true_change=float(np.mean(E[tuple(names)][2]))); print(q, json.dumps(R[q], ensure_ascii=False, indent=1), flush=True)
F = OUT/"11_budget.json"; R = {**(json.load(open(F)) if pick is not None and F.exists() else {}), **R}; json.dump(R, open(F, "w"), ensure_ascii=False, indent=1)
