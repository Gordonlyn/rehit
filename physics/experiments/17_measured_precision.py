"""检验 C：把自己设的精度逐个换成别人实测的，重算误差。
用法：python 17_measured_precision.py <方案名>；不带参数时汇总 results/17_*.json"""
from world import *
import json, glob
N = 800
OLD = dict(px=2., corner=2., x0=.3, cd="old", wind=1.5, lag=0., drop=0., z=(.95, .15))
#  像素：业余追球程序在 720p 上中位差 2.05 px，折成 1080p 每个方向 2.6 px；角点：开源球场检测中位差 1.8–2.8 px（720p），折成每个方向约 3 px
#  站位：双机位追踪对人工标注 RMS 0.51 m（两个方向合计），每个方向 0.36 m，再加脚到击球点的散布 0.21 m（真实视频拟合），合计约 0.45 m
#  击球高度：真实视频拟合出 1.28±0.25 m（37 球）
#  阻力：实测均值从 0.507（Cross & Lindsey）到约 0.60（鹰眼，用过的球），每球散布 0.024；对时：近几年 iPhone 声画差约 8 ms；漏检 15%
MID = dict(px=2.6, corner=3., x0=.45, cd="new", wind=1.5, lag=8., drop=.15, z=(1.28, .25))
S = {"原来": OLD, "实测": MID, "实测_好": dict(MID, px=.5, corner=2., x0=.36, lag=0., drop=.05, wind=1.), "实测_差": dict(MID, px=4., corner=4.5, x0=.7, lag=16., drop=.25, wind=2.5)}
for k in ("px", "corner", "x0", "cd", "lag", "drop", "z"): S["只换_"+k] = dict(OLD, **{k: MID[k]})
for k, v in {"去掉测量": dict(px=.01, corner=.01, x0=.02, lag=0., drop=0.), "去掉球与空气": dict(cd="none"), "去掉风": dict(wind=0.)}.items(): S["实测_"+k] = dict(MID, **v)
for c in CAMS: S["实测_"+c] = dict(MID, cam=c)


def run(name):
    c = S[name]; g = np.random.default_rng(11); t = sample(N, 7, z=c["z"]); P0 = FT.PRIOR; FT.PRIOR = {k: v.copy() for k, v in P0.items()}
    t["wind"] *= c["wind"]/1.5; FT.PRIOR["sd"][0] = max(c["x0"], .05); FT.PRIOR["mean"][2] = c["z"][0]
    if c["cd"] != "old": t["cd"] = g.uniform(.507, .60, N)+g.normal(0, .024, N); t["cd_spin"][:] = 0; FT.PRIOR["mean"][7] = .553; FT.PRIOR["sd"][7] = .036
    if c["cd"] == "none": t = neutral(t, ("aero", "air")); FT.PRIOR["mean"][7] = .51; FT.PRIOR["sd"][7] = 1e-3; FT.PRIOR["sd"][6] = 500.
    R = {}
    for full in (False, True):
        ob = observe(t, px=c["px"], corner=c["corner"], full=full, cam=c.get("cam", "后方高2.5m"), lag_ms=np.full(N, c["lag"]) if c["lag"] else None)
        ob["x0_obs"] = t["p0"][:, 0]+g.normal(0, c["x0"], N); ob["mask"] &= g.random(ob["mask"].shape) >= c["drop"]; ok = ob["mask"].sum(1) >= 5
        th, _ = fit(ob, t, px=max(c["px"], .5)); tr = ob["truth"]; p = predict(th, rho=RHO); k = "全程" if full else "前0.4秒"
        R[k] = stats(np.linalg.norm(p["land"]-tr["land"], axis=1)[ok]); R[k]["n"] = int(ok.sum())
        if full:
            a = (fly(t, 2.)["land"]-fly(t)["land"])[:, 0]; b = (counterfactual(th, 2., rho=RHO)["land"]-p["land"])[:, 0]; R["抬高2度的变化"] = dict(stats((b-a)[ok]), true_mean=float(a.mean()), const=stats(a-a.mean()))
    FT.PRIOR = P0; R["球员自己的落点散布_纵向"] = float(fly(t)["land"][:, 0].std()); return R


if len(sys.argv) > 1:
    r = run(sys.argv[1]); json.dump(dict(setting=S[sys.argv[1]], **r), open(OUT/f"17_{sys.argv[1]}.json", "w"), ensure_ascii=False, indent=1)
else:
    for k in S:
        r = json.load(open(OUT/f"17_{k}.json")); f = lambda q: f"{q['med']:.2f}/{q['rmse']:.2f}/{q['p90']:.2f}"
        print(f"{k:14s} 0.4秒 {f(r['前0.4秒'])}  全程 {f(r['全程'])}  +2° {f(r['抬高2度的变化'])} 真实变化 {r['抬高2度的变化']['true_mean']:.2f} 散布 {r['球员自己的落点散布_纵向']:.2f}")
