"""Compose the PACAR PIXEL Short: spring vs shock absorber (2026-12-09, SUSPENSION, ice-blue palette, test track).
python3 compose_springshock.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 540 frames = 22.5 s): 0-1.5 hook | 1.5-5.5 1/160 BUMP, SQUEEZE | 5.5-7.5 1/80 OIL | 7.5-9.5 1/40 HEAT |
9.5-11.5 1/10 REBOUND (pull out) | 11.5-13.5 1/4 SAME BUMP (3/4 view) | 13.5-16.5 REAL SPEED (push-in on the no-shock corner)
| 16.5-20.5 car on a dusk road (x-ray) | 20.5-22.5 opening frame (loop)
"""
import sys, os, json, glob, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel_compose import *
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["suspension"]
FPS, NF, NE, CAR0, LOOP0 = 24, 540, 396, 396, 492
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None), (1.5, 5.5, "SLOW-MO 1/160"), (5.5, 7.5, "SLOW-MO 1/80"), (7.5, 9.5, "SLOW-MO 1/40"),
       (9.5, 11.5, "SLOW-MO 1/10"), (11.5, 13.5, "SLOW-MO 1/4"), (13.5, 16.5, "REAL SPEED")]
STEPS = {5.5: "x2", 7.5: "x2", 9.5: "x4", 11.5: "x2.5", 13.5: "REAL!"}
CARDS = [(1.5, 3.5, ["1 BUMP!"], "THE WHEEL GETS KICKED UP", 0),
         (3.5, 5.5, ["2 SPRING SQUEEZES"], "IT HOLDS THE CAR + TAKES THE HIT", 1),
         (5.5, 7.5, ["3 OIL SQUEEZES"], "THE SHOCK FORCES OIL THROUGH TINY HOLES", 2),
         (7.5, 9.5, ["4 MOTION -> HEAT"], "THE SHOCK BURNS OFF THE ENERGY", 3),
         (9.5, 11.5, ["5 REBOUND"], "SPRING PUSHES BACK, SHOCK BRAKES IT", 4),
         (11.5, 13.5, ["SAME BUMP"], "LEFT: NO SHOCK   RIGHT: WITH SHOCK", None),
         (13.5, 15.2, ["REAL SPEED"], "WITH SHOCK: CALM IN ABOUT 1 SECOND", None),
         (15.2, 16.5, ["NO SHOCK?"], "BOING... BOING... BOING...", None)]
CHIPS = ["BUMP", "SQUEEZE", "OIL", "HEAT", "REBOUND"]
HOOK = (["SPRING OR SHOCK:", "WHO DOES WHAT?"], "A 1.5 T CAR: ~350 KG ON EACH SPRING")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, MOTION + HEAT EXAGGERATED."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

OIL = [(255, 196, 70), (235, 150, 40), (255, 226, 130)]
HEAT = [(255, 120, 40), (255, 70, 40), (255, 190, 90)]
DUST = [(200, 200, 210), (150, 150, 160), (255, 255, 255)]
RND = random.Random(5); OILPTS = [(RND.random(), RND.uniform(-0.85, 0.85)) for _ in range(70)]

def particles(d, t, f, D):
    B = D["B"]; lo, hi = B["tube_lo"], B["tube_hi"]; L = math.dist(lo[:2], hi[:2])
    if L > 25:
        ax = ((hi[0] - lo[0]) / L, (hi[1] - lo[1]) / L); half = abs(B["tube_r"][0] - B["tube_l"][0]) / 2
        nx = (-ax[1], ax[0]); pis = B["pis"]
        pu = ((pis[0] - lo[0]) * ax[0] + (pis[1] - lo[1]) * ax[1]) / L       # piston position along the tube (0..1)
        pts = []
        for u, w in OILPTS:
            if abs(u - pu) * L < 3: continue
            pts.append((lo[0] + ax[0] * u * L + nx[0] * w * half, lo[1] + ax[1] * u * L + nx[1] * w * half))
        dots(d, pts, OIL, 2 if L > 90 else 1)
        v = B["vrel"]                                                     # >0 compression: oil goes UP through the piston
        if abs(v) > 0.05:
            n = int(6 + 14 * min(1, abs(v) / 2.0)); ln = min(0.35, 0.08 + 0.12 * abs(v)) * L
            sgn = -1 if v > 0 else 1                                       # screen y up = negative
            for k, h in enumerate((B["hole0"], B["hole1"])):
                path = [(h[0], h[1] - sgn * 6), (h[0] + (k * 2 - 1) * 2, h[1] + sgn * ln)]
                flow(d, path, t, n, 1.6, [(255, 255, 220), (255, 210, 90)], 0.8, seed=k + 9, size=2 if L > 90 else 1)
    if 7.5 <= t < 11.5 and L > 25:                                         # heat shimmer rising off the shock (exaggerated)
        rnd = random.Random(3); k = min(1, (t - 7.5) / 1.0) * (1 if t < 10.5 else max(0, 11.5 - t))
        for i in range(int(22 * k)):
            x = rnd.uniform(B["tube_l"][0] - 8, B["tube_r"][0] + 8); y0 = rnd.uniform(lo[1], hi[1])
            y = y0 - ((t * 30 + i * 7) % 30)
            d.point((int(x + math.sin(t * 6 + i) * 1.5), int(y)), fill=HEAT[i % 3])
    tau = D["tau"]
    if 0 <= tau < 0.03:                                                    # impact dust at both contacts
        for nm in ("A", "B"):
            c = D[nm]["contact"]; rnd = random.Random(f)
            dots(d, [(c[0] + 6 + rnd.uniform(0, 14), c[1] - rnd.uniform(0, 8)) for _ in range(10)], DUST, 1)

