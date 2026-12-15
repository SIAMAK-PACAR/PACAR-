"""Sound for the MacPherson strut pixel Short: ORIGINAL chiptune (make_chiptune, B minor, seed 19) whose tempo/energy follow
the slow-mo ramp with hits on each x2, plus 8-bit effects synced to the simulation: bump thud (start of the slow-mo and at
tau=0 of the real-speed replay), hydraulic hiss whose level follows the damper speed, a spring creak at max compression,
and a steering whir + top-bearing ticks while the strut turns. No recordings, no downloaded music.
python3 audio_strut.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import qcar_sim as Q
Q.V, Q.HB, Q.LB = 30 / 3.6, 0.07, 1.5
import pacar_music as pm
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.0; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(19)

SECTIONS = [(0, 1.5, 100, 0), (1.5, 4.0, 100, 1), (4.0, 6.0, 104, 2), (6.0, 8.0, 108, 3), (8.0, 10.5, 112, 3),
            (10.5, 13.0, 116, 4), (13.0, 17.5, 122, 5), (17.5, 20.33, 122, 4), (20.33, 30, 100, 0)]
HITS = [4.0, 6.0, 8.0, 10.5, 13.0]
music = pm.make_chiptune(DUR, SECTIONS, key="B", minor=True, seed=19, hits=HITS, sr=SR)

SEGS = [(0.0, 1.5, 0.0), (1.5, 4.0, 1 / 160), (4.0, 6.0, 1 / 80), (6.0, 8.0, 1 / 40), (8.0, 10.5, 1 / 10), (10.5, 13.0, 1 / 4)]
def tau_of(x):
    if x >= 13.0: return -0.05 + (x - 13.0)
    s = 0.030
    for a, b, w in SEGS:
        if x <= a: break
        s += w * (min(x, b) - a)
    return s
tau = np.interp(t, t[::48], np.array([tau_of(x) for x in t[::48]]))
B = Q.sim(1400, 2800, t0=-0.06, t1=2.2)
anim = (t >= 1.5) & (t < 14.8)
vrel = np.interp(tau, B[:, 0], B[:, 4]) * anim
rel = np.interp(tau, B[:, 0], B[:, 2] - B[:, 1]) * anim
fx = np.zeros(N)

def thud(at, g=1.0):
    i0 = int(at * SR); n = int(0.5 * SR); x = np.arange(n) / SR
    y = rng.choice([-1.0, 1.0], n // 6 + 1).repeat(6)[:n] * np.exp(-x * 10) * 0.45
    y += np.where((np.cumsum(55 + 140 * np.exp(-x * 12)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 6) * 0.5
    fx[i0:i0 + n] += y[:N - i0] * g
thud(1.5, 0.7)
thud(13.0 + 0.05, 1.0)

hiss = sosfilt(butter(2, [2500, 9000], "band", fs=SR, output="sos"), rng.standard_normal(N))
fx += hiss * np.clip(np.abs(vrel) / 1.4, 0, 1) ** 0.7 * 0.22

# spring creak: low square with pitch following compression, only while compressed
f0 = 90 + 1500 * np.clip(rel, 0, 0.07)
sq = np.where((np.cumsum(f0) / SR) % 1 < 0.25, 1.0, -1.0)
fx += sosfilt(butter(2, 1800, "low", fs=SR, output="sos"), sq) * np.clip(rel / 0.06, 0, 1) ** 2 * 0.07

# steering (14.8-17.5): EPS whir follows the steering speed, bearing ticks every 3 degrees of rotation
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
u = t - 14.8
delta = np.where((u >= 0) & (t < 17.5), np.where(u < 1.6, smooth(u / 0.8), 1 - smooth((u - 1.6) / 0.8)), 0) * 30
dv = np.abs(np.gradient(delta) * SR)
whir = np.where((np.cumsum(300 + 18 * dv) / SR) % 1 < 0.5, 1.0, -1.0)
fx += sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), whir) * np.clip(dv / 50, 0, 1) * 0.06
ticks = np.floor(delta / 3.0); idx = np.nonzero(np.diff(ticks))[0]
for i in idx:
    n = int(0.015 * SR); x = np.arange(n) / SR
    fx[i:i + n] += np.sign(np.sin(2 * np.pi * 2400 * x))[:N - i] * np.exp(-x * 400) * 0.10

car = (t >= 17.5) & (t < 20.33)
fx += sosfilt(butter(2, 180, "low", fs=SR, output="sos"), rng.standard_normal(N)) * 0.25 * car

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
