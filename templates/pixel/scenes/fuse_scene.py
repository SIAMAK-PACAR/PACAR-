"""PACAR PIXEL scene: what a car fuse does (2026-12-12, ELECTRICAL & LIGHTS, neon cyan/magenta palette).
Circuit (world: X right, Z up, camera looks +Y):
  battery (+) -> red feed wire -> 10 A blade fuse (two blades + bridge with a thin NECK) -> wire -> headlight bulb -> body (ground)
  -> ground strap -> battery (-).
Fault: the wire after the fuse is chafed and touches the body panel (short to ground). Current jumps 5 A -> 60 A (600 % of rating),
the lamp goes dark (current bypasses it), the neck heats and melts (Littelfuse ATO: 600 % opens within 100 ms; here 75 ms),
a brief arc, then the gap carries 0 A. The wire stays cool: the fuse protects the WIRE.
Slow-mo ramp: real ms = integral of rate. Real-speed replay at 13.5 s (short at 14.3, pop 75 ms later).
story(t) is shared by compose/audio.
usage: python3 fuse_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)

FPS = 24
SEGS = [(0.0, 1.5, 0.0), (1.5, 5.5, 1 / 160), (5.5, 7.5, 1 / 80), (7.5, 9.5, 1 / 40), (9.5, 11.5, 1 / 10),
        (11.5, 13.5, 1 / 4), (13.5, 16.5, 1.0)]
VIS = {0.0: 0.0, 1 / 160: 0.05, 1 / 80: 0.08, 1 / 40: 0.12, 1 / 10: 0.25, 1 / 4: 0.4, 1.0: 1.0}   # particle speed per segment
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 1.0 if t >= 16.5 else 0.0

def real_ms(t):
    ms = 0.0
    for a, b, w in SEGS[:-1]:
        if t > a: ms += (min(t, b) - a) * w * 1000
    return ms

def vis_phase(t):
    ph = 0.0
    for a, b, w in SEGS:
        if t > a: ph += (min(t, b) - a) * VIS[w]
    if t > 16.5: ph += (t - 16.5) * 1.0
    return ph

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

SHORT_MS, MELT_MS = 12.5, 87.5          # t=3.5 s and t=9.0 s in the slow-mo part
def _state(ms):
    """state at real time ms after the start: I (A), heat 0..1, melt 0..1 (gap), shorted, lamp 0..1, arc 0..1"""
    if ms < SHORT_MS: return dict(I=5.0, heat=0.04, melt=0.0, short=0, lamp=1.0, arc=0.0)
    dt = ms - SHORT_MS
    lamp = max(0.0, 1 - dt / 12.0)                                      # filament fades (thermal inertia)
    if ms < MELT_MS:
        heat = 0.04 + 0.96 * (dt / (MELT_MS - SHORT_MS)) ** 1.6
        I = 5 + 55 * sm(dt / 1.5)                                       # current jumps within ~1 ms
        return dict(I=I, heat=heat, melt=0.0, short=1, lamp=lamp, arc=0.0)
    dm = ms - MELT_MS
    melt = sm(dm / 20.0)                                                # neck parts and pulls back
    arc = max(0.0, 1 - dm / 25.0) if dm < 25 else 0.0                  # brief arc across the opening gap
    I = 60 * arc * 0.6
    heat = max(0.0, 1 - dm / 400.0)                                     # stubs cool down
    return dict(I=I, heat=heat, melt=melt, short=1 if arc > 0 else 0, lamp=0.0, arc=arc)

def story(t):
    if t < 13.5: d = _state(real_ms(t)); d["replay"] = False
    elif t < 16.5:
        tr = (t - 13.5) * 1000 - 800 + SHORT_MS                          # replay: short at 14.3 s
        d = _state(max(0.0, tr) if tr >= 0 else 0.0); d["replay"] = True
    else: d = _state(1e6); d["replay"] = True
    return d

if __name__ == "__main__":
    import bpy, bmesh
    from mathutils import Vector
    from pixel_render import *
    MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
    sc = setup_scene(light="STUDIO")
    M = dict(house=mat("house", (0.92, 0.16, 0.22)), house2=mat("house2", (0.62, 0.08, 0.14)), metal=mat("metal", (0.80, 0.82, 0.86)),
             neckL=mat("neckL", (0.80, 0.82, 0.86)), neckR=mat("neckR", (0.80, 0.82, 0.86)), sock=mat("sock", (0.16, 0.14, 0.22)),
             wire_r=mat("wire_r", (0.90, 0.18, 0.30)), wire_y=mat("wire_y", (0.20, 0.75, 0.95)), cu=mat("cu", (0.95, 0.55, 0.25)),
             body=mat("body", (0.44, 0.44, 0.54)), body2=mat("body2", (0.32, 0.32, 0.42)), bat=mat("bat", (0.18, 0.18, 0.24)),
             batlid=mat("batlid", (0.30, 0.30, 0.38)), pos=mat("pos", (0.95, 0.20, 0.25)), neg=mat("neg", (0.20, 0.40, 0.95)),
             glass=mat("glass", (0.5, 0.5, 0.6)), base=mat("base", (0.70, 0.70, 0.76)), refl=mat("refl", (0.62, 0.64, 0.72)),
             gnd=mat("gnd", (0.20, 0.20, 0.26)), txt=mat("txt", (1.0, 1.0, 1.0)))

    # ---- blade fuse (10 A red), cutaway: back wall + side walls + top, front open ----
    HZ0, HZ1, HW = 1.0, 3.7, 2.45
    box("h_back", (2 * HW, 0.35, HZ1 - HZ0), (0, 0.55, (HZ0 + HZ1) / 2), M["house"])
    box("h_top", (2 * HW, 1.4, 0.35), (0, 0.0, HZ1 - 0.17), M["house"])
    for s in (-1, 1): box(f"h_side{s}", (0.35, 1.4, HZ1 - HZ0), (s * (HW - 0.17), 0.0, (HZ0 + HZ1) / 2), M["house2"])
    box("h_lip", (2 * HW, 0.25, 0.4), (0, -0.55, HZ0 + 0.2), M["house2"])           # low front lip only
    for s in (-1, 1): cyl(f"tp{s}", 0.22, 0.4, (s * 1.4, 0.0, HZ1 + 0.02), M["metal"], seg=10)   # test points on top
    # "10" on top of the housing (pixel blocks)
    BL, BW, NT = 1.4, 1.0, 0.30
    for s in (-1, 1):
        box(f"blade{s}", (BW, NT, 3.4), (s * BL, 0, -0.2), M["metal"])            # blade from z -1.9 .. 1.5
        box(f"pad{s}", (BW, NT, 1.1), (s * BL, 0, 2.05), M["metal"])               # inside the housing
        box(f"arm{s}", (1.45, NT, 0.42), (s * 1.175, 0, 2.75), M["metal"])          # arm toward the centre
    NECK = [box("neckL", (0.45, NT * 0.9, 0.14), (-0.225, 0, 2.75), M["neckL"]),
            box("neckR", (0.45, NT * 0.9, 0.14), (0.225, 0, 2.75), M["neckR"])]
    BLOB = [sphere("blobL", (-0.45, 0, 2.75), 0.16, M["neckL"]), sphere("blobR", (0.45, 0, 2.75), 0.16, M["neckR"])]
    # fuse box socket (cutaway: back half only)
    box("sock", (6.6, 1.0, 2.2), (0, 0.65, -0.9), M["sock"])
    box("sock_lo", (6.6, 2.2, 0.5), (0, 0.05, -2.15), M["sock"])
    for s in (-1, 1): box(f"clip{s}", (0.4, 0.9, 1.8), (s * BL + s * 0.55, 0.0, -1.1), M["base"])
    # ---- battery (left), body panel (bottom), wires, headlight bulb (right) ----
    BX, BZ = -6.2, -7.2
    box("bat", (4.2, 2.4, 3.0), (BX, 0.6, BZ), M["bat"]); box("batlid", (4.4, 2.6, 0.4), (BX, 0.6, BZ + 1.6), M["batlid"])
    cyl("post_p", 0.35, 0.6, (BX + 1.2, 0.2, BZ + 2.0), M["pos"], seg=12); cyl("post_n", 0.35, 0.6, (BX - 1.2, 0.2, BZ + 2.0), M["neg"], seg=12)
    PZ = -10.2                                                                   # body panel (chassis ground)
    box("panel", (17.0, 3.0, 0.5), (0.0, 0.6, PZ), M["body"]); box("panel_e", (17.0, 0.3, 0.9), (0.0, -0.9, PZ - 0.2), M["body2"])
    # feed wire: + post -> up -> fuse left blade bottom
    FEED = [(BX + 1.2, 0.0, BZ + 2.3), (BX + 1.2, 0.0, -3.6), (-BL, 0.0, -3.6), (-BL, 0.0, -2.2)]
    pipe_path("feed", FEED, 0.24, M["wire_r"])
    # lamp wire: right blade -> down -> right over the panel (chafed spot) -> up to the bulb
    LX, LZ = 6.0, -4.2
    CHX = 3.6                                                                    # chafe point x
    LAMPW = [(BL, 0.0, -2.2), (BL, 0.0, -9.6), (LX, 0.0, -9.6), (LX, 0.0, LZ - 1.6)]
    pipe_path("lampw", LAMPW, 0.24, M["wire_y"])
    cyl("bare", 0.27, 0.7, (CHX, 0.0, -9.6), M["cu"], seg=12, axis="X")       # chafed insulation: bare copper
    box("touch", (0.5, 0.4, 0.35), (CHX, 0.0, -9.85), M["cu"])                # copper touching the panel
    # headlight bulb: reflector bowl (back), glass, base, ground lead to panel
    cyl("refl", 2.0, 0.4, (LX, 0.9, LZ + 0.4), M["refl"], seg=28, axis="Y")
    cyl("lbase", 0.55, 1.2, (LX, 0.0, LZ - 1.0), M["base"], seg=16)
    GL = sphere("glass", (LX, 0.0, LZ + 0.6), 1.05, M["glass"])
    pipe_path("lgnd", [(LX + 0.4, 0.0, LZ - 1.6), (LX + 1.4, 0.0, LZ - 1.6), (LX + 1.4, 0.0, PZ + 0.25)], 0.18, M["gnd"])
    # ground strap: battery - post -> panel
    pipe_path("gstrap", [(BX - 1.2, 0.0, BZ + 2.3), (BX - 2.6, 0.0, BZ + 2.3), (BX - 2.6, 0.0, PZ + 0.25)], 0.22, M["gnd"])
    cam = make_camera(50)

    HEATC = [(0.80, 0.82, 0.86), (0.95, 0.35, 0.20), (1.0, 0.62, 0.20), (1.0, 0.92, 0.55), (1.0, 1.0, 0.92)]
    def heat_col(h):
        h = max(0.0, min(1.0, h)) * (len(HEATC) - 1); i = min(int(h), len(HEATC) - 2); k = h - i
        a, b = HEATC[i], HEATC[i + 1]; return tuple(a[j] + (b[j] - a[j]) * k for j in range(3))

    def pose(t):
        s = story(t)
        g = s["melt"]                                       # each neck half shrinks toward its arm, blob grows
        for i, (n, b) in enumerate(zip(NECK, BLOB)):
            sgn = -1 if i == 0 else 1
            L = 0.45 * (1 - g); n.scale = (max(L, 0.001) / 0.45, 1, 1)
            n.location = (sgn * (0.45 - L / 2), 0, 2.75); n.hide_render = L < 0.02
            b.hide_render = g < 0.05; r = 0.08 + 0.10 * g; b.scale = (r / 0.16,) * 3
            b.location = (sgn * (0.45 + r * 0.3), 0, 2.75 - 0.05 * g)
        nh = s["heat"] if s["melt"] < 1 or s["heat"] > 0.05 else 0
        for k in ("neckL", "neckR"): M[k].diffuse_color = (*heat_col(nh), 1)
        lam = s["lamp"]
        M["glass"].diffuse_color = (0.5 + 0.5 * lam, 0.5 + 0.45 * lam, 0.6 + 0.2 * lam, 1)
        return s

    C_F = Vector((0.0, 0.0, 2.6)); C_N = Vector((0.0, 0.0, 2.6)); C_W = Vector((0.0, 0.0, -9.8))
    KEYS_MAIN = [
        (0.0, C_F + Vector((7.0, -22.0, 5.0)), C_F, 50),
        (1.5, C_F + Vector((7.0, -22.0, 5.0)), C_F, 50),
        (3.4, C_F + Vector((6.0, -20.0, 4.0)), C_F, 50),
        (4.3, C_W + Vector((5.0, -84.0, 8.0)), C_W, 50),          # pull out: whole circuit, short visible
        (5.5, C_W + Vector((5.0, -84.0, 8.0)), C_W, 50),
        (6.6, C_N + Vector((3.0, -15.0, 2.0)), C_N, 50),          # back in to the neck (heat)
        (7.5, C_N + Vector((3.0, -15.0, 2.0)), C_N, 50),
        (8.6, C_N + Vector((8.0, -12.0, 5.5)), C_N, 50),          # 3/4 tilt on the neck (melt)
        (9.6, C_N + Vector((8.0, -12.0, 5.5)), C_N, 50),
        (10.6, C_F + Vector((-4.0, -24.0, 6.0)), C_F, 50),        # open gap, medium
        (11.5, C_F + Vector((-4.0, -24.0, 6.0)), C_F, 50),
        (12.6, C_W + Vector((22.0, -78.0, 20.0)), C_W, 50),       # whole circuit 3/4: wire safe
        (14.0, C_W + Vector((22.0, -78.0, 20.0)), C_W, 50),
        (14.45, C_N + Vector((3.0, -14.0, 2.5)), C_N, 50),        # fast push-in at the POP
        (16.5, C_N + Vector((3.6, -15.5, 2.8)), C_N, 50),
    ]
    KEYS_XRAY = [(0.0, Vector((0, -40, 0)), Vector((0, 0, 0)), 50), (99, Vector((0, -40, 0)), Vector((0, 0, 0)), 50)]
    KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
    def cam_state(t):
        for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
            if t0 <= t <= t1:
                k = sm((t - t0) / (t1 - t0) if t1 > t0 else 1)
                if abs(t0 - 14.0) < 1e-6: k = ((t - t0) / (t1 - t0)) ** 2
                aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
        t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

    if MODE == "xray":
        # a fuse box: 2 rows x 5 blade fuses in a dark housing (replaces the scene)
        for o in list(bpy.data.objects):
            if o.type == "MESH": bpy.data.objects.remove(o)
        cols = [(0.92, 0.16, 0.22), (0.20, 0.45, 0.95), (0.95, 0.85, 0.20), (0.25, 0.80, 0.35), (0.72, 0.50, 0.30)]
        box("fbox", (15.0, 1.0, 9.0), (0, 0.8, 0), M["sock"])
        for r in range(2):
            for c in range(5):
                m = mat(f"fc{r}{c}", cols[(r * 2 + c) % 5])
                box(f"f{r}{c}", (2.0, 0.8, 2.4), (-5.6 + c * 2.8, 0, 2.0 - r * 4.2), m)
                for s in (-1, 1): box(f"fb{r}{c}{s}", (0.5, 0.3, 1.0), (-5.6 + c * 2.8 + s * 0.55, 0, 2.0 - r * 4.2 - 1.6), M["metal"])

    def set_state(t): pose(t); cam_state(t)
    def P3(v): return proj(cam, Vector(v))
    def data_for(t):
        s = pose(t); cam_state(t)
        d = dict(t=t, **{k: s[k] for k in ("I", "heat", "melt", "short", "lamp", "arc")})
        d["feed"] = [P3(p) for p in FEED]
        d["thru"] = [P3((-BL, 0, -2.2)), P3((-BL, 0, 2.6)), P3((-0.6, -0.2, 2.75)), P3((0.6, -0.2, 2.75)), P3((BL, 0, 2.6)), P3((BL, 0, -2.2))]
        d["lampw"] = [P3(p) for p in LAMPW]
        d["to_chafe"] = [P3((BL, 0, -2.2)), P3((BL, 0, -9.6)), P3((CHX, 0, -9.6)), P3((CHX, -0.2, -10.0))]
        d["panel_back"] = [P3((CHX, -0.9, PZ + 0.1)), P3((BX - 2.6, -0.9, PZ + 0.1)), P3((BX - 2.6, 0, BZ + 2.3)), P3((BX - 1.2, 0, BZ + 2.3))]
        d["lamp_back"] = [P3((LX, 0, LZ - 1.6)), P3((LX + 1.4, 0, LZ - 1.6)), P3((LX + 1.4, 0, PZ + 0.2)), P3((BX - 2.6, -0.9, PZ + 0.1)),
                          P3((BX - 2.6, 0, BZ + 2.3)), P3((BX - 1.2, 0, BZ + 2.3))]
        d.update(neck=P3((0, -0.2, 2.75)), neckL=P3((-0.3, -0.2, 2.75)), neckR=P3((0.3, -0.2, 2.75)), house=P3((-1.8, -0.3, 3.4)),
                 blade=P3((BL, -0.2, -0.6)), chafe=P3((CHX, -0.3, -9.9)), bulb=P3((LX, -1.0, LZ + 0.6)), bat=P3((BX, -0.6, BZ)),
                 wire=P3((-BL - 0.0, -0.3, -3.6)), lampwire=P3((5.0, -0.3, -9.6)), fuse=P3((0, -0.5, 2.0)))
        return d

    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.5, 4.8, 7.0, 8.8, 9.4, 10.8, 12.9, 14.2, 14.4, 16.2):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            cam_state(0.0); render_frame(f"{out}/f{f:04d}.png", lambda tt: None, t, 1 / FPS, 1); continue
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, 1)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
