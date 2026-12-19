"""Synthetic engine/exhaust sound for the active exhaust valve Short (2026-12-20). Every exhaust pulse sits on the same pulse
times the video uses (valve_story.PULSES): slow single thumps at 1/160 -> faster -> real-speed roar at FLOOR IT.
Flap shut: the pulses are low-passed and quieter (muffler chambers); flap open: full, bright exhaust note.
Engine model: ENGINE_DNA/09_Scripts/synth_engine.py INLINE_4 (firing order 1-3-4-2). Labelled synthetic on screen + description.
python3 audio_valve.py out.wav <repo_root>
"""
import sys, os
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
OUT, ROOT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(ROOT, "ENGINE_DNA", "09_Scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synth_engine as se
import valve_story as VS
SR = se.SR; DUR = 21.5; N = int(DUR * SR); END = 19.8
eng = se.ENGINES["INLINE_4"]; rng = np.random.default_rng(5)
t = np.arange(N) / SR

pul = np.zeros(N); booms = []
for tp in VS.PULSES:
    if tp >= END: break
    i = int(tp * SR)
    ld = VS.load(tp); slow = VS.rate(tp) <= 1 / 80 and tp < VS.T_END
    amp = (0.4 + 0.6 * ld) * (1 + rng.normal(0, 0.07))
    pul[i] += amp
    if slow: booms.append((i, amp))
ir = se.exhaust_ir(eng, rng, "L")
x = fftconvolve(pul, ir)[:N]
# slow-motion thumps: deep stretched body
nb = int(0.6 * SR); tb = np.arange(nb) / SR
boom = np.sin(2 * np.pi * (38 + 34 * np.exp(-tb * 10)) * tb) * np.exp(-tb * 6)
bt = np.zeros(N)
for i, amp in booms:
    m = min(nb, N - i); bt[i:i + m] += boom[:m] * amp
def rms(v, a, b): return float(np.sqrt(np.mean(v[int(a * SR):int(b * SR)] ** 2)) + 1e-9)
x /= rms(x, 14.5, 15.8)                                     # real-speed roar = reference level
bt *= 0.6 / (rms(bt, 2.5, 3.3) + 1e-9) * 0.5
fl = np.array([VS.flap(v) for v in t])
quiet = sosfilt(butter(2, 320, btype="low", fs=SR, output="sos"), x + bt) * 0.45
loud = x + bt + sosfilt(butter(2, 1800, btype="high", fs=SR, output="sos"), x) * 0.35
eng_sig = quiet * (1 - fl) + loud * fl
env = np.clip(1 - (t - END) / 0.2, 0, 1); env[t < 1.6] = 0
eng_sig *= env
eng_sig = np.tanh(eng_sig / 3.0 * 1.3)
# 8-bit effects
fx = np.zeros(N)
def sq(f0, f1, dur, amp, at):
    n = int(dur * SR); tt = np.arange(n) / SR; f = f0 + (f1 - f0) * tt / dur
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * amp * np.exp(-tt * 3)
    i = int(at * SR); fx[i:i + n] += s[:max(0, min(n, N - i))]
for st in (5.0, 8.0, 11.0, 13.5, 14.5): sq(500, 1900, 0.09, 0.05, st)          # "x2" blips
sq(180, 260, 0.6, 0.03, VS.T_FLAP0)                                            # actuator motor whir
n = int(0.05 * SR); fx[int(VS.T_FLAP1 * SR):int(VS.T_FLAP1 * SR) + n] += rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 80) * 0.12   # flap clunk
sq(900, 900, 0.05, 0.03, 1.6)                                                   # start tick
# garage ambience, identical at start and end (seamless loop)
amb = sosfilt(butter(2, [60, 400], btype="band", fs=SR, output="sos"), rng.standard_normal(N)) * 0.012
mix = eng_sig + fx + amb
st = np.stack([mix, mix * 0.97 + np.roll(mix, 24) * 0.03], 1)
st /= np.max(np.abs(st)) / 0.8
se.write_wav(OUT, st)
print("wrote", OUT)
