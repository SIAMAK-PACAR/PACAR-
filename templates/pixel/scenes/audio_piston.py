"""Sound for the piston / rings / rod pixel Short (2026-12-15): ORIGINAL chiptune (templates/music/pacar_music.py
make_chiptune) whose tempo/energy follows the slow-mo ramp (hits on each x2), plus 8-bit effects synced to the animation:
an 8-bit BANG on each firing while slow, a ring-scrape hiss whose level follows the real piston speed of the model,
a click at every TDC/BDC stop, road wind in the car scene. No engine recording, no downloaded music.
python3 audio_piston.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]; sys.argv = [sys.argv[0]]
import piston_scene as V
import pacar_music as pm
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 21.0; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(15)

SECTIONS = [(0, 1.5, 104, 0), (1.5, 3.5, 104, 1), (3.5, 5.5, 108, 2), (5.5, 7.5, 112, 3), (7.5, 9.5, 116, 3),
            (9.5, 11.0, 118, 4), (11.0, 12.5, 120, 4), (12.5, 14.5, 124, 5), (14.5, 19.0, 124, 4), (19.0, 30, 104, 0)]
HITS = [3.5, 5.5, 7.5, 9.5, 11.0, 12.5]
music = pm.make_chiptune(DUR, SECTIONS, key="F#", minor=True, seed=7, hits=HITS, sr=SR)

tt = np.arange(0, 14.5, 1 / 4000); ang = np.array([V.crank(x) for x in tt])
a = np.interp(t, tt, ang)
car = (t >= 14.5) & (t < 19.0)
a = np.where(car, ang[-1] + (t - 14.5) * 18000.0, a)
active = t < 19.0
a = np.where(active, a, 0.0)

fx = np.zeros(N)
def put(i, y, g):
    m = min(len(y), N - i)
    if m > 0: fx[i:i + m] += y[:m] * g

# 8-bit BANG at each firing TDC (a crosses a multiple of 720) while the ramp is slow
fire_n = np.floor(a / 720.0)
for c in np.nonzero(np.diff(fire_n) > 0)[0]:
    x0 = t[c + 1]
    if x0 > 7.5: continue
    n = int(0.45 * SR); x = np.arange(n) / SR
    y = rng.choice([-1.0, 1.0], n // 4 + 1).repeat(4)[:n] * np.exp(-x * 9) * 0.5
    y += np.where((np.cumsum(70 + 160 * np.exp(-x * 14)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 7) * 0.45
    put(c + 1, y, 0.55)
# the very first firing is at t = 1.5 (a = 0 is frozen during the hook) - make sure it is there
n = int(0.5 * SR); x = np.arange(n) / SR
y = rng.choice([-1.0, 1.0], n // 4 + 1).repeat(4)[:n] * np.exp(-x * 8) * 0.55 + np.where((np.cumsum(65 + 170 * np.exp(-x * 12)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 6) * 0.5
put(int(1.5 * SR), y, 0.6)

# click at every stop (TDC / BDC = a crosses a multiple of 180), audible in the slow part only
stop_n = np.floor(a / 180.0)
for c in np.nonzero(np.diff(stop_n) > 0)[0]:
    x0 = t[c + 1]
    if x0 < 1.6 or x0 > 9.5: continue
    n = int(0.04 * SR); x = np.arange(n) / SR
    y = np.where((np.cumsum(np.full(n, 1400.0)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 120)
    put(c + 1, y, 0.16 if x0 > 7.5 else 0.10)

# ring scrape hiss: level follows the model's piston speed (visual), capped
g = np.radians(a); s = V.R * np.cos(g) + np.sqrt(V.L ** 2 - (V.R * np.sin(g)) ** 2)
v = np.abs(np.gradient(s) * SR) * 0.1                          # m/s
lvl = np.clip(v / 12.0, 0, 1) ** 0.6 * 0.07 * (t >= 1.5) * active
hiss = sosfilt(butter(2, [2500, 7000], "band", fs=SR, output="sos"), rng.choice([-1.0, 1.0], N)) * lvl
wind = sosfilt(butter(2, [200, 1500], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.05 * car

mix = music * 0.55 + fx + hiss + wind
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
