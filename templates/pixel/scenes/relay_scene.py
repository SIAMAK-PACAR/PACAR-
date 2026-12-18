"""PACAR PIXEL scene: what a car relay does (2026-12-19, ELECTRICAL & LIGHTS, neon cyan/magenta palette).
ISO mini relay (cover off, cutaway), changeover type (1 CO): coil between pins 85/86, iron core + L-shaped yoke,
hinged iron armature held up by a return spring, moving contact at its tip between 87a (rest, above) and 87 (pulled, below).
Common pin 30 is joined to the armature by a flexible copper strap. Datasheet-class numbers (TE V23136 mini ISO):
coil ~114 ohm -> ~0.1 A at 12 V; operate ~8.5 ms, release ~4 ms; contacts rated 40 A at 85 C. Load here: radiator fan 20 A.
Circuit (world: X right, Z up, camera looks +Y): battery + -> thin control wire -> dash switch -> 86 -> coil -> 85 -> ground;
battery + -> thick load wire -> 30 -> armature -> 87 -> fan motor -> ground; battery - -> ground strap.
story(t) is shared by compose/audio. Events in REAL ms (slow-mo ramp): ON at 2 ms, OFF at 29 ms, ON again at 130 ms.
Real-speed replay (13.5-16.5 s): ON at 13.9 s, OFF at 15.7 s.
usage: python3 relay_scene.py main <f0> <f1> <out> | xray <f0> <f1> <out> | stills <out>
"""
import sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)

FPS = 24
SEGS = [(0.0, 1.5, 0.0), (1.5, 5.5, 1 / 160), (5.5, 7.5, 1 / 80), (7.5, 9.5, 1 / 40), (9.5, 11.5, 1 / 10),
        (11.5, 13.5, 1 / 4), (13.5, 16.5, 1.0)]
VIS = {0.0: 0.0, 1 / 160: 0.05, 1 / 80: 0.08, 1 / 40: 0.12, 1 / 10: 0.25, 1 / 4: 0.4, 1.0: 1.0}   # particle speed per segment
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w
    return 0.0

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

T_OP, T_MOVE, T_REL0, T_REL = 8.5, 5.5, 1.5, 4.0     # ms: contact closes / armature starts / release starts / back at rest
IC_MAX, IL = 0.105, 20.0                              # coil A at 12 V (114 ohm), fan current A
EV_MAIN = [(2.0, 1), (29.0, 0), (130.0, 1)]           # (real ms, switch)
EV_REPLAY = [(400.0, 1), (2200.0, 0)]                 # replay: ms after 13.5 s

def real_ms(t):
    if t >= 13.5: return (t - 13.5) * 1000.0
    ms = 0.0
    for a, b, w in SEGS[:-1]:
        if t > a: ms += (min(t, b) - a) * w * 1000
    return ms

def _sw_state(ms, ev):
    sw, since = 0, 1e9
    for e, v in ev:
        if ms >= e: sw, since = v, ms - e
    return sw, since

def arm_pos(ms, ev):
    """armature 0 = rest (tip on 87a), 1 = pulled in (tip on 87)"""
    sw, dt = _sw_state(ms, ev)
    if sw == 1:
        if dt < T_MOVE: return 0.0
        if dt < T_OP: return ((dt - T_MOVE) / (T_OP - T_MOVE)) ** 2        # pull grows as the gap closes
        return 1.0
    if dt > 1e8: return 0.0
    if dt < T_REL0: return 1.0
    if dt < T_REL: return 1 - ((dt - T_REL0) / (T_REL - T_REL0)) ** 1.6
    return 0.0

def coil_I(ms, ev):
    sw, dt = _sw_state(ms, ev)
    if sw == 1: return IC_MAX * (1 - math.exp(-dt / 3.0))
    if dt > 1e8: return 0.0
    return IC_MAX * math.exp(-dt / 0.6)

