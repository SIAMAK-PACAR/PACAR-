"""Compose the PACAR PIXEL Short: piston, rings and connecting rod (2026-12-15, ENGINE PARTS, copper/teal palette).
python3 compose_piston.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 504 frames = 21 s):
  0-1.5 hook | 1.5-3.5 1/160 BANG, SEAL (ring close-up) | 3.5-5.5 1/80 SCRAPE (oil ring, drain holes) | 5.5-7.5 1/40 THE ROD
  7.5-9.5 1/10 STOP & GO | 9.5-11 1/4 3 RINGS (3/4 view) | 11-12.5 REAL SPEED 3000 rpm | 12.5-14.5 FLOOR IT to 6000 rpm (push-in)
  14.5-19 car on the dusk road (x-ray) | 19-21 opening frame (loop)
Real numbers (bore 82.5, stroke 92.8, rod 144): peak piston speed 30.6 m/s (110 km/h) at 6000 rpm, 15.3 m/s at 3000 rpm;
the piston stops at TDC and BDC = 2 stops per crank turn (6000 rpm = 200 a second).
"""
import sys, os, json, glob, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_compose import *
from pixel_compose import _disc_dither
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["parts"]
FPS, NF, NE, CAR0, LOOP0 = 24, 504, 348, 348, 456
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})
PEAK6000 = 30.64

SEG = [(0.0, 1.5, None, 0), (1.5, 3.5, "SLOW-MO 1/160", 112.5), (3.5, 5.5, "SLOW-MO 1/80", 225), (5.5, 7.5, "SLOW-MO 1/40", 450),
       (7.5, 9.5, "SLOW-MO 1/10", 1800), (9.5, 11.0, "SLOW-MO 1/4", 4500), (11.0, 12.5, "REAL SPEED", 18000), (12.5, 14.5, "REAL SPEED", None)]
STEPS = {3.5: "x2", 5.5: "x2", 7.5: "x4", 9.5: "x2.5", 11.0: "REAL!"}
CARDS = [(1.5, 2.2, ["1 BANG!"], "FIRE SHOVES THE PISTON DOWN", 0),
         (2.2, 3.5, ["2 SEAL"], "GAS PRESSES THE RING TO THE WALL", 1),
         (3.5, 5.5, ["3 SCRAPE"], "THE OIL RING WIPES THE WALL", 2),
         (5.5, 7.5, ["4 THE ROD"], "UP-DOWN BECOMES ROTATION", 3),
         (7.5, 9.5, ["STOP & GO"], "0 M/S AT THE TOP AND BOTTOM", None),
         (9.5, 11.0, ["~2,500 G!"], "TOP TURNAROUND AT 6000 RPM", None),
         (11.0, 12.5, ["REAL SPEED"], "3000 RPM: 100 STOPS A SECOND", None),
         (12.5, 14.5, ["FLOOR IT!"], "6000 RPM: 0-110 KM/H-0, 200x/S", None)]
CHIPS = ["BANG", "SEAL", "SCRAPE", "ROD"]
HOOK = (["HOW DOES A", "PISTON WORK?"], "6000 RPM: IT STOPS 200x A SECOND")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, RINGS SHOWN THICKER, SLOW MOTION."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]
def crank_rate(t):
    s = seg_at(t)
    if s[3] is None: return 18000 + 18000 * min(1, (t - 12.5) / 2.0)
    return s[3]
def crank_rpm(t): return crank_rate(t) / 6.0
WIDE = lambda t: t >= 5.8

AIR = [(200, 240, 255), (150, 220, 235), (255, 255, 255)]
MIX = [(200, 240, 255), (150, 220, 235), (255, 240, 140)]
FIRE = [(255, 255, 220), (255, 220, 80), (255, 150, 30), (255, 90, 20)]
EXH = [(150, 140, 150), (110, 100, 110), (180, 120, 90)]
OIL = [(255, 196, 60), (230, 150, 40), (255, 232, 130)]

