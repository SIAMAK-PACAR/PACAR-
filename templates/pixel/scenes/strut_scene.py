"""PACAR PIXEL scene: MacPherson strut (2026-12-16, SUSPENSION, ice-blue palette).
Front-left corner seen from the front (camera at -Y looking +Y; +X = outboard, Z up). 1 unit = 100 mm, NO exaggeration.
Body-fixed frame: strut tower, top mount, subframe, rack and gearbox stay still; the road moves (body heave from the sim).
Kinematics (exact, planar for bump + rigid rotation for steering):
  lower arm pivots about an axis parallel to Y through A=(2.7, *, 1.5); ball joint B on its circle (radius |B0-A|).
  knuckle + damper tube + lower spring seat + hub + wheel = one rigid body; the damper axis must pass through the top
  mount T -> for every arm angle the knuckle angle phi is solved (brentq). Wheel travel = sim(zu - zs).
  steering: the whole knuckle body rotates by delta about the steering axis T -> B'; tie-rod length kept constant
  (inner end on the rack slides in X).
Bump: quarter-car sim (qcar_sim) 30 km/h over a 70 mm x 1.5 m hump, shock bump 1400 / rebound 2800 Ns/m.
usage: python3 strut_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
from pixel_render import *
from mathutils import Vector, Matrix
import bmesh
import numpy as np
from scipy.optimize import brentq
import qcar_sim as Q
Q.V, Q.HB, Q.LB = 30 / 3.6, 0.07, 1.5

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24
SIM = Q.sim(1400, 2800, t0=-0.06, t1=2.2)
def st(tau):
    a = SIM; i = np.searchsorted(a[:, 0], tau); i = max(1, min(len(a) - 1, i))
    k = (tau - a[i - 1, 0]) / (a[i, 0] - a[i - 1, 0]); r = a[i - 1] + (a[i] - a[i - 1]) * k
    return dict(zs=r[1], zu=r[2], road=r[3], vrel=r[4])

# ---------------- timeline ----------------
SEGS = [(0.0, 1.5, 0.0), (1.5, 4.0, 1 / 160), (4.0, 6.0, 1 / 80), (6.0, 8.0, 1 / 40), (8.0, 10.5, 1 / 10), (10.5, 13.0, 1 / 4)]
TAU0 = 0.030
T_REAL, T_STEER, T_CAR = 13.0, 14.8, 17.5
def tau_of(t):
    if t >= T_REAL: return -0.05 + (t - T_REAL)               # real-speed replay of the same bump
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
DMAX = math.radians(30)
def steer_of(t):
    if t < T_STEER or t >= T_CAR: return 0.0
    u = t - T_STEER
    return DMAX * (smooth(u / 0.8) if u < 1.6 else 1 - smooth((u - 1.6) / 0.8))

# ---------------- geometry (rest) ----------------
T = Vector((5.3, 0, 9.6))          # top mount centre (body)
A = Vector((2.7, 0, 1.5))          # lower-arm pivot axis (parallel to Y)
B0 = Vector((6.6, 0, 1.5))         # lower ball joint
SB0 = Vector((6.15, 0, 4.2))       # damper tube bottom (on the knuckle)
U0 = (T - SB0).normalized()        # damper axis
W0 = Vector((7.4, 0, 3.2))         # wheel centre
K0 = Vector((6.0, 1.4, 3.9))       # steering-arm ball (behind the axle)
RACK_Y, RACK_Z = 1.4, 3.9
H_IN0 = Vector((6.2, 0, 3.2))      # driveshaft outer joint
G_OUT = Vector((-0.6, 0, 3.0))     # gearbox output (fixed)
RW, TW = 3.2, 2.2
TUBE_LEN, RIN, ROUT = 4.2, 0.22, 0.28
ROD = 2.6                          # piston below the top mount
SEAT_LO = 2.6                      # lower spring seat along the axis from SB
SEAT_UP = 0.35                     # upper seat below T
LARM = (B0 - A).length
TH0 = math.atan2(B0.z - A.z, B0.x - A.x)
LTIE = (K0 - Vector((2.0, RACK_Y, RACK_Z))).length

def Ry(a): return Matrix.Rotation(a, 3, "Y")
def knuckle_2d(th):
    Bp = A + Vector((LARM * math.cos(th), 0, LARM * math.sin(th)))
    def f(phi):
        R = Ry(phi); sb = Bp + R @ (SB0 - B0); u = R @ U0; d = T - sb
        return d.x * u.z - d.z * u.x
    phi = brentq(f, -0.6, 0.6)
    return Bp, phi
def wheel_z(th):
    Bp, phi = knuckle_2d(th); return (Bp + Ry(phi) @ (W0 - B0)).z
def solve_travel(s):
    return brentq(lambda th: wheel_z(th) - (W0.z + s), TH0 - 0.6, TH0 + 0.6)

def knuckle_matrix(s, delta):
    th = solve_travel(s); Bp, phi = knuckle_2d(th)
    M = Matrix.Translation(Bp) @ Ry(phi).to_4x4() @ Matrix.Translation(-B0)
    if abs(delta) > 1e-9:
        ax = (Bp - T).normalized()
        M = Matrix.Translation(T) @ Matrix.Rotation(delta, 4, ax) @ Matrix.Translation(-T) @ M
    return M, th, Bp

# ---------------- scene ----------------
sc = setup_scene(light="STUDIO")
M_ = dict(tyre=mat("tyre", (0.10, 0.11, 0.13)), rim=mat("rim", (0.78, 0.82, 0.88)), hub=mat("hub", (0.36, 0.40, 0.46)),
          tube=mat("tube", (0.30, 0.46, 0.62)), rod=mat("rod", (0.92, 0.94, 0.96)), piston=mat("piston", (0.95, 0.80, 0.35)),
          spring=mat("spring", (0.35, 0.80, 1.0)), body=mat("body", (0.34, 0.42, 0.56)), body2=mat("body2", (0.20, 0.25, 0.34)),
          road=mat("road", (0.20, 0.22, 0.28)), line=mat("line", (0.95, 0.95, 0.85)), bump=mat("bump", (0.95, 0.78, 0.20)),
          mount=mat("mount", (0.12, 0.13, 0.16)), knuckle=mat("knuckle", (0.62, 0.66, 0.72)), arm=mat("arm", (0.26, 0.30, 0.38)),
          bush=mat("bush", (0.10, 0.10, 0.12)), ball=mat("ball", (0.95, 0.55, 0.25)), bearing=mat("bearing", (1.0, 0.85, 0.3)),
          sub=mat("sub", (0.18, 0.20, 0.26)), rack=mat("rack", (0.40, 0.44, 0.50)), shaft=mat("shaft", (0.50, 0.52, 0.56)),
          boot=mat("boot", (0.08, 0.08, 0.10)))

def make_spring(name, r=0.72, wire=0.11, turns=5.5, seg=14):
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

def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc; return e
def parent(o, p):
    bpy.context.view_layer.update(); o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); return o

BODY, ROADO, KNUO = [], [], []
# fixed body / chassis
BODY += [box("tower", (3.0, 3.0, 0.25), (T.x, 0, T.z + 0.6), M_["body"]),
         box("wing", (4.6, 0.2, 3.6), (5.6, 1.9, 8.4), M_["body2"]),
         box("towerwall", (0.25, 3.0, 2.4), (T.x - 1.55, 0, T.z - 0.5), M_["body"]),
         cyl("topmount", 0.72, 0.45, (T.x, 0, T.z + 0.25), M_["mount"], seg=20),
         box("sub_f", (4.6, 0.7, 0.6), (0.3, -0.6, A.z), M_["sub"]), box("sub_r", (4.6, 0.7, 0.6), (0.3, 2.6, A.z), M_["sub"]),
         cyl("bush_f", 0.42, 0.8, (A.x, -0.6, A.z), M_["bush"], seg=14, axis="Y"),
         cyl("bush_r", 0.42, 0.8, (A.x, 2.6, A.z), M_["bush"], seg=14, axis="Y"),
         cyl("rackhouse", 0.3, 3.4, (0.2, RACK_Y, RACK_Z), M_["rack"], seg=12, axis="X"),
         cyl("gearbox", 0.9, 1.2, (G_OUT.x - 0.6, 0, G_OUT.z), M_["sub"], seg=16, axis="X")]
# road (moves with -zs)
ROAD = box("road", (14, 46, 0.6), (4.0, -8, -0.3), M_["road"]); BUMP = bump_mesh("bump")
DASH = [box(f"dash{i}", (0.25, 1.6, 0.05), (9.6, 0, 0.0), M_["line"]) for i in range(8)]
# lower arm (pivot empty at A)
ARM = empty("armE", A)
armparts = [tube_between("arm_f", (A.x, -0.6, A.z), B0, 0.24, M_["arm"]),
            tube_between("arm_r", (A.x, 2.6, A.z), (A.x + 0.6 * (B0.x - A.x), -0.24, A.z), 0.24, M_["arm"])]
for o in armparts: parent(o, ARM)
# knuckle body (rigid) - parented to KN
KN = empty("KN")
kn = [sphere("balljoint", B0, 0.3, M_["ball"]),
      tube_between("kn_leg", B0, Vector((6.35, 0, 2.6)), 0.3, M_["knuckle"]),
      box("kn_hub", (0.55, 1.2, 1.5), (6.35, 0, 3.2), M_["knuckle"]),
      tube_between("kn_up", Vector((6.3, 0, 3.6)), SB0, 0.28, M_["knuckle"]),
      tube_between("kn_arm", Vector((6.3, 0.4, 3.6)), K0, 0.16, M_["knuckle"]),
      sphere("kn_ball", K0, 0.2, M_["ball"]),
      cyl("hubshaft", 0.45, 1.0, (6.9, 0, W0.z), M_["hub"], seg=16, axis="X")]
tube = half_tube("tube", RIN, ROUT, TUBE_LEN, M_["tube"])
c = SB0 + U0 * (TUBE_LEN / 2); tube.location = c; tube.rotation_mode = "QUATERNION"
tube.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(U0) @ Matrix.Rotation(math.pi / 2, 4, "Z").to_quaternion()
cap = cyl("tubecap", ROUT, 0.12, SB0 + U0 * TUBE_LEN, M_["tube"], seg=16); cap.rotation_mode = "QUATERNION"; cap.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(U0)
clamp = cyl("clamp", ROUT + 0.12, 0.8, SB0 + U0 * 0.4, M_["knuckle"], seg=16); clamp.rotation_mode = "QUATERNION"; clamp.rotation_quaternion = cap.rotation_quaternion
seatlo = cyl("seatlo", 0.88, 0.1, SB0 + U0 * SEAT_LO, M_["mount"], seg=20); seatlo.rotation_mode = "QUATERNION"; seatlo.rotation_quaternion = cap.rotation_quaternion
kn += [tube, cap, clamp, seatlo]
for o in kn: parent(o, KN)
SPIN = empty("spin", W0); parent(SPIN, KN)
wheel = [cyl("tyre", RW, TW, W0, M_["tyre"], seg=36, axis="X"), cyl("rim", 2.1, TW + 0.04, W0, M_["rim"], seg=30, axis="X")]
for i in range(5):
    a = 2 * math.pi * i / 5
    wheel.append(box(f"spk{i}", (0.2, 0.42, 1.9), (W0.x + TW / 2 + 0.04, 0.95 * math.sin(a), W0.z + 0.95 * math.cos(a)), M_["hub"], rot=(-a, 0, 0)))
wheel.append(cyl("cap", 0.5, 0.1, (W0.x + TW / 2 + 0.06, 0, W0.z), M_["hub"], seg=12, axis="X"))
for o in wheel: parent(o, SPIN)
# strut upper parts (placed each frame along the current axis)
SPRING = make_spring("spring"); SEATUP = cyl("seatup", 0.88, 0.12, (0, 0, 0), M_["mount"], seg=20)
BEAR = cyl("bearing", 0.62, 0.12, (0, 0, 0), M_["bearing"], seg=20)
RODO = cyl("rod", 0.09, 1.0, (0, 0, 0), M_["rod"], seg=10); PIS = cyl("piston", RIN - 0.01, 0.22, (0, 0, 0), M_["piston"], seg=16)
STOP = cyl("bumpstop", 0.2, 0.3, (0, 0, 0), M_["bush"], seg=10)
TIE = cyl("tierod", 0.12, 1.0, (0, 0, 0), M_["rack"], seg=10); TIEB = sphere("tieball", (0, 0, 0), 0.2, M_["ball"])
SHAFT = cyl("shaft", 0.17, 1.0, (0, 0, 0), M_["shaft"], seg=10)
BOOT_I = sphere("boot_i", G_OUT, 0.42, M_["boot"]); BOOT_O = sphere("boot_o", (0, 0, 0), 0.42, M_["boot"])
cam = make_camera(50)

def orient(o, p, u):
    o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(u)

STATE = {}
def pose(tau, delta):
    s = st(tau); travel = s["zu"] - s["zs"]
    M, th, Bp = knuckle_matrix(travel * 10, delta)
    KN.matrix_world = M
    ang = -(Q.V * max(tau, -0.06)) / (RW / 10.0) * (1 if MODE != "xray" else 1)
    SPIN.matrix_parent_inverse = Matrix.Identity(4)
    SPIN.location = W0; SPIN.rotation_euler = (ang, 0, 0)
    # (SPIN keeps its parent inverse = identity relative to KN at rest, KN rest = identity)
    ARM.rotation_euler = (0, TH0 - th, 0)
    R3 = M.to_3x3(); u = (R3 @ U0).normalized(); sb = M @ SB0
    up = T - u * SEAT_UP; lo = M @ (SB0 + U0 * SEAT_LO)
    orient(SPRING, lo + u * 0.06, u); SPRING.scale = (1, 1, (up - lo).length - 0.12)
    orient(SEATUP, up, u); orient(BEAR, T - u * 0.18, u)
    pz = T - u * ROD; orient(PIS, pz, u)
    place_between(RODO, T, pz)
    orient(STOP, T - u * 0.45, u)
    k = M @ K0; xr = k.x - math.sqrt(max(0.0, LTIE ** 2 - (k.y - RACK_Y) ** 2 - (k.z - RACK_Z) ** 2))
    rin = Vector((xr, RACK_Y, RACK_Z)); place_between(TIE, rin, k); TIEB.location = rin
    hin = M @ H_IN0; place_between(SHAFT, G_OUT, hin); BOOT_O.location = hin
    zr = -s["zs"] * 10
    ROAD.location = (4.0, -8, zr - 0.3)
    yc = -(Q.LB * 10) / 2 + Q.V * 10 * tau
    BUMP.location = (0, yc, zr) if -40 < yc < 12 else (0, 0, -60)
    off = (Q.V * 10 * max(tau, -0.06)) % 5.0
    for i, d in enumerate(DASH): d.location = (9.6, -30 + i * 5.0 + off, zr + 0.01)
    STATE.update(s=s, travel=travel, M=M, u=u, sb=sb, pz=pz, Bp=Bp, k=k, rin=rin, up=up, lo=lo)
    return STATE

# ---------------- cameras ----------------
def V(*a): return Vector(a)
C_CLOSE = (V(5.8, 0, 6.9), V(0, -17.5, 0.0))
C_LOW = (V(5.4, 0, 2.9), V(11, -22, 6.5))
C_MID = (V(5.9, 0, 5.8), V(0, -15.5, 2.0))
C_WIDE = (V(5.0, 0, 5.0), V(0, -35.0, 6.0))
C_34 = (V(4.8, 0, 4.8), V(15, -24, 9))
C_RW = (V(5.0, 0, 4.2), V(16, -28, 8))
C_PUSH = (V(5.9, 0, 6.2), V(6, -13, 3))
C_STEER = (V(5.4, 0, 3.6), V(5, -22, 15))
def K(t, c, lens=50): return (t, c[0] + c[1], c[0], lens)
KEYS_MAIN = [K(0.0, C_CLOSE), K(1.5, C_CLOSE), K(2.1, C_LOW), K(4.0, C_LOW), K(4.6, C_MID), K(8.0, C_MID), K(8.7, C_WIDE),
             K(10.5, C_WIDE), K(11.4, C_34), K(12.99, C_34), K(13.0, C_RW), K(13.25, C_RW), K(13.6, C_PUSH), K(14.6, C_PUSH),
             K(15.2, C_STEER), K(17.5, C_STEER)]
PUSH_T0 = 13.25
KEYS_XRAY = [K(0.0, (V(5.0, 0, 5.2), V(30, 0, 0))), K(99, (V(5.0, 0, 5.2), V(30, 0, 0)))]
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

def set_state(t):
    pose(tau_of(t), steer_of(t)); cam_state(t)

def P3(p): return proj(cam, Vector(p))
def data_for(t):
    tau = tau_of(t); S = pose(tau, steer_of(t)); cam_state(t); bpy.context.view_layer.update()
    u, sb, pz, M = S["u"], S["sb"], S["pz"], S["M"]
    # steering axis: T -> B', extended to the road
    ax = (S["Bp"] - T); g = T + ax * ((T.z - (-S["s"]["zs"] * 10)) / -ax.z) if ax.z < 0 else S["Bp"]
    d = dict(t=t, tau=tau, travel=S["travel"], vrel=S["s"]["vrel"], steer=steer_of(t), road=S["s"]["road"],
             T=P3(T), topmount=P3(T + V(-0.7, -0.4, 0.25)), bearing=P3(T - u * 0.18 + V(-0.6, -0.3, 0)),
             spring=P3((S["up"] + S["lo"]) / 2 + V(-0.7, -0.5, 0)), tube_lo=P3(sb + u * 0.1), tube_hi=P3(sb + u * (TUBE_LEN - 0.1)),
             tube_l=P3(pz - V(RIN, 0, 0)), tube_r=P3(pz + V(RIN, 0, 0)), pis=P3(pz + V(0, -0.25, 0)),
             hole0=P3(pz + V(-0.11, -0.25, 0)), hole1=P3(pz + V(0.11, -0.25, 0)), rod=P3(T - u * 1.2),
             tubemid=P3(sb + u * 1.4 + V(-0.28, -0.2, 0)), ball=P3(S["Bp"]), bush=P3(V(A.x, -0.6, A.z)),
             arm=P3(A + (S["Bp"] - A) * 0.45), tyre=P3(M @ (W0 + V(0, 0, -RW + 0.3))), wheel=P3(M @ W0),
             contact=P3(M @ (W0 + V(0, -0.8, -RW))), tie=P3((S["k"] + S["rin"]) / 2), axis_top=P3(T + ax * -0.12), axis_g=P3(g),
             knuckle=P3(M @ V(6.35, -0.6, 3.0)))
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.5, 5.0, 7.0, 9.0, 11.8, 13.1, 14.0, 15.8):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def sx(tt): pose(1.5 + tt * 0.0, 0.0); SPIN.rotation_euler = (-(Q.V * tt) / (RW / 10.0), 0, 0); cam_state(0.0)
            render_frame(f"{out}/f{f:04d}.png", sx, t, 1 / FPS, 3); continue
        r = rate(t); k = 1 if (t < T_REAL and r <= 1 / 40) or t >= T_STEER + 0.0 else 3
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, k)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
