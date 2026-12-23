from world import OUT; import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in ("Hiragino Sans GB", "PingFang SC", "Songti SC", "Arial Unicode MS"):
    if any(f == x.name for x in fm.fontManager.ttflist): plt.rcParams["font.sans-serif"] = [f]; break
plt.rcParams.update({"axes.unicode_minus": False, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#bbbbbb", "text.color": "#191919", "axes.labelcolor": "#444444", "xtick.color": "#666666", "ytick.color": "#191919", "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left"})
L = lambda n: json.load(open(OUT/n)); FIG = OUT.parent/"figures"; FIG.mkdir(exist_ok=True); C = dict(测量="#257de0", 球="#f47230", 环境="#00a383")
a, b, e, s, r = L("08_initial_error.json"), L("09_rigid_body.json"), L("10_environment.json"), {q["factor"]: q for q in L("02_sensitivity.json")}, L("12_remedies.json")
# 图 1：全部因素排队
snd = r["扣掉声音传播时间｜前 0.4 秒｜落点"]; W = lambda u: e["wind"][u]["along"]
rows = [("声音晚到 20 毫秒没扣（只看前 0.4 秒）", snd["bias_after"]-snd["bias_before"], "测量"), ("出球仰角差 1 度", a["per_unit"]["elev_per_deg"], "测量"), ("球速差 1 m/s", a["per_unit"]["speed_per_mps"], "测量"), ("击球点前后差 30 cm", .3, "测量"), ("击球高度差 10 cm", s["击球高度 ±10 cm"]["land_x"], "测量"),
        ("出球转速差 500 rpm", s["转速 ±500 rpm（不同球员之间约 1 个标准差）"]["land_x"], "测量"), ("升力系数差 15%", s["升力系数 ±15%（逐球波动）"]["land_x"], "球"), ("合规范围内最大最轻的球", b["球的大小和重量"]["dx_m"], "球"), ("绒毛起毛或磨秃，阻力 ±10%", b["绒毛起毛或磨秃"]["dx_m"], "球"), ("飞行中转速掉 14%", b["转速衰减"]["dx_m"], "球"), ("击球持续 5.5 毫秒（上限）", b["击球不是一瞬间"]["dx_m"], "球"), ("落地擦出的一道印（上限）", b["落点其实是一道擦痕"]["dx_m"], "球"), ("离拍后球还在变形（上限）", b["离拍后形变回弹"]["dx_m"], "球"),
        ("顺逆风 3 m/s", W("3"), "环境"), ("顺逆风 1.5 m/s", W("1.5"), "环境"), ("平均风 3 m/s 已算，剩下的阵风", e["gust"]["summary_3"]["gust_mid"], "环境"), ("气温差 9 度", e["气温"]["dx_m"], "环境"), ("气压高低", e["气压"]["dx_m"], "环境"), ("湿度 40% 到 100%", e["湿度"]["dx_m"], "环境"), ("空气浮力", e["空气浮力"]["dx_m"], "环境"), ("各地重力不同", e["重力取 9.81"]["dx_m"], "环境"), ("地球自转", e["地球自转"]["dx_m"], "环境")]
rows.sort(key=lambda q: q[1]); y = np.arange(len(rows)); v = np.array([q[1] for q in rows])*100
fig, ax = plt.subplots(figsize=(9.6, 7.6)); ax.axvspan(.1, 5, color="#f1f3f5", zorder=0); ax.axvspan(30, 400, color="#fdeee6", zorder=0); ax.barh(y, v-.1, left=.1, height=.64, color=[C[q[2]] for q in rows], zorder=2); ax.set_xscale("log"); ax.set_xlim(.1, 400)
for i, x in zip(y, v): ax.text(x*1.07, i, f"{x:.0f}" if x >= 9.5 else f"{x:.1f}", va="center", fontsize=9.5)
ax.set_yticks(y, [q[0] for q in rows]); ax.tick_params(length=0); ax.set_xticks([.1, 1, 5, 30, 100], ["0.1", "1", "5", "30", "100"]); ax.minorticks_off(); ax.set_xlabel("落点平均移动多少厘米（横轴是对数刻度）"); ax.set_ylim(-.7, len(rows)+.5)
for x, t in ((.12, "可忽略：不到 5 厘米"), (5.3, "小"), (32, "必须处理：30 厘米以上")): ax.text(x, len(rows)-.1, t, fontsize=9.5, color="#666666")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=C[k]) for k in C], labels=["测量不准", "球本身的差异和变形", "环境"], loc="lower right", frameon=False, bbox_to_anchor=(.69, .03)); fig.savefig(FIG/"误差排队.png", dpi=170, bbox_inches="tight"); plt.close()
# 图 2：测得更准，能准到多少
fig, ax = plt.subplots(figsize=(8.6, 3.9)); X = np.array([.1, .3, 1, 3, 10])
for (k, d), col, lab, dy in zip(a["precision"].items(), ("#257de0", "#9aa5b1"), ("接近真实：风、旋转、空气都不知道", "理想情况：没有风，空气参数已知"), (9, -14)):
    Y = [q["rmse"] for q in d.values()]; ax.plot(X, Y, color=col, lw=2, marker="o", ms=6, mec="white", label=lab); [ax.annotate(f"{q:.2f}", (x, q), (0, dy), textcoords="offset points", ha="center", fontsize=9.5, color=col) for x, q in zip(X, Y)]
ph = a["phone"]["后方 2.5 m，前 0.4 秒"]["land"]["rmse"]; ax.axhline(ph, color="#f47230", lw=1.4, ls="--"); ax.text(.1, ph+.04, f"后方一台手机：{ph:.2f} 米", color="#c4541a", fontsize=9.5); ax.set_xscale("log"); ax.set_xticks(X, ["1 毫米", "3 毫米", "1 厘米", "3 厘米", "10 厘米"]); ax.minorticks_off(); ax.tick_params(length=0); ax.set_ylim(-.17, 1.75); ax.set_xlabel("每一帧球的三维位置误差"); ax.set_ylabel("落点误差 RMSE（米）"); ax.grid(axis="y", color="#e8e8e8", lw=.8); ax.set_axisbelow(True); ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, .86)); fig.savefig(FIG/"测量精度与落点.png", dpi=170, bbox_inches="tight")
