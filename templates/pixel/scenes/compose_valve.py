"""Compose the PACAR PIXEL Short: the active exhaust valve (2026-12-20, TUNING TRUTH, purple/orange palette).
python3 compose_valve.py <main_dir> <xray_dir> <out_dir> [frames e.g. 0,60,120 | all] [a b]
Timeline (24 fps, 516 frames = 21.5 s):
  0-1.6 hook | 1.6-5.0 1/160 FLAP SHUT (long way) | 5.0-8.0 1/80 CHAMBERS (waves die) | 8.0-11.0 1/40 SPORT MODE (flap turns)
  11.0-13.5 1/10 SHORTCUT (loud) | 13.5-14.5 1/4 same engine | 14.5-15.8 REAL SPEED floor it (push-in to the tailpipe)
  15.8-19.8 car on the dusk road (x-ray muffler): MYTH/TRUTH, 2 voices + road-law line | 19.8-21.5 opening frame (loop)
Two layers of motion: gas particles (flow speed, slow in the chambers) and pressure-wave fronts (speed of sound) whose
strength follows the route: on the long way they lose most of their strength in the holes, chambers and packing; on the
straight way (flap open) they keep it. Rings at the tailpipes show how loud each pipe is.
"""
import sys, os, json, glob, math, random
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel_compose import *
from pixel_compose import _disc_dither
from PIL import Image, ImageDraw
import valve_story as VS

MAIN, XRAY, OUT = sys.argv[1:4]
ONLY = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
os.makedirs(OUT, exist_ok=True)
P = PALETTES["tuning"]
FPS, NF, NE, LOOP0 = 24, 516, 379, 475
DATA = {}
for fn in sorted(glob.glob(f"{MAIN}/data_main_*.json")):
    DATA.update({int(k): v for k, v in json.load(open(fn)).items()})

XS, YT, RT, TT_ = 0.65, 0.45, 0.24, 0.035
TUBE_W = RT - TT_ - 0.04
# routes: (x, z, amplitude of a pressure wave at this vertex, half width of the gas stream)
ROUTE_Q = [(XS, 2.9, 1.0, TUBE_W), (XS, 0.35, 1.0, TUBE_W), (0.25, 0.1, 0.55, 0.30), (0.0, 0.45, 0.42, 0.30),
           (0.0, 0.75, 0.30, 0.16), (0.0, 1.25, 0.24, 0.40), (-0.35, 1.8, 0.20, 0.16), (-XS, 1.82, 0.18, 0.12),
           (-XS, 1.5, 0.16, TUBE_W), (-XS, -0.7, 0.15, TUBE_W), (-XS, -2.0, 0.06, TUBE_W), (-XS, -3.5, 0.05, TUBE_W)]
SLOW_Q = {1, 2, 3, 4, 5, 6}                     # segment indices inside the chambers (gas slows down there)
ROUTE_O = [(XS, 2.9, 1.0, TUBE_W), (XS, 0.6, 1.0, TUBE_W), (XS, -0.6, 0.8, TUBE_W), (XS, -3.5, 0.75, TUBE_W)]

class Route:
    def __init__(self, pts, slow):
        self.p = np.array([(x, z) for x, z, a, w in pts]); self.a = np.array([a for *_, a, w in pts])
        self.w = np.array([w for *_, w in pts])
        seg = np.linalg.norm(np.diff(self.p, axis=0), axis=1)
        self.L = np.concatenate([[0], np.cumsum(seg)])
        self.C = np.concatenate([[0], np.cumsum([s / (0.3 if i in slow else 1.0) for i, s in enumerate(seg)])])
        d = np.diff(self.p, axis=0) / seg[:, None]; nrm = np.stack([-d[:, 1], d[:, 0]], -1)
        vn = np.concatenate([nrm[:1], (nrm[:-1] + nrm[1:]) / 2, nrm[-1:]]); self.n = vn / np.linalg.norm(vn, axis=1)[:, None]
    def at_len(self, l):
        x = np.interp(l, self.L, self.p[:, 0]); z = np.interp(l, self.L, self.p[:, 1])
        nx = np.interp(l, self.L, self.n[:, 0]); nz = np.interp(l, self.L, self.n[:, 1])
        return x, z, nx, nz, np.interp(l, self.L, self.w), np.interp(l, self.L, self.a)
    def len_of_cost(self, c): return np.interp(c, self.C, self.L)
