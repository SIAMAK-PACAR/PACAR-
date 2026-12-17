"""PACAR PIXEL scene: how a dual-clutch gearbox (DSG) works (2026-12-18, GEARBOX & DRIVETRAIN, steel/gold palette).
Simplified dry double clutch (DQ200-style layout, side by side), axis = world X, engine on the left:
  crank + drive plate + CENTRE PLATE + both PRESSURE PLATES turn with the engine (parented to ENG, plates slide along X)
  CLUTCH 1 disc (gold) -> SOLID inner shaft -> pinions for 3rd and 1st (odd gears)
  CLUTCH 2 disc (blue) -> HOLLOW outer shaft (around the solid one) -> pinions for 2nd and 4th (even gears)
  OUTPUT shaft below (z = -2.6): driven gears are in constant mesh and spin freely until a SELECTOR SLEEVE
  (turning with the output shaft) slides onto a gear's dog ring. Sleeve A: 3rd/1st, sleeve B: 2nd/4th.
Gear pairs (module 0.1, centre distance 2.6): 1st 16/36, 2nd 20/32, 3rd 24/28, 4th 28/24 teeth.
Driven gear angle = -pinion angle * Np/Nd (exact mesh, tooth on the contact line meets a gap).
Story in VIDEO seconds (shift timing slowed + plate gap exaggerated, said on screen); rotation uses the slow-mo rate.
usage: python3 dsg_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np

FPS = 24
SEGS = [(0.0, 1.5, 0.0), (1.5, 5.5, 1 / 160), (5.5, 7.5, 1 / 80), (7.5, 9.5, 1 / 40), (9.5, 11.5, 1 / 10),
        (11.5, 13.5, 1 / 4), (13.5, 16.5, 1.0)]
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 1.0 if t >= 16.5 else 0.0

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def ramp(t, a, b, v0, v1): return v0 + (v1 - v0) * sm((t - a) / (b - a))

MOD, CD = 0.1, 2.6
GEARS = {1: dict(Np=16, Nd=36, x=4.3, side=1), 2: dict(Np=20, Nd=32, x=0.6, side=2),
         3: dict(Np=24, Nd=28, x=3.0, side=1), 4: dict(Np=28, Nd=24, x=1.7, side=2)}
for g in GEARS.values():
    g["rp"] = g["Np"] * MOD / 2; g["rd"] = g["Nd"] * MOD / 2; g["R"] = g["Nd"] / g["Np"]
    assert abs(g["rp"] + g["rd"] - CD) < 1e-9
R = {k: v["R"] for k, v in GEARS.items()}
GW = 0.5                                     # gear face width

def O_of(t):                                 # output shaft rpm (car accelerating)
    pts = [(0.0, 1600), (1.5, 1600), (5.8, 4800 / R[1]), (9.8, 4800 / R[2]), (14.8, 5000 / R[3]), (16.5, 4500), (99, 4500)]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if a <= t <= b: return va + (vb - va) * (t - a) / (b - a)
    return 4500.0

SW = [(5.8, 6.8, 1, 2), (9.8, 10.8, 2, 3), (14.8, 15.1, 3, 4)]      # clutch swaps: t0, t1, from gear, to gear
def story(t):
    """E engine rpm, O output rpm, S1 solid shaft rpm, S2 hollow shaft rpm, c1/c2 clamp 0..1,
    sA sleeve A (+1 = 1st, 0 neutral, -1 = 3rd), sB (-1 = 2nd, 0, +1 = 4th), gear shown, active side."""
    O = O_of(t)
    # clutches
    if t < 5.8: c1, c2 = 1.0, 0.0
    elif t < 6.8: k = sm((t - 5.8) / 1.0); c1, c2 = 1 - k, k
    elif t < 9.8: c1, c2 = 0.0, 1.0
    elif t < 10.8: k = sm((t - 9.8) / 1.0); c1, c2 = k, 1 - k
    elif t < 14.8: c1, c2 = 1.0, 0.0
    elif t < 15.1: k = sm((t - 14.8) / 0.3); c1, c2 = 1 - k, k
    else: c1, c2 = 0.0, 1.0
    # sleeves (move only while their clutch is open)
    sB = 0.0 if t < 3.6 else (-sm((t - 3.6) / 1.0) if t < 11.7 else (-1 + 2 * sm((t - 11.7) / 1.0)))
    sA = 1.0 if t < 7.7 else (1 - 2 * sm((t - 7.7) / 1.0))
    # shaft speeds: tied to the engaged gear; synchro ramps while the sleeve crosses neutral
    if t < 3.6: S2 = 0.0
    elif t < 4.4: S2 = ramp(t, 3.6, 4.4, 0.0, O * R[2])
    elif t < 11.9: S2 = O * R[2]
    elif t < 12.5: S2 = ramp(t, 11.9, 12.5, O * R[2], O * R[4])
    else: S2 = O * R[4]
    if t < 7.9: S1 = O * R[1]
    elif t < 8.5: S1 = ramp(t, 7.9, 8.5, O * R[1], O * R[3])
    else: S1 = O * R[3]
    # engine follows the clamped side; blends during a swap
    if t < 5.8: E = O * R[1]
    elif t < 6.8: E = O * (R[1] + (R[2] - R[1]) * c2)
    elif t < 9.8: E = O * R[2]
    elif t < 10.8: E = O * (R[2] + (R[3] - R[2]) * c1)
    elif t < 14.8: E = O * R[3]
    elif t < 15.1: E = O * (R[3] + (R[4] - R[3]) * c2)
    else: E = O * R[4]
    if c1 > 0.999: S1 = E
    if c2 > 0.999: S2 = E
    gear = 1 if t < 6.3 else (2 if t < 10.3 else (3 if t < 14.95 else 4))
    return dict(E=E, O=O, S1=S1, S2=S2, c1=c1, c2=c2, sA=sA, sB=sB, gear=gear)

_TAB = None
def angles(t):
    """integrated angles (rad) for engine, solid shaft, hollow shaft, output shaft (slow-mo applied)."""
    global _TAB
    if _TAB is None:
        dt = 1 / 480; ts = np.arange(0, 23.0 + dt, dt); acc = np.zeros((len(ts), 4)); a = np.zeros(4)
        for i, x in enumerate(ts):
            acc[i] = a; s = story(x + dt / 2); r = rate(x + dt / 2)
            a = a + np.array([s["E"], s["S1"], s["S2"], s["O"]]) / 60 * 2 * math.pi * r * dt
        _TAB = (ts, acc)
    ts, acc = _TAB
    return tuple(float(np.interp(t, ts, acc[:, j])) for j in range(4))

# clutch geometry (x positions)
CPX = -0.80                                   # centre plate
def clutch_x(c1, c2):
    d1 = -1.02 - 0.06 * (1 - c1); p1 = -1.29 - 0.22 * (1 - c1)
    d2 = -0.58 + 0.06 * (1 - c2); p2 = -0.31 + 0.22 * (1 - c2)
    return d1, p1, d2, p2
SLEEVE = {"A": dict(g_pos=1, g_neg=3, n=3.65), "B": dict(g_pos=4, g_neg=2, n=1.15)}
def sleeve_x(name, s):
    sp = SLEEVE[name]; n = sp["n"]
    gp = GEARS[sp["g_pos"]]["x"] - GW / 2 - 0.15; gn = GEARS[sp["g_neg"]]["x"] + GW / 2 + 0.15
    return n + (gp - n) * s if s >= 0 else n + (n - gn) * s

if __name__ == "__main__":
    import bpy, bmesh
    from mathutils import Vector, Matrix
    from pixel_render import *
    MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"

    sc = setup_scene(light="STUDIO")
    M = dict(crank=mat("crank", (0.42, 0.44, 0.48)), fly=mat("fly", (0.55, 0.58, 0.64)), plate=mat("plate", (0.78, 0.80, 0.84)),
             cplate=mat("cplate", (0.66, 0.68, 0.74)), f1=mat("f1", (0.98, 0.72, 0.16)), f2=mat("f2", (0.20, 0.72, 1.0)),
             hub=mat("hub", (0.70, 0.72, 0.76)), s1=mat("s1", (0.88, 0.80, 0.55)), s2=mat("s2", (0.42, 0.66, 0.90)),
             p1=mat("p1", (0.90, 0.68, 0.24)), p2=mat("p2", (0.34, 0.58, 0.88)), dg=mat("dg", (0.64, 0.66, 0.72)),
             out=mat("out", (0.86, 0.88, 0.92)), mark=mat("mark", (1.0, 0.85, 0.2)), mark2=mat("mark2", (0.15, 0.85, 1.0)),
             block=mat("block", (0.22, 0.24, 0.28)), case=mat("case", (0.30, 0.32, 0.36)), dark=mat("dark", (0.16, 0.17, 0.20)),
             bolt=mat("bolt", (0.95, 0.95, 0.98)))

    def ring(name, rin, rout, depth, m, seg=40):
        bm = bmesh.new(); vs = []
        for x in (-depth / 2, depth / 2):
            o = [bm.verts.new((x, rout * math.cos(2 * math.pi * i / seg), rout * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
            n = [bm.verts.new((x, rin * math.cos(2 * math.pi * i / seg), rin * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
            vs.append((o, n))
        (o0, n0), (o1, n1) = vs
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((o0[i], o0[j], o1[j], o1[i])); bm.faces.new((n0[j], n0[i], n1[i], n1[j]))
            bm.faces.new((o0[j], o0[i], n0[i], n0[j])); bm.faces.new((o1[i], o1[j], n1[j], n1[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return mesh_obj(name, bm, m)

    def gear_mesh(name, N, r, width, m, phase):
        """spur gear along X: trapezoid teeth centred at angle phase + 2*pi*i/N (angle a -> (y,z) = (cos a, sin a))."""
        rr, ra, p = r - 1.25 * MOD, r + MOD, 2 * math.pi / N
        prof = []
        for i in range(N):
            a = phase + i * p
            prof += [(rr, a - 0.30 * p), (ra, a - 0.15 * p), (ra, a + 0.15 * p), (rr, a + 0.30 * p), (rr, a + 0.5 * p)]
        bm = bmesh.new(); caps = []
        for x in (-width / 2, width / 2):
            caps.append([bm.verts.new((x, R_ * math.cos(a), R_ * math.sin(a))) for R_, a in prof])
        c0, c1 = caps; n = len(prof)
        bm.faces.new(c0[::-1]); bm.faces.new(c1)
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((c0[i], c0[j], c1[j], c1[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return mesh_obj(name, bm, m)

    def empty(name):
        e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); return e
    def par(o, p): o.parent = p; return o

    ENG, SH1, SH2, OUT = empty("eng"), empty("sh1"), empty("sh2"), empty("out")
    PP1, PP2 = empty("pp1"), empty("pp2"); par(PP1, ENG); par(PP2, ENG)
    D1, D2 = empty("d1"), empty("d2"); par(D1, SH1); par(D2, SH2)
    # fixed: engine block face + cutaway clutch housing (back half) + gearbox case back wall
    blk = box("block", (0.9, 6.0, 7.5), (-2.9, 1.2, -1.0), M["block"])
    hous = half_tube("housing", 2.05, 2.2, 2.2, M["case"], seg=28)
    hous.rotation_euler = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_euler(); hous.location = (-0.85, 0, 0)
    case = box("caseback", (6.6, 0.3, 7.0), (2.55, 2.3, -1.4), M["dark"])
    # engine side: crank stub + drive plate + centre plate + drive bolts
    par(cyl("crank", 0.5, 1.0, (-2.3, 0, 0), M["crank"], seg=20, axis="X"), ENG)
    par(cyl("drive", 1.95, 0.16, (-1.75, 0, 0), M["fly"], seg=40, axis="X"), ENG)
    par(ring("cplate", 0.55, 1.75, 0.2, M["cplate"], 40), ENG).location = (CPX, 0, 0)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.25
        par(cyl(f"dbolt{i}", 0.09, 1.9, (-0.85, 1.88 * math.cos(a), 1.88 * math.sin(a)), M["bolt"], seg=8, axis="X"), ENG)
        par(box(f"cpm{i}", (0.22, 0.22, 0.12), (CPX, 1.6 * math.cos(a), 1.6 * math.sin(a)), M["mark"]), ENG).rotation_euler = (a, 0, 0)
    # pressure plates (slide along X inside the engine-driven assembly)
    for k, PPk in ((1, PP1), (2, PP2)):
        par(ring(f"pplate{k}", 0.55, 1.7, 0.3, M["plate"], 40), PPk)
        for i in range(4):
            a = 2 * math.pi * i / 4 + 0.6
            par(box(f"ppm{k}{i}", (0.32, 0.25, 0.1), (0, 1.7 * math.cos(a), 1.7 * math.sin(a)), M["mark"]), PPk).rotation_euler = (a, 0, 0)
    # clutch discs (facings + hub) on their shafts
    for k, Dk, fm in ((1, D1, M["f1"]), (2, D2, M["f2"])):
        par(ring(f"facing{k}", 0.9, 1.6, 0.24, fm, 40), Dk)
        par(ring(f"dplate{k}", 0.35, 0.95, 0.08, M["hub"], 32), Dk)
        for i in range(8):
            a = 2 * math.pi * i / 8
            par(box(f"seg{k}{i}", (0.26, 0.4, 0.06), (0, 1.6 * math.cos(a), 1.6 * math.sin(a)), M["dark"]), Dk).rotation_euler = (a, 0, 0)
    # shafts: solid (clutch 1) runs through the hollow one (clutch 2)
    par(cyl("solid", 0.2, 6.4, (2.05, 0, 0), M["s1"], seg=16, axis="X"), SH1)
    for xm in (2.5, 3.65, 4.95):
        par(box(f"s1m{xm}", (0.5, 0.06, 0.06), (xm, 0, 0.2), M["mark"]), SH1)
    par(ring("hollow", 0.24, 0.40, 2.75, M["s2"], 20), SH2).location = (0.82, 0, 0)
    par(box("s2m", (0.5, 0.07, 0.07), (1.15, 0, 0.4), M["mark2"]), SH2)
    # gears: pinion on its input shaft, driven gear on the output shaft (free) + dog ring facing its sleeve
    DRIVEN = {}
    for g, G in GEARS.items():
        SHk = SH1 if G["side"] == 1 else SH2
        par(gear_mesh(f"pin{g}", G["Np"], G["rp"], GW, M["p1"] if G["side"] == 1 else M["p2"], -math.pi / 2), SHk).location = (G["x"], 0, 0)
        DG = empty(f"dg{g}"); DG.location = (G["x"], 0, -CD)
        par(gear_mesh(f"drv{g}", G["Nd"], G["rd"], GW, M["dg"], math.pi / 2 + math.pi / G["Nd"]), DG)
        par(box(f"dgm{g}", (GW + 0.02, 0.12, 0.3), (0, 0, G["rd"] - 0.35), M["mark2"] if G["side"] == 2 else M["mark"]), DG)
        par(ring(f"dhub{g}", 0.3, 0.55, GW + 0.06, M["hub"], 24), DG)
        DRIVEN[g] = DG
    for name, sp in SLEEVE.items():
        for g in (sp["g_pos"], sp["g_neg"]):
            G = GEARS[g]; sgn = -1 if g == sp["g_pos"] else 1
            par(ring(f"dog{g}", 0.32, 0.5, 0.12, M["p1"] if G["side"] == 1 else M["p2"], 16), DRIVEN[g]).location = (sgn * (GW / 2 + 0.06), 0, 0)
    # output shaft + output pinion (to the differential) + sleeves (turn with the output shaft, slide along X)
    par(cyl("outshaft", 0.3, 6.2, (2.55, 0, 0), M["out"], seg=16, axis="X"), OUT)
    par(gear_mesh("outpin", 14, 0.7, 0.45, M["out"], 0.0), OUT).location = (-0.35, 0, 0)
    for xm in (0.15, 2.45, 5.1):
        par(box(f"om{xm}", (0.4, 0.07, 0.07), (xm, 0, 0.3), M["mark"]), OUT)
    OUT.location = (0, 0, -CD)
    SLV = {}
    for name in SLEEVE:
        E_ = empty(f"slv{name}"); par(E_, OUT)
        par(ring(f"sleeve{name}", 0.5, 0.72, 0.3, M["p1"] if name == "A" else M["p2"], 24), E_)
        for i in range(4):
            a = 2 * math.pi * i / 4
            par(box(f"sg{name}{i}", (0.32, 0.18, 0.08), (0, 0.74 * math.cos(a), 0.74 * math.sin(a)), M["dark"]), E_).rotation_euler = (a, 0, 0)
        SLV[name] = E_
    cam = make_camera(50)

    def pose(t, A=None, st=None):
        st = st or story(t)
        ae, a1, a2, ao = A if A is not None else angles(t)
        ENG.rotation_euler = (ae, 0, 0); SH1.rotation_euler = (a1, 0, 0); SH2.rotation_euler = (a2, 0, 0)
        OUT.rotation_euler = (ao, 0, 0)
        d1, p1, d2, p2 = clutch_x(st["c1"], st["c2"])
        D1.location = (d1, 0, 0); D2.location = (d2, 0, 0); PP1.location = (p1, 0, 0); PP2.location = (p2, 0, 0)
        for g, G in GEARS.items():
            ap = a1 if G["side"] == 1 else a2
            DRIVEN[g].rotation_euler = (-ap * G["Np"] / G["Nd"], 0, 0)
        for name in SLEEVE:
            SLV[name].location = (sleeve_x(name, st["sA" if name == "A" else "sB"]), 0, 0)
        return st

    K_C = Vector((-0.5, 0, 0.5)); K_B = Vector((0.9, 0, -1.3)); K_W = Vector((1.5, 0, 0.4)); K_A = Vector((3.7, 0, -1.2))
    K_P = Vector((-0.9, 0, 0.7))
    KEYS_MAIN = [   # t, cam pos, target, lens
        (0.0, K_C + Vector((2.6, -17.0, 4.0)), K_C, 50),
        (3.3, K_C + Vector((2.4, -16.0, 3.6)), K_C, 50),
        (3.8, K_B + Vector((3.0, -16.5, 1.5)), K_B, 50),
        (5.5, K_B + Vector((2.8, -16.0, 1.3)), K_B, 50),
        (6.3, K_W + Vector((5.0, -29.0, 6.0)), K_W, 50),
        (7.4, K_W + Vector((5.0, -29.0, 6.0)), K_W, 50),
        (8.0, K_A + Vector((6.0, -19.0, 2.5)), K_A, 50),
        (9.4, K_A + Vector((5.5, -18.5, 2.3)), K_A, 50),
        (10.2, K_W + Vector((13.0, -26.0, 11.0)), K_W, 50),
        (14.6, K_W + Vector((11.0, -27.0, 10.0)), K_W, 50),
        (15.1, K_P + Vector((2.4, -13.5, 3.2)), K_P, 50),
        (16.5, K_P + Vector((2.6, -14.5, 3.4)), K_P, 50),
    ]
    KEYS_XRAY = [(0.0, Vector((1.3, -40, -1.2)), Vector((1.3, 0, -1.2)), 50), (99, Vector((1.3, -40, -1.2)), Vector((1.3, 0, -1.2)), 50)]
    KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
    def cam_state(t):
        for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
            if t0 <= t <= t1:
                k = sm((t - t0) / (t1 - t0) if t1 > t0 else 1)
                if abs(t0 - 14.6) < 1e-6: k = ((t - t0) / (t1 - t0)) ** 2            # fast push-in
                aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
        t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

    if MODE == "xray":
        blk.hide_render = True; case.hide_render = True; hous.hide_render = True

    def set_state(t): pose(t); cam_state(t)
    def P3(v): return proj(cam, Vector(v))
    def data_for(t):
        st = pose(t); cam_state(t)
        d1, p1, d2, p2 = clutch_x(st["c1"], st["c2"])
        d = dict(t=t, **st)
        d.update(crank=P3((-2.35, -0.6, 0.0)), drive=P3((-1.75, -0.4, 1.5)), cpl=P3((CPX, -0.4, 1.45)),
                 disc1=P3((d1, -0.5, 1.3)), disc2=P3((d2, -0.5, 1.3)), pp1=P3((p1, -0.5, 1.5)), pp2=P3((p2, -0.5, 1.5)),
                 hub1=P3((d1, -0.3, 0.2)), hub2=P3((d2, -0.45, 0.4)), s1end=P3((5.2, -0.25, 0.0)), s2end=P3((2.15, -0.45, 0.0)),
                 out_l=P3((-0.35, -0.4, -CD)), out_r=P3((5.6, -0.35, -CD)), outpin=P3((-0.35, -0.5, -CD - 0.75)),
                 house=P3((-0.85, 0.3, 2.15)),
                 slA=P3((sleeve_x("A", st["sA"]), -0.75, -CD)), slB=P3((sleeve_x("B", st["sB"]), -0.75, -CD)))
        for g, G in GEARS.items():
            sh = 0.0
            d[f"pin{g}"] = P3((G["x"], -0.5, 0.0)); d[f"top{g}"] = P3((G["x"], -0.6, G["rp"] * 0.8))
            d[f"mesh{g}"] = P3((G["x"], -0.5, -G["rp"])); d[f"drv{g}"] = P3((G["x"], -0.5, -CD))
            d[f"dbot{g}"] = P3((G["x"], -0.6, -CD - G["rd"] * 0.8))
        return d

    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.5, 4.5, 6.3, 7.0, 8.6, 10.3, 12.5, 14.2, 15.0, 16.2):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def sx(tt):
                st = story(16.6); sp = 2 * math.pi * 0.5 * tt
                pose(16.6, A=(sp * st["E"] / 4000, sp * st["S1"] / 4000, sp * st["S2"] / 4000, sp * st["O"] / 4000), st=st); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", sx, t, 1 / FPS, 1); continue
        r = rate(t); k = 1 if r <= 1 / 80 else (3 if r <= 1 / 10 else 5)
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
