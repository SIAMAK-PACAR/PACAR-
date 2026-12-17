"""Sound for the dual-clutch pixel Short (2026-12-18): ORIGINAL chiptune (pacar_music.make_chiptune, key F# minor, seed 18)
whose tempo/energy follow the slow-mo ramp with a hit on each x2, plus 8-bit effects synced to story() from dsg_scene.py:
a pulse whir following the visible engine spin, a CLICK + short ratchet when a sleeve slides (preselect), a double
clutch "ka-CHUNK" on each swap (one clutch releases, the other clamps), a quick rev drop sweep on each shift, and wind +
road rumble in the dusk car scene. No recordings, no downloaded music.  python3 audio_dsg.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import pacar_music as pm
from dsg_scene import story, rate
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(18)

SECTIONS = [(0, 1.5, 102, 0), (1.5, 5.5, 102, 1), (5.5, 7.5, 106, 2), (7.5, 9.5, 110, 3), (9.5, 11.5, 116, 3),
            (11.5, 13.5, 120, 4), (13.5, 16.5, 125, 5), (16.5, 20.5, 120, 4), (20.5, 30, 102, 0)]
HITS = [5.5, 7.5, 9.5, 11.5, 13.5]
music = pm.make_chiptune(DUR, SECTIONS, key="F#", minor=True, seed=18, hits=HITS, sr=SR)

ts = t[::96]
E = np.interp(t, ts, [story(x)["E"] if x < 16.5 else story(16.6)["E"] for x in ts])
Rr = np.interp(t, ts, [rate(x) if x < 16.5 else 0 for x in ts])
fx = np.zeros(N)
def put(at, y, g=1.0):
    i = int(at * SR); n = min(len(y), N - i)
    if n > 0: fx[i:i + n] += y[:n] * g

vis = E / 60 * np.maximum(Rr, 0) * 24                          # visible tooth-pass rate
f0 = np.clip(70 + vis * 0.5, 70, 900); ph = np.cumsum(f0) / SR
whir = sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), np.where(ph % 1 < 0.25, 1.0, -1.0))
fx += whir * 0.05 * (t >= 1.5) * (t < 16.5) * (0.5 + 0.5 * np.clip(np.log10(1 + vis) / 3, 0, 1))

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
def sweep(dur=0.35):
    x = np.arange(int(dur * SR)) / SR
    return np.where((np.cumsum(600 * np.exp(-x * 6) + 120) / SR) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * 8)
for a, d in ((3.6, 1.0), (7.7, 1.0), (11.7, 1.0)):            # sleeve slides: click, synchro ratchet, click when locked
    put(a, click(), 0.3); put(a + 0.25, ratchet(d * 0.5), 0.12); put(a + d, click(0.06, 1800), 0.35)
for a, b in ((5.8, 6.8), (9.8, 10.8), (14.8, 15.1)):           # swap: release + clamp, rev drop
    put(a, chunk(190), 0.28); put(b - 0.05, chunk(130), 0.38); put(a + 0.1, sweep(), 0.12)

car = (t >= 16.5) & (t < 20.5)
fx += sosfilt(butter(2, [400, 2500], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.08 * car
fx += sosfilt(butter(2, 140, "low", fs=SR, output="sos"), rng.standard_normal(N)) * 0.25 * car

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
