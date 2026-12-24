"""Sound for the torque-converter pixel Short (2026-12-25): ORIGINAL chiptune (pacar_music.make_chiptune, key A minor, seed 25)
whose tempo/energy follow the slow-mo ramp with a hit on each x2, plus 8-bit effects synced to story() from tc_scene.py:
a pulse whir following the visible impeller spin, a fluid swoosh (band-passed noise, louder with the oil circulation =
slip, silent once locked), a rising pulse sweep when the gas goes down, a click + short ratchet when the stator's one-way
clutch lets go, a soft double "ka-CHUNK" as the lock-up clutch clamps, and wind + road rumble in the car scene.
No recordings, no downloaded music.  python3 audio_tc.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import pacar_music as pm
from tc_scene import story, rate, t_free, T_LOCK0, T_LOCK1, T_END
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(25)

SECTIONS = [(0, 1.5, 100, 0), (1.5, 3.4, 100, 1), (3.4, 5.6, 104, 2), (5.6, 8.4, 108, 3), (8.4, 11.2, 114, 3),
            (11.2, 13.8, 118, 4), (13.8, 16.4, 124, 5), (16.4, 20.8, 118, 4), (20.8, 30, 100, 0)]
HITS = [3.4, 5.6, 8.4, 11.2, 13.8]
music = pm.make_chiptune(DUR, SECTIONS, key="A", minor=True, seed=25, hits=HITS, sr=SR)

ts = t[::96]
ST = [story(x) if x < T_END else story(T_END - 0.01) for x in ts]
Ni = np.interp(t, ts, [s["Ni"] for s in ST]); C = np.interp(t, ts, [s["C"] for s in ST])
Rr = np.interp(t, ts, [rate(x) if x < T_END else 0 for x in ts])
inmech = (t >= 1.5) & (t < T_END)
fx = np.zeros(N)
def put(at, y, g=1.0):
    i = int(at * SR); n = min(len(y), N - i)
    if n > 0: fx[i:i + n] += y[:n] * g

vis = Ni / 60 * np.maximum(Rr, 0) * 24                          # visible blade-pass rate
f0 = np.clip(60 + vis * 0.5, 60, 900); ph = np.cumsum(f0) / SR
whir = sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), np.where(ph % 1 < 0.25, 1.0, -1.0))
fx += whir * 0.05 * inmech * (0.5 + 0.5 * np.clip(np.log10(1 + vis) / 3, 0, 1))

flowv = np.clip(C * np.maximum(Rr, 0) / 2.0, 0, 1) ** 0.5       # visible circulation -> swoosh level
nz = rng.standard_normal(N)
sw = sosfilt(butter(2, [300, 1800], "band", fs=SR, output="sos"), nz)
wob = 0.75 + 0.25 * np.sin(2 * np.pi * np.cumsum(0.5 + 6 * flowv) / SR)
fx += sw * 0.10 * flowv * wob * inmech

def click(n=0.05, f=2400):
    x = np.arange(int(n * SR)) / SR
    return np.where((x * f) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * 90)
def ratchet(dur):
    y = np.zeros(int(dur * SR))
    for k in range(int(dur * 30)):
        c = click(0.02, 3200); i = int(k / 30 * SR); y[i:i + len(c)] += c[:len(y) - i] * 0.5
    return y
def chunk(f=150):
    x = np.arange(int(0.22 * SR)) / SR
    y = np.where((np.cumsum(f - 90 * x / 0.22) / SR) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * 20)
    return y + rng.choice([-1.0, 1.0], len(x) // 8 + 1).repeat(8)[:len(x)] * np.exp(-x * 45) * 0.5
def rise(dur=1.2):
    x = np.arange(int(dur * SR)) / SR
    return np.where((np.cumsum(140 + 500 * x / dur) / SR) % 1 < 0.3, 1.0, -1.0) * np.minimum(1, x * 8) * np.exp(-x * 1.5)
put(3.6, rise(), 0.10)                                       # gas pedal down
tf = t_free(); put(tf, click(), 0.3); put(tf + 0.05, ratchet(0.4), 0.12)       # stator one-way clutch lets go
put(T_LOCK0 + 0.1, chunk(190), 0.22); put(T_LOCK1 - 0.05, chunk(130), 0.36)  # lock-up clamps
put(14.9, chunk(110), 0.25)

car = (t >= T_END) & (t < 20.8)
fx += sosfilt(butter(2, [400, 2500], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.08 * car
fx += sosfilt(butter(2, 140, "low", fs=SR, output="sos"), rng.standard_normal(N)) * 0.25 * car

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
