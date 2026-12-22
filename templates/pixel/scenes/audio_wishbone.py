"""Sound for the double-wishbone pixel Short: ORIGINAL chiptune (make_chiptune, D# minor, seed 27) whose tempo/energy follow
the slow-mo ramp with hits on each x2, plus 8-bit effects synced to the simulation (shared with wishbone_scene): bump thud
(start of the slow-mo and at tau=0 of the real-speed replay), hydraulic hiss following the damper speed, two ball-joint
"tick" voices (upper = higher pitch) every 6 mm of wheel travel, a spring creak at max compression, and a body-roll groan +
wind while the car corners. No recordings, no downloaded music.
python3 audio_wishbone.py out.wav
"""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import wishbone_scene as WS
import pacar_music as pm
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.0; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(27)

SECTIONS = [(0, 1.5, 100, 0), (1.5, 4.0, 100, 1), (4.0, 6.0, 104, 2), (6.0, 8.0, 108, 3), (8.0, 10.5, 112, 3),
            (10.5, 13.0, 116, 4), (13.0, 17.5, 122, 5), (17.5, 20.33, 122, 4), (20.33, 30, 100, 0)]
HITS = [4.0, 6.0, 8.0, 10.5, 13.0]
music = pm.make_chiptune(DUR, SECTIONS, key="D#", minor=True, seed=27, hits=HITS, sr=SR)

ts = t[::48]
tau = np.interp(t, ts, np.array([WS.tau_of(x) for x in ts]))
B = WS.SIM
anim = (t >= 1.5) & (t < WS.T_CORNER)
vrel = np.interp(tau, B[:, 0], B[:, 4]) * anim
rel = np.interp(tau, B[:, 0], B[:, 2] - B[:, 1]) * anim
fx = np.zeros(N)

def thud(at, g=1.0):
    i0 = int(at * SR); n = int(0.5 * SR); x = np.arange(n) / SR
    y = rng.choice([-1.0, 1.0], n // 6 + 1).repeat(6)[:n] * np.exp(-x * 10) * 0.45
    y += np.where((np.cumsum(55 + 140 * np.exp(-x * 12)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 6) * 0.5
    fx[i0:i0 + n] += y[:N - i0] * g
thud(1.5, 0.7); thud(13.0 + 0.05, 1.0)

hiss = sosfilt(butter(2, [2500, 9000], "band", fs=SR, output="sos"), rng.standard_normal(N))
fx += hiss * np.clip(np.abs(vrel) / 1.4, 0, 1) ** 0.7 * 0.18

def tick(i, f, g):
    n = int(0.012 * SR); x = np.arange(n) / SR
    fx[i:i + n] += np.sign(np.sin(2 * np.pi * f * x))[:N - i] * np.exp(-x * 450) * g
steps = np.floor(rel / 0.006); idx = np.nonzero(np.diff(steps))[0]
for i in idx: tick(i, 1800, 0.06); tick(min(N - 1, i + int(0.004 * SR)), 3200, 0.045)

f0 = 90 + 1500 * np.clip(rel, 0, 0.08)
sq = np.where((np.cumsum(f0) / SR) % 1 < 0.25, 1.0, -1.0)
fx += sosfilt(butter(2, 1800, "low", fs=SR, output="sos"), sq) * np.clip(rel / 0.07, 0, 1) ** 2 * 0.07

# cornering 14.8-17.5: roll groan follows the roll angle, wind
roll = np.interp(t, ts, np.array([WS.roll_of(x) for x in ts])) / WS.ROLL
dr = np.abs(np.gradient(roll) * SR)
groan = np.where((np.cumsum(70 + 60 * roll) / SR) % 1 < 0.3, 1.0, -1.0)
fx += sosfilt(butter(2, 900, "low", fs=SR, output="sos"), groan) * np.clip(dr / 1.5, 0, 1) * 0.12
corner = (t >= WS.T_CORNER) & (t < WS.T_CAR)
fx += sosfilt(butter(2, [300, 2500], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.05 * corner
car = (t >= 17.5) & (t < 20.33)
fx += sosfilt(butter(2, 180, "low", fs=SR, output="sos"), rng.standard_normal(N)) * 0.25 * car
rain = sosfilt(butter(2, 4000, "high", fs=SR, output="sos"), rng.standard_normal(N)) * 0.03 * car
fx += rain

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
