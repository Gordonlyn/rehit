from world import OUT; import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in ("Hiragino Sans GB", "PingFang SC", "Songti SC", "Arial Unicode MS"):
    if any(f == x.name for x in fm.fontManager.ttflist): plt.rcParams["font.sans-serif"] = [f]; break
plt.rcParams.update({"axes.unicode_minus": False, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#bbbbbb", "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#191919", "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left"})
C = ["#257de0", "#f47230", "#00b894"]; L = lambda n: json.load(open(OUT/n)); FIG = OUT.parent.parent/"图"; FIG.mkdir(exist_ok=True)
def bars(ax, names, v, hi=(), ref=None):
    y = np.arange(len(v))[::-1]; ax.barh(y, v, .62, color=[C[0] if i in hi else "#b9c4d0" for i in range(len(v))]); ax.set_yticks(y, names); ax.tick_params(length=0); ax.set_xticks([]); ax.spines["bottom"].set_visible(False)
    for a, b in zip(y, v): ax.text(b+.02, a, f"{b:.2f}", va="center", fontsize=9.5)
    if ref: ax.axvline(ref, color="#999999", lw=1, ls=":")
    ax.set_xlim(0, max(v)*1.12)
# 图 1
d, m = L("03b_dominant.json"), L("03_measurement.json"); k = ["主设定", "击球点前后位置", "气动系数、侧旋、转速衰减", "风", "像素误差", "转速", "点角点误差", "气温海拔"]
fig, ax = plt.subplots(1, 2, figsize=(10.5, 4), gridspec_kw=dict(wspace=.72)); v = [d[q]["rmse"] for q in k]
bars(ax[0], ["全部误差都在"]+["假如已知："+q if q not in ("像素误差","点角点误差") else "假如没有："+q for q in k[1:]], v, hi=(1,)); ax[0].set_title("只看前 0.4 秒：少一种误差，落点误差剩多少（米）")
s = [("后方 30 帧，前 0.4 秒", "帧率30"), ("后方 60 帧，前 0.4 秒", "主设定"), ("后方 240 帧，前 0.4 秒", "帧率240"), ("后方架到 4 米高，前 0.4 秒", "后方高4m"), ("侧面 60 帧，前 0.4 秒", "侧面高2.5m"), ("后方 30 帧，看到落地", "整段+帧率30"), ("后方 60 帧，看到落地", "看完整段飞行"), ("后方 240 帧，看到落地", "整段+帧率240"), ("后方 4 米高 60 帧，看到落地", "整段+后方高4m")]
bars(ax[1], [a for a, _ in s], [m[b]["land_x"]["rmse"] for _, b in s], hi=(4, 8)); ax[1].set_title("换一种拍法，落点误差（米）")
fig.savefig(FIG/"图1_误差来源与拍法.png", dpi=200, bbox_inches="tight"); plt.close()
# 图 2
c = L("04_angle.json"); F = [30, 60, 120, 240]; fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.6), gridspec_kw=dict(wspace=.3))
for a, kind, t in zip(ax, ("下网球", "过长球"), ("下网的球：要抬高几度才刚好过网", "出底线的球：要压低几度才刚好进界")):
    ends = []
    for q, col in zip(("直接预测", "观察+差值", "整段拟合"), C):
        y = [c[f"{kind}_{f}"][q]["p90"] for f in F]; e = np.array([c[f"{kind}_{f}"][q]["p90_CI"] for f in F]).T
        a.fill_between(range(4), e[0], e[1], color=col, alpha=.15, lw=0); a.plot(range(4), y, color=col, lw=2, marker="o", ms=6, mec="white", label={"直接预测": "只看前 0.4 秒，直接预测", "观察+差值": "真实结果 + 模型算的变化", "整段拟合": "整段飞行一起拟合"}[q]); ends.append(y[-1])
        a.annotate(f"{y[-1]:.1f}°", (3, y[-1]), (7, 5 if (kind, q) == ("下网球", "观察+差值") else -5 if (kind, q) == ("下网球", "整段拟合") else 0), textcoords="offset points", va="center", fontsize=9.5)
    a.set_xticks(range(4), [f"{f} 帧/秒" for f in F]); a.set_title(t); a.grid(axis="y", color="#e8e8e8", lw=.8); a.set_axisbelow(True); a.set_ylim(0, 3.1); a.spines["left"].set_visible(False); a.tick_params(length=0)
ax[0].set_ylabel("角度建议误差（度，90% 的球不超过）"); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(.5, -.1)); fig.savefig(FIG/"图2_角度建议的误差.png", dpi=200, bbox_inches="tight"); plt.close()
# 图 3
r = L("05_sim_vs_stat.json")["轻偏差"]; S = [10, 20, 50, 100, 300, 1000]; fig, ax = plt.subplots(1, 4, figsize=(11, 3.3), gridspec_kw=dict(wspace=.28))
P = [("同分布", "", "预测落点：和训练球同类"), ("风5m/s", "", "预测落点：突然起风"), ("球速+25%", "", "预测落点：球快 25%"), ("同分布", "Δ", "预测「抬高 2 度会怎样」")]
for a, (n, pre, t) in zip(ax, P):
    for q, col, lab in zip(("物理+校准", "统计(像素特征)" if not pre else "统计", "混合"), C, ("纯物理", "纯统计", "混合（物理 + 学到的修正）")):
        z = np.array([r[n][pre+q][str(s)] for s in S]); a.plot(range(6), z.mean(1), color=col, lw=2, marker="o", ms=5, mec="white", label=lab); a.fill_between(range(6), np.quantile(z, .1, 1), np.quantile(z, .9, 1), color=col, alpha=.13, lw=0)
    if pre: a.axhline(np.mean(r[n]["Δ常数"]["10"]), color="#888888", lw=1, ls="--"); a.text(5, np.mean(r[n]["Δ常数"]["10"])+.04, "死规则：1 度 = 1 米", ha="right", fontsize=8.5, color="#666666")
    a.set_xticks(range(6), S, fontsize=8.5); a.set_title(t, fontsize=10); a.grid(axis="y", color="#e8e8e8", lw=.8); a.set_axisbelow(True); a.set_ylim(0); a.set_xlabel("训练球数"); a.spines["left"].set_visible(False); a.tick_params(length=0)
ax[0].set_ylabel("误差 RMSE（米）"); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(.5, -.14)); fig.savefig(FIG/"图3_模拟与统计.png", dpi=200, bbox_inches="tight")
