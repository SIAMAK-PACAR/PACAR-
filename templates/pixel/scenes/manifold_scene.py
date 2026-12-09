"""PACAR PIXEL scene: the EXHAUST MANIFOLD (EXHAUST & FUEL, 2026-12-10). Built on the valvetrain scene (DOHC inline-4,
firing order 1-3-4-2, exact flat-tappet cam lift, cams at half crank speed) plus a modelled 4-into-1 manifold:
head flange, one runner per exhaust port, merging collector, downpipe with a lambda-sensor boss. The manifold colour
follows a heat value (dull iron -> dark red -> red/orange glow at full load; glow exaggerated, stated on screen).
Fixed parts (head, manifold, liners, sprocket centres) never move. Units: 1 = 100 mm.

usage: python3 manifold_scene.py main  <frame0> <frame1> <outdir>
       python3 manifold_scene.py xray  <frame0> <frame1> <outdir>
       python3 manifold_scene.py stills <outdir>
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_render import *
from mathutils import Vector, Matrix
import bmesh

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24
R, L, CH, BORE, SP = 0.43, 1.45, 0.30, 0.82, 0.92
DECK = R + L + CH + 0.07
PHI = [0.0, 180.0, 180.0, 0.0]                 # crank pin angle per cylinder 1..4
FIRE = [0.0, 540.0, 180.0, 360.0]              # firing TDC (crank deg) per cylinder: order 1-3-4-2
XK = [(k - 1.5) * SP for k in range(4)]
ALPHA = math.radians(20)                       # valve angle from vertical
VX = 0.19                                      # valve x offset from bore centre
VY = 0.19                                      # valve seat y offset
U_TOP, RB, LMAX, WLOBE = 0.95, 0.16, 0.10, math.radians(50)
U_SEAT, BUCKET_H = 0.36, 0.14
AX = {"in": Vector((0, math.sin(ALPHA), math.cos(ALPHA))), "ex": Vector((0, -math.sin(ALPHA), math.cos(ALPHA)))}
SEATY = {"in": VY, "ex": -VY}
PEAK = {"in": 470.0, "ex": 250.0}              # crank deg after firing TDC
def seat(k, side, dx): return Vector((XK[k] + dx, SEATY[side], DECK + 0.03))
CAMC = {s: Vector((0, SEATY[s], DECK + 0.03)) + AX[s] * (U_TOP + RB) for s in ("in", "ex")}
X_CHAIN = 1.5 * SP + 0.72
R_CRK, R_CAM, N_CRK, N_CAM = 0.24, 0.48, 18, 36

# ---------- slow-mo ramp (visual crank deg/s): 2000 rpm = 12000 deg/s real speed ----------
SEGS = [(0.0, 1.5, 0), (1.5, 6.3, 75), (6.3, 8.3, 150), (8.3, 10.5, 300), (10.5, 12.3, 1200),
        (12.3, 13.5, 3000), (13.5, 14.8, 12000), (14.8, 16.8, None)]
FLOOR0, FLOOR1 = 12000.0, 36000.0        # floor it to 6000 rpm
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
A0 = 705.0 - integ(1.5)                        # cylinder 1 is 15 deg before its firing TDC at t = 1.5
def crank(t): return A0 + integ(t)
def phase(k, a): return (a - FIRE[k]) % 720    # 0-180 power, 180-360 exhaust, 360-540 intake, 540-720 compression

# ---------- lobe profile + exact flat-tappet lift ----------
def lobe_poly(n=72):
    pts = []
    for i in range(n):
        ph = 2 * math.pi * i / n; d = (ph + math.pi) % (2 * math.pi) - math.pi
        r = RB + (LMAX * math.cos(math.pi * d / (2 * WLOBE)) ** 2 if abs(d) < WLOBE else 0.0)
        pts.append((r * math.cos(ph), r * math.sin(ph)))      # nose along local +u (ph = 0)
    from scipy.spatial import ConvexHull
    h = ConvexHull(pts); return [pts[i] for i in h.vertices]
LOBE = lobe_poly()
def lift_of(delta):   # delta = lobe rotation away from nose-at-tappet (rad)
    c, s = math.cos(delta), math.sin(delta)
    return max(0.0, max(u * c - w * s for u, w in LOBE) - RB)
def cam_angle(a): return a / 2.0               # cams at half crank speed, same sense of rotation
def delta_for(k, side, a):
    # lobe of cylinder k points at the tappet when crank a = FIRE[k] + PEAK (+720 n)
    return math.radians(cam_angle(a) - (FIRE[k] + PEAK[side]) / 2.0)
def lift(k, side, a): return lift_of(delta_for(k, side, a))
def piston_s(k, a):
    g = math.radians(a + PHI[k]); return R * math.cos(g) + math.sqrt(L * L - (R * math.sin(g)) ** 2)
def pin_pos(k, a):
    g = math.radians(a + PHI[k]); return Vector((XK[k], -R * math.sin(g), R * math.cos(g)))

# ---------- scene ----------
sc = setup_scene(light="STUDIO")
M = dict(piston=mat("piston", (0.80, 0.80, 0.78)), ring=mat("ring", (0.10, 0.10, 0.12)), rod=mat("rod", (0.40, 0.46, 0.50)),
         crank=mat("crank", (0.30, 0.36, 0.38)), cw=mat("cw", (0.20, 0.26, 0.28)), liner=mat("liner", (0.30, 0.42, 0.44)),
         head=mat("head", (0.38, 0.52, 0.52)), valve=mat("valve", (0.88, 0.88, 0.90)), spring=mat("spring", (0.20, 0.85, 0.80)),
         bucket=mat("bucket", (0.92, 0.80, 0.55)), cam=mat("cam", (0.86, 0.48, 0.24)), lobe=mat("lobe", (1.0, 0.62, 0.30)),
         sprk=mat("sprk", (0.50, 0.34, 0.24)), link=mat("link", (0.70, 0.72, 0.76)), link2=mat("link2", (0.95, 0.80, 0.40)),
         mark=mat("mark", (1.0, 1.0, 1.0)), runner=mat("runner", (0.16, 0.50, 0.55)), exh=mat("exh", (0.75, 0.35, 0.18)),
         pan=mat("pan", (0.12, 0.16, 0.18)), guide=mat("guide", (0.15, 0.17, 0.20)))

def oriented(o, axis):
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(axis); return o

# helix spring (unit length along +Z), scaled per frame
def make_spring(name, r=0.095, wire=0.02, turns=6.5, seg=10):
    bm = bmesh.new(); rings = []; n = int(turns * seg)
    for i in range(n + 1):
        th = 2 * math.pi * i / seg; z = i / n
        c = Vector((r * math.cos(th), r * math.sin(th), z)); tdir = Vector((-math.sin(th), math.cos(th), 0.0)).normalized()
        nrm = Vector((math.cos(th), math.sin(th), 0)); bnm = tdir.cross(nrm)
        rings.append([bm.verts.new(c + (nrm * math.cos(2 * math.pi * j / 6) + Vector((0, 0, 1)) * math.sin(2 * math.pi * j / 6)) * wire) for j in range(6)])
    for a, b in zip(rings, rings[1:]):
        for j in range(6): bm.faces.new((a[j], a[(j + 1) % 6], b[(j + 1) % 6], b[j]))
    return mesh_obj(name, bm, M["spring"])

valves = []   # dict(k, side, dx, head, stem, bucket, spring)
for k in range(4):
    for side in ("in", "ex"):
        for dx in (-VX, VX):
            ax = AX[side]; rh = 0.14 if side == "in" else 0.12
            hd = oriented(cyl(f"vh{k}{side}{dx}", rh, 0.05, m=M["valve"], seg=16, r2=0.05), ax)
            st = oriented(cyl(f"vs{k}{side}{dx}", 0.028, U_TOP - BUCKET_H, m=M["valve"], seg=6), ax)
            bk = oriented(cyl(f"bk{k}{side}{dx}", 0.13, BUCKET_H, m=M["bucket"], seg=16), ax)
            sp = oriented(make_spring(f"sp{k}{side}{dx}"), ax)
            ret = oriented(cyl(f"rt{k}{side}{dx}", 0.11, 0.025, m=M["valve"], seg=12), ax)
            valves.append(dict(k=k, side=side, dx=dx, hd=hd, st=st, bk=bk, sp=sp, ret=ret))

pist = []
for k in range(4):
    p = cyl(f"pis{k}", BORE / 2 - 0.01, 0.55, m=M["piston"], seg=24)
    rg = [cyl(f"ring{k}{i}", BORE / 2 - 0.004, 0.03, m=M["ring"], seg=24) for i in range(2)]
    rod = cyl(f"rod{k}", 0.075, 1.0, m=M["rod"], seg=8)
    lin = half_tube(f"lin{k}", BORE / 2, BORE / 2 + 0.07, DECK - 0.95, m=M["liner"]); lin.location = (XK[k], 0, (DECK + 0.95) / 2)
    pist.append((p, rg, rod))

crank_parts = []
for k in range(4):
    g = math.radians(PHI[k]); pl = Vector((0, -R * math.sin(g), R * math.cos(g)))
    o = cyl(f"pin{k}", 0.22, 0.40, (XK[k], pl.y, pl.z), M["crank"], axis="X"); crank_parts.append(("pin", o, PHI[k], XK[k]))
    for dx in (-0.25, 0.25):
        w = box(f"web{k}{dx}", (0.10, 0.50, R + 0.30), (XK[k] + dx, 0, 0), M["crank"]); crank_parts.append(("web", w, PHI[k], XK[k] + dx))
        cyl(f"cw{k}{dx}", 0.58, 0.10, (XK[k] + dx, 0, 0), M["cw"], axis="X", seg=24)
for x0, x1 in [(-2.0, XK[0] - 0.30)] + [(XK[k] + 0.30, XK[k + 1] - 0.30) for k in range(3)] + [(XK[3] + 0.30, X_CHAIN)]:
    cyl(f"main{x0}", 0.28, x1 - x0, ((x0 + x1) / 2, 0, 0), M["crank"], axis="X")
box("pan", (3.9, 1.4, 0.32), (0.15, 0, -1.05), M["pan"])

# head: cut at cylinder-1 centre plane so the front valves of cylinder 1 are visible
hx0, hx1 = XK[0], X_CHAIN - 0.08
box("head", (hx1 - hx0, 1.5, 0.32), ((hx0 + hx1) / 2, 0, DECK + 0.16), M["head"])
box("headfront_low", (0.25, 1.5, 0.10), (XK[0] - 0.42, 0, DECK + 0.05), M["head"])   # thin front wall below the valves
for k in range(4):
    pipe_path(f"run{k}", [Vector((XK[k], 0.76, DECK + 0.18)), Vector((XK[k], 1.15, DECK + 0.30)), Vector((XK[k], 1.35, DECK + 0.05))], 0.10, M["runner"])
cyl("plenum", 0.22, 3.6, (0.05, 1.45, DECK - 0.05), M["runner"], axis="X", seg=14)
# ---- exhaust manifold: 4-into-1 ----
MAN = mat("manifold", (0.42, 0.36, 0.32))
COLL = Vector((0.0, -1.62, DECK - 1.30))         # collector merge point
DOWN = Vector((0.0, -1.62, -0.25))               # downpipe end (on to the catalyst)
def runner_pts(k):
    x = XK[k] - VX * 0.0
    return [Vector((x, -0.74, DECK + 0.16)), Vector((x, -1.05, DECK + 0.14)), Vector((x * 0.75, -1.42, DECK - 0.20)),
            Vector((x * 0.32, -1.58, DECK - 0.80)), COLL + Vector((x * 0.06, 0, 0.12))]
box("flange", (3.3, 0.08, 0.42), (0.0, -0.80, DECK + 0.16), MAN)
for k in range(4):
    pipe_path(f"exm{k}", runner_pts(k), 0.13, MAN)
cyl("collector", 0.30, 0.55, COLL + Vector((0, 0, -0.10)), MAN, seg=18, r2=0.36)
cyl("downpipe", 0.20, (COLL.z - 0.35) - DOWN.z, Vector((0, COLL.y, (COLL.z - 0.35 + DOWN.z) / 2)), MAN, seg=16)
cyl("dpflange", 0.30, 0.06, Vector((0, COLL.y, DOWN.z)), mat("dpfl", (0.30, 0.30, 0.32)), seg=16)
LAMBDA = Vector((0.0, COLL.y - 0.24, COLL.z - 0.75))
cyl("lambda", 0.06, 0.34, LAMBDA, mat("lambda", (0.85, 0.82, 0.70)), axis="Y", seg=10)
cyl("lambdaboss", 0.10, 0.10, LAMBDA + Vector((0, 0.14, 0)), MAN, axis="Y", seg=10)
COLD, WARM, HOT = (0.42, 0.36, 0.32), (0.80, 0.20, 0.08), (1.0, 0.55, 0.12)
def heat(t):
    if MODE == "xray": return 0.55
    if t < 12.3: return 0.0
    if t < 14.8: return 0.45 * (t - 12.3) / 2.5
    return min(1.0, 0.45 + 0.55 * (t - 14.8) / 1.4)
def heat_col(h):
    if h < 0.5: a, b, k = COLD, WARM, h / 0.5
    else: a, b, k = WARM, HOT, (h - 0.5) / 0.5
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
def exhaust_path(k, a, mid):
    """projected particle path for cylinder k: chamber -> exhaust valve gap -> port -> runner -> collector -> downpipe"""
    x = XK[k] - VX
    pts = [mid, seat(k, "ex", -VX) - AX["ex"] * lift(k, "ex", a), Vector((x, -0.50, DECK + 0.17))] + runner_pts(k) + [COLL + Vector((0, 0, -0.35)), DOWN]
    return pts

# camshafts + lobes (lobe meshes built in the cam's rotation plane, nose toward the tappet at rotation 0)
cam_objs = []
for side in ("in", "ex"):
    C = CAMC[side]
    cyl(f"camshaft{side}", 0.075, X_CHAIN - (XK[0] - 0.45), Vector(((XK[0] - 0.45 + X_CHAIN) / 2, C.y, C.z)), M["cam"], axis="X", seg=10)
    d0 = -AX[side]; n0 = Vector((1, 0, 0)).cross(d0)
    for k in range(4):
        for dx in (-VX, VX):
            bm = bmesh.new(); vs0, vs1 = [], []
            for u, w in LOBE:
                p = d0 * u + n0 * w
                vs0.append(bm.verts.new((-0.055, p.y, p.z))); vs1.append(bm.verts.new((0.055, p.y, p.z)))
            bm.faces.new(vs0[::-1]); bm.faces.new(vs1)
            for i in range(len(LOBE)):
                j = (i + 1) % len(LOBE); bm.faces.new((vs0[i], vs0[j], vs1[j], vs1[i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            o = mesh_obj(f"lobe{side}{k}{dx}", bm, M["lobe"]); o.location = (XK[k] + dx, C.y, C.z)
            cam_objs.append((o, k, side))

# timing drive at the rear: crank sprocket 18 T, cam sprockets 36 T, chain on the convex hull
sprockets = []
def sprocket(name, ctr, r, nt, ratio):
    disc = cyl(name, r - 0.02, 0.07, ctr, M["sprk"], axis="X", seg=32)
    teeth = []
    for i in range(nt):
        tb = box(f"{name}t{i}", (0.07, 0.05, 0.07), ctr, M["sprk"]); teeth.append((tb, 2 * math.pi * i / nt))
    mk = box(f"{name}mk", (0.075, 0.07, 0.07), ctr, M["mark"])
    hubc = cyl(f"{name}hub", 0.09, 0.09, ctr, M["guide"], axis="X", seg=12)
    sprockets.append(dict(ctr=Vector(ctr), r=r, teeth=teeth, mark=mk, ratio=ratio))
sprocket("sk_crank", (X_CHAIN, 0, 0), R_CRK, N_CRK, 1.0)
for side in ("in", "ex"): sprocket(f"sk_{side}", (X_CHAIN, CAMC[side].y, CAMC[side].z), R_CAM, N_CAM, 0.5)
def chain_path():
    pts = []
    for (cy, cz, r) in ((0, 0, R_CRK + 0.035), (CAMC["in"].y, CAMC["in"].z, R_CAM + 0.035), (CAMC["ex"].y, CAMC["ex"].z, R_CAM + 0.035)):
        for i in range(720): a = 2 * math.pi * i / 720; pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    from scipy.spatial import ConvexHull
    h = ConvexHull(pts); P = [pts[i] for i in h.vertices]            # counter-clockwise in (y, z) = direction of rotation
    P.append(P[0]); cum = [0.0]
    for a, b in zip(P, P[1:]): cum.append(cum[-1] + math.dist(a, b))
    return P, cum
CPATH, CCUM = chain_path(); CLEN = CCUM[-1]
PITCH = 2 * math.pi * (R_CRK + 0.035) / N_CRK
NLINK = int(round(CLEN / PITCH)); PITCH = CLEN / NLINK
def chain_at(s):
    s %= CLEN
    import bisect
    i = max(0, min(len(CCUM) - 2, bisect.bisect_right(CCUM, s) - 1))
    a, b = CPATH[i], CPATH[i + 1]; seg = CCUM[i + 1] - CCUM[i] or 1e-9; k = (s - CCUM[i]) / seg
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k), math.atan2(b[1] - a[1], b[0] - a[0])
links = [box(f"link{i}", (0.06, PITCH * 0.95, 0.045), (X_CHAIN, 0, 0), M["link"] if i % 2 else M["link2"]) for i in range(NLINK)]
# fixed chain guide (tensioner side, never moves)
box("guide", (0.05, 0.06, 2.0), (X_CHAIN, -0.62, 1.55), M["guide"]).rotation_euler = (math.radians(-6), 0, 0)

cam = make_camera(50)

def pose(a):
    g = math.radians(a)
    for kind, o, phi, x in crank_parts:
        gg = math.radians(a + phi)
        if kind == "pin": o.location = (x, -R * math.sin(gg), R * math.cos(gg))
        else: o.rotation_euler = (gg, 0, 0); o.location = (x, -(R / 2) * math.sin(gg), (R / 2) * math.cos(gg))
    for k, (p, rg, rod) in enumerate(pist):
        s = piston_s(k, a)
        p.location = (XK[k], 0, s + CH - 0.275)
        for i, r in enumerate(rg): r.location = (XK[k], 0, s + CH - 0.06 - 0.08 * i)
        place_between(rod, pin_pos(k, a), Vector((XK[k], 0, s)), (1, 1))
    for v in valves:
        ax = AX[v["side"]]; S0 = seat(v["k"], v["side"], v["dx"]); lf = lift(v["k"], v["side"], a)
        v["hd"].location = S0 - ax * lf
        v["st"].location = S0 + ax * ((U_TOP - BUCKET_H) / 2 - lf)
        v["bk"].location = S0 + ax * (U_TOP - BUCKET_H / 2 - lf)
        v["ret"].location = S0 + ax * (U_TOP - BUCKET_H - 0.012 - lf)
        v["sp"].location = S0 + ax * U_SEAT; v["sp"].scale = (1, 1, (U_TOP - BUCKET_H - lf) - U_SEAT)
    for o, k, side in cam_objs:
        o.rotation_euler = (delta_for(k, side, a), 0, 0)
    for sk in sprockets:
        rot = math.radians(a) * sk["ratio"]; c = sk["ctr"]
        for tb, th in sk["teeth"]:
            ang = th + rot; tb.location = c + Vector((0, (sk["r"]) * math.cos(ang), (sk["r"]) * math.sin(ang))); tb.rotation_euler = (ang, 0, 0)
        ang = rot + math.pi / 2; sk["mark"].location = c + Vector((-0.01, (sk["r"] - 0.12) * math.cos(ang), (sk["r"] - 0.12) * math.sin(ang)))
    s0 = math.radians(a) * (R_CRK + 0.035)
    for i, lk in enumerate(links):
        (y, z), ang = chain_at(s0 + i * PITCH)
        lk.location = (X_CHAIN, y, z); lk.rotation_euler = (ang, 0, 0)

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
F1 = Vector((XK[0] - VX, -0.55, DECK - 0.25))
MC = Vector((0.0, -1.2, DECK - 0.45))
KEYS_MAIN = [   # t, pos, target, lens
    (0.0, F1 + Vector((-10.5, 0, 0.6)), F1, 50),
    (1.5, F1 + Vector((-10.5, 0, 0.6)), F1, 50),
    (6.3, F1 + Vector((-9.9, 0, 0.3)), F1, 50),
    (7.1, MC + Vector((-8.0, -11.5, 5.5)), MC + Vector((0.2, 0, 0.1)), 50),
    (8.3, MC + Vector((-7.6, -11.8, 5.3)), MC + Vector((0.2, 0, 0.1)), 50),
    (9.0, MC + Vector((0.6, -15.5, 1.0)), MC + Vector((0.4, 0, -0.3)), 50),
    (10.5, MC + Vector((0.6, -15.5, 1.0)), MC + Vector((0.4, 0, -0.3)), 50),
    (12.3, MC + Vector((0.3, -13.8, 0.6)), MC + Vector((0.2, 0, -0.5)), 50),
    (13.0, MC + Vector((7.0, -11.0, 6.5)), MC + Vector((0.3, 0, -0.1)), 50),
    (14.8, MC + Vector((5.6, -12.0, 6.2)), MC + Vector((0.3, 0, -0.1)), 50),
    (16.8, COLL + Vector((2.6, -5.2, 2.8)), COLL + Vector((0.0, 0, 0.5)), 50),
]
KEYS_XRAY = [(0.0, Vector((0.4, -20, 1.2)), Vector((0.4, 0, 1.2)), 50), (99, Vector((0.4, -20, 1.2)), Vector((0.4, 0, 1.2)), 50)]
KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
def cam_state(t):
    if MODE == "xray": t = 0.0
    for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / (t1 - t0) if t1 > t0 else 1)
            if t0 >= 14.8: k = ((t - t0) / (t1 - t0)) ** 2
            aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
    t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

def set_state(t): pose(crank(t)); cam_state(t); MAN.diffuse_color = (*heat_col(heat(t)), 1.0)

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def P2(v): p = proj(cam, v); return [p[0], p[1]]
def data_for(t):
    a = crank(t); d = dict(t=t, a=a, heat=heat(t), cyl={})
    for k in range(4):
        s = piston_s(k, a); x = XK[k]
        mid = Vector((x - VX, 0, (s + CH + DECK) / 2))
        d["cyl"][str(k)] = dict(
            p=phase(k, a), crown=proj(cam, Vector((x - VX, 0, s + CH))), deck=proj(cam, Vector((x - VX, 0, DECK))),
            l=proj(cam, Vector((x - VX, -0.36, (s + CH + DECK) / 2))), r=proj(cam, Vector((x - VX, 0.36, (s + CH + DECK) / 2))),
            plug=proj(cam, Vector((x - VX, 0, DECK - 0.01))), lex=lift(k, "ex", a), lin=lift(k, "in", a),
            path=[P2(v) for v in exhaust_path(k, a, mid)], runner=P2(runner_pts(k)[2]))
    d["valve_ex"] = P2(seat(0, "ex", -VX) - AX["ex"] * lift(0, "ex", a) + Vector((-0.1, 0, 0)))
    d["port"] = P2(Vector((XK[0] - VX, -0.55, DECK + 0.17)))
    d["piston"] = P2(Vector((XK[0] - VX - 0.3, 0, piston_s(0, a) + CH - 0.25)))
    d["flange"] = P2(Vector((XK[0] - 0.2, -0.84, DECK + 0.30)))
    d["coll"] = P2(COLL + Vector((0, -0.3, -0.1))); d["lambda"] = P2(LAMBDA + Vector((0, -0.17, 0)))
    d["down"] = P2(DOWN + Vector((0, 0, 0.3)))
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 3.6, 5.5, 7.6, 9.6, 11.5, 13.8, 16.7):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def st(tt): pose(A0 + tt * 12000.0); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", st, t, 1 / FPS, 5)
            continue
        dpf = rate(t) / FPS
        k = 1 if dpf < 30 else min(8, int(math.ceil(dpf / 30)) + 1)
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        set_state(t); data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
