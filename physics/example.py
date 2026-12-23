"""最小用法：给出球参数，算过网高度和落点，再看抬高 2 度会怎样。滑块前端直接调 predict / counterfactual 即可。"""
import numpy as np
from rehit_physics import predict, counterfactual, outcome
#              x0    y0    z0   球速m/s 仰角 方位角 上旋rpm CD
th = np.array([[0.0, -2.5, 0.95, 26.0, 6.0, 13.0, 1600., 0.51]])
for name, r in (("原来这一拍", predict(th)), ("抬高 2 度", counterfactual(th, d_elev=2)), ("球速 +5%", counterfactual(th, speed_factor=1.05))):
    print(f"{name}: 离网带 {r['clear'][0]*100:.0f} cm，落点 x={r['land'][0,0]:.2f} m（底线 23.77），结果 {['下网','界内','过长','出边线'][outcome(r['clear'], r['land'])[0]]}")
# 不确定性：把转速换几档，给出一段范围而不是一个点
q = np.repeat(th, 3, 0); q[:, 6] = [1000, 1700, 2400]; print("转速 1000/1700/2400 rpm 的落点:", predict(q)["land"][:, 0].round(2))
