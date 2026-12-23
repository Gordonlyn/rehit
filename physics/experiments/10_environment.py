"""环境：哪些能忽略，哪些必须算。平均风与阵风分开。"""
from world import *; import json
from rehit_physics import flight as FL
n = 2000; t = neutral(sample(n, 11), ALL); R = {}; v, w = launch_to_vectors(t["speed"], t["elev"], t["azim"], t["spin"])
def land(p0=None, **kw): return simulate(t["p0"] if p0 is None else p0, v, w, **{**dict(rho=RHO, dt=1/240, shear=True), **kw})["land"]
B = land(); shift = lambda L, ref=B, ax=0: float(np.mean(np.abs(L[:, ax]-ref[:, ax])))
def rho_h(tc, rh, p=101325.):                       # 含水汽的空气密度（Tetens 饱和水汽压）
    e = rh*610.78*10**(7.5*tc/(tc+237.3)); T = tc+273.15; return (p-e)/(287.05*T)+e/(461.5*T)
R["wind"] = {}
for s in (.2, .3, .5, 1, 1.5, 2, 3, 5): R["wind"][str(s)] = dict(along=(shift(land(wind=[s, 0, 0]))+shift(land(wind=[-s, 0, 0])))/2, cross_y=(shift(land(wind=[0, s, 0]), ax=1)+shift(land(wind=[0, -s, 0]), ax=1))/2); print("风", s, R["wind"][str(s)])
# 香港冬夏、手机天气能给的量
def pair(k, a, b, note): R[k] = dict(dx_m=shift(land(rho=a), land(rho=b))/2, rho=[float(a), float(b)], note=note); print(k, round(R[k]["dx_m"]*100, 1), "cm", note)
pair("气温", rho_h(15, .7), rho_h(33, .7), "15 到 33 ℃，单边"); pair("湿度", rho_h(30, .4), rho_h(30, 1.), "30 ℃ 时相对湿度 40% 到 100%，单边"); pair("气压", rho_h(25, .7, 99500), rho_h(25, .7, 103000), "995 到 1030 百帕，单边"); pair("海拔 0 到 100 米", rho_h(25, .7), rho_h(25, .7, 101325*(1-2.25577e-5*100)**5.25588), "单边")
g0 = FL.G
def g(val): FL.G = val; L = land(); FL.G = g0; return L
R["重力取 9.81"] = dict(dx_m=shift(g(9.788)), note="香港约 9.788"); R["空气浮力"] = dict(dx_m=shift(g(9.81*(1-RHO*4/3*np.pi*.033**3/.0577))), note="密度 1.2 的空气"); 
tl = simulate(t["p0"], v, w, rho=RHO)["t_land"]; R["地球自转"] = dict(dx_m=float(np.mean(7.292e-5*t["speed"]*tl**2)), note="科里奥利力，上限"); [print(k, round(R[k]["dx_m"]*100, 2), "cm") for k in ("重力取 9.81", "空气浮力", "地球自转")]
# 阵风：平均风已知并算进去以后，还剩多少
R["gust"] = {}
for U in (1, 2, 3, 5):
    for TI in (.22, .35, .48):
        for L in (1.2, 5., 12.):
            G_ = gusts(n, 7, TI*U, L, t["speed"]); m = np.array([U, 0, 0.]); a = land(wind=m); b = land(wind=lambda i: m+G_[:, min(i, 599)]); d = b-a
            R["gust"][f"{U}_{TI}_{L}"] = dict(rms_x=rmse(d[:, 0]), rms_y=rmse(d[:, 1]))
    q = [R["gust"][f"{U}_{TI}_{L}"]["rms_x"] for TI in (.22, .35, .48) for L in (1.2, 5., 12.)]; mean = shift(land(wind=[U, 0, 0])); R["gust"][f"summary_{U}"] = dict(mean_wind=mean, gust_min=min(q), gust_mid=R["gust"][f"{U}_0.35_5.0"]["rms_x"], gust_max=max(q)); print("平均风", U, R["gust"][f"summary_{U}"])
json.dump(R, open(OUT/"10_environment.json", "w"), ensure_ascii=False, indent=1)
