"""PACAR PIXEL scene: Porsche 911 (992) Carrera 3.0 twin-turbo flat-six (boxer), simplified cutaway.
Units: 1 = 100 mm. Bore ~91, stroke ~76 (3.0 L), cylinders horizontal, 3 per side (bank L = +Y, bank R = -Y).
Each opposed pair sits on its own two crank pins 180 deg apart, pairs at 0/120/240 deg, so opposite pistons move
out and in TOGETHER (the "boxer punch") and the engine fires every 120 deg of crank. Firing order 1-6-2-4-3-5
(1-3 = bank L front->rear, 4-6 = bank R). Intake on top of each head, exhaust underneath, one turbo per bank
at the rear, intercoolers above the engine (as in the 992). Central direct injector + spark plug. Rod length approximate.

usage: python3 flat6_scene.py main  <frame0> <frame1> <outdir>
       python3 flat6_scene.py xray  <frame0> <frame1> <outdir>
       python3 flat6_scene.py stills <outdir>
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_render import *
import bpy
from mathutils import Vector

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24
R, L, CH, BORE = 0.382, 1.30, 0.28, 0.91
SP, OFF = 1.18, 0.27
S_TDC = R + L + CH; DECK = S_TDC + 0.04
UP = Vector((0, 0, 1))
BANK = {"L": dict(d=Vector((0, 1, 0)), beta=270.0), "R": dict(d=Vector((0, -1, 0)), beta=90.0)}
PHI = [0.0, 120.0, 240.0]
CYLS = []
for k in range(3):
    xk = (k - 1) * SP
    CYLS.append(dict(name=f"L{k}", bank="L", k=k, x=xk - OFF, phi=PHI[k], num=k + 1))
    CYLS.append(dict(name=f"R{k}", bank="R", k=k, x=xk + OFF, phi=PHI[k] + 180.0, num=k + 4))
# compression-TDC crank angle F (0..720): opposed partner fires 360 deg later
F0 = (BANK["L"]["beta"] - PHI[0]) % 360
for c in CYLS:
    c["F"] = (F0 + 240 * c["k"] + (360 if c["bank"] == "R" else 0)) % 720
    assert abs((c["F"] - (BANK[c["bank"]]["beta"] - c["phi"])) % 360) < 1e-6   # F really is a TDC of that piston
order = [c["num"] for c in sorted(CYLS, key=lambda c: (c["F"] - CYLS[0]["F"]) % 720)]
assert order == [1, 6, 2, 4, 3, 5], order
assert sorted(round((c["F"] - CYLS[0]["F"]) % 720) for c in CYLS) == [0, 120, 240, 360, 480, 600]
FOCUS = CYLS[0]                                         # bank L, front cylinder (no. 1)

SEGS = [(0.0, 1.5, 0), (1.5, 6.3, 75), (6.3, 8.3, 180), (8.3, 10.5, 420), (10.5, 12.3, 1920),
        (12.3, 13.5, 5400), (13.5, 14.8, 24000), (14.8, 16.8, None)]
TOP = 43200                                             # 7200 rpm at the end of FLOOR IT
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w if w is not None else 24000 + (TOP - 24000) * (t - a) / (b - a)
    return TOP
def integ(t):
    s = 0.0
    for a, b, w in SEGS:
        if t <= a: break
        e = min(t, b)
        if w is None: s += 24000 * (e - a) + (TOP - 24000) * (e - a) ** 2 / (2 * (b - a))
        else: s += w * (e - a)
    return s
A0 = FOCUS["F"] + 360 - integ(1.5)                     # focus cylinder starts its intake stroke at t = 1.5
def crank(t): return A0 + integ(t)
def phase(c, a): return (a - c["F"]) % 720            # 0-180 power, 180-360 exhaust, 360-540 intake, 540-720 compression

def piston_s(c, a):
    th = math.radians(a + c["phi"] - BANK[c["bank"]]["beta"])
    return R * math.cos(th) + math.sqrt(L * L - (R * math.sin(th)) ** 2)
def pin_pos(c, a):
    g = math.radians(a + c["phi"]); return Vector((c["x"], -R * math.sin(g), R * math.cos(g)))
def P(c, s, w=0.0, dx=0.0):
    return Vector((c["x"] + dx, 0, 0)) + BANK[c["bank"]]["d"] * s + UP * w
def valve_lift(p, kind):
    lo, hi = (340, 600) if kind == "in" else (120, 380)
    for qq in (p, p + 720, p - 720):
        if lo <= qq <= hi: return 0.10 * math.sin(math.pi * (qq - lo) / (hi - lo)) ** 2
    return 0.0

sc = setup_scene(light="STUDIO")
M = dict(
    piston=mat("piston", (0.80, 0.80, 0.78)), ring=mat("ring", (0.10, 0.10, 0.12)),
    rod=mat("rod", (0.42, 0.46, 0.55)), crank=mat("crank", (0.30, 0.33, 0.40)), cw=mat("cw", (0.22, 0.24, 0.30)),
    liner=mat("liner", (0.36, 0.40, 0.50)), head=mat("head", (0.52, 0.52, 0.56)), cover=mat("cover", (0.07, 0.07, 0.09)),
    stripe=mat("stripe", (0.95, 0.40, 0.05)), valve=mat("valve", (0.85, 0.85, 0.88)), cam=mat("cam", (0.55, 0.55, 0.6)),
    exh=mat("exh", (0.90, 0.35, 0.08)), turb=mat("turb", (0.95, 0.55, 0.12)), wheel=mat("wheel", (1.0, 0.85, 0.40)),
    comp=mat("comp", (0.20, 0.62, 0.75)), intake=mat("intake", (0.14, 0.45, 0.60)), plug=mat("plug", (0.95, 0.95, 0.95)),
    inj=mat("inj", (0.20, 0.75, 0.95)), case=mat("case", (0.16, 0.17, 0.22)), ic=mat("ic", (0.55, 0.60, 0.66)),
    fly=mat("fly", (0.40, 0.42, 0.48)))

def orient(o, d):
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)

parts = {}
for c in CYLS:
    n = c["name"]; d = BANK[c["bank"]]["d"]
    pis = cyl(f"pis{n}", BORE / 2 - 0.01, 0.50, m=M["piston"], seg=24)
    rings = [cyl(f"ring{n}{i}", BORE / 2 - 0.005, 0.03, m=M["ring"], seg=24) for i in range(2)]
    rod = cyl(f"rod{n}", 0.07, 1.0, m=M["rod"], seg=8)
    lin = half_tube(f"lin{n}", BORE / 2, BORE / 2 + 0.07, DECK - 0.80, m=M["liner"]); orient(lin, d)
    lin.location = P(c, (DECK + 0.80) / 2)
    vin = [cyl(f"vh_in{n}", 0.16, 0.03, m=M["valve"]), cyl(f"vs_in{n}", 0.025, 0.50, m=M["valve"], seg=6)]
    vex = [cyl(f"vh_ex{n}", 0.14, 0.03, m=M["valve"]), cyl(f"vs_ex{n}", 0.025, 0.50, m=M["valve"], seg=6)]
    for o in vin + vex + [pis] + rings: orient(o, d)
    plug = cyl(f"plug{n}", 0.05, 0.40, m=M["plug"], seg=8); orient(plug, d); plug.location = P(c, DECK + 0.18, 0.0, 0.14)
    inj = cyl(f"inj{n}", 0.035, 0.35, m=M["inj"], seg=8); orient(inj, d); inj.location = P(c, DECK + 0.16, 0.0, -0.12)
    parts[n] = dict(pis=pis, rings=rings, rod=rod, vin=vin, vex=vex)

# crankshaft: everything parented to one empty that turns about X
crank_root = bpy.data.objects.new("crank_root", None); bpy.context.scene.collection.objects.link(crank_root)
def cpart(o): o.parent = crank_root; return o
for c in CYLS:
    g = math.radians(c["phi"]); pl = Vector((c["x"], -R * math.sin(g), R * math.cos(g)))
    cpart(cyl(f"pin{c['name']}", 0.21, 0.24, pl, M["crank"], axis="X"))
    for dx in (-0.15, 0.15):
        w = box(f"web{c['name']}{dx}", (0.06, 0.46, R + 0.30), (c["x"] + dx, -(R / 2) * math.sin(g), (R / 2) * math.cos(g)), M["crank"])
        w.rotation_euler = (g, 0, 0); cpart(w)
        cwt = cyl(f"cw{c['name']}{dx}", 0.52, 0.06, (c["x"] + dx, 0, 0), M["cw"], axis="X", seg=24); cpart(cwt)
xs = sorted(c["x"] for c in CYLS)
mains = [(-2.1, xs[0] - 0.18)] + [(xs[i] + 0.18, xs[i + 1] - 0.18) for i in range(5)] + [(xs[-1] + 0.18, 2.0)]
for x0, x1 in mains:
    if x1 - x0 > 0.02: cpart(cyl(f"main{x0:.2f}", 0.27, x1 - x0, ((x0 + x1) / 2, 0, 0), M["crank"], axis="X"))
cpart(cyl("nose", 0.32, 0.12, (-2.15, 0, 0), M["fly"], axis="X", seg=20))   # crank end (flywheel + gearbox omitted for the cutaway)
# crankcase: lower half shell under the crank (cut at the front cylinder like the heads)
box("case_low", (3.9, 1.5, 0.5), (0.25, 0, -0.95), M["case"])

heads = {}
for b in "LR":
    d = BANK[b]["d"]; x0 = min(c["x"] for c in CYLS if c["bank"] == b); x1 = max(c["x"] for c in CYLS if c["bank"] == b) + 0.62
    def bx(name, s0, s1, w0, w1, m):
        o = box(name, (x1 - x0, abs(s1 - s0) if d.y > 0 else abs(s1 - s0), w1 - w0), (0, 0, 0), m)
        o.scale = (1, 1, 1); o.location = Vector(((x0 + x1) / 2, 0, 0)) + d * ((s0 + s1) / 2) + UP * ((w0 + w1) / 2); return o
    bx(f"head{b}", DECK, DECK + 0.48, -0.58, 0.58, M["head"])
    bx(f"cover{b}", DECK + 0.62, DECK + 0.90, -0.55, 0.55, M["cover"])
    bx(f"stripe{b}", DECK + 0.90, DECK + 0.93, -0.12, 0.12, M["stripe"])

cams = []
for b in "LR":
    d = BANK[b]["d"]
    for w in (-0.22, 0.22):
        x0 = min(c["x"] for c in CYLS if c["bank"] == b); x1 = max(c["x"] for c in CYLS if c["bank"] == b) + 0.62
        ctr = Vector(((x0 + x1) / 2 - 0.15, 0, 0)) + d * (DECK + 0.55) + UP * w
        cyl(f"cam{b}{w}", 0.07, x1 - x0 + 0.3, ctr, M["cam"], axis="X", seg=10)
        lobes = [(box(f"lobe{c['name']}{w}", (0.12, 0.10, 0.24), (0, 0, 0), M["cam"]), c) for c in CYLS if c["bank"] == b]
        cams.append(dict(bank=b, w=w, lobes=lobes, center=ctr))

# exhaust underneath -> log -> turbo at the rear of each bank; intake on top; intercoolers above the engine
TURBO = {"L": Vector((2.35, DECK + 0.30, -1.05)), "R": Vector((2.35, -(DECK + 0.30), -1.05))}
ICOOL = {"L": Vector((1.0, 0.75, 1.75)), "R": Vector((1.0, -0.75, 1.75))}
wheels = {}
for b in "LR":
    T = TURBO[b]; sg = 1 if b == "L" else -1
    torus(f"tvol{b}", 0.26, 0.12, T, M["turb"], axis="X")
    cyl(f"tcore{b}", 0.15, 0.40, T + Vector((0.18, 0, 0)), M["turb"], axis="X", seg=16)
    torus(f"cvol{b}", 0.28, 0.11, T + Vector((0.55, 0, 0)), M["comp"], axis="X")
    cyl(f"ccore{b}", 0.21, 0.22, T + Vector((0.55, 0, 0)), M["comp"], axis="X", seg=16)
    cyl(f"hub{b}", 0.05, 0.12, T + Vector((-0.02, 0, 0)), M["wheel"], axis="X", seg=8)
    wheels[b] = [box(f"blade{b}{i}", (0.05, 0.03, 0.20), T, M["wheel"]) for i in range(7)]
    LOGY = sg * (DECK + 0.30); LOGZ = -1.05
    for c in CYLS:
        if c["bank"] != b: continue
        pipe_path(f"ex{c['name']}", [P(c, DECK + 0.25, -0.58), P(c, DECK + 0.28, -0.85), Vector((c["x"], LOGY, LOGZ))], 0.075, M["exh"])
    pipe_path(f"log{b}", [Vector((min(c["x"] for c in CYLS if c["bank"] == b), LOGY, LOGZ)), T + Vector((-0.30, 0, 0)), T + Vector((-0.12, 0, 0))], 0.10, M["exh"])
    pipe_path(f"tail{b}", [T + Vector((0.05, 0, -0.30)), T + Vector((0.05, 0, -0.70)), T + Vector((0.60, 0, -0.80))], 0.11, M["exh"])
    for c in CYLS:
        if c["bank"] != b: continue
        pipe_path(f"in{c['name']}", [P(c, DECK + 0.25, 0.58), P(c, DECK + 0.30, 0.95), P(c, DECK + 0.05, 1.20)], 0.09, M["intake"])
    pl0 = Vector((min(c["x"] for c in CYLS if c["bank"] == b) - 0.2, sg * (DECK + 0.05), 1.30)); pl1 = pl0 + Vector((2.9, 0, 0))
    cyl(f"plen{b}", 0.22, 2.9, (pl0 + pl1) / 2, M["intake"], axis="X", seg=14)
    box(f"ic{b}", (1.3, 0.9, 0.22), ICOOL[b], M["ic"])
    for i in range(6): box(f"icfin{b}{i}", (0.03, 0.86, 0.24), ICOOL[b] + Vector((-0.55 + 0.22 * i, 0, 0.01)), M["cover"])
    cv = T + Vector((0.55, 0, 0))
    pipe_path(f"boost{b}", [cv + Vector((0, 0, 0.30)), Vector((cv.x, cv.y, 0.6)), Vector((ICOOL[b].x + 0.75, ICOOL[b].y, 1.5)), ICOOL[b] + Vector((0.65, 0, 0))], 0.10, M["comp"])
    pipe_path(f"icout{b}", [ICOOL[b] + Vector((-0.65, 0, 0)), Vector((pl0.x + 0.6, ICOOL[b].y, 1.7)), Vector((pl0.x + 0.6, pl0.y * 0.9, pl0.z + 0.15))], 0.10, M["comp"])

cam = make_camera(50)

def pose(a, t):
    crank_root.rotation_euler = (math.radians(a), 0, 0)
    for c in CYLS:
        n = c["name"]; pr = parts[n]; s = piston_s(c, a)
        pr["pis"].location = P(c, s + CH - 0.25)
        for i, rg in enumerate(pr["rings"]): rg.location = P(c, s + CH - 0.06 - 0.08 * i)
        place_between(pr["rod"], pin_pos(c, a), P(c, s), (1, 1))
        p = phase(c, a)
        for kind, vv in (("in", pr["vin"]), ("ex", pr["vex"])):
            lift = valve_lift(p, kind); w = 0.22 if kind == "in" else -0.22
            vv[0].location = P(c, DECK - 0.015 - lift, w); vv[1].location = P(c, DECK - lift + 0.25, w)
    for cm in cams:
        d = BANK[cm["bank"]]["d"]
        for lb, c in cm["lobes"]:
            p = phase(c, a); peak = 470 if cm["w"] > 0 else 250
            ang = math.radians((p - peak) / 2)              # cam turns at half crank speed; lobe points at the valve at peak lift
            dirv = (-d) * math.cos(ang) + UP * math.sin(ang)
            lb.location = Vector((c["x"], cm["center"].y, cm["center"].z)) + dirv * 0.07
            lb.rotation_mode = "QUATERNION"; lb.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dirv)
    ta = math.radians(min(integ(t) * 2.2, integ(t) * 0.35 + 3000))
    for b, blades in wheels.items():
        T = TURBO[b] + Vector((-0.02, 0, 0))
        for i, bl in enumerate(blades):
            g = ta * (1 if b == "L" else -1) + 2 * math.pi * i / len(blades)   # the two turbos turn in opposite directions
            bl.rotation_euler = (g, 0, 0); bl.location = T + Vector((0, -0.12 * math.sin(g), 0.12 * math.cos(g)))

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
C = FOCUS
FOC_T = P(C, 1.62)
CEN = Vector((0.0, 0, 0.15))
KEYS_MAIN = [  # t, pos, target, lens, roll(deg)
    (0.0, FOC_T + Vector((-7.4, 0, 0)), FOC_T, 50, 90),
    (1.5, FOC_T + Vector((-7.4, 0, 0)), FOC_T, 50, 90),
    (5.9, FOC_T + Vector((-6.8, 0, 0)), FOC_T, 50, 90),
    (7.3, FOC_T + Vector((-6.8, 0, 0)), FOC_T, 50, 90),
    (8.6, CEN + Vector((-22, 0, 0.0)), CEN, 50, 0),
    (10.5, CEN + Vector((-22, 0, 0.0)), CEN, 50, 0),
    (11.8, Vector((-15, 10.5, 12.5)), Vector((0.4, 0, 0.0)), 50, 0),
    (14.8, Vector((-18.0, -11.0, 13.0)), Vector((0.4, 0, 0.0)), 50, 0),
    (16.8, TURBO["R"] + Vector((-2.2, -5.2, 1.9)), TURBO["R"] + Vector((-0.1, 0.3, 0.1)), 50, 0),
]
KEYS_XRAY = [(0.0, Vector((0.2, 0, 26)), Vector((0.2, 0, 0)), 50, 90), (99, Vector((0.2, 0, 26)), Vector((0.2, 0, 0)), 50, 90)]
KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
def cam_state(t):
    if MODE == "xray": t = 0.0
    for (t0, p0, g0, l0, r0), (t1, p1, g1, l1, r1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / (t1 - t0) if t1 > t0 else 1)
            if t0 >= 14.8: k = k ** 2
            aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k, math.radians(r0 + (r1 - r0) * k)); return
    t0, p0, g0, l0, r0 = KEYS[-1]; aim(cam, p0, g0, l0, math.radians(r0))

def set_state(t): pose(crank(t), t); cam_state(t)

def data_for(t):
    a = crank(t); d = dict(t=t, a=a, cyl={})
    for c in CYLS:
        s = piston_s(c, a); sg = 1 if c["bank"] == "L" else -1
        T = TURBO[c["bank"]]
        d["cyl"][c["name"]] = dict(
            p=phase(c, a), crown=proj(cam, P(c, s + CH)), deck=proj(cam, P(c, DECK)),
            l=proj(cam, P(c, (s + CH + DECK) / 2, -BORE / 2 + 0.05)), r=proj(cam, P(c, (s + CH + DECK) / 2, BORE / 2 - 0.05)),
            export=proj(cam, P(c, DECK + 0.25, -0.58)), inport=proj(cam, P(c, DECK + 0.25, 0.58)),
            plug=proj(cam, P(c, DECK - 0.02, 0.0, 0.14)), inj=proj(cam, P(c, DECK - 0.02, 0.0, -0.12)),
            exmid=proj(cam, P(c, DECK + 0.28, -0.85)), exin=proj(cam, Vector((c["x"], sg * (DECK + 0.30), -1.05))),
            inmid=proj(cam, P(c, DECK + 0.30, 0.95)), inouter=proj(cam, P(c, DECK + 0.05, 1.20)),
            ivalve=proj(cam, P(c, DECK - 0.02, 0.22)), crank=proj(cam, Vector((c["x"], 0, 0))))
    for b in "LR":
        T = TURBO[b]
        d["turbo" + b] = proj(cam, T); d["turbo" + b + "_r"] = proj(cam, T + Vector((0, 0, 0.38)))
        d["comp" + b] = proj(cam, T + Vector((0.55, 0, 0)))
        d["ic" + b] = proj(cam, ICOOL[b])
        d["log" + b] = proj(cam, T + Vector((-0.6, 0, 0)))
    d["crank_front"] = proj(cam, Vector((-1.6, 0, 0)))
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.5, 4.5, 6.6, 8.0, 9.5, 11.5, 13.0, 14.6, 16.6):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def st(tt):
                pose(A0 + tt * 18000.0, tt + 20); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", st, t, 1 / FPS, 6)
            continue
        dpf = rate(t) / FPS
        k = 1 if dpf < 30 else min(8, int(math.ceil(dpf / 30)) + 1)
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        set_state(t); data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
