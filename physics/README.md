# ReHit 物理模块与鲁棒性实验

`rehit_physics/` 只依赖 numpy，可以整个文件夹拷进团队仓库。其余是实验，依赖 numpy、scipy、matplotlib。

**先看结论：[换成实测精度，再用真实球检验](03_实测精度与真实球检验.md)**（2026-12-23）。刚体假设和环境的分析在 [误差总账](02_误差总账.md)。只想看结论，读 [鲁棒性的三个问题](04_鲁棒性的三个问题.md)（2026-12-24）。打球前怎么校准反弹，看 [拍球校准](05_拍球校准.md)（2026-12-26）。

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
| `second_bounce(p0, v0, om, e, mu)` | 从出球算到第二次落地，和网页 v2.6 同一个弹跳公式 |
| `restitution_from_times(times)` | 拍球时几次落地的时刻 → 恢复系数 |
| `outcome(clear, land)` | 0 下网，1 界内，2 过长，3 出边线 |

坐标：x 沿球场长度（近端底线 0，球网 11.885，远端底线 23.77），y 向左，z 向上，单位米。仰角单位度，上旋为正（rpm）。
`fit_shot` 默认第 0 帧就是触球时刻，要先用击球声对时。**声音会晚到：先减去「手机到击球点的距离 ÷ 346 m/s」**，7 米约 20 毫秒。`REAR_POINTS` 的 4 个角点顺序是近右、近左、远右、远左（单打边线）。

系数：CD 默认 0.51（Cross & Lindsey 2014 自由飞行实测 0.507±0.024），CL = 1/(2 + v/vspin)（Štěpánek 1988，Cross 引用的写法）。

## 重跑实验
`zsh experiments/run_all.sh`，2 个线程，空闲机器上估计要 30 分钟以上。判据和偏离记录在 `00_判据_跑之前写定.md`（01–06）和 `01_判据_误差总账_跑之前写定.md`（08–13），结果在 `results/`。

| 脚本 | 内容 |
|---|---|
| 01_validate | 对解析解、公开算例和落点表，外加第二套积分器 |
| 02_sensitivity | 只动一个因素，落点变多少 |
| 03_measurement、03b_dominant | 帧率、像素、标定、机位、观察时长；逐个去掉误差来源 |
| 04_counterfactual、04b_fixed_rule | 抬高 1–2 度的判断对不对；要改几度；和固定规则比 |
| 05_sim_vs_stat | 物理、统计、混合三种做法 |
| 06_independent_check | 另写一套积分、投影、拟合来复核 |
| 08_initial_error | 出球测量误差怎么传到落点；测得更准能好多少 |
| 09_rigid_body | 球不是刚体：击球、飞行、落地各差多少 |
| 10_environment | 风、阵风、气温等，哪些能忽略 |
| 11_budget | 测量、球和空气、环境三类误差各占多少 |
| 12_remedies、13_combined | 扣声音延迟、放宽阻力、同场修正，效果如何 |
| 15_real_table_tennis | 484 个真实乒乓球，只看开头，预测弹跳点。要先下载数据，网址在脚本开头，另装 h5py |
| 16_real_tennis/ | 37 个真实网球。`python3 predict.py` 预测，`python3 compare.py` 和实际落点比，`twin.py` 做同条件模拟。`calib`、`track`、`link`、`hit`、`foot` 是从视频提取坐标的程序，要先下载视频才能跑 |
| 17_measured_precision | 把自己设的精度逐个换成实测值 |
| 18_figures_real | 真实球的图 |
| 19_requirements | 落点误差要压到 0.3、0.5、1.0 米，每一项要测多准 |
| 22_rollout、23_figure_rollout | 只看前 0.2 秒，往后一步一步推，和真实视频比，见 [往前推演](06_往前推演.md) |
| 20_drop_calibration、21_drop_audio | 打球前拍几下能校准多少；听声音的程序准不准 |

## 已知限制
01–14、19–21 全部是合成球。15、16、22 用了真实球，但网球视频是 7–10 米高的机位，2.5 米手机机位还没有真实数据。没有模拟运动模糊、镜头畸变、球被身体挡住。

`16_real_tennis/data/` 里的坐标和落点表来自 Lai 等 (2024)，Mendeley Data，doi:10.17632/75m8vz7jr2.4，CC BY 4.0；坐标是我们从视频里提取的。
