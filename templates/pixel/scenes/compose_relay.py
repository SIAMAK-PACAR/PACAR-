"""Compose the PACAR PIXEL Short: what a car relay does (2026-12-19, ELECTRICAL & LIGHTS, neon cyan/magenta palette).
python3 compose_relay.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 540 frames = 22.5 s): 0-1.5 hook | 1.5-5.5 1/160 ON, MAGNET, CLICK, 20 A (pull out) | 5.5-7.5 1/80 OFF, spring |
7.5-9.5 1/40 the five pins (3/4) | 9.5-11.5 1/10 ON again (wide 3/4) | 11.5-13.5 1/4 fan spins up | 13.5-16.5 REAL SPEED
(click 13.9 + push-in, clack 15.7) | 16.5-20.5 car in the rainy city, x-ray power box | 20.5-22.5 opening frame (loop)
Particles on their own RGBA layer composited AFTER quantise: control current (magenta, thin), load current (cyan, thick),
magnetic flux loop (yellow, close views only), contact sparkle at break. Fast fan = dithered blur disc.
"""
import sys, os, json, glob, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
from pixel_compose import _disc_dither
from relay_scene import story, rate, VIS, IC_MAX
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
WIDE = [(4.6, 5.6), (9.9, 13.5), (14.9, 16.5)]
CARDS = [(1.5, 2.5, ["1 SWITCH ON"], "0.1 A FLOWS INTO THE COIL", 0),
         (2.5, 3.2, ["2 MAGNET!"], "THE COIL PULLS THE IRON ARM", 1),
         (3.2, 4.4, ["3 CLICK!"], "PIN 30 NOW TOUCHES 87", 2),
         (4.4, 5.5, ["4 BIG CURRENT"], "20 A: BATTERY > 30 > 87 > FAN", 3),
         (5.5, 6.3, ["5 SWITCH OFF"], "NO CURRENT, NO MAGNET", 4),
         (6.3, 7.5, ["6 SPRING PULLS BACK"], "30 TOUCHES 87a AGAIN. FAN CUT.", 4),
         (7.5, 9.5, ["7 FIVE PINS"], "85+86 COIL. 30 IN. 87 / 87a OUT.", 5),
         (9.5, 11.5, ["8 ON AGAIN"], "ABOUT 9 MS FROM SWITCH TO CLICK", 2),
         (11.5, 13.5, ["9 FAN SPINS UP"], "THE SWITCH STILL CARRIES 0.1 A", 3),
         (13.5, 13.9, ["REAL SPEED"], "NO SLOW-MO", None),
         (13.9, 15.7, ["CLICK!"], "ABOUT 9 MS. FASTER THAN A BLINK", None),
         (15.7, 16.5, ["CLACK!"], "THE SPRING OPENS IT IN ~4 MS", None)]
