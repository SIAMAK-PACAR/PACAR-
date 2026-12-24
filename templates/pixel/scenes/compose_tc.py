"""Compose the PACAR PIXEL Short: how a torque converter works (2026-12-25, GEARBOX & DRIVETRAIN, steel/gold palette).
python3 compose_tc.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 540 frames = 22.5 s): 0-1.5 hook | 1.5-3.4 1/160 IMPELLER = PUMP (idle, brakes hold the turbine) |
3.4-5.6 1/80 OIL HITS THE TURBINE (gas, car starts) | 5.6-8.4 1/40 STATOR (held, torque x2 -> x1.3) |
8.4-11.2 1/10 COUPLING POINT (wide 3/4, stator freewheels at ~9.75 s) | 11.2-13.8 1/4 LOCK-UP CLUTCH (clamps 11.9-12.6) |
13.8-16.4 REAL SPEED (wide, fast push-in back to the opening view from 14.9) | 16.4-20.8 PACAR car on the test track (x-ray) |
20.8-22.5 opening frame (loop).
Oil (ATF, red dots): 3D particles in the torus channel, loop angle phi advances with the oil circulation (proportional to
impeller-turbine slip, zero when locked), angle theta turns with the element the particle is in (impeller / turbine /
stator); only particles close to the cut plane are drawn so they show the loop in the section. Projected with the camera
stored per frame (numpy), drawn on an RGBA layer AFTER quantise.
"""
import sys, os, json, glob, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
from pixel_compose import _disc_dither
from tc_scene import story, story_xray, angles, rate, A_SH, B_SH, A_CO, B_CO, RC
import numpy as np
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["gearbox"]
FPS, NF, NE, CAR0, LOOP0 = 24, 540, 394, 394, 500
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None), (1.5, 3.4, "SLOW-MO 1/160"), (3.4, 5.6, "SLOW-MO 1/80"), (5.6, 8.4, "SLOW-MO 1/40"),
       (8.4, 11.2, "SLOW-MO 1/10"), (11.2, 13.8, "SLOW-MO 1/4"), (13.8, 16.4, "REAL SPEED")]
STEPS = {3.4: "x2", 5.6: "x2", 8.4: "x4", 11.2: "x2.5", 13.8: "REAL!"}
CARDS = [(1.5, 3.4, ["1 IMPELLER = PUMP"], "THE ENGINE SPINS IT, OIL FLIES OUTWARD", 0),
         (3.4, 5.6, ["2 OIL HITS THE TURBINE"], "THE TURBINE TURNS THE GEARBOX SHAFT", 1),
         (5.6, 8.4, ["3 STATOR TURNS OIL BACK"], "HELD STILL, IT GIVES UP TO 2X TORQUE", 2),
         (8.4, 11.2, ["4 COUPLING POINT"], "AT ~90% SPEED THE STATOR FREEWHEELS", 3),
         (11.2, 13.8, ["5 LOCK-UP CLUTCH"], "TURBINE CLAMPED TO THE COVER: NO SLIP", 4),
         (13.8, 14.9, ["REAL SPEED"], "LOCKED: GEARBOX TURNS AT ENGINE SPEED", None),
         (14.9, 16.4, ["LOCKED!"], "NO SLIP = LESS WASTED FUEL", None)]