RQ, RO = Route(ROUTE_Q, SLOW_Q), Route(ROUTE_O, set())
CYCLE = RQ.C[-1] + 0.6

rng = np.random.default_rng(11)
N = 560
TAU0 = rng.uniform(0, CYCLE, N); UR = rng.random(N); JIT = rng.uniform(-1, 1, N) * 0.92
JY = rng.uniform(0.06, 0.16, N); JYC = rng.uniform(0.12, 0.38, N)
GAS = (150, 116, 178); HOT = (255, 226, 120); WAVE = (255, 250, 200)
OPEN_SHARE = 0.85

def project(cam, X):
    Mi = np.array(cam["Mi"]); th = cam["th"]
    Xh = np.concatenate([X, np.ones((len(X), 1))], -1) @ Mi.T
    zc = -Xh[:, 2]; zc = np.where(zc < 1e-3, 1e-3, zc)
    return np.stack([W / 2 + (Xh[:, 0] / zc) / th * H / 2, H / 2 - (Xh[:, 1] / zc) / th * H / 2, zc], -1)

def particles(t):
    """3D positions, route id (0 Q, 1 O), arc length, visible."""
    g = float(VS.G_of(t)); tau = (TAU0 + g) % CYCLE
    tb = VS.t_of_G(g - tau)
    use_o = np.array([UR[i] < OPEN_SHARE * VS.flap(tb[i]) for i in range(N)])
    l = np.where(use_o, RO.len_of_cost(tau), RQ.len_of_cost(tau))
    vis = np.where(use_o, tau < RO.C[-1], tau < RQ.C[-1])
    X = np.zeros((N, 3))
    for r, m in ((RQ, ~use_o), (RO, use_o)):
        x, z, nx, nz, w, a = r.at_len(l[m])
        inch = w > TUBE_W + 0.01
        X[m, 0] = x + nx * w * JIT[m]; X[m, 2] = z + nz * w * JIT[m]
        X[m, 1] = np.where(inch, JYC[m], YT - 0.02 - JY[m] * 0.5)
    return X, use_o.astype(int), l, vis

def waves(t):
    """active pressure-wave fronts: list of (route, arc length, amplitude)."""
    T = VS.T_real(t); out = []
    for tp in VS.PULSES:
        if tp > t: break
        age = T - VS.T_real(tp); l = VS.C_SOUND * age
        if l > RQ.L[-1] + 0.3: continue
        f = VS.flap(tp)
        if f < 0.5: out.append((RQ, l, 1.0))
        else:
            out.append((RO, l, 1.0)); out.append((RQ, l, 0.3))
    return out

def fast(t): return VS.rate(t) >= 0.1 or t >= VS.T_END

