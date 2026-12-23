"""积分器验证：无阻力解析解、Cross 竖直下落、TWU 落点表、Stepanek 吊高球、第二套实现。"""
import sys, pathlib, json; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import numpy as np
from scipy.integrate import solve_ivp
from rehit_physics.flight import *
OUT = pathlib.Path(__file__).parents[1]/"results"; R = 0.033; FT = 0.3048; MPH = 0.44704
def shot(sp, el, rpm, h, x0=0, az=0, **k):
    v, w = launch_to_vectors([sp], [el], [az], [rpm]); return simulate([[x0, 0, h]], v, w, **k)
res = {}
# 1 无阻力（CD=0, CL=0）
e = np.radians(12); s = 27.; h = 1.0; vz = s*np.sin(e); t = (vz+np.sqrt(vz**2+2*G*(h-R)))/G
r = shot(s, 12, 0, h, cd=0, cl_scale=0); res["vacuum_mm"] = float(abs(r["land"][0, 0]-s*np.cos(e)*t)*1000)
# 2 Cross 竖直下落：m=57 g, d=65 mm, rho=1.21, CD=.5, g=9.8, 15 m/s 向下, 30 m；球心从 30 到 0
import rehit_physics.flight as F
F.G = 9.8; b = Ball(0.057, 0.0325)
q = simulate([[0, 0, 30+b.radius]], [[1e-9, 0, -15.]], [[0, 0, 0.]], rho=1.21, cd=.5, ball=b); res["drop_v"] = float(q["v_land"][0]); res["drop_t"] = float(q["t_land"][0])
# 3 TWU 表（Cross 2018）
base = dict(sp=70*MPH, el=11, rpm=2000, h=3*FT); bb = dict(rho=1.197, cd=0.51, ball=Ball(0.058, 0.033))
f = lambda **k: shot(**{**base, **{a: c for a, c in k.items() if a in base}}, **{**bb, **{a: c for a, c in k.items() if a not in base}})["land"][0, 0]/FT
L0 = f(); rows = [("标准球落点 78 ft", 78, L0)]
for name, ref, k in [("球速 75 mph", 6.6, dict(sp=75*MPH)), ("上旋 1500 rpm", 4.0, dict(rpm=1500)), ("仰角 12 度", 3.8, dict(el=12)),
    ("击球高 4 ft", 2.8, dict(h=4*FT)), ("CD 0.6", -2.6, dict(cd=.6)), ("质量 56 g", -1.1, dict(ball=Ball(.056, .033))),
    ("直径 68.6 mm", -2.4, dict(ball=Ball(.058, .0343))), ("密度 1.25", -1.3, dict(rho=1.25)), ("密度 1.00", 5.4, dict(rho=1.0)),
    ("逆风 5 mph", -4.8, dict(wind=[-5*MPH, 0, 0])), ("顺风 5 mph", 5.0, dict(wind=[5*MPH, 0, 0]))]:
    rows.append((name, ref, f(**k)-L0))
F.G = 9.81
res["twu"] = [(a, b_, round(float(c), 2), bool(abs(c-b_) <= (0.03*78 if b_ == 78 else max(.5, .15*abs(b_))))) for a, b_, c in rows]
# 4 Stepanek 吊高球：14.91 m/s, 6000 rpm, 40.1 度, 底线内 9 m；击球高度未给出，试 0.5–1.5 m
for hh in (.5, 1., 1.5): res[f"lob_h{hh}"] = float(shot(14.91, 40.1, 6000, hh, x0=9, cd=.508, cd_spin=1.)["land"][0, 0])
# 5 Chadwick 图 4.21：60 m/s, 2.5 度, 1000 rpm, 0.5 m，图中约 23.6 m
for k, cc in (("chad_cd.537", .537),): res[k] = float(shot(60, 2.5, 1000, .5, cd=cc)["land"][0, 0])
# 6 第二套实现：速度-角度形式 + solve_ivp，三维用向量式另写
def second(sp, el, rpm, h, cd=.51, rho=1.2, m=.0577, r=.033):
    k = rho*np.pi*r*r/(2*m); w = rpm*2*np.pi/60*r
    def rhs(t, y):
        x, z, v, th = y; cl = 1/(2+v/w) if w else 0
        return [v*np.cos(th), v*np.sin(th), -G*np.sin(th)-k*cd*v*v, -G*np.cos(th)/v-k*cl*v]
    ev = lambda t, y: y[1]-r; ev.terminal = True; ev.direction = -1
    return solve_ivp(rhs, (0, 5), [0, h, sp, np.radians(el)], events=ev, rtol=1e-10, atol=1e-12, method="DOP853").y[0, -1]
g = np.random.default_rng(0); d = []
for _ in range(50):
    a = (g.uniform(18, 40), g.uniform(1, 20), g.uniform(300, 3500), g.uniform(.5, 1.5)); d.append(abs(second(*a)-shot(*a)["land"][0, 0])*1000)
res["second_impl_max_mm"] = float(max(d))
print(json.dumps(res, ensure_ascii=False, indent=1)); (OUT/"01_validate.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
