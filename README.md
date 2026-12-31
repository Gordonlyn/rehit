# ReHit 重打一球

**如果刚才那一球能重打，你会改什么？**
*Same shot. One change. What happens next?*

剑桥 × 香港全球 AI 黑客松 2027（Hackbridge × neXus）· 赛道 01 世界模型（World Model AI）

---

**English summary.** ReHit is a tennis training prototype built for Hackbridge × neXus 2027 (World Model AI track). It takes the state of a shot just after contact, simulates the flight, and shows how a small change in launch angle or speed would move the landing point. On 37 real balls, seeing only the first 0.2 s and predicting the next 0.2 s gave a median image error of 5.5 pixels (about 6 cm, excluding depth), against 92 pixels for straight extrapolation in the image. The physics core, a browser demo with a racket impact map, and a synthetic motion viewer work today. Racket data comes from [Tennis Warehouse University](https://twu.tennis-warehouse.com/) and remains the property of its owners. Turning raw video into a trajectory automatically is not built yet.

[Physics](physics/) · [Web demo](frontend/) · [Motion & contact](motion-contact/) · [Contributions](#contributions)

---

## 我们要解决的问题

业余网球选手最常见的困惑是：正手下网，朋友说「再往上拉一点」；照做之后，下一球又飞出了底线。两球都失误了，可还是不知道到底该改多少。现有的复盘工具大多只统计球速、落点和失误次数，告诉你「错了」，却很少回答「改一点之后会怎样」。

## 我们的方案

ReHit 是一个网球训练工具。球员用手机在固定机位拍一组练习，ReHit 会：

1. **找对照**：自动找出一拍和这次失误条件很像、但打进了的好球，两段视频在触球瞬间对齐并排播放，让球员看见自己哪里做得不一样。
2. **推演反事实**：在电脑里让这颗球「再飞一次」。保持其他条件不变，把出球仰角或速度改一点，预测球能否过网、会不会出界，并画出下网和出界之间的可用范围。
3. **给一个提示**：生成「下一组只试一件事」的训练提示，之后用真实训练结果检验它是否有效。

## 世界模型在这里做什么

在本项目中，世界模型指：**根据当前场景状态和给定动作，预测场景接下来如何变化的模型**。我们只关注从触球到落地的几秒钟：

- **状态估计**：从视频、球场线和击球声估计球的位置与速度，并标出不确定的部分；
- **动力学预测**：只看刚离拍的一小段轨迹，预测过网高度和落点，再用视频后半段的真实结果检验误差；
- **反事实推演**：改变一个出球参数，比较多条可能球路；
- **基于预测做选择**：在不同旋转假设下比较结果，挑出值得回到球场测试的调整方向。

**在真实球上考过**：37 个真实网球，只看离拍后 0.2 秒，再往前推 0.2 秒，画面里的误差中位数是 5.5 像素（约 6 厘米，不含远近方向），顺着画面外推要差 92 像素。做法和不足见 [往前推演](physics/06_往前推演.md)。

![只看 0.2 秒，往后推](physics/figures/往前推演.png)

## MVP 范围（初赛）

- 固定后方机位、站定正手、斜线目标
- 手动标定球场 4 个角点，转换为俯视坐标
- 开源追球模型 + MediaPipe 人体姿态，低置信帧支持人工修正
- 带空气阻力的物理轨迹模型，网页滑块实时调整出球仰角
- 用「前段预测后段」检验预测误差
- 好球 / 失误对照播放 + 规则生成的训练提示

暂不包括：跑动球、多机位、旋转精确估计、个人击球手册（后续版本）。

## 技术路线

| 模块 | 方案 |
|---|---|
| 视觉与事件 | OpenCV 球场标定，TrackNet 类模型追球，MediaPipe Pose，击球声定位触球帧 |
| 轨迹与推演 | NumPy / SciPy 拟合带物理约束的轨迹，多档旋转假设 |
| 展示 | 网页前端，Three.js 侧视 / 俯视球路 + 视频对照 |
| 提示生成 | 先计算样本差异，再用模板（可选多模态模型）生成短提示 |

物理模型能算多准：见 [实测精度与真实球检验](physics/03_实测精度与真实球检验.md)；哪些误差可以忽略：见 [误差总账](physics/02_误差总账.md)。

## 运行方式

**ReHit v3.3 单文件演示**　下载 [frontend/app/index.html](frontend/app/index.html)，在桌面 Chrome 或 Edge 中打开。选 `Forehand → Racket → Interaction → Try Pure Aero 2026`，拖动拍面击球点，观察出球变化。页面已内嵌 1,393 款球拍数据。

[球拍模型](equipment/racket/README.md) · [研究数据与来源](equipment/data/README.md) · [热力图原理与限制](docs/research/racket-impact.md)

**兼容入口（v2.6）**：下载仓库，双击 [`frontend/index.html`](frontend/index.html)，需要联网。说明见 [frontend/README.md](frontend/README.md)。

**一分钟演示**：[`docs/rehit_demo_1min.mp4`](docs/rehit_demo_1min.mp4)，用 `node docs/record_demo.mjs` 可以重录。

**物理模型**：

```
pip install numpy
python physics/example.py
```

**打球前校准反弹**：在球场上让球从 1.5 米左右自由落下弹几次，用手机录下来，程序听声音算出这颗球在这块场地的恢复系数。录法和准确度见 [拍球校准](physics/05_拍球校准.md)。

```
python physics/drop_test.py 录像1.mp4 录像2.mp4 录像3.mp4
```

## 路线图

- [x] 组队、确定选题
- [ ] 采集第一批练习视频（约 30–50 拍）
- [ ] 视频 → 追球 → 俯视轨迹
- [x] 物理推演模块 + 预测误差检验
- [ ] 好球对照与训练提示
- [x] 网页 demo 与演示录屏（第一版，见「运行方式」；接真实视频还没做）

## 团队

Hackbridge × neXus 2027 参赛队伍，5 名来自港科大、港大、浙大的本科生，覆盖计算机工程、计算机科学、物理、金融与量化金融背景。

### Contributions

By module, from the commit history on `main`:

| Module | Contributor |
|---|---|
| Project idea, MVP scope and first README | [Yinan Gordon Liu](https://github.com/Gordonlyn) |
| Racket impact map and v3.3 single-file app (`frontend/app/`, `equipment/`) | [Yinan Gordon Liu](https://github.com/Gordonlyn) |
| Physics core, real-ball checks, drop-test calibration, demo recording (`physics/`, `docs/`) | [HongJin He](https://github.com/hongjin-he) |
| Motion and contact viewer (`motion-contact/`) | [Olivia-pi](https://github.com/Olivia-pi) |

## 隐私

视频默认本地处理；上传任何片段前取得参与者同意，并支持删除原视频与个人数据。
