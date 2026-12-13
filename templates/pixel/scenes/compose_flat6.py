"""Compose the PACAR PIXEL Short for the Porsche 911 (992) 3.0 twin-turbo flat-six (2026-12-14).
python3 compose_flat6.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120] [a b]
Timeline (24 fps, 540 frames = 22.5 s):
  0-1.5 hook | 1.5-6.3 1/160 SUCK, SQUEEZE (close cutaway of cylinder 1) | 6.3-8.3 1/80 BANG, BLOW | 8.3-10.5 1/40 front view:
  BOXER PUNCH | 10.5-12.3 1/10 3/4 view FLAT & LOW | 12.3-13.5 1/4 6 CYLINDERS | 13.5-14.8 REAL SPEED | 14.8-16.8 FLOOR IT (turbo)
  16.8-20.8 rear-engined PACAR coupe in a rainy city (x-ray behind the rear axle) | 20.8-22.5 opening frame (loop)
"""
import sys, os, json, glob, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_compose import *
from pixel_compose import _disc_dither
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["engine"]
FPS, NF, NE, CAR0, LOOP0 = 24, 540, 404, 404, 500
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None, None), (1.5, 6.3, "SLOW-MO 1/160", 2000), (6.3, 8.3, "SLOW-MO 1/80", 2400), (8.3, 10.5, "SLOW-MO 1/40", 2800),
       (10.5, 12.3, "SLOW-MO 1/10", 3200), (12.3, 13.5, "SLOW-MO 1/4", 3600), (13.5, 14.8, "REAL SPEED", 4000), (14.8, 16.8, "REAL SPEED", None)]
STEPS = {6.3: "x2", 8.3: "x2", 10.5: "x4", 12.3: "x2.5", 13.5: "REAL!"}
CARDS = [(1.5, 3.9, ["1 SUCK"], "AIR RUSHES IN FROM ABOVE", 0), (3.9, 6.3, ["2 SQUEEZE"], "INJECTOR SPRAYS FUEL IN", 1),
         (6.3, 7.3, ["3 BANG!"], "FIRE SHOVES THE PISTON", 2), (7.3, 8.3, ["4 BLOW"], "HOT GAS OUT UNDERNEATH", 3),
         (8.3, 10.5, ["BOXER PUNCH"], "OPPOSITE PISTONS MOVE OUT TOGETHER", 4),
         (10.5, 12.3, ["FLAT + LOW"], "3 CYLINDERS ON EACH SIDE", None),
         (12.3, 13.5, ["6 CYLINDERS"], "A BANG EVERY 120 DEGREES", None),
         (13.5, 14.8, ["REAL SPEED"], "4000 RPM = 200 BANGS A SECOND", None),
         (14.8, 16.8, ["FLOOR IT!"], "2 TURBOS, UP TO 1.2 BAR BOOST", None)]
CHIPS = ["SUCK", "SQUEEZE", "BANG", "BLOW", "PUNCH"]
HOOK = (["HOW DOES A 911", "FLAT-SIX WORK?"], "6 PISTONS. UP TO 375 BANGS A SECOND")
NOTE = "ENGINE SOUND: SYNTHETIC (FLAT-6, 1-6-2-4-3-5 FIRING ORDER). SIMPLIFIED MODEL."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]
def rpm_at(t):
    s = seg_at(t)
    if s[3] is None and t >= 14.8: return 4000 + 3200 * min(1.0, (t - 14.8) / 2.0)
    return s[3] or 0

AIR = [(200, 235, 255), (140, 200, 255), (255, 255, 255)]
FUEL = [(255, 220, 80), (255, 190, 40)]
FIRE = [(255, 255, 220), (255, 220, 80), (255, 150, 30), (255, 90, 20)]
EXH = [(255, 110, 40), (200, 70, 40), (150, 140, 150), (110, 100, 110)]
BOOST = [(120, 240, 255), (200, 250, 255)]

def chamber_pts(c, n, rnd):
    (lx, ly, _), (rx, ry, _) = c["l"], c["r"]; (cx_, cy_, _), (dx_, dy_, _) = c["crown"], c["deck"]
    mx, my = (lx + rx) / 2, (ly + ry) / 2; ax, ay = dx_ - cx_, dy_ - cy_
    return [(mx + u * ax + v * (rx - lx), my + u * ay + v * (ry - ly)) for u, v in
            ((rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)) for _ in range(n))]

