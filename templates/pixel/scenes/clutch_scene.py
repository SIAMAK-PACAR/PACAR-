"""PACAR PIXEL scene: how a car clutch works (2026-12-11, GEARBOX & DRIVETRAIN, steel/gold palette).
Single dry-plate clutch, push-type diaphragm spring, crank axis = world X (engine on the left, gearbox on the right):
  crank stub + FLYWHEEL (ring gear)        -> bolted to the crank, engine speed
  PRESSURE PLATE + cover + diaphragm spring -> bolted to the flywheel, engine speed (cover drawn as a cutaway half)
  clutch DISC (two friction faces, damper springs, splined hub) -> on the gearbox INPUT SHAFT, gearbox speed
  RELEASE BEARING on a fixed guide sleeve, moved by the fork (pivot fixed) -> pushes the diaphragm fingers toward the engine;
  the diaphragm pivots on the cover and its rim lifts the pressure plate off the disc.
Pedal 0 = released (clamped), 1 = pressed (free). Plate gap and finger travel exaggerated (said on screen).
Story (video seconds) is shared with compose/audio through story(t): engine rpm, gearbox rpm, pedal.
usage: python3 clutch_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np

FPS = 24
# ---- slow-mo ramp (applies to rotation): real seconds per video second ----
SEGS = [(0.0, 1.5, 0.0), (1.5, 5.5, 1 / 160), (5.5, 7.5, 1 / 80), (7.5, 9.5, 1 / 40), (9.5, 11.5, 1 / 10),
        (11.5, 13.5, 1 / 4), (13.5, 16.5, 1.0)]
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 1.0 if t >= 16.5 else 0.0

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def ramp(t, a, b, v0, v1): return v0 + (v1 - v0) * sm((t - a) / (b - a))

def story(t):
    """returns engine rpm, gearbox (input shaft) rpm, pedal 0..1, clamp 0..1 (how hard the plate squeezes)."""
    p = 0.0
    if t < 3.6: p = 0.0
    elif t < 5.3: p = sm((t - 3.6) / 1.7)
    elif t < 9.6: p = 1.0
    elif t < 11.3: p = 1 - sm((t - 9.6) / 1.7)
    elif t < 14.8: p = 0.0
    elif t < 15.0: p = sm((t - 14.8) / 0.2)
    elif t < 15.3: p = 1.0
    elif t < 15.75: p = 1 - sm((t - 15.3) / 0.45)
    else: p = 0.0
    clamp = max(0.0, min(1.0, (0.55 - p) / 0.45))        # plate touches the disc below ~55 % pedal
    # gearbox: 3000 in 1st -> synchro pulls it to 1800 for 2nd while the clutch is free (7.5-9.5)
    if t < 7.6: G = 3000.0
    elif t < 9.4: G = ramp(t, 7.6, 9.4, 3000, 1800)
    elif t < 11.5: G = 1800.0
    elif t < 14.6: G = ramp(t, 11.6, 14.6, 1800, 3000)
    elif t < 15.0: G = 3000.0
    elif t < 15.3: G = ramp(t, 15.0, 15.3, 3000, 1800)
    else: G = 1800.0
    # engine: same as the gearbox while clamped; throttle off while free; slips onto the gearbox speed at the bite
    if t < 5.5: E = 3000.0
    elif t < 9.6: E = ramp(t, 5.5, 9.4, 3000, 2500)
    elif t < 11.5:
        b0 = 10.35; E = 2500.0 if t < b0 else ramp(t, b0, 11.2, 2500, 1800)        # bite starts when clamp > 0
    elif t < 15.0: E = G
    elif t < 15.3: E = ramp(t, 15.0, 15.3, 3000, 2600)
    elif t < 15.75: E = 2600.0 if t < 15.5 else ramp(t, 15.5, 15.75, 2600, 1800)
    else: E = 1800.0
    if t >= 16.5: E = G = 1800.0
    return E, G, p, clamp

def angles(t, dt=1 / 96):
    """integrated rotation angles (rad) of engine and gearbox side at video time t (slow-mo applied)."""
    ae = ag = 0.0; x = 0.0
    while x < t:
        h = min(dt, t - x); E, G, _, _ = story(x + h / 2); r = rate(x + h / 2)
        ae += E / 60 * 2 * math.pi * r * h; ag += G / 60 * 2 * math.pi * r * h; x += h
    return ae, ag

if __name__ == "__main__":
    import bpy
    from mathutils import Vector
    from pixel_render import *
    import bpy, bmesh
    MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"

    sc = setup_scene(light="STUDIO")
    M = dict(crank=mat("crank", (0.42, 0.44, 0.48)), fly=mat("fly", (0.55, 0.58, 0.64)), ring=mat("ring", (0.80, 0.66, 0.30)),
             face=mat("face", (0.55, 0.32, 0.16)), face2=mat("face2", (0.36, 0.20, 0.10)), hub=mat("hub", (0.70, 0.72, 0.76)),
             dspring=mat("dspring", (0.95, 0.80, 0.25)), plate=mat("plate", (0.78, 0.80, 0.84)), mark=mat("mark", (1.0, 0.78, 0.15)),
             diaph=mat("diaph", (0.25, 0.55, 0.85)), cover=mat("cover", (0.30, 0.32, 0.36)), shaft=mat("shaft", (0.86, 0.88, 0.92)),
             bear=mat("bear", (0.95, 0.95, 0.98)), bear2=mat("bear2", (0.20, 0.22, 0.26)), fork=mat("fork", (0.62, 0.50, 0.20)),
             block=mat("block", (0.22, 0.24, 0.28)), gear=mat("gear", (0.85, 0.70, 0.30)), case=mat("case", (0.34, 0.36, 0.40)),
             mark2=mat("mark2", (0.15, 0.85, 1.0)))

    def ring(name, rin, rout, depth, m, seg=40):
        """annulus along X (a disc with a hole)."""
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

    def empty(name):
        e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); return e
    def par(o, p): o.parent = p; return o

    ENG = empty("eng"); GBX = empty("gbx"); PP = empty("pp"); par(PP, ENG)
    # fixed engine block face + crank stub
    blk = box("block", (1.2, 7.6, 8.4), (-3.9, 0.9, 0), M["block"])
    par(cyl("crank", 0.55, 1.9, (-2.5, 0, 0), M["crank"], seg=20, axis="X"), ENG)
    # flywheel + ring gear + bolt marks
    FX = -1.3
    par(cyl("fly", 3.0, 0.5, (FX, 0, 0), M["fly"], seg=48, axis="X"), ENG)
    par(ring("ringgear", 2.95, 3.12, 0.36, M["ring"], 48), ENG).location = (FX - 0.05, 0, 0)
    for i in range(40):
        a = 2 * math.pi * i / 40
        o = par(box(f"tooth{i}", (0.30, 0.16, 0.18), (FX - 0.05, 3.2 * math.cos(a), 3.2 * math.sin(a)), M["ring"]), ENG); o.rotation_euler = (a, 0, 0)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        par(cyl(f"fbolt{i}", 0.14, 0.1, (FX + 0.26, 2.62 * math.cos(a), 2.62 * math.sin(a)), M["mark"], seg=8, axis="X"), ENG)
    # clutch disc (gearbox side): two facings, segment marks on the rim, splined hub, damper springs
    DX = -0.85
    par(ring("facing", 1.25, 2.3, 0.24, M["face"], 40), GBX).location = (DX, 0, 0)
    for i in range(12):
        a = 2 * math.pi * i / 12
        o = par(box(f"seg{i}", (0.25, 0.55, 0.06), (DX, 2.29 * math.cos(a), 2.29 * math.sin(a)), M["face2"]), GBX); o.rotation_euler = (a, 0, 0)
    par(ring("discplate", 0.6, 1.3, 0.08, M["hub"], 32), GBX).location = (DX, 0, 0)
    par(cyl("dischub", 0.62, 0.6, (DX + 0.05, 0, 0), M["hub"], seg=24, axis="X"), GBX)
    for i in range(4):
        a = 2 * math.pi * i / 4 + 0.4; ca, sa = math.cos(a), math.sin(a)
        o = par(cyl(f"dspr{i}", 0.13, 0.55, (DX + 0.12, 0.95 * ca, 0.95 * sa), M["dspring"], seg=10, axis="Y"), GBX); o.rotation_euler = (a, 0, 0)
    # input shaft + spline marks + gearbox input gear
    par(cyl("shaft", 0.30, 6.2, (2.15, 0, 0), M["shaft"], seg=16, axis="X"), GBX)
    for i in range(6):
        a = 2 * math.pi * i / 6
        o = par(box(f"spl{i}", (1.6, 0.08, 0.08), (0.35, 0.31 * math.cos(a), 0.31 * math.sin(a)), M["mark2"]), GBX); o.rotation_euler = (a, 0, 0)
    GXX = 4.3
    par(cyl("igear", 1.1, 0.7, (GXX, 0, 0), M["gear"], seg=28, axis="X"), GBX)
    for i in range(18):
        a = 2 * math.pi * i / 18
        o = par(box(f"gt{i}", (0.7, 0.2, 0.28), (GXX, 1.2 * math.cos(a), 1.2 * math.sin(a)), M["gear"]), GBX); o.rotation_euler = (a, 0, 0)
    par(box("gmark", (0.72, 0.22, 0.4), (GXX, 0, 0.75), M["mark2"]), GBX)
    case = box("case", (2.6, 2.0, 6.4), (GXX + 0.5, 3.0, 0), M["case"])          # back half of the gearbox case (cutaway)
    # pressure plate (child of PP: moves along X, turns with the engine)
    PX = -0.555
    par(ring("plate", 1.25, 2.3, 0.34, M["plate"], 40), PP).location = (PX, 0, 0)
    for i in range(6):
        a = 2 * math.pi * i / 6
        o = par(box(f"pmark{i}", (0.30, 0.34, 0.06), (PX, 2.3 * math.cos(a), 2.3 * math.sin(a)), M["mark"]), PP); o.rotation_euler = (a, 0, 0)
    # diaphragm spring: rim ring + 18 fingers (re-placed every frame), cover = back half shell
    RIMX0 = -0.33
    rim = par(ring("drim", 1.75, 2.2, 0.10, M["diaph"], 40), ENG)
    FING = [par(box(f"fing{i}", (1, 1, 1), (0, 0, 0), M["diaph"]), ENG) for i in range(18)]
    cov = half_tube("cover", 2.55, 2.7, 1.2, M["cover"], seg=24)                    # local Z = axis -> world X, keep +Y half
    from mathutils import Matrix
    cov.rotation_euler = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_euler(); cov.location = (-0.45, 0, 0)
    cov_back = box("coverback", (0.12, 2.7, 5.4), (0.17, 1.35, 0), M["cover"])
    # release bearing on a fixed guide sleeve + fork (pivot fixed)
    sleeve = cyl("sleeve", 0.42, 1.6, (1.25, 0, 0), M["bear2"], seg=16, axis="X")
    BEAR = [ring("bear_o", 0.55, 0.95, 0.38, M["bear"], 28), ring("bear_i", 0.45, 0.56, 0.42, M["bear2"], 20)]
    FORK = box("fork", (1, 1, 1), (0, 0, 0), M["fork"]); PIV = Vector((1.15, -0.2, -2.1))
    cyl("pivot", 0.22, 0.5, tuple(PIV), M["bear2"], seg=12, axis="Y")
    cam = make_camera(50)

    def pose(t, ae=None, ag=None):
        E, G, p, clamp = story(t)
        if ae is None: ae, ag = angles(t)
        lift = 0.28 * sm((p - 0.45) / 0.35)                 # plate gap (x ~10 exaggerated) once the fingers pass the fulcrum point
        tipx = 0.30 - 0.62 * p                              # finger tips pushed toward the engine
        rimx = RIMX0 + lift
        ENG.rotation_euler = (ae, 0, 0); GBX.rotation_euler = (ag, 0, 0)
        PP.location = (lift, 0, 0); rim.location = (rimx, 0, 0)
        for i, fo in enumerate(FING):
            a = 2 * math.pi * (i + 0.5) / 18; u = Vector((0, math.cos(a), math.sin(a)))
            p0 = Vector((rimx, 0, 0)) + u * 1.8; p1 = Vector((tipx, 0, 0)) + u * 0.62
            place_between(fo, p0, p1, (0.24, 0.07))
            fo.rotation_mode = "QUATERNION"
            # orient the flat side of the finger toward the axis direction (twist around its length)
            q = Vector((0, 0, 1)).rotation_difference((p1 - p0).normalized())
            side = q @ Vector((1, 0, 0)); want = u.cross(Vector((1, 0, 0)))
            ang = math.atan2((side.cross(want)).dot((p1 - p0).normalized()), side.dot(want))
            from mathutils import Quaternion
            fo.rotation_quaternion = q @ Quaternion((0, 0, 1), ang)
        bx = tipx + 0.22
        for b in BEAR: b.location = (bx, 0, 0)
        top = Vector((bx + 0.1, -0.2, -0.75)); low = PIV + (PIV - top) * 1.1
        place_between(FORK, top, low, (0.32, 0.22))
        return dict(E=E, G=G, p=p, clamp=clamp, lift=lift, tipx=tipx, bx=bx)

    def smooth(x): return sm(x)
    C0 = Vector((-1.0, 0, 1.3)); C1 = Vector((1.5, 0, 1.6)); C2 = Vector((1.3, 0, 1.4)); Z = 1.1
    KEYS_MAIN = [   # t, cam pos, target, lens
        (0.0, C0 + Vector((10.29, -25.70, 4.83)), C0, 50),
        (1.5, C0 + Vector((10.29, -25.70, 4.83)), C0, 50),
        (5.3, C0 + Vector((8.78, -22.68, 3.32)), C0 + Vector((0.34, 0.00, 0.00)), 50),
        (5.6, C0 + Vector((8.78, -22.68, 3.32)), C0 + Vector((0.34, 0.00, 0.00)), 50),
        (7.2, C1 + Vector((4.5, -31.0, 3.5)), C1, 50),
        (7.6, C1 + Vector((4.5, -31.0, 3.5)), C1, 50),
        (9.4, C2 + Vector((15.0, -23.0, 13.5)), C2, 50),
        (9.7, C2 + Vector((15.0, -23.0, 13.5)), C2, 50),
        (11.4, C0 + Vector((12.85, -23.44, 7.56)), C0, 50),
        (13.4, C1 + Vector((10.0, -27.0, 10.0)), C1, 50),
        (14.7, C1 + Vector((10.0, -27.0, 10.0)), C1, 50),
        (15.25, C0 + Vector((7.86, -20.41, 3.48)), C0, 50),
        (16.5, C0 + Vector((8.46, -21.47, 3.78)), C0, 50),
    ]
    KEYS_XRAY = [(0.0, Vector((0.5, -40, 0.3)), Vector((0.5, 0, 0)), 50), (99, Vector((0.5, -40, 0.3)), Vector((0.5, 0, 0)), 50)]
    KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
    def cam_state(t):
        for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
            if t0 <= t <= t1:
                k = sm((t - t0) / (t1 - t0) if t1 > t0 else 1)
                if abs(t0 - 14.7) < 1e-6: k = ((t - t0) / (t1 - t0)) ** 2            # fast push-in
                aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
        t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

    if MODE == "xray":
        blk.hide_render = True; case.hide_render = True

    def set_state(t): pose(t); cam_state(t)
    def P3(v): return proj(cam, Vector(v))
    def data_for(t):
        st = pose(t); cam_state(t)
        d = dict(t=t, **{k: st[k] for k in ("E", "G", "p", "clamp", "lift")})
        d.update(fly=P3((FX - 0.1, -1.0, 2.7)), disc=P3((DX, -0.9, 2.1)), plate=P3((PX + st["lift"], -0.9, 2.15)),
                 fing=P3((st["tipx"] + 0.3, -0.7, 1.0)), bear=P3((st["bx"], -0.95, 0.0)), shaft=P3((2.6, -0.3, 0.0)),
                 crank=P3((-2.6, -0.55, 0.0)), gear=P3((GXX, -1.0, 1.0)), fork=P3((1.4, -0.4, -2.6)),
                 gap_hi=P3((DX + 0.14 + 0.5 * st["lift"], -0.2, 2.25)), gap_lo=P3((DX + 0.14 + 0.5 * st["lift"], -0.2, -2.25)),
                 rimA=P3((DX, -1.2, 2.25)), rimB=P3((DX, -1.2, -2.25)), rimC=P3((DX, -2.25, 0.0)),
                 face0=P3((DX - 0.13, -1.6, 1.6)), face1=P3((DX + 0.13 + st["lift"], -1.6, 1.6)))
        return d

    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 3.0, 5.0, 6.6, 8.5, 10.6, 12.5, 14.2, 15.4, 16.2):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def sx(tt): pose(0.0, ae=tt * 2 * math.pi * 1.0, ag=tt * 2 * math.pi * 1.0); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", sx, t, 1 / FPS, 1); continue
        r = rate(t); k = 1 if r <= 1 / 80 else (3 if r <= 1 / 10 else 5)
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