def gas(lo, t, data):
    d = ImageDraw.Draw(lo); cam = data["cam"]
    X, rid, l, vis = particles(t); Pp = project(cam, X)
    X2, rid2, l2, _ = particles(t - 0.25 / FPS); Pq = project(cam, X2)
    I = np.zeros(N)
    if not fast(t):
        step = VS.C_SOUND * VS.rate(t) / FPS
        for r, lw, amp in waves(t):
            on = (rid == (1 if r is RO else 0))
            a = np.interp(l, r.L, r.a) * amp
            wdt = max(0.35, 0.6 * step)
            I = np.maximum(I, np.where(on & (l <= lw) & (l > lw - wdt), a, 0))
    else:
        fl = 0.8 + 0.2 * math.sin(t * 37.0)
        a = np.where(rid == 1, np.interp(l, RO.L, RO.a), np.interp(l, RQ.L, RQ.a))
        I = a * 0.75 * fl
    size = np.clip(np.round(0.028 * (H / 2) / cam["th"] / Pp[:, 2]), 2, 4).astype(int)
    for i in np.argsort(-Pp[:, 2]):
        if not vis[i]: continue
        x, y, zc = Pp[i]
        if not (-5 < x < W + 5 and -5 < y < H + 5): continue
        col = lerp(GAS, HOT, min(1.0, I[i] * 1.2)); sz = size[i] + (1 if I[i] > 0.55 else 0)
        qx, qy = Pq[i][0], Pq[i][1]
        if rid2[i] == rid[i] and l2[i] <= l[i] and 3 < math.hypot(x - qx, y - qy) < 14:
            d.line([(qx, qy), (x, y)], fill=lerp(col, (0, 0, 0), 0.35), width=max(1, sz - 1))
        xi, yi = int(round(x - sz / 2)), int(round(y - sz / 2))
        d.rectangle([xi, yi, xi + sz - 1, yi + sz - 1], fill=col, outline=(20, 10, 30) if sz >= 3 else None)
    if not fast(t):                                       # wave fronts: bright bars across the stream
        for r, lw, amp in waves(t):
            if lw > r.L[-1]: continue
            x, z, nx, nz, w, a = r.at_len(lw); a *= amp
            if a < 0.08: continue
            y = 0.25 if w > TUBE_W + 0.01 else YT - 0.05
            A3 = np.array([[x - nx * w, y, z - nz * w], [x + nx * w, y, z + nz * w]]); Q = project(cam, A3)
            c = lerp(GAS, WAVE, min(1, a * 1.1)); wd = 1 + int(a * 2.5)
            d.line([(Q[0][0], Q[0][1]), (Q[1][0], Q[1][1])], fill=(20, 10, 30), width=wd + 2)
            d.line([(Q[0][0], Q[0][1]), (Q[1][0], Q[1][1])], fill=c, width=wd)

def rings(d, cx, cy, t, amp, direction="down", scale=1.0):
    """sound rings leaving a tailpipe. amp 0..1 sets size + brightness."""
    if amp < 0.02: return
    if fast(t): ems = [t - k * 0.11 - (t % 0.11) for k in range(5)]
    else:
        ems = []
        for tp in VS.PULSES:
            if tp > t: break
            ta = tp + 0.0
            # arrival time at the tail: sound path / (c * rate) - approximate with the current rate
            ta = tp + RQ.L[-1] / (VS.C_SOUND * max(VS.rate(tp), 1e-6))
            if 0 <= t - ta < 0.6: ems.append(ta)
    for te in ems:
        age = t - te
        if age < 0 or age > 0.55: continue
        r = (3 + age * 110 * (0.3 + amp)) * scale; k = 1 - age / 0.55
        col = lerp(P["bg1"], lerp(P["acc2"], (255, 255, 255), 0.3 * amp), min(1, k * (0.35 + amp)))
        if direction == "down": d.arc([cx - r, cy - r * 0.6, cx + r, cy + r * 0.6], 20, 160, fill=col, width=1 + int(amp * 1.6))
        else: d.arc([cx - r * 0.6, cy - r, cx + r * 0.6, cy + r], 110, 250, fill=col, width=1 + int(amp * 1.6))

def tail_amps(t):
    f = VS.flap(t)
    return 0.05 + 0.25 * f * 0.3, 0.75 * f       # quiet pipe, loud pipe

def engine_frame(f):
    t = f / FPS
    lo = bg_garage(t, P).convert("RGBA")
    lo.alpha_composite(Image.open(f"{MAIN}/f{f:04d}.png").convert("RGBA"))
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if f in DATA:
        gas(g, t, DATA[f]); dd = ImageDraw.Draw(g); data = DATA[f]
        aq, al = tail_amps(t); sc = 7.0 / max(data["tipL"][2], 1.0) * 2.2
        rings(dd, data["tipQ"][0], data["tipQ"][1] + 2, t, aq, scale=sc)
        rings(dd, data["tipL"][0], data["tipL"][1] + 2, t, al, scale=sc)
    gauge_lo(g, 205, 404, 24, VS.rpm(t) / 7000, P)
    return lo, g