def particles(lo, d, t, f, data, allcyl):
    rnd = random.Random(f * 7 + 1)
    names = list(data["cyl"].keys()) if allcyl else ["L0"]
    sz = 1 if allcyl else 2
    for nm in names:
        c = data["cyl"][nm]; p = c["p"]
        mid = ((c["l"][0] + c["r"][0]) / 2, (c["l"][1] + c["r"][1]) / 2)
        if 360 <= p < 540:
            k = (p - 360) / 180
            flow(d, [c["inouter"][:2], c["inmid"][:2], c["inport"][:2], mid], t, 8 if allcyl else 26, 0.9, AIR, 1.2, seed=f, size=sz)
            dots(d, chamber_pts(c, 10 if allcyl else int(10 + 50 * k), rnd), AIR, sz)
        elif 540 <= p < 720:
            dots(d, chamber_pts(c, 10 if allcyl else 60, rnd), AIR, sz)
            if 600 <= p < 700:
                ix, iy, _ = c["inj"]; cx_, cy_, _ = c["crown"]
                for i in range(6 if allcyl else 30):
                    u = rnd.random(); s = rnd.uniform(-0.35, 0.35) * u
                    x = ix + (cx_ - ix) * u * 0.8 + (c["r"][0] - c["l"][0]) * s; y = iy + (cy_ - iy) * u * 0.8 + (c["r"][1] - c["l"][1]) * s
                    d.rectangle([int(x), int(y), int(x) + sz - 1, int(y) + sz - 1], fill=FUEL[i % 2])
        elif p < 180:
            k = p / 180
            dots(d, chamber_pts(c, int((26 if allcyl else 140) * (1 - 0.6 * k)), rnd), FIRE if k < 0.5 else FIRE[1:], sz)
            if p < 25: sparkle(d, c["plug"][0], c["plug"][1], 3 if allcyl else 6, (255, 255, 255), (255, 230, 120))
        else:
            k = (p - 180) / 180
            dots(d, chamber_pts(c, int((10 if allcyl else 60) * (1 - k)), rnd), EXH)
            b = nm[0]
            flow(d, [mid, c["export"][:2], c["exmid"][:2], c["exin"][:2], data["log" + b][:2], data["turbo" + b][:2]],
                 t, 10 if allcyl else 30, 1.2, EXH, 1.2, seed=f + 3, size=sz)
    if t >= 8.3:
        for b in "LR":
            T = data["turbo" + b]; rr = abs(data["turbo" + b + "_r"][1] - T[1]) + 2
            for i in range(14):
                a = rnd.uniform(0, 6.28); r = rr * rnd.uniform(0.9, 1.3)
                d.point((int(T[0] + r * math.cos(a)), int(T[1] + r * math.sin(a))), fill=EXH[i % 2])
            if t >= 10.5:   # boost: compressor -> intercooler above the engine
                flow(d, [data["comp" + b][:2], data["ic" + b][:2]], t, 10, 1.3, BOOST, 1.5, seed=f + (5 if b == "L" else 9))

def label_for(t, data, ui):
    c = data["cyl"]["L0"]
    def L(pt, s, side=None):
        x0, y0 = pt[0] * S, pt[1] * S
        if not (60 < x0 < 920 and 300 < y0 < 1500): return
        x1 = (380 if x0 > 540 else 600) if side is None else side
        y1 = y0 + 160 if y0 < 700 else y0 - 160; y1 = max(560, min(960, y1))
        ui.label((x0, y0), (x1, y1), s, 20)
    if 1.9 <= t < 3.9: L(c["ivalve"], "INTAKE VALVE")
    elif 4.4 <= t < 6.3: L(c["inj"], "INJECTOR")
    elif 6.3 <= t < 7.3: L(c["plug"], "SPARK PLUG")
    elif 7.4 <= t < 8.3: L(c["export"], "EXHAUST PORT")
    elif 8.8 <= t < 10.5: L(data["crank_front"], "CRANKSHAFT", 600)
    elif 10.8 <= t < 12.3: L(data["icL"], "INTERCOOLERS")
    elif 15.4 <= t < 16.8: L(data["turboR"], "TURBO", 600)

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if f in DATA and t >= 1.5: particles(lo, d, t, f, DATA[f], allcyl=t >= 8.3)
    gauge_lo(lo, 207, 404, 24, rpm_at(t) / 8000 if f > 0 else 0, P)
    return lo

