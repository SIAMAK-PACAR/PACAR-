"""Compose the PACAR PIXEL Short: anti-roll bar (2026-12-30, SUSPENSION, ice palette, garage bg, dusk-road car scene).
python3 compose_arb.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 533 frames = 22.2 s): 0-1.5 hook | 1.5-4.0 1/160 THE BAR + BUMP BOTH SIDES | 4.0-6.0 1/80 NO TWIST |
6.0-8.0 1/40 RUBBER BUSHINGS | 8.0-10.5 1/10 ONE WHEEL UP (twist) | 10.5-13.0 1/4 CORNER | 13.0-15.0 REAL SPEED replay, TURN IN!
push-in | 15.0-17.0 NO BAR (more roll) | 17.0-20.5 car on the dusk road (x-ray) | 20.5-22.2 opening frame (loop)
Twist particles along the bar and the bushing force arrows are drawn on an RGBA layer AFTER quantise.
"""
import sys, os, json, glob, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_compose import *
from motion import land, leave, prog, settle, stagger
from PIL import Image, ImageDraw
import arb_story as AS

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["suspension"]
FPS, NF, CAR0, LOOP0 = AS.FPS, AS.NF, AS.CAR0, AS.LOOP0
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

SEG = [(0.0, 1.5, None), (1.5, 4.0, "SLOW-MO 1/160"), (4.0, 6.0, "SLOW-MO 1/80"), (6.0, 8.0, "SLOW-MO 1/40"),
       (8.0, 10.5, "SLOW-MO 1/10"), (10.5, 13.0, "SLOW-MO 1/4"), (13.0, 17.0, "REAL SPEED")]
STEPS = {4.0: "x2", 6.0: "x2", 8.0: "x4", 10.5: "x2.5", 13.0: "REAL!"}
CARDS = [(1.5, 2.75, ["1 THE BAR"], "ONE STEEL BAR JOINS LEFT + RIGHT", 0),
         (2.75, 4.0, ["2 BUMP, BOTH SIDES"], "BOTH WHEELS GO UP TOGETHER", 1),
         (4.0, 6.0, ["NO TWIST"], "BOTH ENDS TURN THE SAME = NO FORCE", 1),
         (6.0, 8.0, ["3 RUBBER BUSHINGS"], "THE BAR TURNS IN ITS MOUNTS", 2),
         (8.0, 10.5, ["4 ONE WHEEL UP"], "NOW THE BAR TWISTS + TUGS THE OTHER", 3),
         (10.5, 13.0, ["5 CORNER"], "OUTSIDE DOWN, INSIDE UP = BIG TWIST", 4),
         (13.0, 13.9, ["REAL SPEED"], "ALL OF THAT IN ABOUT 1 SECOND", None),
         (13.9, 15.0, ["TURN IN!"], "THE TWIST LIFTS THE LOW SIDE", 4),
         (15.0, 17.0, ["NO BAR?"], "SAME CORNER, MORE LEAN", 5)]
CLIMAX = 13.9
CHIPS = ["BAR", "BUMP", "BUSHING", "ONE SIDE", "CORNER", "NO BAR"]
HOOK = (["WHAT DOES AN", "ANTI-ROLL BAR DO?"], "ONE STEEL BAR. LESS LEAN IN CORNERS.")
NOTE = "MUSIC: ORIGINAL PACAR TRACK. SIMPLIFIED MODEL, MOVEMENT x2.5, SLOW-MO."
CARD_Y = 400
TW_C, UP_C = (255, 120, 230), (255, 230, 90)

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

def arrow(d, x, y, length, up, col):
    if length < 3: return
    sgn = -1 if up else 1; y1 = y + sgn * length
    d.line([(x, y), (x, y1)], fill=(0, 0, 0, 255), width=5); d.line([(x, y), (x, y1)], fill=col + (255,), width=3)
    d.polygon([(x - 5, y1), (x + 5, y1), (x, y1 + sgn * 6)], fill=col + (255,), outline=(0, 0, 0, 255))

def overlay(t, D):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    if not D.get("bar", True): return ov
    tw = D["twist"]; k = min(1.0, abs(tw) / 9.0)
    pts = D["bar_pts"]
    if k > 0.04:
        n = int(6 + 40 * k); ph = (t * (0.6 + 1.6 * k)) % 1.0
        for i in range(n):
            u = (i / n + ph * (1 if tw > 0 else -1)) % 1.0
            j = u * (len(pts) - 1); a = int(j); b = min(a + 1, len(pts) - 1); f = j - a
            x = pts[a][0] + (pts[b][0] - pts[a][0]) * f; y = pts[a][1] + (pts[b][1] - pts[a][1]) * f
            y += math.sin(u * 40 + t * 9) * 1.2
            d.rectangle([int(x) - 1, int(y) - 1, int(x) + 1, int(y) + 1], fill=(0, 0, 0, 255))
            d.point((int(x), int(y)), fill=(TW_C if i % 3 else (255, 255, 255)) + (255,))
    if abs(tw) > 0.6 and t >= 8.0:
        L = 4 + 22 * k
        for key, up in (("bushL", tw > 0), ("bushR", tw <= 0)):
            p = D[key]; arrow(d, int(p[0]), int(p[1]) - 4, L, up, UP_C)
    return ov

