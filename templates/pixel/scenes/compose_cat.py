"""Compose the PACAR PIXEL Short: the catalytic converter (2026-12-17, EXHAUST & FUEL, ember palette).
python3 compose_cat.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 545 frames = 22.7 s):
  0-1.5 hook | 1.5-5.0 1/160 DIRTY GAS IN (inlet + lambda 1) | 5.0-7.8 1/80 HONEYCOMB (3/4 from above)
  7.8-10.6 1/40 BURN CO + HC (inside the channels) | 10.6-12.8 1/20 SPLIT NOx | 12.8-14.6 1/10 CLEANER GAS OUT (lambda 2)
  14.6-16.0 1/4 fact | 16.0-17.0 REAL SPEED (idle) | 17.0-18.6 FLOOR IT push-in | 18.6-21.0 car in the rainy city (x-ray)
  21.0-22.7 opening frame (loop)
Gas model: particles live on a volume coordinate s (monolith-equivalent length, ds/dz = open area / monolith open area),
so the same mass flow speeds up in the narrow pipes and slows in the brick. Real gas speed in the brick ~1.5 m/s at
idle (2.0 l engine, estimate), x26 at full load. Particles stay in the cut-open first row of channels (y ~ 0.05) so the
Blender layer never has to hide them. Each pollutant converts at its own depth in the brick (most near the front).
"""
import sys, os, json, glob, math, random
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_compose import *
from pixel_compose import _disc_dither
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["exhaust"]
FPS, NF, NE, CAR0, LOOP0 = 24, 545, 447, 447, 504
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

# geometry (same numbers as cat_scene.py)
RP, RC, TH = 0.29, 0.66, 0.035
Z_TOP, Z_PIPE1, Z_CAN1, Z_CAN0, Z_PIPE0, Z_BOT = 2.7, 1.2, 0.85, -0.85, -1.2, -2.7
RS, ZS, PITCH = 0.60, 0.75, 0.10

SEG = [(0.0, 1.5, None, 0.0), (1.5, 5.0, "SLOW-MO 1/160", 1 / 160), (5.0, 7.8, "SLOW-MO 1/80", 1 / 80),
       (7.8, 10.6, "SLOW-MO 1/40", 1 / 40), (10.6, 12.8, "SLOW-MO 1/20", 1 / 20), (12.8, 14.6, "SLOW-MO 1/10", 1 / 10),
       (14.6, 16.0, "SLOW-MO 1/4", 1 / 4), (16.0, 17.0, "REAL SPEED", 1.0), (17.0, 18.6, "REAL SPEED", None)]
STEPS = {5.0: "x2", 7.8: "x2", 10.6: "x2", 12.8: "x2", 14.6: "x2.5", 16.0: "REAL!"}
CARDS = [(1.5, 5.0, ["1 DIRTY GAS IN"], "CO + HC + NOx FROM THE ENGINE", 0),
         (5.0, 7.8, ["2 HONEYCOMB"], "THOUSANDS OF CHANNELS, METAL-COATED", 1),
         (7.8, 10.6, ["3 BURN CO + HC"], "Pt + Pd ADD OXYGEN: CO2 + WATER", 2),
         (10.6, 12.8, ["4 SPLIT NOx"], "Rh PULLS THE O OFF: N2 IS LEFT", 3),
         (12.8, 14.6, ["5 CLEANER GAS OUT"], "SENSOR 2 CHECKS THE CAT", 4),
         (14.6, 16.0, ["METALS NOT USED UP"], "THEY ONLY SPEED UP THE REACTIONS", None),
         (16.0, 17.0, ["REAL SPEED"], "WARM ENGINE AT IDLE", None),
         (17.0, 18.6, ["FLOOR IT!"], "THROUGH IN A FEW MILLISECONDS", None)]
CHIPS = ["IN", "CELLS", "BURN", "SPLIT", "OUT"]
HOOK = (["WHAT DOES A", "CATALYTIC", "CONVERTER DO?"], "3 TOXIC GASES. 1 HOT HONEYCOMB.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, CHANNELS ~8X BIGGER, SLOW MOTION."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]
def floor_k(t): return max(0.0, min(1.0, (t - 17.0) / 1.6))
def fac(t):                       # visual / real time, times flow multiplier
    s = seg_at(t)
    if s[3] is None: return 1.0 + 25.0 * floor_k(t) ** 2
    return s[3]
