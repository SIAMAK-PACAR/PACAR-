"""Compose the PACAR PIXEL Short: double wishbone (2026-12-23, SUSPENSION, ice-blue palette, garage bg).
python3 compose_wishbone.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 528 frames = 22.0 s): 0-1.5 hook | 1.5-4.0 1/160 TWO ARMS + BUMP | 4.0-6.0 1/80 ARCS (ball-joint paths) |
6.0-8.0 1/40 CAMBER (tyre line vs vertical) | 8.0-10.5 1/10 SPRING + SHOCK (pull out) | 10.5-13.0 1/4 STEERING AXIS (3/4) |
13.0-14.8 REAL SPEED replay (push-in) | 14.8-17.5 CORNER: 3 deg roll, tyre line vs road normal |
17.5-20.33 car in the rainy city (x-ray) | 20.33-22.0 opening frame (loop)
Arcs, camber lines and the steering axis are drawn on an RGBA layer AFTER quantise (bright colours survive).
"""
import sys, os, json, glob, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel_compose import *
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["suspension"]
FPS, NF, NE, CAR0, LOOP0 = 24, 528, 420, 420, 488
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None), (1.5, 4.0, "SLOW-MO 1/160"), (4.0, 6.0, "SLOW-MO 1/80"), (6.0, 8.0, "SLOW-MO 1/40"),
       (8.0, 10.5, "SLOW-MO 1/10"), (10.5, 13.0, "SLOW-MO 1/4"), (13.0, 17.5, "REAL SPEED")]
STEPS = {4.0: "x2", 6.0: "x2", 8.0: "x4", 10.5: "x2.5", 13.0: "REAL!"}
CARDS = [(1.5, 2.75, ["1 TWO ARMS"], "SHORT ONE ON TOP, LONG ONE BELOW", 0),
         (2.75, 4.0, ["2 BUMP!"], "THE ROAD SHOVES THE WHEEL UP", 1),
         (4.0, 6.0, ["3 ARMS SWING UP"], "EACH BALL JOINT RIDES ITS OWN ARC", 2),
         (6.0, 8.0, ["4 TOP TUCKS IN"], "THE SHORT ARM PULLS THE TYRE TOP IN", 3),
         (8.0, 10.5, ["5 SPRING + SHOCK"], "THEY CARRY THE LOAD. THE ARMS GUIDE.", 4),
         (10.5, 13.0, ["STEERING AXIS"], "THE LINE THROUGH BOTH BALL JOINTS", None),
         (13.0, 14.8, ["REAL SPEED"], "THE HIT IS OVER IN ABOUT 0.2 S", None),
         (14.8, 17.5, ["6 CORNER"], "BODY ROLLS 3 DEG, TYRE TILTS ONLY 1.5", 5)]
