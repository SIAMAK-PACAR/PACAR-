"""Compose the PACAR PIXEL Short: MacPherson strut (2026-12-16, SUSPENSION, ice-blue palette, test track bg).
python3 compose_strut.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 528 frames = 22.0 s): 0-1.5 hook (close strut) | 1.5-4.0 1/160 BUMP, ARM (low view) | 4.0-6.0 1/80 TUBE |
6.0-8.0 1/40 SPRING | 8.0-10.5 1/10 OIL (pull out) | 10.5-13.0 1/4 3 JOBS (3/4 view) | 13.0-14.8 REAL SPEED replay (push-in) |
14.8-17.5 STEER (top bearing + steering axis) | 17.5-20.33 car on a dusk road (x-ray) | 20.33-22.0 opening frame (loop)
"""
import sys, os, json, glob, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel_compose import *
from pixel_compose import _disc_dither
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
# t0, t1, big lines, subline, chip, card y
CARDS = [(1.5, 2.75, ["1 BUMP!"], "THE ROAD SHOVES THE WHEEL UP", 0, 400),
         (2.75, 4.0, ["2 ARM SWINGS UP"], "THE LOWER ARM PIVOTS ON 2 BUSHINGS", 1, 400),
         (4.0, 6.0, ["3 TUBE SLIDES UP"], "ROD + TOP MOUNT STAY WITH THE BODY", 2, 1090),
         (6.0, 8.0, ["4 SPRING SQUEEZES"], "IT HOLDS THE CAR UP + TAKES THE HIT", 3, 1090),
         (8.0, 10.5, ["5 OIL BRAKES IT"], "OIL THROUGH THE PISTON STOPS THE BOUNCE", 4, 400),
         (10.5, 13.0, ["1 STRUT = 3 JOBS"], "SPRING + SHOCK + STEERING PIVOT", None, 400),
         (13.0, 14.8, ["REAL SPEED"], "THE HIT IS OVER IN ABOUT 0.2 S", None, 400),
         (14.8, 17.5, ["6 STEER"], "THE WHOLE STRUT TURNS ON ITS TOP BEARING", 5, 400)]
CHIPS = ["BUMP", "ARM", "TUBE", "SPRING", "OIL", "STEER"]
HOOK = (["HOW DOES A", "MACPHERSON", "STRUT WORK?"], "1 PART, 3 JOBS: SPRING, SHOCK, PIVOT")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, REAL TRAVEL, SLOW-MO."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

OIL = [(255, 196, 70), (235, 150, 40), (255, 226, 130)]
RND = random.Random(5); OILPTS = [(RND.random(), RND.uniform(-0.8, 0.8)) for _ in range(60)]

def particles(d, t, f, D):
    lo, hi = D["tube_lo"], D["tube_hi"]; L = math.dist(lo[:2], hi[:2])
    if L < 25 or not (4.0 <= t < 10.5): return
    ax = ((hi[0] - lo[0]) / L, (hi[1] - lo[1]) / L); half = abs(D["tube_r"][0] - D["tube_l"][0]) / 2
    nx = (-ax[1], ax[0]); pis = D["pis"]
    pu = ((pis[0] - lo[0]) * ax[0] + (pis[1] - lo[1]) * ax[1]) / L
    pts = []
    for u, w in OILPTS:
        if abs(u - pu) * L < 3: continue
        pts.append((lo[0] + ax[0] * u * L + nx[0] * w * half, lo[1] + ax[1] * u * L + nx[1] * w * half))
    dots(d, pts, OIL, 2 if L > 110 else 1)
    v = D["vrel"]                       # >0 compression: tube rises, piston moves down in it -> oil goes UP through the piston
    if abs(v) > 0.05:
        n = int(5 + 12 * min(1, abs(v) / 1.4)); ln = min(0.3, 0.06 + 0.12 * abs(v)) * L
        sg = 1 if v > 0 else -1          # +1: along the axis toward the top
        for k, h in enumerate((D["hole0"], D["hole1"])):
            path = [(h[0] - ax[0] * sg * 4, h[1] - ax[1] * sg * 4), (h[0] + ax[0] * sg * ln, h[1] + ax[1] * sg * ln)]
            flow(d, path, t, n, 1.6, [(255, 255, 220), (255, 210, 90)], 0.8, seed=k + 9, size=2 if L > 110 else 1)