def draw_coupe(d, by, t):
    """PACAR pixel coupe (original design, no badges), facing right, engine behind the rear axle."""
    pts = [(12, by - 6), (12, by - 24), (34, by - 32), (88, by - 52), (128, by - 56), (160, by - 46), (196, by - 30),
           (248, by - 24), (258, by - 12), (256, by - 2), (12, by - 2)]
    d.polygon([(x, y + 3) for x, y in pts], fill=(0, 0, 0)); d.polygon(pts, fill=(70, 72, 84), outline=(8, 8, 12))
    d.polygon([(92, by - 49), (127, by - 53), (156, by - 44), (146, by - 34), (86, by - 36)], fill=(30, 50, 80), outline=(8, 8, 12))
    d.line([(124, by - 52), (122, by - 35)], fill=(8, 8, 12), width=2)
    d.line([(16, by - 14), (250, by - 14)], fill=P["acc"])
    d.line([(14, by - 26), (34, by - 30)], fill=(8, 8, 12), width=2)                                # rear lid edge
    for gx in range(18, 36, 4): d.line([(gx, by - 28), (gx + 2, by - 24)], fill=(30, 30, 38))     # engine-lid grille
    d.rectangle([248, by - 22, 256, by - 18], fill=(255, 240, 200)); d.rectangle([12, by - 22, 16, by - 17], fill=(255, 40, 40))
    for i in range(3): d.line([(258, by - 21), (270, by - 22 - i)], fill=(255, 230, 160))
    for wx in (62, 212):
        d.ellipse([wx - 17, by - 17, wx + 17, by + 17], fill=(12, 12, 16)); d.ellipse([wx - 10, by - 10, wx + 10, by + 10], fill=(120, 124, 136))
        a = t * 30
        for k in range(5): d.line([(wx, by), (wx + 9 * math.cos(a + k * 1.256), by + 9 * math.sin(a + k * 1.256))], fill=(60, 62, 70))

def car_frame(f):
    t = f / FPS
    lo = bg_rainy_city(t, P, 70, hz=280).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 336 + (1 if int(t * 12) % 2 else 0)
    draw_coupe(d, by, t)
    # engine position glow behind the rear axle (x 16..46) + x-ray panel above it
    d.rectangle([17, by - 22, 45, by - 6], outline=P["acc"], width=1)
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    c = xray_panel(lo, xr, 14, by - 70, XW=74, tint=(1.3, 0.75, 0.25), frame=(255, 160, 40))
    d = ImageDraw.Draw(lo)
    d.line([(31, by - 70), (31, by - 22)], fill=P["acc"], width=1)
    return lo, c

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 150, 170, 230, 290, 330, 390)] + [car_frame(450)[0].convert("RGB")]
        sw = Image.new("RGB", (W, H), (0, 0, 0)); sd = ImageDraw.Draw(sw)
        for i, col in enumerate(FIRE + AIR + EXH[:2] + BOOST + FUEL): sd.rectangle([0, i * 30, W, i * 30 + 29], fill=col)
        PAL = build_palette(ims + [sw], 48)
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
    wide = tt >= 8.3
    if tt < 1.5:
        ui.card(HOOK[0], HOOK[1], y=380, px=52)
        ui.counter("0 RPM", 930, 262, 28, anchor="ra")
    elif tt < 16.8:
        s = seg_at(tt)
        ui.counter(s[2], 60, 262, 26)
        ui.counter(f"{int(round(rpm_at(tt) / 10) * 10)} RPM", 930, 262, 26, anchor="ra")
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                ui.text((540, 1330 if wide else 330), txt, int(64 * max(0.3, pop_scale(tt, t0, 0.12))), P["acc"], anchor="ma")
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=350 if wide else 1010, px=48, scale=pop_scale(tt, a))
                if chip is not None: ui.chips(CHIPS, chip, y=600 if wide else 1218)
        if f in DATA: label_for(tt, DATA[f], ui)
    else:
        ui.counter("REAL SPEED", 60, 262, 26); ui.counter("3000 RPM", 930, 262, 26, anchor="ra")
        if tt < 18.6:
            ui.card(["450 PS", "FROM 3.0 LITRES"], "PORSCHE 911 CARRERA S (992.1)", y=360, px=46, scale=pop_scale(tt, 16.8))
        else:
            ui.card(["ENGINE OUT BACK"], "BEHIND THE REAR AXLE, LOW AND FLAT", y=360, px=44, scale=pop_scale(tt, 18.6))
        if xr and tt > 17.4:
            ui.label((xr[0] * S, xr[1] * S), (440, 720), "X-RAY: FLAT-SIX", 20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else list(range(NF))
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
