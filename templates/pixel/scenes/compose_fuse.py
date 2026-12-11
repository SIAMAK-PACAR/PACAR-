"""Compose the PACAR PIXEL Short: what a car fuse does (2026-12-12, ELECTRICAL & LIGHTS, neon cyan/magenta palette).
python3 compose_fuse.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 540 frames = 22.5 s): 0-1.5 hook | 1.5-5.5 1/160 FLOW, SHORT (pull out) | 5.5-7.5 1/80 HEAT |
7.5-9.5 1/40 MELT (pop at 9.0) | 9.5-11.5 1/10 OPEN | 11.5-13.5 1/4 WIRE SAVED (wide 3/4) | 13.5-16.5 REAL SPEED replay
(short 14.3, pop 14.375, push-in) | 16.5-20.5 car on a dusk road, x-ray fuse box | 20.5-22.5 opening frame (loop)
Current dots: battery + -> feed -> fuse -> lamp wire -> lamp -> ground -> battery -, or via the chafed spot into the body when shorted.
"""
import sys, os, json, glob, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
from pixel_compose import _disc_dither
from fuse_scene import story, rate, VIS
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["electrical"]
FPS, NF, NE, CAR0, LOOP0 = 24, 540, 396, 396, 492
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None), (1.5, 5.5, "SLOW-MO 1/160"), (5.5, 7.5, "SLOW-MO 1/80"), (7.5, 9.5, "SLOW-MO 1/40"),
       (9.5, 11.5, "SLOW-MO 1/10"), (11.5, 13.5, "SLOW-MO 1/4"), (13.5, 16.5, "REAL SPEED")]
STEPS = {5.5: "x2", 7.5: "x2", 9.5: "x4", 11.5: "x2.5", 13.5: "REAL!"}
WIDE = [(3.5, 5.5), (11.5, 14.3)]
CARDS = [(1.5, 3.5, ["1 POWER FLOWS"], "5 A: BATTERY > FUSE > LIGHT", 0),
         (3.5, 5.5, ["2 SHORT CIRCUIT!"], "BARE WIRE TOUCHES THE CAR BODY", 1),
         (5.5, 7.5, ["3 IT HEATS UP"], "60 A SQUEEZES THROUGH THE NECK", 2),
         (7.5, 9.5, ["4 IT MELTS"], "THE THIN NECK GOES FIRST", 3),
         (9.5, 11.5, ["5 CIRCUIT OPEN"], "A GAP: 0 AMPS, NO MORE SPARKS", 4),
         (11.5, 13.5, ["6 WIRE SAVED"], "THE FUSE DIES SO THE WIRE WON'T BURN", 5),
         (13.5, 14.3, ["REAL SPEED"], "SAME SHORT, NO SLOW-MO", None),
         (14.3, 16.5, ["POP!"], "75 MS: FASTER THAN A BLINK", None)]
