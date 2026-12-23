"""Sound for the lambda-sensor pixel Short (2026-12-24): ORIGINAL chiptune (templates/music/pacar_music.py make_chiptune,
key E minor, seed 24) whose tempo/energy follows the slow-mo ramp (hits on each x2), plus 8-bit effects synced to
lambda_story: exhaust hiss (brightness/level follow the slow-mo rate), injector ticks (4 cyl at 2500 rpm = 83 per real
second -> slow ticks in slow motion, a buzz at real speed), soft ion blips (denser when the sensor reads rich), an up-blip on
each lean->rich switch and a down-blip on each rich->lean switch, riser + sweep at FLOOR IT, wind + cruise hum on the road.
No recordings, no downloaded music.   python3 audio_lambda.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "music")); sys.path.insert(0, HERE)
import pacar_music as pm
from lambda_story import rate, tau, volts, rpm, rich_at, T_FLOOR
from scipy.signal import butter, sosfilt
OUT = sys.argv[1]
SR = 48000; DUR = 22.7; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(24)
SECTIONS = [(0, 1.5, 100, 0), (1.5, 5.0, 100, 1), (5.0, 7.8, 104, 2), (7.8, 10.6, 108, 3), (10.6, 12.8, 112, 3),
            (12.8, 14.6, 116, 4), (14.6, 16.0, 120, 4), (16.0, 18.65, 125, 5), (18.65, 21.0, 120, 4), (21.0, 30, 100, 0)]
HITS = [5.0, 7.8, 10.6, 12.8, 14.6, 16.0, 17.0]
music = pm.make_chiptune(DUR, SECTIONS, key="E", minor=True, seed=24, hits=HITS, sr=SR)

ts = t[::240]
R = np.interp(t, ts, [rate(x) if x < 18.65 else 0.0 for x in ts])
TAU = np.interp(t, ts, [tau(x) for x in ts])
VV = np.interp(t, ts, [volts(x) for x in ts])
lvl = np.clip(np.log10(1 + R * 160) / np.log10(1 + 160), 0, 1) * (t >= 1.5) * (t < 18.65)
noise = rng.standard_normal(N)
hiss = sosfilt(butter(2, [300, 2500], "band", fs=SR, output="sos"), noise) * (1 - lvl) \
     + sosfilt(butter(2, [1200, 8000], "band", fs=SR, output="sos"), noise) * lvl
hiss *= (0.025 + 0.09 * lvl) * (t >= 1.5) * (t < 18.65)

fx = np.zeros(N)
def add(i, y, g):
    if i < 0: return
    m = min(len(y), N - i)
    if m > 0: fx[i:i + m] += y[:m] * g
def blip(f0, f1, ln=0.06, duty=0.25):
    n = int(ln * SR); x = np.arange(n) / SR; f = np.linspace(f0, f1, n)
    return np.where((np.cumsum(f) / SR) % 1 < duty, 1.0, -1.0) * np.exp(-x * 40)
def tick():
    n = int(0.012 * SR); x = np.arange(n) / SR
    return rng.choice([-1.0, 1.0], n) * np.exp(-x * 500)
# injector ticks on the real-time grid (83.3 per real second at 2500 rpm; faster from FLOOR IT)
tk = tick(); last = 0.0; k = 0
for i in range(int(1.5 * SR), int(18.65 * SR), 24):
    rp = rpm(t[i]); per = 1.0 / (4 * rp / 120.0)
    if TAU[i] - last >= per:
        last = TAU[i]; add(i, tk, 0.10 if R[i] < 0.2 else 0.05)
# ion blips: random, density follows the ion flux in the picture (more when rich), only in slow motion
for x in np.arange(1.5, 16.0, 0.002):
    i = int(x * SR); fl = 0.12 + 0.88 * max(0.0, (VV[i] - 0.1) / 0.78)
    if rng.random() < 0.002 * 5.0 * fl:
        add(i, blip(2400, 2600, 0.03), 0.05)
# switch blips (detected from the story, real-time switches)
prev = rich_at(0.0)
for i in range(int(1.5 * SR), int(17.0 * SR), 48):
    r = rich_at(TAU[i])
    if r != prev:
        add(i, blip(500, 1000) if r else blip(1000, 500), 0.18); prev = r
# riser into FLOOR IT + roar-ish sweep
n = int(1.65 * SR); i0 = int(T_FLOOR * SR); x = np.arange(n) / SR
sweep = np.sign(np.sin(2 * np.pi * np.cumsum(70 + 160 * (x / 1.65) ** 1.4) / SR)) * 0.5 + rng.choice([-1.0, 1.0], n) * 0.5
add(i0, sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), sweep) * (x / 1.65) ** 1.2, 0.30)
if hasattr(pm, "riser"): add(int(16.2 * SR), pm.riser(SR, rng, 0.8), 0.2)
# road scene: wind + cruise hum
car = (t >= 18.65) & (t < 21.0)
wind = sosfilt(butter(2, [200, 1500], "band", fs=SR, output="sos"), noise[::-1]) * 0.05 * car
hum = np.sign(np.sin(2 * np.pi * 45 * t)) * 0.035 * car
mix = music * 0.55 + fx + hiss + wind + hum
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
