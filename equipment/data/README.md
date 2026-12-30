# TWU 球拍研究数据

本目录收录 ReHit v3.3 使用的六份研究表。来源为 [Tennis Warehouse University](https://twu.tennis-warehouse.com/) 的 [Racquet Analyzer](https://twu.tennis-warehouse.com/learning_center/racquetanalyzerTWU.php?graph=sweet)、[Power Potential](https://twu.tennis-warehouse.com/cgi-bin/comparepower.cgi) 和 [Hittingweight](https://twu.tennis-warehouse.com/cgi-bin/hittingwtrac.cgi)。第三方数据的权利归原权利人。项目的发布许可不代表对下游再分发的授权。

| 文件 | 记录数 | 内容 |
| --- | ---: | --- |
| [racquets.csv](twu/racquets.csv) | 1,393 | 25 个品牌的球拍规格，含质量、平衡点、挥重、扭重和质心转动惯量 |
| [impact_points.csv](twu/impact_points.csv) | 18,109 | 逐拍逐点的坐标、回弹、有效质量和公式复核值 |
| [quality_flags.csv](twu/quality_flags.csv) | 27 | 缺失值、复用编号和可疑规格 |
| [catalog.csv](twu/catalog.csv) | 1,394 | 原目录名称和实际返回名称 |
| [analyzer_list.csv](twu/analyzer_list.csv) | 295 | 分析器列表与测点表的对应关系 |
| [source_urls.csv](twu/source_urls.csv) | 1,393 | 各型号的回弹和有效质量来源链接 |

## 读表约定

- 使用 `twu_id` 关联规格和测点。每个型号有 13 行，位置由 `from_butt_mm` 和 `offset_mm` 确定。24 条重名型号在页面显示名末尾附加编号。
- `power_pct_raw` 保留原始百分数。25 个原始零值在 `acor_qc` 中留空，页面用 `null` 跳过。有效位置值共 18,084 个，1,370 款球拍具有完整的 13 点数据。
- `hittingweight_g` 是来源给出的有效质量，`eq5_check_g` 是按公式复算的值。
- `PS97S` 被两个名称共用，按实际返回的型号计一次。`DS81` 的拍面面积原值为 11 in²，保留异常标记。

[球拍模型](../racket/README.md) · [热力图原理](../../docs/research/racket-impact.md)
