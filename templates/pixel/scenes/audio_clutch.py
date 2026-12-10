"""Sound for the clutch pixel Short (2026-12-11): ORIGINAL chiptune (pacar_music.make_chiptune, key A minor, seed 12) whose
tempo/energy follow the slow-mo ramp with a hit on each x2, plus 8-bit effects synced to story() from clutch_scene.py:
a pulse-wave whir whose pitch follows the visible spin, a release-bearing CLICK when the pedal starts moving, a gear CLUNK
when the gearbox side reaches the new speed, a friction SCREECH (band noise) while the disc slips under clamp, a THUNK when
it locks, rain + city hum in the car scene. No recordings, no downloaded music.  python3 audio_clutch.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import pacar_music as pm
from clutch_scene import story, rate
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(12)

SECTIONS = [(0, 1.5, 100, 0), (1.5, 5.5, 100, 1), (5.5, 7.5, 104, 2), (7.5, 9.5, 108, 3), (9.5, 11.5, 114, 3),
            (11.5, 13.5, 118, 4), (13.5, 16.5, 124, 5), (16.5, 20.5, 120, 4), (20.5, 30, 100, 0)]
HITS = [5.5, 7.5, 9.5, 11.5, 13.5]
music = pm.make_chiptune(DUR, SECTIONS, key="A", minor=True, seed=12, hits=HITS, sr=SR)

ts = t[::96]
st = np.array([story(x) if x < 16.5 else (1800, 1800, 0, 1) for x in ts])
r = np.array([rate(x) if x < 16.5 else 0 for x in ts])
E = np.interp(t, ts, st[:, 0]); G = np.interp(t, ts, st[:, 1]); Pd = np.interp(t, ts, st[:, 2]); C = np.interp(t, ts, st[:, 3])
R = np.interp(t, ts, r)
fx = np.zeros(N)
def put(at, y, g=1.0):
    i = int(at * SR); n = min(len(y), N - i)
    if n > 0: fx[i:i + n] += y[:n] * g

# whir: square wave at the visible rotation rate x 40 teeth, clamped to an audible 8-bit range
vis = E / 60 * np.maximum(R, 0) * 40
f0 = np.clip(70 + vis * 0.5, 70, 900)
ph = np.cumsum(f0) / SR
whir = np.where(ph % 1 < 0.25, 1.0, -1.0)
whir = sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), whir)
fx += whir * 0.05 * (t >= 1.5) * (t < 16.5) * (0.5 + 0.5 * np.clip(np.log10(1 + vis) / 3, 0, 1))

def click(n=0.05, f=2400):
    x = np.arange(int(n * SR)) / SR
    return np.where((x * f) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * 90)
def clunk():
    x = np.arange(int(0.25 * SR)) / SR
    y = np.where((np.cumsum(180 - 120 * x / 0.25) / SR) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * 18)
    y += rng.choice([-1.0, 1.0], len(x) // 8 + 1).repeat(8)[:len(x)] * np.exp(-x * 40) * 0.6
    return y
for at in (3.6, 14.8): put(at, click(), 0.35)                  # release bearing touches the fingers
for at in (9.4, 15.3): put(at, clunk(), 0.4)                   # gear engaged
for at in (11.2, 15.75): put(at, clunk(), 0.3)                 # disc locks to the flywheel

# friction screech while slipping under clamp
slip = np.clip(np.abs(E - G) / 700, 0, 1) * C * (t < 16.5)
scr = sosfilt(butter(2, [1800, 5200], "band", fs=SR, output="sos"), rng.standard_normal(N))
scr *= 1 + 0.4 * np.sin(2 * np.pi * 23 * t)
fx += scr * np.clip(slip * 1.6, 0, 1) ** 0.8 * 0.30

# car scene: rain + low city hum
car = (t >= 16.5) & (t < 20.5)
fx += sosfilt(butter(2, [3000, 9000], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.10 * car
fx += sosfilt(butter(2, 160, "low", fs=SR, output="sos"), rng.standard_normal(N)) * 0.22 * car

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
