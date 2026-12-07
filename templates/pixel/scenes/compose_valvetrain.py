"""Compose the PACAR PIXEL Short: valves, cams and timing chain (2026-12-08, ENGINE PARTS, copper/teal palette).
python3 compose_valvetrain.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120] [a b]
Timeline (24 fps, 540 frames = 22.5 s):
  0-1.5 hook | 1.5-6.3 1/160 LOBE, AIR IN, SHUT | 6.3-8.3 1/80 BANG, EXHAUST | 8.3-10.5 1/40 THE CHAIN | 10.5-12.3 1/10 HALF SPEED
  12.3-13.5 1/4 16 VALVES | 13.5-14.8 REAL SPEED | 14.8-16.8 FLOOR IT | 16.8-20.8 car in the rain (x-ray) | 20.8-22.5 opening frame (loop)
"""
import sys, os, json, glob, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_compose import *
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["parts"]
FPS, NF, NE, CAR0, LOOP0 = 24, 540, 404, 404, 500
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

# (t0, t1, slow-mo label, visual crank deg/s)
SEG = [(0.0, 1.5, None, 0), (1.5, 6.3, "SLOW-MO 1/160", 75), (6.3, 8.3, "SLOW-MO 1/80", 150), (8.3, 10.5, "SLOW-MO 1/40", 300),
       (10.5, 12.3, "SLOW-MO 1/10", 1200), (12.3, 13.5, "SLOW-MO 1/4", 3000), (13.5, 14.8, "REAL SPEED", 12000), (14.8, 16.8, "REAL SPEED", None)]
STEPS = {6.3: "x2", 8.3: "x2", 10.5: "x4", 12.3: "x2.5", 13.5: "REAL!"}
CARDS = [(1.5, 3.4, ["1 LOBE PUSHES"], "THE CAM SHOVES THE VALVE OPEN", 0),
         (3.4, 5.05, ["2 AIR IN"], "PISTON DROPS, AIR RUSHES IN", 1),
         (5.05, 6.3, ["3 SPRING SHUTS"], "THE VALVE SNAPS BACK ON ITS SEAT", 2),
         (6.3, 7.3, ["4 BANG!"], "BOTH VALVES SHUT TIGHT", 3),
         (7.3, 8.3, ["5 EXHAUST"], "THE OTHER CAM OPENS THE WAY OUT", 4),
         (8.3, 10.5, ["THE CHAIN"], "CRANK DRIVES BOTH CAMSHAFTS", None),
         (10.5, 12.3, ["HALF SPEED"], "2 CRANK TURNS = 1 CAM TURN", None),
         (12.3, 13.5, ["16 VALVES"], "4 PER CYLINDER, 2 CAMSHAFTS", None),
         (13.5, 14.8, ["REAL SPEED"], "2000 RPM: EACH VALVE 17x A SECOND", None),
         (14.8, 16.8, ["FLOOR IT!"], "6500 RPM: 54 TIMES A SECOND", None)]
CHIPS = ["LOBE", "AIR IN", "SHUT", "BANG", "EXHAUST"]
HOOK = (["HOW DOES A CAM", "OPEN THE VALVES?"], "6500 RPM = 54 OPENINGS A SECOND")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, SLOW MOTION FOR CLARITY."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]
def crank_rate(t):
    s = seg_at(t)
    if s[3] is None: return 12000 + 27000 * min(1, (t - 14.8) / 2.0)
    return s[3]
def crank_rpm(t): return crank_rate(t) / 6.0

AIR = [(200, 240, 255), (150, 220, 235), (255, 255, 255)]
FIRE = [(255, 255, 220), (255, 220, 80), (255, 150, 30), (255, 90, 20)]
EXH = [(255, 120, 50), (210, 90, 50), (150, 140, 150), (110, 100, 110)]

def chamber_pts(c, n, rnd):
    (lx, ly, _), (rx, ry, _) = c["l"], c["r"]; (cx_, cy_, _), (dx_, dy_, _) = c["crown"], c["deck"]
    mx, my = (lx + rx) / 2, (ly + ry) / 2; ax, ay = dx_ - cx_, dy_ - cy_
    return [(mx + u * ax + v * (rx - lx), my + u * ay + v * (ry - ly)) for u, v in
            ((rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)) for _ in range(n))]

