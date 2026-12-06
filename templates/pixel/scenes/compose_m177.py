"""Compose the PACAR PIXEL Short for the AMG M177 hot-V V8 (2026-12-07).
python3 compose_m177.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120]
Writes out_dir/c0000.png (1080x1920). Timeline (24 fps, 540 frames = 22.5 s):
  0-1.5 hook | 1.5-6.3 1/160 SUCK, SQUEEZE | 6.3-8.3 1/80 BANG, BLOW | 8.3-10.5 1/40 SPIN | 10.5-12.3 1/10 HOT V
  12.3-13.5 1/4 8 CYLINDERS | 13.5-14.8 REAL SPEED | 14.8-16.8 FLOOR IT | 16.8-20.8 car at dusk (x-ray) | 20.8-22.5 opening frame (loop)
"""
import sys, os, json, glob, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_compose import *
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["engine"]
FPS, NF, NE, CAR0, LOOP0 = 24, 540, 404, 404, 500
DATA = {}
for fn in glob.glob(f"{MAIN}/data_main_*.json"):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None, None), (1.5, 6.3, "SLOW-MO 1/160", 2000), (6.3, 8.3, "SLOW-MO 1/80", 2400), (8.3, 10.5, "SLOW-MO 1/40", 2800),
       (10.5, 12.3, "SLOW-MO 1/10", 3200), (12.3, 13.5, "SLOW-MO 1/4", 3600), (13.5, 14.8, "REAL SPEED", 4000), (14.8, 16.8, "REAL SPEED", None)]
STEPS = {6.3: "x2", 8.3: "x2", 10.5: "x4", 12.3: "x2.5", 13.5: "REAL!"}
CARDS = [(1.5, 3.9, ["1 SUCK"], "AIR RUSHES IN", 0), (3.9, 6.3, ["2 SQUEEZE"], "INJECTOR SPRAYS FUEL IN", 1),
         (6.3, 7.3, ["3 BANG!"], "FIRE SHOVES THE PISTON", 2), (7.3, 8.3, ["4 BLOW"], "HOT GAS GOES INTO THE V", 3),
         (8.3, 10.5, ["5 SPIN"], "EXHAUST SPINS THE TURBO", 4), (10.5, 12.3, ["HOT V"], "BOTH TURBOS SIT INSIDE THE V", 4),
         (12.3, 13.5, ["8 CYLINDERS"], "A BANG EVERY 90 DEGREES", None), (13.5, 14.8, ["REAL SPEED"], "4000 RPM = 267 BANGS A SECOND", None),
         (14.8, 16.8, ["FLOOR IT!"], "SHORT HOT PATH = QUICK BOOST", None)]
CHIPS = ["SUCK", "SQUEEZE", "BANG", "BLOW", "SPIN"]
HOOK = (["HOW DOES AMG'S", "HOT-V V8 WORK?"], "4.0 L. 2 TURBOS. A BANG EVERY 90 DEG")
NOTE = "ENGINE SOUND: SYNTHETIC (CROSS-PLANE V8 FIRING ORDER). SIMPLIFIED MODEL."

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]
def rpm_at(t):
    s = seg_at(t)
    if s[3] is None and t >= 14.8: return 4000 + 2800 * (t - 14.8) / 2.0
    return s[3] or 0

AIR = [(200, 235, 255), (140, 200, 255), (255, 255, 255)]
FUEL = [(255, 220, 80), (255, 190, 40)]
FIRE = [(255, 255, 220), (255, 220, 80), (255, 150, 30), (255, 90, 20)]
EXH = [(255, 110, 40), (200, 70, 40), (150, 140, 150), (110, 100, 110)]
BOOST = [(120, 240, 255), (200, 250, 255)]

def chamber_pts(c, n, rnd, fill=1.0):
    (lx, ly, _), (rx, ry, _) = c["l"], c["r"]; (cx_, cy_, _), (dx_, dy_, _) = c["crown"], c["deck"]
    mx, my = (lx + rx) / 2, (ly + ry) / 2
    ax, ay = dx_ - cx_, dy_ - cy_
    pts = []
    for _ in range(n):
        u = rnd.uniform(-0.45, 0.45) * fill + (0.5 - 0.5 * fill) * 0.0; v = rnd.uniform(-0.45, 0.45)
        pts.append((mx + u * ax + v * (rx - lx), my + u * ay + v * (ry - ly)))
    return pts

