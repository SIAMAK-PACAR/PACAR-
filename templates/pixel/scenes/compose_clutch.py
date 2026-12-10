"""Compose the PACAR PIXEL Short: how a car clutch works (2026-12-11, GEARBOX & DRIVETRAIN, steel/gold palette).
python3 compose_clutch.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 540 frames = 22.5 s): 0-1.5 hook | 1.5-5.5 1/160 CLAMPED, PRESS | 5.5-7.5 1/80 FREE (pull out) |
7.5-9.5 1/40 SHIFT (3/4) | 9.5-11.5 1/10 BITE | 11.5-13.5 1/4 LOCKED | 13.5-16.5 REAL SPEED (a full shift, push-in)
| 16.5-20.5 car in a rainy city (x-ray) | 20.5-22.5 opening frame (loop)
Power-flow dots: crank -> flywheel -> disc -> input shaft -> gear while the clutch clamps; they stop at the flywheel when free.
"""
import sys, os, json, glob, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
from clutch_scene import story
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["gearbox"]
FPS, NF, NE, CAR0, LOOP0 = 24, 540, 396, 396, 492
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None), (1.5, 5.5, "SLOW-MO 1/160"), (5.5, 7.5, "SLOW-MO 1/80"), (7.5, 9.5, "SLOW-MO 1/40"),
       (9.5, 11.5, "SLOW-MO 1/10"), (11.5, 13.5, "SLOW-MO 1/4"), (13.5, 16.5, "REAL SPEED")]
STEPS = {5.5: "x2", 7.5: "x2", 9.5: "x4", 11.5: "x2.5", 13.5: "REAL!"}
CARDS = [(1.5, 3.5, ["1 CLAMPED"], "A BIG SPRING SQUEEZES THE DISC", 0),
         (3.5, 5.5, ["2 PRESS PEDAL"], "THE BEARING PUSHES THE SPRING FINGERS", 1),
         (5.5, 7.5, ["3 DISC IS FREE"], "PLATE LIFTS: ENGINE SPINS ALONE", 2),
         (7.5, 9.5, ["4 CHANGE GEAR"], "GEARBOX SIDE SLOWS: 3000 -> 1800", 3),
         (9.5, 11.5, ["5 BITE POINT"], "THE DISC SLIPS, GRIPS... AND HEATS UP", 4),
         (11.5, 13.5, ["6 LOCKED AGAIN"], "ENGINE + GEARBOX: SAME SPEED", 5),
         (13.5, 14.7, ["REAL SPEED"], "A FULL SHIFT TAKES ABOUT 1 SECOND", None),
         (14.7, 16.5, ["BITE!"], "PRESS. SHIFT. RELEASE.", None)]
CHIPS = ["CLAMP", "PRESS", "FREE", "SHIFT", "BITE", "LOCK"]
HOOK = (["HOW DOES A", "CLUTCH WORK?"], "1 DISC. 2 FACES. 3000 RPM.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, GAP + TIMING EXAGGERATED."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

POWER = [(255, 214, 90), (255, 170, 40), (255, 245, 180)]
HEAT = [(255, 120, 40), (255, 70, 30), (255, 200, 90), (255, 255, 200)]

def particles(d, t, f, D):
    big = 2 if abs(D["disc"][1] - D["crank"][1]) < 400 else 1
    # power flow along the drivetrain (projected points)
    path = [D["crank"][:2], D["fly"][:2]]
    if D["clamp"] > 0.05: path += [D["disc"][:2], D["shaft"][:2], D["gear"][:2]]
    vis = 0.15 + 0.85 * min(1, (D["E"] / 3000) * (1 if t < 13.5 else 1.4))
    n = 44 if len(path) > 2 else 12
    flow(d, path, t, n, 0.25 * vis, POWER, 1.2, seed=4, size=2)
    # slip heat: E != G while the plate is touching
    slip = abs(D["E"] - D["G"]) / 700.0
    if D["clamp"] > 0.02 and slip > 0.04:
        k = min(1.0, slip * D["clamp"] * 2.2); rnd = random.Random(f)
        for key in ("rimA", "rimB", "rimC"):
            x, y = D[key][:2]
            pts = []
            for i in range(int(6 + 22 * k)):
                a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1, 10 + 20 * k)
                pts.append((x + r * math.cos(a), y + r * math.sin(a) * 0.6))
            dots(d, pts, HEAT, 2)
            if k > 0.3: sparkle(d, x, y, int(3 + 4 * k), (255, 200, 90), (255, 90, 30))
        for i in range(int(10 * k)):                                    # heat haze rising off the disc
            x = rnd.uniform(D["rimC"][0] - 30, D["rimC"][0] + 30); y = D["rimA"][1] - ((t * 40 + i * 9) % 40)
            d.point((int(x), int(y)), fill=HEAT[i % 3])

