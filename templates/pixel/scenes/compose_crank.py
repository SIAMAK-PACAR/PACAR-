"""Compose the PACAR PIXEL Short: crankshaft + counterweights (2026-12-22, ENGINE PARTS, copper/teal).
python3 compose_crank.py <main_dir> <xray_dir> <out_dir> [frames | all] [a b]
24 fps, 528 frames = 22 s: 0 hook | 1.5 1/160 PUSH | 3.6 1/80 PULL | 5.5 BALANCE | 7.4 1/40 TAKE TURNS | 9.4 OIL | 11.4 1/20 NO WEIGHTS?
| 13 REAL SPEED 3000 rpm | 14.2 FLOOR IT to 6000 | 16.2 car (rainy city, x-ray) | 20.2 opening frame (loop).
Force: F = m r w^2 for 1 kg on the 46.4 mm crankpin circle = 467 kgf at 3000 rpm, 1868 kgf at 6000 rpm.
Particles and force arrows go on an RGBA layer AFTER quantise (bright colours survive).
"""
import sys, os, json, glob, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
MAIN, XRAY, OUT = sys.argv[1:4]; ARGS = sys.argv[4:]; sys.argv = ["x"]
import crank_scene as C
os.makedirs(OUT, exist_ok=True)
P = PALETTES["parts"]; FPS, NF, CAR0, LOOP0 = 24, 528, 389, 485
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")): DATA.update({int(k): v for k, v in json.load(open(fn)).items()})
SPEED = [(0, 1.5, None), (1.5, 3.6, "SLOW-MO 1/160"), (3.6, 7.4, "SLOW-MO 1/80"), (7.4, 11.4, "SLOW-MO 1/40"), (11.4, 13.0, "SLOW-MO 1/20"), (13.0, 99, "REAL SPEED")]
STEPS = {3.6: "x2", 7.4: "x2", 11.4: "x2", 13.0: "REAL!"}
CARDS = [(1.5, 3.6, "1 PUSH", "FIRE SHOVES THE OFFSET CRANKPIN", 0), (3.6, 5.5, "2 PULL", "THE SPINNING PIN PULLS OUTWARD", 1),
         (5.5, 7.4, "3 BALANCE", "THE COUNTERWEIGHT PULLS BACK", 2), (7.4, 9.4, "4 TAKE TURNS", "A PUSH EVERY HALF TURN: 1-3-4-2", 3),
         (9.4, 11.4, "5 OIL", "DRILLED HOLES FEED EVERY PIN", 4), (11.4, 13.0, "NO WEIGHTS?", "THE MAIN BEARINGS TAKE THE PULL", None),
         (13.0, 14.2, "REAL SPEED", "3000 RPM = 50 TURNS A SECOND", None), (14.2, C.END, "FLOOR IT!", "2x THE RPM = 4x THE PULL", None)]
CHIPS = ["PUSH", "PULL", "BALANCE", "TURNS", "OIL"]
HOOK = (["HOW DOES A", "CRANKSHAFT WORK?"], "6000 RPM: 1 KG PULLS LIKE 1.9 TONNES")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED CUTAWAY MODEL, SLOW MOTION."
FIRE = [(255, 255, 220), (255, 220, 80), (255, 150, 30), (255, 90, 20)]; EXH = [(150, 140, 150), (110, 100, 110)]
MIX = [(200, 240, 255), (150, 220, 235), (255, 240, 140)]; OIL = [(255, 206, 60), (240, 160, 40), (255, 238, 140)]
RED, CYAN = (255, 60, 50), (70, 235, 255)

def arrow(d, a, b, col, w=5, head=11):
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); ln = math.dist(a, b)
    if ln < 6: return
    head = min(head, ln * .7); nb = (b[0] - head * .8 * math.cos(ang), b[1] - head * .8 * math.sin(ang))
    tri = lambda g: [(b[0] + g * math.cos(ang), b[1] + g * math.sin(ang))] + [(b[0] - (head + g) * math.cos(ang + s), b[1] - (head + g) * math.sin(ang + s)) for s in (.62, -.62)]
    d.line([a, nb], fill=(0, 0, 0, 255), width=w + 4); d.polygon(tri(3), fill=(0, 0, 0, 255))
    d.line([a, nb], fill=(*col, 255), width=w); d.polygon(tri(0), fill=(*col, 255))
def mixp(a, b, k): return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)

