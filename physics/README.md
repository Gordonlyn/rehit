# ReHit 物理模块与鲁棒性实验

`rehit_physics/` 只依赖 numpy，可以整个文件夹拷进团队仓库。其余是实验，依赖 numpy、scipy、matplotlib。

## 直接用
```
python3 example.py
```
| 函数 | 作用 |
|---|---|
| `simulate(p0, v0, om, ...)` | 批量积分飞行（重力、阻力、升力、风），返回落点、过网高度 |
| `predict(theta)` / `counterfactual(theta, d_elev, speed_factor)` | 用 8 个出球参数算原来这一拍，或只改仰角、球速 |
| `calibrate(pix, points, theta_init)` | 4 个角点的像素 → 相机位置、朝向、焦距 |
| `fit_shot(pix, mask, cam, fps, x0_obs, end=...)` | 像素轨迹 → 出球参数。`end` 填触网或落地时刻，就是「整段拟合」 |
| `outcome(clear, land)` | 0 下网，1 界内，2 过长，3 出边线 |

坐标：x 沿球场长度（近端底线 0，球网 11.885，远端底线 23.77），y 向左，z 向上，单位米。仰角单位度，上旋为正（rpm）。
`fit_shot` 默认第 0 帧就是触球时刻，要先用击球声对时。`REAR_POINTS` 的 4 个角点顺序是近右、近左、远右、远左（单打边线）。

系数：CD 默认 0.51（Cross & Lindsey 2014 自由飞行实测 0.507±0.024），CL = 1/(2 + v/vspin)（Štěpánek 1988，Cross 引用的写法）。

## 重跑实验
`zsh experiments/run_all.sh`，2 个线程，空闲机器上估计要 30 分钟以上。判据和偏离记录在 `00_判据_跑之前写定.md`，结果在 `results/`。

| 脚本 | 内容 |
|---|---|
| 01_validate | 对解析解、公开算例和落点表，外加第二套积分器 |
| 02_sensitivity | 只动一个因素，落点变多少 |
| 03_measurement、03b_dominant | 帧率、像素、标定、机位、观察时长；逐个去掉误差来源 |
| 04_counterfactual、04b_fixed_rule | 抬高 1–2 度的判断对不对；要改几度；和固定规则比 |
| 05_sim_vs_stat | 物理、统计、混合三种做法 |
| 06_independent_check | 另写一套积分、投影、拟合来复核 |

## 已知限制
全部数据是合成的，没有用真实视频验证。没有模拟运动模糊、镜头畸变、球被身体挡住、漏检。
