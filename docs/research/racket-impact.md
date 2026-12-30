# 从 13 个击球位置到拍面热力图

在 [ReHit v3.3](../../frontend/app/index.html) 中，保持来球和挥拍参数不变，移动击球点，可以比较模型预测的出球差异。[研究表](../../equipment/data/README.md) 提供每把拍的规格和测点。

## 有效质量

采用 TWU 的 [Effect of Customization on Swing and Ball Speed，公式 5](https://twu.tennis-warehouse.com/learning_center/racquetweighting.php)。横向偏移为 $x$，从拍柄底端量起的位置为 $y$，平衡点为 $b$。距离用 cm，质量用 kg，两个转动惯量用 kg·cm²。

$$
M_{\mathrm{eff}}=\left(\frac{1}{M}+\frac{(y-b)^2}{I_{\mathrm{cm}}}+\frac{x^2}{I_{\mathrm{twist}}}\right)^{-1}
$$

同一纵向位置下，横向偏移越大，有效质量越小。这个量描述球拍对碰撞的惯性响应。

## 回弹与插值

1. 对每把球拍，用有效测点最小二乘拟合参数 $e$。设球质量为 $m$，回弹百分数的基线为 $100(eM_{\mathrm{eff}}-m)/(M_{\mathrm{eff}}+m)$。
2. 计算各点的实测百分数与基线之差，用薄板样条插值这组残差，再加回基线。测点上直接返回表中数值。
3. 只在有效测点形成的凸包内显示回弹估计。斜线区缺乏数据，拖到区外时用于推演的击球点会被限制在边界。
4. 自定义球拍没有该型号的测点时，使用完整样本的参数中位数与平均残差。有效质量图仍由球拍规格计算。

回弹百分数表示相对速度的比值，不能直接当成能量保留率。当前模型采用预设正手挥拍、椭圆拍面和简化碰撞，没有逐根模拟拍线变形，也没有测量球员本人的动作。

延伸阅读包括 TWU 的 [Racquet Power](https://twu.tennis-warehouse.com/learning_center/racquetpower.php)、[Power Terminology](https://twu.tennis-warehouse.com/learning_center/powerterminology.php) 和 [Power Potential and Speed](https://twu.tennis-warehouse.com/learning_center/PPandspeed.php)。