CHIPS = ["ARMS", "BUMP", "ARCS", "CAMBER", "SPRING", "CORNER"]
HOOK = (["HOW DOES A", "DOUBLE WISHBONE", "WORK?"], "2 ARMS. THE TYRE STAYS FLATTER.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, REAL GEOMETRY, SLOW-MO."
CARD_Y = 400
UP_C, LO_C, AX_C = (255, 170, 60), (110, 200, 255), (255, 255, 255)

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

def dashed(d, a, b, col, on=3, off=2, w=1):
    L = math.dist(a, b); n = max(1, int(L))
    for i in range(n):
        if (i % (on + off)) >= on: continue
        x = a[0] + (b[0] - a[0]) * i / n; y = a[1] + (b[1] - a[1]) * i / n
        d.rectangle([int(x), int(y), int(x) + w - 1, int(y) + w - 1], fill=col)

def overlay(t, D):
    """RGBA low-res overlay drawn after quantise."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    if 4.0 <= t < 8.0:
        for pts, col in ((D["arcs_u"], UP_C), (D["arcs_l"], LO_C)):
            for p in pts: d.rectangle([int(p[0]) - 2, int(p[1]) - 2, int(p[0]) + 1, int(p[1]) + 1], fill=(0, 0, 0, 255))
            for p in pts: d.rectangle([int(p[0]) - 1, int(p[1]) - 1, int(p[0]), int(p[1])], fill=col + (255,))
        for p, col in ((D["ubj"], UP_C), (D["lbj"], LO_C)):
            r = 3 + (1 if int(t * 6) % 2 else 0)
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], outline=col + (255,))
    if 6.0 <= t < 8.0 or 14.8 <= t < 17.5:
        a, b = D["wbot"][:2], D["wtop"][:2]; L = math.dist(a, b) * 1.15
        r = math.radians(D["roll"]) if t >= 14.8 else 0.0
        ref = (a[0] - math.sin(r) * L, a[1] - math.cos(r) * L)
        dashed(d, a, ref, (255, 255, 255, 255), 3, 2, 2)
        tip = (a[0] + (b[0] - a[0]) * 1.15, a[1] + (b[1] - a[1]) * 1.15)
        d.line([a, tip], fill=(0, 0, 0, 255), width=4); d.line([a, tip], fill=UP_C + (255,), width=2)
    if 10.5 <= t < 13.0:
        dashed(d, D["axis_bot"][:2], D["axis_top"][:2], AX_C + (255,), 3, 2, 2)
        for p in (D["ubj"], D["lbj"]): d.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], outline=(255, 230, 90, 255))
    return ov

def Lb(ui, pt, s, dx=230, dy=-130, side=None, ymin=640, ymax=1290):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(ymin, min(ymax, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.75:
        Lb(ui, D["uarm"], "SHORT UPPER ARM", 160, -60, "l"); Lb(ui, D["larm"], "LONG LOWER ARM", 160, 140, "r")
    elif 2.8 <= t < 4.0: Lb(ui, D["contact"], "80 MM HUMP", 220, -40, "l")
    elif 4.1 <= t < 6.0:
        Lb(ui, D["ubj"], "UPPER BALL JOINT", 260, -40, "l"); Lb(ui, D["lbj"], "LOWER BALL JOINT", 280, 120, "l")
    elif 6.1 <= t < 8.0: Lb(ui, D["wtop"], "TYRE LINE", 200, 40, "l", ymin=700)
    elif 8.1 <= t < 10.5:
        Lb(ui, D["spring"], "COIL SPRING", 200, 40, "l", ymin=700); Lb(ui, D["damper"], "DAMPER", 200, 120, "l")
    elif 10.6 <= t < 13.0: Lb(ui, D["knuckle"], "KNUCKLE", 160, 120, "r")
    elif 15.1 <= t < 17.5: Lb(ui, D["contact"], "ROAD", 200, -60, "l", ymin=900)

def gauge_frac(c): return max(0.0, min(1.0, 0.5 - c / 8.0))

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_rainy_city(t, P, 60, hz=280).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 340 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(52, 66, 86), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 186, by - 30, 64, tint=(0.55, 0.85, 1.0), frame=(150, 220, 255))
    d = ImageDraw.Draw(lo); d.line([(214, by - 30), (214, by - 12)], fill=P["acc"], width=1)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 120, 170, 220, 280, 330, 380)] + [car_frame(450)[0].convert("RGB")]
        PAL = build_palette(ims, 46)
    return PAL

def lowres(f):
    t = f / FPS
    if f < NE:
        lo = quantise(engine_frame(f), get_pal()).convert("RGBA"); xr = None
        D = DATA.get(f)
        if D: lo.alpha_composite(overlay(t, D))
        c = D["camber_road"] if (D and t >= 14.8) else (D["camber"] if D else 0.0)
        gauge_lo(lo, 205, 404, 24, gauge_frac(c), P)
    else:
        lo, xr = car_frame(f); lo = quantise(lo, get_pal()).convert("RGBA"); gauge_lo(lo, 205, 404, 24, 0.5, P)
    return lo.convert("RGB"), xr

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    lo, xr = lowres(f_src)
    if LOOP0 <= f < LOOP0 + 4:
        prev, _ = lowres(LOOP0 - 1)
        k = (f - LOOP0 + 1) / 4; m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(0, H, 8):
            for x in range(0, W, 8):
                if ((x + y) / (W + H)) < k: md.rectangle([x, y, x + 7, y + 7], fill=255)
        lo = Image.composite(lo, prev, m)
    hi = up(lo); ui = UI(hi, P)
    tt = 0.0 if f >= LOOP0 else t
    if tt < 1.5:
        ui.card(HOOK[0], HOOK[1], y=CARD_Y, px=46, sub_px=20)
        ui.counter("CAMBER 0.0 DEG", 930, 262, 22, anchor="ra")
    elif tt < 17.5:
        D = DATA.get(f)
        s = seg_at(tt); ui.counter(s[2], 60, 262, 22)
        if D:
            if tt >= 14.8:
                ui.counter(f"TYRE TILT {abs(D['camber_road']):.1f} DEG", 930, 262, 22, anchor="ra")
                ui.counter(f"BODY ROLL {D['roll']:.1f} DEG", 930, 330, 18, anchor="ra")
            else:
                c = D["camber"]; mm = D["travel"] * 1000
                ui.counter(f"CAMBER {'-' if c < -0.05 else '+' if c > 0.05 else ''}{abs(c):.1f} DEG", 930, 262, 22, anchor="ra")
                ui.counter(f"TRAVEL {'+' if mm >= 0 else '-'}{abs(mm):.0f} MM", 930, 330, 18, anchor="ra")
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=CARD_Y, px=44, scale=pop_scale(tt, a), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1340)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 1180), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if D: labels(tt, D, ui)
    else:
        ui.counter("REAL SPEED", 60, 262, 22)
        if tt < 19.0: ui.card(["SHORT TOP ARM"], "= TYRE STAYS FLATTER IN CORNERS", y=CARD_Y, px=44, scale=pop_scale(tt, 17.5), sub_px=20)
        else: ui.card(["F1 CARS USE IT", "ON ALL 4 WHEELS"], "SO DO MANY SPORTS CARS", y=CARD_Y, px=40, scale=pop_scale(tt, 19.0), sub_px=20)
        if xr and tt > 17.8: Lb(ui, xr, "X-RAY: WISHBONES", 220, -110, "l", ymin=900)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
