"""PACAR PIXEL scene: Mercedes-AMG M177 4.0 twin-turbo hot-V V8 (C63 W205), simplified cutaway.
Units: 1 = 100 mm. Bore 83, stroke 92 (3,982 cc), 90 deg V, cross-plane crank (pins 0/90/270/180 deg),
one firing every 90 deg of crank. Hot V: exhaust ports on the INSIDE of each bank, one turbo per bank in the valley,
intake on the outside. Direct injection (injector + plug in the chamber roof). DOHC, cams at half crank speed.
Rod length is approximate (simplified model). Every cylinder fires only at TDC after its compression stroke.

usage: python3 m177_scene.py main  <frame0> <frame1> <outdir>
       python3 m177_scene.py xray  <frame0> <frame1> <outdir>
       python3 m177_scene.py stills <outdir>
Writes <outdir>/f0000.png (RGBA 270x480) and <outdir>/data_<pass>_<f0>.json (projected points for particles/labels).
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_render import *
from mathutils import Vector

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24
R, L, CH, BORE = 0.46, 1.50, 0.30, 0.83
SP, OFF = 0.90, 0.11
S_TDC = R + L + CH; DECK = S_TDC + 0.04
S45 = math.sqrt(0.5)
BANK = {"A": dict(d=Vector((0, S45, S45)), u=Vector((0, S45, -S45)), beta=315.0),
        "B": dict(d=Vector((0, -S45, S45)), u=Vector((0, -S45, -S45)), beta=45.0)}
PHI = [0.0, 90.0, 270.0, 180.0]
CYLS = []
for k in range(4):
    xk = (k - 1.5) * SP
    for b, dx in (("A", -OFF), ("B", OFF)):
        CYLS.append(dict(name=f"{b}{k}", bank=b, k=k, x=xk + dx, phi=PHI[k], r=(BANK[b]["beta"] - PHI[k]) % 360))
seen = {}
for c in CYLS:
    c["F"] = c["r"] + (360 if c["r"] in seen else 0); seen[c["r"]] = 1
assert sorted(c["F"] % 720 for c in CYLS) == [45 + 90 * i for i in range(8)]
FOCUS = CYLS[0]                                        # bank A, front cylinder

# ---------- time -> visual crank angle ----------
SEGS = [(0.0, 1.5, 0), (1.5, 6.3, 75), (6.3, 8.3, 180), (8.3, 10.5, 420), (10.5, 12.3, 1920),
        (12.3, 13.5, 5400), (13.5, 14.8, 24000), (14.8, 16.8, None)]
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w if w is not None else 24000 + (40800 - 24000) * (t - a) / (b - a)
    return 40800
def integ(t):
    s = 0.0
    for a, b, w in SEGS:
        if t <= a: break
        e = min(t, b)
        if w is None: s += 24000 * (e - a) + (40800 - 24000) * (e - a) ** 2 / (2 * (b - a))
        else: s += w * (e - a)
    return s
A0 = FOCUS["F"] + 360 - integ(1.5)                    # focus cylinder starts its intake stroke at t = 1.5
def crank(t): return A0 + integ(t)
def phase(c, a): return (a - c["F"]) % 720           # 0-180 power, 180-360 exhaust, 360-540 intake, 540-720 compression

def piston_s(c, a):
    th = math.radians(a + c["phi"] - BANK[c["bank"]]["beta"])
    return R * math.cos(th) + math.sqrt(L * L - (R * math.sin(th)) ** 2)
def pin_pos(c, a):
    g = math.radians(a + c["phi"]); return Vector((c["x"], -R * math.sin(g), R * math.cos(g)))
def P(c, s, w=0.0, dx=0.0):
    B = BANK[c["bank"]]; return Vector((c["x"] + dx, 0, 0)) + B["d"] * s + B["u"] * w
def valve_lift(p, kind):
    lo, hi = (340, 600) if kind == "in" else (120, 380)     # intake opens before TDC overlap, exhaust before BDC
    q = p if p >= lo - 360 * (lo > p + 300) else p + 720
    for qq in (p, p + 720, p - 720):
        if lo <= qq <= hi: return 0.11 * math.sin(math.pi * (qq - lo) / (hi - lo)) ** 2
    return 0.0

# ---------- scene ----------
sc = setup_scene(light="STUDIO")
M = dict(
    piston=mat("piston", (0.80, 0.80, 0.78)), ring=mat("ring", (0.10, 0.10, 0.12)),
    rod=mat("rod", (0.42, 0.46, 0.55)), crank=mat("crank", (0.30, 0.33, 0.40)), cw=mat("cw", (0.22, 0.24, 0.30)),
    liner=mat("liner", (0.36, 0.40, 0.50)), head=mat("head", (0.50, 0.50, 0.55)), cover=mat("cover", (0.07, 0.07, 0.09)),
    stripe=mat("stripe", (0.95, 0.40, 0.05)), valve=mat("valve", (0.85, 0.85, 0.88)), cam=mat("cam", (0.55, 0.55, 0.6)),
    exh=mat("exh", (0.90, 0.35, 0.08)), turb=mat("turb", (0.95, 0.55, 0.12)), wheel=mat("wheel", (1.0, 0.85, 0.40)),
    comp=mat("comp", (0.20, 0.62, 0.75)), intake=mat("intake", (0.14, 0.45, 0.60)), plug=mat("plug", (0.95, 0.95, 0.95)),
    inj=mat("inj", (0.20, 0.75, 0.95)), pan=mat("pan", (0.12, 0.13, 0.17)))

parts = {}
for c in CYLS:
    n = c["name"]; B = BANK[c["bank"]]
    pis = cyl(f"pis{n}", BORE / 2 - 0.01, 0.55, m=M["piston"], seg=24)
    rings = [cyl(f"ring{n}{i}", BORE / 2 - 0.005, 0.03, m=M["ring"], seg=24) for i in range(2)]
    rod = cyl(f"rod{n}", 0.075, 1.0, m=M["rod"], seg=8)
    lin = half_tube(f"lin{n}", BORE / 2, BORE / 2 + 0.07, DECK - 0.95, m=M["liner"])
    lin.rotation_mode = "QUATERNION"; lin.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(B["d"])
    lin.location = P(c, (DECK + 0.95) / 2)
    vin = [cyl(f"vh_in{n}", 0.15, 0.03, m=M["valve"]), cyl(f"vs_in{n}", 0.025, 0.55, m=M["valve"], seg=6)]
    vex = [cyl(f"vh_ex{n}", 0.13, 0.03, m=M["valve"]), cyl(f"vs_ex{n}", 0.025, 0.55, m=M["valve"], seg=6)]
    for o in vin + vex + [pis] + rings:
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(B["d"])
    plug = cyl(f"plug{n}", 0.05, 0.40, m=M["plug"], seg=8); plug.rotation_mode = "QUATERNION"
    plug.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(B["d"]); plug.location = P(c, DECK + 0.18, 0.0, 0.0)
    inj = cyl(f"inj{n}", 0.035, 0.35, m=M["inj"], seg=8); inj.rotation_mode = "QUATERNION"
    inj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(B["d"]); inj.location = P(c, DECK + 0.16, 0.0, 0.17)
    parts[n] = dict(pis=pis, rings=rings, rod=rod, vin=vin, vex=vex)

# crank (one object per throw, rotated about X)
crank_objs = []
cr_root = []
import bmesh
for k in range(4):
    xk = (k - 1.5) * SP; g = math.radians(PHI[k])
    pin_local = Vector((0, -R * math.sin(g), R * math.cos(g)))
    o = cyl(f"pin{k}", 0.24, 0.42, (xk, pin_local.y, pin_local.z), M["crank"], axis="X"); crank_objs.append((o, pin_local, xk))
    for dx in (-0.26, 0.26):
        w = box(f"web{k}{dx}", (0.10, 0.55, R + 0.30), (xk + dx, 0, 0), M["crank"]); w.rotation_euler = (g, 0, 0)
        w["base"] = g; w["mid"] = R / 2
        cw = cyl(f"cw{k}{dx}", 0.62, 0.10, (xk + dx, 0, 0), M["cw"], axis="X", seg=24)
        cr_root.append(w); cr_root.append(cw)
for x0, x1 in [(-2.2, -1.61)] + [((k - 1.5) * SP + 0.31, (k - 0.5) * SP - 0.31) for k in range(3)] + [(1.61, 2.3)]:
    cyl(f"main{x0}", 0.30, x1 - x0, ((x0 + x1) / 2, 0, 0), M["crank"], axis="X")
box("pan", (3.6, 1.5, 0.35), (0.4, 0, -1.15), M["pan"])

# heads, cam covers, cams (cut at the front cylinder centre)
x_front = {"A": CYLS[0]["x"], "B": CYLS[1]["x"]}
cams = []
for b in "AB":
    B = BANK[b]; x0 = x_front[b] + 0.0; x1 = (1.5) * SP + 0.6
    q = Vector((0, 0, 1)).rotation_difference(B["d"])
    def bx(name, s0, s1, w0, w1, m):
        o = box(name, (x1 - x0, w1 - w0, s1 - s0), (0, 0, 0), m)
        o.location = Vector(((x0 + x1) / 2, 0, 0)) + B["d"] * ((s0 + s1) / 2) + B["u"] * ((w0 + w1) / 2)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q @ Vector((1, 0, 0)).rotation_difference(Vector((1, 0, 0)))
        o.rotation_quaternion = q; return o
    # head in two parts so the chamber roof between valves shows: deck plate + upper
    bx(f"head{b}", DECK, DECK + 0.48, -0.58, 0.58, M["head"])
    bx(f"cover{b}", DECK + 0.62, DECK + 0.92, -0.55, 0.55, M["cover"])
    bx(f"stripe{b}", DECK + 0.92, DECK + 0.95, -0.15, 0.15, M["stripe"])
    for w in (-0.22, 0.22):
        o = cyl(f"cam{b}{w}", 0.07, x1 - x0 + 0.3, m=M["cam"], axis="X", seg=10)
        o.location = Vector(((x0 + x1) / 2 - 0.15, 0, 0)) + B["d"] * (DECK + 0.55) + B["u"] * w
        lobes = []
        for c in CYLS:
            if c["bank"] != b: continue
            lb = box(f"lobe{c['name']}{w}", (0.12, 0.10, 0.26), (0, 0, 0), M["cam"]); lobes.append((lb, c))
        cams.append(dict(bank=b, w=w, lobes=lobes, center=o.location.copy()))

# hot-V: exhaust manifolds into the valley, one turbo per bank
TURBO = {"A": Vector((-1.25, 0.48, 2.55)), "B": Vector((-1.25, -0.48, 2.55))}
wheels = {}
for b in "AB":
    T = TURBO[b]
    torus(f"tvol{b}", 0.24, 0.12, T, M["turb"], axis="X")
    cyl(f"tcore{b}", 0.14, 0.40, T + Vector((0.18, 0, 0)), M["turb"], axis="X", seg=16)
    torus(f"cvol{b}", 0.26, 0.11, T + Vector((0.55, 0, 0)), M["comp"], axis="X")
    cyl(f"ccore{b}", 0.20, 0.22, T + Vector((0.55, 0, 0)), M["comp"], axis="X", seg=16)
    hub = cyl(f"hub{b}", 0.05, 0.12, T + Vector((-0.02, 0, 0)), M["wheel"], axis="X", seg=8)
    blades = []
    for i in range(7):
        bl = box(f"blade{b}{i}", (0.05, 0.03, 0.20), T + Vector((-0.02, 0, 0)), M["wheel"]); blades.append(bl)
    wheels[b] = blades
    for c in CYLS:
        if c["bank"] != b: continue
        p0 = P(c, DECK + 0.25, -0.58); p1 = P(c, DECK + 0.30, -0.95)
        p2 = Vector((c["x"], T.y + (0.18 if b == "A" else -0.18), T.z - 0.25))
        p3 = T + Vector((0.05, 0, -0.28))
        pipe_path(f"ex{c['name']}", [p0, p1, p2, p3], 0.075, M["exh"])
    # downpipe forward/down
    pipe_path(f"dp{b}", [T + Vector((-0.1, 0, 0)), T + Vector((-0.55, 0, 0.0)), T + Vector((-0.75, 0, -0.6))], 0.11, M["exh"])
    # intake on the outside: plenum + runners; boost pipe from compressor
    for c in CYLS:
        if c["bank"] != b: continue
        pipe_path(f"in{c['name']}", [P(c, DECK + 0.25, 0.58), P(c, DECK + 0.32, 1.05), P(c, DECK + 0.05, 1.32)], 0.09, M["intake"])
    pl0 = P(CYLS[0 if b == "A" else 1], DECK + 0.05, 1.42, -0.15); pl1 = pl0 + Vector((3.0, 0, 0))
    o = cyl(f"plen{b}", 0.24, 3.1, (pl0 + pl1) / 2, M["intake"], axis="X", seg=14)
    cv = T + Vector((0.55, 0, 0))
    pipe_path(f"boost{b}", [cv + Vector((0, 0, 0.3)), cv + Vector((0, 0, 0.75)), Vector((cv.x - 0.9, pl0.y * 0.75, cv.z + 0.75)),
                            Vector((pl0.x - 0.4, pl0.y, pl0.z + 0.2)), pl0], 0.10, M["comp"])

cam = make_camera(50)

def set_state(t):
    pose(crank(t), t); cam_state(t)

def pose(a, t):
    for o, pl, xk in crank_objs:
        o.location = (xk, 0, 0); o.rotation_euler = (math.radians(a), 0, 0)
        g = math.radians(a)
        o.location = (xk, pl.y * math.cos(g) - pl.z * math.sin(g), pl.y * math.sin(g) + pl.z * math.cos(g))
    for w in cr_root:
        base = w.get("base", None)
        if base is not None:
            g = math.radians(a) + base; w.rotation_euler = (g, 0, 0)
            w.location = (w.location.x, -(R / 2) * math.sin(g), (R / 2) * math.cos(g))
        else:
            pass
    for c in CYLS:
        n = c["name"]; pr = parts[n]; s = piston_s(c, a); B = BANK[c["bank"]]
        pr["pis"].location = P(c, s - 0.275 + CH - 0.0 + 0.0 - 0.0)  # crown at s+CH
        pr["pis"].location = P(c, s + CH - 0.275)
        for i, rg in enumerate(pr["rings"]): rg.location = P(c, s + CH - 0.06 - 0.08 * i)
        place_between(pr["rod"], pin_pos(c, a), P(c, s), (1, 1))
        p = phase(c, a)
        for kind, vv in (("in", pr["vin"]), ("ex", pr["vex"])):
            lift = valve_lift(p, kind); w = 0.22 if kind == "in" else -0.22
            vv[0].location = P(c, DECK - 0.015 - lift, w); vv[1].location = P(c, DECK - lift + 0.275, w)
    for cm in cams:
        B = BANK[cm["bank"]]
        for lb, c in cm["lobes"]:
            p = phase(c, a)
            peak = 470 if cm["w"] > 0 else 250
            ang = math.radians((p - peak) / 2)
            dirv = (-B["d"]) * math.cos(ang) + B["u"] * math.sin(ang) * (1 if cm["w"] > 0 else 1)
            lb.location = Vector((c["x"], cm["center"].y, cm["center"].z)) + dirv * 0.07
            lb.rotation_mode = "QUATERNION"; lb.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dirv)
    ta = turbo_angle(t)
    for b, blades in wheels.items():
        T = TURBO[b] + Vector((-0.02, 0, 0))
        for i, bl in enumerate(blades):
            g = ta * (1 if b == "A" else -1) + 2 * math.pi * i / len(blades)
            bl.rotation_euler = (g, 0, 0); bl.location = T + Vector((0, -0.12 * math.sin(g), 0.12 * math.cos(g)))

def turbo_angle(t):
    # turbo spins faster as exhaust flow rises; visual only (capped so it reads on a 24 fps grid)
    return math.radians(min(integ(t) * 2.2, integ(t) * 0.35 + 3000))

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
C = FOCUS
FOC_T = P(C, 1.95)
KEYS_MAIN = [  # t, pos, target, lens, roll(deg)
    (0.0, FOC_T + Vector((-6.2, 0, 0)), FOC_T, 50, 45),
    (1.5, FOC_T + Vector((-6.2, 0, 0)), FOC_T, 50, 45),
    (5.9, FOC_T + Vector((-5.4, 0, 0)), FOC_T + Vector((0, 0, 0.05)), 50, 45),
    (7.3, Vector((-18, 0, 1.15)), Vector((-1.2, 0, 1.15)), 50, 0),
    (8.3, Vector((-18, 0, 1.15)), Vector((-1.2, 0, 1.15)), 50, 0),
    (10.3, Vector((-17, 12.0, 11.5)), Vector((0.1, 0, 1.1)), 50, 0),
    (14.8, Vector((-16.5, -12.5, 11.0)), Vector((0.1, 0, 1.1)), 50, 0),
    (16.8, TURBO["A"] + Vector((-4.6, 1.8, 3.2)), TURBO["A"] + Vector((0.3, -0.3, -0.4)), 50, 0),
]
KEYS_XRAY = [(0.0, Vector((0.05, 24, 1.0)), Vector((0.05, 0, 1.0)), 50, 0), (99, Vector((0.05, 24, 1.0)), Vector((0.05, 0, 1.0)), 50, 0)]
KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
def cam_state(t):
    if MODE == "xray": t = 0.0
    for (t0, p0, g0, l0, r0), (t1, p1, g1, l1, r1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / (t1 - t0) if t1 > t0 else 1)
            if t0 >= 14.8: k = k ** 2            # fast push-in accelerates
            aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k, math.radians(r0 + (r1 - r0) * k)); return
    t0, p0, g0, l0, r0 = KEYS[-1]; aim(cam, p0, g0, l0, math.radians(r0))

def data_for(t):
    a = crank(t); d = dict(t=t, a=a, cyl={})
    for c in CYLS:
        s = piston_s(c, a)
        d["cyl"][c["name"]] = dict(
            p=phase(c, a), crown=proj(cam, P(c, s + CH)), deck=proj(cam, P(c, DECK)),
            l=proj(cam, P(c, (s + CH + DECK) / 2, -BORE / 2 + 0.05)), r=proj(cam, P(c, (s + CH + DECK) / 2, BORE / 2 - 0.05)),
            export=proj(cam, P(c, DECK + 0.25, -0.58)), inport=proj(cam, P(c, DECK + 0.25, 0.58)),
            plug=proj(cam, P(c, DECK - 0.02, 0.0)), inj=proj(cam, P(c, DECK - 0.02, 0.0, 0.17)),
            exmid=proj(cam, P(c, DECK + 0.30, -0.95)),
            exin=proj(cam, Vector((c["x"], TURBO[c["bank"]].y + (0.18 if c["bank"] == "A" else -0.18), TURBO[c["bank"]].z - 0.25))),
            inmid=proj(cam, P(c, DECK + 0.32, 1.05)), inouter=proj(cam, P(c, DECK + 0.05, 1.32)),
            crank=proj(cam, Vector((c["x"], 0, 0))))
    for b in "AB":
        T = TURBO[b]
        d["turbo" + b] = proj(cam, T); d["turbo" + b + "_r"] = proj(cam, T + Vector((0, 0, 0.36)))
        d["comp" + b] = proj(cam, T + Vector((0.55, 0, 0)))
        d["dp" + b] = proj(cam, T + Vector((-0.75, 0, -0.6)))
    d["crank_front"] = proj(cam, Vector((-1.35, 0, -0.4)))
    d["valley"] = proj(cam, Vector((-1.25, 0, 2.3)))
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.5, 4.5, 6.6, 7.8, 9.5, 11.5, 14.0, 16.6):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def st(tt):                    # 3000 rpm cruise = 18000 deg/s, real speed (blurred)
                pose(A0 + tt * 18000.0, tt + 20); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", st, t, 1 / FPS, 6)
            continue
        dpf = rate(t) / FPS
        k = 1 if dpf < 30 else min(8, int(math.ceil(dpf / 30)) + 1)
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        set_state(t); data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