def _fan_table(ev, ms_end, dms=0.5):
    """fan speed (rpm) and angle (deg) over REAL ms: spin-up tau 350 ms to 2400 rpm, coast tau 1500 ms"""
    n = int(ms_end / dms) + 2; w = np.zeros(n); ang = np.zeros(n); om = 0.0; a = 0.0
    for i in range(n):
        ms = i * dms; on = arm_pos(ms, ev) >= 0.999
        om += ((2400.0 - om) / 350.0 if on else -om / 1500.0) * dms
        a += om / 60000.0 * 360.0 * dms; w[i] = om; ang[i] = a
    return dms, w, ang
_FM = _fan_table(EV_MAIN, 900.0); _FR = _fan_table(EV_REPLAY, 3100.0)
def _fan(ms, tab):
    dms, w, ang = tab; i = min(len(w) - 1, int(ms / dms)); return w[i], ang[i]

def story(t):
    """everything that moves, from one place (compose and audio use this too)"""
    replay = 13.5 <= t < 16.5
    if t >= 16.5: t, replay = 0.0, False
    ms = real_ms(t); ev = EV_REPLAY if replay else EV_MAIN
    sw, since = _sw_state(ms, ev)
    a = arm_pos(ms, ev)
    contact = "NO" if a >= 0.999 else ("NC" if a <= 0.001 else "-")
    il = (IL * min(1.0, max(0.0, ms - _contact_close(ms, ev)) / 0.5) if sw == 1 else IL) if contact == "NO" else 0.0
    rpm, ang = _fan(ms, _FR if replay else _FM)
    return dict(t=t, ms=ms, sw=sw, since=since, arm=a, contact=contact, Ic=coil_I(ms, ev), IL=il, rpm=rpm, fan=ang, replay=replay)

def _contact_close(ms, ev):
    sw, dt = _sw_state(ms, ev); return ms - dt + T_OP

