"""Sound for the anti-roll bar pixel Short: ORIGINAL chiptune (make_chiptune, F# minor, seed 30) whose tempo/energy follow the
slow-mo ramp with hits on each x2, plus 8-bit effects synced to arb_story: bump thuds (both wheels, then the left wheel only, again
in the real-speed replay), a bar "torsion" voice whose pitch follows the twist and whose level follows how fast it changes, metal
ticks every 0.5 deg of twist, bushing rubber squeak, tyre scrub while the car corners, road/wind in the car scene.
No recordings, no downloaded music.   python3 audio_arb.py out.wav
"""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import arb_story as AS
import pacar_music as pm
from scipy.signal import butter, sosfilt
SR = 48000; DUR = AS.T_END; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(30)
SECTIONS = [(0, 1.5, 102, 0), (1.5, 4.0, 102, 1), (4.0, 6.0, 106, 2), (6.0, 8.0, 110, 3), (8.0, 10.5, 114, 3),
            (10.5, 13.0, 118, 4), (13.0, 17.0, 124, 5), (17.0, 20.5, 124, 4), (20.5, 30, 102, 0)]
HITS = [4.0, 6.0, 8.0, 10.5, 13.0]
music = pm.make_chiptune(DUR, SECTIONS, key="F#", minor=True, seed=30, hits=HITS, sr=SR)

ts = np.arange(0, DUR, 1 / 200)
st = [AS.story(x) for x in ts]
tw = np.interp(t, ts, [s["twist"] for s in st]) * np.interp(t, ts, [1.0 if s["bar"] else 0.0 for s in st])
tw[t >= AS.T_CAR] = 0
fx = np.zeros(N)
def thud(at, g=1.0):
    i0 = int(at * SR); n = int(0.45 * SR); x = np.arange(n) / SR
    y = rng.choice([-1.0, 1.0], n // 6 + 1).repeat(6)[:n] * np.exp(-x * 11) * 0.4
    y += np.where((np.cumsum(55 + 140 * np.exp(-x * 12)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 6) * 0.5
    m = max(0, min(n, N - i0)); fx[i0:i0 + m] += y[:m] * g
def t_of_tau(tau, lo=0, hi=AS.T_REAL - 1e-3):
    return float(np.interp(tau, [AS.tau_of(x) for x in ts if lo <= x < hi], [x for x in ts if lo <= x < hi]))
thud(1.5, 0.6); thud(t_of_tau(AS.TB2), 0.7); thud(AS.T_REAL + 0.03, 0.9); thud(AS.T_REAL + 0.03 + AS.TB2, 0.6)
# torsion voice
dtw = np.abs(np.gradient(tw) * SR)
f0 = 120 + 22 * np.abs(tw)
tv = np.where((np.cumsum(f0) / SR) % 1 < 0.3, 1.0, -1.0)
fx += sosfilt(butter(2, 2200, "low", fs=SR, output="sos"), tv) * np.clip(dtw / 12.0, 0, 1) ** 0.8 * 0.10
fx += sosfilt(butter(2, 1200, "low", fs=SR, output="sos"), tv) * np.clip(np.abs(tw) / 9, 0, 1) * 0.03
# ticks every 0.5 deg
steps = np.floor(tw / 0.5); idx = np.nonzero(np.diff(steps))[0]
for i in idx:
    n = int(0.012 * SR); x = np.arange(n) / SR; m = min(n, N - i)
    fx[i:i + m] += (np.sign(np.sin(2 * np.pi * 2400 * x)) * np.exp(-x * 450) * 0.05)[:m]
# bushing squeak when twist changes fast
sq = np.sin(2 * np.pi * np.cumsum(900 + 300 * np.sin(2 * np.pi * 7 * t)) / SR)
fx += sq * np.clip((dtw - 6) / 20, 0, 1) * 0.04
# tyre scrub in corners (roll > 1 deg)
roll = np.interp(t, ts, [s["roll"] for s in st]) / AS.ROLL_B
corner = np.clip(roll - 0.4, 0, 1.2) * ((t >= 10.5) & (t < AS.T_CAR))
fx += sosfilt(butter(2, [1500, 4200], "band", fs=SR, output="sos"), rng.standard_normal(N)) * corner * 0.05
car = (t >= AS.T_CAR) & (t < AS.T_LOOP)
fx += sosfilt(butter(2, 180, "low", fs=SR, output="sos"), rng.standard_normal(N)) * 0.25 * car
fx += sosfilt(butter(2, [400, 2500], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.04 * car
mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
