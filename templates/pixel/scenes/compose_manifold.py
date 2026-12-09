"""Compose the PACAR PIXEL Short: the exhaust manifold (2026-12-10, EXHAUST & FUEL, ember palette).
python3 compose_manifold.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120] [a b]
Timeline (24 fps, 540 frames = 22.5 s):
  0-1.5 hook | 1.5-6.3 1/160 BANG, VALVE OPENS, PUSH OUT (cyl 1 front cutaway) | 6.3-8.3 1/80 TAKE TURNS (3/4)
  8.3-10.5 1/40 4 INTO 1 (side) | 10.5-12.3 1/10 ONE PIPE OUT (lambda) | 12.3-13.5 1/4 GETTING HOT | 13.5-14.8 REAL SPEED
  14.8-16.8 FLOOR IT (glow) | 16.8-20.8 car on a dusk road (x-ray) | 20.8-22.5 opening frame (loop)
"""
import sys, os, json, glob, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_compose import *
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["exhaust"]
FPS, NF, NE, CAR0, LOOP0 = 24, 540, 404, 404, 500
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

# (t0, t1, slow-mo label, visual crank deg/s)
SEG = [(0.0, 1.5, None, 0), (1.5, 6.3, "SLOW-MO 1/160", 75), (6.3, 8.3, "SLOW-MO 1/80", 150), (8.3, 10.5, "SLOW-MO 1/40", 300),
       (10.5, 12.3, "SLOW-MO 1/10", 1200), (12.3, 13.5, "SLOW-MO 1/4", 3000), (13.5, 14.8, "REAL SPEED", 12000), (14.8, 16.8, "REAL SPEED", None)]
STEPS = {6.3: "x2", 8.3: "x2", 10.5: "x4", 12.3: "x2.5", 13.5: "REAL!"}
CARDS = [(1.5, 3.2, ["1 BANG!"], "FIRE SHOVES THE PISTON DOWN", 0),
         (3.2, 4.6, ["2 VALVE OPENS"], "HOT GAS BLASTS INTO THE PORT", 1),
         (4.6, 6.3, ["3 PUSH OUT"], "THE PISTON SWEEPS THE REST OUT", 2),
         (6.3, 8.3, ["4 TAKE TURNS"], "FIRING ORDER 1-3-4-2", 3),
         (8.3, 10.5, ["5 FOUR INTO ONE"], "EVERY RUNNER MEETS HERE", 4),
         (10.5, 12.3, ["ONE PIPE OUT"], "ON TO THE CATALYST", None),
         (12.3, 13.5, ["GETTING HOT"], "EXHAUST GAS CAN PASS 800°C", None),
         (13.5, 14.8, ["REAL SPEED"], "2000 RPM: 67 PULSES A SECOND", None),
         (14.8, 16.8, ["FLOOR IT!"], "6000 RPM: 200 PULSES A SECOND", None)]
CHIPS = ["BANG", "OPEN", "PUSH", "TURNS", "4 INTO 1"]
HOOK = (["WHAT DOES AN", "EXHAUST MANIFOLD", "DO?"], "4 CYLINDERS. 1 PIPE. 200 PULSES/S")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, SLOW MOTION; HEAT GLOW EXAGGERATED."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]
def crank_rate(t):
    s = seg_at(t)
    if s[3] is None: return 12000 + 24000 * min(1, (t - 14.8) / 2.0)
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

COLS = [[(255, 255, 230), (255, 220, 90), (255, 150, 40)], [(255, 200, 80), (255, 120, 40), (230, 80, 40)],
        [(255, 170, 60), (220, 90, 50), (170, 120, 120)], [(255, 230, 150), (255, 110, 40), (200, 70, 50)]]
