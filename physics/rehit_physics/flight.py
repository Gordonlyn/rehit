"""网球飞行：重力 + 空气阻力 + 马格努斯升力。全部按批量计算，单位 SI。

坐标：x 沿球场长度（近端底线 0，球网 11.885，远端底线 23.77），y 向左，z 向上。
"""
from dataclasses import dataclass
import numpy as np

G = 9.81
NET_X, COURT_L, HALF_W = 11.885, 23.77, 4.115      # 单打场地
RPM = 2 * np.pi / 60


@dataclass
class Ball:
    mass: float = 0.0577      # ITF 允许 56.0–59.4 g
    radius: float = 0.033     # ITF 允许直径 65.4–68.6 mm


def air_density(temp_c=20.0, altitude_m=0.0):
    p = 101325.0 * (1 - 2.25577e-5 * np.asarray(altitude_m, float)) ** 5.25588
    return p / (287.05 * (np.asarray(temp_c, float) + 273.15))


def net_height(y):
    """网中央 0.914 m，单打支柱处（中线外 5.03 m）1.07 m，中间按直线近似。"""
    return 0.914 + 0.156 * np.minimum(np.abs(y) / 5.03, 1.0)


def launch_to_vectors(speed, elev_deg, azim_deg, topspin_rpm, sidespin_rpm=0.0):
    """出球参数 -> 速度向量和角速度向量。azim 向左为正；sidespin 绕竖直轴。"""
    speed, e, a, w, s = np.broadcast_arrays(*[np.asarray(q, float) for q in
                        (speed, np.radians(elev_deg), np.radians(azim_deg), topspin_rpm, sidespin_rpm)])
    v = np.stack([speed*np.cos(e)*np.cos(a), speed*np.cos(e)*np.sin(a), speed*np.sin(e)], -1)
    # 上旋：角速度沿水平面内垂直于前进方向的轴，使 omega x v 指向下方
    om = np.stack([-np.sin(a)*w, np.cos(a)*w, s], -1) * RPM
    return v, om


def cl_stepanek(S):
    """Stepanek 1988（Cross 的写法）：CL = 1/(2 + v/vspin)，S = vspin/v。"""
    return S / (2.0*S + 1.0)


def cd_spin_extra(S):
    """Stepanek 1988 里阻力随转速增加的那一项。"""
    S = np.maximum(S, 1e-6)
    return (22.5 + 4.2 * S**-2.5) ** -0.4


def _accel(p, v, om, c):
    wind = c["wind"]
    if c["shear"]:
        wind = wind * (np.clip(p[:, 2:3], 0.05, None) / 2.0) ** 0.2
    u = v - wind
    sp = np.sqrt((u*u).sum(1)) + 1e-12
    cr = np.stack([om[:, 1]*u[:, 2]-om[:, 2]*u[:, 1],
                   om[:, 2]*u[:, 0]-om[:, 0]*u[:, 2],
                   om[:, 0]*u[:, 1]-om[:, 1]*u[:, 0]], 1)
    crn = np.sqrt((cr*cr).sum(1)) + 1e-12            # = |om_perp| * sp
    S = c["R"] * crn / sp**2
    cd = c["cd"] + (c["cd_spin"] * cd_spin_extra(S) if c["has_cdspin"] else 0.0)
    cl = c["cl_scale"] * cl_stepanek(S) + c["cl_off"] * np.minimum(S/0.05, 1)
    a = -(c["k"]*cd*sp)[:, None]*u + (c["k"]*cl*sp*sp/crn)[:, None]*cr
    a[:, 2] -= G
    return a


