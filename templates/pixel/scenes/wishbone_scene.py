"""PACAR PIXEL scene: double wishbone (2026-12-23, SUSPENSION, ice-blue palette).
Front-left corner seen from the front (camera at -Y looking +Y; +X = outboard, Z up). 1 unit = 100 mm, NO exaggeration.
Body-fixed frame: subframe, upper-arm bracket, coilover tower, rack and gearbox stay still; the road moves.
Kinematics (exact planar four-bar in the front view):
  lower arm (long, 460 mm) pivots about A (axis parallel to Y), upper arm (short, 229 mm) about E.
  knuckle = rigid body through the lower ball joint B and the upper ball joint C (|BC| constant): for each lower-arm angle,
  C = intersection of the circle about E (upper arm) and the circle about B (knuckle). Wheel travel -> arm angle by brentq.
  Short upper arm, inclined slightly up toward the wheel -> NEGATIVE camber gain in bump: about -1.5 deg at +40 mm.
  Coilover from the lower arm (62 % out) to the body tower, passing through the fork of the upper wishbone.
Story: bump = quarter-car sim (qcar_sim) 30 km/h over an 80 mm x 1.5 m hump (shock 1400 / 2800 Ns/m). Corner (14.8-17.5 s):
  body rolls 3 deg -> in the body frame the road tilts about the car centreline (x = -0.35); outer wheel compresses ~40 mm.
usage: python3 wishbone_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
Import-safe: geometry/kinematics only; the Blender scene is built when run as a script.
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np
from scipy.optimize import brentq
import qcar_sim as Q
Q.V, Q.HB, Q.LB = 30 / 3.6, 0.08, 1.5

FPS = 24
SIM = Q.sim(1400, 2800, t0=-0.06, t1=2.2)
def st(tau):
    a = SIM; i = np.searchsorted(a[:, 0], tau); i = max(1, min(len(a) - 1, i))
    k = (tau - a[i - 1, 0]) / (a[i, 0] - a[i - 1, 0]); r = a[i - 1] + (a[i] - a[i - 1]) * k
    return dict(zs=r[1], zu=r[2], road=r[3], vrel=r[4])

# ---------------- timeline ----------------
SEGS = [(0.0, 1.5, 0.0), (1.5, 4.0, 1 / 160), (4.0, 6.0, 1 / 80), (6.0, 8.0, 1 / 40), (8.0, 10.5, 1 / 10), (10.5, 13.0, 1 / 4)]
TAU0 = 0.030
T_REAL, T_CORNER, T_CAR = 13.0, 14.8, 17.5
def tau_of(t):
    if t >= T_REAL: return -0.05 + (t - T_REAL)
    s = TAU0
    for a, b, w in SEGS:
        if t <= a: break
        s += w * (min(t, b) - a)
    return s
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 1.0
def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
ROLL = math.radians(3.0); XC = -0.35
def roll_of(t):
    if t < T_CORNER or t >= T_CAR: return 0.0
    u = t - T_CORNER
    return ROLL * (smooth(u / 0.7) if u < 1.9 else 1 - smooth((u - 1.9) / 0.6))

# ---------------- geometry (2D front view: x, z) ----------------
A2 = np.array([2.0, 1.7]); B2 = np.array([6.6, 1.5]); E2 = np.array([4.0, 4.8]); C2 = np.array([6.25, 5.2])
W2 = np.array([7.4, 3.2]); D_FR = 0.62
LL = float(np.linalg.norm(B2 - A2)); LU = float(np.linalg.norm(C2 - E2)); LK = float(np.linalg.norm(C2 - B2))
TH0 = math.atan2(B2[1] - A2[1], B2[0] - A2[0]); UH0 = math.atan2(C2[1] - E2[1], C2[0] - E2[0])
RW, TW = 3.2, 2.2
TOWER = np.array([4.35, 9.0])     # coilover top mount (body)

def _ci(p0, r0, p1, r1, near):
    d = float(np.linalg.norm(p1 - p0)); a = (r0 * r0 - r1 * r1 + d * d) / (2 * d); h = math.sqrt(max(0.0, r0 * r0 - a * a))
    m = p0 + a * (p1 - p0) / d; n = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) / d
    return min((m + h * n, m - h * n), key=lambda q: float(np.linalg.norm(q - near)))
def kin(th):
    Bp = A2 + LL * np.array([math.cos(th), math.sin(th)]); Cp = _ci(E2, LU, Bp, LK, C2)
    ang = math.atan2(*(Cp - Bp)[::-1]) - math.atan2(*(C2 - B2)[::-1])      # CCW in (x,z); + = top inward
    c, s = math.cos(ang), math.sin(ang); R = np.array([[c, -s], [s, c]])
    return Bp, Cp, ang, Bp + R @ (W2 - B2)
def solve_travel(s):
    return brentq(lambda th: kin(th)[3][1] - (W2[1] + s), TH0 - 0.7, TH0 + 0.7)
def camber_body(s):
    """camber (deg, top inward negative) relative to the body for wheel travel s (units, 1 = 100 mm)."""
    return -math.degrees(kin(solve_travel(s))[2])
def travel_roll(r):
    """outer-wheel compression (units) when the body rolls by r rad: wheel must touch the tilted road."""
    return math.tan(r) * (W2[0] - XC)

if __name__ == "__main__":
    MODE = sys.argv[1] if len(sys.argv) > 1 else "stills"
    from pixel_render import *
    from mathutils import Vector, Matrix
    import bmesh

    sc = setup_scene(light="STUDIO")
    M_ = dict(tyre=mat("tyre", (0.10, 0.11, 0.13)), rim=mat("rim", (0.78, 0.82, 0.88)), hub=mat("hub", (0.36, 0.40, 0.46)),
              tube=mat("tube", (0.30, 0.46, 0.62)), rod=mat("rod", (0.92, 0.94, 0.96)),
              spring=mat("spring", (0.35, 0.80, 1.0)), body=mat("body", (0.34, 0.42, 0.56)), body2=mat("body2", (0.20, 0.25, 0.34)),
              road=mat("road", (0.20, 0.22, 0.28)), line=mat("line", (0.95, 0.95, 0.85)), bump=mat("bump", (0.95, 0.78, 0.20)),
              mount=mat("mount", (0.12, 0.13, 0.16)), knuckle=mat("knuckle", (0.62, 0.66, 0.72)),
              uarm=mat("uarm", (0.95, 0.62, 0.22)), larm=mat("larm", (0.30, 0.62, 0.95)),
              bush=mat("bush", (0.10, 0.10, 0.12)), ball=mat("ball", (1.0, 0.92, 0.45)),
              sub=mat("sub", (0.18, 0.20, 0.26)), rack=mat("rack", (0.40, 0.44, 0.50)), shaft=mat("shaft", (0.50, 0.52, 0.56)),
              boot=mat("boot", (0.08, 0.08, 0.10)), disc=mat("disc", (0.55, 0.57, 0.60)), cal=mat("cal", (0.85, 0.20, 0.22)))
    def V(*a): return Vector(a)
    def V3(p2, y=0.0): return Vector((float(p2[0]), y, float(p2[1])))
    A, B0, E, C0, W0 = V3(A2), V3(B2), V3(E2), V3(C2), V3(W2)
    def empty(name, loc=(0, 0, 0)):
        e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc; return e
    def parent(o, p):
        bpy.context.view_layer.update(); o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); return o
    def make_spring(name, r=0.62, wire=0.1, turns=6.0, seg=14):
        bm = bmesh.new(); rings = []; n = int(turns * seg)
        for i in range(n + 1):
            th = 2 * math.pi * i / seg; z = i / n
            c = Vector((r * math.cos(th), r * math.sin(th), z)); nrm = Vector((math.cos(th), math.sin(th), 0))
            rings.append([bm.verts.new(c + nrm * math.cos(2 * math.pi * j / 6) * wire + Vector((0, 0, math.sin(2 * math.pi * j / 6) * wire / 2.5))) for j in range(6)])
        for a, b in zip(rings, rings[1:]):
            for j in range(6): bm.faces.new((a[j], a[(j + 1) % 6], b[(j + 1) % 6], b[j]))
        return mesh_obj(name, bm, M_["spring"])
    def bump_mesh(name):
        bm = bmesh.new(); n = 28; prof = []; L = Q.LB * 10
        for i in range(n + 1):
            u = -L / 2 + L * i / n; prof.append((u, Q.HB * 10 * math.cos(math.pi * u / L) ** 2))
        f0 = [bm.verts.new((-2.5, u, h)) for u, h in prof]; f1 = [bm.verts.new((10.5, u, h)) for u, h in prof]
        for i in range(n): bm.faces.new((f0[i], f0[i + 1], f1[i + 1], f1[i]))
        bm.faces.new(f0[::-1]); bm.faces.new(f1)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return mesh_obj(name, bm, M_["bump"])
    def orient(o, p, u):
        o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(u)

    # ---- fixed body ----
    BODY = [box("sub_f", (3.6, 0.7, 0.6), (0.3, -1.4, A.z), M_["sub"]), box("sub_r", (3.6, 0.7, 0.6), (0.3, 1.4, A.z), M_["sub"]),
            cyl("lbush_f", 0.38, 0.7, (A.x, -1.4, A.z), M_["bush"], seg=14, axis="Y"),
            cyl("lbush_r", 0.38, 0.7, (A.x, 1.4, A.z), M_["bush"], seg=14, axis="Y"),
            box("ubracket", (0.5, 3.6, 1.4), (E.x - 0.55, 0, E.z + 0.2), M_["body"]),
            cyl("ubush_f", 0.3, 0.5, (E.x, -1.5, E.z), M_["bush"], seg=14, axis="Y"),
            cyl("ubush_r", 0.3, 0.5, (E.x, 1.5, E.z), M_["bush"], seg=14, axis="Y"),
            box("rail", (0.4, 4.0, 3.0), (E.x - 1.0, 0, 6.6), M_["body2"]),
            box("tower", (2.2, 2.2, 0.3), (TOWER[0], 0, TOWER[1] + 0.25), M_["body"]),
            cyl("topmount", 0.55, 0.35, (TOWER[0], 0, TOWER[1]), M_["mount"], seg=18),
            cyl("rackhouse", 0.3, 3.0, (0.6, 1.6, 3.0), M_["rack"], seg=12, axis="X"),
            cyl("gearbox", 0.9, 1.2, (-1.2, 0, 3.0), M_["sub"], seg=16, axis="X")]
    ROAD = box("road", (16, 46, 0.6), (4.0, -8, -0.3), M_["road"]); BUMP = bump_mesh("bump")
    DASH = [box(f"dash{i}", (0.25, 1.6, 0.05), (10.0, 0, 0.0), M_["line"]) for i in range(8)]
    ROADS = [ROAD] + DASH
    # ---- arms ----
    LARM = empty("larmE", A)
    for o in [tube_between("la_f", (A.x, -1.4, A.z), B0, 0.2, M_["larm"]), tube_between("la_r", (A.x, 1.4, A.z), B0, 0.2, M_["larm"])]:
        parent(o, LARM)
    D0 = A + (B0 - A) * D_FR
    LMNT = box("la_mount", (0.5, 0.9, 0.35), D0 + V(0, 0, 0.1), M_["larm"]); parent(LMNT, LARM)
    UARM = empty("uarmE", E)
    for o in [tube_between("ua_f", (E.x, -1.5, E.z), C0, 0.21, M_["uarm"]), tube_between("ua_r", (E.x, 1.5, E.z), C0, 0.21, M_["uarm"])]:
        parent(o, UARM)
    # ---- knuckle body ----
    KN = empty("KN")
    kn = [sphere("lbj", B0, 0.3, M_["ball"]), sphere("ubj", C0, 0.27, M_["ball"]),
          tube_between("kn_lo", B0, V(6.4, 0, 2.6), 0.28, M_["knuckle"]),
          box("kn_hub", (0.55, 1.2, 1.5), (6.4, 0, 3.2), M_["knuckle"]),
          tube_between("kn_up", V(6.4, 0, 3.8), C0, 0.24, M_["knuckle"]),
          tube_between("kn_arm", V(6.35, 0.4, 3.4), V(6.0, 1.6, 3.0), 0.15, M_["knuckle"]),
          sphere("kn_tball", V(6.0, 1.6, 3.0), 0.18, M_["ball"]),
          cyl("hubshaft", 0.45, 1.0, (6.9, 0, W0.z), M_["hub"], seg=16, axis="X"),
          cyl("disc", 2.2, 0.22, (6.95, 0, W0.z), M_["disc"], seg=28, axis="X"),
          box("caliper", (0.6, 1.2, 0.9), (6.95, 1.2, W0.z + 1.6), M_["cal"], rot=(math.radians(-35), 0, 0))]
    for o in kn: parent(o, KN)
    SPIN = empty("spin", W0); parent(SPIN, KN)
    wheel = [cyl("tyre", RW, TW, W0, M_["tyre"], seg=36, axis="X"), cyl("rim", 2.1, TW + 0.04, W0, M_["rim"], seg=30, axis="X")]
    for i in range(5):
        a = 2 * math.pi * i / 5
        wheel.append(box(f"spk{i}", (0.2, 0.42, 1.9), (W0.x + TW / 2 + 0.04, 0.95 * math.sin(a), W0.z + 0.95 * math.cos(a)), M_["hub"], rot=(-a, 0, 0)))
    wheel.append(cyl("cap", 0.5, 0.1, (W0.x + TW / 2 + 0.06, 0, W0.z), M_["hub"], seg=12, axis="X"))
    for o in wheel: parent(o, SPIN)
    # ---- coilover (placed each frame) ----
    SPRING = make_spring("spring"); SEATLO = cyl("seatlo", 0.75, 0.1, (0, 0, 0), M_["mount"], seg=18)
    SEATUP = cyl("seatup", 0.75, 0.12, (0, 0, 0), M_["mount"], seg=18)
    DTUBE = cyl("dtube", 0.28, 1.0, (0, 0, 0), M_["tube"], seg=14); DROD = cyl("drod", 0.09, 1.0, (0, 0, 0), M_["rod"], seg=10)
    TIE = cyl("tierod", 0.12, 1.0, (0, 0, 0), M_["rack"], seg=10); TIEB = sphere("tieball", (2.1, 1.6, 3.0), 0.2, M_["ball"])
    SHAFT = cyl("shaft", 0.17, 1.0, (0, 0, 0), M_["shaft"], seg=10)
    G_OUT = V(-0.6, 0, 3.0); H_IN0 = V(6.2, 0, 3.2)
    BOOT_I = sphere("boot_i", G_OUT, 0.42, M_["boot"]); BOOT_O = sphere("boot_o", (0, 0, 0), 0.42, M_["boot"])
    RIN = V(2.1, 1.6, 3.0); K0 = V(6.0, 1.6, 3.0)
    cam = make_camera(50)
    TUBE_L = 3.0

    STATE = {}
    def pose(tau, roll):
        s = st(tau)
        travel = (s["zu"] - s["zs"]) if roll == 0 else travel_roll(roll) / 10.0
        th = solve_travel(travel * 10); Bp, Cp, ang, Wp = kin(th)
        uh = math.atan2(Cp[1] - E2[1], Cp[0] - E2[0])
        LARM.rotation_euler = (0, TH0 - th, 0); UARM.rotation_euler = (0, UH0 - uh, 0)
        M = Matrix.Translation(V3(Bp)) @ Matrix.Rotation(-ang, 4, "Y") @ Matrix.Translation(-B0)
        KN.matrix_world = M
        dist = Q.V * max(tau, -0.06) if roll == 0 else 9.0 * (tau - (-0.05))
        SPIN.matrix_parent_inverse = Matrix.Identity(4); SPIN.location = W0; SPIN.rotation_euler = (-dist / (RW / 10.0), 0, 0)
        bpy.context.view_layer.update()
        d = LMNT.matrix_world @ Vector((0, 0, 0)) + Vector((0, 0, 0.2)); top = V3(TOWER)
        u = (top - d).normalized(); L = (top - d).length
        orient(SEATLO, d + u * 0.9, u); orient(SEATUP, top - u * 0.4, u)
        orient(SPRING, d + u * 0.95, u); SPRING.scale = (1, 1, L - 1.4)
        place_between(DTUBE, d, d + u * TUBE_L); place_between(DROD, d + u * TUBE_L, top)
        k = M @ K0; place_between(TIE, RIN, k)
        hin = M @ H_IN0; place_between(SHAFT, G_OUT, hin); BOOT_O.location = hin
        if roll == 0:
            zr = -s["zs"] * 10
            for o in ROADS: o.rotation_euler = (0, 0, 0)
            ROAD.location = (4.0, -8, zr - 0.3)
            yc = -(Q.LB * 10) / 2 + Q.V * 10 * tau
            BUMP.location = (0, yc, zr) if -40 < yc < 12 else (0, 0, -60)
            off = (Q.V * 10 * max(tau, -0.06)) % 5.0
            for i, o in enumerate(DASH): o.location = (10.0, -30 + i * 5.0 + off, zr + 0.01)
        else:
            BUMP.location = (0, 0, -60)
            Rr = Matrix.Rotation(-roll, 4, "Y"); piv = Vector((XC, 0, 0))
            off = (9.0 * 10 * (tau + 0.05)) % 5.0
            for o, loc in [(ROAD, Vector((4.0, -8, -0.3)))] + [(o, Vector((10.0, -30 + i * 5.0 + off, 0.01))) for i, o in enumerate(DASH)]:
                o.location = piv + Rr.to_3x3() @ (loc - piv); o.rotation_euler = (0, -roll, 0)
        STATE.update(s=s, travel=travel, M=M, Bp=Bp, Cp=Cp, ang=ang, d=d, top=top, u=u, k=k)
        return STATE

    # ---------------- cameras ----------------
    C_CLOSE = (V(5.0, 0, 4.3), V(-3.0, -17.0, 6.5))
    C_ARMS = (V(4.6, 0, 3.6), V(-2.0, -13.5, 5.5))
    C_MID = (V(5.8, 0, 4.2), V(0, -19.0, 1.8))
    C_WIDE = (V(4.6, 0, 4.4), V(0, -21.5, 3.0))
    C_34 = (V(4.6, 0, 4.2), V(-9, -15, 10))
    C_RW = (V(4.8, 0, 4.0), V(-10, -17, 9))
    C_PUSH = (V(5.9, 0, 3.6), V(-2.5, -11, 3.5))
    C_CORNER = (V(5.4, 0, 3.6), V(0, -22.0, 1.5))
    def K(t, c, lens=30): return (t, c[0] + c[1], c[0], lens)
    KEYS_MAIN = [K(0.0, C_CLOSE), K(1.5, C_CLOSE), K(2.2, C_ARMS), K(4.0, C_ARMS), K(4.6, C_MID), K(8.0, C_MID), K(8.7, C_WIDE),
                 K(10.5, C_WIDE), K(11.3, C_34), K(12.99, C_34), K(13.0, C_RW), K(13.25, C_RW), K(13.6, C_PUSH), K(14.6, C_PUSH),
                 K(15.1, C_CORNER), K(17.5, C_CORNER)]
    PUSH_T0 = 13.25
    KEYS_XRAY = [K(0.0, (V(5.0, 0, 4.4), V(-6, -20, 8)), 30), K(99, (V(5.0, 0, 4.4), V(-6, -20, 8)), 30)]
    KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
    def cam_state(t):
        for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0) if t1 > t0 else 1
                k = k * k if abs(t0 - PUSH_T0) < 1e-6 else smooth(k)
                aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
        t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)
    if MODE == "xray":
        for o in BODY + [ROAD, BUMP] + DASH: o.hide_render = True
    def set_state(t): pose(tau_of(t), roll_of(t)); cam_state(t)
    def P3(p): return proj(cam, Vector(p))
    def data_for(t):
        tau = tau_of(t); S = pose(tau, roll_of(t)); cam_state(t); bpy.context.view_layer.update()
        M = S["M"]; trav = S["travel"]
        arcs_l, arcs_u = [], []
        for sm in np.linspace(-0.6, 0.9, 11):
            th = solve_travel(sm); Bp, Cp, _, _ = kin(th)
            arcs_l.append(P3(V3(Bp, -0.35))); arcs_u.append(P3(V3(Cp, -0.3)))
        cb = camber_body(trav * 10); r = roll_of(t)
        d = dict(t=t, tau=tau, travel=trav, vrel=S["s"]["vrel"], roll=math.degrees(r), camber=cb,
                 camber_road=cb + math.degrees(r),
                 lbj=P3(V3(S["Bp"], -0.3)), ubj=P3(V3(S["Cp"], -0.3)), arcs_l=arcs_l, arcs_u=arcs_u,
                 uarm=P3(V3(E2 + (S["Cp"] - E2) * 0.45, -0.9)), larm=P3(V3(A2 + (S["Bp"] - A2) * 0.3, -1.0)),
                 spring=P3(S["d"] + S["u"] * 3.2 + V(-0.6, -0.4, 0)), damper=P3(S["d"] + S["u"] * 1.4 + V(-0.3, -0.3, 0)),
                 knuckle=P3(M @ V(6.4, -0.6, 3.9)), wheel=P3(M @ W0), contact=P3(M @ (W0 + V(0, -0.8, -RW))),
                 wtop=P3(M @ (W0 + V(TW / 2, -0.2, RW))), wbot=P3(M @ (W0 + V(TW / 2, -0.2, -RW))),
                 axis_top=P3(V3(S["Cp"] + (S["Cp"] - S["Bp"]) * 0.35, -0.3)), axis_bot=P3(V3(S["Bp"] - (S["Cp"] - S["Bp"]) * 0.42, -0.3)),
                 bush=P3(V(A.x, -1.4, A.z)), tower=P3(V3(TOWER) + V(0, -0.6, 0)))
        return d

    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 3.0, 5.0, 6.8, 9.5, 11.8, 13.1, 14.0, 16.0):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def sx(tt): pose(1.5, 0.0); SPIN.rotation_euler = (-(Q.V * tt) / (RW / 10.0), 0, 0); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", sx, t, 1 / FPS, 3); continue
        r = rate(t); k = 1 if (t < T_REAL and r <= 1 / 40) or t >= T_CORNER else 3
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