def particles(d, t, f, D):
    rnd = random.Random(f * 7 + 1); cy = D["cyl"]; c1 = cy["1"]
    if t < C.CUT1:                                          # chamber of cylinder 1
        p = c1["p"]; n, cols = (90, FIRE) if p < 180 else (45, EXH) if p < 360 else (45, MIX)
        if p < 180: n = int(170 * (1 - .5 * p / 180)); cols = FIRE if p < 90 else FIRE[1:]
        for _ in range(n):
            u, v = rnd.random(), rnd.uniform(.06, .94); x, y = mixp(mixp(c1["cl"], c1["cr"], u), mixp(c1["rl"], c1["rr"], u), v)
            dots(d, [(x, y)], [rnd.choice(cols)], 2)
        if t < 3.6 and p < 175: arrow(d, mixp(c1["wp"], c1["pin"], .22), mixp(c1["wp"], c1["pin"], .80), P["acc2"], 5, 12)
        if 3.6 <= t:
            k = min(1, (t - 3.6) / .25); arrow(d, c1["pin"], mixp(c1["pin"], c1["pout"], k), RED, 7, 15)
        if 5.5 <= t:
            k = min(1, (t - 5.5) / .25); arrow(d, c1["cw"], mixp(c1["cw"], c1["cout"], k), CYAN, 7, 15)
        return
    if t < 9.4 or t >= 13.0:                                # firing bursts above the crowns
        for n, c in cy.items():
            q = c["p"]
            if t >= 13.0: q = 40 if (f + int(n)) % 2 else 999
            if q < 150:
                s = 1 - q / 170
                for _ in range(int(46 * s)):
                    u, v = rnd.random(), rnd.random() ** 1.5 * (.4 + .6 * s); a = mixp(c["cl"], c["cr"], u); dx, dy = c["up"][0] - c["crown"][0], c["up"][1] - c["crown"][1]
                    dots(d, [(a[0] + dx * v, a[1] + dy * v)], [rnd.choice(FIRE)], 2)
    if 9.4 <= t < 11.4:                                     # oil: gallery -> main bearing -> drilled web -> pin -> film
        for n in ("1", "2"):
            path = cy[n]["oil"]
            d.line([tuple(p) for p in path[1:5]], fill=(20, 26, 28, 255), width=5, joint="curve")
            flow(d, path[:5], t, 60, 1.1, [(*c, 255) for c in OIL], .8, seed=3, size=2)
            x, y = path[4]
            for i in range(14):                             # film flung off the big end
                g = rnd.uniform(0, 6.283); r = rnd.uniform(4, 24); dots(d, [(x + r * .5 * math.cos(g), y + r * math.sin(g))], OIL, 1)
        for m in D["main"][:3]:
            dots(d, [(m[0] + rnd.uniform(-17, 17), m[1] + rnd.choice((-1, 1)) * rnd.uniform(38, 44)) for _ in range(10)], OIL, 1)
    if 11.4 <= t < 13.0:
        for c in cy.values(): arrow(d, c["pin"], mixp(c["pin"], c["pout"], .95), RED, 5, 11)

def label(ui, pt, s, dx, dy):
    x0, y0 = pt[0] * S, pt[1] * S; w = font(20).getlength(s) + 34
    x1 = min(x0 + dx, 925 - w) if dx > 0 else max(w + 46, x0 + dx); ui.label((x0, y0), (x1, max(600, min(1380, y0 + dy))), s, 20)
def labels(t, D, ui):
    c = D["cyl"]["1"]
    if 1.7 <= t < 2.5: label(ui, c["pin"], "CRANKPIN", 230, -90)
    elif 2.5 <= t < 3.5: label(ui, c["rodm"], "CON ROD", 260, 30)
    elif 5.7 <= t < 7.3: label(ui, c["cw"], "COUNTERWEIGHT", 160, 330) if c["cw"][1] > 270 else label(ui, c["cw"], "COUNTERWEIGHT", 160, -330)
    elif 9.6 <= t < 10.5: label(ui, D["main"][1], "MAIN BEARING", -200, 300)
    elif 10.5 <= t < 11.3: label(ui, D["cyl"]["2"]["pin"], "ROD BEARING", 130, 330)
    elif 11.7 <= t < 12.9: label(ui, D["mainlo"][2], "MAIN BEARING", 60, 200)
    elif 7.9 <= t < 9.4:
        for n, q in D["cyl"].items():
            if q["p"] < 110: ui.text((q["crown"][0] * S, q["crown"][1] * S + 60), n, 64, (255, 60, 50), anchor="mm")