def rpm(t):
    if t < 17.0: return 800
    return 800 + 5200 * floor_k(t) ** 0.6
V_IDLE = 15.0                     # u/s (1.5 m/s) gas speed in the brick at idle
TT = np.arange(0, 18.7, 1 / 2400.0)
SS = np.concatenate([[0], np.cumsum([V_IDLE * fac(x) / 2400.0 for x in TT[:-1]])])
def S_of(t): return float(np.interp(min(t, 18.6), TT, SS))

# volume coordinate s(z) from the top flange down
def r_in(z):
    if z >= Z_PIPE1: r = RP
    elif z >= Z_CAN1: r = RP + (RC - RP) * (Z_PIPE1 - z) / (Z_PIPE1 - Z_CAN1)
    elif z >= Z_CAN0: r = RC
    elif z >= Z_PIPE0: r = RC + (RP - RC) * (Z_CAN0 - z) / (Z_CAN0 - Z_PIPE0)
    else: r = RP
    return r - TH
A_MONO = math.pi * RS ** 2 * 0.8
def area(z):
    if -ZS <= z <= ZS: return A_MONO
    return math.pi * r_in(z) ** 2
ZG = np.linspace(Z_TOP, Z_BOT, 4000)
SG = np.concatenate([[0], np.cumsum([area((a + b) / 2) / A_MONO * (a - b) for a, b in zip(ZG, ZG[1:])])])
S_TOT = float(SG[-1]); S_FACE = float(np.interp(ZS, ZG[::-1], SG[::-1]))
def z_of(s): return np.interp(s, SG, ZG)

# particles
rng = np.random.default_rng(7)
N = 620
S0 = rng.uniform(0, S_TOT + 0.6, N)
U = rng.uniform(-1, 1, N); Vv = rng.uniform(0.05, 0.9, N)
KIND = rng.choice(4, N, p=[0.36, 0.24, 0.28, 0.12])            # 0 CO, 1 HC, 2 NOx, 3 other exhaust gas
DEPTH = np.where(KIND == 2, 0.10 + rng.exponential(0.33, N), 0.06 + rng.exponential(0.22, N))
DEPTH = np.where(rng.random(N) < 0.04, 99.0, DEPTH)           # a few slip through (no cat is perfect)
XMAX = math.sqrt(RS ** 2 - 0.05 ** 2) - 0.05
CELLX = np.clip(np.round(U * RS * 0.9 / PITCH - 0.5), -int(XMAX / PITCH) - 1, int(XMAX / PITCH) - 1) * PITCH + PITCH / 2
CELLX = np.clip(CELLX, -XMAX + 0.02, XMAX - 0.02)
JIT = rng.uniform(-0.022, 0.022, N); JY = rng.uniform(0.025, 0.08, N)
COL_IN = [(255, 50, 50), (255, 150, 30), (240, 215, 40), (110, 92, 104)]
COL_OUT = [(240, 240, 245), (240, 240, 245), (110, 235, 120), (125, 105, 115)]
H2O = (90, 175, 255)
LOOPLEN = S_TOT + 0.6

def pos3(s):
    """3D positions for an array of path coordinates s (0 = top flange)."""
    z = z_of(s); r = np.array([r_in(v) for v in z])
    xp = U * r * 0.85; yp = 0.02 + Vv * r * 0.25
    wi = np.clip((Z_PIPE1 - z) / (Z_PIPE1 - ZS), 0, 1)
    w = np.where(z > 0, wi, np.clip((z - Z_PIPE0) / (-ZS - Z_PIPE0), 0, 1))
    w = w * w * (3 - 2 * w)
    x = xp + (CELLX + JIT - xp) * w; y = yp + (JY - yp) * w
    return np.stack([x, y, z], -1)

