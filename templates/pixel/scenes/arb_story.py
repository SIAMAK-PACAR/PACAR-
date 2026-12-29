"""Shared story for the anti-roll bar Short (2026-12-30, SUSPENSION, ice palette). No bpy here.
Units: 1 = 100 mm. Front axle seen from the front: left corner = wishbone_scene geometry (x > XC), right = mirror about XC.
Wheel travel per side comes from quarter-car sims (qcar_sim): bump 1 = full-width 60 mm x 1.5 m hump at 50 km/h (both wheels,
the bar only ROTATES); bump 2 = the same hump under the LEFT wheel only (the bar TWISTS and tugs the right wheel up by
COUPLE x the left travel, simplified); corner = body roll in the body frame (outer = left compresses, inner extends).
Anti-roll bar: torsion bar along X (axis y = YB, z = ZB) in two rubber bushings on the subframe, arms back to drop links on
the lower arms; each end angle phi is solved exactly from the drop-link length (ball joints at both ends).
"""
import math, os, sys
import numpy as np
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import qcar_sim as Q
import wishbone_scene as WS          # kin / solve_travel / A2, B2 ... (import-safe)
Q.V, Q.HB, Q.LB = 50 / 3.6, 0.06, 1.5
SIM = Q.sim(1400, 2800, t0=-0.06, t1=3.2)
TB2 = 0.17                            # bump 2 reaches the left wheel (real s)
COUPLE = 0.25
EX = 2.5                              # vertical motion shown x2.5 (said on screen); counters show real values
XC = WS.XC
FPS = 24
SEGS = [(0.0, 1.5, 0.0), (1.5, 4.0, 1 / 160), (4.0, 6.0, 1 / 80), (6.0, 8.0, 1 / 40), (8.0, 10.5, 1 / 10), (10.5, 13.0, 1 / 4)]
TAU0 = 0.015
T_REAL, T_NOBAR, T_CAR, T_LOOP, T_END = 13.0, 15.0, 17.0, 20.5, 22.2
NF = int(round(T_END * FPS)); CAR0 = int(T_CAR * FPS); LOOP0 = int(T_LOOP * FPS)
ROLL_B, ROLL_N = math.radians(2.5), math.radians(4.0)   # example car: with bar / without bar

def tau_of(t):
    if t >= T_REAL: return -0.03 + (t - T_REAL)
    s = TAU0
    for a, b, w in SEGS:
        if t <= a: break
        s += w * (min(t, b) - a)
    return s
def rate(t):
    if t >= T_REAL: return 1.0
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 0.0
def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def _sim(tau):
    a = SIM; i = np.searchsorted(a[:, 0], tau); i = max(1, min(len(a) - 1, i))
    k = (tau - a[i - 1, 0]) / (a[i, 0] - a[i - 1, 0]); r = a[i - 1] + (a[i] - a[i - 1]) * k
    return r[1] * 10, r[2] * 10, r[3] * 10, r[4]          # zs, zu, road (units), vrel (m/s)

def bar_on(t): return not (T_NOBAR + 0.15 <= t < T_CAR)
def roll_of(t, tau):
    r = ROLL_B * smooth((tau - 0.42) / 0.5)
    if t >= T_NOBAR: r = ROLL_B + (ROLL_N - ROLL_B) * smooth((t - T_NOBAR - 0.25) / 0.6)
    return r

def story(t):
    tau = tau_of(t)
    zs1, zu1, r1, v1 = _sim(tau); zs2, zu2, r2, v2 = _sim(tau - TB2)
    tr1, tr2 = zu1 - zs1, zu2 - zs2
    roll = roll_of(t, tau); sroll = WS.travel_roll(roll)
    sL = tr1 + tr2 + sroll; sR = tr1 + COUPLE * tr2 - sroll
    baseL = -zs1 + r1 - zs2 + sroll; baseR = -zs1 + r1 + COUPLE * tr2 - sroll   # road surface heights (no hump 2)
    thL, pL = side(sL); thR, pR = side(sR)
    return dict(t=t, tau=tau, sL=sL, sR=sR, baseL=baseL * EX, baseR=baseR * EX, h1=r1 * EX, h2=r2 * EX, roll=roll,
                dL=sL * EX, dR=sR * EX, twist=math.degrees(pL - pR), phiL=pL, phiR=pR,
                y1=-(Q.LB * 10) / 2 + Q.V * 10 * tau, y2=-(Q.LB * 10) / 2 + Q.V * 10 * (tau - TB2),
                vrel=v1 + v2, bar=bar_on(t), dist=Q.V * 10 * tau)

# ---- anti-roll bar geometry (left-local coordinates) ----
YB, ZB = -3.4, 2.6
X_BEND = 3.4
A_F = np.array([WS.A2[0], -1.4, WS.A2[1]]); B3 = np.array([WS.B2[0], 0.0, WS.B2[1]])
LP0 = A_F + 0.6 * (B3 - A_F) + np.array([0, 0, 0.25])        # drop-link lower ball joint on the lower arm (rest)
END0 = np.array([LP0[0], LP0[1], 3.25])                        # bar end (rest), link vertical at rest
LLINK = float(END0[2] - LP0[2])
R_ARM = math.hypot(END0[1] - YB, END0[2] - ZB); A0 = math.atan2(END0[2] - ZB, END0[1] - YB)
def link_low(th):
    """drop-link lower point for lower-arm angle th (rotation about the A axis, parallel to Y)."""
    d = th - WS.TH0; c, s = math.cos(d), math.sin(d)
    px, pz = LP0[0] - WS.A2[0], LP0[2] - WS.A2[1]
    return np.array([WS.A2[0] + c * px - s * pz, LP0[1], WS.A2[1] + s * px + c * pz])
def bar_end(phi): return np.array([END0[0], YB + R_ARM * math.cos(A0 + phi), ZB + R_ARM * math.sin(A0 + phi)])
def solve_phi(th):
    lp = link_low(th); dx = lp[0] - END0[0]
    rho = math.sqrt(LLINK * LLINK - dx * dx)
    c0 = np.array([YB, ZB]); c1 = np.array([lp[1], lp[2]]); d = float(np.linalg.norm(c1 - c0))
    a = (R_ARM ** 2 - rho ** 2 + d * d) / (2 * d); h = math.sqrt(max(0.0, R_ARM ** 2 - a * a))
    m = c0 + a * (c1 - c0) / d; n = np.array([-(c1 - c0)[1], (c1 - c0)[0]]) / d
    q = max((m + h * n, m - h * n), key=lambda v: v[1])      # the solution ABOVE the arm (bar end over the link)
    return math.atan2(q[1] - ZB, q[0] - YB) - A0
def side(s):
    th = WS.solve_travel(s); return th, solve_phi(th)

if __name__ == "__main__":
    for t in np.arange(0, T_END, 0.5):
        S = story(t); side(S["dL"]); side(S["dR"])
        print(f"t={t:5.2f} tau={S['tau']:.3f} sL={S['sL']*100:6.1f}mm sR={S['sR']*100:6.1f}mm twist={S['twist']:6.2f} roll={math.degrees(S['roll']):.2f}")
