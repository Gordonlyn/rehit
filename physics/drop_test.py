"""听拍球的声音，算这颗球在这块场地的恢复系数 e。

录法：手机放在落点旁边开始录像，球从 1.5 米左右松手（别往下扔），让它自己弹 4 次以上，做 3 遍，每遍分开录。
用法：python drop_test.py 录像1.mp4 录像2.mp4 ... [--height 1.5]
读视频要装 ffmpeg；16 位 wav 可以直接读。--height 是球底到地面的米数，不写也能算。
"""
import argparse, io, shutil, subprocess, sys, wave
import numpy as np
from rehit_physics.bounce import restitution_from_times


def load(path):
    if path.lower().endswith(".wav"):
        data = open(path, "rb").read()
    else:
        if not shutil.which("ffmpeg"): sys.exit("读视频需要先装 ffmpeg，或先把声音另存成 wav")
        data = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", "-f", "wav", "-"],
                              capture_output=True, check=True).stdout
    w = wave.open(io.BytesIO(data)); fs, ch = w.getframerate(), w.getnchannels()
    if w.getsampwidth() != 2: sys.exit("只支持 16 位 wav")
    x = np.frombuffer(w.readframes(1 << 30), "<i2").astype(float)
    return x[:len(x)//ch*ch].reshape(-1, ch).mean(1), fs


def onsets(x, fs, gap=0.12, k=8.0):
    """落地声的起点（秒）：1 毫秒一格的高频能量，超过背景 k 倍算一次。"""
    y = np.diff(x, prepend=x[0]); m = fs//1000; n = len(y)//m
    env = np.sqrt((y[:n*m].reshape(n, m)**2).mean(1)); thr = k*np.median(env) + 1e-9
    out, i = [], 0
    while i < n:
        if env[i] > thr:
            seg = env[i:i+30]; first = i + int(np.argmax(seg > .3*seg.max()))     # 取冲到峰值三成的时刻
            out.append(first*m/fs); i = first + int(gap*1000)
        else: i += 1
    return np.array(out)


def best_run(t):
    """找最长的一串：间隔一次比一次短，比值在 0.5–0.95（自由弹跳该有的样子）。"""
    best = t[:0]
    for i in range(len(t)):
        run = [t[i]]
        for q in t[i+1:]:
            d = q - run[-1]
            if len(run) >= 2 and not .5 < d/(run[-1]-run[-2]) < .95: break
            if d > 1.6: break
            run.append(q)
        if len(run) > len(best): best = np.array(run)
    return best


def analyse(path, height=None):
    t = best_run(onsets(*load(path)))[:6]
    if len(t) < 3: return None
    s, e = restitution_from_times(t, height)
    return t, s, e


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+"); ap.add_argument("--height", type=float); a = ap.parse_args()
    each = []
    for f in a.files:
        r = analyse(f, a.height)
        if r is None: print(f"{f}: 没听出连续 3 次落地。手机放近一点，周围安静一点再录"); continue
        each.append(r[2].mean()); print(f"{f}: 听到 {len(r[0])} 次落地，" + "，".join(f"落地 {s:.1f} m/s 时 e={e:.3f}" for s, e in zip(*r[1:])))
    if each:
        print(f"\ne = {np.mean(each):.3f}" + (f"（{len(each)} 遍，标准差 {np.std(each, ddof=1):.3f}）" if len(each) > 1 else "（只有 1 遍，建议录 3 遍）"))
        print("这是竖直落下的值。球斜着打进场地时通常弹得更高，见 05_拍球校准.md。")
