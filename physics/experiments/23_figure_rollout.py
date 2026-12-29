"""往前推演的图：左边是误差居中的那一球，右边是误差随时间增长。先跑 22。"""
import importlib, json, pathlib, sys
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE)); R = importlib.import_module('22_rollout')
plt.rcParams.update({'font.sans-serif': ['Hiragino Sans GB', 'PingFang SC', 'Noto Sans CJK SC', 'Arial Unicode MS'], 'axes.unicode_minus': False,
                     'font.size': 12, 'axes.spines.top': False, 'axes.spines.right': False})
r = json.load(open(HERE.parent/'results/22_rollout.json'))['rollout']
order = sorted(r['per_ball_020'], key=lambda n: r['per_ball_020'][n]['physics']); name = order[len(order)//2]
n, ts, px, cam, foot = next(s for s in R.shots() if s[0] == name); a = ts <= R.SEE
q = R.P.fit(ts[a], px[a], cam, foot, 2.)[0]; tt = np.linspace(R.SEE, ts[-1], 40)
phys = R.calib.project(cam, R.P.path(q[None], tt)[0]); quad = np.stack([np.polyval(np.polyfit(ts[a], px[a][:, c], 2), tt) for c in (0, 1)], 1)
BLUE, ORANGE, INK, GREY = '#2a78d6', '#eb6834', '#222222', '#9a9a95'
fig, (x, z) = plt.subplots(1, 2, figsize=(11.5, 4.6), gridspec_kw=dict(wspace=.28))
x.plot(*px[a].T, 'o', ms=6, color=GREY, label='看到的：前 0.2 秒'); x.plot(*px[~a].T, 'o', ms=6, color=INK, label='之后真实拍到的')
x.plot(*phys.T, color=BLUE, lw=2, label='物理模型往前推'); x.plot(*quad.T, color=ORANGE, lw=2, ls='--', label='顺着画面外推')
x.invert_yaxis(); x.set_xlabel('画面横向（像素，比纵向放大）'); x.set_ylabel('画面纵向（像素）'); x.legend(frameon=False, fontsize=10.5)
x.set_title(f'误差居中的一球（{name}）', loc='left', fontsize=12.5)
T = r['table']; s = [t['ahead'] for t in T]
for w, c, l in (('physics', BLUE, '物理模型'), ('gravity_only', '#1baf7a', '只有重力'), ('quadratic', ORANGE, '顺着画面外推')):
    v = [t['px'][w] for t in T]; z.plot(s, v, 'o-', color=c, lw=2, ms=6); z.annotate(l, (s[-1], v[-1]), xytext=(8, 5 if w == 'gravity_only' else -5), textcoords='offset points', color=INK, fontsize=11, va='center')
z.set_yscale('log'); z.set_yticks([1, 3, 10, 30, 100]); z.set_yticklabels(['1', '3', '10', '30', '100']); z.minorticks_off(); z.set_xlim(.04, .31); z.set_xticks(s); z.grid(axis='y', color='#e8e8e4', lw=.8); z.set_axisbelow(True)
z.set_xlabel('往前推多远（秒）'); z.set_ylabel('误差中位数（像素，对数刻度）'); z.set_title('37 个真实网球', loc='left', fontsize=12.5)
fig.savefig(HERE.parent/'figures/往前推演.png', dpi=150, bbox_inches='tight'); print(name)
