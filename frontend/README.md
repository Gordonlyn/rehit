# ReHit 网页

## v3.3 单文件演示

下载 [app/index.html](app/index.html) 后双击，用支持 WebGL 2 的桌面浏览器打开。可把文件改名为 `ReHit v3.3.html` 发给队友。Three.js、球拍库和校准示例音频已内嵌。离线时字体回退到系统字体，外部来源链接需要联网。

1. 在 World 选择 Forehand，再选 Racket 和 Interaction。
2. 点击 Try Pure Aero 2026，或在球拍名称处搜索型号。也可选 Custom racket 输入自己的规格。
3. 拖动热力图上的击球点，切换 Power potential 和 Effective mass。勾选 Show on 3D racket 可把热力图叠到拍面上。
4. 切换 Calibration 可单独体验落球回弹校准。

[模型说明](../equipment/racket/README.md) · [数据目录](../equipment/data/README.md)

## v2.6 兼容入口

`motion-contact/build.cjs` 会校验下方入口的文件哈希。以下导出流程仅适用于 v2.6。

双击 `index.html` 即可打开，需要联网（Three.js 和字体从网上加载）。

- 左边：物理定律开关。中间：3D 球场，也可以切到只有坐标轴的视角。右边：网球和场地的状态。下面：时间轴。
- 点名字后面带 “›” 的项目，可以看公式、代入的数值和对应的 Python 代码，共 24 个。

### 和 Python 的关系

常数、代码片段和核对用的答案从 `physics/rehit_physics/formulas.py` 导出，写在 `index.html` 里。改了 Python 后，在仓库根目录运行：

```
pip install numpy
python physics/export_web.py frontend/index.html
```

实时计算由网页里的 JavaScript 完成。如果改的是公式本身，两边都要改；没改全时，公式卡片会提示与 Python 对不上。

### 目前的限制

- 还没有击球动作，也没有接入视频。球的初始速度、角度和转速由滑块设定。
- 场地回弹和摩擦、转动惯量系数 0.55 是典型值或近似值，不是我们自己测的。
- 球网高度按双打网柱计算，`flight.py` 按单打支柱计算。
