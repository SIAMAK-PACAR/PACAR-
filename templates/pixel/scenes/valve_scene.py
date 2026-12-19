"""PACAR PIXEL scene: the ACTIVE EXHAUST VALVE (TUNING TRUTH, 2026-12-20).
Rear muffler standing vertical (gas flows DOWN, -Z), cut open (front wall removed, tubes cut in half):
  * straight tube S (x = +XS): inlet at the top, perforated inside the middle chamber C2, runs straight out to the LOUD tailpipe;
    the butterfly FLAP sits in S below the can (shaft along Y, electric actuator behind the pipe).
  * return tube R (x = -XS): open mouth inside the top chamber C1, runs down through C2 and the packed resonator C3
    (perforated there) to the QUIET tailpipe.
  * baffle 1 (z = +ZB) has a gap in the middle (C2 <-> C1), baffle 2 (z = -ZB) is solid (C3 only "breathes" through R's holes).
Flap shut: gas leaves S through the holes into C2, up through baffle 1 into C1, into R's mouth and down R (long way, quiet).
Flap open: most gas runs straight down S and out (short way, loud). Nothing moves except the flap and the camera.
Gas + pressure waves are drawn in compose (particles projected with the per-frame camera stored in data_main_*.json).
Units: 1 = 100 mm.

usage: python3 valve_scene.py main  <frame0> <frame1> <outdir>
       python3 valve_scene.py xray  <frame0> <frame1> <outdir>
       python3 valve_scene.py stills <outdir>
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_render import *
from mathutils import Vector, Matrix

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24

# ---------- geometry (compose_valve.py repeats these numbers) ----------
CX, CZ, CY = 1.3, 2.0, 0.9          # can half width, half height, depth (y from 0 to CY)
XS, YT, RT, TT = 0.65, 0.45, 0.24, 0.035   # tube x offset, tube centre depth, tube outer radius, wall
ZB = 0.7                             # baffles at +-ZB
GAP = 0.22                           # half width of the gap in baffle 1
Z_IN, Z_TAIL = 2.9, -3.5             # inlet top, tailpipe ends
Z_RMOUTH = 1.55                      # R open mouth (inside C1)
Z_FLAP = -2.65                       # flap centre (in S, below the can)

def flap_angle(t):                   # 0 = shut (disc across the pipe), 90 = open (disc edge-on to the flow)
    k = max(0.0, min(1.0, (t - 9.0) / 0.6)); k = k * k * (3 - 2 * k)
    return 90.0 * k

sc = setup_scene(light="STUDIO")
M = dict(can=mat("can", (0.62, 0.60, 0.64)), inner=mat("inner", (0.24, 0.22, 0.30)), baffle=mat("baffle", (0.52, 0.50, 0.56)),
         tube=mat("tube", (0.74, 0.72, 0.76)), tin=mat("tin", (0.34, 0.32, 0.38)), pack=mat("pack", (0.78, 0.70, 0.52)),
         tip=mat("tip", (0.86, 0.86, 0.90)), flap=mat("flap", (0.95, 0.55, 0.15)), act=mat("act", (0.16, 0.16, 0.20)),
         plug=mat("plug", (0.85, 0.45, 0.12)), flange=mat("flange", (0.36, 0.36, 0.40)), lip=mat("lip", (0.70, 0.68, 0.72)))

# can: back wall, side walls, end plates, front lip frame (reads as a cutaway)
box("back", (2 * CX, 0.04, 2 * CZ), (0, CY, 0), M["inner"])
box("pack3", (2 * CX - 0.08, 0.03, CZ - ZB - 0.04), (0, CY - 0.03, -(CZ + ZB) / 2), M["pack"])   # packing in C3
for s in (-1, 1):
    box(f"side{s}", (0.05, CY, 2 * CZ + 0.05), (s * CX, CY / 2, 0), M["can"])
    box(f"end{s}", (2 * CX + 0.05, CY, 0.05), (0, CY / 2, s * CZ), M["can"])
    box(f"lipv{s}", (0.10, 0.04, 2 * CZ + 0.1), (s * (CX + 0.02), 0.0, 0), M["lip"])
    box(f"liph{s}", (2 * CX + 0.14, 0.04, 0.10), (0, 0.0, s * (CZ + 0.02)), M["lip"])
# baffle 1 with a centre gap, baffle 2 solid
for s in (-1, 1):
    w = CX - GAP
    box(f"b1{s}", (w, CY, 0.04), (s * (GAP + w / 2), CY / 2, ZB), M["baffle"])
box("b2", (2 * CX, CY, 0.04), (0, CY / 2, -ZB), M["baffle"])

def tube(name, x, z0, z1, m=None, mi=None):
    """half tube (back half, y >= YT) along Z between z0 < z1, with a darker inner liner."""
    o = half_tube(name, RT - TT, RT, z1 - z0, m or M["tube"], seg=16); o.rotation_euler = (0, 0, math.pi / 2)
    o.location = (x, YT, (z0 + z1) / 2)
    li = half_tube(name + "_in", RT - TT - 0.008, RT - TT, z1 - z0, mi or M["tin"], seg=16); li.rotation_euler = (0, 0, math.pi / 2)
    li.location = (x, YT, (z0 + z1) / 2)
    return o

def perforated(name, x, z0, z1, ring=0.10, gap=0.06):
    z = z0; k = 0
    while z < z1 - 1e-6:
        tube(f"{name}{k}", x, z, min(z1, z + ring)); z += ring + gap; k += 1

# S: inlet .. C2 top, perforated in C2, solid below to the tail
tube("S_in", XS, ZB - 0.02, Z_IN)
perforated("S_perf", XS, -ZB + 0.02, ZB - 0.02)
tube("S_low", XS, Z_TAIL, -ZB + 0.02)
# R: mouth in C1 .. baffle 2 solid, perforated in C3, solid below the can to the tail
tube("R_up", -XS, -ZB + 0.02, Z_RMOUTH)
perforated("R_perf", -XS, -CZ + 0.02, -ZB - 0.02)
tube("R_low", -XS, Z_TAIL, -CZ + 0.02)
# inlet flange, tailpipe tips
cyl("flange_in", RT + 0.14, 0.08, (XS, YT + 0.12, Z_IN - 0.04), M["flange"])
for nm, x in (("tipL", XS), ("tipQ", -XS)):
    o = half_tube(nm, RT + 0.02, RT + 0.07, 0.5, M["tip"], seg=16); o.rotation_euler = (0, 0, math.pi / 2)
    o.location = (x, YT, Z_TAIL - 0.2)
# flap: disc on a shaft along Y, parented to an empty at its centre; actuator behind the pipe
FL = bpy.data.objects.new("FLAP", None); bpy.context.scene.collection.objects.link(FL)
FL.location = (XS, YT, Z_FLAP)
disc = cyl("disc", RT - TT - 0.012, 0.03, (0, 0, 0), M["flap"], seg=20)            # axis Z: lies across the pipe
disc.parent = FL
shaft = cyl("shaft", 0.025, 1.0, (XS, YT + 0.30, Z_FLAP), M["act"], axis="Y", seg=8)
box("act", (0.36, 0.30, 0.34), (XS, YT + 0.88, Z_FLAP), M["act"])
box("act_plug", (0.12, 0.10, 0.10), (XS + 0.22, YT + 0.88, Z_FLAP + 0.10), M["plug"])
box("act_brk", (0.40, 0.04, 0.42), (XS, YT + 0.71, Z_FLAP), M["flange"])

def set_flap(t):
    FL.rotation_euler = (0, math.radians(flap_angle(t)), 0)

cam = make_camera(50)
def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
WIDE_P, WIDE_G = Vector((0.9, -15.5, 0.8)), Vector((0, YT, -0.35))
CLOSE_P, CLOSE_G = Vector((0.3, -8.4, 1.2)), Vector((0, YT, 0.55))
FLAP_P, FLAP_G = Vector((2.0, -4.6, -1.9)), Vector((XS - 0.05, YT + 0.1, -2.5))
TAIL_P, TAIL_G = Vector((0.75, -5.2, -2.6)), Vector((XS - 0.1, YT, -3.0))
KEYS_MAIN = [
    (0.0, CLOSE_P, CLOSE_G, 50), (1.6, CLOSE_P, CLOSE_G, 50),
    (2.4, WIDE_P, WIDE_G, 50), (5.0, WIDE_P + Vector((0, 0.3, 0)), WIDE_G, 50),
    (5.7, CLOSE_P + Vector((-0.2, 0.3, 0)), CLOSE_G, 50), (8.0, CLOSE_P + Vector((-0.3, 0.6, 0)), CLOSE_G, 50),
    (8.7, FLAP_P, FLAP_G, 50), (11.0, FLAP_P + Vector((0.2, 0.3, 0)), FLAP_G, 50),
    (11.7, WIDE_P, WIDE_G, 50), (14.5, WIDE_P + Vector((0, 0.4, 0)), WIDE_G, 50),
    (15.8, TAIL_P, TAIL_G, 50),
]
KEYS_XRAY = [(0.0, Vector((0.0, -18.0, -0.3)), Vector((0, 0, -0.3)), 50), (99, Vector((0.0, -18.0, -0.3)), Vector((0, 0, -0.3)), 50)]
KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
def cam_state(t):
    for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0) if t1 > t0 else 1
            k = k ** 2.2 if t0 >= 14.5 else smooth(k)          # FLOOR IT: accelerating push-in
            aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
    t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

def set_state(t):
    cam_state(t); set_flap(t)

def cam_data():
    bpy.context.view_layer.update()
    Mi = cam.matrix_world.inverted()
    return dict(Mi=[list(r) for r in Mi], th=12.0 / cam.data.lens)

def P2(v): p = proj(cam, v); return [p[0], p[1], p[2]]
def data_for(t):
    set_state(t); d = dict(t=t, cam=cam_data(), flap=flap_angle(t))
    d["perf"] = P2(Vector((XS - RT, YT, 0.2))); d["c1"] = P2(Vector((0.0, 0.5, 1.3)))
    d["mouth"] = P2(Vector((-XS, YT, Z_RMOUTH))); d["pack"] = P2(Vector((-1.0, CY - 0.05, -1.4)))
    d["flap"] = P2(Vector((XS + 0.1, YT, Z_FLAP))); d["act"] = P2(Vector((XS + 0.18, YT + 0.80, Z_FLAP + 0.05)))
    d["tipL"] = P2(Vector((XS, YT, Z_TAIL - 0.45))); d["tipQ"] = P2(Vector((-XS, YT, Z_TAIL - 0.45)))
    d["baffle"] = P2(Vector((0.9, 0.2, ZB))); d["inlet"] = P2(Vector((XS + RT, YT, 2.4)))
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 3.0, 6.5, 8.9, 10.0, 12.5, 15.0, 15.8):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        set_state(6.5); d = cam_data(); p = Vector((0.1, 0.5, 0.4)); q = proj(cam, p)
        Mi = Matrix(d["Mi"]); c = Mi @ p
        print("proj", q[:2], "mine", (W / 2 + (c.x / -c.z) / d["th"] * H / 2, H / 2 - (c.y / -c.z) / d["th"] * H / 2))
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            render_frame(f"{out}/f{f:04d}.png", lambda tt: (cam_state(0.0), set_flap(20.0)), t, 1 / FPS, 1)
            continue
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, 1)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