def chamber_pts(d_, n, rnd):
    cl, cr, rl, rr = d_["crown_l"], d_["crown_r"], d_["roof_l"], d_["roof_r"]
    out = []
    for _ in range(n):
        u, v = rnd.random(), rnd.uniform(0.08, 0.92)
        a = (cl[0] + (cr[0] - cl[0]) * u, cl[1] + (cr[1] - cl[1]) * u)
        b = (rl[0] + (rr[0] - rl[0]) * u, rl[1] + (rr[1] - rl[1]) * u)
        out.append((a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v))
    return out

def arrow(d, x0, y0, x1, y1, col, w=2):
    d.line([(x0, y0), (x1, y1)], fill=(0, 0, 0), width=w + 2); d.line([(x0, y0), (x1, y1)], fill=col, width=w)
    ang = math.atan2(y1 - y0, x1 - x0)
    for s in (2.5, -2.5):
        d.line([(x1, y1), (x1 - 5 * math.cos(ang + s * 0.25), y1 - 5 * math.sin(ang + s * 0.25))], fill=col, width=w)

def wall_line(d, a, b, n, rnd, cols, j=0.6):
    pts = []
    for _ in range(n):
        u = rnd.random(); pts.append((a[0] + (b[0] - a[0]) * u + rnd.uniform(-j, j), a[1] + (b[1] - a[1]) * u + rnd.uniform(-j, j)))
    dots(d, pts, cols, 1)

def particles(d, t, f, D):
    rnd = random.Random(f * 7 + 1); p = D["p"]
    descending = (p % 360) < 180
    # chamber contents
    if t < 1.5:
        dots(d, chamber_pts(D, 70, rnd), MIX, 2)
    elif p < 180:
        k = p / 180; dots(d, chamber_pts(D, int(260 * (1 - 0.55 * k)), rnd), FIRE if k < 0.5 else FIRE[1:], 2)
        if p < 22: sparkle(d, D["plug"][0], D["plug"][1] + 2, 6, (255, 255, 255), (255, 230, 120))
        if t < 3.5 and p < 170:   # hot gas reaches the crevice above the top ring and is stopped there
            for sd in ("l", "r"):
                a, b = D[f"land_{sd}"], D[f"r1_{sd}"]
                wall_line(d, (a[0], a[1] - 4), (b[0], b[1] - 2), 10, rnd, FIRE[1:3], 0.8)
    elif p < 360:
        dots(d, chamber_pts(D, int(70 * (1 - (p - 180) / 200)), rnd), EXH, 2)
    elif p < 540:
        dots(d, chamber_pts(D, int(8 + 55 * (p - 360) / 180), rnd), MIX, 2)
    else:
        dots(d, chamber_pts(D, 66, rnd), MIX, 2)
    # pressure arrows on the crown during the bang
    if 1.5 <= t < 3.5 and p < 140:
        for key in ("crown_e_l", "crown_c", "crown_e_r"):
            x, y = D[key][:2]; ln = 18 if t < 2.2 else 10
            arrow(d, x, y - ln - 4, x, y - 2, P["acc"])
    # oil: thick film on the wall below the oil ring, thin above; bead + drain flow while the piston goes down
    if 2.2 <= t < 9.5:
        for sd in ("l", "r"):
            wl, wb, wt = D[f"wall_oil_{sd}"], D[f"wall_bot_{sd}"], D[f"wall_top_{sd}"]
            n = int(max(0, wb[1] - wl[1]) / (2.0 if t < 5.8 else 3.5))
            wall_line(d, wl, wb, n, rnd, OIL, 0.5)
            if wt[1] < D[f"r1_{sd}"][1] - 3: wall_line(d, wt, D[f"r1_{sd}"], int(max(0, D[f"r1_{sd}"][1] - wt[1]) / 14), rnd, OIL[1:], 0.4)
            if descending and D["v"] > 0.005:
                x, y = D[f"ro_{sd}"][:2]
                dots(d, [(x + rnd.uniform(-2, 2), y + 4 + rnd.uniform(0, 4)) for _ in range(10)], OIL, 2 if t < 5.8 else 1)
                path = [D[f"ro_{sd}"][:2], D[f"hole_{sd}"][:2], D[f"under_{sd}"][:2], D[f"sump_{sd}"][:2]]
                flow(d, path, t, 16 if t < 5.8 else 9, 0.8, OIL, 1.0, seed=f + (3 if sd == "l" else 5), size=2 if t < 5.8 else 1)
    if 5.5 <= t < 9.5:   # splash off the crank
        x, y = D["crankpin"][:2]
        dots(d, [(x + rnd.uniform(-12, 12), y + rnd.uniform(-10, 14)) for _ in range(6)], OIL, 1)

