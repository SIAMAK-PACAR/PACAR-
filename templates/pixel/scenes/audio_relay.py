"""Sound for the relay pixel Short (2026-12-19): ORIGINAL chiptune (pacar_music.make_chiptune, key A minor, seed 19) whose
tempo/energy follow the slow-mo ramp with a hit on each x2, plus 8-bit effects synced to story() from relay_scene.py:
dash-switch tick on every switch change, coil hum while current flows, a sharp CLICK when the armature slams onto 87,
a lighter CLACK when the spring throws it back onto 87a, fan whoosh following the visible blade-pass rate, rain + road in
the car scene. No recordings, no downloaded music.  python3 audio_relay.py out.wav
"""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import pacar_music as pm
from relay_scene import story, rate, IC_MAX
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(19)

SECTIONS = [(0, 1.5, 104, 0), (1.5, 5.5, 104, 1), (5.5, 7.5, 108, 2), (7.5, 9.5, 112, 3), (9.5, 11.5, 116, 3),
            (11.5, 13.5, 120, 4), (13.5, 16.5, 126, 5), (16.5, 20.5, 120, 4), (20.5, 30, 104, 0)]
HITS = [5.5, 7.5, 9.5, 11.5, 13.5]
music = pm.make_chiptune(DUR, SECTIONS, key="A", minor=True, seed=19, hits=HITS, sr=SR)

ts = np.arange(0, 16.5, 1 / 2000)
st = [story(x) for x in ts]
fx = np.zeros(N)
def put(at, y, g=1.0):
    i = int(at * SR); n = min(len(y), N - i)
    if n > 0: fx[i:i + n] += y[:n] * g
def lp(x, f): return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
def sq(f, L, decay):
    x = np.arange(int(L * SR)) / SR; return np.where((x * f) % 1 < 0.5, 1.0, -1.0) * np.exp(-x * decay)
def noise(L, decay, step=4):
    n = int(L * SR); x = np.arange(n) / SR
    return rng.choice([-1.0, 1.0], n // step + 1).repeat(step)[:n] * np.exp(-x * decay)

# events from the story (switch changes, contact make on 87, contact back on 87a)
sw_t, make_t, brk_t = [], [], []
for a, b in zip(st, st[1:]):
    if a["sw"] != b["sw"]: sw_t.append(b["t"])
    if a["contact"] != "NO" and b["contact"] == "NO": make_t.append(b["t"])
    if a["contact"] != "NC" and b["contact"] == "NC" and a["t"] > 1.0: brk_t.append(b["t"])
sw_t, make_t, brk_t = [[x for x in L if abs(x - 13.5) > 0.01] for L in (sw_t, make_t, brk_t)]   # hard cut into the replay is not an event
print("switch", sw_t, "click", make_t, "clack", brk_t)
for x in sw_t: put(x, sq(3200, 0.03, 160), 0.22)                       # rocker tick
for x in make_t:                                                       # CLICK: armature slams onto the core / 87
    put(x, sq(1800, 0.06, 70), 0.38); put(x, noise(0.05, 110, 3), 0.33); put(x, sq(220, 0.12, 30), 0.25)
for x in brk_t:                                                        # CLACK: spring throws it back onto 87a
    put(x, sq(1300, 0.05, 80), 0.24); put(x, noise(0.04, 120, 4), 0.2)

# coil hum (pulse), louder with coil current, pitch with the visible speed
Ic = np.interp(t, ts, [s["Ic"] for s in st], right=0.0)
R = np.interp(t, ts, [rate(x) for x in ts], right=0.0)
f0 = 110 + 140 * np.clip(R * 4, 0, 1); ph = np.cumsum(f0) / SR
fx += lp(np.where(ph % 1 < 0.3, 1.0, -1.0), 1800) * 0.035 * np.clip(Ic / IC_MAX, 0, 1)
# fan whoosh: noise band + soft pulse at the visible blade-pass rate (5 blades)
rpm = np.interp(t, ts, [s["rpm"] for s in st], right=0.0)
bpf = rpm / 60 * 5 * R
amp = np.clip(bpf / 120, 0, 1)
whoosh = bp(rng.standard_normal(N), 300, 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(np.clip(bpf, 0, 60)) / SR))
fx += whoosh * 0.10 * amp
# car scene: rain + road rumble
car = (t >= 16.5) & (t < 20.5)
fx += (bp(rng.standard_normal(N), 2500, 9000) * 0.06 + lp(rng.standard_normal(N), 250) * 0.22) * car

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
