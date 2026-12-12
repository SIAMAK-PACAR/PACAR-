"""Compose the PACAR PIXEL Short: how a car door latch works (2026-12-13, BODY, DOORS & COMFORT, mint/white palette).
python3 compose_latch.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 540 frames = 22.5 s): 0-1.5 hook | 1.5-3.5 1/160 STRIKER IN | 3.5-5.5 1/160 CLICK 1 (5.13) |
5.5-7.5 1/80 CLICK 2 (6.14) | 7.5-9.5 1/40 PAWL HOLDS (pull out, seal force) | 9.5-11.5 1/10 LOCKED (coupler slides off, handle
misses) | 11.5-13.5 1/4 UNLOCK + PULL (pawl lifts, rotor springs open) | 13.5-16.5 REAL SPEED slam (clunk 14.32, push-in) |
16.5-20.5 car on a test track, x-ray latch | 20.5-22.5 opening frame (loop)
"""
import sys, os, json, glob, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
from pixel_compose import _disc_dither
from latch_scene import story, rate, T_CLICK1, T_CLICK2, T_REP_CLUNK
from PIL import Image, ImageDraw

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["body"]
FPS, NF, NE, LOOP0 = 24, 540, 396, 492
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None), (1.5, 5.5, "SLOW-MO 1/160"), (5.5, 7.5, "SLOW-MO 1/80"), (7.5, 9.5, "SLOW-MO 1/40"),
       (9.5, 11.5, "SLOW-MO 1/10"), (11.5, 13.5, "SLOW-MO 1/4"), (13.5, 16.5, "REAL SPEED")]
STEPS = {5.5: "x2", 7.5: "x2", 9.5: "x4", 11.5: "x2.5", 13.5: "REAL!"}
WIDE = [(7.5, 13.5), (13.5, 14.45)]
CARDS = [(1.5, 3.5, ["1 STRIKER IN"], "U-BOLT ON THE BODY HITS THE ROTOR", 0),
         (3.5, 5.5, ["2 CLICK 1"], "SAFETY CATCH: PAWL DROPS IN", 1),
         (5.5, 7.5, ["3 CLICK 2"], "FULLY LATCHED: ROTOR WRAPS THE BAR", 2),
         (7.5, 9.5, ["4 PAWL HOLDS"], "SEAL PUSHES OUT, THE PAWL BLOCKS IT", 3),
         (9.5, 11.5, ["5 LOCKED"], "MOTOR UNHOOKS THE HANDLE ROD", 4),
         (11.5, 13.5, ["6 UNLOCK + PULL"], "PAWL LIFTS, ROTOR SPRINGS OPEN", 5),
         (13.5, 14.32, ["REAL SPEED"], "SAME DOOR, NO SLOW-MO", None),
         (14.32, 16.5, ["CLUNK!"], "BOTH CLICKS IN UNDER 0.05 S", None)]