CHIPS = ["ON", "MAGNET", "CLICK", "20 A", "OFF", "PINS"]
HOOK = (["WHAT DOES A", "CAR RELAY DO?"], "0.1 A SWITCHES 20 A. CLICK.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, SLOW MOTION, ARM TRAVEL EXAGGERATED."

CTRL = [(255, 60, 200), (255, 160, 235), (255, 255, 255)]
LOAD = [(40, 240, 255), (180, 255, 255), (255, 255, 255)]
FLUX = [(255, 230, 60), (255, 250, 170)]
SPARK = [(255, 255, 255), (255, 60, 200), (40, 240, 255)]

def is_wide(t): return any(a <= t < b for a, b in WIDE)
def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

# cumulative particle phases (speed follows the slow-mo rate)
PHC, PHL = [0.0], [0.0]
for f in range(1, NF + 1):
    t = (f - 0.5) / FPS; v = VIS[rate(t)] if t < 16.5 else 0.0
    PHC.append(PHC[-1] + v * 0.6 / FPS); PHL.append(PHL[-1] + v * 0.5 / FPS)

def pdots(d, path, ph, n, cols, size, seed, jit=1.0):
    rnd = random.Random(seed)
    for i in range(n):
        x, y = along(path, (rnd.random() + ph) % 1.0); x += rnd.uniform(-jit, jit); y += rnd.uniform(-jit, jit)
        x, y = int(x), int(y)
        if size >= 2:
            d.rectangle([x - 1, y - 1, x + size, y + size], fill=(10, 10, 16, 255))
            d.rectangle([x, y, x + size - 1, y + size - 1], fill=cols[i % len(cols)] + (255,))
        else:
            d.point((x, y), fill=cols[i % len(cols)] + (255,))

def particle_layer(f):
    t = f / FPS; D = DATA[f]; s = story(t)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    wide = is_wide(t) or abs(D["bat"][0] - D["fan"][0]) < 230
    P2 = lambda k: [p[:2] for p in D[k]]
    if s["Ic"] > 0.004:
        k = s["Ic"] / IC_MAX
        pdots(d, P2("ctrl") + P2("coil"), PHC[f], int((14 if wide else 40) * k) + 3, CTRL, 1 if wide else 2, 5)
        if not wide and s["Ic"] > 0.02:                                        # magnetic circuit (field lines)
            pdots(d, P2("flux"), PHC[f] * 1.3, int(60 * k), FLUX, 2, 9, 0.6)
    if s["IL"] > 0.5:
        pdots(d, P2("load_in") + P2("thru") + P2("load_out"), PHL[f], 110 if wide else 160, LOAD, 2, 7, 1.4)
    # contact sparkle when the contact breaks under load (switch-off) or makes
    for ev_ms, on in ((29.0, 0), (130.0, 1)) if not s["replay"] else ((400.0, 1), (2200.0, 0)):
        dt = s["ms"] - (ev_ms + (2.0 if on == 0 else 8.5))
        if 0 <= dt < 1.2:
            x, y = D["tip"][:2]; r = 4 if wide else 8
            sparkle(d, x, y, r, SPARK[0] + (255,), SPARK[1] + (255,))
    # fast fan: dithered blur disc over the blades
    vis_rev = s["rpm"] / 60.0 * (rate(t) if t < 16.5 else 0.0)
    if vis_rev > 2.5:
        x, y = D["fan"][:2]; r = D["fanpix"] * 0.88
        rgb = Image.new("RGB", (W, H), (0, 0, 0)); _disc_dither(rgb, x, y, r, (90, 200, 230))
        m = rgb.convert("L").point(lambda v: 230 if v > 0 else 0)
        lay.paste(Image.new("RGBA", (W, H), (90, 200, 230, 255)), (0, 0), m)
        d = ImageDraw.Draw(lay); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(170, 170, 190, 255), outline=(10, 10, 16, 255))
    return lay

