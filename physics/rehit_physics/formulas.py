"""网页公式卡片用的 24 个公式。单位 SI，坐标与 flight.py 相同（x 沿球场，y 向左，z 向上）。

flight.py 里已有的公式直接调用；其余（转动惯量、动量、动能、碰撞等）写在这里。
网页显示的常数、代码片段和核对用的答案，都由 physics/export_web.py 从这个文件导出。
"""
import numpy as np
from .flight import Ball, RPM, _accel, G, cl_stepanek, launch_to_vectors

BALL = Ball()
CD = 0.51               # 与 flight.simulate 的默认值相同
INERTIA_K = 0.55        # 近似值：实心球 0.4，薄壳球 0.667
R_DRY = 287.05          # 干空气气体常数 J/(kg·K)
DT = 1 / 240
norm = lambda q: float(np.linalg.norm(q))


def area(R=BALL.radius):
    return np.pi * R**2


def volume(R=BALL.radius):
    return 4 / 3 * np.pi * R**3


def density(m=BALL.mass, R=BALL.radius):
    return m / volume(R)


def inertia(m=BALL.mass, R=BALL.radius):
    return INERTIA_K * m * R**2


def speed(v):
    return norm(v)


def angular_velocity(rpm):
    return rpm * RPM


def momentum(v, m=BALL.mass):
    return m * norm(v)


def translational_energy(v, m=BALL.mass):
    return 0.5 * m * norm(v)**2


def rotational_energy(om):
    return 0.5 * inertia() * norm(om)**2


def potential_energy(z, g, m=BALL.mass, R=BALL.radius):
    return m * g * (z - R)      # 球停在地面时为 0


def gravity(g, m=BALL.mass):
    return m * g


def air_density_from_pressure(pressure_hpa, temp_c):
    return pressure_hpa * 100 / (R_DRY * (temp_c + 273.15))


def relative_velocity(v, wind):
    return np.asarray(v, float) - wind


def drag(rho, u, cd=CD):
    return 0.5 * rho * cd * area() * norm(u)**2


def spin_parameter(om, u, R=BALL.radius):
    s = norm(u)
    return R * norm(np.cross(om, u)) / s**2 if s > 1e-6 else 0.0


def magnus(rho, om, u):
    return 0.5 * rho * cl_stepanek(spin_parameter(om, u)) * area() * norm(u)**2


def acceleration(v, om, rho, g, wind, cd=CD, cl_scale=1.0):
    c = dict(R=BALL.radius, k=np.array([rho * area() / (2 * BALL.mass)]), cd=np.array([cd]), cl_scale=np.array([cl_scale]),
             cl_off=np.zeros(1), shear=False, has_cdspin=False, wind=np.asarray([wind], float))
    a = _accel(np.zeros((1, 3)), np.asarray([v], float), np.asarray([om], float), c)[0]
    a[2] += G - g               # flight.py 固定用 9.81；这里允许改重力
    return a


def resultant(v, om, rho, g, wind, **kw):
    return BALL.mass * acceleration(v, om, rho, g, wind, **kw)


def rk4_step(p, v, om, rho, g, wind, dt=DT, **kw):
    p, v = np.asarray(p, float), np.asarray(v, float)
    a = lambda q: acceleration(q, om, rho, g, wind, **kw)
    k1 = a(v); v2 = v + dt/2*k1
    k2 = a(v2); v3 = v + dt/2*k2
    k3 = a(v3); v4 = v + dt*k3
    k4 = a(v4)
    return p + dt/6*(v + 2*v2 + 2*v3 + v4), v + dt/6*(k1 + 2*k2 + 2*k3 + k4)


def net_height_doubles(y):
    return 0.914 + 0.156 * min(abs(y) / 6.399, 1)**1.15    # 双打网柱；flight.net_height 用单打支柱


def net_clearance(y, z, R=BALL.radius):
    return z - R - net_height_doubles(y)


def restitution(v_before, v_after):
    return -v_after[2] / v_before[2]


def impulse(v_before, v_after, m=BALL.mass):
    return m * norm(np.subtract(v_after, v_before))


# 编号 -> 卡片上展示的函数
CODE = {1: [area], 2: [volume], 3: [density], 4: [inertia], 5: [speed], 6: [launch_to_vectors], 7: [angular_velocity], 8: [momentum],
        9: [translational_energy], 10: [rotational_energy], 11: [potential_energy], 12: [gravity], 13: [air_density_from_pressure],
        14: [relative_velocity], 15: [drag], 16: [spin_parameter], 17: [cl_stepanek], 18: [magnus], 19: [resultant],
        20: [acceleration, _accel], 21: [rk4_step], 22: [net_clearance, net_height_doubles], 23: [restitution], 24: [impulse]}


def evaluate(c):
    """给定一个瞬间 c，返回 {编号: 结果}。网页用同样的输入算一遍，与这里逐个比较。"""
    rho = air_density_from_pressure(c["pressure_hpa"], c["temp_c"]); u = relative_velocity(c["v"], c["wind"])
    kw = dict(rho=rho, g=c["g"], wind=c["wind"]); L = c["launch"]; S = spin_parameter(c["om"], u)
    v0, _ = launch_to_vectors(L["speed"], L["elev"], L["azim"], L["topspin"]); b = c["bounce"]
    out = {1: area(), 2: volume(), 3: density(), 4: inertia(), 5: speed(c["v"]), 6: v0, 7: angular_velocity(c["rpm"]), 8: momentum(c["v"]),
           9: translational_energy(c["v"]), 10: rotational_energy(c["om"]), 11: potential_energy(c["p"][2], c["g"]), 12: gravity(c["g"]),
           13: rho, 14: u, 15: drag(rho, u), 16: S, 17: cl_stepanek(S), 18: magnus(rho, c["om"], u), 19: resultant(c["v"], c["om"], **kw),
           20: acceleration(c["v"], c["om"], **kw), 21: np.concatenate(rk4_step(c["p"], c["v"], c["om"], **kw)),
           22: net_clearance(c["net"]["y"], c["net"]["z"]), 23: restitution(b["before"], b["after"]), 24: impulse(b["before"], b["after"])}
    return {k: np.asarray(q, float).ravel().tolist() for k, q in out.items()}