def L(ui, pt, s, dy=-130, side=None, ymax=1000):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else (side == "r")
    x1 = min(x0 + 230, 925 - w) if right else max(w + 50, x0 - 230)
    y1 = max(560, min(ymax, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.2: L(ui, D["crown_c"], "PISTON CROWN", 220)
    elif 2.4 <= t < 2.95: L(ui, D["r1_l"], "TOP RING", -170)
    elif 2.95 <= t < 3.5: L(ui, D["r2_l"], "2ND RING", 190)
    elif 3.6 <= t < 4.55: L(ui, D["ro_l"], "OIL RING", 160)
    elif 4.55 <= t < 5.5: L(ui, D["hole_r"], "DRAIN HOLE", 170)
    elif 5.9 <= t < 6.5: L(ui, D["pin"], "WRIST PIN", 60, ymax=1290)
    elif 6.5 <= t < 7.0: L(ui, D["rodmid"], "CON ROD", 0, ymax=1290)
    elif 7.0 <= t < 7.5: L(ui, D["cw"], "COUNTERWEIGHT", -60, ymax=1290)
    elif 7.5 <= t < 9.5 and D["v"] < 0.15:
        top = D["crown_c"]; ui.text((top[0] * S + 120, top[1] * S - 30), "STOP!", 30, (255, 80, 60))

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if f in DATA: particles(d, t, f, DATA[f])
    gauge_lo(lo, 205, 404, 24, crank_rpm(t) / 7000 if f > 0 else 0, P)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 60, hz=250).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 352 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(40, 62, 64), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 200, by - 10, 34)
    gauge_lo(lo, 205, 404, 24, 3000 / 7000, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 40, 70, 110, 160, 200, 250, 300)] + [car_frame(400)[0].convert("RGB")]
        sw = Image.new("RGB", (W, H)); sd = ImageDraw.Draw(sw)          # reserve slots for small bright particles
        for i, c in enumerate(FIRE + OIL + AIR + MIX + [P["acc"], P["acc2"], (255, 80, 60)]):
            sd.rectangle([0, i * 24, W, i * 24 + 23], fill=c)
        PAL = build_palette(ims + [sw], 48)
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
        ui.card(HOOK[0], HOOK[1], y=1010, px=48)
        ui.counter("PISTON 0.0 M/S", 930, 262, 22, anchor="ra")
    elif tt < 14.5:
        s = seg_at(tt)
        ui.counter(s[2], 60, 262, 22)
        r = crank_rpm(tt)
        if tt < 9.5 and f in DATA: ui.counter(f"PISTON {DATA[f]['v']:.1f} M/S", 930, 262, 22, anchor="ra")
        else: ui.counter(f"PEAK {PEAK6000 * r / 6000:.1f} M/S", 930, 262, 22, anchor="ra")
        ui.counter(f"CRANK {int(round(r))} RPM", 930, 330, 18, anchor="ra", box=True)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=400 if WIDE(tt) else 1080, px=40 if WIDE(tt) else 46, scale=pop_scale(tt, a), sub_px=22)
                if chip is not None: ui.chips(CHIPS, chip, y=600 if WIDE(tt) else 1340)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 1330 if WIDE(tt) else 560), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if f in DATA: labels(tt, DATA[f], ui)
    else:                                                           # car scene
        ui.counter("REAL SPEED", 60, 262, 22); ui.counter("CRANK 3000 RPM", 930, 262, 22, anchor="ra")
        ui.card(["PISTON, 3 RINGS", "AND A ROD"], "x4 IN EVERY 4-CYLINDER ENGINE", y=380, px=40, scale=pop_scale(tt, 14.5))
        if xr and tt > 15.0: L(ui, xr, "X-RAY: 1 OF 4", -260, side="l")
        if tt > 16.6:
            ui.card(["WORN RINGS?"], "IT BURNS OIL: BLUE SMOKE", y=680, px=34, scale=pop_scale(tt, 16.6), sub_px=22)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