CHIPS = ["IN", "CLICK1", "CLICK2", "HOLD", "LOCK", "OPEN"]
HOOK = (["HOW DOES A CAR", "DOOR STAY SHUT?"], "1 HOOK + 1 PAWL. TESTED TO 11,000 N.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, SLOW MOTION FOR CLARITY."

GLINT = [(120, 255, 200), (255, 255, 255), (200, 255, 235)]
FORCE = [(255, 120, 90), (255, 200, 120)]
MOTOR = [(120, 255, 200), (255, 255, 255), (60, 200, 255)]

def is_wide(t): return any(a <= t < b for a, b in WIDE)
def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

def arrow(d, p0, p1, col, w=2):
    d.line([p0, p1], fill=(0, 0, 0), width=w + 2); d.line([p0, p1], fill=col, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for s in (-1, 1):
        a = ang + math.pi + s * 0.5; d.line([p1, (p1[0] + 7 * math.cos(a), p1[1] + 7 * math.sin(a))], fill=col, width=w)

def burst(d, x, y, k, f, n=26, r=18):
    rnd = random.Random(f * 7 + int(x))
    pts = []
    for _ in range(n):
        a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(0.3, 1) * r * (0.4 + 0.6 * k)
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    dots(d, pts, GLINT, 2 if r > 12 else 1); sparkle(d, x, y, int(4 + 6 * (1 - k)), (255, 255, 255), (120, 255, 200))

def particles(lo, d, t, f, D):
    wide = is_wide(t)
    for tc in (T_CLICK1, T_CLICK2, T_REP_CLUNK):                         # click glints at the pawl tooth
        if tc <= t < tc + 0.45:
            x, y = D["tooth"][:2]; burst(d, x, y, (t - tc) / 0.45, f, 30, 10 if wide else 20)
    if 7.7 <= t < 9.5:                                                     # forces while holding
        x0, y0 = D["sealforce"][:2]; x1, y1 = D["sealforce2"][:2]
        L = (x1 - x0); pul = 0.85 + 0.15 * math.sin(t * 9)
        arrow(d, (x0, y0), (x0 + L * pul, y1), FORCE[0], 2)
        cp = D["cpath"]                                                    # rotor wants to turn back open (curved arrow)
        pts = [tuple(p[:2]) for p in cp[3:]]
        d.line(pts, fill=(0, 0, 0), width=4); d.line(pts, fill=FORCE[1], width=2)
        arrow(d, pts[-2], pts[-1], FORCE[1], 2)
        x, y = D["tooth"][:2]; sparkle(d, x, y, 5, (255, 255, 255), FORCE[0])
    if (9.6 <= t < 10.15) or (11.5 <= t < 11.9):                           # actuator motor spinning
        x, y = D["act"][:2]; rnd = random.Random(f)
        for k in range(10):
            a = t * 40 + k * 0.63; r = 6 + (k % 3) * 2
            d.point((x + r * math.cos(a), y + r * math.sin(a)), fill=MOTOR[k % 3])
    rodmov = (10.4 <= t < 11.3) or (11.95 <= t < 13.3)
    if rodmov:                                                             # speed lines on the rod
        x, y = D["rod"][:2]
        for k in range(4): d.line([(x - 5 - k * 2, y - 10 + k * 6), (x - 5 - k * 2, y - 2 + k * 6)], fill=GLINT[k % 3])
    if 10.75 <= t < 11.2:                                                  # locked: coupler passes the tab (miss)
        x, y = D["cpl"][:2]; d.rectangle([x + 6, y - 2, x + 10, y + 2], fill=(255, 90, 90))
    if 12.35 <= t < 12.9:                                                  # rotor springs open: trail on the horn
        x, y = D["horn"][:2]; burst(d, x, y, (t - 12.35) / 0.55, f, 14, 8)

def Lb(ui, pt, s, dx=230, dy=-130, side=None, lim=(700, 1290)):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(lim[0], min(lim[1], y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.6 <= t < 2.6: Lb(ui, D["striker"], "STRIKER (ON BODY)", 120, 260, "r", (700, 1290))
    elif 2.6 <= t < 3.4: Lb(ui, D["rotor"], "ROTOR", 160, 260, "r", (700, 1290))
    elif 3.7 <= t < 5.0: Lb(ui, D["pawl"], "PAWL + SPRING", 150, 240, "l", (700, 1290))
    elif 5.25 <= t < 5.5: Lb(ui, D["tooth"], "CLICK 1", 180, 260, "l", (700, 1290))
    elif 6.25 <= t < 7.4: Lb(ui, D["tooth"], "CLICK 2", 180, 260, "l", (700, 1290))
    elif 7.7 <= t < 8.6: Lb(ui, D["seal"], "RUBBER SEAL", 140, 300, "r", (700, 1000))
    elif 8.6 <= t < 9.4: Lb(ui, D["tooth"], "PAWL BLOCKS ROTOR", 180, -200, "l", (560, 1000))
    elif 9.6 <= t < 10.4: Lb(ui, D["act"], "LOCK MOTOR", 140, -230, "l", (560, 1000))
    elif 10.4 <= t < 11.4: Lb(ui, D["rod"], "HANDLE PULLED: MISSES", 120, -60, "l", (560, 1000))
    elif 11.95 <= t < 12.6: Lb(ui, D["tab"], "PAWL LIFTED", 160, -260, "l", (560, 1000))
    elif 12.6 <= t < 13.4: Lb(ui, D["striker"], "STRIKER FREE", 150, -200, "r", (560, 1000))

def engine_frame(f):
    t = f / FPS; D = DATA.get(f)
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    d = ImageDraw.Draw(lo)
    if D: particles(lo, d, t, f, D)
    gauge_lo(lo, 205, 404, 24, 1 - min(30.0, story(t)["gap"]) / 30, P)
    return lo

def car_frame(f):
    t = f / FPS
    lo = bg_test_track(t, P, hz=300).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 372 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(40, 70, 64), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f0000.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 118, by - 20, 40, tint=(0.5, 1.0, 0.8), frame=(120, 255, 200))
    gauge_lo(lo, 205, 404, 24, 1.0, P)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 100, 124, 150, 190, 215, 250, 290, 300, 344, 380)] + [car_frame(440)[0].convert("RGB")]
        sw = Image.new("RGB", (W, H), (0, 0, 0)); sd = ImageDraw.Draw(sw)
        for i, col in enumerate(GLINT + FORCE + MOTOR + [(255, 90, 90)]): sd.rectangle([0, i * 40, W, i * 40 + 39], fill=col)
        PAL = build_palette(ims + [sw], 48)
    return PAL

def counters(ui, s):
    g = s["gap"]
    ui.counter(f"GAP {int(round(g)):2d} MM", 930, 262, 20, col=P["acc2"] if g > 0.4 else P["acc"], anchor="ra")
    st = s["state"]
    col = {"OPEN": (255, 120, 90), "CLICK 1": (255, 220, 120), "CLICK 2": P["acc"], "LOCKED": (255, 255, 255)}[st]
    ui.counter(st, 930, 330, 20, col=col, anchor="ra")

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
        ui.card(HOOK[0], HOOK[1], y=400, px=46, sub_px=20)
        counters(ui, story(0.0))
    elif tt < 16.5:
        D = DATA.get(f); s = story(tt)
        ui.counter(seg_at(tt)[2], 60, 262, 20)
        counters(ui, s)
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=400, px=46, scale=pop_scale(tt, a), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1340, px=16)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 660), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        for tc, txt in ((T_CLICK1, "CLICK!"), (T_CLICK2, "CLICK!")):
            if tc <= tt < tc + 0.5:
                ui.text((540, 770), txt, int(64 * max(0.3, pop_scale(tt, tc, 0.1))), (255, 255, 255), anchor="ma")
        if D: labels(tt, D, ui)
    else:
        ui.counter("REAL SPEED", 60, 262, 20); counters(ui, story(16.4))
        if tt < 18.6: ui.card(["ONE IN EVERY DOOR"], "INSIDE THE DOOR'S REAR EDGE", y=400, px=40, scale=pop_scale(tt, 16.5), sub_px=20)
        if xr and tt > 17.0: Lb(ui, xr, "X-RAY: LATCH", 200, -170, "r", (560, 1290))
        if tt > 18.6: ui.card(["NOT FULLY SHUT?"], "CLICK 1 STILL HOLDS THE DOOR", y=400, px=40, scale=pop_scale(tt, 18.6), sub_px=20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