def Lb(ui, pt, s, dx=230, dy=-130, side=None, ymin=560, ymax=1290):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(ymin, min(ymax, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.75: Lb(ui, D["contact"], "70 MM HUMP", 200, -60, "l")
    elif 2.8 <= t < 4.0:
        Lb(ui, D["arm"], "LOWER ARM", 200, -150, "r"); Lb(ui, D["bush"], "BUSHING", 120, 120, "r")
    elif 4.1 <= t < 6.0:
        Lb(ui, D["tubemid"], "DAMPER TUBE", 220, 60, "l", ymax=1040); Lb(ui, D["rod"], "PISTON ROD", 220, -40, "l")
    elif 6.1 <= t < 8.0: Lb(ui, D["spring"], "COIL SPRING", 220, 0, "l", ymax=1040)
    elif 8.1 <= t < 10.5: Lb(ui, D["pis"], "PISTON + VALVES", 220, 60, "l", ymin=700)
    elif 10.6 <= t < 13.0:
        Lb(ui, D["arm"], "LOWER ARM", 160, 160, "l")
    elif 15.0 <= t < 17.5:
        Lb(ui, D["bearing"], "TOP BEARING", 200, 60, "l", ymin=700); Lb(ui, D["tie"], "TIE ROD", 160, 200, "l", ymax=1280)
        if t >= 15.4: Lb(ui, D["axis_g"], "STEERING AXIS", 200, -120, "l", ymax=1250)

def axis_line(d, D):
    a, b = D["axis_top"], D["axis_g"]; L = math.dist(a[:2], b[:2]); n = int(L / 3)
    for i in range(n):
        if i % 3 == 2: continue
        x = a[0] + (b[0] - a[0]) * i / n; y = a[1] + (b[1] - a[1]) * i / n
        d.rectangle([int(x), int(y), int(x) + 1, int(y) + 1], fill=(255, 255, 255))

def gauge_frac(D): return max(0, min(1, 0.5 + D["travel"] / 0.14))

def engine_frame(f):
    t = f / FPS
    lo = bg_test_track(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if f in DATA:
        particles(d, t, f, DATA[f])
        if 15.0 <= t < 17.5: axis_line(d, DATA[f])
    gauge_lo(lo, 205, 404, 24, gauge_frac(DATA[f]) if f in DATA else 0.5, P)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 60).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 340 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(52, 66, 86), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 190, by - 6, 56, tint=(0.55, 0.85, 1.0), frame=(150, 220, 255))
    gauge_lo(lo, 205, 404, 24, 0.5, P)
    return lo, ctr

SWATCH = Image.new("RGB", (W, H), (0, 0, 0))
_sd = ImageDraw.Draw(SWATCH)
for i, c in enumerate(OIL + [(255, 255, 220), (255, 210, 90), (255, 255, 255)]): _sd.rectangle([i * 30, 0, i * 30 + 29, H], fill=c)
PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 120, 170, 220, 280, 330, 380)] + [car_frame(450)[0].convert("RGB"), SWATCH]
        PAL = build_palette(ims, 46)
    return PAL

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    if f_src < NE: lo = engine_frame(f_src); xr = None
    else: lo, xr = car_frame(f_src)
    lo = quantise(lo, get_pal())
    if LOOP0 <= f < LOOP0 + 4:
        prev = quantise(car_frame(LOOP0 - 1)[0], get_pal())
        k = (f - LOOP0 + 1) / 4; m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(0, H, 8):
            for x in range(0, W, 8):
                if ((x + y) / (W + H)) < k: md.rectangle([x, y, x + 7, y + 7], fill=255)
        lo = Image.composite(lo, prev, m)
    hi = up(lo); ui = UI(hi, P)
    tt = 0.0 if f >= LOOP0 else t
    if tt < 1.5:
        ui.card(HOOK[0], HOOK[1], y=1000, px=46, sub_px=20)
        ui.counter("TRAVEL +0 MM", 930, 262, 22, anchor="ra")
    elif tt < 17.5:
        D = DATA.get(f)
        s = seg_at(tt); ui.counter(s[2], 60, 262, 22)
        if D:
            if tt >= 14.8: ui.counter(f"STEER {abs(math.degrees(D['steer'])):.0f} DEG", 930, 262, 22, anchor="ra")
            else:
                mm = D["travel"] * 1000; ui.counter(f"TRAVEL {'+' if mm >= 0 else '-'}{abs(mm):.0f} MM", 930, 262, 22, anchor="ra")
                ui.counter("30 KM/H", 930, 330, 18, anchor="ra")
        for (a, b, lines, sub, chip, cy) in CARDS:
            if a <= tt < b:
                yb = ui.card(lines, sub, y=cy, px=44, scale=pop_scale(tt, a), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1340 if cy < 900 else yb + 16)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 640), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if D: labels(tt, D, ui)
    else:
        ui.counter("REAL SPEED", 60, 262, 22); ui.counter("30 KM/H", 930, 262, 22, anchor="ra")
        if tt < 19.0: ui.card(["NO UPPER ARM"], "THE STRUT IS THE UPPER PIVOT", y=380, px=44, scale=pop_scale(tt, 17.5), sub_px=22)
        else: ui.card(["ONE OF THE MOST", "USED SUSPENSIONS"], "DEVELOPED BY EARLE MACPHERSON, 1940S", y=380, px=40, scale=pop_scale(tt, 19.0), sub_px=20)
        if xr and tt > 17.8: Lb(ui, xr, "X-RAY: STRUT", 200, -60, "l")
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
