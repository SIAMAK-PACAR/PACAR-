"""PACAR PIXEL scene: anti-roll bar (2026-12-30, SUSPENSION, ice palette). Story/geometry in arb_story.py.
Whole front axle from the front (camera at -Y), body-fixed frame (the road moves/tilts). Each corner = wishbone_scene's exact
double-wishbone four-bar (left) and its mirror about the car centreline XC (right, parent empty with scale x = -1).
Anti-roll bar: centre tube in 2 fixed rubber bushings on the subframe, arms + drop links per side (end angle solved exactly).
Vertical motion x2.5 (EX, said on screen). Bar colour follows the twist (glow), no bar from T_NOBAR+0.15 to T_CAR.
usage: python3 arb_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out> [t,t,...]
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np
import arb_story as AS
import wishbone_scene as WS
from pixel_render import *
from mathutils import Vector, Matrix
import bmesh

MODE = sys.argv[1] if len(sys.argv) > 1 else "stills"
sc = setup_scene(light="STUDIO")
M_ = dict(tyre=mat("tyre", (0.10, 0.11, 0.13)), rim=mat("rim", (0.78, 0.82, 0.88)), hub=mat("hub", (0.36, 0.40, 0.46)),
          tube=mat("tube", (0.30, 0.42, 0.55)), rod=mat("rod", (0.92, 0.94, 0.96)),
          spring=mat("spring", (0.55, 0.62, 0.72)), body=mat("body", (0.34, 0.42, 0.56)), body2=mat("body2", (0.20, 0.25, 0.34)),
          road=mat("road", (0.20, 0.22, 0.28)), line=mat("line", (0.95, 0.95, 0.85)), bump=mat("bump", (0.62, 0.52, 0.26)),
          mount=mat("mount", (0.12, 0.13, 0.16)), knuckle=mat("knuckle", (0.62, 0.66, 0.72)),
          arm=mat("arm", (0.46, 0.50, 0.58)), bush=mat("bush", (0.10, 0.10, 0.12)), ball=mat("ball", (1.0, 0.92, 0.45)),
          sub=mat("sub", (0.18, 0.20, 0.26)), disc=mat("disc", (0.55, 0.57, 0.60)), cal=mat("cal", (0.85, 0.20, 0.22)),
          bar=mat("bar", (0.25, 0.75, 1.0)), link=mat("link", (1.0, 0.62, 0.20)), clamp=mat("clamp", (0.62, 0.66, 0.72)))
BAR_C0, BAR_C1 = np.array([0.25, 0.75, 1.0]), np.array([1.0, 0.35, 0.85])
def V(*a): return Vector(a)
def V3(p2, y=0.0): return Vector((float(p2[0]), y, float(p2[1])))
def VN(a): return Vector((float(a[0]), float(a[1]), float(a[2])))
A, B0, E, C0, W0 = V3(WS.A2), V3(WS.B2), V3(WS.E2), V3(WS.C2), V3(WS.W2)
RW, TW = WS.RW, WS.TW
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
def bump_mesh(name, x0, x1):
    bm = bmesh.new(); n = 28; prof = []; L = AS.Q.LB * 10
    for i in range(n + 1):
        u = -L / 2 + L * i / n; prof.append((u, math.cos(math.pi * u / L) ** 2))     # unit height, scaled per frame
    f0 = [bm.verts.new((x0, u, h)) for u, h in prof]; f1 = [bm.verts.new((x1, u, h)) for u, h in prof]
    for i in range(n): bm.faces.new((f0[i], f0[i + 1], f1[i + 1], f1[i]))
    bm.faces.new(f0[::-1]); bm.faces.new(f1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, M_["bump"])
def orient(o, p, u):
    o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(u)

# ---------------- fixed body (one, symmetric) ----------------
XC = AS.XC
def mx(x): return 2 * XC - x
BODY = [box("sub_f", (2 * (WS.A2[0] - XC) + 0.4, 0.7, 0.6), (XC, -1.4, A.z), M_["sub"]),
        box("sub_r", (2 * (WS.A2[0] - XC) + 0.4, 0.7, 0.6), (XC, 1.4, A.z), M_["sub"]),
        box("xmember", (2 * (E.x - 1.0 - XC), 1.0, 0.5), (XC, 2.2, 6.0), M_["body2"])]
for sgn in (1, -1):
    x = lambda v: v if sgn == 1 else mx(v)
    BODY += [cyl(f"lbf{sgn}", 0.38, 0.7, (x(A.x), -1.4, A.z), M_["bush"], seg=14, axis="Y"),
             cyl(f"lbr{sgn}", 0.38, 0.7, (x(A.x), 1.4, A.z), M_["bush"], seg=14, axis="Y"),
             box(f"ubk{sgn}", (0.5, 3.6, 1.4), (x(E.x - 0.55), 0, E.z + 0.2), M_["body"]),
             cyl(f"ubf{sgn}", 0.3, 0.5, (x(E.x), -1.5, E.z), M_["bush"], seg=14, axis="Y"),
             cyl(f"ubr{sgn}", 0.3, 0.5, (x(E.x), 1.5, E.z), M_["bush"], seg=14, axis="Y"),
             box(f"rail{sgn}", (0.4, 4.0, 3.0), (x(E.x - 1.0), 0, 6.6), M_["body2"]),
             box(f"tower{sgn}", (2.2, 2.2, 0.3), (x(WS.TOWER[0]), 0, WS.TOWER[1] + 0.25), M_["body"]),
             cyl(f"topm{sgn}", 0.55, 0.35, (x(WS.TOWER[0]), 0, WS.TOWER[1]), M_["mount"], seg=18)]
# anti-roll bar bushings (fixed): rubber block + metal clamp + bracket to the subframe
XBUSH = [XC + 2.3, XC - 2.3]
BUSHES = []
for xb in XBUSH:
    BUSHES += [cyl(f"arbb{xb}", 0.36, 0.55, (xb, AS.YB, AS.ZB), M_["bush"], seg=16, axis="X"),
               box(f"arbc{xb}", (0.7, 0.9, 0.25), (xb, AS.YB, AS.ZB + 0.42), M_["clamp"]),
               box(f"arbk{xb}", (0.5, 2.1, 0.25), (xb, (AS.YB - 1.4) / 2 - 0.1, AS.ZB + 0.42), M_["clamp"]),
               box(f"arbp{xb}", (0.5, 0.3, 1.1), (xb, -1.6, (AS.ZB + A.z) / 2 + 0.2), M_["clamp"])]
BODY += BUSHES
ROAD = box("road", (24, 46, 0.6), (XC, -8, -0.3), M_["road"])
DASH = [box(f"dash{i}", (0.25, 1.6, 0.05), (XC, 0, 0.0), M_["line"]) for i in range(8)]
HUMP1 = bump_mesh("hump1", -12, 12); HUMP2 = bump_mesh("hump2", 5.4, 9.6)

# ---------------- bar centre tube (one object, colour by twist) ----------------
XBL, XBR = AS.X_BEND, mx(AS.X_BEND)
BAR_C = cyl("bar_c", 0.13, XBL - XBR, ((XBL + XBR) / 2, AS.YB, AS.ZB), M_["bar"], seg=14, axis="X")

# ---------------- one corner (built in left coords; ROOT mirrored for the right side) ----------------
def corner(tag):
    ROOT = empty(f"root{tag}")
    def P(o, p=None): return parent(o, p or ROOT)
    LARM = P(empty(f"larm{tag}", A))
    for o in [tube_between(f"la_f{tag}", (A.x, -1.4, A.z), B0, 0.2, M_["arm"]), tube_between(f"la_r{tag}", (A.x, 1.4, A.z), B0, 0.2, M_["arm"])]:
        parent(o, LARM)
    D0 = A + (B0 - A) * WS.D_FR
    LMNT = box(f"la_mount{tag}", (0.5, 0.9, 0.35), D0 + V(0, 0, 0.1), M_["arm"]); parent(LMNT, LARM)
    LPB = box(f"lp_tab{tag}", (0.3, 0.3, 0.3), VN(AS.LP0) - V(0, 0, 0.12), M_["arm"]); parent(LPB, LARM)
    UARM = P(empty(f"uarm{tag}", E))
    for o in [tube_between(f"ua_f{tag}", (E.x, -1.5, E.z), C0, 0.21, M_["arm"]), tube_between(f"ua_r{tag}", (E.x, 1.5, E.z), C0, 0.21, M_["arm"])]:
        parent(o, UARM)
    KN = P(empty(f"KN{tag}"))
    kn = [sphere(f"lbj{tag}", B0, 0.3, M_["ball"]), sphere(f"ubj{tag}", C0, 0.27, M_["ball"]),
          tube_between(f"kn_lo{tag}", B0, V(6.4, 0, 2.6), 0.28, M_["knuckle"]),
          box(f"kn_hub{tag}", (0.55, 1.2, 1.5), (6.4, 0, 3.2), M_["knuckle"]),
          tube_between(f"kn_up{tag}", V(6.4, 0, 3.8), C0, 0.24, M_["knuckle"]),
          cyl(f"hubshaft{tag}", 0.45, 1.0, (6.9, 0, W0.z), M_["hub"], seg=16, axis="X"),
          cyl(f"disc{tag}", 2.2, 0.22, (6.95, 0, W0.z), M_["disc"], seg=28, axis="X"),
          box(f"cal{tag}", (0.6, 1.2, 0.9), (6.95, 1.2, W0.z + 1.6), M_["cal"], rot=(math.radians(-35), 0, 0))]
    for o in kn: parent(o, KN)
    SPIN = empty(f"spin{tag}", W0); parent(SPIN, KN)
    wheel = [cyl(f"tyre{tag}", RW, TW, W0, M_["tyre"], seg=36, axis="X"), cyl(f"rim{tag}", 2.1, TW + 0.04, W0, M_["rim"], seg=30, axis="X")]
    for i in range(5):
        a = 2 * math.pi * i / 5
        wheel.append(box(f"spk{tag}{i}", (0.2, 0.42, 1.9), (W0.x + TW / 2 + 0.04, 0.95 * math.sin(a), W0.z + 0.95 * math.cos(a)), M_["hub"], rot=(-a, 0, 0)))
    wheel.append(cyl(f"cap{tag}", 0.5, 0.1, (W0.x + TW / 2 + 0.06, 0, W0.z), M_["hub"], seg=12, axis="X"))
    for o in wheel: parent(o, SPIN)
    co = dict(SPRING=P(make_spring(f"spring{tag}")), SEATLO=P(cyl(f"seatlo{tag}", 0.75, 0.1, (0, 0, 0), M_["mount"], seg=18)),
              SEATUP=P(cyl(f"seatup{tag}", 0.75, 0.12, (0, 0, 0), M_["mount"], seg=18)),
              DTUBE=P(cyl(f"dtube{tag}", 0.28, 1.0, (0, 0, 0), M_["tube"], seg=14)), DROD=P(cyl(f"drod{tag}", 0.09, 1.0, (0, 0, 0), M_["rod"], seg=10)))
    # anti-roll bar arm (rotates about the bar axis) + drop link
    BARE = P(empty(f"bare{tag}", (AS.X_BEND, AS.YB, AS.ZB)))
    end0 = VN(AS.END0); bend = V(AS.X_BEND, AS.YB, AS.ZB)
    barm = [tube_between(f"barm{tag}", bend, end0, 0.13, M_["bar"]), sphere(f"bbend{tag}", bend, 0.13, M_["bar"]),
            cyl(f"beye{tag}", 0.2, 0.3, end0, M_["bar"], seg=12, axis="X")]
    for o in barm: parent(o, BARE)
    LINK = P(cyl(f"link{tag}", 0.08, 1.0, (0, 0, 0), M_["link"], seg=10))
    LBA = P(sphere(f"lba{tag}", (0, 0, 0), 0.17, M_["ball"])); LBB = P(sphere(f"lbb{tag}", (0, 0, 0), 0.17, M_["ball"]))
    return dict(ROOT=ROOT, LARM=LARM, UARM=UARM, KN=KN, SPIN=SPIN, LMNT=LMNT, BARE=BARE, LINK=LINK, LBA=LBA, LBB=LBB,
                BAR=barm + [LINK, LBA, LBB], **co)
CL = corner("L"); CR = corner("R")
CR["ROOT"].location = (2 * XC, 0, 0); CR["ROOT"].scale = (-1, 1, 1)
BAR_OBJS = [BAR_C] + CL["BAR"] + CR["BAR"]
cam = make_camera(30)
TUBE_L = 3.0

def pose_corner(C, s_disp, phi_vis, dist):
    th = WS.solve_travel(s_disp); Bp, Cp, ang, Wp = WS.kin(th)
    uh = math.atan2(Cp[1] - WS.E2[1], Cp[0] - WS.E2[0])
    C["LARM"].rotation_euler = (0, WS.TH0 - th, 0); C["UARM"].rotation_euler = (0, WS.UH0 - uh, 0)
    M = Matrix.Translation(V3(Bp)) @ Matrix.Rotation(-ang, 4, "Y") @ Matrix.Translation(-B0)
    C["KN"].matrix_basis = M
    C["SPIN"].matrix_parent_inverse = Matrix.Identity(4); C["SPIN"].location = W0; C["SPIN"].rotation_euler = (-dist / RW, 0, 0)
    # coilover in local coords
    d2 = np.array(WS.A2) + 0  # lower-arm mount point rotated with the arm
    dth = th - WS.TH0; c, s = math.cos(dth), math.sin(dth)
    D0 = A + (B0 - A) * WS.D_FR + V(0, 0, 0.1); px, pz = D0.x - A.x, D0.z - A.z
    d = V(A.x + c * px - s * pz, 0, A.z + s * px + c * pz + 0.2); top = V3(WS.TOWER)
    u = (top - d).normalized(); L = (top - d).length
    orient(C["SEATLO"], d + u * 0.9, u); orient(C["SEATUP"], top - u * 0.4, u)
    orient(C["SPRING"], d + u * 0.95, u); C["SPRING"].scale = (1, 1, L - 1.4)
    place_between(C["DTUBE"], d, d + u * TUBE_L); place_between(C["DROD"], d + u * TUBE_L, top)
    phi = AS.solve_phi(th)
    C["BARE"].rotation_euler = (phi, 0, 0)
    lp = VN(AS.link_low(th)); be = VN(AS.bar_end(phi))
    place_between(C["LINK"], lp, be); C["LBA"].location = lp; C["LBB"].location = be
    return dict(th=th, phi=phi, M=M, lp=lp, be=be, Bp=Bp)

def set_road(S):
    xl, xr = W0.x, mx(W0.x); zl, zr = S["baseL"], S["baseR"]
    tilt = math.atan2(zl - zr, xl - xr)          # road plane through both base heights
    def zat(x): return zr + (x - xr) * (zl - zr) / (xl - xr)
    ROAD.rotation_euler = (0, -tilt, 0); ROAD.location = (XC, -8, zat(XC) - 0.3 / math.cos(tilt))
    off = (S["dist"]) % 5.0
    for i, o in enumerate(DASH): o.rotation_euler = (0, -tilt, 0); o.location = (XC + 0.0, -30 + i * 5.0 + off, zat(XC) + 0.01)
    for H_, y, h in ((HUMP1, S["y1"], S["h1"]), (HUMP2, S["y2"], S["h2"])):
        live = -30 < y < 12 and h > 1e-4
        if not live: H_.location = (0, 0, -80); continue
        H_.scale = (1, 1, AS.Q.HB * 10 * AS.EX); H_.rotation_euler = (0, -tilt, 0)
        H_.location = (0, y, zat(0))
    return zat

STATE = {}
def pose(t):
    S = AS.story(t)
    PL = pose_corner(CL, S["dL"], 0, S["dist"]); PR = pose_corner(CR, S["dR"], 0, S["dist"])
    zat = set_road(S)
    on = S["bar"]
    for o in BAR_OBJS: o.hide_render = not on or MODE == "xray_nobar"
    k = min(1.0, abs(S["twist"]) / 9.0)
    col = BAR_C0 + (BAR_C1 - BAR_C0) * k
    M_["bar"].diffuse_color = (*col, 1.0)
    STATE.update(S=S, PL=PL, PR=PR, zat=zat)
    return STATE

# ---------------- cameras ----------------
TG = V(XC, -1.0, 5.2)
C_WIDE = (TG, V(10, -45, 15))
C_HALF = (V(3.8, -1.5, 4.0), V(-7, -24, 9))
C_BUSH = (V(XC + 1.2, AS.YB, AS.ZB + 1.2), V(5, -14, 7))
C_ONE = (V(2.6, -1.2, 4.6), V(-12, -31, 11))
C_34 = (TG, V(-17, -42, 13))
C_PUSH = (V(4.6, -1.6, 3.6), V(-6, -18, 6))
def K(t, c, lens=30): return (t, c[0] + c[1], c[0], lens)
KEYS_MAIN = [K(0.0, C_WIDE), K(2.7, C_WIDE), K(3.6, C_HALF), K(4.6, C_HALF), K(5.4, C_BUSH), K(7.8, C_BUSH),
             K(8.5, C_ONE), K(10.5, C_ONE), K(11.2, C_34), K(13.0, C_34), K(13.6, C_34), K(14.1, C_PUSH), K(14.7, C_PUSH),
             K(15.2, C_WIDE), K(17.0, C_WIDE)]
PUSH_T0 = 13.6
from motion import glide, wind_up
KEYS = KEYS_MAIN
def cam_state(t):
    if MODE.startswith("xray"):
        aim(cam, TG + V(0, -40, 6), TG, 30); return
    for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0) if t1 > t0 else 1
            k = wind_up(k) if abs(t0 - PUSH_T0) < 1e-6 else glide(k)
            aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
    t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)
if MODE.startswith("xray"):
    for o in BODY + [ROAD, HUMP1, HUMP2] + DASH: o.hide_render = True
def set_state(t): pose(t); cam_state(t)
def W_(C, p): return C["ROOT"].matrix_world @ Vector(p)
def P3(p): return proj(cam, Vector(p))
def data_for(t):
    St = pose(t); cam_state(t); bpy.context.view_layer.update(); S = St["S"]
    out = dict(t=t, tau=S["tau"], sL=S["sL"], sR=S["sR"], twist=S["twist"], roll=math.degrees(S["roll"]), vrel=S["vrel"], bar=S["bar"])
    xs = np.linspace(XBR + 0.2, XBL - 0.2, 24)
    out["bar_pts"] = [P3(V(float(x), AS.YB, AS.ZB)) for x in xs]
    for tag, C, Pc in (("L", CL, St["PL"]), ("R", CR, St["PR"])):
        out[f"end{tag}"] = P3(W_(C, Pc["be"])); out[f"lp{tag}"] = P3(W_(C, Pc["lp"]))
        out[f"link{tag}"] = P3(W_(C, (Pc["lp"] + Pc["be"]) / 2))
        out[f"wheel{tag}"] = P3(W_(C, Pc["M"] @ W0))
        out[f"contact{tag}"] = P3(W_(C, Pc["M"] @ (W0 + V(0, -1.2, -RW))))
        out[f"spring{tag}"] = P3(W_(C, V(5.0, -0.7, 6.4)))
        out[f"larm{tag}"] = P3(W_(C, V3(np.array(WS.A2) + (Pc["Bp"] - np.array(WS.A2)) * 0.3, -1.0)))
        out[f"barm{tag}"] = P3(W_(C, (VN(AS.bar_end(Pc["phi"])) + V(AS.X_BEND, AS.YB, AS.ZB)) / 2))
    out["bushL"] = P3(V(XBUSH[0], AS.YB, AS.ZB + 0.5)); out["bushR"] = P3(V(XBUSH[1], AS.YB, AS.ZB + 0.5))
    out["barmid"] = P3(V(XC, AS.YB, AS.ZB))
    out["bodyL"] = P3(V(E.x - 1.0, -2.0, 8.0)); out["bodyR"] = P3(V(mx(E.x - 1.0), -2.0, 8.0))
    return out

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[2]; os.makedirs(out, exist_ok=True)
        ts = [float(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0.0, 3.0, 5.0, 6.8, 9.5, 12.5, 14.2, 16.0]
        for t in ts:
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / AS.FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / AS.FPS
        if MODE.startswith("xray"):
            def sx(tt): pose(14.5); cam_state(0)
            render_frame(f"{out}/f{f:04d}.png", sx, t, 1 / AS.FPS, 1); continue
        r = AS.rate(t); k = 3 if (t >= AS.T_REAL or r >= 1 / 10) else 1
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / AS.FPS, k)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_main_{f0:04d}.json", "w"))
