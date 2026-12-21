"""Sound for the crankshaft pixel Short (2026-12-22): ORIGINAL chiptune (pacar_music.make_chiptune, ramps with the slow-mo steps,
hit on each x2) + 8-bit effects synced to the model: thump on each visible firing, low whoosh per crank turn that rises with rpm,
oil spray hiss, metal strain in the no-weights section, rain in the car scene. No engine recording. python3 audio_crank.py out.wav
"""
import sys, os
import numpy as np
from scipy.signal import butter, sosfilt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]; sys.argv = ["x"]
import crank_scene as C, pacar_music as pm
SR = 48000; DUR = 22.0; N = int(DUR * SR); t = np.arange(N) / SR; rng = np.random.default_rng(22)
SECT = [(0, 1.5, 100, 0), (1.5, 3.6, 100, 1), (3.6, 7.4, 106, 2), (7.4, 11.4, 112, 3), (11.4, 13.0, 116, 4), (13.0, 14.2, 120, 4), (14.2, 16.2, 125, 5), (16.2, 20.2, 125, 4), (20.2, 30, 100, 0)]
music = pm.make_chiptune(DUR, SECT, key="C", minor=True, seed=22, hits=[3.6, 7.4, 11.4, 13.0, 14.2], sr=SR)
g = np.arange(0, 16.2, 1 / 4000); a = np.interp(t, g, [C.crank(x) for x in g]); run = t < 16.2
fx = np.zeros(N)
def put(t0, y, k):
    i = int(t0 * SR); m = min(len(y), N - i); fx[i:i + m] += y[:m] * k
def sq(f): return np.where((np.cumsum(f) / SR) % 1 < .5, 1., -1.)
def thump(n=.45):
    x = np.arange(int(n * SR)) / SR; m = len(x)
    return rng.choice([-1., 1.], m // 5 + 1).repeat(5)[:m] * np.exp(-x * 10) * .4 + sq(65 + 170 * np.exp(-x * 14)) * np.exp(-x * 7) * .5
put(1.5, thump(), .6)
step = np.floor(a / 180.0)                                  # a firing every 180 deg; close view shows only cylinder 1 (every 720)
for i in np.nonzero(np.diff(step) > 0)[0]:
    x0 = t[i + 1]; n = int(step[i + 1])
    if x0 >= 13.0 or not run[i]: continue
    if x0 < C.CUT1 and n % 4: continue
    put(x0, thump(.3), .42)
rate = np.array([C.rate(x) for x in g]); r = np.interp(t, g, rate) * run
nz = lambda lo, hi: sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), rng.choice([-1., 1.], N))
slow = run & (t >= 1.5) & (t < 13.0)
fx += nz(250, 900) * (np.abs(np.sin(np.radians(a) / 2)) ** 3) * .16 * slow                    # whoosh once per turn
hi = run & (t >= 13.0); fx += (sq(np.maximum(r, 1) / 180.0) * .5 + sq(np.maximum(r, 1) / 90.0) * .25) * .16 * hi    # 8-bit spin tone (2 pulses a turn)
def win(a0, b0): return np.clip((t - a0) / .08, 0, 1) * np.clip((b0 - t) / .12, 0, 1)
fx += nz(3500, 9000) * .05 * win(9.4, 11.4) * (.7 + .3 * np.sin(t * 40))                       # oil spray
fx += sq(70 + 8 * np.sin(np.radians(a))) * .13 * win(11.4, 13.0)                                # strain without weights
fx += rng.standard_normal(N) * .018 * win(16.2, 20.2) + nz(200, 1200) * .035 * win(16.2, 20.2)  # rain + tyres
for x0, f0 in ((5.5, 880), (9.4, 660)):                                                          # card blips
    x = np.arange(int(.12 * SR)) / SR; put(x0, sq(f0 * (1 + (x > .05) * .5)) * np.exp(-x * 14), .18)
fx = sosfilt(butter(2, 9000, "low", fs=SR, output="sos"), fx)
pm.write_wav(OUT, np.tanh((music * .55 + fx) * 1.1) * .85, SR); print("wrote", OUT)
