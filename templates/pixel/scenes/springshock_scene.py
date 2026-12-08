"""PACAR PIXEL scene: spring vs shock absorber - who does what (2026-12-09, SUSPENSION, ice-blue palette).
Two identical quarter-car corners hit the same 60 mm x 0.5 m bump at 30 km/h, simulated as a real quarter-car model
(qcar_sim.py: sprung 350 kg, unsprung 45 kg, spring 24 N/mm, tyre 220 N/mm, tyre can lift off):
  corner B (right,  x=0):  spring + shock (bump 1400 Ns/m, rebound 2800 Ns/m - rebound stiffer like real dampers)
  corner A (left,   x=-10.5): spring only (60 Ns/m of friction) -> keeps bouncing, wheel hops.
Visual: 1 unit = 100 mm horizontally; vertical motion and bump height exaggerated x2.5 (stated on screen).
Damper: tube fixed to the wheel side, piston + rod fixed to the body (top mount); tube cutaway faces the camera.
usage: python3 springshock_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_render import *
from mathutils import Vector
import bmesh
import numpy as np
import qcar_sim as Q

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24
EX = 25.0                          # metres -> units (10) x 2.5 exaggeration, vertical motion only
RW, ZW0 = 3.2, 3.2                 # wheel radius, static wheel-centre height
TUBE_LO, TUBE_LEN, RIN, ROUT = 0.3, 4.0, 0.40, 0.47
SEAT, TOP0, ROD = 1.6, 11.0, 5.0   # spring seat above hub, static top mount z, rod length (piston = top - ROD)
XA = -10.5                         # corner A (spring only) x position (side by side, same road height)
LBU = Q.LB * 10                    # bump length in units

# ---- simulation, tabulated ----
SIM = {"B": Q.sim(1400, 2800, t0=-0.05, t1=4.2), "A": Q.sim(60, 60, t0=-0.05, t1=4.2)}
def st(corner, tau):
    a = SIM[corner]; i = np.searchsorted(a[:, 0], tau); i = max(1, min(len(a) - 1, i))
    k = (tau - a[i - 1, 0]) / (a[i, 0] - a[i - 1, 0]); r = a[i - 1] + (a[i] - a[i - 1]) * k
    return dict(zs=r[1], zu=r[2], road=r[3], vrel=r[4], tyre=r[5])

# ---- slow-mo ramp: real seconds per video second ----
SEGS = [(0.0, 1.5, 0.0), (1.5, 5.5, 1 / 160), (5.5, 7.5, 1 / 80), (7.5, 9.5, 1 / 40), (9.5, 11.5, 1 / 10),
        (11.5, 13.5, 1 / 4), (13.5, 16.5, 1.0)]
TAU0 = -0.008
def tau_of(t):
    s = TAU0
    for a, b, w in SEGS:
        if t <= a: break
        s += w * (min(t, b) - a)
    if t > 16.5: s += (t - 16.5)
    return s
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 1.0

# ---- scene ----
sc = setup_scene(light="STUDIO")
M = dict(tyre=mat("tyre", (0.10, 0.11, 0.13)), rim=mat("rim", (0.78, 0.82, 0.88)), hub=mat("hub", (0.36, 0.40, 0.46)),
         tube=mat("tube", (0.30, 0.46, 0.62)), rod=mat("rod", (0.92, 0.94, 0.96)), piston=mat("piston", (0.95, 0.80, 0.35)),
         hole=mat("hole", (0.05, 0.05, 0.08)), spring=mat("spring", (0.35, 0.80, 1.0)), body=mat("body", (0.86, 0.90, 0.96)),
         body2=mat("body2", (0.30, 0.40, 0.55)), road=mat("road", (0.20, 0.22, 0.28)), line=mat("line", (0.95, 0.95, 0.85)),
         bump=mat("bump", (0.95, 0.78, 0.20)), mount=mat("mount", (0.20, 0.24, 0.30)))

def make_spring(name, r=0.85, wire=0.12, turns=6.0, seg=14, Lnom=6.0):
    bm = bmesh.new(); rings = []; n = int(turns * seg)
    for i in range(n + 1):
        th = 2 * math.pi * i / seg; z = i / n
        c = Vector((r * math.cos(th), r * math.sin(th), z)); nrm = Vector((math.cos(th), math.sin(th), 0))
        rings.append([bm.verts.new(c + nrm * math.cos(2 * math.pi * j / 6) * wire + Vector((0, 0, math.sin(2 * math.pi * j / 6) * wire / Lnom))) for j in range(6)])
    for a, b in zip(rings, rings[1:]):
        for j in range(6): bm.faces.new((a[j], a[(j + 1) % 6], b[(j + 1) % 6], b[j]))
    return mesh_obj(name, bm, M["spring"])

def bump_mesh(name):
    bm = bmesh.new(); n = 24; prof = []
    for i in range(n + 1):
        u = -LBU / 2 + LBU * i / n; prof.append((u, Q.HB * EX * math.cos(math.pi * u / LBU) ** 2))
    f0 = [bm.verts.new((u, -1.2, h)) for u, h in prof]; f1 = [bm.verts.new((u, 3.2, h)) for u, h in prof]
    for i in range(n): bm.faces.new((f0[i], f0[i + 1], f1[i + 1], f1[i]))
    bm.faces.new(f0[::-1]); bm.faces.new(f1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, M["bump"])

CORNERS = {}
def corner(name, x0, shock):
    z0 = 0.0; o = dict(z0=z0, x0=x0, shock=shock, objs=[])
    def k(x): o["objs"].append(x); return x
    o["road"] = k(box(f"{name}road", (10.8, 4.4, 0.4), (x0 + 1.0, 1.0, z0 - 0.2), M["road"]))
    o["dash"] = [k(box(f"{name}dash{i}", (1.4, 0.3, 0.05), (0, -0.9, z0 + 0.01), M["line"])) for i in range(5)]
    o["bump"] = k(bump_mesh(f"{name}bump")); o["bump"].location = (0, 0, z0)
    o["tyre"] = k(cyl(f"{name}tyre", RW, 2.0, (0, 1.45, 0), M["tyre"], seg=32, axis="Y"))
    o["rim"] = k(cyl(f"{name}rim", 2.1, 2.06, (0, 1.45, 0), M["rim"], seg=28, axis="Y"))
    o["spokes"] = [k(box(f"{name}spk{i}", (0.42, 0.2, 1.9), (0, 0.38, 0), M["hub"])) for i in range(5)]
    o["hub"] = k(box(f"{name}hub", (1.1, 0.6, 1.1), (0, 0.1, 0), M["hub"]))
    if shock:
        o["tube"] = k(half_tube(f"{name}tube", RIN, ROUT, TUBE_LEN, M["tube"])); o["tube"].rotation_euler = (0, 0, math.pi / 2)
        o["tubecap"] = k(cyl(f"{name}cap", ROUT, 0.12, (0, 0, 0), M["tube"], seg=16))
        o["piston"] = k(cyl(f"{name}pis", RIN - 0.01, 0.28, (0, 0, 0), M["piston"], seg=16))
        o["holes"] = [k(box(f"{name}hole{i}", (0.09, 0.1, 0.3), (0, 0, 0), M["hole"])) for i in range(2)]
        o["rod"] = k(cyl(f"{name}rod", 0.13, ROD, (0, 0, 0), M["rod"], seg=10))
    else:
        o["post"] = k(cyl(f"{name}post", 0.30, SEAT - TUBE_LO, (0, 0, 0), M["mount"], seg=10))
    o["seat"] = k(cyl(f"{name}seat", 1.05, 0.12, (0, 0, 0), M["mount"], seg=20))
    o["spring"] = k(make_spring(f"{name}spring"))
    o["topseat"] = k(cyl(f"{name}tseat", 1.05, 0.15, (0, 0, 0), M["mount"], seg=20))
    o["body"] = k(box(f"{name}body", (8.0, 3.6, 1.5), (0, 0.6, 0), M["body"]))
    o["sill"] = k(box(f"{name}sill", (8.0, 0.2, 0.3), (0, -1.22, 0), M["body2"]))
    CORNERS[name] = o
corner("B", 0.0, True)
corner("A", XA, False)
cam = make_camera(50)

def pose_corner(name, tau):
    o = CORNERS[name]; s = st(name, tau); z0 = o["z0"]; X = o["x0"]
    zu = z0 + ZW0 + s["zu"] * EX; top = z0 + TOP0 + s["zs"] * EX
    ang = -(Q.V * tau) / (RW / 10.0) if tau > -0.05 else 0.0          # rolling (car moves +x): clockwise seen from -y
    o["tyre"].location = (X, 1.45, zu); o["rim"].location = (X, 1.45, zu); o["hub"].location = (X, 0.1, zu)
    for i, sp in enumerate(o["spokes"]):
        a = ang + 2 * math.pi * i / 5
        sp.location = (X + 0.95 * math.sin(a), 0.38, zu + 0.95 * math.cos(a)); sp.rotation_euler = (0, a, 0)
    seat = zu + SEAT
    if o["shock"]:
        o["tube"].location = (X, 0, zu + TUBE_LO + TUBE_LEN / 2); o["tubecap"].location = (X, 0, zu + TUBE_LO + TUBE_LEN)
        pz = top - ROD; o["piston"].location = (X, 0, pz)
        for i, h in enumerate(o["holes"]): h.location = (X + (-0.2 if i == 0 else 0.2), -0.33, pz)
        o["rod"].location = (X, 0, pz + ROD / 2)
    else:
        o["post"].location = (X, 0, zu + (TUBE_LO + SEAT) / 2)
    o["seat"].location = (X, 0, seat)
    o["spring"].location = (X, 0, seat + 0.06); o["spring"].scale = (1, 1, (top - 0.08) - (seat + 0.06))
    o["topseat"].location = (X, 0, top); o["body"].location = (X, 0.6, top + 0.75); o["sill"].location = (X, -1.22, top + 0.2)
    c = 10 * (Q.LB / 2 - Q.V * tau)                                   # bump centre x relative to the wheel (units)
    o["bump"].location = (X + c, 0, z0) if -2.0 < c < 4.0 else (X, 0, z0 - 50)
    off = (10 * Q.V * max(tau, -0.05)) % 4.0
    for i, d in enumerate(o["dash"]):
        xx = -4.4 + 0.7 + i * 4.0 - off
        d.location = (X + xx, -0.9, z0 + 0.01) if -4.4 < xx - 0.7 and xx + 0.7 < 6.4 else (X, -0.9, z0 - 50)
    return s, zu, top

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
TB = Vector((0, 0, 6.6)); TBC = Vector((0, 0, 6.0)); BOTH = Vector((XA / 2, 0, 6.0)); TA = Vector((XA, 0, 6.4))
KEYS_MAIN = [   # t, cam pos, target, lens
    (0.0, TB + Vector((0, -43, 2.6)), TB + Vector((0, 0, 2.6)), 50),
    (1.5, TB + Vector((0, -43, 2.6)), TB + Vector((0, 0, 2.6)), 50),
    (5.5, TBC + Vector((-3, -24, 2.2)), TBC + Vector((0, 0, 2.2)), 50),
    (6.2, TBC + Vector((-4, -15, 0.9)), TBC + Vector((0, 0, 0.9)), 50),
    (9.5, TBC + Vector((-4, -15, 0.9)), TBC + Vector((0, 0, 0.9)), 50),
    (11.2, BOTH + Vector((0, -76, 1.5)), BOTH + Vector((0, 0, 1.5)), 50),
    (11.6, BOTH + Vector((0, -76, 1.5)), BOTH + Vector((0, 0, 1.5)), 50),
    (13.0, BOTH + Vector((-30, -66, 22)), BOTH + Vector((0, 0, 1.0)), 50),
    (13.5, BOTH + Vector((-30, -66, 22)), BOTH + Vector((0, 0, 1.0)), 50),
    (14.1, BOTH + Vector((0, -76, 1.5)), BOTH + Vector((0, 0, 1.5)), 50),
    (15.2, BOTH + Vector((0, -76, 1.5)), BOTH + Vector((0, 0, 1.5)), 50),
    (15.55, TA + Vector((-6, -38, 1.2)), TA + Vector((0, 0, 1.2)), 50),
    (16.5, TA + Vector((-6, -36, 1.2)), TA + Vector((0, 0, 1.2)), 50),
]
KEYS_XRAY = [(0.0, Vector((0, -40, 6.5)), Vector((0, 0, 6.5)), 50), (99, Vector((0, -40, 6.5)), Vector((0, 0, 6.5)), 50)]
KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
def cam_state(t):
    for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / (t1 - t0) if t1 > t0 else 1)
            if abs(t0 - 15.2) < 1e-6: k = ((t - t0) / (t1 - t0)) ** 2          # fast push-in
            aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
    t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

if MODE == "xray":
    for ob in CORNERS["A"]["objs"]: ob.hide_render = True
    for n in ("road", "bump", "body", "sill"): CORNERS["B"][n].hide_render = True
    for d in CORNERS["B"]["dash"]: d.hide_render = True

def set_state(t):
    tau = tau_of(t); pose_corner("A", tau); pose_corner("B", tau); cam_state(t)

def P3(x, y, z): return proj(cam, Vector((x, y, z)))
def data_for(t):
    tau = tau_of(t); d = dict(t=t, tau=tau)
    for n in ("A", "B"):
        s, zu, top = pose_corner(n, tau); z0 = CORNERS[n]["z0"]; X = CORNERS[n]["x0"]
        d[n] = dict(s, zu_px=P3(X, 0, zu), top=P3(X - 0.9, -0.6, top + 0.9), spring=P3(X + 0.85, -0.85, (zu + SEAT + top) / 2),
                    tyre=P3(X - 2.4, 0.4, zu - 1.6), body=P3(X + 3.0, -1.2, top + 0.9), contact=P3(X, 0.4, zu - RW),
                    road=P3(X, -0.5, z0 + s["road"] * EX), wheel=P3(X, 0.3, zu), bumpc=P3(X + 10 * (Q.LB / 2 - Q.V * tau), -1.2, z0 + 0.7),
                    gap=P3(X, -1.0, (zu - RW + z0 + s["road"] * EX) / 2))
        if n == "B":
            pz = top - ROD; t0 = zu + TUBE_LO + 0.08; t1 = zu + TUBE_LO + TUBE_LEN - 0.08
            d[n].update(tube_lo=P3(X, 0, t0), tube_hi=P3(X, 0, t1), tube_l=P3(X - RIN, 0, pz), tube_r=P3(X + RIN, 0, pz),
                        pis=P3(X, -0.3, pz), hole0=P3(X - 0.2, -0.3, pz), hole1=P3(X + 0.2, -0.3, pz),
                        pis_up=P3(X, -0.3, pz + 0.5), pis_dn=P3(X, -0.3, pz - 0.5), shock=P3(X - RIN - 0.05, -0.3, zu + TUBE_LO + 1.2))
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 3.0, 6.5, 8.5, 10.5, 11.4, 12.8, 14.5, 15.8, 16.4):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def sx(tt): pose_corner("B", 5.0 + tt); cam_state(0.0)          # cruising (settled), wheel rolling
            render_frame(f"{out}/f{f:04d}.png", sx, t, 1 / FPS, 4); continue
        r = rate(t); k = 1 if r <= 1 / 40 else (3 if r <= 1 / 4 else 5)
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        set_state(t); data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