CHIPS = ["PUMP", "TURBINE", "STATOR", "COUPLE", "LOCK-UP"]
HOOK = (["HOW DOES A TORQUE", "CONVERTER WORK?"], "2 FANS IN OIL. UP TO 2X TORQUE.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL (FLAT BLADES), LAUNCH SHORTENED."
OIL = [(255, 60, 80), (255, 150, 160), (210, 30, 60)]

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

# ---------------- oil particles ----------------
rng = np.random.default_rng(25)
NP = 900
PHI0 = rng.uniform(0, 360, NP); U = rng.uniform(0.18, 0.86, NP); TH0 = rng.uniform(0, 2 * math.pi, NP)
def elem(phi):
    """0 impeller, 1 turbine, 2 stator for loop angles in degrees."""
    p = (phi + 90) % 360 - 90                       # -90..270
    return np.where((p >= -55) & (p < 90), 0, np.where((p >= 90) & (p < 235), 1, 2))
_TH = None
def theta_table():
    global _TH
    if _TH is None:
        sub = 8; th = TH0.copy(); tab = np.zeros((NE + 1, NP))
        for f in range(NE + 1):
            tab[f] = th
            for k in range(sub):
                t = (f + (k + 0.5) / sub) / FPS
                s = story(t); r = rate(t); ph = PHI0 + 360 * angles(t)[3]
                w = np.array([s["Ni"], s["Nt"], s["Ns"]]) / 60 * 2 * math.pi * r
                th = th + w[elem(ph)] / (FPS * sub)
        _TH = tab
    return _TH

def project(cam, X):
    Mi = np.array(cam["Mi"]); th = cam["th"]
    Xh = np.concatenate([X, np.ones((len(X), 1))], -1) @ Mi.T
    zc = -Xh[:, 2]; zc = np.where(zc < 1e-3, 1e-3, zc)
    return np.stack([W / 2 + (Xh[:, 0] / zc) / th * H / 2, H / 2 - (Xh[:, 1] / zc) / th * H / 2, zc], -1)

def oil(d, f, D):
    t = f / FPS
    ph = np.radians(PHI0 + 360 * angles(t)[3]); th = theta_table()[f] % (2 * math.pi)
    a = A_CO + (A_SH - A_CO) * U; b = B_CO + (B_SH - B_CO) * U
    x = a * np.cos(ph); r = RC + b * np.sin(ph)
    vis = (th < 0.30) | ((th > math.pi - 0.30) & (th < math.pi))
    X = np.stack([x, r * np.sin(th), r * np.cos(th)], -1)[vis]
    Pp = project(D["cam"], X); idx = np.nonzero(vis)[0]
    for (px, py, zc), i in zip(Pp, idx):
        if not (0 <= px < W and 0 <= py < H): continue
        x0, y0 = int(px), int(py)
        d.rectangle([x0 - 1, y0 - 1, x0 + 2, y0 + 2], fill=(20, 6, 10, 255))
        d.rectangle([x0, y0, x0 + 1, y0 + 1], fill=OIL[i % 3] + (255,))

def Lb(ui, pt, s, dx=230, dy=-130, side=None):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 640 < y0 < 1300): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(660, min(1290, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.5: Lb(ui, D["imp"], "IMPELLER = ENGINE", 120, 140, "r")
    elif 2.5 <= t < 3.4: Lb(ui, D["tur"], "TURBINE: BRAKES HOLD IT", 120, 200, "r")
    elif 3.6 <= t < 5.5: Lb(ui, D["tur"], "TURBINE -> GEARBOX", 150, 200, "r")
    elif 5.8 <= t < 7.0: Lb(ui, D["sta"], "STATOR", 160, 140, "r")
    elif 7.0 <= t < 8.3: Lb(ui, D["owc"], "ONE-WAY CLUTCH: HOLDS", 120, 120, "r")
    elif 9.0 <= t < 9.7: Lb(ui, D["flex"], "FROM ENGINE", 120, 160, "r")
    elif 9.8 <= t < 11.1: Lb(ui, D["sta"], "STATOR SPINS FREE", 200, 120, "r")
    elif 11.5 <= t < 12.5: Lb(ui, D["lock"], "LOCK-UP PISTON", 260, 200, "r")
    elif 12.6 <= t < 13.7: Lb(ui, D["lock"], "CLAMPED: 0% SLIP", 260, 200, "r")
    elif 14.1 <= t < 14.8: Lb(ui, D["shaft"], "TO GEARBOX", 150, 160, "l")

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    return lo

def over_layer(f):
    t = f / FPS; D = DATA.get(f); L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if D and t < 16.4: oil(ImageDraw.Draw(L), f, D)
    gauge_lo(L, 205, 404, 24, story(t)["Ni"] / 6000, P)
    return L

def car_frame(f):
    t = f / FPS
    lo = bg_test_track(t, P, hz=300).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 345 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(60, 64, 78), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 176, by - 14, 54, tint=(1.0, 0.85, 0.45), frame=(240, 200, 90))
    gauge_lo(lo, 205, 404, 24, story_xray()["Ni"] / 6000, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 110, 160, 210, 250, 290, 320, 350, 380)] + [car_frame(440)[0].convert("RGB")]
        PAL = build_palette(ims, 48)
    return PAL

def counters(ui, st, real=False):
    ui.counter(f"ENGINE  {int(round(st['Ni'] / 10) * 10):4d} RPM", 930, 262, 18, anchor="ra")
    ui.counter(f"TURBINE {int(round(st['Nt'] / 10) * 10):4d} RPM", 930, 336, 18, anchor="ra",
               col=(255, 110, 80) if st["Ni"] - st["Nt"] > 30 else (140, 255, 160))
    tr = st["TR"]
    ui.counter(f"TORQUE x{tr:.1f}", 60, 336, 18, col=(255, 200, 60) if tr > 1.05 else P["txt"])

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    if f_src < NE: lo = engine_frame(f_src); xr = None
    else: lo, xr = car_frame(f_src)
    lo = quantise(lo, get_pal())
    if f_src < NE: lo = lo.convert("RGBA"); lo.alpha_composite(over_layer(f_src)); lo = lo.convert("RGB")
    if LOOP0 <= f < LOOP0 + 4:                                       # pixel wipe from the car scene into the opening frame
        prev = quantise(car_frame(LOOP0 - 1)[0], get_pal())
        k = (f - LOOP0 + 1) / 4; m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(0, H, 8):
            for x in range(0, W, 8):
                if ((x + y) / (W + H)) < k: md.rectangle([x, y, x + 7, y + 7], fill=255)
        lo = Image.composite(lo, prev, m)
    hi = up(lo); ui = UI(hi, P)
    tt = 0.0 if f >= LOOP0 else t
    if tt < 1.5:                                                    # HOOK (frame 0 == loop end)
        ui.card(HOOK[0], HOOK[1], y=420, px=44, sub_px=20)
        counters(ui, story(0.0))
    elif tt < 16.4:
        D = DATA.get(f); st = story(tt)
        s = seg_at(tt); ui.counter(s[2], 60, 262, 18)
        counters(ui, st)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=420, px=42, scale=pop_scale(tt, a), sub_px=18)
                if chip is not None: ui.chips(CHIPS, chip, y=1345, px=16)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 1215), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if D: labels(tt, D, ui)
    else:                                                           # car scene
        st = story_xray()
        ui.counter("REAL SPEED", 60, 262, 18); counters(ui, st)
        if tt < 18.6: ui.card(["BETWEEN ENGINE", "AND GEARBOX"], "IN A CLASSIC AUTOMATIC CAR", y=420, px=42, scale=pop_scale(tt, 16.4), sub_px=18)
        if xr and tt > 16.9: Lb(ui, xr, "X-RAY: TORQUE CONVERTER", 150, -230, "l")
        if tt >= 18.6:
            ui.card(["NO CLUTCH PEDAL"], "SPINNING OIL CONNECTS THE ENGINE", y=420, px=42, scale=pop_scale(tt, 18.6), sub_px=18)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