if __name__ == "__main__":
    import bpy, bmesh
    from mathutils import Vector, Matrix
    from pixel_render import *
    MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
    sc = setup_scene(light="STUDIO")
    M = dict(base=mat("base", (0.16, 0.14, 0.22)), back=mat("back", (0.22, 0.18, 0.32)), iron=mat("iron", (0.56, 0.58, 0.66)),
             core=mat("core", (0.70, 0.72, 0.80)), cu=mat("cu", (0.95, 0.52, 0.22)), bob=mat("bob", (0.20, 0.20, 0.26)),
             silver=mat("silver", (0.95, 0.95, 1.0)), brass=mat("brass", (0.92, 0.78, 0.36)), spring=mat("spring", (0.82, 0.84, 0.90)),
             pin=mat("pin", (0.86, 0.86, 0.90)), wire_c=mat("wire_c", (0.95, 0.30, 0.75)), wire_l=mat("wire_l", (0.95, 0.20, 0.28)),
             wire_f=mat("wire_f", (0.25, 0.80, 0.95)), gnd=mat("gnd", (0.20, 0.20, 0.26)), body=mat("body", (0.40, 0.40, 0.50)),
             body2=mat("body2", (0.30, 0.30, 0.40)), bat=mat("bat", (0.18, 0.18, 0.24)), batlid=mat("batlid", (0.30, 0.30, 0.38)),
             pos=mat("pos", (0.95, 0.20, 0.25)), neg=mat("neg", (0.20, 0.40, 0.95)), sw=mat("sw", (0.12, 0.12, 0.16)),
             lever=mat("lever", (0.95, 0.30, 0.75)), shroud=mat("shroud", (0.16, 0.16, 0.22)), blade=mat("blade", (0.35, 0.85, 0.95)),
             hub=mat("hub", (0.70, 0.70, 0.78)), motor=mat("motor", (0.30, 0.30, 0.36)))

    # ---------------- relay (cutaway, cover off) ----------------
    box("r_base", (9.6, 2.6, 0.6), (0.8, 0.3, 0.0), M["base"])                     # base plate z -0.3..0.3
    box("r_back", (9.6, 0.3, 7.4), (0.8, 1.45, 3.7), M["back"])                    # back wall of the case
    # pins: 30 (-3.2), 86 (-1.0), 85 (1.0), 87 (3.6), 87a (4.8)
    PINX = {"30": -3.2, "86": -1.0, "85": 1.0, "87": 3.6, "87a": 4.8}
    for k, x in PINX.items(): box(f"pin{k}", (0.65, 0.22, 2.3), (x, 0.0, -1.4), M["pin"])
    # coil: iron core, bobbin flanges, copper winding
    CX, CZ0, CZ1 = 0.0, 0.3, 4.78
    cyl("core", 0.62, CZ1 - CZ0, (CX, 0.0, (CZ0 + CZ1) / 2), M["core"], seg=20)
    cyl("fl_lo", 1.75, 0.22, (CX, 0.0, 0.75), M["bob"], seg=24); cyl("fl_hi", 1.75, 0.22, (CX, 0.0, 4.05), M["bob"], seg=24)
    cyl("wind", 1.55, 3.08, (CX, 0.0, 2.4), M["cu"], seg=24)
    for i in range(7): torus(f"wl{i}", 1.55, 0.06, (CX, 0.0, 1.05 + i * 0.45), M["cu"], axis="Z", seg=(24, 6))
    # coil leads to 86 / 85 (inside the base)
    pipe_path("lead86", [(-1.0, -0.4, 0.3), (-1.0, -0.4, 0.95), (-1.5, -0.4, 0.95)], 0.07, M["cu"])
    pipe_path("lead85", [(1.0, -0.4, 0.3), (1.0, -0.4, 0.95), (1.5, -0.4, 0.95)], 0.07, M["cu"])
    # yoke: L shape (under the coil + up the left side), hinge at the top
    YX = -2.35
    box("yoke_v", (0.45, 1.5, 4.6), (YX, 0.0, 2.6), M["iron"])
    box("yoke_h", (2.6, 1.5, 0.4), (YX + 1.1, 0.0, 0.5), M["iron"])
    HX, HZ = YX, 4.95                                                              # hinge (armature pivots on the yoke edge)
    # armature + moving contact (parented to an empty at the hinge)
    ARM = bpy.data.objects.new("ARM", None); bpy.context.scene.collection.objects.link(ARM); ARM.location = (HX, 0, HZ)
    TIPX = 6.0                                                                      # tip distance from hinge
    def kid(o): o.parent = ARM; o.location = Vector(o.location) - Vector((HX, 0, HZ)); return o
    kid(box("arm", (TIPX + 0.3, 1.3, 0.34), (HX + (TIPX + 0.3) / 2 - 0.15, 0.0, HZ), M["iron"]))
    kid(box("arm_spring_leaf", (2.4, 1.0, 0.12), (HX + TIPX - 1.0, 0.0, HZ + 0.23), M["brass"]))   # contact spring leaf on top
    kid(cyl("mc_top", 0.36, 0.22, (HX + TIPX - 0.35, 0.0, HZ + 0.40), M["silver"], seg=14))
    kid(cyl("mc_bot", 0.36, 0.22, (HX + TIPX - 0.35, 0.0, HZ - 0.28), M["silver"], seg=14))
    TIP = Vector((HX + TIPX - 0.35, 0.0, HZ))
    # angles: closed = armature flat (bottom on the core, mc_bot on the 87 contact); rest = tip raised onto 87a
    A_CLOSED = 0.0
    NO_TOP = HZ - 0.39                                                              # top of fixed 87 contact
    REST_LIFT = 0.75                                                               # tip travel (scaled up for visibility)
    A_REST = math.asin(REST_LIFT / (TIPX - 0.35))
    NC_BOT = HZ + 0.51 + REST_LIFT                                                 # bottom of fixed 87a contact
    # fixed contacts: 87 on a post from below, 87a on an L bracket from its pin
    box("post87", (0.5, 0.5, NO_TOP - 0.3 - 0.1), (TIP.x, 0.0, (NO_TOP - 0.1 + 0.3) / 2), M["brass"])
    cyl("c87", 0.36, 0.2, (TIP.x, 0.0, NO_TOP - 0.1), M["silver"], seg=14)
    box("post87a", (0.5, 0.5, NC_BOT + 0.6 - 0.3), (PINX["87a"], 0.0, (NC_BOT + 0.6 + 0.3) / 2), M["brass"])
    box("arm87a", (PINX["87a"] - TIP.x + 0.25, 0.5, 0.4), ((PINX["87a"] + TIP.x) / 2, 0.0, NC_BOT + 0.4), M["brass"])
    cyl("c87a", 0.36, 0.2, (TIP.x, 0.0, NC_BOT + 0.1), M["silver"], seg=14)
    # 30: copper strap from pin 30 up the yoke to the hinge (flexible braid at the top)
    pipe_path("strap30", [(PINX["30"], -0.2, 0.3), (PINX["30"], -0.2, 4.6), (HX - 0.1, -0.75, HZ + 0.1)], 0.16, M["cu"])
    # return spring: from a bracket on the yoke top to the armature (pulls the armature UP)
    box("sp_brk", (0.4, 0.8, 2.2), (YX - 0.35, 0.6, HZ + 1.0), M["iron"])
    box("sp_brk2", (1.6, 0.8, 0.3), (YX + 0.4, 0.6, HZ + 2.0), M["iron"])
    SP_X = YX + 1.05
    COILS = []
    for i in range(9): COILS.append(torus(f"sp{i}", 0.22, 0.05, (SP_X, 0.6, 0), M["spring"], axis="Z", seg=(12, 5)))

    # ---------------- outside circuit (wide shots) ----------------
    PZ = -9.6
    box("panel", (28.0, 3.0, 0.5), (0.0, 0.6, PZ), M["body"]); box("panel_e", (28.0, 0.3, 0.9), (0.0, -0.9, PZ - 0.2), M["body2"])
    BX, BZ = -9.8, -7.2
    box("bat", (4.2, 2.4, 3.0), (BX, 0.6, BZ), M["bat"]); box("batlid", (4.4, 2.6, 0.4), (BX, 0.6, BZ + 1.6), M["batlid"])
    cyl("post_p", 0.35, 0.6, (BX + 1.2, 0.2, BZ + 2.0), M["pos"], seg=12); cyl("post_n", 0.35, 0.6, (BX - 1.2, 0.2, BZ + 2.0), M["neg"], seg=12)
    BP = (BX + 1.2, 0.0, BZ + 2.3)
    J = (BX + 1.2, 0.0, -4.2)
    LOAD_IN = [BP, J, (PINX["30"], 0.0, -4.2), (PINX["30"], 0.0, -2.5)]
    pipe_path("load_in", LOAD_IN, 0.30, M["wire_l"])                              # thick load wire
    SWX, SWZ = -6.4, 2.2
    CTRL_A = [J, (BX + 1.2, 0.0, SWZ), (SWX - 0.9, 0.0, SWZ)]
    CTRL_B = [(SWX + 0.9, 0.0, SWZ), (-4.4, 0.0, SWZ), (-4.4, 0.0, -3.3), (-4.4, 1.1, -3.3), (PINX["86"], 1.1, -3.3), (PINX["86"], 0.0, -3.3), (PINX["86"], 0.0, -2.5)]
    pipe_path("ctrl_a", CTRL_A, 0.12, M["wire_c"]); pipe_path("ctrl_b", CTRL_B, 0.12, M["wire_c"])   # thin control wire
    G85 = [(PINX["85"], 0.0, -2.5), (PINX["85"], 0.0, PZ + 0.25)]
    pipe_path("g85", G85, 0.12, M["gnd"])
    # dash switch (rocker): housing + lever that tilts
    box("sw_body", (2.2, 1.4, 1.2), (SWX, 0.3, SWZ), M["sw"])
    LEV = bpy.data.objects.new("LEV", None); bpy.context.scene.collection.objects.link(LEV); LEV.location = (SWX, 0, SWZ + 0.6)
    lv = box("lever", (0.4, 0.6, 1.6), (SWX, -0.1, SWZ + 0.6 + 0.8), M["lever"]); lv.parent = LEV; lv.location = (0, -0.1, 0.8)
    # fan (radiator fan, faces the camera), motor behind the hub
    FX, FZ, FR = 9.4, 1.4, 2.6
    torus("shroud", FR + 0.3, 0.3, (FX, 0.2, FZ), M["shroud"], axis="Y", seg=(32, 8))
    for s in (-1, 1): box(f"strut{s}", (0.3, 0.3, 2 * FR), (FX, 0.5, FZ), M["shroud"], rot=(0, s * 0.785, 0))
    cyl("motor", 1.0, 1.6, (FX, 1.0, FZ), M["motor"], seg=18, axis="Y")
    FAN = bpy.data.objects.new("FAN", None); bpy.context.scene.collection.objects.link(FAN); FAN.location = (FX, 0, FZ)
    def fkid(o): o.parent = FAN; o.location = Vector(o.location) - Vector((FX, 0, FZ)); return o
    fkid(cyl("hub", 0.75, 0.6, (FX, -0.2, FZ), M["hub"], seg=16, axis="Y"))
    for i in range(5):
        a = 2 * math.pi * i / 5
        b = box(f"blade{i}", (0.95, 0.12, FR - 0.9), (FX, -0.2, FZ), M["blade"])
        b.parent = FAN; b.location = (math.sin(a) * (FR / 2 + 0.2), -0.2, math.cos(a) * (FR / 2 + 0.2))
        b.rotation_euler = (0, a, 0); b.rotation_mode = "XYZ"
        b.rotation_euler = Matrix.Rotation(a, 3, "Y").to_euler()
        b.rotation_euler.rotate(Matrix.Rotation(0.45, 3, Vector((math.sin(a), 0, math.cos(a)))))
    LOAD_OUT = [(PINX["87"], 0.0, -2.5), (PINX["87"], 0.0, -4.2), (FX, 0.0, -4.2), (FX, 0.0, FZ - 1.0)]
    pipe_path("load_out", LOAD_OUT, 0.30, M["wire_f"])
    FG = [(FX + 1.0, 0.6, FZ), (FX + 3.4, 0.6, FZ), (FX + 3.4, 0.6, PZ + 0.25)]
    pipe_path("fgnd", FG, 0.22, M["gnd"])
    GS = [(BX - 1.2, 0.0, BZ + 2.3), (BX - 2.8, 0.0, BZ + 2.3), (BX - 2.8, 0.0, PZ + 0.25)]
    pipe_path("gstrap", GS, 0.24, M["gnd"])
    box("stub87a", (0.3, 0.3, 0.6), (PINX["87a"], 0.0, -2.8), M["pin"])
    cam = make_camera(50)

    def pose(t):
        s = story(t)
        ang = A_REST * (1 - s["arm"])
        ARM.rotation_euler = (0, -ang, 0)                                          # +Z lift of the tip
        # spring from the bracket (top) to the armature
        top = Vector((SP_X, 0.6, HZ + 1.85)); bot = Vector((SP_X, 0.6, HZ + 0.17 + (SP_X - HX) * math.sin(ang)))
        for i, c in enumerate(COILS):
            c.location = bot.lerp(top, (i + 0.5) / len(COILS))
        LEV.rotation_euler = (0, 0.42 if s["sw"] else -0.42, 0)
        FAN.rotation_euler = (0, math.radians(s["fan"]), 0)
        return s

    C_R = Vector((0.9, 0.0, 3.4)); C_W = Vector((0.0, 0.0, -2.2))
    KEYS_MAIN = [
        (0.0, C_R + Vector((7.0, -42.0, 7.0)), C_R, 50),
        (1.5, C_R + Vector((7.0, -42.0, 7.0)), C_R, 50),
        (2.4, C_R + Vector((6.0, -39.0, 6.0)), C_R, 50),
        (3.0, Vector((1.6, 0, 4.4)) + Vector((4.0, -26.0, 3.0)), Vector((1.6, 0, 4.4)), 50),      # coil + armature
        (3.3, Vector((3.2, 0, 5.0)) + Vector((3.0, -19.0, 2.0)), Vector((3.2, 0, 5.0)), 50),      # contact close-up
        (4.2, Vector((3.2, 0, 5.0)) + Vector((3.0, -19.0, 2.0)), Vector((3.2, 0, 5.0)), 50),
        (5.0, C_W + Vector((2.0, -116.0, 8.0)), C_W, 50),                                         # pull out: whole circuit
        (5.5, C_W + Vector((2.0, -116.0, 8.0)), C_W, 50),
        (5.9, Vector((1.6, 0, 4.2)) + Vector((4.0, -30.0, 3.0)), Vector((1.6, 0, 4.2)), 50),      # back in for OFF
        (7.5, Vector((1.6, 0, 4.2)) + Vector((4.0, -30.0, 3.0)), Vector((1.6, 0, 4.2)), 50),
        (8.3, Vector((1.2, 0, -1.2)) + Vector((20.0, -38.0, 11.0)), Vector((1.2, 0, -1.2)), 50),     # 3/4 tilt: the pins
        (9.5, Vector((1.2, 0, -1.2)) + Vector((20.0, -38.0, 11.0)), Vector((1.2, 0, -1.2)), 50),
        (10.1, C_W + Vector((26.0, -98.0, 22.0)), C_W, 50),                                       # wide 3/4
        (13.5, C_W + Vector((26.0, -98.0, 22.0)), C_W, 50),
        (13.6, Vector((1.6, 0, 4.2)) + Vector((4.0, -30.0, 3.0)), Vector((1.6, 0, 4.2)), 50),     # cut to the relay
        (13.9, Vector((1.6, 0, 4.2)) + Vector((4.0, -30.0, 3.0)), Vector((1.6, 0, 4.2)), 50),
        (14.15, Vector((3.2, 0, 5.0)) + Vector((2.5, -19.0, 1.8)), Vector((3.2, 0, 5.0)), 50),    # fast push-in at the click
        (14.6, Vector((3.2, 0, 5.0)) + Vector((2.5, -19.0, 1.8)), Vector((3.2, 0, 5.0)), 50),
        (15.2, C_W + Vector((26.0, -98.0, 22.0)), C_W, 50),
        (16.5, C_W + Vector((26.0, -98.0, 22.0)), C_W, 50),
    ]
    KEYS_XRAY = [(0.0, Vector((0, -40, 0)), Vector((0, 0, 0)), 50), (99, Vector((0, -40, 0)), Vector((0, 0, 0)), 50)]
    KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
    CUTS = (13.5,)
    def cam_state(t):
        for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
            if t0 <= t <= t1:
                k = sm((t - t0) / (t1 - t0) if t1 > t0 else 1)
                if abs(t0 - 13.9) < 1e-6: k = ((t - t0) / (t1 - t0)) ** 2           # fast push-in
                if abs(t0 - 13.5) < 1e-6: k = 1.0                                   # hard cut
                aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
        t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

    if MODE == "xray":
        # engine-bay power box: 3 relays (black cubes) + a row of blade fuses
        for o in list(bpy.data.objects):
            if o.type in ("MESH", "EMPTY"): bpy.data.objects.remove(o)
        box("fbox", (15.0, 1.0, 9.0), (0, 0.8, 0), M["base"])
        for c in range(3):
            box(f"rl{c}", (3.6, 1.6, 3.6), (-4.6 + c * 4.6, 0, 1.6), mat(f"rlm{c}", (0.10, 0.10, 0.14)))
            box(f"rlt{c}", (2.4, 0.2, 0.5), (-4.6 + c * 4.6, -0.85, 2.4), mat(f"rlt{c}m", (0.85, 0.85, 0.90)))
        cols = [(0.92, 0.16, 0.22), (0.20, 0.45, 0.95), (0.95, 0.85, 0.20), (0.25, 0.80, 0.35), (0.72, 0.50, 0.30)]
        for c in range(5):
            box(f"f{c}", (2.0, 0.8, 2.2), (-5.6 + c * 2.8, 0, -2.6), mat(f"fc{c}", cols[c]))

    def set_state(t): pose(t); cam_state(t)
    def P3(v): return proj(cam, Vector(v))
    def data_for(t):
        s = pose(t); cam_state(t); bpy.context.view_layer.update()
        mw = ARM.matrix_world
        d = dict(t=t)
        d["ctrl"] = [P3(p) for p in CTRL_A] + [P3((SWX, 0, SWZ + 0.2))] + [P3(p) for p in CTRL_B]
        # through the coil: 86 lead -> up the winding (front) -> 85 lead -> ground
        d["coil"] = [P3((-1.0, -0.4, 0.3)), P3((-1.0, -1.6, 1.0)), P3((1.0, -1.6, 1.4)), P3((-1.0, -1.6, 1.9)), P3((1.0, -1.6, 2.4)),
                     P3((-1.0, -1.6, 2.9)), P3((1.0, -1.6, 3.4)), P3((1.0, -0.4, 0.3))] + [P3(p) for p in G85]
        d["load_in"] = [P3(p) for p in LOAD_IN]
        d["thru"] = [P3((PINX["30"], -0.2, 0.3)), P3((PINX["30"], -0.2, 4.6)), P3((HX, -0.75, HZ + 0.1)),
                     P3(mw @ Vector((TIPX - 0.35, -0.7, 0.0))), P3(mw @ Vector((TIPX - 0.35, -0.4, -0.3))),
                     P3((TIP.x, -0.3, NO_TOP - 0.2)), P3((TIP.x, -0.3, 0.3)), P3((PINX["87"], 0, -2.5))]
        d["load_out"] = [P3(p) for p in LOAD_OUT] + [P3((FX, -0.3, FZ))] + [P3(p) for p in FG] + \
                        [P3((BX - 2.8, 0.0, PZ + 0.25)), P3(GS[1]), P3(GS[0])]
        # magnetic circuit: core up -> armature -> yoke down -> yoke bottom -> back to the core
        d["flux"] = [P3((CX, -0.7, 0.6)), P3((CX, -0.7, 4.3)), P3(mw @ Vector((2.35, -0.7, 0.0))), P3(mw @ Vector((0.3, -0.7, 0.0))),
                     P3((YX, -0.8, 4.4)), P3((YX, -0.8, 0.7)), P3((YX + 1.1, -0.8, 0.5)), P3((CX, -0.7, 0.6))]
        d.update(core=P3((CX, -0.6, 4.2)), coilf=P3((CX - 1.0, -1.5, 2.4)), arm=P3(mw @ Vector((1.6, -0.65, 0.0))),
                 tip=P3(mw @ Vector((TIPX - 0.35, -0.4, 0.0))), c87=P3((TIP.x, -0.4, NO_TOP - 0.15)), c87a=P3((TIP.x, -0.4, NC_BOT + 0.1)),
                 spring=P3((SP_X, 0.0, HZ + 1.0)), sw=P3((SWX, -0.7, SWZ + 0.4)), fan=P3((FX, -0.3, FZ)), fanr=P3((FX + FR, -0.3, FZ)),
                 bat=P3((BX, -0.6, BZ)), relay=P3((0.8, -1.0, 3.0)), relaytop=P3((0.8, -1.0, 7.4)), strap=P3((PINX["30"], -0.4, 2.6)),
                 **{f"pin{k}": P3((x, -0.2, -2.0)) for k, x in PINX.items()},
                 thinw=P3((-5.0, -0.2, -0.5)), thickw=P3((-7.5, -0.3, -4.2)), fanw=P3((8.0, -0.3, -4.2)))
        d["fanpix"] = abs(d["fanr"][0] - d["fan"][0])
        return d

    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 2.0, 3.0, 3.6, 4.8, 5.7, 6.4, 8.8, 10.5, 12.5, 14.3, 15.0, 16.0):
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
