"""Sound for the catalytic-converter pixel Short (2026-12-17): ORIGINAL chiptune (templates/music/pacar_music.py
make_chiptune, key A minor, seed 5) whose tempo/energy follows the slow-mo ramp (hits on each x2), plus 8-bit effects:
a gas hiss whose brightness/level follows the gas speed, soft high "pings" for the conversions in the brick (dense in
slow motion), a riser + roar-like noise sweep at FLOOR IT, rain + a low cruise hum in the city scene.
No recordings, no downloaded music.   python3 audio_cat.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
import pacar_music as pm
from scipy.signal import butter, sosfilt
OUT = sys.argv[1]
SR = 48000; DUR = 22.7; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(17)
SECTIONS = [(0, 1.5, 100, 0), (1.5, 5.0, 100, 1), (5.0, 7.8, 104, 2), (7.8, 10.6, 108, 3), (10.6, 12.8, 112, 3),
            (12.8, 14.6, 116, 4), (14.6, 16.0, 120, 4), (16.0, 18.6, 125, 5), (18.6, 21.0, 120, 4), (21.0, 30, 100, 0)]
HITS = [5.0, 7.8, 10.6, 12.8, 14.6, 16.0, 17.0]
music = pm.make_chiptune(DUR, SECTIONS, key="A", minor=True, seed=5, hits=HITS, sr=SR)

def fac(x):
    for a, b, f in [(0, 1.5, 0), (1.5, 5.0, 1 / 160), (5.0, 7.8, 1 / 80), (7.8, 10.6, 1 / 40), (10.6, 12.8, 1 / 20),
                    (12.8, 14.6, 1 / 10), (14.6, 16.0, 1 / 4), (16.0, 17.0, 1.0)]:
        if a <= x < b: return f
    if x < 18.6: return 1 + 25 * ((x - 17.0) / 1.6) ** 2
    return 0.0
F = np.array([fac(x) for x in t[::480]]); F = np.interp(t, t[::480], F)
lvl = np.clip(np.log10(1 + F * 160) / np.log10(1 + 26 * 160), 0, 1) * (t < 18.6)   # 0..1
noise = rng.standard_normal(N)
hiss = sosfilt(butter(2, [400, 3000], "band", fs=SR, output="sos"), noise) * (1 - lvl) \
     + sosfilt(butter(2, [1500, 9000], "band", fs=SR, output="sos"), noise) * lvl
hiss = hiss * (0.03 + 0.10 * lvl) * (t >= 1.5)

fx = np.zeros(N)
def add(i, y, g):
    m = min(len(y), N - i)
    if m > 0: fx[i:i + m] += y[:m] * g
def ping(f0, ln=0.07):
    n = int(ln * SR); x = np.arange(n) / SR
    return np.where((x * f0) % 1 < 0.25, 1.0, -1.0) * np.exp(-x * 60)
# conversion pings: random, denser while the brick is in view in slow motion
for x in np.arange(5.0, 14.6, 0.001):
    rate = 6.0 if 7.8 <= x < 12.8 else 2.0
    if rng.random() < rate * 0.001:
        add(int(x * SR), ping(rng.choice([1760, 2093, 2349, 2637])), 0.10)
# riser into FLOOR IT + roar sweep
n = int(1.6 * SR); i0 = int(17.0 * SR); x = np.arange(n) / SR
sweep = np.sign(np.sin(2 * np.pi * np.cumsum(60 + 140 * (x / 1.6) ** 1.5) / SR)) * 0.5 + rng.choice([-1.0, 1.0], n) * 0.5
add(i0, sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), sweep) * (x / 1.6) ** 1.2, 0.35)
add(int(16.2 * SR), pm.riser(SR, rng, 0.8) if hasattr(pm, "riser") else np.zeros(1), 0.2)
# city scene: rain + low cruise hum
car = (t >= 18.6) & (t < 21.0)
rain = sosfilt(butter(2, [2000, 10000], "band", fs=SR, output="sos"), noise[::-1]) * 0.05 * car
hum = np.sign(np.sin(2 * np.pi * 42 * t)) * 0.04 * car
mix = music * 0.55 + fx + hiss + rain + hum
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