def Lb(ui, pt, s, dx=230, dy=-130, side=None, ymin=640, ymax=1290):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 260 < y0 < 1700): return
    w = font(20).getlength(s) + 30
    right = (x0 <= 540) if side is None else side == "r"
    x1 = min(x0 + dx, 925 - w) if right else max(w + 50, x0 - dx)
    y1 = max(ymin, min(ymax, y0 + dy))
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, D, ui):
    if 1.65 <= t < 2.75: Lb(ui, D["barmid"], "ANTI-ROLL BAR", 200, 200, "r")
    elif 2.9 <= t < 4.0: Lb(ui, D["linkL"], "DROP LINK", 220, 160, "l")
    elif 4.15 <= t < 5.3: Lb(ui, D["endL"], "BAR END", 220, -120, "l", ymin=600)
    elif 6.15 <= t < 8.0: Lb(ui, D["bushL"], "RUBBER BUSHING", 200, 170, "r")
    elif 8.15 <= t < 10.5: Lb(ui, D["contactL"], "HUMP UNDER ONE WHEEL", 120, 150, "l", ymax=1310)
    elif 10.65 <= t < 13.0: Lb(ui, D["contactL"], "OUTER WHEEL", 150, 120, "l", ymax=1310)

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    return lo

BY = 340
def car_frame(f):
    t = f / FPS
    lo = bg_dusk_road(t, P, 60, hz=262).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = BY + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(40, 70, 110), stripe=P["acc"])
    xr = Image.open(f"{XRAY}/f0000.png").convert("RGBA")
    ctr = xray_panel(lo, xr, 160, by - 52, 96, tint=(0.55, 0.85, 1.0), frame=(150, 220, 255))
    d = ImageDraw.Draw(lo); d.line([(214, by - 52), (214, by - 18)], fill=P["acc"], width=1)
    return lo, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        sw = Image.new("RGB", (40, 10)); sd = ImageDraw.Draw(sw)
        for i, c in enumerate([(64, 191, 255), (255, 89, 217), (160, 140, 236), (255, 158, 51)]): sd.rectangle([i * 10, 0, i * 10 + 9, 9], fill=c)
        ims = [engine_frame(f).convert("RGB") for f in (0, 60, 120, 170, 230, 280, 330, 380)] + [car_frame(450)[0].convert("RGB"), sw]
        PAL = build_palette(ims, 46)
    return PAL

def lowres(f):
    t = f / FPS
    if f < CAR0:
        lo = quantise(engine_frame(f), get_pal()).convert("RGBA"); xr = None
        D = DATA.get(f)
        if D: lo.alpha_composite(overlay(t, D))
        gauge_lo(lo, 205, 404, 24, min(1.0, abs(D["twist"]) / 12.0) if (D and D.get("bar", True)) else 0.0, P)
    else:
        lo, xr = car_frame(f); lo = quantise(lo, get_pal()).convert("RGBA"); gauge_lo(lo, 205, 404, 24, 0.0, P)
    return lo.convert("RGB"), xr

def card_scale(t, a, b, climax=False):
    """land in (text shows from 90 %), leave in the last 3 frames; UI.card only draws text at >= 0.98."""
    if t >= b - 3 / FPS: return 1.0 - leave(prog(t, b - 3 / FPS, 3 / FPS)) * 0.9
    k = settle(prog(t, a, 12 / FPS)) if climax else land(prog(t, a, 10 / FPS))
    return 1.0 if 0.9 <= k <= 1.0 else k

def mm(v): v = round(v * 1000); v = 0 if v == 0 else v; return f"{'+' if v >= 0 else '-'}{abs(v):.0f}"

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    lo, xr = lowres(f_src)
    if LOOP0 <= f < LOOP0 + 4:
        prev, _ = lowres(LOOP0 - 1)
        k = (f - LOOP0 + 1) / 4; m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(0, H, 8):
            for x in range(0, W, 8):
                if ((x + y) / (W + H)) < k: md.rectangle([x, y, x + 7, y + 7], fill=255)
        lo = Image.composite(lo, prev, m)
    hi = up(lo); ui = UI(hi, P)
    tt = 0.0 if f >= LOOP0 else t
    if tt < 1.5:
        ui.card(HOOK[0], HOOK[1], y=CARD_Y, px=44, sub_px=20)
        ui.counter("TWIST 0.0 DEG", 930, 262, 22, anchor="ra")
    elif tt < AS.T_CAR:
        D = DATA.get(f)
        s = seg_at(tt); ui.counter(s[2], 60, 262, 22)
        if D:
            if D.get("bar", True): ui.counter(f"TWIST {abs(D['twist']):.1f} DEG", 930, 262, 22, anchor="ra")
            else: ui.counter("NO BAR", 930, 262, 22, anchor="ra", col=(255, 90, 90))
            if tt >= 10.5: ui.counter(f"BODY ROLL {D['roll']:.1f} DEG", 930, 330, 18, anchor="ra")
            else: ui.counter(f"L {mm(D['sL'] / 10)}  R {mm(D['sR'] / 10)} MM", 930, 330, 18, anchor="ra")
        for (a, b, lines, sub, chip) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=CARD_Y, px=44, scale=card_scale(tt, a, b, a == CLIMAX), sub_px=20)
                if chip is not None: ui.chips(CHIPS, chip, y=1340)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 1190), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if D and not any(t0 <= tt < t0 + 0.6 for t0 in STEPS): labels(tt, D, ui)
    else:
        ui.counter("REAL SPEED", 60, 262, 22)
        if tt < 18.75: ui.card(["A TWISTING SPRING"], "WORKS ONLY WHEN LEFT + RIGHT DIFFER", y=CARD_Y, px=40, scale=card_scale(tt, AS.T_CAR, 18.75), sub_px=20)
        else: ui.card(["STIFFER FRONT BAR"], "LESS LEAN, CAN ADD UNDERSTEER", y=CARD_Y, px=40, scale=card_scale(tt, 18.75, AS.T_LOOP), sub_px=20)
        if xr and tt > 17.3: Lb(ui, xr, "X-RAY: ANTI-ROLL BAR", 240, -150, "l", ymin=760)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
