"""PACAR PIXEL scene: how a car door latch works (2026-12-13, BODY, DOORS & COMFORT, mint/white palette).
Rotary latch seen along the striker bar (camera looks +Y; X right, Z up; units = cm).
  Body side (fixed, left): B-pillar plate + U-shaped STRIKER (bar along Y at x = XREST).
  Door side (moves along X, offset dx = XREST - xs): latch housing with throat, ROTOR (fork-bolt) on pivot C, PAWL on pivot PP
  (spring pushes its tooth onto the rotor rim), release TAB on the pawl, HANDLE ROD from above with a sliding COUPLER,
  lock ACTUATOR that slides the coupler off the tab (locked = handle moves but misses the tab), door seal bulb.
Kinematics: while the striker is in the rotor slot the rotor angle is exactly the direction C -> striker (slot is radial).
Rim = ratchet: two steps (secondary 'click 1' at local -133 deg, primary 'click 2' at -111 deg); the pawl tooth is found by
scanning from its inner stop outward until it no longer penetrates the rim -> it rides the ramps and drops behind each step.
story(t) (shared by compose/audio) gives xs (striker position in the latch frame), rotor angle, coupler, rod, events.
usage: python3 latch_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)

FPS = 24
SEGS = [(0.0, 1.5, 0.0), (1.5, 5.5, 1 / 160), (5.5, 7.5, 1 / 80), (7.5, 9.5, 1 / 40), (9.5, 11.5, 1 / 10),
        (11.5, 13.5, 1 / 4), (13.5, 16.5, 1.0)]
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 1.0 if t >= 16.5 else 0.0

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp1(a, b, k): return a + (b - a) * k

CX, CZ = 0.6, -1.0                       # rotor pivot (latch frame)
PPX, PPZ = 4.0, -2.6                     # pawl pivot
R_ST = 0.45                              # striker bar radius
TH_OPEN = math.degrees(math.atan2(-CZ, -1.58 - CX))      # 155.4: slot faces the throat
def th_of_x(x): return math.degrees(math.atan2(0 - CZ, x - CX))
def x_of_th(th): return CX + (0 - CZ) / math.tan(math.radians(th))
XREST = x_of_th(107.0)                   # primary rest (pawl tooth 4 deg past the primary step)
XOVER = x_of_th(104.0)                   # overtravel
XSEC = x_of_th(129.0)
X0 = -2.6                                # striker start (door open a little)
STEP_S, STEP_P = -133.0, -111.0

def rim(phi):
    """rotor rim radius at rotor-local angle phi (deg, -180..180). Slot at local 0 is cut separately."""
    phi = (phi + 180) % 360 - 180
    if -165 <= phi < STEP_S: return 2.2 + 0.25 * (phi + 165) / (STEP_S + 165)
    if phi < -165: return 2.2
    if STEP_S <= phi < STEP_P: return 1.95 + 0.50 * (phi - STEP_S) / (STEP_P - STEP_S)
    if STEP_P <= phi < -95: return 1.95
    if -95 <= phi < -80: return 1.95 + 0.25 * (phi + 95) / 15
    if -80 <= phi < -12: return 2.2
    if phi >= 150: return 2.45 - 0.25 * (phi - 150) / 30
    return 2.45

def story(t):
    """xs: striker x in latch frame; th: rotor angle; cpl: coupler 0 connected .. 1 locked; rod: 0 rest .. 1 pulled;
    pop: replay flag; state: OPEN / CLICK 1 / CLICK 2 / LOCKED; gap mm"""
    th = None; cpl = 0.0; rod = 0.0; rep = False
    if t < 1.5: xs = X0
    elif t < 5.5: xs = X0 + 0.625 * (t - 1.5)
    elif t < 6.9: u = (t - 5.5) / 1.4; xs = -0.10 + (XOVER + 0.10) * (1 - (1 - u) ** 2)
    elif t < 7.3: xs = lerp1(XOVER, XREST, sm((t - 6.9) / 0.4))
    elif t < 11.5:
        xs = XREST
        cpl = sm((t - 9.6) / 0.5) if t < 11.0 else 1.0
        rod = sm((t - 10.4) / 0.35) if t < 10.9 else 1 - sm((t - 10.9) / 0.4)
    elif t < 13.5:
        cpl = 1 - sm((t - 11.5) / 0.35)
        rod = sm((t - 11.95) / 0.35) if t < 12.9 else 1 - sm((t - 12.9) / 0.4)
        if t < 12.35: xs = XREST
        elif t < 12.8: th = lerp1(107.0, TH_OPEN, sm((t - 12.35) / 0.45)); xs = x_of_th(th)
        else: xs = lerp1(-1.58, X0, sm((t - 12.8) / 0.5))
    elif t < 16.5:
        rep = True
        if t < 14.32: u = (t - 13.5) / 0.82; xs = XREST + 0.12 - 32.3 * (1 - u) ** 1.25
        elif t < 14.55: xs = lerp1(XREST + 0.12, XREST, sm((t - 14.32) / 0.23))
        else: xs = XREST
    else: xs = XREST
    if th is None: th = th_of_x(xs) if xs >= -1.58 else TH_OPEN
    th = min(th, TH_OPEN)
    phi = -th
    if t >= 9.5 and t < 11.5 and cpl > 0.5: state = "LOCKED"
    elif phi >= STEP_P + 1e-6 and xs > -1.0: state = "CLICK 2"
    elif phi >= STEP_S and xs > -1.0: state = "CLICK 1"
    else: state = "OPEN"
    gap = max(0.0, (XREST - xs) * 10)
    return dict(xs=xs, th=th, cpl=cpl, rod=rod, replay=rep, state=state, gap=gap)

# event times (for audio / compose)
T_CLICK1 = 1.5 + (x_of_th(-STEP_S) - X0) / 0.625                      # ~5.13
def _t_click2():
    lo_, hi_ = 5.5, 6.9
    for _ in range(40):
        m = (lo_ + hi_) / 2
        if story(m)["th"] > -STEP_P: lo_ = m
        else: hi_ = m
    return hi_
T_CLICK2 = _t_click2()
T_REP_CLUNK = 14.32

if __name__ == "__main__":
    import bpy, bmesh
    from mathutils import Vector, Matrix
    from pixel_render import *
    MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
    sc = setup_scene(light="STUDIO")
    M = dict(house=mat("house", (0.20, 0.30, 0.30)), house2=mat("house2", (0.14, 0.22, 0.22)), throat=mat("throat", (0.08, 0.12, 0.13)),
             rotor=mat("rotor", (0.80, 0.84, 0.86)), pawl=mat("pawl", (0.45, 0.95, 0.75)), pin=mat("pin", (0.95, 0.95, 0.90)),
             striker=mat("striker", (0.96, 0.78, 0.30)), pillar=mat("pillar", (0.46, 0.52, 0.56)), door=mat("door", (0.60, 0.70, 0.72)),
             seal=mat("seal", (0.10, 0.10, 0.12)), rod=mat("rod", (0.85, 0.88, 0.90)), cpl=mat("cpl", (1.0, 0.45, 0.35)),
             act=mat("act", (0.28, 0.42, 0.46)), act2=mat("act2", (0.12, 0.70, 0.55)), spring=mat("spring", (0.55, 0.85, 0.95)))
    def parent(o, p): o.parent = p; return o
    door = bpy.data.objects.new("door", None); bpy.context.scene.collection.objects.link(door)

    # ---- body side (fixed): B-pillar + striker U-bolt (rear leg only = cutaway) ----
    box("pillar", (0.4, 3.2, 11.0), (-3.85, 0.4, -1.2), M["pillar"])
    cyl("st_bar", R_ST, 2.4, (XREST, 0.0, 0.0), M["striker"], seg=16, axis="Y")
    tube_between("st_leg", (XREST, 1.15, 0.0), (-3.65, 1.15, 0.0), R_ST, M["striker"])
    sphere("st_j", (XREST, 1.15, 0.0), R_ST, M["striker"])
    box("st_plate", (0.3, 3.0, 1.8), (-3.5, 0.6, 0.0), M["striker"])

    # ---- door side (moves): housing with throat ----
    for nm, (x0, x1, z0, z1) in dict(bp_up=(-3.4, 8.6, 0.55, 2.2), bp_lo=(-3.4, 8.6, -4.8, -0.55), bp_mid=(0.85, 8.6, -0.55, 0.55)).items():
        parent(box(nm, (x1 - x0, 0.3, z1 - z0), ((x0 + x1) / 2, 0.55, (z0 + z1) / 2), M["house"]), door)
    parent(box("throat_back", (4.3, 0.1, 1.1), (-1.3, 0.95, 0.0), M["throat"]), door)
    parent(box("bar_up", (1.5, 0.6, 0.35), (-2.65, 0.15, 0.73), M["house2"]), door)
    parent(box("bar_lo", (1.2, 0.6, 0.35), (-2.8, 0.15, -0.73), M["house2"]), door)
    for nm, (z0, z1) in dict(face_up=(0.55, 3.0), face_lo=(-6.0, -0.55)).items():
        parent(box(nm, (0.3, 2.6, z1 - z0), (-3.55, 0.3, (z0 + z1) / 2), M["door"]), door)
    parent(box("door_in", (12.4, 0.3, 0.5), (2.6, 0.3, -5.6), M["door"]), door)        # door inner frame (bottom)
    SEAL = parent(cyl("seal", 0.45, 2.4, (-4.1, 0.3, 2.3), M["seal"], seg=14, axis="Y"), door)
    for nm, loc in dict(pinC=(CX, -0.35, CZ), pinP=(PPX, -0.35, PPZ)).items():
        parent(cyl(nm, 0.28, 0.5, loc, M["pin"], seg=12, axis="Y"), door)

    # ---- rotor: extruded outline (ratchet rim + radial slot) on an empty at C ----
    def rotor_outline():
        pts = []
        a0 = math.degrees(math.asin(0.5 / 2.45))
        for i in range(0, 721):
            phi = a0 + (360 - 2 * a0) * i / 720
            r = rim(phi); pts.append((r * math.cos(math.radians(phi)), r * math.sin(math.radians(phi))))
        pts += [(0.62, -0.5)]
        for k in range(1, 8):                                       # round slot bottom
            a = -math.pi / 2 - math.pi * k / 8; pts.append((0.62 + 0.5 * math.cos(a) * 0.3, 0.5 * math.sin(a)))
        pts += [(0.62, 0.5)]
        return pts
    def extrude(name, pts2, y0, y1, m):
        bm = bmesh.new()
        f = [bm.verts.new((x, y0, z)) for x, z in pts2]; b = [bm.verts.new((x, y1, z)) for x, z in pts2]
        bm.faces.new(f); bm.faces.new(list(reversed(b)))
        n = len(pts2)
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((f[i], f[j], b[j], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return mesh_obj(name, bm, m)
    rot_e = parent(bpy.data.objects.new("rot_e", None), door); bpy.context.scene.collection.objects.link(rot_e); rot_e.location = (CX, 0, CZ)
    ro = parent(extrude("rotor", rotor_outline(), -0.25, 0.25, M["rotor"]), rot_e)
    # rotor spring hint: small coil block behind the rotor (fixed to housing)
    for k in range(4): parent(torus(f"rsp{k}", 0.55 - 0.1 * k, 0.05, (CX, 0.32, CZ), M["spring"], axis="Y", seg=(20, 6)), door)

    # ---- pawl: empty at PP; parts built with tip direction BREF ----
    BREF = math.degrees(math.atan2(-1.12 - PPZ, 2.55 - PPX))    # 134.5 deg: tooth tip at r = 1.95
    LT = math.hypot(2.55 - PPX, -1.12 - PPZ)
    paw_e = parent(bpy.data.objects.new("paw_e", None), door); bpy.context.scene.collection.objects.link(paw_e); paw_e.location = (PPX, 0, PPZ)
    def local_pts(ang_deg, L):
        a = math.radians(ang_deg); return (L * math.cos(a), L * math.sin(a))
    tip = local_pts(BREF, LT); ux, uz = tip[0] / LT, tip[1] / LT; nx, nz = -uz, ux
    arm = [(nx * 0.32, nz * 0.32), (ux * (LT - 0.55) + nx * 0.30, uz * (LT - 0.55) + nz * 0.30), (tip[0] + nx * 0.07, tip[1] + nz * 0.07),
           (tip[0] - nx * 0.07, tip[1] - nz * 0.07), (ux * (LT - 0.55) - nx * 0.30, uz * (LT - 0.55) - nz * 0.30), (-nx * 0.32, -nz * 0.32)]
    TAB_END = (1.55, 0.12)
    tab = [(0.0, 0.25), (TAB_END[0], TAB_END[1] + 0.17), (TAB_END[0], TAB_END[1] - 0.17), (0.0, -0.25)]
    parent(extrude("pawl_arm", arm, -0.25, 0.25, M["pawl"]), paw_e)
    parent(extrude("pawl_tab", tab, -0.2, 0.2, M["pawl"]), paw_e)
    parent(cyl("pawl_hub", 0.5, 0.5, (0, 0, 0), M["pawl"], seg=16, axis="Y"), paw_e)
    for k in range(3): parent(torus(f"psp{k}", 0.62 - 0.1 * k, 0.05, (PPX, 0.32, PPZ), M["spring"], axis="Y", seg=(20, 6)), door)

    def tip_world(beta):
        a = math.radians(beta); return (PPX + LT * math.cos(a), PPZ + LT * math.sin(a))
    def tab_world(beta):
        a = math.radians(beta - BREF); x, z = TAB_END
        return (PPX + x * math.cos(a) - z * math.sin(a), PPZ + x * math.sin(a) + z * math.cos(a))
    def pawl_spring(th):
        b = BREF
        while b > BREF - 40:
            x, z = tip_world(b); r = math.hypot(x - CX, z - CZ); ang = math.degrees(math.atan2(z - CZ, x - CX))
            if r >= rim(ang - th) - 0.005: return b
            b -= 0.1
        return b

    # ---- handle rod + coupler + lock actuator ----
    RODX = 5.25; ROD_TOP = 6.5; ROD_DROP = 1.0
    rod_e = parent(bpy.data.objects.new("rod_e", None), door); bpy.context.scene.collection.objects.link(rod_e)
    parent(cyl("rod", 0.16, ROD_TOP + 1.7, (RODX, -0.1, (ROD_TOP - 1.7) / 2), M["rod"], seg=10), rod_e)
    parent(box("guide", (2.6, 0.5, 0.18), (RODX + 1.0, -0.1, -1.44), M["rod"]), rod_e)
    cpl_e = parent(bpy.data.objects.new("cpl_e", None), rod_e); bpy.context.scene.collection.objects.link(cpl_e)
    parent(box("cpl", (0.62, 0.55, 0.62), (0, -0.1, -1.84), M["cpl"]), cpl_e)
    CPL_X0, CPL_X1 = RODX, 6.75
    act_e = parent(bpy.data.objects.new("act_e", None), door); bpy.context.scene.collection.objects.link(act_e)
    parent(box("act", (1.5, 1.0, 2.2), (8.0, 0.0, -2.6), M["act"]), door)
    parent(cyl("act_gear", 0.5, 0.3, (8.0, -0.55, -2.0), M["act2"], seg=10, axis="Y"), door)
    pr = parent(tube_between("pushrod", (0, -0.1, 0), (1, -0.1, 0), 0.1, M["rod"]), door)
    fork = parent(box("fork", (0.15, 0.5, 2.0), (0, -0.1, -2.3), M["rod"]), door)
    GEAR = bpy.data.objects["act_gear"]
    cam = make_camera(50)

    def pose(t):
        s = story(t); dx = XREST - s["xs"]
        door.location = (dx, 0, 0)
        rot_e.rotation_euler = (0, -math.radians(s["th"]), 0)        # Blender Y-rot: positive = X toward -Z; our angle is in XZ
        # rod / coupler
        rz = -ROD_DROP * s["rod"]; rod_e.location = (0, 0, rz)
        cx = lerp1(CPL_X0, CPL_X1, s["cpl"]); cpl_e.location = (cx, 0, 0)
        cpl_bot = -2.15 + rz
        # pawl: spring vs coupler pushing the tab end down
        b = pawl_spring(s["th"])
        tx, tz = tab_world(b)
        if cx - 0.31 < tx:
            # coupler over the tab: tab top (end) must stay below the coupler bottom
            bb = b
            while bb > BREF - 45 and tab_world(bb)[1] + 0.17 > cpl_bot: bb -= 0.1
            b = min(b, bb)
        paw_e.rotation_euler = (0, -math.radians(b - BREF), 0)
        GEAR.rotation_euler = (0, s["cpl"] * 12.0, 0)
        place_between(pr, (8.0 - 0.75, -0.1, -1.84), (cx + 0.45, -0.1, -1.84)); pr.scale = (1, 1, pr.scale.z)
        fork.location = (cx + 0.45, -0.1, -2.3)
        # seal compression (seal on the door, pillar face at x=-3.65): squash in x when closer than its radius
        sx = (-4.1 + dx) - (-3.65); sq = max(0.35, min(1.0, (-sx + 0.45 - 0.45) / 0.9 + 1.0)) if False else None
        gapx = (-4.1 + dx - 0.45) - (-3.65)                             # >0: free
        SEAL.scale = (1.0, 1.0, 1.0) if gapx >= 0 else (max(0.45, 1 + gapx / 0.9), 1.0, 1.0)
        SEAL.location = (-4.1 + (0 if gapx >= 0 else -gapx / 2), 0.3, 2.3)
        s["beta"] = b; s["dx"] = dx; s["cx"] = cx; s["rz"] = rz
        return s

    C_L = Vector((1.6, 0.0, -1.2))
    def K(t, off, tgt, lens=50, follow=1): return (t, Vector(off), Vector(tgt), lens, follow)
    KEYS_MAIN = [
        K(0.0, (2.0, -32.0, 4.0), (1.4, 0, 0.6)), K(1.5, (2.0, -32.0, 4.0), (1.4, 0, 0.6)),
        K(3.3, (1.0, -24.0, 2.0), (-0.6, 0, -0.9)),                         # close: striker meets rotor
        K(5.0, (1.0, -23.0, 2.0), (1.6, 0, -1.4)),
        K(5.5, (1.0, -23.0, 2.0), (1.6, 0, -1.4)),
        K(6.6, (12.0, -24.0, 8.0), (1.3, 0, -1.2)),                         # 3/4 tilt for click 2
        K(7.5, (12.0, -24.0, 8.0), (1.3, 0, -1.2)),
        K(8.3, (3.0, -40.0, 4.0), (1.0, 0, -2.6)),                          # pull out: seal + pillar + latch
        K(9.5, (3.0, -40.0, 4.0), (1.0, 0, -2.6)),
        K(10.2, (6.0, -40.0, 6.0), (3.0, 0, -2.4)),                         # lock linkage view
        K(11.5, (6.0, -40.0, 6.0), (3.0, 0, -2.4)),
        K(12.2, (-4.0, -40.0, 7.0), (2.6, 0, -2.0)),
        K(13.5, (-4.0, -40.0, 7.0), (2.6, 0, -2.0)),
        K(13.51, (10.0, -64.0, 12.0), (2.0, 0, -2.0), 50, 0),               # REAL SPEED: world-fixed wide, door slams in
        K(14.3, (10.0, -64.0, 12.0), (2.0, 0, -2.0), 50, 0),
        K(14.6, (2.0, -22.0, 2.5), (1.5, 0, -1.4), 50, 0),                  # fast push-in at the clunk
        K(16.5, (2.6, -24.0, 2.8), (1.5, 0, -1.4), 50, 0),
    ]
    KEYS_XRAY = [K(0.0, (0, -30, 0), (2.0, 0, -1.0)), K(99, (0, -30, 0), (2.0, 0, -1.0))]
    KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
    def cam_state(t, dx):
        for (t0, p0, g0, l0, f0), (t1, p1, g1, l1, f1) in zip(KEYS, KEYS[1:]):
            if t0 <= t <= t1:
                k = sm((t - t0) / (t1 - t0) if t1 > t0 else 1)
                if abs(t0 - 14.3) < 1e-6: k = ((t - t0) / (t1 - t0)) ** 0.6
                fol = f1 if t1 - t0 < 0.05 else f0
                tgt = g0.lerp(g1, k) + Vector((dx * fol, 0, 0))
                aim(cam, tgt + p0.lerp(p1, k), tgt, l0 + (l1 - l0) * k); return
        t0, p0, g0, l0, f0 = KEYS[-1]; tgt = g0 + Vector((dx * f0, 0, 0)); aim(cam, tgt + p0, tgt, l0)

    if MODE == "xray":
        for nm in ("pillar", "st_plate", "st_leg", "st_j", "door_in", "face_up", "face_lo", "seal", "rod", "guide", "cpl", "act", "act_gear", "pushrod", "fork"):
            o = bpy.data.objects.get(nm)
            if o: o.hide_render = True
        for o in bpy.data.objects:
            if o.name.startswith(("rsp", "psp")): o.hide_render = True

    def set_state(t):
        s = pose(t); cam_state(t, s["dx"])
    def P3(v, dx=0.0): return proj(cam, Vector(v) + Vector((dx, 0, 0)))
    def data_for(t):
        s = pose(t); cam_state(t, s["dx"]); dx = s["dx"]
        d = dict(t=t, **{k: s[k] for k in ("xs", "th", "cpl", "rod", "gap", "beta", "dx")}, state=s["state"])
        tx, tz = tip_world(s["beta"]); ax, az = tab_world(s["beta"])
        a = math.radians(s["th"])
        d.update(striker=P3((XREST, -0.5, 0.0)), rotor=P3((CX - 1.2, -0.3, CZ - 1.3), dx), tooth=P3((tx, -0.3, tz), dx),
                 pawl=P3((PPX + 0.2, -0.3, PPZ - 0.1), dx), pivot=P3((CX, -0.6, CZ), dx), tab=P3((ax, -0.3, az), dx),
                 cpl=P3((s["cx"], -0.4, -1.84 + s["rz"]), dx), rod=P3((RODX, -0.2, 1.6 + s["rz"]), dx), act=P3((8.0, -0.6, -2.6), dx),
                 seal=P3((-4.1, -0.9, 2.3), dx), pillar=P3((-3.85, -1.2, -4.0)), horn=P3((CX + 2.2 * math.cos(a + 0.75), -0.3, CZ + 2.2 * math.sin(a + 0.75)), dx),
                 door=P3((2.0, -0.3, -5.6), dx), sealforce=P3((-3.4, -0.3, 2.3), dx), sealforce2=P3((-1.4, -0.3, 2.3), dx),
                 cpath=[P3((CX + 1.6 * math.cos(math.radians(g)), -0.4, CZ + 1.6 * math.sin(math.radians(g))), dx) for g in range(100, 200, 10)])
        return d

    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 3.0, 4.0, 5.2, 6.0, 7.2, 8.8, 10.0, 10.8, 12.2, 12.6, 13.0, 13.9, 14.32, 14.5, 16.2):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            pose(7.5); cam_state(0.0, 0.0); render_frame(f"{out}/f{f:04d}.png", lambda tt: None, t, 1 / FPS, 1); continue
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, 1)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