def particles(d, t, f, data, slow):
    rnd = random.Random(f * 7 + 1)
    for k in range(4):
        c = data["cyl"][str(k)]; p = c["p"]; path = [tuple(q) for q in c["path"]]
        if k == 0 and slow:                                           # chamber of the cut-open cylinder 1
            if p >= 690 or p < 25:
                dots(d, chamber_pts(c, 70, rnd), [(120, 160, 200), (200, 220, 240)], 2)
            if p < 25: sparkle(d, c["plug"][0], c["plug"][1], 6, (255, 255, 255), (255, 230, 120))
            elif p < 360:
                n = int(150 * (1 - 0.55 * min(1, p / 180))) if p < 180 else int(70 * max(0.05, 1 - (p - 180) / 170))
                dots(d, chamber_pts(c, n, rnd), FIRE if p < 90 else EXH, 2)
        if c["lex"] > 0.003 or (150 <= p < 520):
            # pulse = burst of hot gas leaving while the valve is open, then coasting down the runner/collector/downpipe
            age = (p - 150) / 360.0                                   # 0 at valve opening, ~0.55 at closing
            if age < 0 or age > 1.0: continue
            n = int(60 if slow else 70)
            for i in range(n):
                u0 = rnd.random()
                head = min(1.0, age * 1.9)                            # front of the pulse travels down the pipe
                tail = max(0.0, age * 1.9 - 0.75) if c["lex"] < 0.003 else 0.0
                u = tail + (head - tail) * u0
                x, y = along(path, u)
                cool = u * 0.8 + age * 0.3
                col = COLS[k][0] if cool < 0.35 else (COLS[k][1] if cool < 0.75 else COLS[k][2])
                dd = 2
                px_, py_ = int(round(x + rnd.uniform(-1.6, 1.6))), int(round(y + rnd.uniform(-1.6, 1.6)))
                d.rectangle([px_, py_, px_ + dd - 1, py_ + dd - 1], fill=col)

def heat_glow(lo, data):
    """soft dithered glow around the collector when the manifold is hot"""
    h = data["heat"]
    if h < 0.3: return
    from pixel_compose import _disc_dither
    rgb = lo.convert("RGB"); x, y = data["coll"]
    for r, kk in ((46, 0.10), (30, 0.18)):
        _disc_dither(rgb, x, y - 20, r * (0.6 + 0.4 * h), lerp((40, 10, 10), P["glow"], kk * h))
    return rgb

def L(ui, pt, s, dy=-130):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    if x0 > 540: x1 = max(w + 50, x0 - 230)
    else: x1 = min(x0 + 230, 925 - w)
    y1 = max(560, min(1290, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, data, ui):
    if 1.7 <= t < 3.2: L(ui, data["piston"], "PISTON", 120)
    elif 3.3 <= t < 4.6: L(ui, data["valve_ex"], "EXHAUST VALVE", -160)
    elif 4.7 <= t < 6.3: L(ui, data["cyl"]["0"]["runner"], "RUNNER", 140)
    elif 6.6 <= t < 8.3: L(ui, data["flange"], "HEAD FLANGE", -140)
    elif 9.0 <= t < 10.5: L(ui, data["coll"], "COLLECTOR", 120)
    elif 10.6 <= t < 12.3:
        L(ui, data["lambda"], "LAMBDA SENSOR", -150); L(ui, data["down"], "TO THE CAT", 60)

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    if f in DATA:
        g = heat_glow(lo, DATA[f])
        if g is not None: lo = g.convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if f in DATA and 1.5 <= t < 16.8: particles(d, t, f, DATA[f], t < 6.3)
    gauge_lo(lo, 205, 404, 24, crank_rpm(t) / 7000 if f > 0 else 0, P)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 60, hz=250).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 352 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(58, 40, 44), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 150, by - 6, 100, tint=(1.0, 0.45, 0.25), frame=(255, 110, 60))
    gauge_lo(lo, 205, 404, 24, 2000 / 7000, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 80, 170, 230, 280, 320, 380, 398)] + [car_frame(450)[0].convert("RGB")]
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
        ui.card(HOOK[0], HOOK[1], y=330, px=46)
        ui.counter("0 RPM", 930, 262, 22, anchor="ra")
    elif tt < 16.8:
        s = seg_at(tt)
        ui.counter(s[2], 60, 262, 22)
        r = crank_rpm(tt)
        ui.counter(f"{int(round(r))} RPM", 930, 262, 22, anchor="ra")
        ui.counter(f"{int(round(r / 30))} PULSES/S", 930, 330, 18, anchor="ra", box=True)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=400, px=46, scale=pop_scale(tt, a), sub_px=22)
                if chip is not None: ui.chips(CHIPS, chip, y=1340)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 610), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if f in DATA: labels(tt, DATA[f], ui)
    else:                                                           # car scene
        ui.counter("REAL SPEED", 60, 262, 22); ui.counter("2000 RPM", 930, 262, 22, anchor="ra")
        ui.card(["EVERY EXHAUST PULSE", "STARTS HERE"], "ALL 4 CYLINDERS, ONE MANIFOLD", y=380, px=40, scale=pop_scale(tt, 16.8))
        if xr and tt > 17.3: L(ui, xr, "X-RAY: EXHAUST MANIFOLD", -230)
        if tt > 18.6:
            ui.card(["TICKING WHEN COLD?"], "CAN BE A LEAKING MANIFOLD", y=640, px=34, scale=pop_scale(tt, 18.6), sub_px=22)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