def simulate(p0, v0, om, rho=1.20, cd=0.51, cd_spin=0.0, cl_scale=1.0, cl_off=0.0, wind=None,
             shear=False, spin_tau=None, ball=Ball(), dt=1/240, t_max=3.5, frame_every=None, n_frames=None):
    """四阶龙格-库塔。返回 dict：land(x,y), t_land, net_z, net_y, t_net；给了 frame_every 时另有 frames (N,F,3)。

    没有把球网当障碍：land 是「如果没有网」的落点，是否下网用 net_z 判断。
    """
    p = np.array(p0, float); v = np.array(v0, float); om = np.array(om, float)
    n = len(p); full = lambda q: np.broadcast_to(np.asarray(q, float), (n,)).copy()
    R = ball.radius
    c = dict(R=R, k=full(rho)*np.pi*R*R/(2*ball.mass), cd=full(cd), cd_spin=full(cd_spin),
             cl_scale=full(cl_scale), cl_off=full(cl_off), shear=shear, has_cdspin=np.any(np.asarray(cd_spin) != 0),
             wind=np.zeros((n, 3)) if wind is None or callable(wind) else np.broadcast_to(np.asarray(wind, float), (n, 3)))
    land = np.full((n, 2), np.nan); tl = np.full(n, np.nan); vl = np.full(n, np.nan); vv = np.full((n, 3), np.nan)
    nz = np.full(n, np.nan); ny = np.full(n, np.nan); tn = np.full(n, np.nan)
    decay = 1.0 if spin_tau is None else np.exp(-dt/2/spin_tau)
    frames = [] if frame_every else None
    steps = int(round(t_max/dt))
    if n_frames: need = (n_frames-1)*frame_every
    for i in range(steps+1):
        if frame_every and i % frame_every == 0 and (n_frames is None or len(frames) < n_frames):
            frames.append(p.copy())
        done = ~np.isnan(tl)
        if (n_frames and i >= need and done.all()) or (not frame_every and done.all()) or i == steps:
            break
        if callable(wind): c["wind"] = wind(i)        # 阵风：wind(第几步) -> (n,3)
        a1 = _accel(p, v, om, c); om2 = om*decay
        v2 = v+dt/2*a1; a2 = _accel(p+dt/2*v, v2, om2, c)
        v3 = v+dt/2*a2; a3 = _accel(p+dt/2*v2, v3, om2, c)
        v4 = v+dt*a3; om = om2*decay; a4 = _accel(p+dt*v3, v4, om, c)
        q = p + dt/6*(v+2*v2+2*v3+v4); w = v + dt/6*(a1+2*a2+2*a3+a4)
        hit = np.isnan(tl) & (q[:, 2] <= R) & (w[:, 2] < 0)
        if hit.any():
            s = _root(p[hit, 2]-R, v[hit, 2], q[hit, 2]-R, w[hit, 2], dt)
            land[hit] = _herm(p[hit, :2], v[hit, :2], q[hit, :2], w[hit, :2], s, dt); tl[hit] = i*dt+s*dt
            vv[hit] = v[hit]+(w[hit]-v[hit])*s[:, None]; vl[hit] = np.linalg.norm(vv[hit], axis=1)
        x = np.isnan(tn) & (q[:, 0] >= NET_X) & (p[:, 0] < NET_X)
        if x.any():
            s = _root(p[x, 0]-NET_X, v[x, 0], q[x, 0]-NET_X, w[x, 0], dt)
            h = _herm(p[x, 1:], v[x, 1:], q[x, 1:], w[x, 1:], s, dt); ny[x] = h[:, 0]; nz[x] = h[:, 1]; tn[x] = i*dt+s*dt
        p, v = q, w
    out = dict(land=land, t_land=tl, v_land=vl, vel_land=vv, net_z=nz, net_y=ny, t_net=tn)
    out["clear"] = nz - R - net_height(ny)           # 球底到网带的距离；< 0 即下网
    # 还没到网就落地的球按下网处理
    out["clear"] = np.where(np.isnan(nz) | (tn > tl), -1.0, out["clear"])
    if frame_every: out["frames"] = np.stack(frames, 1)
    return out


def _herm(p, v, q, w, s, dt):
    if p.ndim > 1: s = s[:, None]
    return (2*s**3-3*s**2+1)*p + (s**3-2*s**2+s)*dt*v + (-2*s**3+3*s**2)*q + (s**3-s**2)*dt*w


def _root(p, v, q, w, dt):
    s = p/(p-q)
    for _ in range(4):
        f = _herm(p, v, q, w, s, dt)
        d = ((6*s*s-6*s)*p + (3*s*s-4*s+1)*dt*v + (-6*s*s+6*s)*q + (3*s*s-2*s)*dt*w)
        s = np.clip(s - f/d, 0, 1)
    return s


def outcome(clear, land):
    """0 下网，1 界内，2 过长，3 出边线。"""
    clear = np.asarray(clear); land = np.asarray(land)
    r = np.ones(clear.shape, int)
    r[np.abs(land[..., 1]) > HALF_W] = 3
    r[land[..., 0] > COURT_L] = 2
    r[clear < 0] = 0
    return r