def Lb(ui, pt, s, dx=230, dy=-130, side=None):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(560, min(1290, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    A, B = D["A"], D["B"]
    if 1.6 <= t < 2.6: Lb(ui, B["bumpc"], "60 MM BUMP", dy=-260, side="l")
    elif 2.6 <= t < 3.5: Lb(ui, B["tyre"], "WHEEL", dy=-200, side="l")
    elif 3.6 <= t < 5.5: Lb(ui, B["spring"], "COIL SPRING", 200, -60, "r")
    elif 5.6 <= t < 7.5: Lb(ui, B["pis"], "PISTON + VALVES", 200, 120, "r")
    elif 7.6 <= t < 9.5: Lb(ui, B["shock"], "SHOCK ABSORBER", 200, 180, "l")
    elif 11.6 <= t < 15.2:
        ui.label((A["top"][0] * S, A["top"][1] * S), (A["top"][0] * S + 20, 700), "SPRING ONLY", 18)
        ui.label((B["top"][0] * S, B["top"][1] * S), (B["top"][0] * S - 20, 700), "SPRING+SHOCK", 18)
    if 13.5 <= t < 15.2 and hop_near(D["tau"]):                  # steady label while the no-shock wheel keeps hopping
        Lb(ui, A["gap"], "WHEEL HOPS OFF THE ROAD", 200, 150, "r")

import qcar_sim as Q, numpy as np
SIMA = Q.sim(60, 60, t0=-0.05, t1=4.2)          # note: in the json "tyre" is the projected wheel point, so recompute the force
def tyre_force_A(tau): return float(np.interp(tau, SIMA[:, 0], SIMA[:, 5]))
def hop_near(tau, w=0.12):     # visible gap (> 30 mm real) between tyre and road within +-w s
    m = (SIMA[:, 0] > tau - w) & (SIMA[:, 0] < tau + w)
    return bool(((SIMA[m, 2] - SIMA[m, 3]) > 0.03).any())

def comp_gauge(D): return max(0, min(1, 0.5 + (D["B"]["zu"] - D["B"]["zs"]) / 0.14))

def engine_frame(f):
    t = f / FPS
    lo = bg_test_track(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if f in DATA: particles(d, t, f, DATA[f])
    gauge_lo(lo, 205, 404, 24, comp_gauge(DATA[f]) if f in DATA else 0.5, P)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 60).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 340 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(52, 66, 86), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 184, by - 8, 60, tint=(0.55, 0.85, 1.0), frame=(150, 220, 255))
    gauge_lo(lo, 205, 404, 24, 0.5, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 80, 150, 200, 260, 300, 340, 380)] + [car_frame(440)[0].convert("RGB")]
        PAL = build_palette(ims, 46)
    return PAL

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    if f_src < NE: lo = engine_frame(f_src); xr = None
    else: lo, xr = car_frame(f_src)
    lo = quantise(lo, get_pal())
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
        ui.card(HOOK[0], HOOK[1], y=330, px=48)
        ui.counter("T+0.000 S", 930, 262, 22, anchor="ra")
    elif tt < 16.5:
        D = DATA.get(f)
        s = seg_at(tt); ui.counter(s[2], 60, 262, 22)
        if D: ui.counter(f"T+{max(0, D['tau']):.3f} S", 930, 262, 22, anchor="ra")
        ui.counter("30 KM/H", 930, 330, 18, anchor="ra")
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=380, px=44, scale=pop_scale(tt, a), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1340)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 640), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if D: labels(tt, D, ui)
    else:                                                           # car scene
        ui.counter("REAL SPEED", 60, 262, 22); ui.counter("30 KM/H", 930, 262, 22, anchor="ra")
        if tt < 18.6: ui.card(["SPRING: HOLDS IT UP", "SHOCK: STOPS BOUNCE"], "MOST CARS HAVE 4 OF EACH", y=380, px=38, scale=pop_scale(tt, 16.5))
        if xr and tt > 17.0: Lb(ui, xr, "X-RAY: COILOVER", 200, -40, "l")
        if tt > 18.6:
            ui.card(["WORN SHOCKS?"], "TYRES CAN LOSE GRIP ON BUMPS", y=380, px=44, scale=pop_scale(tt, 18.6), sub_px=22)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
