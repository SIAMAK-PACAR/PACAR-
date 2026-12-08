"""Sound for the spring-vs-shock pixel Short: ORIGINAL chiptune (make_chiptune, key/seed new for this video) whose tempo and
energy follow the slow-mo ramp, plus 8-bit effects synced to the simulation: a bump THUD at impact, a spring "boing"
(pitch follows the no-shock corner's body bounce) at real speed, and a hydraulic hiss whose level follows the shock's
oil speed. No recordings, no downloaded music.  python3 audio_springshock.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import qcar_sim as Q
import pacar_music as pm
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(31)

SECTIONS = [(0, 1.5, 104, 0), (1.5, 5.5, 104, 1), (5.5, 7.5, 108, 2), (7.5, 9.5, 112, 3), (9.5, 11.5, 116, 3),
            (11.5, 13.5, 120, 4), (13.5, 16.5, 124, 5), (16.5, 20.5, 124, 4), (20.5, 30, 104, 0)]
HITS = [5.5, 7.5, 9.5, 11.5, 13.5]
music = pm.make_chiptune(DUR, SECTIONS, key="F", minor=True, seed=7, hits=HITS, sr=SR)

# video time -> simulated real time (same ramp as the scene)
SEGS = [(0.0, 1.5, 0.0), (1.5, 5.5, 1 / 160), (5.5, 7.5, 1 / 80), (7.5, 9.5, 1 / 40), (9.5, 11.5, 1 / 10), (11.5, 13.5, 1 / 4), (13.5, 16.5, 1.0)]
def tau_of(x):
    s = -0.008
    for a, b, w in SEGS:
        if x <= a: break
        s += w * (min(x, b) - a)
    return s
tau = np.array([tau_of(x) for x in t[::48]]); tau = np.interp(t, t[::48], tau)
A = Q.sim(60, 60, t0=-0.05, t1=4.2); B = Q.sim(1400, 2800, t0=-0.05, t1=4.2)
anim = t < 16.5
vB = np.interp(tau, B[:, 0], B[:, 4]) * anim
zsA = np.interp(tau, A[:, 0], A[:, 1]) * anim
fx = np.zeros(N)

# bump thud when the wheel first meets the bump (tau = 0), 8-bit noise + falling square
i0 = int(np.argmax(tau >= 0)); n = int(0.5 * SR); x = np.arange(n) / SR
thud = rng.choice([-1.0, 1.0], n // 6 + 1).repeat(6)[:n] * np.exp(-x * 10) * 0.45
thud += np.where((np.cumsum(55 + 140 * np.exp(-x * 12)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 6) * 0.5
fx[i0:i0 + n] += thud[:N - i0]

# hydraulic hiss: band-passed noise, level = shock oil speed (compression and rebound)
hiss = sosfilt(butter(2, [2500, 9000], "band", fs=SR, output="sos"), rng.standard_normal(N))
fx += hiss * np.clip(np.abs(vB) / 2.0, 0, 1) ** 0.7 * 0.22 * (t >= 1.5)

# spring boing for the no-shock corner at 1/4 and real speed: square wave, pitch follows body position, level its speed
vA = np.gradient(zsA) * SR
lvl = np.clip(np.abs(vA) / 0.4, 0, 1) * ((t >= 11.5) & anim)
f0 = 220 + 900 * np.clip(zsA + 0.05, 0, 0.12)
ph = np.cumsum(f0) / SR
boing = np.where(ph % 1 < 0.3, 1.0, -1.0) * (1 + 0.3 * np.sin(2 * np.pi * 7 * t))
fx += sosfilt(butter(2, 3000, "low", fs=SR, output="sos"), boing) * lvl * 0.10

# car scene: road rumble
car = (t >= 16.5) & (t < 20.5)
fx += sosfilt(butter(2, 180, "low", fs=SR, output="sos"), rng.standard_normal(N)) * 0.25 * car

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
