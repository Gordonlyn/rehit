"""第二套实现复核：不用 rehit_physics 的积分、投影和拟合代码，只复用生成的观测数据。scipy solve_ivp + least_squares。"""
from world import *; import json
from scipy.integrate import solve_ivp; from scipy.optimize import least_squares
def deriv(t, y, k, cd, w):
    v = y[3:]; s = np.sqrt(v@v); L = np.cross(w, v); q = np.linalg.norm(L)/s; S = .033*q/s      # q = 垂直于速度的角速度
    return np.r_[v, -k*cd*s*v+(k/(2+1/S)*s*s*L/np.linalg.norm(L))+[0, 0, -9.81]]
def traj(p, d_elev=0., t_eval=None):
    x, y, z, sp, el, az, rpm, cd = p; e, a = np.radians(el+d_elev), np.radians(az); W = rpm/60*2*np.pi
    ev = lambda t, y, *r: y[2]-.033; ev.terminal = t_eval is None; ev.direction = -1
    net = lambda t, y, *r: y[0]-11.885
    s = solve_ivp(deriv, (0, 4 if t_eval is None else max(t_eval[-1], .01)), [x, y, z, sp*np.cos(e)*np.cos(a), sp*np.cos(e)*np.sin(a), sp*np.sin(e)], args=(RHO*np.pi*.033**2/(2*.0577), cd, np.array([-np.sin(a), np.cos(a), 0])*W), events=(ev, net), rtol=1e-8, atol=1e-10, t_eval=t_eval)
    return s
def proj(c, X):
    p, yw, pt, ro, f = c[:3], c[3], c[4], c[5], c[6]; F = np.array([np.cos(yw)*np.cos(pt), np.sin(yw)*np.cos(pt), -np.sin(pt)]); Rr = np.array([np.sin(yw), -np.cos(yw), 0]); U = np.cross(Rr, F)
    R2, U2 = np.cos(ro)*Rr+np.sin(ro)*U, -np.sin(ro)*Rr+np.cos(ro)*U; d = X-p; return np.c_[960+f*d@R2/(d@F), 540-f*d@U2/(d@F)]
t = sample(40, 71); ob = observe(t); th, _ = fit(ob); a = predict(th, rho=RHO); b = counterfactual(th, 2., rho=RHO); rows = []
m0, sd = FT.PRIOR["mean"], FT.PRIOR["sd"]
for i in range(40):
    m = ob["mask"][i]; tt = np.arange(len(m))[m]/60; mu = m0.copy(); mu[0] = ob["x0_obs"][i]; uv = ob["pix"][i][m]
    f = lambda q: np.r_[((proj(ob["cam"].th[i], traj(q, t_eval=tt).y[:3].T)-uv)/(2*ob["infl"])).ravel(), (q-mu)/sd]
    q = least_squares(f, mu, x_scale=sd, method="trf").x; r = traj(q); r2 = traj(q, 2.); z = r.y_events[1][0][2]
    rows.append([r.y[0, -1]-a["land"][i, 0], z-a["net_z"][i], (r2.y[0, -1]-r.y[0, -1])-(b["land"][i, 0]-a["land"][i, 0])])
rows = np.abs(rows); out = dict(n=40, max_land_mm=float(rows[:, 0].max()*1000), max_net_mm=float(rows[:, 1].max()*1000), max_delta_mm=float(rows[:, 2].max()*1000), median_land_mm=float(np.median(rows[:, 0])*1000)); print(out)
json.dump(out, open(OUT/"06_independent.json", "w"))
