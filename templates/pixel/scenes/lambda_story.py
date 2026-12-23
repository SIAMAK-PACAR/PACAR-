"""Shared story for the lambda-sensor pixel Short (2026-12-24, EXHAUST & FUEL). Import-safe (numpy only).
Classic heated zirconia (narrowband, switching) sensor upstream of the cat, engine at ~2500 rpm part load.
Real time tau = integral of the slow-mo rate. The ECU closed loop makes the mixture swing lean/rich with a half period
of 0.22 s (about 2 switches per second each way - typical for a healthy narrowband sensor at 2500 rpm).
Sensor voltage: ~0.1 V lean, ~0.85 V rich (Nernst cell, steep step at lambda = 1), first-order response
(lean->rich ~30 ms, rich->lean ~60 ms). From FLOOR IT the ECU leaves closed loop and runs rich on purpose (lambda ~0.85).
"""
import numpy as np

FPS = 24
NF, CAR0, LOOP0 = 545, 447, 504        # 22.7 s; car scene from 18.625 s; loop frame from 21.0 s
SEG = [(0.0, 1.5, None, 0.0), (1.5, 5.0, "SLOW-MO 1/160", 1 / 160), (5.0, 7.8, "SLOW-MO 1/80", 1 / 80),
       (7.8, 10.6, "SLOW-MO 1/40", 1 / 40), (10.6, 12.8, "SLOW-MO 1/20", 1 / 20), (12.8, 14.6, "SLOW-MO 1/10", 1 / 10),
       (14.6, 16.0, "SLOW-MO 1/4", 1 / 4), (16.0, 17.0, "REAL SPEED", 1.0), (17.0, 18.65, "REAL SPEED", 1.0)]
T_FLOOR = 17.0

def rate(t):
    for a, b, _, r in SEG:
        if a <= t < b: return r
    return 0.0 if t < 0 else 1.0

_TT = np.arange(0, 18.7, 1 / 4800.0)
_R = np.array([rate(x) for x in _TT])
_TAU = np.concatenate([[0], np.cumsum(_R[:-1] / 4800.0)])
def tau(t): return float(np.interp(min(max(t, 0), 18.65), _TT, _TAU))
TAU_FLOOR = tau(T_FLOOR)

LEAN0, HALF = 0.127, 0.22               # lean until 0.127 s, then rich/lean every 0.22 s
def rich_at(tr):
    """True when the gas reaching the sensor (real time tr) is rich."""
    if tr >= TAU_FLOOR: return True
    if tr < LEAN0: return False
    return int((tr - LEAN0) // HALF) % 2 == 0
def lam(tr):
    if tr >= TAU_FLOOR: return 0.85 + 0.12 * np.exp(-(tr - TAU_FLOOR) / 0.15)
    return 0.97 if rich_at(tr) else 1.03

# sensor voltage by integrating the first-order response in real time
_TR = np.arange(0, 3.6, 0.0005)
_V = np.zeros_like(_TR); v = 0.10
for i, x in enumerate(_TR):
    tgt = 0.85 if rich_at(x) else 0.10
    if x >= TAU_FLOOR: tgt = 0.88
    tc = 0.030 if tgt > v else 0.060
    v += (tgt - v) * (1 - np.exp(-0.0005 / tc)); _V[i] = v
def volts(t): return float(np.interp(tau(t), _TR, _V))

def rpm(t):
    if t < T_FLOOR: return 2500.0
    k = min(1.0, (t - T_FLOOR) / 1.6)
    return 2500.0 + 3700.0 * k ** 0.7

def ecu_cmd(t):
    """what the ECU does with the injectors right now (it reacts to the voltage)."""
    if t >= T_FLOOR: return "FULL RICH"
    return "LESS FUEL" if volts(t) > 0.45 else "MORE FUEL"

if __name__ == "__main__":
    for x in (1.5, 5, 7.8, 10.0, 10.6, 11.0, 12.8, 13.9, 14.2, 14.6, 15.3, 16.0, 16.5, 17.0, 18.6):
        print(f"t={x:5.2f} tau={tau(x):.4f} rich={rich_at(tau(x))} V={volts(x):.2f} ecu={ecu_cmd(x)}")
