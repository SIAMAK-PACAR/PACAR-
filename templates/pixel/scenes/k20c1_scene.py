"""PACAR PIXEL scene: Honda Civic Type R K20C1 2.0 turbo inline-4, simplified cutaway.
Units: 1 = 100 mm. Bore 86, stroke 85.9 (1996 cc, Honda), rod ~139 (approximate). Cylinders vertical (the real engine
sits sideways in the car and leans back a little), numbered 1-4 from the front (-X). Flat-plane crank: pins 1+4 at
0 deg, 2+3 at 180 deg; firing order 1-3-4-2 asserted from the geometry, one bang every 180 deg of crank.
DOHC, intake on +Y, exhaust on -Y. Honda: the exhaust ports are cast into the head (no separate manifold) and merge
into ONE outlet that feeds a single mono-scroll turbo; direct injection; VTEC on the exhaust cam (not animated).

usage: python3 k20c1_scene.py main  <frame0> <frame1> <outdir>
       python3 k20c1_scene.py xray  <frame0> <frame1> <outdir>
       python3 k20c1_scene.py stills <outdir>
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_render import *
import bpy
from mathutils import Vector

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24
R, L, CH, BORE = 0.43, 1.39, 0.30, 0.86
SP = 1.0
S_TDC = R + L + CH; DECK = S_TDC + 0.04
AX = Vector((0, 0, 1)); WD = Vector((0, 1, 0))
CYLS = []
for k, phi in enumerate([0.0, 180.0, 180.0, 0.0]):
    CYLS.append(dict(name=f"C{k+1}", num=k + 1, x=(k - 1.5) * SP, phi=phi))
FTDC = {1: 0.0, 3: 180.0, 4: 360.0, 2: 540.0}            # compression TDC of each cylinder (0..720)
for c in CYLS:
    c["F"] = FTDC[c["num"]]
    assert abs((c["F"] + c["phi"]) % 360) < 1e-6          # piston really is at TDC there
order = [c["num"] for c in sorted(CYLS, key=lambda c: c["F"])]
assert order == [1, 3, 4, 2], order
FOCUS = CYLS[0]

SEGS = [(0.0, 1.5, 0), (1.5, 6.3, 75), (6.3, 8.3, 180), (8.3, 10.5, 420), (10.5, 12.3, 1920),
        (12.3, 13.5, 5400), (13.5, 14.8, 24000), (14.8, 16.8, None)]
TOP = 42000                                             # 7000 rpm (redline) at the end of FLOOR IT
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
A0 = FOCUS["F"] + 360 - integ(1.5)                     # cylinder 1 starts its intake stroke at t = 1.5
def crank(t): return A0 + integ(t)
def phase(c, a): return (a - c["F"]) % 720            # 0-180 power, 180-360 exhaust, 360-540 intake, 540-720 compression

def piston_s(c, a):
    th = math.radians(a + c["phi"])
    return R * math.cos(th) + math.sqrt(L * L - (R * math.sin(th)) ** 2)
def pin_pos(c, a):
    g = math.radians(a + c["phi"]); return Vector((c["x"], -R * math.sin(g), R * math.cos(g)))
def P(c, s, w=0.0, dx=0.0): return Vector((c["x"] + dx, w, s))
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
    red=mat("red", (0.85, 0.08, 0.06)), valve=mat("valve", (0.85, 0.85, 0.88)), cam=mat("cam", (0.55, 0.55, 0.6)),
    exh=mat("exh", (0.90, 0.35, 0.08)), turb=mat("turb", (0.95, 0.55, 0.12)), wheel=mat("wheel", (1.0, 0.85, 0.40)),
    comp=mat("comp", (0.20, 0.62, 0.75)), intake=mat("intake", (0.14, 0.45, 0.60)), plug=mat("plug", (0.95, 0.95, 0.95)),
    inj=mat("inj", (0.20, 0.75, 0.95)), case=mat("case", (0.16, 0.17, 0.22)), ic=mat("ic", (0.55, 0.60, 0.66)))

parts = {}; LINERS = []
for c in CYLS:
    n = c["name"]
    pis = cyl(f"pis{n}", BORE / 2 - 0.01, 0.50, m=M["piston"], seg=24)
    rings = [cyl(f"ring{n}{i}", BORE / 2 - 0.005, 0.03, m=M["ring"], seg=24) for i in range(2)]
    rod = cyl(f"rod{n}", 0.07, 1.0, m=M["rod"], seg=8)
    lin = half_tube(f"lin{n}", BORE / 2, BORE / 2 + 0.07, DECK - 0.80, m=M["liner"])
    lin.location = P(c, (DECK + 0.80) / 2); LINERS.append(lin)
    vin = [cyl(f"vh_in{n}", 0.15, 0.03, m=M["valve"]), cyl(f"vs_in{n}", 0.025, 0.50, m=M["valve"], seg=6)]
    vex = [cyl(f"vh_ex{n}", 0.13, 0.03, m=M["valve"]), cyl(f"vs_ex{n}", 0.025, 0.50, m=M["valve"], seg=6)]
    plug = cyl(f"plug{n}", 0.05, 0.40, m=M["plug"], seg=8); plug.location = P(c, DECK + 0.18, 0.0)
    inj = cyl(f"inj{n}", 0.035, 0.40, m=M["inj"], seg=8); inj.location = P(c, DECK + 0.02, 0.40)
    inj.rotation_euler = (math.radians(-35), 0, 0)
    parts[n] = dict(pis=pis, rings=rings, rod=rod, vin=vin, vex=vex)

crank_root = bpy.data.objects.new("crank_root", None); bpy.context.scene.collection.objects.link(crank_root)
def cpart(o): o.parent = crank_root; return o
for c in CYLS:
    g = math.radians(c["phi"]); pl = Vector((c["x"], -R * math.sin(g), R * math.cos(g)))
    cpart(cyl(f"pin{c['name']}", 0.22, 0.24, pl, M["crank"], axis="X"))
    for dx in (-0.15, 0.15):
        w = box(f"web{c['name']}{dx}", (0.07, 0.48, R + 0.32), (c["x"] + dx, -(R / 2) * math.sin(g), (R / 2) * math.cos(g)), M["crank"])
        w.rotation_euler = (g, 0, 0); cpart(w)
        # counterweight: half disc opposite the pin (box offset away from the pin)
        cwt = box(f"cw{c['name']}{dx}", (0.07, 0.95, 0.42), (c["x"] + dx, (0.36) * math.sin(g), -(0.36) * math.cos(g)), M["cw"])
        cwt.rotation_euler = (g, 0, 0); cpart(cwt)
xs = [c["x"] for c in CYLS]
mains = [(-2.3, xs[0] - 0.18)] + [(xs[i] + 0.18, xs[i + 1] - 0.18) for i in range(3)] + [(xs[-1] + 0.18, 2.2)]
for x0, x1 in mains: cpart(cyl(f"main{x0:.2f}", 0.27, x1 - x0, ((x0 + x1) / 2, 0, 0), M["crank"], axis="X"))
cpart(cyl("pulley", 0.36, 0.12, (-2.35, 0, 0), M["case"], axis="X", seg=20))
cpart(box("pulleymark", (0.13, 0.06, 0.30), (-2.42, 0, 0.18), M["red"]))
FRONT = xs[0]
def bxx(name, x0, x1, y0, y1, z0, z1, m):
    return box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m)
CASE = [bxx("case_low", FRONT, 2.2, -0.75, 0.75, -1.25, -0.70, M["case"])]
HEAD = [bxx("head", FRONT, 2.2, -0.58, 0.58, DECK, DECK + 0.48, M["head"]),
        bxx("cover", FRONT, 2.2, -0.55, 0.55, DECK + 0.62, DECK + 0.90, M["cover"]),
        bxx("coverred", FRONT + 0.1, 2.1, -0.30, 0.30, DECK + 0.90, DECK + 0.94, M["red"])]   # red cam cover, Type R style
cams = []
for w in (-0.22, 0.22):
    ctr = Vector((0.0, w, DECK + 0.55))
    cyl(f"cam{w}", 0.07, 4.2, ctr, M["cam"], axis="X", seg=10)
    lobes = [(box(f"lobe{c['name']}{w}", (0.12, 0.10, 0.24), (0, 0, 0), M["cam"]), c) for c in CYLS]
    cams.append(dict(w=w, lobes=lobes, center=ctr))

# exhaust ports merge INSIDE the head -> one outlet on the -Y face -> single turbo
OUTLET = Vector((0.0, -0.58, DECK + 0.22))
TURBO = Vector((0.0, -1.20, DECK - 0.15))
COMP = TURBO + Vector((0.62, 0, 0))
PLEN = Vector((0.0, 1.30, DECK + 0.05))
ICOOL = Vector((0.6, 2.25, -0.55))
pipe_path("outlet", [OUTLET, OUTLET + Vector((0, -0.25, 0)), TURBO + Vector((0, 0, 0.30))], 0.13, M["exh"])
torus("tvol", 0.28, 0.13, TURBO, M["turb"], axis="X")
cyl("tcore", 0.16, 0.42, TURBO + Vector((0.20, 0, 0)), M["turb"], axis="X", seg=16)
torus("cvol", 0.30, 0.12, COMP, M["comp"], axis="X")
cyl("ccore", 0.22, 0.24, COMP, M["comp"], axis="X", seg=16)
cyl("hub", 0.05, 0.12, TURBO + Vector((-0.02, 0, 0)), M["wheel"], axis="X", seg=8)
blades = [box(f"blade{i}", (0.05, 0.03, 0.22), TURBO, M["wheel"]) for i in range(7)]
pipe_path("down", [TURBO + Vector((-0.30, 0, -0.05)), TURBO + Vector((-0.55, -0.1, -0.6)), Vector((-0.6, -1.5, -1.4))], 0.12, M["exh"])
pipe_path("cin", [COMP + Vector((0.30, 0, 0)), COMP + Vector((0.8, 0, 0)), COMP + Vector((1.0, -0.4, 0.3))], 0.12, M["intake"])
pipe_path("boost", [COMP + Vector((0, 0, -0.32)), Vector((COMP.x, -1.2, -1.0)), Vector((COMP.x, 0.0, -1.55)),
                    Vector((ICOOL.x, ICOOL.y - 0.3, -1.3)), ICOOL + Vector((0, 0, -0.55))], 0.10, M["comp"])
box("ic", (1.6, 0.22, 1.0), ICOOL, M["ic"])
for i in range(7): box(f"icfin{i}", (0.03, 0.24, 0.96), ICOOL + Vector((-0.66 + 0.22 * i, 0.01, 0)), M["cover"])
pipe_path("icout", [ICOOL + Vector((0, 0, 0.52)), Vector((ICOOL.x, ICOOL.y, PLEN.z)), PLEN + Vector((1.2, 0.35, 0)), PLEN + Vector((1.9, 0, 0))], 0.11, M["comp"])
cyl("plen", 0.24, 3.8, PLEN, M["intake"], axis="X", seg=14)
for c in CYLS:
    pipe_path(f"in{c['name']}", [P(c, DECK + 0.25, 0.58), P(c, DECK + 0.30, 0.95), P(c, DECK + 0.10, 1.12)], 0.09, M["intake"])

cam = make_camera(50)
CUTAWAY_FROM = 8.3          # block liners removed (ghosted) for the multi-cylinder views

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
        for lb, c in cm["lobes"]:
            p = phase(c, a); peak = 470 if cm["w"] > 0 else 250
            ang = math.radians((p - peak) / 2)              # cam turns at half crank speed; lobe points down at peak lift
            dirv = (-AX) * math.cos(ang) + WD * math.sin(ang)
            lb.location = Vector((c["x"], cm["center"].y, cm["center"].z)) + dirv * 0.07
            lb.rotation_mode = "QUATERNION"; lb.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dirv)
    ta = math.radians(min(integ(t) * 2.2, integ(t) * 0.35 + 3000))
    for i, bl in enumerate(blades):
        g = ta + 2 * math.pi * i / len(blades)
        bl.rotation_euler = (g, 0, 0); bl.location = TURBO + Vector((-0.02, -0.12 * math.sin(g), 0.12 * math.cos(g)))
    hide = MODE == "main" and t >= CUTAWAY_FROM
    for o in LINERS: o.hide_render = hide

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
FOC_T = P(FOCUS, 1.55)
CEN = Vector((0.0, 0, 1.0))
KEYS_MAIN = [  # t, pos, target, lens, roll(deg)
    (0.0, FOC_T + Vector((-7.6, 0, 0)), FOC_T, 50, 0),
    (1.5, FOC_T + Vector((-7.6, 0, 0)), FOC_T, 50, 0),
    (5.9, FOC_T + Vector((-6.9, 0, 0)), FOC_T, 50, 0),
    (7.3, FOC_T + Vector((-6.9, 0, 0)), FOC_T, 50, 0),
    (8.6, CEN + Vector((-12.0, -17.5, 4.0)), CEN + Vector((0, 0, 1.0)), 50, 0),
    (10.5, CEN + Vector((-11.0, -18.0, 5.0)), CEN + Vector((0, 0, 1.0)), 50, 0),
    (11.6, Vector((-10.5, -14.0, 12.0)), Vector((0.2, -0.3, 2.3)), 50, 0),
    (14.8, Vector((-14.5, -12.5, 10.0)), Vector((0.2, -0.3, 2.1)), 50, 0),
    (16.8, TURBO + Vector((-2.4, -4.6, 2.0)), TURBO + Vector((0.2, 0.1, 0.1)), 50, 0),
]
KEYS_XRAY = [(0.0, Vector((-22, 0, 1.0)), Vector((0, 0, 1.0)), 50, 0), (99, Vector((-22, 0, 1.0)), Vector((0, 0, 1.0)), 50, 0)]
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
        s = piston_s(c, a)
        d["cyl"][c["name"]] = dict(
            p=phase(c, a), crown=proj(cam, P(c, s + CH)), deck=proj(cam, P(c, DECK)),
            l=proj(cam, P(c, (s + CH + DECK) / 2, -BORE / 2 + 0.05)), r=proj(cam, P(c, (s + CH + DECK) / 2, BORE / 2 - 0.05)),
            export=proj(cam, P(c, DECK + 0.22, -0.30)), exmerge=proj(cam, Vector((c["x"] * 0.5, -0.48, DECK + 0.22))),
            inport=proj(cam, P(c, DECK + 0.25, 0.58)), inmid=proj(cam, P(c, DECK + 0.30, 0.95)),
            inouter=proj(cam, P(c, DECK + 0.10, 1.12)), plen=proj(cam, Vector((c["x"], PLEN.y, PLEN.z))),
            plug=proj(cam, P(c, DECK - 0.02, 0.0)), inj=proj(cam, P(c, DECK - 0.06, 0.34)),
            ivalve=proj(cam, P(c, DECK - 0.02, 0.22)), crank=proj(cam, Vector((c["x"], 0, 0))),
            top=proj(cam, P(c, DECK + 0.95)))
    d["outlet"] = proj(cam, OUTLET); d["outlet2"] = proj(cam, OUTLET + Vector((0, -0.25, 0)))
    d["turbo"] = proj(cam, TURBO); d["turbo_r"] = proj(cam, TURBO + Vector((0, 0, 0.40)))
    d["turbo_in"] = proj(cam, TURBO + Vector((0, 0, 0.30)))
    d["comp"] = proj(cam, COMP); d["comp_out"] = proj(cam, COMP + Vector((0, 0, -0.32)))
    d["boost1"] = proj(cam, Vector((COMP.x, -1.2, -1.0))); d["boost2"] = proj(cam, Vector((COMP.x, 0.0, -1.55)))
    d["ic"] = proj(cam, ICOOL); d["plen"] = proj(cam, PLEN)
    d["head_side"] = proj(cam, Vector((0.9, -0.58, DECK + 0.30)))
    d["crank_front"] = proj(cam, Vector((-1.0, 0, 0)))
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.5, 4.5, 6.6, 8.0, 9.5, 11.5, 13.0, 14.6, 16.6):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        MODE = "xray"; KEYS = KEYS_XRAY
        render_frame(f"{out}/still_xray.png", set_state, 0.0, 1 / FPS, 1)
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
