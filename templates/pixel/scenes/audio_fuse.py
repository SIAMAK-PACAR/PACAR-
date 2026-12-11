"""Audio for the fuse Short (2026-12-12): original chiptune (pacar_music.make_chiptune, key E minor, tempo ramps with the
slow-mo steps, hits on each x2) + 8-bit electrical effects synced to story(): current buzz (pitch follows the current and the
visible speed), crackle at the short, rising sizzle while the neck heats, POP + arc zap at the melt, quiet after it.
python3 audio_fuse.py out.wav
"""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import pacar_music as pm
from fuse_scene import story, rate, VIS
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(31)

SECTIONS = [(0, 1.5, 102, 0), (1.5, 5.5, 102, 1), (5.5, 7.5, 106, 2), (7.5, 9.5, 110, 3), (9.5, 11.5, 114, 3),
            (11.5, 13.5, 118, 4), (13.5, 16.5, 124, 5), (16.5, 20.5, 120, 4), (20.5, 30, 102, 0)]
HITS = [5.5, 7.5, 9.5, 11.5, 13.5]
music = pm.make_chiptune(DUR, SECTIONS, key="E", minor=True, seed=31, hits=HITS, sr=SR)

ts = np.arange(0, DUR, 1 / 200)
st = [story(x) if x < 16.5 else story(0) for x in ts]
I = np.interp(t, ts, [s["I"] if x < 16.5 else 0 for s, x in zip(st, ts)])
HEAT = np.interp(t, ts, [s["heat"] if x < 16.5 else 0 for s, x in zip(st, ts)])
SH = np.interp(t, ts, [s["short"] * (s["melt"] < 0.99) if x < 16.5 else 0 for s, x in zip(st, ts)])
V = np.interp(t, ts, [VIS[rate(x)] if x < 16.5 else 0 for x in ts])
fx = np.zeros(N)
def put(at, y, g=1.0):
    i = int(at * SR); n = min(len(y), N - i)
    if n > 0: fx[i:i + n] += y[:n] * g
def lp(x, f): return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)

# current buzz: 8-bit pulse, pitch from current and visible speed
f0 = np.clip(90 + I * 4 + V * 200, 80, 900)
ph = np.cumsum(f0) / SR
buzz = lp(np.where(ph % 1 < 0.3, 1.0, -1.0), 2200)
fx += buzz * 0.045 * (I > 0.5) * (t >= 1.5) * (t < 16.5) * np.clip(0.4 + I / 60, 0, 1)
# crackle while shorted
cr = (rng.random(N) < 0.004 * (1 + 3 * V)).astype(float)
cr = bp(np.convolve(cr, np.exp(-np.arange(240) / 40), "same") * rng.choice([-1.0, 1.0], N), 1500, 7000)
fx += cr * 1.6 * SH
# sizzle rising with neck heat
fx += bp(rng.standard_normal(N), 2500, 9000) * 0.12 * HEAT ** 1.5 * (t < 16.5)

def pop():
    n = int(0.35 * SR); x = np.arange(n) / SR
    sq = np.where((np.cumsum(900 * np.exp(-x * 14) + 60) / SR) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * 9)
    nz = rng.choice([-1.0, 1.0], n // 6 + 1).repeat(6)[:n] * np.exp(-x * 22)
    return sq * 0.6 + nz * 0.8
def zap(L=0.35):
    n = int(L * SR); x = np.arange(n) / SR
    f = 2400 - 1800 * x / L + 300 * rng.standard_normal(n).cumsum() / np.sqrt(n)
    return np.where((np.cumsum(np.abs(f)) / SR) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * 6)
def click(L=0.04, f=2000):
    x = np.arange(int(L * SR)) / SR; return np.where((x * f) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * 120)
put(3.5, click(), 0.4); put(3.5, zap(0.25), 0.18)            # wire touches the body
put(9.0, pop(), 0.55); put(9.0, zap(0.6), 0.22)              # neck melts (slow-mo)
put(14.3, click(), 0.4); put(14.375, pop(), 0.7)             # real speed
# car scene: road wind + engine-free hum
car = (t >= 16.5) & (t < 20.5)
fx += lp(rng.standard_normal(N), 300) * 0.25 * car

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