def pedal_lo(im, p):
    """small clutch pedal pictogram on the low-res layer: pivot top, arm, pad. p 0..1 pressed."""
    d = ImageDraw.Draw(im); px, py = 128, 382; a = math.radians(12 + 30 * p); L = 44
    ex, ey = px + L * math.sin(a), py + L * math.cos(a)
    d.rectangle([108, 432, 176, 436], fill=(40, 42, 50))                       # floor
    d.line([(px, py), (ex, ey)], fill=(0, 0, 0), width=5); d.line([(px, py), (ex, ey)], fill=P["acc2"], width=3)
    pa = a + math.pi / 2
    d.line([(ex - 8 * math.sin(pa), ey - 8 * math.cos(pa)), (ex + 8 * math.sin(pa), ey + 8 * math.cos(pa))], fill=(0, 0, 0), width=5)
    d.line([(ex - 7 * math.sin(pa), ey - 7 * math.cos(pa)), (ex + 7 * math.sin(pa), ey + 7 * math.cos(pa))], fill=P["acc"], width=3)
    d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=P["acc"], outline=(0, 0, 0))

def Lb(ui, pt, s, dx=230, dy=-130, side=None):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(700, min(1290, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.5: Lb(ui, D["fly"], "FLYWHEEL = ENGINE", 200, -40, "r")
    elif 2.5 <= t < 3.5: Lb(ui, D["disc"], "DISC = GEARBOX", 200, 60, "r")
    elif 3.6 <= t < 4.5: Lb(ui, D["bear"], "RELEASE BEARING", 180, 150, "l")
    elif 4.5 <= t < 5.5: Lb(ui, ((D["fing"][0] + D["plate"][0]) / 2, (D["fing"][1] + D["plate"][1]) / 2), "DIAPHRAGM SPRING", 200, 260, "r")
    elif 5.6 <= t < 7.4: Lb(ui, D["plate"], "PRESSURE PLATE", 220, 0, "r")
    elif 7.7 <= t < 9.4: Lb(ui, D["gear"], "GEARBOX SIDE", 200, 160, "l")
    elif 9.8 <= t < 11.4: Lb(ui, D["rimC"], "FRICTION = HEAT", 200, 140, "r")
    elif 11.7 <= t < 13.4: Lb(ui, D["crank"], "POWER FLOWS AGAIN", 200, 170, "r")

def engine_frame(f):
    t = f / FPS; D = DATA.get(f)
    lo = bg_test_track(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if D and t >= 1.5: particles(d, t, f, D)
    E, G, p, clamp = story(t)
    gauge_lo(lo, 205, 404, 24, E / 7000, P); pedal_lo(lo, p)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_rainy_city(t, P, 60).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 360 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(150, 156, 168), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 150, by - 10, 70, tint=(1.0, 0.85, 0.45), frame=(240, 200, 90))
    gauge_lo(lo, 205, 404, 24, 1800 / 7000, P); pedal_lo(lo, 0.0)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 80, 150, 200, 255, 262, 300, 340, 372)] + [car_frame(440)[0].convert("RGB")]
        sw = Image.new("RGB", (W, H), (0, 0, 0)); sd = ImageDraw.Draw(sw)      # reserve slots for sparks + power dots
        for i, col in enumerate(HEAT + POWER): sd.rectangle([0, i * 60, W, i * 60 + 59], fill=col)
        PAL = build_palette(ims + [sw], 48)
    return PAL

def rpm_counters(ui, E, G):
    ui.counter(f"ENGINE {int(round(E / 10) * 10):4d} RPM", 930, 262, 20, anchor="ra")
    same = abs(E - G) < 30
    ui.counter(f"GEARBOX {int(round(G / 10) * 10):4d} RPM", 930, 330, 20, col=P["acc2"] if same else (255, 110, 80), anchor="ra")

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
        ui.card(HOOK[0], HOOK[1], y=400, px=50)
        rpm_counters(ui, 3000, 3000)
    elif tt < 16.5:
        D = DATA.get(f); E, G, p, clamp = story(tt)
        s = seg_at(tt); ui.counter(s[2], 60, 262, 20)
        rpm_counters(ui, E, G)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=400, px=46, scale=pop_scale(tt, a), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1340, px=16)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 660), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if D: labels(tt, D, ui)
    else:                                                           # car scene
        ui.counter("REAL SPEED", 60, 262, 20); rpm_counters(ui, 1800, 1800)
        if tt < 18.6: ui.card(["EVERY MANUAL CAR", "HAS ONE"], "RIGHT BETWEEN ENGINE + GEARBOX", y=400, px=40, scale=pop_scale(tt, 16.5))
        if xr and tt > 17.0: Lb(ui, xr, "X-RAY: CLUTCH", 200, -40, "l")
        if tt > 18.6:
            ui.card(["RIDING THE CLUTCH?"], "A SLIPPING DISC GETS HOT + WEARS", y=400, px=40, scale=pop_scale(tt, 18.6), sub_px=20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
