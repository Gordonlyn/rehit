"""要把落点误差压到 0.3 / 0.5 / 1.0 米，每一项要准到多少；换成「抬高 2 度会远多少」又要准到多少。

做法：每次只让一项有误差，量落点（或变化量）跟着错多少，得到「每单位误差错几米」。
  单看一项：允许误差 = 目标 ÷ 每单位错几米。
  八项同时有误差、互相独立、平均分担：再除以 √8。
检查（跑之前写定）：按「八项同时」的允许误差随机抽，用完整模型重算，落点的均方根误差应在目标的 ±10% 以内，否则这张表不能用。
没算的：误差之间的相关、逐帧追球、侧风。全部是合成球。
"""
from world import *; import json
n = 2000; t = neutral(sample(n, 11), ALL); D = 2.
def fly8(elev=0., speed=0., z=0., x=0., spin=0., cd=0., wind=0., temp=0., d=0.):
    v, w = launch_to_vectors(t["speed"]+speed, t["elev"]+elev+d, t["azim"], np.maximum(t["spin"]+spin, 0)); o = np.zeros(n)
    rho = air_density(25+np.asarray(temp)); wd = np.stack([o+wind, o, o], 1)
    return simulate(t["p0"]+np.stack([o+x, o, o+z], 1), v, w, rho=rho, cd=.51+cd, wind=wd, shear=True, dt=1/120)["land"][:, 0]
ITEMS = dict(elev=("出球仰角", "度", .2), speed=("球速", "m/s", .2), z=("击球高度", "米", .03), x=("击球点前后", "米", .05),
             spin=("转速", "rpm", 100.), cd=("阻力系数", "", .01), wind=("顺逆风", "m/s", .3), temp=("气温", "度", 3.))
land = lambda **k: fly8(**k); change = lambda **k: fly8(d=D, **k)-fly8(**k)
slope = lambda f, k, e: rmse((f(**{k: e})-f(**{k: -e}))/(2*e))
R = dict(n=n, true_change_m=float(np.mean(change())), items={}, check={})
for k, (name, unit, e) in ITEMS.items():
    a, b = slope(land, k, e), slope(change, k, e)
    R["items"][k] = dict(name=name, unit=unit, land_per_unit=a, change_per_unit=b, alone={}, together={}, change_alone_03=.3/b if b > 1e-9 else None)
    for T in (.3, .5, 1.): R["items"][k]["alone"][str(T)] = T/a; R["items"][k]["together"][str(T)] = T/a/np.sqrt(len(ITEMS))
g = np.random.default_rng(7); b0, c0 = land(), change()
for T in (.3, .5, 1.):
    ls, cs = [], []
    for _ in range(5):
        e = {k: g.normal(0, R["items"][k]["together"][str(T)], n) for k in ITEMS}; ls.append(land(**e)-b0); cs.append(change(**e)-c0)
    l, c = rmse(np.concatenate(ls)), rmse(np.concatenate(cs)); R["check"][str(T)] = dict(land_rmse=l, ratio=l/T, passed=bool(abs(l/T-1) <= .1), change_rmse=c)
print(f"{'':10s}{'每单位落点错几米':>12s} | 单看一项 0.3/0.5/1.0 | 八项同时 0.3/0.5/1.0 | 变化量 0.3 米，单看一项")
for q in R["items"].values(): print(q["name"], q["unit"], f"{q['land_per_unit']:.4g} |", *[f"{v:.3g}" for v in q["alone"].values()], "|", *[f"{v:.3g}" for v in q["together"].values()], "|", "不影响" if q["change_alone_03"] is None else f"{q['change_alone_03']:.3g}")
print("真实变化", round(R["true_change_m"], 3)); print(json.dumps(R["check"], indent=0))
json.dump(R, open(OUT/"19_requirements.json", "w"), ensure_ascii=False, indent=1)