CHIPS = ["FLOW", "SHORT", "HEAT", "MELT", "OPEN", "SAFE"]
HOOK = (["WHAT DOES A", "CAR FUSE DO?"], "10 A FUSE. 60 A SHORT. POP.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, SLOW MOTION, GLOW EXAGGERATED."

CUR = [(40, 240, 255), (180, 255, 255), (255, 255, 255)]
SPARK = [(255, 60, 200), (255, 255, 255), (40, 240, 255), (255, 170, 240)]
HEATC = [(255, 90, 40), (255, 170, 60), (255, 240, 170)]
LAMPC = [(255, 250, 220), (255, 230, 150), (255, 200, 90)]

def is_wide(t): return any(a <= t < b for a, b in WIDE)
def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

# cumulative particle phase (speed follows slow-mo rate and current)
PH = [0.0]
for f in range(1, NF + 1):
    t = (f - 0.5) / FPS; s = story(t) if t < 16.5 else story(0)
    PH.append(PH[-1] + VIS[rate(t)] * max(0.0, s["I"] / 5.0) ** 0.5 / FPS if t < 16.5 else PH[-1])

def particles(lo, d, t, f, D):
    s = story(t); wide = is_wide(t) or abs(D["bat"][0] - D["bulb"][0]) < 260
    sz = 1 if wide else 2
    if s["I"] > 0.5:
        path = D["feed"] + D["thru"]
        path += (D["to_chafe"] + D["panel_back"]) if s["short"] else (D["lampw"] + D["lamp_back"])
        n = int(30 + s["I"] * 1.6)
        flow(d, path, PH[f], n, 0.35, CUR, 0.8, seed=7, size=sz)
    if s["lamp"] > 0.03:                                                     # bulb glow
        x, y = D["bulb"][:2]; r = (12 if wide else 26) * (0.5 + 0.5 * s["lamp"])
        for rr, k in ((r * 1.6, 0.25), (r, 0.55), (r * 0.5, 1.0)):
            _disc_dither_rgba(lo, x, y, rr, lerp((60, 40, 90), LAMPC[0], k * s["lamp"]))
    if s["heat"] > 0.15:                                                      # neck glow
        x, y = D["neck"][:2]; h = s["heat"]; r = (4 if wide else 14) * h + 2
        col = HEATC[min(2, int(h * 3))]
        _disc_dither_rgba(lo, x, y, r * 1.5, lerp((80, 30, 40), col, 0.45 * h))
        _disc_dither_rgba(lo, x, y, r * 0.7, col)
    rnd = random.Random(f)
    if s["short"] and s["melt"] < 0.99 and not (s["arc"] > 0 and not wide):  # sparks at the chafed spot
        x, y = D["chafe"][:2]
        if 0 < x < W and 0 < y < H:
            pts = [(x + rnd.uniform(-1, 1) * rnd.uniform(2, 14), y - abs(rnd.gauss(0, 7))) for _ in range(30)]
            dots(d, pts, SPARK, 1 if wide else 2); sparkle(d, x, y, 4 if wide else 7, (255, 255, 255), (255, 60, 200))
    if s["arc"] > 0:                                                          # arc across the opening gap
        (x0, y0), (x1, y1) = D["neckL"][:2], D["neckR"][:2]
        for k in range(2):
            pts = [(x0, y0)]
            for i in range(1, 6):
                u = i / 6; pts.append((x0 + (x1 - x0) * u + rnd.uniform(-2, 2), y0 + (y1 - y0) * u + rnd.uniform(-5, 5) * s["arc"]))
            pts.append((x1, y1)); d.line(pts, fill=SPARK[k], width=2 if not wide else 1)
        sparkle(d, (x0 + x1) / 2, (y0 + y1) / 2, int(4 + 8 * s["arc"]), (255, 255, 255), (255, 60, 200))

def _disc_dither_rgba(lo, cx, cy, r, col):
    if r < 1: return
    rgb = lo.convert("RGB"); _disc_dither(rgb, cx, cy, r, col)
    a = lo.getchannel("A"); lo.paste(rgb); lo.putalpha(a)

def Lb(ui, pt, s, dx=230, dy=-130, side=None, lim=(700, 1290)):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(lim[0], min(lim[1], y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.5: Lb(ui, D["neck"], "THIN NECK", 200, 380, "r")
    elif 2.5 <= t < 3.4: Lb(ui, D["house"], "10 A = RED", 180, 330, "l")
    elif 3.7 <= t < 4.6: Lb(ui, D["chafe"], "BARE WIRE", 160, -120, "l", (560, 1000))
    elif 4.6 <= t < 5.5: Lb(ui, D["bulb"], "LIGHT GOES DARK", 200, -200, "l", (560, 1000))
    elif 5.8 <= t < 7.4: Lb(ui, D["neck"], "60 A HERE", 200, 330, "r")
    elif 7.7 <= t < 8.9: Lb(ui, D["neck"], "HOTTEST POINT", 200, 330, "r")
    elif 9.8 <= t < 11.4: Lb(ui, D["neck"], "GAP = NO CURRENT", 200, 330, "r")
    elif 11.8 <= t < 13.4: Lb(ui, D["lampwire"], "WIRE STAYS COOL", 200, -160, "l", (560, 1000))

def engine_frame(f):
    t = f / FPS; D = DATA.get(f)
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if D: particles(lo, d, t, f, D)
    gauge_lo(lo, 205, 404, 24, story(t)["I"] / 80, P)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 60, hz=250).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 352 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(44, 34, 70), stripe=P["acc2"])
    xr = Image.open(f"{XRAY}/f0000.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 172, by - 8, 64, tint=(0.3, 0.95, 1.0), frame=(40, 240, 255))
    gauge_lo(lo, 205, 404, 24, 5 / 80, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 100, 160, 210, 218, 230, 280, 320, 350)] + [car_frame(440)[0].convert("RGB")]
        sw = Image.new("RGB", (W, H), (0, 0, 0)); sd = ImageDraw.Draw(sw)
        for i, col in enumerate(CUR + SPARK + HEATC + LAMPC): sd.rectangle([0, i * 36, W, i * 36 + 35], fill=col)
        PAL = build_palette(ims + [sw], 48)
    return PAL

def amp_counters(ui, I):
    col = P["acc"] if I <= 10.5 else (255, 80, 120)
    ui.counter(f"CURRENT {I:4.1f} A" if I < 10 else f"CURRENT {int(round(I)):3d} A", 930, 262, 20, col=col, anchor="ra")
    ui.counter("FUSE 10 A", 930, 330, 20, col=P["txt"], anchor="ra")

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
        ui.card(HOOK[0], HOOK[1], y=400, px=50)
        amp_counters(ui, 5.0)
    elif tt < 16.5:
        D = DATA.get(f); s = story(tt)
        ui.counter(seg_at(tt)[2], 60, 262, 20)
        amp_counters(ui, s["I"])
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=1120 if is_wide(tt) else 400, px=46, scale=pop_scale(tt, a), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1340, px=16)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 660 if not is_wide(tt) else 1000), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        for tp in (9.0, 14.375):                                                  # POP burst text at the melt
            if tp <= tt < tp + 0.45 and not (tp == 14.375):
                ui.text((540, 1120), "POP!", int(80 * max(0.3, pop_scale(tt, tp, 0.1))), (255, 255, 255), anchor="ma")
        if D: labels(tt, D, ui)
    else:
        ui.counter("REAL SPEED", 60, 262, 20); amp_counters(ui, 5.0)
        if tt < 18.6: ui.card(["DOZENS IN EVERY CAR"], "LIGHTS, WIPERS, RADIO, SEATS...", y=400, px=40, scale=pop_scale(tt, 16.5), sub_px=20)
        if xr and tt > 17.0: Lb(ui, xr, "X-RAY: FUSE BOX", 200, -150, "l", (560, 1290))
        if tt > 18.6: ui.card(["DON'T FIT A", "BIGGER FUSE"], "THE WIRE COULD OVERHEAT INSTEAD", y=400, px=40, scale=pop_scale(tt, 18.6), sub_px=20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