def particles(lo, d, t, f, data, allcyl):
    rnd = random.Random(f * 7 + 1)
    names = list(data["cyl"].keys()) if allcyl else ["A0"]
    for nm in names:
        c = data["cyl"][nm]; p = c["p"]
        if 360 <= p < 540:                                          # intake: air flows in through the open intake valve
            k = (p - 360) / 180
            flow(d, [c["inouter"][:2], c["inmid"][:2], c["inport"][:2], ((c["l"][0] + c["r"][0]) / 2, (c["l"][1] + c["r"][1]) / 2)],
                 t, 26 if not allcyl else 8, 0.9, AIR, 1.2, seed=f, size=1 if allcyl else 2)
            dots(d, chamber_pts(c, int(10 + 50 * k) if not allcyl else 10, rnd), AIR, 1 if allcyl else 2)
        elif 540 <= p < 720:                                        # compression: same air squeezed, fuel spray late
            dots(d, chamber_pts(c, 60 if not allcyl else 10, rnd), AIR, 1 if allcyl else 2)
            if 600 <= p < 700:
                ix, iy, _ = c["inj"]; cx_, cy_, _ = c["crown"]
                for i in range(30 if not allcyl else 6):
                    u = rnd.random(); s = rnd.uniform(-0.35, 0.35) * u
                    x = ix + (cx_ - ix) * u * 0.8 + (c["r"][0] - c["l"][0]) * s; y = iy + (cy_ - iy) * u * 0.8 + (c["r"][1] - c["l"][1]) * s
                    d.rectangle([int(x), int(y), int(x) + (0 if allcyl else 1), int(y) + (0 if allcyl else 1)], fill=FUEL[i % 2])
        elif p < 180:                                               # power: flame front, spark at the start
            k = p / 180
            n = int((140 if not allcyl else 26) * (1 - 0.6 * k))
            cols = FIRE if k < 0.5 else FIRE[1:]
            dots(d, chamber_pts(c, n, rnd), cols, 1 if allcyl else 2)
            if p < 25: sparkle(d, c["plug"][0], c["plug"][1], 6 if not allcyl else 3, (255, 255, 255), (255, 230, 120))
        else:                                                       # exhaust: hot gas out of the inner (hot-V) port to the turbo
            k = (p - 180) / 180
            dots(d, chamber_pts(c, int((60 if not allcyl else 10) * (1 - k)), rnd), EXH)
            turbo = data["turbo" + nm[0]]
            flow(d, [((c["l"][0] + c["r"][0]) / 2, (c["l"][1] + c["r"][1]) / 2), c["export"][:2], c["exmid"][:2], c["exin"][:2], turbo[:2]],
                 t, 30 if not allcyl else 10, 1.2, EXH, 1.2, seed=f + 3, size=1 if allcyl else 2)
    if t >= 7.6:                                                    # turbos: hot exhaust out of the turbine, boost from compressor
        for b in "AB":
            T = data["turbo" + b]; rr = abs(data["turbo" + b + "_r"][1] - T[1]) + 2
            for i in range(18):
                a = rnd.uniform(0, 6.28); r = rr * rnd.uniform(0.9, 1.3)
                d.point((int(T[0] + r * math.cos(a)), int(T[1] + r * math.sin(a))), fill=EXH[i % 2])
            if t >= 8.6:
                flow(d, [data["comp" + b][:2], (data["comp" + b][0], data["comp" + b][1] - 20)], t, 10, 1.5, BOOST, 2, seed=f + (5 if b == "A" else 9))

def label_for(t, data, ui):
    c = data["cyl"]["A0"]
    def L(pt, s):
        x0, y0 = pt[0] * S, pt[1] * S
        if not (60 < x0 < 920 and 300 < y0 < 1500): return
        x1 = 380 if x0 > 540 else 600; y1 = y0 + 160 if y0 < 700 else y0 - 160; y1 = max(560, min(960, y1))
        ui.label((x0, y0), (x1, y1), s, 20)
    def valve(w):
        (lx, ly, _), (rx, ry, _), (dx, dy, _) = c["l"], c["r"], c["deck"]; k = w / 0.73
        return (dx + (rx - lx) * k, dy + (ry - ly) * k)
    if 1.9 <= t < 3.9: L(valve(0.22), "INTAKE VALVE")
    elif 4.4 <= t < 6.3: L(c["inj"], "INJECTOR")
    elif 6.3 <= t < 7.3: L(c["plug"], "SPARK PLUG")
    elif 7.4 <= t < 8.3: L(c["export"], "EXHAUST PORT")
    elif 8.6 <= t < 10.5: L(data["turboA"], "TURBO")
    elif 10.6 <= t < 12.3:
        L(data["turboB"], "TURBO IN THE V")

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    eng = Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA")
    if t >= 14.8:                                                  # climax: warm glow behind the engine
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    lo.alpha_composite(eng)
    d = ImageDraw.Draw(lo)
    if f in DATA and t >= 1.5: particles(lo, d, t, f, DATA[f], allcyl=t >= 8.3)
    gauge_lo(lo, 207, 340, 24, rpm_at(t) / 8000 if f > 0 else 0, P)
    return lo