def engine_lo(f):
    t = f / FPS; lo = bg_garage(t, P).convert("RGBA"); lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    gauge_lo(lo, 205, 404, 24, C.rate(t) / 6 / 7000 if f else 0, P); return lo
def car_lo(f):
    t = f / FPS; lo = bg_rainy_city(t, P, 60, hz=290).convert("RGBA"); d = ImageDraw.Draw(lo); by = 338 + (int(t * 12) % 2)
    draw_pacar_car(d, by, t, body=(150, 66, 30), stripe=P["acc2"])
    ctr = xray_panel(lo, Image.open(f"{XRAY}/f{(f - CAR0) % 96:04d}.png").convert("RGBA"), 170, by - 18, 78)
    gauge_lo(lo, 205, 404, 24, 3000 / 7000, P); return lo, ctr
PAL = None
def get_pal():
    global PAL
    if PAL is None:
        sw = Image.new("RGB", (W, H), (240, 40, 26)); sd = ImageDraw.Draw(sw)
        for i, k in enumerate((1, .8, .6, .4)): sd.rectangle([0, i * 60, W, i * 60 + 59], fill=(int(242 * k), int(41 * k), int(26 * k)))
        PAL = build_palette([sw] + [engine_lo(f) for f in (0, 60, 110, 150, 200, 250, 290, 330)] + [car_lo(420)[0]], 48)
    return PAL
def low(f):
    if f < CAR0:
        lo = quantise(engine_lo(f), get_pal()).convert("RGBA"); ov = Image.new("RGBA", lo.size); particles(ImageDraw.Draw(ov), f / FPS, f, DATA[f])
        lo.alpha_composite(ov); return lo.convert("RGB"), None
    lo, c = car_lo(f); return quantise(lo, get_pal()), c
def compose(f):
    t = f / FPS; loop = f >= LOOP0; lo, xr = low(0 if loop else f); tt = 0.0 if loop else t
    if loop and f < LOOP0 + 4:
        prev = low(LOOP0 - 1)[0]; k = (f - LOOP0 + 1) / 4; m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(0, H, 8):
            for x in range(0, W, 8):
                if (x + y) / (W + H) < k: md.rectangle([x, y, x + 7, y + 7], fill=255)
        lo = Image.composite(lo, prev, m)
    ui = UI(up(lo), P)
    if tt < 1.5: ui.counter("CRANK 0 RPM", 930, 262, 22, anchor="ra"); ui.card(HOOK[0], HOOK[1], y=330, px=48)
    elif f < CAR0:
        rpm = C.rate(tt) / 6; ui.counter(next(s for a, b, s in SPEED if a <= tt < b), 60, 262, 22); ui.counter(f"CRANK {rpm:.0f} RPM", 930, 262, 22, anchor="ra")
        for a, b, big, sub, chip in CARDS:
            if a <= tt < b:
                ui.card([big], sub, y=332, px=44, scale=pop_scale(tt, a), sub_px=22)
                if chip is not None: ui.chips(CHIPS, chip, y=520)
        if tt >= 13.0: ui.counter(f"1 KG PULLS {C.pull_kg(rpm):,.0f} KG", 500, 540, 30, RED, anchor="ma")
        labels(tt, DATA[f], ui)
        for t0, s in STEPS.items():
            if t0 <= tt < t0 + .6: ui.text((540, 1250), s, int(76 * max(.3, pop_scale(tt, t0, .12))), P["acc2"], anchor="ma")
    else:
        tc = tt - CAR0 / FPS; ui.counter("REAL SPEED", 60, 262, 22); ui.counter("CRANK 3000 RPM", 930, 262, 22, anchor="ra")
        ui.card(["1 CRANKSHAFT"], "4 PISTONS PUSH IT, IT DRIVES THE CAR", y=360, px=44, scale=pop_scale(tc, 0))
        if tc > .5: label(ui, xr, "X-RAY: CRANK + PISTONS", -330, -260)
        if tc > 1.9: ui.card(["5 MAIN BEARINGS"], "IT SPINS ON A THIN FILM OF OIL", y=560, px=36, scale=pop_scale(tc, 1.9), sub_px=22)
    ui.logo(); ui.small(NOTE, 1474); ui.im.save(f"{OUT}/c{f:04d}.png")
if __name__ == "__main__":
    fr = range(NF) if not ARGS or ARGS[0] == "all" else [int(v) for v in ARGS[0].split(",")]
    if len(ARGS) > 2: fr = [f for f in fr if int(ARGS[1]) <= f <= int(ARGS[2])]
    for f in fr: compose(f)
