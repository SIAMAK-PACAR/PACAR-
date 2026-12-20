"""Compose the PACAR PIXEL Short for the Honda Civic Type R K20C1 2.0 turbo inline-4 (2026-12-21).
python3 compose_k20c1.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120] [a b]
Timeline (24 fps, 540 frames = 22.5 s):
  0-1.5 hook | 1.5-6.3 1/160 SUCK, SQUEEZE (close cutaway of cylinder 1) | 6.3-8.3 1/80 BANG, BLOW | 8.3-10.5 1/40 3/4 view
  of all four (block ghosted): FIRING ORDER 1-3-4-2 | 10.5-12.3 1/10 high 3/4: NO EXHAUST MANIFOLD (ports merge in the head)
  | 12.3-13.5 1/4 | 13.5-14.8 REAL SPEED | 14.8-16.8 FLOOR IT (push into the turbo, 7000 rpm)
  16.8-20.8 PACAR hot hatch on the dusk road (x-ray over the front axle) | 20.8-22.5 opening frame (loop)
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
CARDS = [(1.5, 3.9, ["1 SUCK"], "INTAKE VALVES OPEN, AIR IN", 0), (3.9, 6.3, ["2 SQUEEZE"], "INJECTOR SPRAYS FUEL IN", 1),
         (6.3, 7.3, ["3 BANG!"], "FIRE SHOVES THE PISTON", 2), (7.3, 8.3, ["4 BLOW"], "EXHAUST VALVES OPEN", 3),
         (8.3, 10.5, ["1-3-4-2"], "THE ORDER THE CYLINDERS FIRE", 4),
         (10.5, 12.3, ["NO MANIFOLD"], "EXHAUST PORTS MERGE INSIDE THE HEAD", None),
         (12.3, 13.5, ["4 CYLINDERS"], "A BANG EVERY 180 DEGREES", None),
         (13.5, 14.8, ["REAL SPEED"], "4000 RPM = 133 BANGS A SECOND", None),
         (14.8, 16.8, ["FLOOR IT!"], "1 TURBO, UP TO 1.6 BAR BOOST", None)]
CHIPS = ["SUCK", "SQUEEZE", "BANG", "BLOW", "1-3-4-2"]
HOOK = (["HOW DOES A TYPE R", "ENGINE WORK?"], "2.0 TURBO. UP TO 233 BANGS A SECOND")
NOTE = "ENGINE SOUND: SYNTHETIC (INLINE-4, 1-3-4-2 FIRING ORDER). SIMPLIFIED MODEL."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]
def rpm_at(t):
    s = seg_at(t)
    if s[3] is None and t >= 14.8: return 4000 + 3000 * min(1.0, (t - 14.8) / 2.0)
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
    names = list(data["cyl"].keys()) if allcyl else ["C1"]
    sz = 1 if allcyl else 2
    for nm in names:
        c = data["cyl"][nm]; p = c["p"]
        mid = ((c["l"][0] + c["r"][0]) / 2, (c["l"][1] + c["r"][1]) / 2)
        if 360 <= p < 540:
            k = (p - 360) / 180
            flow(d, [c["plen"][:2], c["inouter"][:2], c["inmid"][:2], c["inport"][:2], mid], t, 8 if allcyl else 26, 0.9, AIR, 1.2, seed=f, size=sz)
            dots(d, chamber_pts(c, 10 if allcyl else int(10 + 50 * k), rnd), AIR, sz)
        elif 540 <= p < 720:
            dots(d, chamber_pts(c, 10 if allcyl else 60, rnd), AIR, sz)
            if 600 <= p < 700:
                ix, iy, _ = c["inj"]; cx_, cy_, _ = c["crown"]
                for i in range(6 if allcyl else 30):
                    u = rnd.random(); s = rnd.uniform(-0.25, 0.25) * u
                    tx = (c["l"][0] + c["r"][0]) / 2 * 0.5 + cx_ * 0.5; ty = cy_
                    x = ix + (tx - ix) * u * 0.85 + (c["r"][0] - c["l"][0]) * s; y = iy + (ty - iy) * u * 0.85 + (c["r"][1] - c["l"][1]) * s * 0.3
                    d.rectangle([int(x), int(y), int(x) + sz - 1, int(y) + sz - 1], fill=FUEL[i % 2])
        elif p < 180:
            k = p / 180
            dots(d, chamber_pts(c, int((26 if allcyl else 140) * (1 - 0.6 * k)), rnd), FIRE if k < 0.5 else FIRE[1:], sz)
            if p < 25: sparkle(d, c["plug"][0], c["plug"][1], 3 if allcyl else 6, (255, 255, 255), (255, 230, 120))
        else:
            k = (p - 180) / 180
            dots(d, chamber_pts(c, int((10 if allcyl else 60) * (1 - k)), rnd), EXH)
            flow(d, [mid, c["export"][:2], c["exmerge"][:2], data["outlet"][:2], data["outlet2"][:2], data["turbo_in"][:2], data["turbo"][:2]],
                 t, 10 if allcyl else 30, 1.2, EXH, 1.2, seed=f + 3, size=sz)
    if t >= 8.3:
        T = data["turbo"]; rr = math.hypot(data["turbo_r"][0] - T[0], data["turbo_r"][1] - T[1]) + 1
        for i in range(16):
            a = rnd.uniform(0, 6.28); r = rr * rnd.uniform(0.7, 1.1)
            d.point((int(T[0] + r * math.cos(a)), int(T[1] + r * math.sin(a))), fill=EXH[i % 2])
        if t >= 10.5:   # boost: compressor -> intercooler -> intake plenum
            flow(d, [data["comp_out"][:2], data["boost1"][:2], data["boost2"][:2], data["ic"][:2], data["plen"][:2]],
                 t, 14 if t < 14.8 else 26, 1.3, BOOST, 1.5, seed=f + 5)

def label_for(t, data, ui):
    c = data["cyl"]["C1"]
    def L(pt, s, side=None, ty=None):
        x0, y0 = pt[0] * S, pt[1] * S
        if not (60 < x0 < 920 and 300 < y0 < 1500): return
        x1 = (380 if x0 > 540 else 620) if side is None else side
        y1 = ty if ty is not None else max(640, min(960, y0 + 160 if y0 < 700 else y0 - 160))
        ui.label((x0, y0), (x1, y1), s, 20)
    if 1.9 <= t < 3.9: L(c["ivalve"], "INTAKE VALVE", 640, 720)
    elif 4.4 <= t < 6.3: L(c["inj"], "INJECTOR", 640, 720)
    elif 6.3 <= t < 7.3: L(c["plug"], "SPARK PLUG", 640, 700)
    elif 7.4 <= t < 8.3: L(data["outlet"], "EXHAUST PORT", 420, 720)
    elif 8.8 <= t < 10.5: L(data["crank_front"], "CRANKSHAFT", 620, 1260)
    elif 10.8 <= t < 12.3: L(data["head_side"], "1 EXHAUST OUTLET", 640, 1240)
    elif 15.3 <= t < 16.8: L(data["turbo"], "TURBO", 620, 1240)

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if f in DATA and t >= 1.5: particles(lo, d, t, f, DATA[f], allcyl=t >= 8.3)
    gauge_lo(lo, 207, 404, 24, rpm_at(t) / 8000 if f > 0 else 0, P)
    return lo

def draw_hatch(d, by, t):
    """PACAR pixel hot hatch (original design, no badges), facing right, engine sideways under the bonnet."""
    pts = [(14, by - 6), (16, by - 30), (40, by - 52), (120, by - 56), (168, by - 40), (230, by - 30), (256, by - 22),
           (260, by - 8), (256, by - 2), (14, by - 2)]
    d.polygon([(x, y + 3) for x, y in pts], fill=(0, 0, 0)); d.polygon(pts, fill=(62, 66, 80), outline=(8, 8, 12))
    d.polygon([(48, by - 49), (118, by - 52), (160, by - 39), (150, by - 32), (44, by - 33)], fill=(30, 50, 80), outline=(8, 8, 12))
    d.line([(100, by - 51), (98, by - 33)], fill=(8, 8, 12), width=2)
    d.rectangle([10, by - 62, 40, by - 58], fill=(20, 20, 26)); d.line([(22, by - 58), (24, by - 52)], fill=(20, 20, 26), width=2)  # roof wing
    d.line([(18, by - 13), (254, by - 13)], fill=(200, 20, 20))
    d.rectangle([250, by - 22, 258, by - 18], fill=(255, 240, 200)); d.rectangle([14, by - 28, 19, by - 22], fill=(255, 40, 40))
    for i in range(3): d.line([(260, by - 21), (270, by - 22 - i)], fill=(255, 230, 160))
    for wx in (58, 212):
        d.ellipse([wx - 18, by - 18, wx + 18, by + 18], fill=(12, 12, 16)); d.ellipse([wx - 11, by - 11, wx + 11, by + 11], fill=(30, 30, 36))
        a = t * 30
        for k in range(5): d.line([(wx, by), (wx + 10 * math.cos(a + k * 1.256), by + 10 * math.sin(a + k * 1.256))], fill=(150, 20, 20))

def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 70, hz=262).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 340 + (1 if int(t * 12) % 2 else 0)
    draw_hatch(d, by, t)
    d.rectangle([186, by - 34, 238, by - 14], outline=P["acc"], width=1)          # engine bay
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    c = xray_panel(lo, xr, 160, by - 64, XW=96, tint=(1.3, 0.75, 0.25), frame=(255, 160, 40))
    d = ImageDraw.Draw(lo)
    d.line([(212, by - 64), (212, by - 34)], fill=P["acc"], width=1)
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
                ui.text((540, 1340 if wide else 420), txt, int(64 * max(0.3, pop_scale(tt, t0, 0.12))), P["acc"], anchor="ma")
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=380 if wide else 1130, px=48, scale=pop_scale(tt, a))
                if chip is not None: ui.chips(CHIPS, chip, y=630 if wide else 1340)
        if f in DATA: label_for(tt, DATA[f], ui)
        if f in DATA and 8.5 <= tt < 10.5:          # firing-order call-outs: number pops on the cylinder that fires
            for nm, c in DATA[f]["cyl"].items():
                if c["p"] < 70:
                    k = 1.0 - c["p"] / 70
                    ui.text((c["crown"][0] * S, c["crown"][1] * S - 150), nm[1], int(40 + 30 * k), P["acc2"], anchor="mm")
    else:
        ui.counter("REAL SPEED", 60, 262, 26); ui.counter("3000 RPM", 930, 262, 26, anchor="ra")
        if tt < 18.6:
            ui.card(["306 HP", "FROM 2.0 LITRES"], "CIVIC TYPE R (FK8), REDLINE 7000 RPM", y=360, px=46, scale=pop_scale(tt, 16.8))
        else:
            ui.card(["SIDEWAYS UP FRONT"], "IT DRIVES THE FRONT WHEELS", y=360, px=44, scale=pop_scale(tt, 18.6))
        if xr and tt > 17.4:
            ui.label((xr[0] * S, xr[1] * S), (600, 640), "X-RAY: INLINE-4", 20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else list(range(NF))
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
