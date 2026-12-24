# ReHit 网页（v2.6）

双击 `index.html` 即可打开，需要联网（Three.js 和字体从网上加载）。

- 左边：物理定律开关。中间：3D 球场，也可以切到只有坐标轴的视角。右边：网球和场地的状态。下面：时间轴。
- 点名字后面带 “›” 的项目，可以看公式、代入的数值和对应的 Python 代码，共 24 个。

## 和 Python 的关系

常数、代码片段和核对用的答案从 `physics/rehit_physics/formulas.py` 导出，写在 `index.html` 里。改了 Python 后，在仓库根目录运行：

```
pip install numpy
python physics/export_web.py frontend/index.html
```

实时计算由网页里的 JavaScript 完成。如果改的是公式本身，两边都要改；没改全时，公式卡片会提示与 Python 对不上。

## 目前的限制

- 还没有击球动作，也没有接入视频。球的初始速度、角度和转速由滑块设定。
- 场地回弹和摩擦、转动惯量系数 0.55 是典型值或近似值，不是我们自己测的。
- 球网高度按双打网柱计算，`flight.py` 按单打支柱计算。
