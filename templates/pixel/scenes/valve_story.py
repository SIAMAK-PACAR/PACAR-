"""Shared story for the active exhaust valve Short (compose_valve.py + audio_valve.py).
Video time t (s) -> slow-mo rate, rpm, load, real time T, gas flow coordinate G, exhaust pulse times, flap state.
Engine: inline-4, firing order 1-3-4-2 -> 2 exhaust pulses per crank revolution (rpm/30 per second).
Gas speed in the pipe ~20 m/s at 1500 rpm light load up to ~120 m/s at 6500 rpm full load (estimate for a 2.0 l engine).
Pressure pulses (the sound) travel at the speed of sound in hot exhaust, ~500 m/s. Units: 1 = 100 mm.
"""
import numpy as np

FPS = 24
SEG = [(0.0, 1.6, None, 0.0), (1.6, 5.0, "SLOW-MO 1/160", 1 / 160), (5.0, 8.0, "SLOW-MO 1/80", 1 / 80),
       (8.0, 11.0, "SLOW-MO 1/40", 1 / 40), (11.0, 13.5, "SLOW-MO 1/10", 1 / 10), (13.5, 14.5, "SLOW-MO 1/4", 1 / 4),
       (14.5, 15.8, "REAL SPEED", 1.0)]
T_END = 15.8          # end of the mechanism part (car scene after, real speed)
T_FLAP0, T_FLAP1 = 9.0, 9.6
C_SOUND = 5000.0      # u/s (500 m/s)

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]
def rate(t): return seg_at(t)[3] if t < T_END else 1.0
def _ramp(t, a, b, v0, v1, p=1.0):
    k = min(1.0, max(0.0, (t - a) / (b - a))); return v0 + (v1 - v0) * k ** p
def rpm(t):
    if t < 5.0: return 1500.0
    if t < 8.0: return _ramp(t, 5.0, 8.0, 1500, 2000)
    if t < 11.0: return _ramp(t, 8.0, 11.0, 2000, 2500)
    if t < 13.5: return _ramp(t, 11.0, 13.5, 2500, 4000)
    if t < 14.5: return _ramp(t, 13.5, 14.5, 4000, 5000)
    if t < T_END: return _ramp(t, 14.5, T_END, 5000, 6500, 0.7)
    return 3500.0
def load(t):
    if t < 8.0: return 0.3
    if t < 11.0: return 0.6
    return 0.9 if t < T_END else 0.6
def flap(t):          # 0 shut .. 1 open
    if t >= T_END: return 1.0
    k = min(1.0, max(0.0, (t - T_FLAP0) / (T_FLAP1 - T_FLAP0))); return k * k * (3 - 2 * k)
def gas_v(t):          # u/s real
    return 10 * 20.0 * (rpm(t) / 1500.0) ** 0.9 * (0.7 + load(t))

DT = 1 / 4800.0
TT = np.arange(-1.0, 22.0, DT)
_r = np.array([rate(max(x, 0.0)) if x >= 0 else 1 / 160 for x in TT])
REAL = np.concatenate([[0], np.cumsum(_r[:-1] * DT)])
GG = np.concatenate([[0], np.cumsum([gas_v(max(x, 0)) * r * DT for x, r in zip(TT[:-1], _r[:-1])])])
_np = np.array([2 * rpm(max(x, 0)) / 60.0 for x in TT]) * _r
NN = np.concatenate([[0], np.cumsum(_np[:-1] * DT)])
NN = NN - np.interp(1.6, TT, NN) + 0.6875           # first pulse of the mechanism part at t = 2.6
def T_real(t): return float(np.interp(t, TT, REAL))
def G_of(t): return np.interp(t, TT, GG)
def t_of_G(g): return np.interp(g, GG, TT)
# pulse video times (crossings of integer N), only up to the end of the mechanism part
_k = np.floor(NN)
_idx = np.nonzero(np.diff(_k) > 0)[0] + 1
PULSES = [float(TT[i]) for i in _idx if TT[i] < T_END + 6.0]   # include car-scene pulses (audio uses them)
