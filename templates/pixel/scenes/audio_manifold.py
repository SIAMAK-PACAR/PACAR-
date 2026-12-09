"""Sound for the exhaust-manifold pixel Short (2026-12-10): ORIGINAL chiptune (templates/music/pacar_music.py make_chiptune,
new key/seed) whose tempo/energy follows the slow-mo ramp, plus 8-bit effects synced to the animation: a gas "puff" each time
an exhaust valve opens (cylinder 1 loud in slow-mo, all four softly later, so the 1-3-4-2 rhythm is audible), an 8-bit BANG
at cylinder 1's firing, a hot hiss that rises with the manifold heat, wind in the road scene. No recordings, no downloaded music.
python3 audio_manifold.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]; sys.argv = [sys.argv[0]]
import manifold_scene as V
import pacar_music as pm
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(31)

SECTIONS = [(0, 1.5, 100, 0), (1.5, 6.3, 100, 1), (6.3, 8.3, 104, 2), (8.3, 10.5, 108, 3), (10.5, 12.3, 112, 3),
            (12.3, 13.5, 116, 4), (13.5, 14.8, 120, 4), (14.8, 16.8, 125, 5), (16.8, 20.8, 125, 4), (20.8, 30, 100, 0)]
HITS = [6.3, 8.3, 10.5, 12.3, 13.5, 14.8]
music = pm.make_chiptune(DUR, SECTIONS, key="F", minor=True, seed=2, hits=HITS, sr=SR)

# crank angle per sample (animation runs to 16.8 s; car scene = 2000 rpm cruise; loop end = frozen like frame 0)
tt = np.arange(0, 16.8, 1 / 4000); ang = np.array([V.crank(x) for x in tt])
a = np.interp(t, tt, ang)
car = (t >= 16.8) & (t < 20.8)
a = np.where(car, ang[-1] + (t - 16.8) * 12000.0, a)
active = t < 20.8
rate = np.gradient(a) * SR * active                                    # deg/s

fx = np.zeros(N)
def blip(i, f0, f1, ln, amp, duty=0.5, noise=0.0):
    n = int(ln * SR); x = np.arange(n) / SR; f = f0 + (f1 - f0) * x / max(x[-1], 1e-9)
    y = np.where((np.cumsum(f) / SR) % 1.0 < duty, 1.0, -1.0) * np.exp(-x * 30 / ln / 10)
    if noise: y = y * (1 - noise) + rng.choice([-1.0, 1.0], n) * noise
    y *= np.exp(-x / (ln * 0.35)); m = min(n, N - i)
    if m > 0: fx[i:i + m] += y[:m] * amp

# exhaust-valve openings -> gas puff (noise burst + falling pulse), from the scene's exact lift function
step = 24
idx = np.arange(0, N, step)
def puff(i, amp, ln=0.16):
    n = int(ln * SR); x = np.arange(n) / SR
    nz = sosfilt(butter(2, [300, 3500], "band", fs=SR, output="sos"), rng.standard_normal(n))
    y = nz * np.exp(-x * 18) * 0.9 + np.where((np.cumsum(220 * np.exp(-x * 20) + 60) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 25) * 0.35
    m = min(n, N - i)
    if m > 0: fx[i:i + m] += y[:m] * amp
for k in range(4):
    lf = np.array([V.lift(k, "ex", a[i]) if active[i] else 0.0 for i in idx]) > 0.003
    for c in np.nonzero(np.diff(lf.astype(int)) == 1)[0]:
        i = idx[c + 1]; x = t[i]
        if x >= 20.8 or x < 1.5: continue
        amp = 0.5 if (k == 0 and x < 6.3) else (0.28 if x < 13.5 else (0.10 if x < 16.8 else 0.05))
        puff(i, amp, 0.16 if x < 13.5 else 0.05)

# 8-bit BANG when cylinder 1 fires (first time, in slow motion)
p0 = (a - V.FIRE[0]) % 720
cross = np.nonzero((np.diff(p0) < -300) & (t[1:] < 6.3) & (t[1:] > 1.5))[0]
for c in cross:
    i = c + 1; n = int(0.45 * SR); x = np.arange(n) / SR
    y = rng.choice([-1.0, 1.0], n // 4 + 1).repeat(4)[:n] * np.exp(-x * 9) * 0.5
    y += np.where((np.cumsum(70 + 160 * np.exp(-x * 14)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 7) * 0.45
    m = min(n, N - i); fx[i:i + m] += y[:m] * 0.6

# hot hiss rising with the manifold heat (scene heat curve)
hv = np.array([V.heat(x) for x in np.minimum(t, 16.79)]) * (t < 16.8)
hiss = sosfilt(butter(2, [3000, 11000], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.05 * hv
# road wind in the car scene
wind = sosfilt(butter(2, [200, 1500], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.05 * car
mix = music * 0.55 + fx + hiss + wind
fade = np.ones(N); m = (t > 20.6) & (t < 20.8); fade[m] = 1
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