def project(cam, X):
    Mi = np.array(cam["Mi"]); th = cam["th"]
    Xh = np.concatenate([X, np.ones((len(X), 1))], -1) @ Mi.T
    zc = -Xh[:, 2]; zc = np.where(zc < 1e-3, 1e-3, zc)
    return np.stack([W / 2 + (Xh[:, 0] / zc) / th * H / 2, H / 2 - (Xh[:, 1] / zc) / th * H / 2, zc], -1)

# Pt / Pd / Rh sites on the cut channel walls (twinkle in close views)
SITES = np.stack([np.round(rng.uniform(-5.5, 5.5, 260)) * PITCH + rng.choice([-0.009, 0.009], 260),
                  rng.uniform(0.004, 0.09, 260), rng.uniform(-ZS, ZS, 260)], -1)
SITES[:, 0] = np.clip(SITES[:, 0], -0.5, 0.5)
SITE_COL = [(235, 235, 245), (205, 205, 215), (255, 225, 180)]

def gas(lo, t, data):
    d = ImageDraw.Draw(lo); cam = data["cam"]
    St = S_of(t); s = (S0 + St) % LOOPLEN; vis = s < S_TOT
    X = pos3(np.minimum(s, S_TOT)); Pp = project(cam, X)
    sp = (S0 + S_of(t - 0.5 / FPS)) % LOOPLEN; Pq = project(cam, pos3(np.minimum(sp, S_TOT)))
    dS = St - S_of(t - 0.22)
    depth = s - S_FACE
    conv = depth > DEPTH
    size = np.clip(np.round(0.03 * (H / 2) / cam["th"] / Pp[:, 2]), 2, 5).astype(int)
    close = 7.8 <= t < 12.9 or t >= 17.9
    if close:                                                   # catalyst sites twinkle
        Q = project(cam, SITES); k = int(t * 10)
        for i, (x, y, zc) in enumerate(Q):
            if 0 <= x < W and 0 <= y < H and (i * 7 + k) % 4 == 0:
                d.point((int(x), int(y)), fill=SITE_COL[i % 3])
    order = np.argsort(-Pp[:, 2])
    for i in order:
        if not vis[i] or sp[i] > s[i] + 1e-9 and False: continue
        x, y, zc = Pp[i]
        if not (-5 < x < W + 5 and -5 < y < H + 5): continue
        kd = KIND[i]; c = conv[i]
        col = COL_OUT[kd] if c else COL_IN[kd]
        sz = size[i] if kd != 3 else max(1, size[i] - 1)
        qx, qy = Pq[i][0], Pq[i][1]
        if sp[i] <= s[i] and math.hypot(x - qx, y - qy) > 3:  # motion streak at high speed
            d.line([(qx, qy), (x, y)], fill=lerp(col, (0, 0, 0), 0.35), width=max(1, sz - 1))
        xi, yi = int(round(x - sz / 2)), int(round(y - sz / 2))
        d.rectangle([xi, yi, xi + sz - 1, yi + sz - 1], fill=col)
        if c and kd == 1:                                       # HC also gives water
            d.rectangle([xi + sz + 1, yi + 1, xi + 2 * sz, yi + sz], fill=H2O)
        if kd < 3 and 0 <= depth[i] - DEPTH[i] < max(dS, 1e-6) and t < 18.6 and 1.5 <= t and (fac(t) <= 0.05 or i % 9 == 0):
            sparkle(d, x, y, 3 if sz < 4 else 5, (255, 255, 255), (255, 210, 90))

