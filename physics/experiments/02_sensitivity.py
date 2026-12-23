"""固定出球，只动一个因素：落点和过网高度变多少。"""
from world import *; import json
t = neutral(sample(1000, 11), ALL); n = 1000
def go(rho=RHO, cd=.51, cl=1., wind=0., wy=0., dspin=0., del_=0., dsp=0., dz=0.):
    v, w = launch_to_vectors(t["speed"]+dsp, t["elev"]+del_, t["azim"], np.maximum(t["spin"]+dspin, 0))
    s = simulate(t["p0"]+[0, 0, dz], v, w, rho=rho, cd=cd, cl_scale=cl, wind=[wind, wy, 0], shear=True, dt=1/120); return s["land"], s["net_z"]
b = go(); rows = []
for name, lo, hi in [("转速 ±500 rpm（不同球员之间约 1 个标准差）", dict(dspin=-500), dict(dspin=500)),
    ("转速 ±1000 rpm", dict(dspin=-1000), dict(dspin=1000)), ("升力系数 ±15%（逐球波动）", dict(cl=.85), dict(cl=1.15)),
    ("阻力系数 ±0.05（新旧球、测法差异）", dict(cd=.46), dict(cd=.56)), ("顺逆风 ±1.5 m/s（微风）", dict(wind=-1.5), dict(wind=1.5)),
    ("顺逆风 ±5 m/s（明显有风）", dict(wind=-5), dict(wind=5)), ("侧风 ±1.5 m/s", dict(wy=-1.5), dict(wy=1.5)),
    ("气温 25±10 ℃", dict(rho=float(air_density(15))), dict(rho=float(air_density(35)))), ("海拔 0→1600 m（丹佛）", {}, dict(rho=float(air_density(25, 1600)))),
    ("出球仰角 ±1°", dict(del_=-1), dict(del_=1)), ("球速 ±1 m/s", dict(dsp=-1), dict(dsp=1)), ("击球高度 ±10 cm", dict(dz=-.1), dict(dz=.1))]:
    a, c = go(**lo), go(**hi); k = 1 if not lo else 2
    rows.append(dict(factor=name, land_x=float(np.mean(np.abs(c[0][:, 0]-a[0][:, 0]))/k), land_y=float(np.mean(np.abs(c[0][:, 1]-a[0][:, 1]))/k), net_z=float(np.mean(np.abs(c[1]-a[1]))/k)))
    print(f"{name:32s} x {rows[-1]['land_x']:.2f} y {rows[-1]['land_y']:.2f} net {rows[-1]['net_z']:.3f}")
json.dump(rows, open(OUT/"02_sensitivity.json", "w"), ensure_ascii=False, indent=1)
