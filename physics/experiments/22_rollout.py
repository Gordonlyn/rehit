"""世界模型的考题：只看击球后 0.2 秒，往后一步一步推，和视频里真实拍到的后半段比。
判据见 ../06_判据_往前推演_跑之前写定.md。python3 22_rollout.py，约 1 分钟，要装 numpy、scipy、opencv-python。"""
import json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).parent
sys.path[:0] = [str(HERE.parent), str(HERE/'16_real_tennis')]
import calib, predict as P
from compare import L as TAPE

SEE, STEPS, HALF = 0.2, (.05, .10, .15, .20, .25), .025
NO_AIR = (np.array([0, 0, .95, 28, 8, 0, 0., 1e-4]), np.array([.5, 3, .4, 8, 8, 20, 1e-3, 1e-6]))


def shots():
    for n, t in P.T.items():
        if n == 'OCT15':
            continue
        t = np.array(t); t = t[t[:, 0] > P.H[n][0]+.2]
        yield n, (t[:, 0]-P.H[n][0])/P.FPS, t[:, 1:3], np.array(P.CAM[n]), P.F[n]['foot']


def no_air_fit(ts, px, cam, foot):
    """同一个拟合，阻力和旋转固定为 0。predict.fit 把阻力限制在 0.2 以上，所以另写。"""
    from scipy.optimize import least_squares
    mu, sd = NO_AIR; m = mu.copy(); m[0] = foot[0]+.3; m[1] = foot[1]-.6; best = None
    full = lambda s: np.r_[s, 0., 1e-9]
    def res(s):
        u = calib.project(cam, P.path(full(s)[None], ts)[0]); e = ((u-px)/2.).ravel()
        e = np.sign(e)*np.sqrt(2*(np.sqrt(1+(e/3)**2)-1))*3
        return np.r_[e, (s-m[:6])/sd[:6]]
    for sp in (22, 32):
        s0 = m[:6].copy(); s0[3] = sp
        r = least_squares(res, s0, x_scale=sd[:6], bounds=([-5, -9, .05, 8, -20, -60], [5, 9, 3, 70, 50, 60]), max_nfev=40)
        if best is None or r.cost < best.cost: best = r
    return full(best.x)


def boot(d, k=5000, f=np.median, seed=22):
    i = np.random.default_rng(seed).integers(0, len(d), (k, len(d)))
    return [float(f(d)), *(float(v) for v in np.percentile(f(d[i], axis=1), [2.5, 97.5]))]


def rollout():
    ways, err, cm, used = ('physics', 'gravity_only', 'quadratic', 'linear'), {}, {}, []
    for n, ts, px, cam, foot in shots():
        a = ts <= SEE; b = ~a
        if a.sum() < 6 or not b.any():
            continue
        used.append(n)
        q = P.fit(ts[a], px[a], cam, foot, 2.)[0]; g = no_air_fit(ts[a], px[a], cam, foot)
        poly = lambda d: np.stack([np.polyval(np.polyfit(ts[a], px[a][:, c], d), ts[b]) for c in (0, 1)], 1)
        pos = P.path(q[None], ts[b])[0]
        guess = dict(physics=calib.project(cam, pos), gravity_only=calib.project(cam, P.path(g[None], ts[b])[0]),
                     quadratic=poly(2), linear=poly(1))
        depth = ((pos-cam[2:5]) @ calib.rot(cam[5:8]).T)[:, 2]            # 球离相机多远（沿镜头方向）
        ahead = ts[b]-SEE
        for w in ways:
            e = np.hypot(*(guess[w]-px[b]).T)
            for s in STEPS:
                k = np.abs(ahead-s) <= HALF
                if k.any():
                    err.setdefault((w, s), {})[n] = float(e[k].mean())
                    cm.setdefault((w, s), {})[n] = float((e*depth/cam[0]*100)[k].mean())
    out = dict(balls=len(used), see=SEE, table=[], paired=[])
    for s in STEPS:
        out['table'].append(dict(ahead=s, balls=len(err['physics', s]),
                                 px={w: float(np.median(list(err[w, s].values()))) for w in ways},
                                 cm={w: float(np.median(list(cm[w, s].values()))) for w in ways}))
        for w in ways[1:]:
            d = np.array([err['physics', s][n]-err[w, s][n] for n in err['physics', s]])
            out['paired'].append(dict(ahead=s, against=w, diff_px=boot(d), wins=int((d < 0).sum()), balls=len(d)))
    out['per_ball_020'] = {n: {w: round(err[w, .20][n], 2) for w in ways} for n in err['physics', .20]}
    return out


def pairs(margin=1.0):
    """同一段视频里两球之间：模型说谁更远，尺量的是不是谁更远。只看前后方向。"""
    pred = json.load(open(HERE/'16_real_tennis/data/pred.json'))
    groups = [[n for n in pred if n[:3] == 'OCT' and int(n[3:]) <= 10], [n for n in pred if n[:3] == 'OCT' and int(n[3:]) > 10],
              [n for n in pred if n[:3] == 'OST' and int(n[3:]) <= 9], [n for n in pred if n[:3] == 'OST' and int(n[3:]) > 9]]
    x = {n: (pred[n]['land'][0], TAPE[n][0]) for n in pred}

    def score(gs):
        a, b = [], []
        for g in gs:
            for i in range(len(g)):
                for j in range(i):
                    if g[i] != g[j]:
                        a.append(x[g[i]][0]-x[g[j]][0]); b.append(x[g[i]][1]-x[g[j]][1])
        a, b = np.array(a), np.array(b); k = np.abs(a) >= margin
        return (np.sign(a[k]) == np.sign(b[k])).mean(), int(k.sum()), np.median(np.abs(a-b)[k])
    r = np.random.default_rng(22)
    bs = [score([list(r.choice(g, len(g))) for g in groups])[0] for _ in range(2000)]
    s = score(groups)
    return dict(margin=margin, pairs=s[1], right_direction=float(s[0]),
                ci=[float(v) for v in np.percentile(bs, [2.5, 97.5])], median_abs_error_m=float(s[2]))


if __name__ == '__main__':
    out = dict(rollout=rollout(), pairs=pairs())
    r = out['rollout']; print('球数', r['balls'])
    for t in r['table']:
        print(f"往前 {t['ahead']:.2f} 秒 {t['balls']} 球  像素", {k: round(v, 1) for k, v in t['px'].items()}, ' 厘米', {k: round(v, 1) for k, v in t['cm'].items()})
    for p in r['paired']:
        print(f"往前 {p['ahead']:.2f} 物理 − {p['against']:12s} {p['diff_px'][0]:+.1f} [{p['diff_px'][1]:+.1f}, {p['diff_px'][2]:+.1f}] 像素，物理更准 {p['wins']}/{p['balls']}")
    print(out['pairs'])
    json.dump(out, open(HERE.parent/'results/22_rollout.json', 'w'), indent=1, ensure_ascii=False)