XR = None
def car_frame(f):
    global XR
    t = f / FPS
    lo = bg_dusk_road(t, P, 70, hz=228).convert("RGBA"); d = ImageDraw.Draw(lo)
    by = 326 + (1 if int(t * 12) % 2 else 0)
    draw_pacar_car(d, by, t, body=(60, 36, 92), stripe=P["acc"])
    if XR is None: XR = Image.open(f"{XRAY}/f0000.png").convert("RGBA").rotate(-90, expand=True)
    ctr = xray_panel(lo, XR, 20, by - 6, 92, tint=(0.9, 0.5, 1.1), frame=(200, 120, 255))
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    rr = random.Random(f)
    for i in range(12):
        gd.point((int(10 - rr.uniform(0, 34)), int(by - 6 + rr.uniform(-3, 3))), fill=(170, 160, 190))
    rings(gd, 12, by - 6, t, 0.75, direction="left", scale=0.8)
    gauge_lo(g, 205, 404, 24, 3500 / 7000, P)
    return lo, g, ctr

PAL = None
def get_pal():
    global PAL
    if PAL is None:
        ims = [engine_frame(f)[0].convert("RGB") for f in (0, 60, 130, 200, 230, 290, 340, 375)] + [car_frame(430)[0].convert("RGB")]
        PAL = build_palette(ims, 46)
    return PAL

HOOK = (["WHAT DOES AN", "EXHAUST VALVE", "DO?"], "1 FLAP. 2 PATHS. QUIET OR LOUD.")
CARDS = [(1.6, 5.0, ["1 FLAP SHUT"], "GAS TAKES THE LONG WAY", 0, 400),
         (5.0, 8.0, ["2 CHAMBERS"], "THEY EAT THE PRESSURE WAVES", 1, 400),
         (8.0, 11.0, ["3 SPORT MODE"], "A MOTOR TURNS THE FLAP", 2, 400),
         (11.0, 13.5, ["4 SHORTCUT"], "STRAIGHT THROUGH = LOUD", 3, 400),
         (13.5, 14.5, ["SAME ENGINE"], "ONLY THE GAS PATH CHANGED", None, 400),
         (14.5, 15.8, ["FLOOR IT!"], "FLAP WIDE OPEN", None, 400)]
CHIPS = ["SHUT", "BOXES", "FLAP", "LOUD"]
STEPS = {5.0: "x2", 8.0: "x2", 11.0: "x4", 13.5: "x2.5", 14.5: "REAL!"}
NOTE = "ENGINE SOUND: SYNTHETIC (INLINE-4, 1-3-4-2 FIRING ORDER). SIMPLIFIED MODEL, FLAP MOVE SPED UP."
RED, GREEN = (255, 70, 70), (90, 240, 120)

def L(ui, pt, s, dx, dy):
    x0, y0 = pt[0] * S, pt[1] * S
    if not (40 < x0 < 930 and 640 < y0 < 1240): return
    x1 = max(70, min(900, x0 + dx)); y1 = max(660, min(1230, y0 + dy))
    w = font(20).getlength(s) + 34
    if x1 >= x0: x1 = min(x1, 925 - w)
    else: x1 = max(x1, 55 + w)
    ui.label((x0, y0), (x1, y1), s, 20)

def labels(t, data, ui):
    if 2.6 <= t < 5.0:
        L(ui, data["perf"], "HOLES", -260, -40); L(ui, data["mouth"], "TO QUIET PIPE", -60, -120)
    elif 5.8 <= t < 8.0:
        L(ui, data["c1"], "CHAMBER", 220, -60); L(ui, data["pack"], "PACKING", 120, 60)
    elif 8.7 <= t < 11.0:
        L(ui, data["flap"], "FLAP", -300, 60); L(ui, data["act"], "ELECTRIC MOTOR", -320, -170)
    elif 11.9 <= t < 13.5:
        L(ui, data["tipL"], "LOUD PIPE", 120, -90); L(ui, data["tipQ"], "QUIET PIPE", -120, -90)

