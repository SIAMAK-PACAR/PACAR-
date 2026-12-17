"""Compose the PACAR PIXEL Short: how a dual-clutch gearbox works (2026-12-18, GEARBOX & DRIVETRAIN, steel/gold palette).
python3 compose_dsg.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 540 frames = 22.5 s): 0-1.5 hook | 1.5-3.5 1/160 TWO CLUTCHES | 3.5-5.5 1/160 2ND WAITS (preselect) |
5.5-7.5 1/80 SWAP 1->2 (pull out) | 7.5-9.5 1/40 PRESELECT 3RD | 9.5-11.5 1/10 SWAP 2->3 | 11.5-13.5 1/4 NO GAP (4th ready)
| 13.5-16.5 REAL SPEED (3->4 swap at 14.8, push-in) | 16.5-20.5 car on the dusk road (x-ray) | 20.5-22.5 opening frame (loop)
Power-flow dots: crank -> centre plate -> clamped disc -> its shaft -> engaged pinion -> driven gear -> output shaft -> to the diff.
Gold = clutch 1 / odd gears / solid shaft, blue = clutch 2 / even gears / hollow shaft.
"""
import sys, os, json, glob, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
from pixel_compose import _disc_dither
from dsg_scene import story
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
CARDS = [(1.5, 3.5, ["1 TWO CLUTCHES"], "CLUTCH 1 = ODD GEARS, CLUTCH 2 = EVEN", 0),
         (3.5, 5.5, ["2 NEXT GEAR WAITS"], "2ND IS LOCKED IN, CLUTCH 2 STAYS OPEN", 1),
         (5.5, 7.5, ["3 SWAP!"], "CLUTCH 1 OPENS AS CLUTCH 2 CLOSES", 2),
         (7.5, 9.5, ["4 GET 3RD READY"], "THE IDLE SHAFT PRESELECTS 3RD", 3),
         (9.5, 11.5, ["5 SWAP AGAIN"], "CLUTCH 2 OPENS, CLUTCH 1 CLOSES", 4),
         (11.5, 13.5, ["6 NO GAP"], "ONE CLUTCH ALWAYS CARRIES THE POWER", 5),
         (13.5, 14.6, ["REAL SPEED"], "3RD IS DRIVING, 4TH IS WAITING", None),
         (14.6, 16.5, ["SHIFT!"], "ONE SWAP. NO PAUSE IN THE PULL.", None)]