def particles(d, t, f, data):
    rnd = random.Random(f * 7 + 1); c = data["cyl"]["0"]; p = c["p"]
    mid = ((c["l"][0] + c["r"][0]) / 2, (c["l"][1] + c["r"][1]) / 2)
    if c["lin"] > 0.004:                                                  # intake valve open: air in through the port
        k = min(1, c["lin"] / 0.1)
        flow(d, [c["in_out"][:2], c["in_mid"][:2], c["in_port"][:2], c["in_seat"][:2], mid], t, int(10 + 26 * k), 0.9, AIR, 1.2, seed=f, size=2)
    if 360 <= p < 720:
        n = int(10 + 50 * min(1, (p - 360) / 120)) if p < 600 else 60
        dots(d, chamber_pts(c, n, rnd), AIR, 2)
    elif p < 180:                                                         # power stroke: flame (both valves shut)
        k = p / 180; dots(d, chamber_pts(c, int(140 * (1 - 0.6 * k)), rnd), FIRE if k < 0.5 else FIRE[1:], 2)
        if p < 25: sparkle(d, c["plug"][0], c["plug"][1], 6, (255, 255, 255), (255, 230, 120))
    if 180 <= p < 380 or c["lex"] > 0.004:                                # exhaust valve open: gas out
        if p >= 120:
            dots(d, chamber_pts(c, int(60 * max(0.1, 1 - (p - 180) / 200)), rnd), EXH, 2)
        if c["lex"] > 0.004:
            flow(d, [mid, c["ex_seat"][:2], c["ex_port"][:2], c["ex_mid"][:2], c["ex_out"][:2]], t, 30, 1.0, EXH, 1.2, seed=f + 3, size=2)
    if 600 <= p < 612 or (372 <= p < 384):                                # valve lands on its seat: tiny flash
        s = c["in_seat"] if p >= 600 else c["ex_seat"]; sparkle(d, s[0], s[1], 4, (255, 255, 255), P["acc2"])

def L(ui, pt, s, dy=-130):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    if x0 > 540: x1 = max(w + 50, x0 - 230)
    else: x1 = min(x0 + 230, 925 - w)
    y1 = max(560, min(1290, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, data, ui):
    if 1.6 <= t < 2.5: L(ui, data["lobe_in"], "CAM LOBE")
    elif 2.5 <= t < 3.4: L(ui, data["bucket_in"], "BUCKET")
    elif 3.4 <= t < 5.05: L(ui, data["valve_in"], "INTAKE VALVE", 160)
    elif 5.05 <= t < 6.3: L(ui, data["spring_in"], "VALVE SPRING")
    elif 7.3 <= t < 8.3: L(ui, data["valve_ex"], "EXHAUST VALVE", 160)
    elif 8.8 <= t < 10.4: L(ui, data["chain"], "TIMING CHAIN", 120)
    elif 10.7 <= t < 12.3:
        L(ui, data["sk_crank"], "18 TEETH", -330); L(ui, data["sk_in"], "36 TEETH", -60)

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if f in DATA and 1.5 <= t < 8.3: particles(d, t, f, DATA[f])
    gauge_lo(lo, 205, 404, 24, crank_rpm(t) / 7000 if f > 0 else 0, P)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_rainy_city(t, P, 60).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 352 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(44, 58, 62), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 158, by - 6, 96)
    gauge_lo(lo, 205, 404, 24, 2000 / 7000, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 80, 170, 230, 280, 320, 380)] + [car_frame(450)[0].convert("RGB")]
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
        ui.counter("CRANK 0 RPM", 930, 262, 22, anchor="ra")
    elif tt < 16.8:
        s = seg_at(tt)
        ui.counter(s[2], 60, 262, 22)
        r = crank_rpm(tt)
        ui.counter(f"CRANK {int(round(r))} RPM", 930, 262, 22, anchor="ra")
        ui.counter(f"CAM {int(round(r / 2))} RPM", 930, 330, 18, anchor="ra", box=True)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=880 if lines == ["HALF SPEED"] else 400, px=46, scale=pop_scale(tt, a), sub_px=22)
                if chip is not None: ui.chips(CHIPS, chip, y=1340)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 610), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if f in DATA: labels(tt, DATA[f], ui)
    else:                                                           # car scene
        ui.counter("REAL SPEED", 60, 262, 22); ui.counter("CRANK 2000 RPM", 930, 262, 22, anchor="ra")
        ui.card(["CRANK 2 TURNS", "CAM 1 TURN"], "EVERY 4-STROKE PISTON ENGINE", y=380, px=44, scale=pop_scale(tt, 16.8))
        if xr and tt > 17.3: L(ui, xr, "X-RAY: CAMS + CHAIN", -230)
        if tt > 18.6:
            ui.card(["CHAIN JUMPS A TOOTH?"], "VALVES CAN HIT THE PISTONS", y=640, px=34, scale=pop_scale(tt, 18.6), sub_px=22)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