def Lb(ui, pt, s, dx=230, dy=-130, side=None, lim=(700, 1290)):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(lim[0], min(lim[1], y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.5: Lb(ui, D["coilf"], "COIL (85-86)", 140, 120, "l", (700, 1290))
    elif 2.6 <= t < 3.2: Lb(ui, D["arm"], "IRON ARM", 160, -110, "r", (640, 1290))
    elif 3.4 <= t < 4.4: Lb(ui, D["c87"], "87 = ON", 200, 160, "l", (700, 1290))
    elif 4.7 <= t < 5.1: Lb(ui, D["thickw"], "THICK WIRE: 20 A", 120, 200, "r", (700, 1290))
    elif 5.1 <= t < 5.5: Lb(ui, D["thinw"], "THIN WIRE: 0.1 A", 120, -260, "r", (640, 1290))
    elif 5.6 <= t < 6.3: Lb(ui, D["spring"], "RETURN SPRING", 160, -60, "r", (640, 1290))
    elif 6.4 <= t < 7.5: Lb(ui, D["c87a"], "87a = REST", 200, -80, "l", (640, 1290))
    elif 7.9 <= t < 8.4: Lb(ui, D["pin30"], "30: FROM BATTERY", 150, 120, "r", (700, 1250))
    elif 8.4 <= t < 8.9: Lb(ui, D["pin87"], "87: TO THE FAN", 160, 110, "l", (700, 1250))
    elif 8.9 <= t < 9.5: Lb(ui, D["pin85"], "85+86: COIL", 160, 110, "r", (700, 1250))
    elif 10.0 <= t < 11.0: Lb(ui, D["sw"], "DASH SWITCH", 120, -180, "r", (640, 1290))
    elif 11.6 <= t < 13.4: Lb(ui, D["fan"], "RADIATOR FAN", 160, -200, "l", (640, 1290))

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    gauge_lo(lo, 205, 404, 24, story(t)["IL"] / 40, P)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_rainy_city(t, P, 60, hz=300).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 352 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(44, 34, 70), stripe=P["acc2"])
    d.rectangle([200, by - 30, 236, by - 20], outline=P["acc"], width=1)              # power box under the bonnet
    xr = Image.open(f"{XRAY}/f0000.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 150, by - 70, 84, tint=(0.3, 0.95, 1.0), frame=(40, 240, 255))
    d = ImageDraw.Draw(lo); d.line([(218, by - 70), (218, by - 30)], fill=P["acc"], width=1)
    gauge_lo(lo, 205, 404, 24, 20 / 40, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 50, 80, 120, 200, 260, 330, 360)] + [car_frame(440)[0].convert("RGB")]
        PAL = build_palette(ims, 46)
    return PAL

def counters(ui, s):
    ui.counter(f"COIL {s['Ic']:4.2f} A", 930, 262, 20, col=CTRL[0] if s["Ic"] > 0.004 else P["txt"], anchor="ra")
    ui.counter(f"LOAD {s['IL']:4.1f} A", 930, 330, 20, col=P["acc"] if s["IL"] > 0.5 else P["txt"], anchor="ra")

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    if f_src < NE: lo = engine_frame(f_src); xr = None
    else: lo, xr = car_frame(f_src)
    lo = quantise(lo, get_pal())
    if 0 < f_src < NE: lo = lo.convert("RGBA"); lo.alpha_composite(particle_layer(f_src)); lo = lo.convert("RGB")
    if LOOP0 <= f < LOOP0 + 4:                                       # pixel wipe from the car scene into the opening frame
        prev = quantise(car_frame(LOOP0 - 1)[0], get_pal())
        k = (f - LOOP0 + 1) / 4; m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(0, H, 8):
            for x in range(0, W, 8):
                if ((x + y) / (W + H)) < k: md.rectangle([x, y, x + 7, y + 7], fill=255)
        lo = Image.composite(lo, prev, m)
    hi = up(lo); ui = UI(hi, P)
    tt = 0.0 if f >= LOOP0 else t
    if tt < 1.5:
        ui.card(HOOK[0], HOOK[1], y=CARD_Y(0.0), px=50)
        counters(ui, story(0.0))
    elif tt < 16.5:
        D = DATA.get(f); s = story(tt)
        ui.counter(seg_at(tt)[2], 60, 262, 20)
        counters(ui, s)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=CARD_Y(tt), px=46, scale=pop_scale(tt, a), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1340, px=16)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 1180), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if D: labels(tt, D, ui)
    else:
        ui.counter("REAL SPEED", 60, 262, 20); counters(ui, dict(Ic=IC_MAX, IL=20.0))
        if tt < 18.6: ui.card(["RELAYS RUN BIG LOADS"], "FAN, HORN, FUEL PUMP, LIGHTS...", y=400, px=40, scale=pop_scale(tt, 16.5), sub_px=20)
        if xr and tt > 17.0: Lb(ui, xr, "X-RAY: POWER BOX", 200, -170, "l", (560, 1290))
        if tt > 18.6: ui.card(["SMALL SWITCH,", "BIG CURRENT"], "THIN DASH WIRES, SHORT THICK POWER WIRES", y=400, px=40, scale=pop_scale(tt, 18.6), sub_px=20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

def CARD_Y(t):
    return 400

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