def L(ui, pt, s, dy=-130, side=None):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 600 < y0 < 1240): return
    w = font(20).getlength(s) + 30
    right = (x0 < 540) if side is None else side == "r"
    x1 = min(x0 + 200, 925 - w) if right else max(w + 50, x0 - 200)
    y1 = max(620, min(1230, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, data, ui):
    if 2.0 <= t < 5.0: L(ui, data["l1"], "LAMBDA SENSOR 1", 110, "l")
    elif 5.9 <= t < 7.8:
        L(ui, data["face"], "CERAMIC HONEYCOMB", 230, "r")
    elif 8.6 <= t < 10.6: L(ui, data["wall"], "Pt Pd Rh COATING", 160, "r")
    elif 13.4 <= t < 14.6: L(ui, data["l2"], "LAMBDA SENSOR 2", -120, "r")

def legend(ui, y=1335):
    items = [("CO", COL_IN[0]), ("HC", COL_IN[1]), ("NOx", COL_IN[2]), (">", None), ("CO2", COL_OUT[0]), ("H2O", H2O), ("N2", COL_OUT[2])]
    x = 64; d = ui.d
    total = sum((font(18).getlength(s) + (40 if c else 24)) for s, c in items)
    d.rectangle([48, y - 16, 48 + total + 22, y + 34], fill=(6, 6, 14), outline=P["acc"], width=3)
    for s, c in items:
        if c is None:
            ui.text((x, y), s, 18, P["acc2"], shadow=False); x += font(18).getlength(s) + 24; continue
        d.rectangle([x, y, x + 16, y + 16], fill=c, outline=(0, 0, 0), width=2)
        ui.text((x + 24, y), s, 18, P["txt"], shadow=False); x += font(18).getlength(s) + 40

def engine_frame(f):
    t = f / FPS
    lo = bg_test_track(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if f in DATA: gas(g, t, DATA[f])
    gauge_lo(g, 205, 404, 24, rpm(t) / 7000, P)
    return lo, g

def car_frame(f):
    t = f / FPS
    lo = bg_rainy_city(t, P, 60, hz=300).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 352 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(58, 40, 44), stripe=P["acc"])
    rr = random.Random(f)                                       # clean exhaust leaving the tailpipe
    for i in range(10):
        x = 10 - rr.uniform(0, 30); y = by - 6 + rr.uniform(-3, 3)
        d.point((int(x), int(y)), fill=(150, 150, 165))
    xr = Image.open(f"{XRAY}/f0000.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 186, by - 44, 40, tint=(1.0, 0.45, 0.25), frame=(255, 110, 60))
    d.line([(206, by - 44), (214, by - 30)], fill=(255, 110, 60))
    gauge_lo(lo, 205, 404, 24, 2500 / 7000, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        sw = Image.new("RGB", (W, H), (0, 0, 0)); sd = ImageDraw.Draw(sw)
        for i, c in enumerate(COL_IN + COL_OUT + [H2O] + SITE_COL + [(255, 255, 255), (255, 210, 90)]):
            sd.rectangle([i * 12, 0, i * 12 + 11, 60], fill=c)
        ims = [engine_frame(f)[0].convert("RGB") for f in (0, 90, 160, 220, 280, 330, 375, 430)] + [car_frame(470)[0].convert("RGB"), sw]
        PAL = build_palette(ims, 46)
    return PAL

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    g = None
    if f_src < NE: (lo, g), xr = engine_frame(f_src), None
    else: lo, xr = car_frame(f_src)
    lo = quantise(lo, get_pal()).convert("RGBA")
    if g is not None: lo.alpha_composite(g)
    lo = lo.convert("RGB")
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
        ui.card(HOOK[0], HOOK[1], y=330, px=46)
        ui.counter("800 RPM", 930, 262, 22, anchor="ra")
    elif tt < 18.6:
        s = seg_at(tt)
        ui.counter(s[2], 60, 262, 22)
        ui.counter(f"{int(round(rpm(tt) / 10) * 10)} RPM", 930, 262, 22, anchor="ra")
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=400, px=46, scale=pop_scale(tt, a), sub_px=22)
                if chip is not None: ui.chips(CHIPS, chip, y=1262)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 610), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if f in DATA: labels(tt, DATA[f], ui)
        legend(ui)
    else:                                                           # car scene
        ui.counter("REAL SPEED", 60, 262, 22); ui.counter("2500 RPM", 930, 262, 22, anchor="ra")
        if tt < 19.8: ui.card(["MOUNTED NEAR", "THE ENGINE"], "SO IT GETS HOT FAST", y=380, px=40, scale=pop_scale(tt, 18.6))
        else: ui.card(["COLD CAT =", "DIRTY START"], "IT ONLY WORKS WHEN HOT", y=380, px=40, scale=pop_scale(tt, 19.8))
        if xr and tt > 18.9: ui.label((xr[0] * S - 60, xr[1] * S), (380, 900), "X-RAY: CATALYST", 20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
