"""Synthetic engine sound for the 911 (992) flat-six pixel Short, synced to the visual crank of flat6_scene.py.
Every exhaust pulse is placed at the exact moment a cylinder fires in the animation (slow-mo thumps -> real-speed roar).
Uses ENGINE_DNA/09_Scripts/synth_engine.py (BOXER_6 model, firing order 1-6-2-4-3-5). Label on screen + description: synthetic.
python3 audio_m177.py out.wav <repo_root>
"""
import sys, os, math
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
OUT, ROOT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(ROOT, "ENGINE_DNA", "09_Scripts"))
import synth_engine as se
SR = se.SR; DUR = 22.5; N = int(DUR * SR)
eng = se.ENGINES["BOXER_6"]; rng = np.random.default_rng(7)

# --- same crank model as flat6_scene.py ---
SEGS = [(0.0, 1.5, 0), (1.5, 6.3, 75), (6.3, 8.3, 180), (8.3, 10.5, 420), (10.5, 12.3, 1920),
        (12.3, 13.5, 5400), (13.5, 14.8, 24000), (14.8, 16.8, None)]
TOP = 43200
def integ(t):
    s = 0.0
    for a, b, w in SEGS:
        if t <= a: break
        e = min(t, b)
        s += 24000 * (e - a) + (TOP - 24000) * (e - a) ** 2 / (2 * (b - a)) if w is None else w * (e - a)
    return s
F0 = 270.0
cyls = []                                   # (bank, compression-TDC angle) in the same order as the scene
for k in range(3):
    cyls.append(("A", (F0 + 240 * k) % 720)); cyls.append(("B", (F0 + 240 * k + 360) % 720))
A0 = cyls[0][1] + 360 - integ(1.5)
t = np.arange(N) / SR
ang = np.array([A0 + integ(x) for x in np.arange(0, 16.8, 1 / 2000)])
tt = np.arange(0, 16.8, 1 / 2000)
ang_s = np.interp(t, tt, ang, right=np.nan)
# car scene: 3000 rpm cruise (18000 deg/s), engine "dips" from 7200 to 3000 like an upshift
car = (t >= 16.8) & (t < 20.8)
rate_car = 18000 + (TOP - 18000) * np.exp(-(t - 16.8) * 6)
ang_car = ang[-1] + np.cumsum(np.where(car, rate_car, 0)) / SR
ang_s = np.where(car, ang_car, ang_s)
pul = {"A": np.zeros(N), "B": np.zeros(N)}
booms = []
vis_rate = np.gradient(np.nan_to_num(ang_s, nan=0.0)) * SR        # deg/s
for b, F in cyls:
    valid = ~np.isnan(ang_s)
    ph = np.floor((ang_s[valid] - F) / 720.0)
    idx = np.nonzero(np.diff(ph) > 0)[0] + 1
    idx = np.nonzero(valid)[0][idx]
    for i in idx:
        x = t[i]
        load = 1.0 if 14.8 <= x < 16.8 else (0.55 if x >= 16.8 else 0.8)
        slow = vis_rate[i] < 500
        amp = (0.35 + 0.65 * load) * (1 + rng.normal(0, 0.06)) * (1.6 if slow else 1.0)
        pul[b][i] += amp
        if slow: booms.append((i, amp))
sig = {}
for b, ch in (("A", "L"), ("B", "R")):
    ir = se.exhaust_ir(eng, rng, ch)
    sig[b] = fftconvolve(pul[b], ir)[:N]
# slow-motion thumps get a deep, stretched body (like slowed-down audio)
nb = int(0.5 * SR); tb = np.arange(nb) / SR
boom = np.sin(2 * np.pi * (42 + 30 * np.exp(-tb * 12)) * tb) * np.exp(-tb * 7)
bt = np.zeros(N)
for i, amp in booms:
    m_ = min(nb, N - i); bt[i:i + m_] += boom[:m_] * amp
def rms(x, a, b): return float(np.sqrt(np.mean(x[int(a * SR):int(b * SR)] ** 2)) + 1e-9)
fast = rms(sig["A"] + sig["B"], 13.5, 16.8)
for b in sig: sig[b] /= fast                                   # real-speed section = reference level 1
bt *= 0.55 / rms(bt, 1.5, 10.5)                                 # slow-mo thumps sit below the real-speed roar
for b in sig: sig[b] += bt
# fade engine at the loop return
env = np.ones(N); m = t >= 20.8; env[m] = np.clip(1 - (t[m] - 20.8) / 0.25, 0, 1)
for b in sig: sig[b] *= env
# intake / induction noise and turbo whistle follow the visual crank speed
rate_n = np.clip(np.nan_to_num(vis_rate) / TOP, 0, 1) * env
noise = rng.standard_normal(N)
intake = sosfilt(butter(2, [300, 2500], btype="band", fs=SR, output="sos"), noise) * (0.02 + 0.10 * rate_n)
boost_on = np.clip((t - 8.3) / 1.0, 0, 1) * env
wf = 2500 + 5000 * np.sqrt(rate_n)
whistle = np.sin(2 * np.pi * np.cumsum(wf) / SR) * 0.018 * boost_on * (0.3 + rate_n)
# garage ambience (identical level at start and end so the loop is seamless)
amb = sosfilt(butter(2, [60, 400], btype="band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.012
amb += np.sin(2 * np.pi * 50 * t) * 0.003
# 8-bit "x2" blips at each speed step
blip = np.zeros(N)
for x in (6.3, 8.3, 10.5, 12.3, 13.5, 14.8):
    i = int(x * SR); n = int(0.09 * SR); tb = np.arange(n) / SR
    f = 500 + 1400 * tb / tb[-1]; sq = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-tb * 18) * 0.05
    blip[i:i + n] += sq
L = sig["A"] + 0.35 * sig["B"]; R = sig["B"] + 0.35 * sig["A"]
pk = np.max(np.abs(np.stack([L, R]))) + 1e-9
L = np.tanh(L / (3.2 * rms(L, 13.5, 16.8)) * 1.2); R = np.tanh(R / (3.2 * rms(R, 13.5, 16.8)) * 1.2)
common = intake + whistle + amb + blip
st = np.stack([L + common, R + common], 1)
st /= np.max(np.abs(st)) / 0.8
se.write_wav(OUT, st)
print("wrote", OUT)