CHIPS = ["2 CLUTCH", "PRESELECT", "SWAP", "PRESELECT", "SWAP", "NO GAP"]
HOOK = (["HOW DOES A", "DUAL-CLUTCH WORK?"], "2 CLUTCHES. NEXT GEAR ALWAYS READY.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, SHIFTS SLOWED DOWN."
GOLD = [(255, 210, 70), (255, 170, 30), (255, 245, 170)]
BLUE = [(60, 200, 255), (30, 140, 255), (190, 240, 255)]
HEAT = [(255, 120, 40), (255, 70, 30), (255, 220, 120)]

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

def engaged(D, side):
    if side == 1: return 1 if D["sA"] > 0.95 else (3 if D["sA"] < -0.95 else None)
    return 2 if D["sB"] < -0.95 else (4 if D["sB"] > 0.95 else None)

def particles(d, t, f, D):
    for side, cols, hub, disc in ((1, GOLD, "hub1", "disc1"), (2, BLUE, "hub2", "disc2")):
        c = D[f"c{side}"]; g = engaged(D, side)
        if c < 0.05 or g is None: continue
        path = [D["crank"][:2], D["drive"][:2], D["cpl"][:2], D[disc][:2], D[hub][:2], D[f"pin{g}"][:2],
                D[f"mesh{g}"][:2], D[f"drv{g}"][:2], D["out_l"][:2], D["outpin"][:2]]
        sp = 0.10 + 0.25 * min(1.0, D["E"] / 5000) * (1.6 if t >= 13.5 else 1.0)
        rnd = random.Random(3 + side)
        for i in range(int(90 * c)):                                 # outlined 2x2 dots (readable after the 4x upscale)
            x, y = along(path, (rnd.random() + t * sp) % 1.0); x += rnd.uniform(-1.2, 1.2); y += rnd.uniform(-1.2, 1.2)
            d.rectangle([int(x) - 1, int(y) - 1, int(x) + 2, int(y) + 2], fill=(10, 10, 16, 255))
            d.rectangle([int(x), int(y), int(x) + 1, int(y) + 1], fill=cols[i % 3] + (255,))
    # slip heat while both clutches are partly closed (the swap)
    k = 4 * D["c1"] * D["c2"]
    if k > 0.08:
        rnd = random.Random(f)
        for key in ("disc1", "disc2"):
            x, y = D[key][:2]
            dots(d, [(x + rnd.uniform(-6, 6), y + rnd.uniform(-10, 10) * k) for _ in range(int(18 * k))], [c + (255,) for c in HEAT], 2)
    # synchro sparks while a sleeve crosses neutral and matches speeds
    for a, b, key in ((3.6, 4.4, "slB"), (7.9, 8.5, "slA"), (11.9, 12.5, "slB")):
        if a <= t < b:
            x, y = D[key][:2]; sparkle(d, x, y, 4 + int(3 * math.sin(t * 40) ** 2), (255, 230, 140, 255), P["acc"] + (255,))

def Lb(ui, pt, s, dx=230, dy=-130, side=None):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 700 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(720, min(1290, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.5: Lb(ui, D["disc1"], "CLUTCH 1: 1ST 3RD 5TH", 120, 330, "r")
    elif 2.5 <= t < 3.4: Lb(ui, D["disc2"], "CLUTCH 2: 2ND 4TH 6TH", 120, 300, "r")
    elif 3.6 <= t < 4.5: Lb(ui, D["slB"], "SLEEVE LOCKS 2ND", 120, -230, "r")
    elif 4.5 <= t < 5.4: Lb(ui, D["hub2"], "HOLLOW SHAFT", 200, 260, "r")
    elif 5.6 <= t < 6.5: Lb(ui, D["disc1"], "CLUTCH 1 OPENS", 120, 300, "r")
    elif 6.5 <= t < 7.4: Lb(ui, D["disc2"], "CLUTCH 2 GRIPS", 120, 300, "r")
    elif 7.7 <= t < 9.4: Lb(ui, D["slA"], "SLEEVE: 1ST -> 3RD", 160, -260, "l")
    elif 9.8 <= t < 11.4: Lb(ui, D["disc1"], "CLUTCH 1 GRIPS", 120, 320, "r")
    elif 11.7 <= t < 13.4: Lb(ui, D["slB"], "4TH GETS READY", 120, -300, "r")

def clamp_bars(ui, c1, c2, y=336):
    """two small bars under the speed counter: how hard each clutch clamps."""
    for i, (c, col, nm) in enumerate(((c1, GOLD[0], "C1"), (c2, BLUE[0], "C2"))):
        x = 60 + i * 210
        ui.d.rectangle([x - 10, y - 10, x + 190, y + 34], fill=(6, 6, 14), outline=P["acc"], width=4)
        ui.text((x, y), nm, 20, col, shadow=False)
        ui.d.rectangle([x + 56, y + 2, x + 176, y + 20], outline=(90, 94, 104), width=2)
        if c > 0.02: ui.d.rectangle([x + 58, y + 4, x + 58 + int(116 * c), y + 18], fill=col)

def engine_frame(f):
    t = f / FPS; D = DATA.get(f)
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    st = story(t)
    gauge_lo(lo, 205, 404, 24, st["E"] / 7000, P)
    return lo

def particle_layer(f):
    t = f / FPS; D = DATA.get(f); L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if D and 1.5 <= t < 16.5: particles(ImageDraw.Draw(L), t, f, D)
    gauge_lo(L, 205, 404, 24, story(t)["E"] / 7000, P)               # gauge stays on top of the dots
    return L

def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 70).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 360 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(60, 64, 78), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 170, by - 8, 64, tint=(1.0, 0.85, 0.45), frame=(240, 200, 90))
    gauge_lo(lo, 205, 404, 24, story(16.6)["E"] / 7000, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 100, 150, 200, 240, 290, 330, 362, 380)] + [car_frame(440)[0].convert("RGB")]
        sw = Image.new("RGB", (W, H), (0, 0, 0)); sd = ImageDraw.Draw(sw)
        PAL = build_palette(ims + [sw], 48)
    return PAL

def counters(ui, st):
    ui.counter(f"ENGINE {int(round(st['E'] / 10) * 10):4d} RPM", 930, 262, 20, anchor="ra")
    shifting = 0.03 < st["c1"] < 0.97
    ui.counter(f"GEAR {st['gear']}", 930, 336, 26, col=(255, 110, 80) if shifting else P["acc2"], anchor="ra")
    clamp_bars(ui, st["c1"], st["c2"])

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    if f_src < NE: lo = engine_frame(f_src); xr = None
    else: lo, xr = car_frame(f_src)
    lo = quantise(lo, get_pal())
    if f_src < NE and f_src > 0: lo = lo.convert("RGBA"); lo.alpha_composite(particle_layer(f_src)); lo = lo.convert("RGB")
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
        ui.card(HOOK[0], HOOK[1], y=420, px=46, sub_px=20)
        counters(ui, story(0.0))
    elif tt < 16.5:
        D = DATA.get(f); st = story(tt)
        s = seg_at(tt); ui.counter(s[2], 60, 262, 20)
        counters(ui, st)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=420, px=46, scale=pop_scale(tt, a), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1345, px=16)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 670), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if D: labels(tt, D, ui)
    else:                                                           # car scene
        st = story(16.6)
        ui.counter("REAL SPEED", 60, 262, 20); counters(ui, st)
        if tt < 18.6: ui.card(["TWO GEARBOXES", "IN ONE"], "ODD + EVEN, EACH WITH ITS OWN CLUTCH", y=420, px=44, scale=pop_scale(tt, 16.5), sub_px=20)
        if xr and tt > 17.0: Lb(ui, xr, "X-RAY: DUAL CLUTCH", 150, 260, "l")
        if tt > 18.6:
            ui.card(["ALWAYS ONE", "GEAR AHEAD"], "THE COMPUTER PICKS YOUR NEXT GEAR", y=420, px=44, scale=pop_scale(tt, 18.6), sub_px=20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