def compose(f):
    t = f / FPS
    f_src = 0 if f >= LOOP0 else f
    g = None; xr = None
    if f_src < NE: lo, g = engine_frame(f_src)
    else: lo, g, xr = car_frame(f_src)
    lo = quantise(lo, get_pal()).convert("RGBA")
    lo.alpha_composite(g)
    lo = lo.convert("RGB")
    if LOOP0 <= f < LOOP0 + 4:                                      # pixel wipe from the car scene into the opening frame
        a, gg, _ = car_frame(LOOP0 - 1); prev = quantise(a, get_pal()).convert("RGBA"); prev.alpha_composite(gg)
        prev = prev.convert("RGB")
        k = (f - LOOP0 + 1) / 4; m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(0, H, 8):
            for x in range(0, W, 8):
                if ((x + y) / (W + H)) < k: md.rectangle([x, y, x + 7, y + 7], fill=255)
        lo = Image.composite(lo, prev, m)
    hi = up(lo); ui = UI(hi, P)
    tt = 0.0 if f >= LOOP0 else t
    if tt < 1.6:                                                    # HOOK (frame 0 == loop end)
        ui.card(HOOK[0], HOOK[1], y=330, px=46)
        ui.counter("1500 RPM", 930, 262, 22, anchor="ra")
    elif tt < VS.T_END:
        s = VS.seg_at(tt)
        ui.counter(s[2], 60, 262, 22)
        ui.counter(f"{int(round(VS.rpm(tt) / 10) * 10)} RPM", 930, 262, 22, anchor="ra")
        fo = VS.flap(tt)
        ui.counter("FLAP: OPEN" if fo > 0.5 else "FLAP: SHUT", 930, 334, 16, col=GREEN if fo > 0.5 else (255, 190, 90), anchor="ra")
        for (a, b, lines, sub, chip, y) in CARDS:
            if a <= tt < b:
                ui.card(lines, sub, y=y, px=46, scale=pop_scale(tt, a), sub_px=22)
                if chip is not None: ui.chips(CHIPS, chip, y=1262)
        for t0, txt in STEPS.items():
            if t0 <= tt < t0 + 0.6:
                sc = pop_scale(tt, t0, 0.12)
                ui.text((540, 640), txt, int(72 * max(0.3, sc)), P["acc2"], anchor="ma")
        if f in DATA: labels(tt, DATA[f], ui)
    else:                                                           # car scene
        ui.counter("REAL SPEED", 60, 262, 22); ui.counter("3500 RPM", 930, 262, 22, anchor="ra")
        ui.counter("FLAP: OPEN", 930, 334, 16, col=GREEN, anchor="ra")
        if tt < 17.8:
            sc = pop_scale(tt, VS.T_END); y = 400
            ui.card(["", ""], "A FLAP JUST PICKS THE PATH", y=y, px=40, scale=sc, sub_px=22)
            if sc >= 0.98:
                ui.text((540, y + 30), "MYTH: IT'S FAKE", 40, RED, anchor="ma")
                ui.text((540, y + 30 + 54), "TRUTH: REAL GAS", 40, GREEN, anchor="ma")
        else:
            ui.card(["SAME CAR,", "2 VOICES"], "QUIET IN TOWN, LOUD ON TRACK", y=400, px=40, scale=pop_scale(tt, 17.8), sub_px=22)
            ui.small("CHECK YOUR LOCAL ROAD LAWS.", 660, x=230, px=20, col=P["txt"])
        if xr and tt > 16.1: ui.label((xr[0] * S, xr[1] * S - 40), (330, 900), "X-RAY: MUFFLER", 20)
    ui.logo(); ui.small(NOTE, 1474)
    hi.save(f"{OUT}/c{f:04d}.png")

if __name__ == "__main__":
    frames = ONLY if ONLY is not None else range(NF)
    if len(sys.argv) > 6:
        a, b = int(sys.argv[5]), int(sys.argv[6]); frames = [f for f in frames if a <= f <= b]
    for f in frames: compose(f)
