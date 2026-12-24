"""PACAR PIXEL scene: how a TORQUE CONVERTER works (2026-12-25, GEARBOX & DRIVETRAIN, steel/gold palette).
Axis = world X, engine on the LEFT (x < 0), automatic gearbox on the right. Units: 1 = 100 mm (about 300 mm converter).
  FLEXPLATE (crank) -> COVER + IMPELLER SHELL (one welded housing) -> IMPELLER blades (blue)  = engine speed Ni
  TURBINE blades (gold) + turbine hub, splined to the gearbox INPUT SHAFT                     = turbine speed Nt
  STATOR (teal) between them at the inner radius, on a ONE-WAY CLUTCH on the fixed stator support tube
  LOCK-UP piston + friction lining between turbine and cover (turns with the turbine, clamps onto the cover)
All parts are bodies of revolution cut on the plane y = 0 (back half kept, camera at -Y looks into the section).
Blades are full rings of flat plates (simplified: real blades are curved) clipped by a Boolean cutter (y < 0),
so they turn correctly through the cut.
Torus loop (meridional section): x = a cos(phi), r = RC + b sin(phi); phi 0 = impeller side, 90 = outer rim,
180 = turbine side, 270 = inner (stator). Oil circulates with increasing phi: out through the impeller, across the
rim into the turbine, inward through the turbine, through the stator, back into the impeller.
Story in VIDEO seconds (the launch is shortened, said on screen); rotation uses the slow-mo rate.
usage: python3 tc_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np

FPS = 24
SEGS = [(0.0, 1.5, 0.0), (1.5, 3.4, 1 / 160), (3.4, 5.6, 1 / 80), (5.6, 8.4, 1 / 40), (8.4, 11.2, 1 / 10),
        (11.2, 13.8, 1 / 4), (13.8, 16.4, 1.0)]
T_END = 16.4
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 1.0 if t >= T_END else 0.0

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def keyed(t, pts):
    if t <= pts[0][0]: return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if a <= t <= b: return va + (vb - va) * sm((t - a) / (b - a))
    return pts[-1][1]

NI = [(0, 750), (3.6, 750), (5.2, 2400), (8.4, 2500), (11.4, 2500), (12.6, 2150), (16.4, 2350), (99, 2350)]
NT = [(0, 0), (3.6, 0), (5.6, 250), (8.4, 1500), (10.0, 2250), (11.4, 2280), (12.6, 2150), (16.4, 2350), (99, 2350)]
SR_COUPLE = 0.88
T_LOCK0, T_LOCK1 = 11.9, 12.6
_TF = None
def t_free():
    """first time the speed ratio reaches the coupling point (stator starts to freewheel)."""
    global _TF
    if _TF is None:
        for x in np.arange(3.6, 16.4, 0.005):
            if keyed(x, NT) / keyed(x, NI) >= SR_COUPLE: _TF = float(x); break
    return _TF

def story(t):
    """Ni impeller (engine) rpm, Nt turbine rpm, Ns stator rpm, SR speed ratio, TR torque ratio,
    held (stator held by its one-way clutch), lock 0..1 (lock-up clamp), brake (car held), C oil loops/s (real)."""
    Ni = keyed(t, NI); Nt = keyed(t, NT); lock = sm((t - T_LOCK0) / (T_LOCK1 - T_LOCK0))
    if lock > 0.999: Nt = Ni
    SR = Nt / Ni; tf = t_free()
    held = t < tf
    Ns = 0.0 if held else 0.8 * Nt * sm((t - tf) / 0.5)
    TR = max(1.0, 2.0 - SR / SR_COUPLE) if held else 1.0
    C = 1.0 * max(0.0, Ni - Nt) / 60.0
    return dict(Ni=Ni, Nt=Nt, Ns=Ns, SR=SR, TR=TR, held=held, lock=lock, brake=t < 3.6, C=C)

def story_xray():
    return dict(Ni=2350, Nt=2350, Ns=1880, SR=1.0, TR=1.0, held=False, lock=1.0, brake=False, C=0.0)

_TAB = None
def angles(t):
    """integrated angles (rad, visual = slow-mo applied) of impeller, turbine, stator + oil loop phase (turns)."""
    global _TAB
    if _TAB is None:
        dt = 1 / 480; ts = np.arange(0, 23.0 + dt, dt); acc = np.zeros((len(ts), 4)); a = np.zeros(4)
        for i, x in enumerate(ts):
            acc[i] = a; s = story(x + dt / 2); r = rate(x + dt / 2)
            a = a + np.array([s["Ni"] / 60 * 2 * math.pi, s["Nt"] / 60 * 2 * math.pi, s["Ns"] / 60 * 2 * math.pi, s["C"]]) * r * dt
        _TAB = (ts, acc)
    ts, acc = _TAB
    return tuple(float(np.interp(t, ts, acc[:, j])) for j in range(4))

# ---- geometry constants (shared with compose) ----
RC = 0.95
A_SH, B_SH = 0.50, 0.50          # inner face of the shells (channel outer wall)
A_CO, B_CO = 0.17, 0.17          # core ring
PH_IMP = (-50, 88); PH_TUR = (92, 230); PH_STA = (236, 304)
X_COVER = -0.70                  # cover inner face at -0.65
def loop_xr(phi_deg, u):
    """point in the meridional section: u = 0 on the core, 1 on the shell."""
    p = math.radians(phi_deg); a = A_CO + (A_SH - A_CO) * u; b = B_CO + (B_SH - B_CO) * u
    return a * math.cos(p), RC + b * math.sin(p)
def lockup_x(lock): return -0.575 - 0.05 * lock     # piston centre x (lining face meets the cover at lock = 1)

if __name__ == "__main__":
    import bpy, bmesh
    from mathutils import Vector, Matrix
    from pixel_render import *
    MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"

    sc = setup_scene(light="STUDIO")
    M = dict(house=mat("house", (0.62, 0.65, 0.70)), houseIn=mat("houseIn", (0.36, 0.38, 0.43)),
             imp=mat("imp", (0.30, 0.62, 1.0)), tur=mat("tur", (1.0, 0.74, 0.18)), turS=mat("turS", (0.80, 0.62, 0.26)),
             sta=mat("sta", (0.15, 0.82, 0.70)), core=mat("core", (0.50, 0.54, 0.60)), shaft=mat("shaft", (0.86, 0.80, 0.55)),
             sup=mat("sup", (0.28, 0.30, 0.34)), flex=mat("flex", (0.48, 0.50, 0.56)), crank=mat("crank", (0.38, 0.40, 0.44)),
             bolt=mat("bolt", (0.95, 0.95, 0.98)), piston=mat("piston", (0.70, 0.72, 0.78)), lining=mat("lining", (0.45, 0.30, 0.18)),
             mark=mat("mark", (1.0, 0.85, 0.2)), case=mat("case", (0.22, 0.24, 0.28)), block=mat("block", (0.20, 0.22, 0.26)))

    def offset(pts, th):
        """polyline offset by th along its left normal (in (x, r))."""
        P = np.array(pts, float); out = []
        for i in range(len(P)):
            a = P[max(0, i - 1)]; b = P[min(len(P) - 1, i + 1)]; d = b - a; d /= (np.linalg.norm(d) + 1e-9)
            out.append(tuple(P[i] + th * np.array([-d[1], d[0]])))
        return out

    def revolve(name, poly, m, seg=36):
        """closed (x, r) polygon revolved about X over angles 0..pi (y = r sin a >= 0), capped on the cut plane."""
        bm = bmesh.new(); ang = [math.pi * i / seg for i in range(seg + 1)]
        R = [[bm.verts.new((x, r * math.sin(a), r * math.cos(a))) for (x, r) in poly] for a in ang]
        n = len(poly)
        for k in range(seg):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((R[k][i], R[k][j], R[k + 1][j], R[k + 1][i]))
        bm.faces.new(R[0]); bm.faces.new(R[seg][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return mesh_obj(name, bm, m)

    def shell(name, pts, th, m, seg=36):
        return revolve(name, list(pts) + offset(pts, th)[::-1], m, seg)

    def ellipse(a, b, p0, p1, n=24, rc=RC):
        return [(a * math.cos(math.radians(p)), rc + b * math.sin(math.radians(p))) for p in np.linspace(p0, p1, n)]

    def blades(name, nb, ph, m, th=0.03, u0=0.0, u1=1.0, phase=0.0):
        """nb flat blades filling the channel between core and shell for phi in ph (full ring)."""
        outer = [loop_xr(p, u1) for p in np.linspace(ph[0], ph[1], 16)]
        inner = [loop_xr(p, u0) for p in np.linspace(ph[1], ph[0], 10)]
        poly = outer + inner
        bm = bmesh.new()
        for k in range(nb):
            a = phase + 2 * math.pi * k / nb
            rad = Vector((0, math.sin(a), math.cos(a))); tan = Vector((0, math.cos(a), -math.sin(a)))
            L = [bm.verts.new(Vector((x, 0, 0)) + rad * r - tan * th / 2) for x, r in poly]
            Rr = [bm.verts.new(Vector((x, 0, 0)) + rad * r + tan * th / 2) for x, r in poly]
            bm.faces.new(L[::-1]); bm.faces.new(Rr)
            for i in range(len(poly)):
                j = (i + 1) % len(poly); bm.faces.new((L[i], L[j], Rr[j], Rr[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return mesh_obj(name, bm, m)

    cutter = box("cutter", (12, 12, 12), (0, -6.0, 0)); cutter.hide_render = True; cutter.display_type = "WIRE"
    def clip(o):
        md = o.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cutter
        for s in ("EXACT", "FLOAT", "FAST"):
            try: md.solver = s; break
            except Exception: pass
        return o

    # ---- housing (engine speed): impeller shell + cover, welded at the rim ----
    imp_shell = ellipse(A_SH, B_SH, 92, -90, 30) + [(0.16, RC - B_SH + 0.0), (0.24, 0.40), (0.26, 0.33), (1.30, 0.33)]
    shell("impShell", imp_shell, -0.05, M["house"])
    cover = [(0.02, RC + B_SH + 0.02), (-0.58, RC + B_SH + 0.02), (-0.65, RC + B_SH - 0.06), (-0.65, 0.18), (-0.78, 0.18), (-0.78, 0.0)]
    shell("cover", cover, 0.05, M["house"])
    # ---- turbine shell + hub (turbine speed, static body of revolution) ----
    tur_shell = ellipse(A_SH - 0.03, B_SH - 0.03, 88, 262, 28) + [(-0.20, 0.42), (-0.25, 0.30), (-0.25, 0.13)]
    shell("turShell", tur_shell, 0.04, M["turS"])
    # ---- core rings (split: impeller half x > 0, turbine half x < 0) ----
    revolve("coreI", ellipse(A_CO, B_CO, -88, 88, 18) + ellipse(A_CO - 0.05, B_CO - 0.05, 88, -88, 14), M["core"])
    revolve("coreT", ellipse(A_CO, B_CO, 92, 268, 18) + ellipse(A_CO - 0.05, B_CO - 0.05, 268, 92, 14), M["core"])
    # ---- stator hub + one-way clutch ring, fixed stator support tube, input shaft ----
    revolve("staHub", [(-0.15, 0.27), (0.12, 0.27), (0.12, 0.44), (-0.15, 0.44)], M["sta"])
    revolve("owc", [(-0.13, 0.26), (0.10, 0.26), (0.10, 0.30), (-0.13, 0.30)], M["bolt"])
    revolve("support", [(-0.10, 0.19), (1.70, 0.19), (1.70, 0.255), (-0.10, 0.255)], M["sup"])
    revolve("inshaft", [(-0.40, 0.0), (1.95, 0.0), (1.95, 0.12), (-0.40, 0.12)], M["shaft"])
    # ---- gearbox case wall (fixed, behind) + engine block face ----
    revolve("bell", [(1.30, 0.42), (1.38, 0.42), (1.38, 1.95), (1.30, 1.95)], M["case"])
    # ---- lock-up piston + lining (moves along X) ----
    LP = bpy.data.objects.new("lockup", None); bpy.context.scene.collection.objects.link(LP)
    revolve("piston", [(-0.015, 0.48), (0.015, 0.48), (0.015, 1.38), (-0.015, 1.38)], M["piston"]).parent = LP
    revolve("lining", [(-0.040, 1.12), (-0.015, 1.12), (-0.015, 1.36), (-0.040, 1.36)], M["lining"]).parent = LP
    # ---- rotating parts (clipped) ----
    IMP = clip(blades("impB", 24, PH_IMP, M["imp"], u0=0.0, u1=1.0))
    TUR = clip(blades("turB", 22, PH_TUR, M["tur"], u0=0.0, u1=0.94))
    STA = clip(blades("staB", 13, PH_STA, M["sta"], th=0.05, u0=0.0, u1=0.96))
    bm = bmesh.new()                                     # flexplate (half) + bolts (full ring, clipped) + crank flange
    revolve("flex", [(-0.92, 0.30), (-0.88, 0.30), (-0.88, 1.80), (-0.92, 1.80)], M["flex"])
    revolve("crank", [(-1.60, 0.0), (-0.92, 0.0), (-0.92, 0.40), (-1.60, 0.40)], M["crank"])
    revolve("block", [(-1.75, 0.0), (-1.62, 0.0), (-1.62, 2.1), (-1.75, 2.1)], M["block"])
    ENGM = []
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        ENGM.append(cyl(f"bolt{i}", 0.07, 0.12, (-0.95, 1.30 * math.sin(a), 1.30 * math.cos(a)), M["bolt"], seg=8, axis="X"))
        ENGM.append(box(f"lug{i}", (0.19, 0.16, 0.16), (-0.79, 1.30 * math.sin(a), 1.30 * math.cos(a)), M["mark"]))
        ENGM[-1].rotation_euler = (-a, 0, 0)
    for i in range(4):
        a = 2 * math.pi * i / 4 + 0.7
        ENGM.append(box(f"cm{i}", (0.30, 0.10, 0.10), (-1.25, 0.40 * math.sin(a), 0.40 * math.cos(a)), M["mark"]))
        ENGM[-1].rotation_euler = (-a, 0, 0)
    bpy.ops.object.select_all(action="DESELECT")
    for o in ENGM: o.select_set(True)
    bpy.context.view_layer.objects.active = ENGM[0]; bpy.ops.object.join(); ENG = clip(ENGM[0]); ENG.name = "engMarks"
    # input shaft key marks (turbine speed) + impeller hub marks
    sk = [box(f"sk{i}", (0.40, 0.05, 0.05), (xm, 0.0, 0.12), M["mark"]) for i, xm in enumerate((0.70, 1.65))]
    bpy.ops.object.select_all(action="DESELECT")
    for o in sk: o.select_set(True)
    bpy.context.view_layer.objects.active = sk[0]; bpy.ops.object.join(); SHK = clip(sk[0])
    hk = [box(f"hk{i}", (0.30, 0.06, 0.06), (1.05, 0.38 * math.sin(a), 0.38 * math.cos(a)), M["mark"]) for i, a in enumerate((0.4, 2.5, 4.6))]
    for o, a in zip(hk, (0.4, 2.5, 4.6)): o.rotation_euler = (-a, 0, 0)
    bpy.ops.object.select_all(action="DESELECT")
    for o in hk: o.select_set(True)
    bpy.context.view_layer.objects.active = hk[0]; bpy.ops.object.join(); HUBK = clip(hk[0])

    for o in (ENG, SHK, HUBK):                        # bake transforms so each part turns about the X axis
        o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    cam = make_camera(50)

    def pose(t, A=None, st=None):
        st = st or story(t)
        ai, at, as_, _ = A if A is not None else angles(t)
        for o in (IMP, ENG, HUBK): o.rotation_euler = (-ai, 0, 0)
        for o in (TUR, SHK): o.rotation_euler = (-at, 0, 0)
        STA.rotation_euler = (-as_, 0, 0)
        LP.location = (lockup_x(st["lock"]), 0, 0)
        k = st["lock"]; M["lining"].diffuse_color = (0.45 + 0.55 * k, 0.30 + 0.48 * k, 0.18 + 0.02 * k, 1)
        return st

    T_TOP = Vector((-0.05, 0, 0.95)); T_IN = Vector((0.0, 0, 0.55)); T_W = Vector((0.15, 0, 0.0)); T_LK = Vector((-0.55, 0, 1.15))
    KEYS_MAIN = [   # t, cam pos, target, lens
        (0.0, T_TOP + Vector((1.2, -7.2, 1.3)), T_TOP, 50),
        (3.2, T_TOP + Vector((1.0, -7.0, 1.2)), T_TOP, 50),
        (3.6, T_TOP + Vector((-1.4, -7.0, 1.0)), T_TOP, 50),
        (5.4, T_TOP + Vector((-1.6, -6.8, 0.9)), T_TOP, 50),
        (6.0, T_IN + Vector((1.4, -6.4, 0.9)), T_IN, 50),
        (8.2, T_IN + Vector((1.2, -6.2, 0.8)), T_IN, 50),
        (8.9, T_W + Vector((5.0, -11.5, 4.2)), T_W, 50),
        (11.0, T_W + Vector((4.2, -12.0, 3.8)), T_W, 50),
        (11.6, T_LK + Vector((-2.2, -7.0, 1.6)), T_LK, 50),
        (13.6, T_LK + Vector((-2.0, -6.8, 1.5)), T_LK, 50),
        (14.1, T_W + Vector((-4.5, -11.5, 3.6)), T_W, 50),
        (14.9, T_W + Vector((-4.0, -12.0, 3.4)), T_W, 50),
        (16.4, T_TOP + Vector((1.2, -7.2, 1.3)), T_TOP, 50),
    ]
    KEYS_XRAY = [(0.0, Vector((0.1, -40, 0.0)), Vector((0.1, 0, 0.0)), 50), (99, Vector((0.1, -40, 0.0)), Vector((0.1, 0, 0.0)), 50)]
    KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
    def cam_state(t):
        for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0) if t1 > t0 else 1
                k = k ** 2 if abs(t0 - 14.9) < 1e-6 else sm(k)          # fast push-in at the climax
                aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
        t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

    if MODE == "xray":
        bpy.data.objects["block"].hide_render = True

    def set_state(t): pose(t); cam_state(t)
    def cam_data():
        bpy.context.view_layer.update()
        Mi = cam.matrix_world.inverted()
        return dict(Mi=[list(r) for r in Mi], th=12.0 / cam.data.lens)
    def P3(x, r, a=0.0):
        p = proj(cam, Vector((x, r * math.sin(a), r * math.cos(a)))); return [p[0], p[1], p[2]]
    def data_for(t):
        st = pose(t); cam_state(t)
        d = dict(t=t, cam=cam_data())
        xi, ri = loop_xr(20, 0.6); xt, rt = loop_xr(160, 0.6); xs, rs = loop_xr(270, 0.5)
        d.update(imp=P3(xi, ri, 0.05), tur=P3(xt, rt, 0.05), sta=P3(xs, rs, 0.05), lock=P3(lockup_x(st["lock"]) - 0.03, 1.25, 0.02),
                 cover=P3(-0.67, 1.2, 0.02), flex=P3(-0.9, 1.70, 0.1), shaft=P3(1.85, 0.12, 0.0), owc=P3(-0.01, 0.28, 0.0),
                 rim=P3(0.0, RC + 0.38, 0.05), crank=P3(-1.4, 0.40, 0.0), support=P3(1.5, 0.255, 0.0),
                 imp_b=P3(xi, ri, math.pi - 0.05), tur_b=P3(xt, rt, math.pi - 0.05))
        return d

    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.5, 4.6, 7.0, 10.0, 12.8, 14.5, 15.6, 16.3):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        set_state(7.0); d = cam_data(); p = Vector((0.1, 0.05, 0.6)); q = proj(cam, p)
        Mi = Matrix(d["Mi"]); c = Mi @ p
        print("proj", q[:2], "mine", (W / 2 + (c.x / -c.z) / d["th"] * H / 2, H / 2 - (c.y / -c.z) / d["th"] * H / 2))
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def sx(tt):
                st = story_xray(); sp = 2 * math.pi * 0.5 * tt
                pose(16.5, A=(sp, sp, sp * 0.8, 0.0), st=st); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", sx, t, 1 / FPS, 1); continue
        r = rate(t); k = 1 if r <= 1 / 40 else (3 if r <= 1 / 10 else 5)
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
