"""Compose the PACAR PIXEL Short: the lambda (oxygen) sensor (2026-12-24, EXHAUST & FUEL, ember palette).
python3 compose_lambda.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 545 frames = 22.7 s), story in lambda_story.py:
  0-1.5 hook | 1.5-5.0 1/160 HOT CERAMIC (close cutaway) | 5.0-7.8 1/80 AIR vs EXHAUST (whole sensor in the pipe)
  7.8-10.6 1/40 LEAN = 0.1 V (close on the zirconia wall) | 10.6-12.8 1/20 RICH = 0.9 V | 12.8-14.6 1/10 ECU FIXES FUEL (3/4)
  14.6-16.0 1/4 target lambda 1 (side view) | 16.0-17.0 REAL SPEED | 17.0-18.65 FLOOR IT push-in | 18.65-21.0 car on the dusk road
  21.0-22.7 opening frame (loop)
Particles (all 3D, projected with the camera stored per frame): main exhaust flow in the pipe (streaks, 20 m/s real x rate),
gas inside the protection tube (slow jiggle; its make-up follows rich/lean with a small exchange delay), reference air inside
the thimble (21 % O2), O2- ions hopping across the zirconia wall from the air side to the exhaust side (more when the outside
has no oxygen, i.e. a bigger difference = higher voltage; simplified picture), + / - charge marks on the two electrodes.
"""
import sys, os, json, glob, math, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
from pixel_compose import _disc_dither
from PIL import Image, ImageDraw
from lambda_story import *
from lambda_scene import RPIPE, TPIPE, RT_O, RT_I, Z_TIP, R_SH, T_SH, Z_SH0, Z_SH1, R_HEAT, Z_HEAT0

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["exhaust"]
NE = CAR0
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

O2C, FUELC, IONC, GASC, AIRC = (80, 170, 255), (255, 150, 30), (70, 250, 255), (150, 112, 112), (215, 215, 228)
CARDS = [(1.5, 5.0, ["1 HOT CERAMIC"], "A HEATER KEEPS IT ABOVE ~350 C", 0),
         (5.0, 7.8, ["2 AIR vs EXHAUST"], "FRESH AIR INSIDE, EXHAUST OUTSIDE", 1),
         (7.8, 10.6, ["3 LEAN = 0.1 V"], "SPARE OXYGEN OUTSIDE: FEW IONS", 2),
         (10.6, 12.8, ["4 RICH = 0.9 V"], "NO OXYGEN OUTSIDE: IONS RUSH OUT", 3),
         (12.8, 14.6, ["5 ECU FIXES FUEL"], "RICH? LESS FUEL. LEAN? MORE FUEL.", 4),
         (14.6, 16.0, ["TARGET: LAMBDA 1"], "14.7 KG AIR PER 1 KG PETROL", None),
         (16.0, 17.0, ["REAL SPEED"], "FLIPS LEAN / RICH AGAIN AND AGAIN", None),
         (17.0, 18.65, ["FLOOR IT!"], "FULL POWER: ECU RUNS RICH ON PURPOSE", None)]
