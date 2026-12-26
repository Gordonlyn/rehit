"""落地反弹，以及用「拍几下球」的声音反推恢复系数。只依赖 numpy。

bounce() 与网页 frontend v2.6 的 bounce() 是同一个公式：竖直方向乘恢复系数 e；
水平方向受摩擦，滑动时冲量是 mu(1+e)|vz|，抓地后不再增加。
"""
import numpy as np
from .flight import Ball, G, simulate

INERTIA_K = 0.55        # 转动惯量系数，与 formulas.py 相同
CONTACT = 0.005         # 触地时间约 5 毫秒（Cross 的测力板实测量级），从声音间隔里扣掉


def bounce(v, om, e=0.75, mu=0.6, R=Ball.radius, k=INERTIA_K):
    """落地前的速度、角速度 (N,3) -> 落地后的速度、角速度。e、mu 可以是数或 (N,)。"""
    v = np.array(v, float); om = np.array(om, float)
    e, mu = np.broadcast_to(np.asarray(e, float), v.shape[:1]), np.broadcast_to(np.asarray(mu, float), v.shape[:1])
    vz = -v[:, 2]
    u = np.stack([v[:, 0] - om[:, 1]*R, v[:, 1] + om[:, 0]*R], 1)       # 接触点的滑动速度
    n = np.sqrt((u*u).sum(1))
    j = np.minimum(mu*(1+e)*vz, n/(1+1/k))
    d = -(j/np.maximum(n, 1e-12))[:, None]*u
    v[:, :2] += d; v[:, 2] = e*vz
    om[:, 0] += R*d[:, 1]/(k*R*R); om[:, 1] -= R*d[:, 0]/(k*R*R)
    return v, om


def second_bounce(p0, v0, om, e=0.75, mu=0.6, **kw):
    """从出球算到第二次落地。返回 dict：land1、land2 (N,2)、t2（两次落地的间隔）。kw 传给 simulate。"""
    a = simulate(p0, v0, om, **kw)
    v2, om2 = bounce(a["vel_land"], om, e, mu)
    p1 = np.column_stack([a["land"], np.full(len(v2), Ball.radius + 1e-9)])
    b = simulate(p1, v2, om2, **kw)
    return dict(land1=a["land"], land2=b["land"], t2=b["t_land"], v_in=a["vel_land"], v_out=v2)


# ---------- 竖直拍球：声音间隔 -> e ----------
def _vt(rho, cd, ball):
    return np.sqrt(2*ball.mass*G/(rho*cd*np.pi*ball.radius**2))          # 收尾速度，约 23 m/s


def fall_speed(h, rho=1.20, cd=0.51, ball=Ball()):
    """从高度 h（球底到地面，米）静止落下，落地时的速度。"""
    vt = _vt(rho, cd, ball); return vt*np.sqrt(1 - np.exp(-2*G*np.asarray(h, float)/vt**2))


def rebound_height(v, rho=1.20, cd=0.51, ball=Ball()):
    vt = _vt(rho, cd, ball); return vt**2/(2*G)*np.log(1 + (np.asarray(v, float)/vt)**2)


def flight_time(v, rho=1.20, cd=0.51, ball=Ball()):
    """以速度 v 竖直弹起，到再次落地的时间和落地速度。"""
    vt = _vt(rho, cd, ball); x = np.asarray(v, float)/vt; y = x/np.sqrt(1 + x*x)
    return vt/G*(np.arctan(x) + np.arctanh(y)), vt*y


def launch_speed(T, **kw):
    """flight_time 的反函数。"""
    T = np.asarray(T, float); v = G*T/2
    for _ in range(30):
        v = v - (flight_time(v, **kw)[0] - T)*G/2
    return v


def restitution_from_times(times, h0=None, contact=CONTACT, **kw):
    """times：连续几次落地的时刻（秒）。返回 (落地速度, e) 两个数组，每次弹跳一个。

    不给落下高度也能算，只是少一个点；给了 h0（米，球底到地面）就多一个速度最高的点。
    """
    T = np.diff(np.asarray(times, float)) - contact
    v = launch_speed(T, **kw); vin = flight_time(v, **kw)[1]
    s, e = vin[:-1], v[1:]/vin[:-1]
    if h0 is not None:
        f = fall_speed(h0, **kw); s, e = np.r_[f, s], np.r_[v[0]/f, e]
    return s, e
