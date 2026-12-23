"""真实球检验的两张图。"""
import sys, json, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent/"16_real_tennis"))
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from compare import P, L
plt.rcParams["font.family"] = ["Heiti TC"]; plt.rcParams["axes.unicode_minus"] = False
R = pathlib.Path(__file__).parents[1]; A, B, G = "#2a78d6", "#f47230", "#52514e"
fig, ax = plt.subplots(1, 2, figsize=(12.4, 5.2), gridspec_kw=dict(width_ratios=[1.05, 1])); a = ax[0]
for x in (18.285, 23.77): a.plot([-5.485, 5.485] if x > 20 else [-4.115, 4.115], [x, x], color="#c9c7c0", lw=1.4)
for y in (-5.485, -4.115, 4.115, 5.485): a.plot([y, y], [17.2, 23.77], color="#c9c7c0", lw=1.4)
for n in P:
    p, l = np.array(P[n]["land"]), L[n]; a.plot([-p[1], -l[1]], [p[0], l[0]], color="#a9a7a0", lw=1); a.scatter(-l[1], l[0], s=34, color=A, zorder=3); a.scatter(-p[1], p[0], s=34, facecolor="white", edgecolor=B, lw=1.8, zorder=4)
a.scatter([], [], s=34, color=A, label="实际量到的落点"); a.scatter([], [], s=34, facecolor="white", edgecolor=B, lw=1.8, label="只看前 0.2–0.5 秒的预测")
a.set_xlim(-6, 6); a.set_ylim(17.2, 24.9); a.set_aspect("equal"); a.set_xlabel("左右（米）"); a.set_ylabel("离近端底线（米）"); a.legend(frameon=False, loc="upper center", ncol=2, fontsize=9.5); a.set_title("37 个真实网球：预测落点和实际落点", loc="left", fontsize=12)
b = ax[1]; d = np.sort([np.hypot(*(np.array(P[n]["land"])-L[n])) for n in P]); s = np.sort(np.hypot(*np.concatenate([json.load(open(f)) for f in sorted((R/"results").glob("16_tw_sim_2.0_*.json"))]).T))
b.step(d, np.arange(1, len(d)+1)/len(d)*100, where="post", color=B, lw=2.2); b.step(s, np.arange(1, len(s)+1)/len(s)*100, where="post", color=A, lw=2.2)
b.text(1.75, 84, "真实球", color="#c4541a", fontsize=11); b.text(.5, 72, "模拟", color=A, fontsize=11, ha="right"); b.axvline(1, color=G, lw=1, ls=":"); b.text(1.04, 6, "及格线：九成在 1 米以内", color=G, fontsize=9.5); b.axhline(90, color=G, lw=1, ls=":")
b.set_xlim(0, 5); b.set_ylim(0, 101); b.set_xlabel("落点误差（米）"); b.set_ylabel("误差不超过它的球（%）"); b.set_title("同样条件下，真实球比模拟更难", loc="left", fontsize=12)
for q in ax: q.spines[["top", "right"]].set_visible(False); q.tick_params(length=0)
fig.tight_layout(); fig.savefig(R/"figures/真实网球_预测与实际.png", dpi=170)