STEPS = {5.0: "x2", 7.8: "x2", 10.6: "x2", 12.8: "x2", 14.6: "x2.5", 16.0: "REAL!"}
CHIPS = ["HEAT", "AIR", "LEAN", "RICH", "ECU"]
HOOK = (["HOW DOES A", "LAMBDA SENSOR", "WORK?"], "0.1 V = LEAN. 0.9 V = RICH.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED, NOT TO SCALE, SLOW MOTION."
def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

def project(cam, X):
    Mi = np.array(cam["Mi"]); th = cam["th"]
    Xh = np.concatenate([X, np.ones((len(X), 1))], -1) @ Mi.T
    zc = -Xh[:, 2]; zc = np.where(zc < 1e-3, 1e-3, zc)
    return np.stack([W / 2 + (Xh[:, 0] / zc) / th * H / 2, H / 2 - (Xh[:, 1] / zc) / th * H / 2, zc], -1)

rng = np.random.default_rng(24)
V_REAL = 2000.0                                   # exhaust speed 20 m/s in units/s (1 u = 10 mm)
# A) main flow
NA = 700; RI = RPIPE - TPIPE - 0.05
AX0 = rng.uniform(-3.6, 3.6, NA); AY = rng.uniform(0.05, 2.0, NA)
AZ = rng.uniform(-1, 1, NA) * np.sqrt(np.maximum(RI ** 2 - AY ** 2, 0.01)); AU = rng.random(NA)
# B) gas in the protection tube (cut plane, both sides + under the tip)
NB = 90
side = rng.choice([-1, 1], NB); BR = rng.uniform(RT_O + 0.05, R_SH - T_SH - 0.04, NB); BZ = rng.uniform(Z_SH0 + 0.06, Z_SH1 - 0.1, NB)
under = rng.random(NB) < 0.22
BX = np.where(under, rng.uniform(-0.5, 0.5, NB), side * BR); BZ = np.where(under, rng.uniform(Z_SH0 + 0.05, Z_TIP - 0.05, NB), BZ)
BY = rng.uniform(0.01, 0.06, NB); BU = rng.random(NB); BD = rng.uniform(0, 0.012, NB); BPH = rng.uniform(0, 6.28, (NB, 2))
# C) reference air inside the thimble
NC = 46
CX = rng.choice([-1, 1], NC) * rng.uniform(R_HEAT + 0.04, RT_I - 0.05, NC); CZ = rng.uniform(Z_HEAT0 + 0.1, 3.3, NC)
CY = rng.uniform(0.01, 0.05, NC); CU = rng.random(NC); CPH = rng.uniform(0, 6.28, (NC, 2))
# D) ions through the wall (cut faces at x = +-r, cylindrical part)
NI = 70; IS = rng.choice([-1, 1], NI); IZ = rng.uniform(1.62, 2.5, NI); IOFF = rng.random(NI); IHASH = rng.random((NI, 4000))
HOP = 0.02                                        # visual hop time in REAL seconds (simplified, not a physical ion speed)

def comp_rich(tr): return rich_at(max(tr, 0.0))
def flux(t):
    v = volts(t); return 0.12 + 0.88 * max(0.0, (v - 0.1) / 0.78)

def particles(g, t, cam):
    d = ImageDraw.Draw(g); r = rate(t); tr = tau(t)
    # A) main flow
    vv = V_REAL * r
    xa = (AX0 + 3.6 + vv * t) % 7.2 - 3.6 if r > 0 else AX0
    if r > 0 and t >= 1.5:
        xa = (AX0 + 3.6 + V_REAL * tr) % 7.2 - 3.6          # positions follow REAL time travelled
    xp = (AX0 + 3.6 + V_REAL * tau(t - 0.5 / FPS)) % 7.2 - 3.6
    X = np.stack([xa, AY, AZ], -1); Xp = np.stack([xp, AY, AZ], -1)
    Pa, Pp = project(cam, X), project(cam, Xp)
    hide = (np.abs(xa) < R_SH + 0.05) & (AZ > Z_SH0 - 0.1)
    for i in np.argsort(-Pa[:, 2]):
        if hide[i]: continue
        x, y, zc = Pa[i]
        if not (-20 < x < W + 20 and -20 < y < H + 20): continue
        rich = comp_rich(tr - xa[i] / V_REAL)
        u = AU[i]
        col = (O2C if u < 0.25 else GASC) if not rich else (FUELC if u < 0.22 else GASC)
        sz = int(np.clip(round(0.04 * (H / 2) / cam["th"] / zc), 1, 4))
        qx, qy = Pp[i][0], Pp[i][1]
        if xp[i] <= xa[i] and x - qx > 2.5:
            ln = min(x - qx, 14); d.line([(x - ln, y), (x, y)], fill=lerp(col, (0, 0, 0), 0.4), width=max(1, sz - 1))
        d.rectangle([int(x - sz / 2), int(y - sz / 2), int(x - sz / 2) + sz - 1, int(y - sz / 2) + sz - 1], fill=col)
    # B) gas inside the tube + C) reference air: jiggle in real time
    k = tr * 60.0
    jb = np.stack([0.025 * np.sin(BPH[:, 0] + k * 1.3), 0.04 * np.sin(BPH[:, 1] + k)], -1)
    XB = np.stack([BX + jb[:, 0], BY, BZ + jb[:, 1]], -1); PB = project(cam, XB)
    jc = np.stack([0.02 * np.sin(CPH[:, 0] + k * 1.1), 0.05 * np.sin(CPH[:, 1] + k * 0.8)], -1)
    XC = np.stack([CX + jc[:, 0], CY, CZ + jc[:, 1]], -1); PC = project(cam, XC)
    def dot(x, y, zc, col, base=0.028):
        sz = int(np.clip(round(base * (H / 2) / cam["th"] / zc), 2, 6))
        x0, y0 = int(round(x - sz / 2)), int(round(y - sz / 2))
        d.rectangle([x0 - 1, y0 - 1, x0 + sz, y0 + sz], fill=(0, 0, 0)); d.rectangle([x0, y0, x0 + sz - 1, y0 + sz - 1], fill=col)
    for i in range(NB):
        rich = comp_rich(tr - BD[i])
        col = (O2C if BU[i] < 0.30 else GASC) if not rich else (FUELC if BU[i] < 0.28 else GASC)
        dot(*PB[i], col)
    for i in range(NC):
        dot(*PC[i], O2C if CU[i] < 0.21 else AIRC)
    # D) ions
    if t >= 1.5:
        fl = flux(t); ph = tr / HOP + IOFF
        for i in range(NI):
            cyc = int(math.floor(ph[i])); fr = ph[i] - cyc
            if IHASH[i, cyc % 4000] > fl: continue
            rr = RT_I - 0.02 + (RT_O - RT_I + 0.045) * fr
            p = project(cam, np.array([[IS[i] * rr, 0.0, IZ[i]]]))[0]
            dot(p[0], p[1], p[2], IONC, 0.022)
            if fr > 0.85 and comp_rich(tr) and i % 3 == 0 and r <= 0.05:
                sparkle(d, p[0] + IS[i] * 4, p[1], 3, (255, 255, 255), FUELC)
    # E) charge marks on the electrodes (close views): + inside (air side), - outside (exhaust side)
    if cam["th"] / 1.0 and (t < 5.0 or 7.8 <= t < 12.9 or t >= 17.6):
        n = int(round(volts(t) / 0.88 * 6))
        for s in (-1, 1):
            for j in range(n):
                z = 2.45 - j * 0.14
                a = project(cam, np.array([[s * (RT_I - 0.05), 0.0, z], [s * (RT_O + 0.06), 0.0, z]]))
                (x1, y1, _), (x2, y2, _) = a
                for (xx, yy, plus) in ((x1, y1, True), (x2, y2, False)):
                    xx, yy = int(xx), int(yy)
                    c = (255, 230, 90) if plus else (120, 200, 255)
                    d.rectangle([xx - 3, yy - 1, xx + 3, yy + 1], fill=(0, 0, 0)); d.line([(xx - 2, yy), (xx + 2, yy)], fill=c)
                    if plus:
                        d.rectangle([xx - 1, yy - 3, xx + 1, yy + 3], fill=(0, 0, 0)); d.line([(xx - 2, yy), (xx + 2, yy)], fill=c)
                        d.line([(xx, yy - 2), (xx, yy + 2)], fill=c)

LBL = {  # (t0, t1, 3D point, text, dy, side)
    "main": [(1.8, 3.3, (0.0, 0.0, 2.3), "HEATER", -120, "l"), (1.8, 3.3, (0.36, 0.0, 1.65), "ZIRCONIA", 120, "r"),
             (3.3, 5.0, (RT_O + 0.01, 0.0, 2.25), "PLATINUM LAYERS", -110, "r"), (3.3, 5.0, (-0.62, 0.0, 1.55), "SLOTS LET GAS IN", 130, "l"),
             (5.9, 7.8, (0.0, 0.0, 3.0), "OUTSIDE AIR IN HERE", -10, "r"), (5.9, 7.8, (-2.4, 1.2, -0.6), "EXHAUST PIPE", 80, "l"),
             (8.5, 10.6, (0.2, 0.0, 2.3), "AIR SIDE", -120, "l"), (8.5, 10.6, (0.52, 0.0, 2.25), "EXHAUST SIDE", -170, "r"),
             (13.5, 14.6, (0.0, 0.0, 7.5), "SIGNAL WIRE TO ECU", 60, "r")],
}
def labels(t, cam, ui):
    for t0, t1, p, s, dy, side in LBL["main"]:
        if not (t0 <= t < t1): continue
        q = project(cam, np.array([p]))[0]
        x0, y0 = q[0] * S, q[1] * S
        if not (40 < x0 < 930 and 560 < y0 < 1240): continue
        w = font(20).getlength(s) + 30
        right = side == "r"
        x1 = min(x0 + 200, 925 - w) if right else max(w + 50, x0 - 200)
        y1 = max(600, min(1230, y0 + dy))
        ui.label((x0, y0), (x1, y1), s, 20)

def legend(ui, y=1352):
    items = [("O2", O2C), ("CO+HC", FUELC), ("O IONS", IONC), ("OTHER", GASC)]
    x = 64; d = ui.d
    total = sum(font(18).getlength(s) + 44 for s, c in items)
    d.rectangle([48, y - 16, 48 + total + 18, y + 34], fill=(6, 6, 14), outline=P["acc"], width=3)
    for s, c in items:
        d.rectangle([x, y, x + 16, y + 16], fill=c, outline=(0, 0, 0), width=2)
        ui.text((x + 24, y), s, 18, P["txt"], shadow=False); x += font(18).getlength(s) + 44

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if f in DATA: particles(g, t, DATA[f]["cam"])
    gauge_lo(g, 205, 404, 24, volts(t) / 1.0, P)
    return lo, g

def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 60, hz=262).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 340 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(58, 40, 44), stripe=P["acc"])
    rr = random.Random(f)
    for i in range(10):
        d.point((int(10 - rr.uniform(0, 30)), int(by - 6 + rr.uniform(-3, 3))), fill=(150, 150, 165))
    d.line([(232, by + 1), (8, by + 1)], fill=(70, 66, 70), width=2)          # exhaust under the floor
    d.rectangle([140, by - 2, 160, by + 4], fill=(110, 100, 96), outline=(20, 16, 18))   # cat
    d.rectangle([182, by - 4, 185, by], fill=(255, 170, 60))                          # lambda sensor before the cat
    xr = Image.open(f"{XRAY}/f0000.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 24, by - 70, 50, tint=(1.0, 0.45, 0.25), frame=(255, 110, 60))
    d.line([(ctr[0] + 25, by - 70), (183, by - 4)], fill=(255, 110, 60))
    gauge_lo(lo, 205, 404, 24, volts(16.0) / 1.0, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f)[0].convert("RGB") for f in (0, 90, 150, 220, 290, 330, 375, 430)] + [car_frame(470)[0].convert("RGB")]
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
    if LOOP0 <= f < LOOP0 + 4:
        prev = quantise(car_frame(LOOP0 - 1)[0], get_pal())
        k = (f - LOOP0 + 1) / 4; m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(0, H, 8):
            for x in range(0, W, 8):
                if ((x + y) / (W + H)) < k: md.rectangle([x, y, x + 7, y + 7], fill=255)
        lo = Image.composite(lo, prev, m)
    hi = up(lo); ui = UI(hi, P)
    tt = 0.0 if f >= LOOP0 else t
    def right_counters(tv):
        v = volts(tv); rich = v > 0.45
        ui.counter(f"{v:.2f} V", 930, 262, 22, anchor="ra")
        lm = lam(tau(tv))
        ui.counter(f"LAMBDA {lm:.2f}", 930, 330, 16, col=(FUELC if lm < 1 else O2C), anchor="ra")
    if tt < 1.5:
        ui.card(HOOK[0], HOOK[1], y=420, px=46)
        right_counters(0.0)
    elif tt < 18.65:
        s = seg_at(tt)
        ui.counter(s[2], 60, 262, 22)
        right_counters(tt)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=400, px=46, scale=pop_scale(tt, a), sub_px=22)
                if chip is not None: ui.chips(CHIPS, chip, y=1276)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 610), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if tt >= 12.8:                                            # ECU command badge
            cmd = ecu_cmd(tt); col = (255, 90, 60) if cmd == "FULL RICH" else (FUELC if cmd == "LESS FUEL" else O2C)
            ui.counter(f"ECU: {cmd}", 60, 330, 16, col=col)
        if f in DATA: labels(tt, DATA[f]["cam"], ui)
        legend(ui)
    else:
        ui.counter("REAL SPEED", 60, 262, 22); ui.counter("0.85 V", 930, 262, 22, anchor="ra")
        if tt < 19.8: ui.card(["SITS BEFORE", "THE CAT"], "A 2ND SENSOR AFTER IT CHECKS THE CAT", y=400, px=40, scale=pop_scale(tt, 18.65))
        else: ui.card(["WORN SENSOR", "CAN = MORE FUEL"], "+ A CHECK ENGINE LIGHT", y=400, px=40, scale=pop_scale(tt, 19.8))
        if xr and tt > 18.9: ui.label((xr[0] * S + 60, xr[1] * S - 120), (420, 760), "X-RAY: LAMBDA SENSOR", 20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
