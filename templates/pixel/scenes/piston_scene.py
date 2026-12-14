"""PACAR PIXEL scene: piston, rings and connecting rod (single cylinder cutaway, 2.0 inline-4 dimensions).
Units: 1 = 100 mm. Bore 82.5, stroke 92.8 (crank radius 46.4), rod 144 centre-to-centre (EA888 gen 3 class), compression
height 31. Exact slider-crank: s(g) = R cos g + sqrt(L^2 - R^2 sin^2 g). Everything static (liner, block, head, plug, pan)
never moves; the crank (pin, web, counterweight, journal) is parented to one empty that turns about X; the rod (small end,
shank, big end, bearing shells, cap, bolts) is parented to an empty at the crank pin that is turned so its +Z points at the
wrist pin. Cutaway: everything static and the piston keep only the +X half (cut face toward the camera at -X).
Ring pack (rings drawn ~1.4x thicker than real for the pixel grid): top compression ring, 2nd ring (taper / scraper),
3-piece oil control ring (2 rails + expander) whose groove has drain holes to the piston interior.
Crank angle a: 0 = firing TDC. phase = a % 720: 0-180 power, 180-360 exhaust, 360-540 intake, 540-720 compression.

usage: python3 piston_scene.py main  <frame0> <frame1> <outdir>
       python3 piston_scene.py xray  <frame0> <frame1> <outdir>
       python3 piston_scene.py stills <outdir>
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_render import *
from mathutils import Vector, Matrix
import bmesh

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24
R, L, CH, BORE = 0.464, 1.44, 0.31, 0.825
RB = BORE / 2; RP = RB - 0.006                      # piston land radius (exaggerated clearance so the wall line reads)
DECK = R + L + CH + 0.006                           # crown 0.6 mm below deck at TDC
HEAD0 = DECK + 0.075                                # combustion chamber roof
# ring pack, z relative to the wrist-pin centre (top, bottom)
G_TOP, G_2ND, G_OIL = (0.262, 0.240), (0.205, 0.180), (0.145, 0.100)
RG = RB - 0.045                                     # groove root radius

# ---------- slow-mo ramp (visual crank deg/s). REAL SPEED = 3000 rpm = 18000 deg/s; FLOOR IT ramps to 6000 rpm ----------
SEGS = [(0.0, 1.5, 0), (1.5, 3.5, 112.5), (3.5, 5.5, 225), (5.5, 7.5, 450), (7.5, 9.5, 1800),
        (9.5, 11.0, 4500), (11.0, 12.5, 18000), (12.5, 14.5, None)]
FLOOR0, FLOOR1 = 18000.0, 36000.0
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w if w is not None else FLOOR0 + (FLOOR1 - FLOOR0) * (t - a) / (b - a)
    return FLOOR1
def integ(t):
    s = 0.0
    for a, b, w in SEGS:
        if t <= a: break
        e = min(t, b)
        if w is None: s += FLOOR0 * (e - a) + (FLOOR1 - FLOOR0) * (e - a) ** 2 / (2 * (b - a))
        else: s += w * (e - a)
    return s
def crank(t): return integ(min(t, 14.5)) if t < 14.5 else integ(14.5) + (t - 14.5) * FLOOR1
def phase(a): return a % 720.0
def piston_s(a):
    g = math.radians(a); return R * math.cos(g) + math.sqrt(L * L - (R * math.sin(g)) ** 2)
def dsdg(a):   # units per rad
    g = math.radians(a); return -R * math.sin(g) - R * R * math.sin(g) * math.cos(g) / math.sqrt(L * L - (R * math.sin(g)) ** 2)
def piston_speed(t):   # m/s at the visual rate (1 unit = 0.1 m)
    return abs(dsdg(crank(t))) * math.radians(rate(t)) * 0.1
def pin_pos(a):
    g = math.radians(a); return Vector((0, -R * math.sin(g), R * math.cos(g)))

# ---------- geometry helpers ----------
def half_solid(name, r, z0, z1, m=None, seg=24):
    """solid half cylinder (x >= 0) along Z from z0 to z1, flat cut face at x = 0."""
    bm = bmesh.new(); ang = [(-math.pi / 2 + math.pi * i / seg) for i in range(seg + 1)]
    b = [bm.verts.new((r * math.cos(a), r * math.sin(a), z0)) for a in ang]
    tp = [bm.verts.new((r * math.cos(a), r * math.sin(a), z1)) for a in ang]
    bm.faces.new(b[::-1]); bm.faces.new(tp)
    for k in range(seg): bm.faces.new((b[k], b[k + 1], tp[k + 1], tp[k]))
    bm.faces.new((b[seg], b[0], tp[0], tp[seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m)

def ring_half(name, r_in, r_out, z0, z1, m):
    o = half_tube(name, r_in, r_out, z1 - z0, m=m); o["z0"] = (z0 + z1) / 2; return o

def extrude_yz(name, pts, x0, x1, m):
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in pts]; b = [bm.verts.new((x1, y, z)) for y, z in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    n = len(pts)
    for i in range(n): j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m)

def parent(o, p): o.parent = p; return o

# ---------- scene ----------
sc = setup_scene(light="STUDIO")
M = dict(piston=mat("piston", (0.82, 0.82, 0.80)), crown=mat("crown", (0.66, 0.64, 0.60)),
         ring1=mat("ring1", (0.10, 0.10, 0.12)), ring2=mat("ring2", (0.26, 0.26, 0.30)), rail=mat("rail", (0.92, 0.92, 0.95)),
         exp=mat("exp", (0.86, 0.46, 0.22)), pin=mat("pin", (0.95, 0.95, 0.98)), rod=mat("rod", (0.36, 0.52, 0.56)),
         cap=mat("cap", (0.30, 0.44, 0.48)), bolt=mat("bolt", (0.85, 0.85, 0.88)), shell=mat("shell", (0.95, 0.58, 0.28)),
         crank=mat("crank", (0.34, 0.38, 0.40)), cw=mat("cw", (0.24, 0.28, 0.30)), liner=mat("liner", (0.46, 0.50, 0.50)),
         jacket=mat("jacket", (0.10, 0.52, 0.52)), block=mat("block", (0.32, 0.44, 0.46)), head=mat("head", (0.40, 0.55, 0.55)),
         plug=mat("plug", (0.92, 0.92, 0.96)), plugc=mat("plugc", (0.85, 0.50, 0.25)), pan=mat("pan", (0.14, 0.18, 0.20)),
         oil=mat("oil", (0.62, 0.40, 0.12)))

# static cutaway: liner, coolant jacket, block wall, head + plug, oil pan
LBOT = L - R + 0.10
ring_half("liner", RB, RB + 0.045, LBOT, DECK, M["liner"]).location = (0, 0, (LBOT + DECK) / 2)
ring_half("jacket", RB + 0.045, RB + 0.135, LBOT + 0.25, DECK - 0.02, M["jacket"]).location = (0, 0, (LBOT + 0.25 + DECK - 0.02) / 2)
ring_half("blockw", RB + 0.135, RB + 0.20, LBOT - 0.15, DECK, M["block"]).location = (0, 0, (LBOT - 0.15 + DECK) / 2)
half_solid("head", RB + 0.20, HEAD0, HEAD0 + 0.36, M["head"])
ring_half("gasket", RB + 0.01, RB + 0.20, DECK, HEAD0, M["cap"]).location = (0, 0, (DECK + HEAD0) / 2)
cyl("plug_body", 0.07, 0.32, (0, 0, HEAD0 + 0.22), M["plug"], seg=10)
cyl("plug_tip", 0.025, 0.05, (0, 0, HEAD0 - 0.01), M["plugc"], seg=8)
box("pan", (0.9, 1.9, 0.10), (0.45, 0, -1.02), M["pan"])
box("panoil", (0.84, 1.6, 0.03), (0.45, 0, -0.96), M["oil"])

# piston (half), built around its wrist-pin centre at local z = 0
piston = bpy.data.objects.new("pistonE", None); sc.collection.objects.link(piston)
RI = 0.31                                            # skirt inner radius
parts = [half_solid("p_crown", RP, G_TOP[0], CH, M["crown"]),
         half_solid("p_g1", RG, G_TOP[1], G_TOP[0], M["piston"]),
         half_solid("p_land2", RP, G_2ND[0], G_TOP[1], M["piston"]),
         ]
o = half_tube("p_g2", RI, RG, G_2ND[0] - G_2ND[1], m=M["piston"]); o.location = (0, 0, sum(G_2ND) / 2); parts.append(o)
half_solid("p_web", RI, G_2ND[1] - 0.02, G_2ND[0], M["piston"])  # crown underside thickness
parts.append(bpy.data.objects["p_web"])
o = half_tube("p_land3", RI, RP, G_2ND[1] - G_OIL[0], m=M["piston"]); o.location = (0, 0, (G_2ND[1] + G_OIL[0]) / 2); parts.append(o)
# oil groove root with drain holes: the root wall exists only away from the cut face (|angle| < 60 deg), so the hole at the
# cut plane is open and the oil path into the piston is visible
o = half_tube("p_g3", RI, RG, G_OIL[0] - G_OIL[1], m=M["piston"], seg=24); o.location = (0, 0, sum(G_OIL) / 2)
parts.append(o)
o = half_tube("p_skirt", RI, RP, G_OIL[1] + 0.30, m=M["piston"]); o.location = (0, 0, (G_OIL[1] - 0.30) / 2); parts.append(o)
for sgn in (-1, 1):   # pin bosses
    parts.append(box(f"p_boss{sgn}", (0.10, 0.10, 0.26), (RI - 0.04, 0, 0.0), M["piston"]))
    parts[-1].location = (0.25 + 0.0 * sgn, 0, 0.0)
rings = [ring_half("ring1", RG + 0.004, RB, *G_TOP[::-1], M["ring1"]),
         ring_half("ring2", RG + 0.004, RB, *G_2ND[::-1], M["ring2"]),
         ring_half("rail_t", RG + 0.012, RB, G_OIL[0] - 0.010, G_OIL[0], M["rail"]),
         ring_half("rail_b", RG + 0.012, RB, G_OIL[1], G_OIL[1] + 0.010, M["rail"]),
         ring_half("expander", RG + 0.004, RB - 0.012, G_OIL[1] + 0.012, G_OIL[0] - 0.012, M["exp"])]
for r_ in rings: r_.location = (0, 0, r_["z0"]); parent(r_, piston)
for p_ in parts: parent(p_, piston)
pin = parent(cyl("wristpin", 0.11, 0.42, (0.14, 0, 0), M["pin"], axis="X", seg=20), piston)
pinh = parent(cyl("wristpin_h", 0.055, 0.43, (0.14, 0, 0), M["piston"], axis="X", seg=12), piston)   # hollow pin look

# crank (parented to an empty that turns about X). Only the far web/counterweight (cut-away crank) so the big end shows.
crankE = bpy.data.objects.new("crankE", None); sc.collection.objects.link(crankE)
parent(cyl("crankpin", 0.24, 0.30, (0.08, 0, R), M["crank"], axis="X", seg=20), crankE)
web = []
for i in range(48):                                   # pin end + counterweight lobe, convex outline in (y, z)
    a = 2 * math.pi * i / 48; web.append((0.30 * math.cos(a), R + 0.30 * math.sin(a)))
for i in range(25):
    a = math.radians(-150 + 120 * i / 24) ; web.append((0.74 * math.cos(a) * 1.0, 0.74 * math.sin(a)))
from scipy.spatial import ConvexHull
hh = ConvexHull(web); webp = [web[i] for i in hh.vertices]
parent(extrude_yz("web", webp, 0.24, 0.40, M["cw"]), crankE)
parent(cyl("journal", 0.28, 0.6, (0.62, 0, 0), M["crank"], axis="X", seg=20), crankE)
parent(cyl("cw_mark", 0.06, 0.02, (0.235, 0, -0.55), M["oil"], axis="X", seg=8), crankE)

# rod (empty at crank pin, +Z toward the wrist pin)
rodE = bpy.data.objects.new("rodE", None); sc.collection.objects.link(rodE); rodE.rotation_mode = "XYZ"
parent(cyl("bigend", 0.34, 0.12, (0, 0, 0), M["rod"], axis="X", seg=24), rodE)
parent(cyl("shell", 0.262, 0.125, (0, 0, 0), M["shell"], axis="X", seg=24), rodE)
parent(cyl("bigpin", 0.24, 0.13, (0, 0, 0), M["crank"], axis="X", seg=20), rodE)
cap = parent(half_solid("cap", 0.36, -0.06, 0.06, M["cap"]), rodE); cap.rotation_euler = (0, math.pi / 2, 0)  # lower half (local -Z side)
for sgn in (-1, 1):
    parent(cyl(f"bolt{sgn}", 0.03, 0.42, (-0.065, sgn * 0.30, -0.02), M["bolt"], seg=8), rodE)
    parent(cyl(f"nut{sgn}", 0.05, 0.05, (-0.065, sgn * 0.30, -0.24), M["bolt"], seg=6), rodE)
shank = [(-0.11, 0.25), (0.11, 0.25), (0.065, L - 0.18), (-0.065, L - 0.18)]
parent(extrude_yz("shank", shank, -0.05, 0.05, M["rod"]), rodE)
parent(extrude_yz("shank_web", [(-0.06, 0.30), (0.06, 0.30), (0.035, L - 0.22), (-0.035, L - 0.22)], -0.062, 0.062, M["cap"]), rodE)
parent(cyl("smallend", 0.17, 0.10, (0, 0, L), M["rod"], axis="X", seg=20), rodE)
parent(cyl("bush", 0.125, 0.105, (0, 0, L), M["shell"], axis="X", seg=20), rodE)

cam = make_camera(50)

def pose(a):
    g = math.radians(a); s = piston_s(a)
    crankE.rotation_euler = (g, 0, 0)
    p = pin_pos(a); rodE.location = p
    d = Vector((0, 0, s)) - p
    rodE.rotation_euler = (math.atan2(-d.y, d.z), 0, 0)
    piston.location = (0, 0, s)

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def ringz(t): return piston_s(crank(t)) + G_2ND[0]
TOP = Vector((0, 0, DECK - 0.05))
KEYS_MAIN = [   # t, pos, target (Vector or callable of t), lens
    (0.0, Vector((-3.9, -1.0, 2.55)), Vector((0, 0, 1.75)), 50),
    (1.5, Vector((-3.9, -1.0, 2.55)), Vector((0, 0, 1.75)), 50),
    (2.05, Vector((-3.9, -1.0, 2.35)), Vector((0, 0, 1.60)), 50),
    (2.4, "ring", "ringt", 50),
    (3.5, "ring", "ringt", 50),
    (3.9, Vector((-3.4, -1.0, 1.95)), Vector((0, -0.05, 1.45)), 50),
    (5.5, Vector((-3.4, -1.0, 1.95)), Vector((0, -0.05, 1.45)), 50),
    (6.2, Vector((-8.2, -1.6, 2.1)), Vector((0, 0, 1.05)), 50),
    (9.4, Vector((-8.0, -2.2, 2.2)), Vector((0, 0, 1.05)), 50),
    (10.1, Vector((-6.2, -4.6, 4.2)), Vector((0.2, 0, 1.05)), 50),
    (12.5, Vector((-5.9, -4.9, 4.2)), Vector((0.2, 0, 1.05)), 50),
    (14.5, Vector((-3.0, -1.4, 3.0)), Vector((0, 0, 1.6)), 50),
]
KEYS_XRAY = [(0.0, Vector((-12, 0, 0.8)), Vector((0, 0, 0.8)), 50), (99, Vector((-12, 0, 0.8)), Vector((0, 0, 0.8)), 50)]
KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
def _res(v, t):
    if v == "ringt": return Vector((0, -0.30, ringz(t) - 0.02))
    if v == "ring": return Vector((0, -0.30, ringz(t) - 0.02)) + Vector((-2.1, -0.05, 0.12))
    return v
def cam_state(t):
    if MODE == "xray": t = 0.0
    for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / (t1 - t0) if t1 > t0 else 1)
            if t0 >= 12.5: k = ((t - t0) / (t1 - t0)) ** 2
            aim(cam, _res(p0, t).lerp(_res(p1, t), k), _res(g0, t).lerp(_res(g1, t), k), l0 + (l1 - l0) * k); return
    t0, p0, g0, l0 = KEYS[-1]; aim(cam, _res(p0, t), _res(g0, t), l0)

def set_state(t): pose(crank(t)); cam_state(t)

def data_for(t):
    a = crank(t); s = piston_s(a); X = -0.02
    d = dict(t=t, a=a, p=phase(a), s=s, v=piston_speed(t))
    P = lambda y, z: proj(cam, Vector((X, y, z)))
    d["crown_l"], d["crown_r"] = P(-RP + 0.02, s + CH), P(RP - 0.02, s + CH)
    d["roof_l"], d["roof_r"] = P(-RB + 0.02, HEAD0), P(RB - 0.02, HEAD0)
    d["crown_c"] = P(0, s + CH); d["plug"] = P(0, HEAD0 - 0.03)
    for side, sg in (("l", -1), ("r", 1)):
        d[f"r1_{side}"] = P(sg * (RB - 0.02), s + sum(G_TOP) / 2)
        d[f"r2_{side}"] = P(sg * (RB - 0.02), s + sum(G_2ND) / 2)
        d[f"ro_{side}"] = P(sg * (RB - 0.02), s + sum(G_OIL) / 2)
        d[f"land_{side}"] = P(sg * (RB - 0.003), s + G_TOP[0] + 0.02)      # crevice above the top ring
        d[f"gap1_{side}"] = P(sg * (RB - 0.003), s + G_TOP[1] - 0.012)     # between ring 1 and 2
        d[f"wall_top_{side}"] = P(sg * RB, DECK)
        d[f"wall_bot_{side}"] = P(sg * RB, LBOT)
        d[f"wall_oil_{side}"] = P(sg * RB, s + G_OIL[1] - 0.01)            # just below the oil ring
        d[f"hole_{side}"] = P(sg * (RI - 0.02), s + sum(G_OIL) / 2 - 0.01)
        d[f"under_{side}"] = P(sg * 0.22, s - 0.32)
        d[f"sump_{side}"] = P(sg * 0.35, -0.93)
        d[f"crown_e_{side}"] = P(sg * 0.25, s + CH)
    d["pin"] = proj(cam, Vector((-0.08, 0, s)))
    pp = pin_pos(a)
    d["crankpin"] = proj(cam, pp + Vector((-0.07, 0, 0)))
    d["rodmid"] = proj(cam, (pp + Vector((0, 0, s))) / 2 + Vector((-0.06, 0, 0)))
    g = math.radians(a)
    d["cw"] = proj(cam, Vector((0.24, 0.55 * math.sin(g), -0.55 * math.cos(g))))
    d["axis"] = proj(cam, Vector((0.0, 0, 0)))
    d["skirt"] = P(-RP + 0.01, s - 0.15)
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.0, 3.0, 4.5, 6.6, 8.5, 10.5, 12.0, 14.4):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def st(tt): pose(tt * 18000.0); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", st, t, 1 / FPS, 5)
            continue
        dpf = rate(t) / FPS
        k = 1 if dpf < 30 else min(8, int(math.ceil(dpf / 30)) + 1)
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        set_state(t); data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