def car_frame(f):
    t = f / FPS; tc = t - CAR0 / FPS
    lo = bg_dusk_road(t, P, 60).convert("RGBA"); d = ImageDraw.Draw(lo)
    # PACAR pixel sedan (original design), facing right, slight bounce
    by = 322 + (1 if int(t * 12) % 2 else 0)
    body = [(14, by - 6), (20, by - 22), (70, by - 26), (98, by - 46), (160, by - 48), (196, by - 30), (250, by - 24), (258, by - 12), (256, by - 2), (14, by - 2)]
    d.polygon([(x, y + 3) for x, y in body], fill=(0, 0, 0))
    d.polygon(body, fill=(50, 54, 66), outline=(8, 8, 12))
    d.polygon([(104, by - 43), (158, by - 45), (184, by - 30), (96, by - 30)], fill=(30, 50, 80), outline=(8, 8, 12))
    d.line([(140, by - 44), (138, by - 30)], fill=(8, 8, 12), width=2)
    d.line([(22, by - 16), (250, by - 16)], fill=(255, 140, 20))
    d.rectangle([248, by - 22, 256, by - 18], fill=(255, 240, 200))                   # headlight
    for i in range(14): d.line([(258, by - 21 + i * 0), (258 + 12 + i, by - 22 - i // 3)], fill=(255, 230, 160)) if i < 3 else None
    d.rectangle([14, by - 22, 18, by - 16], fill=(255, 40, 40))                       # tail light
    for wx in (60, 214):
        d.ellipse([wx - 18, by - 18, wx + 18, by + 18], fill=(12, 12, 16)); d.ellipse([wx - 10, by - 10, wx + 10, by + 10], fill=(120, 124, 136))
        a = t * 30
        for k in range(5): d.line([(wx, by), (wx + 9 * math.cos(a + k * 1.256), by + 9 * math.sin(a + k * 1.256))], fill=(60, 62, 70))
    # x-ray panel over the front
    xr = Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA")
    bb = xr.getbbox() or (0, 0, W, H); xr = xr.crop(bb)
    XW = 92; sc = XW / xr.width; xr = xr.resize((XW, max(1, int(xr.height * sc))), Image.BOX)
    a = np.asarray(xr).astype(np.float32); lum = a[..., :3].mean(-1, keepdims=True) / 255
    tint = np.concatenate([np.clip(0.55 * a[..., :3] + 0.45 * (lum * np.array([1.3, 0.75, 0.25]) * 255 + 30), 0, 255), a[..., 3:4]], -1).astype(np.uint8)
    xr = Image.fromarray(tint, "RGBA")
    px0, py0 = 160, by - 20 - xr.height + 22
    panel = Image.new("RGBA", lo.size, (0, 0, 0, 0)); pd = ImageDraw.Draw(panel)
    pd.rectangle([px0 - 4, py0 - 4, px0 + XW + 4, py0 + xr.height + 2], fill=(10, 20, 40, 220), outline=(80, 200, 255, 255))
    for gx in range(px0, px0 + XW + 2, 6): pd.line([(gx, py0 - 3), (gx, py0 + xr.height + 1)], fill=(40, 90, 140, 160))
    lo.alpha_composite(panel); lo.alpha_composite(xr, (px0, py0))
    gauge_lo(lo, 207, 340 - 140, 24, 3000 / 8000, P) if False else None
    return lo, (px0 + XW // 2, py0 + xr.height // 2)

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 150, 250, 330, 390)] + [car_frame(450)[0].convert("RGB")]
        PAL = build_palette(ims, 46)
    return PAL

def compose(f):
    t = f / FPS
    if f >= LOOP0: f_src = 0
    else: f_src = f
    if f_src < NE:
        lo = engine_frame(f_src); xr = None
    else:
        lo, xr = car_frame(f_src)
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
        ui.card(HOOK[0], HOOK[1], y=380, px=52)
        ui.counter("0 RPM", 930, 262, 28, anchor="ra")
    elif tt < 16.8:
        s = seg_at(tt)
        ui.counter(s[2], 60, 262, 26)
        ui.counter(f"{int(round(rpm_at(tt) / 10) * 10)} RPM", 930, 262, 26, anchor="ra")
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 330), txt, int(64 * max(0.3, sc)), P["acc"], anchor="ma")
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=1010, px=48, scale=pop_scale(tt, a))
                if chip is not None: ui.chips(CHIPS, chip, y=1218)
        if f in DATA: label_for(tt, DATA[f], ui)
    else:                                                           # car scene
        ui.counter("REAL SPEED", 60, 262, 26); ui.counter("3000 RPM", 930, 262, 26, anchor="ra")
        ui.card(["476-510 PS", "FROM 4.0 LITRES"], "MERCEDES-AMG C63 (W205), M177 V8", y=360, px=46, scale=pop_scale(tt, 16.8))
        if xr and tt > 17.4:
            ui.label((xr[0] * S, xr[1] * S), (420, 960), "X-RAY: HOT-V V8", 20)
        if tt > 18.4:
            ui.card(["TURBOS IN THE V"], "SHORT EXHAUST PATH, QUICK RESPONSE", y=650, px=34, scale=pop_scale(tt, 18.4), sub_px=20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 5:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
