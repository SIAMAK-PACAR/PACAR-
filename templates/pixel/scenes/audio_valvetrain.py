"""Sound for the valvetrain pixel Short: ORIGINAL chiptune (templates/music/pacar_music.py make_chiptune) whose tempo/energy
follows the slow-mo ramp, plus 8-bit mechanical effects synced to the animation: a tick when each valve starts to open,
a clack when it lands on its seat (cylinder 1 loud in slow-mo, all 16 valves softly later), a chain whir at the real
link-passing frequency, one 8-bit BANG at cylinder 1's firing. No engine recording, no downloaded music.
python3 audio_valvetrain.py out.wav
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]; sys.argv = [sys.argv[0]]
import valvetrain_scene as V
import pacar_music as pm
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(12)

SECTIONS = [(0, 1.5, 100, 0), (1.5, 6.3, 100, 1), (6.3, 8.3, 104, 2), (8.3, 10.5, 108, 3), (10.5, 12.3, 112, 3),
            (12.3, 13.5, 116, 4), (13.5, 14.8, 120, 4), (14.8, 16.8, 125, 5), (16.8, 20.8, 125, 4), (20.8, 30, 100, 0)]
HITS = [6.3, 8.3, 10.5, 12.3, 13.5, 14.8]
music = pm.make_chiptune(DUR, SECTIONS, key="D", minor=True, seed=4, hits=HITS, sr=SR)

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

# valve events (crossing open / close) for every valve, using the exact lift function of the scene
step = 24                                                              # 2 kHz event resolution
idx = np.arange(0, N, step)
for k in range(4):
    for side in ("in", "ex"):
        lf = np.array([V.lift(k, side, a[i]) if active[i] else 0.0 for i in idx]) > 0.003
        ch = np.nonzero(np.diff(lf.astype(int)))[0]
        for c in ch:
            i = idx[c + 1]; opening = lf[c + 1]; x = t[i]
            loud = (k == 0 and x < 8.3)
            amp = 0.22 if loud else (0.05 if x < 16.8 else 0.025)
            if x >= 20.8: continue
            if opening: blip(i, 1900 if side == "in" else 1500, 1700 if side == "in" else 1300, 0.03, amp * 0.6, 0.25)
            else: blip(i, 900, 500, 0.05, amp, 0.5, noise=0.4)

# 8-bit BANG when cylinder 1 fires (first time, in slow motion)
p0 = (a - V.FIRE[0]) % 720
cross = np.nonzero((np.diff(p0) < -300) & (t[1:] < 8.3) & (t[1:] > 1.5))[0]
for c in cross:
    i = c + 1; n = int(0.45 * SR); x = np.arange(n) / SR
    y = rng.choice([-1.0, 1.0], n // 4 + 1).repeat(4)[:n] * np.exp(-x * 9) * 0.5
    y += np.where((np.cumsum(70 + 160 * np.exp(-x * 14)) / SR) % 1 < 0.5, 1, -1) * np.exp(-x * 7) * 0.45
    m = min(n, N - i); fx[i:i + m] += y[:m] * 0.6

# chain whir: link-passing frequency = sprocket teeth per second (18 per crank turn)
f_link = np.abs(rate) / 360.0 * V.N_CRK
ph = np.cumsum(f_link) / SR
whir = np.where(ph % 1.0 < 0.3, 1.0, -1.0)
lvl = np.clip(np.abs(rate) / 39000, 0, 1) ** 0.5 * 0.05 * (t >= 1.5)
whir = sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), whir) * lvl
# rain in the car scene (soft noise, fades out before the loop point)
rain = sosfilt(butter(2, [1500, 9000], "band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.03 * car

mix = music * 0.55 + fx + whir + rain
fade = np.ones(N); m = (t > 20.6) & (t < 20.8); fade[m] = 1
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
