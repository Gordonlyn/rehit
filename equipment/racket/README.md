# 球拍与击球点

[打开 v3.3 的文件页](../../frontend/app/index.html) · [研究数据](../data/README.md) · [热力图推导](../../docs/research/racket-impact.md)

| 选择 | 拍面模型 | 如何读数 |
| --- | --- | --- |
| Generic racket | 移动平面，中心触球 | 不提供型号热力图 |
| 选择型号 | 球拍规格与最多 13 个有效测点 | 原始测点标为 Measured，测点之间标为 Interpolated |
| Custom racket | 输入规格，用有效质量和总体修正估计回弹 | 估计值标为 Physics |

单文件演示在 `frontend/app/index.html` 中运行。按名称搜索 `makeRacket` 可看参数装配，`effMass` 计算有效质量，`readFace` 区分测量和估计，`strike` 将该点的回弹参数传入碰撞计算。

页面运行时使用内嵌快照，修改 CSV 后需要同步更新页面中的 `TWU` 数据。跨表使用 `twu_id` 连接，避免把同名型号合并。
