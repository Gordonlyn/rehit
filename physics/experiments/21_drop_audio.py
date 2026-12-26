"""drop_test.py 的声音识别，在合成录音上测。没有真实录音。约 10 秒。"""
import json, os, sys, tempfile, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
from rehit_physics.bounce import fall_speed, flight_time, CONTACT
from drop_test import analyse
rng = np.random.default_rng(7); FS = 48000


def recording(e, h, snr, clutter):
    """落地声 = 几毫秒的衰减噪声，响度随落地速度变；背景 = 白噪声 + 低频嗡声；clutter 是乱入的杂音个数。"""
    s = fall_speed(h); t, v = [.8], [s]
    for _ in range(5):
        T, s2 = flight_time(s*(e + .01*rng.standard_normal())); t.append(t[-1] + T + CONTACT); v.append(s2); s = s2
    n = int((t[-1] + .8)*FS); x = rng.standard_normal(n)*fall_speed(h)/snr + .5*np.sin(2*np.pi*120*np.arange(n)/FS)
    def add(at, amp):
        k = int(.03*FS); q = np.arange(k)/FS; i = int(at*FS); x[i:i+k] += amp*np.exp(-q/.004)*rng.standard_normal(k)*2
    for a, b in zip(t, v): add(a, b)
    for _ in range(clutter): add(rng.uniform(0, .6), rng.uniform(1, 5))
    return (x/abs(x).max()*30000).astype("<i2")


R = {}
with tempfile.TemporaryDirectory() as d:
    for name, snr, cl in (("安静", 100, 0), ("普通", 30, 1), ("很吵", 8, 2)):
        err, miss = [], 0
        for _ in range(60):
            e, h = rng.uniform(.68, .86), rng.uniform(1.0, 2.0); f = os.path.join(d, "a.wav")
            with wave.open(f, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); w.writeframes(recording(e, h, snr, cl).tobytes())
            r = analyse(f)
            if r is None: miss += 1
            else: err.append(r[2].mean() - e)
        a = np.abs(err); R[name] = dict(没听出来=f"{miss}/60", 误差中位=round(float(np.median(a)), 4), 九成以内=round(float(np.quantile(a, .9)), 4), 最大=round(float(a.max()), 4))
json.dump(R, open(os.path.join(HERE, "../results/21_drop_audio.json"), "w"), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False, indent=1))
