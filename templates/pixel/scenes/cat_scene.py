"""PACAR PIXEL scene: the CATALYTIC CONVERTER (EXHAUST & FUEL, 2026-12-17).
Close-coupled three-way cat standing vertical (gas flows DOWN, -Z): inlet pipe with the upstream lambda sensor, inlet cone,
steel can, ceramic honeycomb monolith (channels shown ~8x bigger: pitch 10 mm instead of ~1.3 mm), outlet cone, outlet pipe
with the downstream lambda sensor. Everything is a half shell (back half, y >= 0) so the camera at -Y looks inside; the
honeycomb is cut on the plane y = 0, so the first row of channels is open. Nothing here moves: only the camera.
The gas is drawn in compose (particles projected with the per-frame camera stored in data_main_*.json).
Units: 1 = 100 mm.

usage: python3 cat_scene.py main  <frame0> <frame1> <outdir>
       python3 cat_scene.py xray  <frame0> <frame1> <outdir>
       python3 cat_scene.py stills <outdir>
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pixel_render import *
from mathutils import Vector, Matrix
import bmesh

MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24

# ---------- geometry (shared with compose through import-free constants) ----------
RP, RC = 0.29, 0.66                 # pipe / can outer radius
Z_TOP, Z_PIPE1, Z_CAN1, Z_CAN0, Z_PIPE0, Z_BOT = 2.7, 1.2, 0.85, -0.85, -1.2, -2.7
RS, ZS = 0.60, 0.75                  # substrate radius, half length (150 mm brick)
PITCH, WALL = 0.10, 0.014
PROFILE = [(Z_TOP, RP), (Z_PIPE1, RP), (Z_CAN1, RC), (Z_CAN0, RC), (Z_PIPE0, RP), (Z_BOT, RP)]
LAMBDA1 = (Vector((RP, 0, 1.85)), +1)    # upstream sensor on the inlet pipe, body toward +X
LAMBDA2 = (Vector((-RP, 0, -1.75)), -1)  # downstream sensor on the outlet pipe, body toward -X

def half_revolve(name, prof, th, m, seg=28):
    """surface of revolution about Z, only angles 0..pi (y >= 0), with wall thickness th (inner = outer - th)."""
    bm = bmesh.new(); ang = [math.pi * i / seg for i in range(seg + 1)]
    O, I = [], []
    for z, r in prof:
        O.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in ang])
        I.append([bm.verts.new(((r - th) * math.cos(a), (r - th) * math.sin(a), z)) for a in ang])
    for k in range(len(prof) - 1):
        for i in range(seg):
            bm.faces.new((O[k][i], O[k][i + 1], O[k + 1][i + 1], O[k + 1][i]))
            bm.faces.new((I[k][i + 1], I[k][i], I[k + 1][i], I[k + 1][i + 1]))
        for e in (0, seg): bm.faces.new((O[k][e], I[k][e], I[k + 1][e], O[k + 1][e]))     # cut faces
    for k in (0, len(prof) - 1):
        for i in range(seg): bm.faces.new((O[k][i], O[k][i + 1], I[k][i + 1], I[k][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m)

sc = setup_scene(light="STUDIO")
M = dict(shell=mat("shell", (0.58, 0.56, 0.58)), can=mat("can", (0.70, 0.66, 0.64)), cer=mat("cer", (0.86, 0.78, 0.62)),
         wash=mat("wash", (0.52, 0.50, 0.50)), skin=mat("skin", (0.74, 0.66, 0.52)), mat_=mat("matt", (0.92, 0.90, 0.84)),
         sens=mat("sens", (0.86, 0.80, 0.66)), hexm=mat("hex", (0.40, 0.42, 0.46)), wire=mat("wire", (0.10, 0.10, 0.12)),
         flange=mat("flange", (0.36, 0.36, 0.40)))

half_revolve("shell_pipe_in", [(Z_TOP, RP), (Z_PIPE1, RP)], 0.035, M["shell"])
half_revolve("shell_cone_in", [(Z_PIPE1, RP), (Z_CAN1, RC)], 0.035, M["can"])
half_revolve("shell_can", [(Z_CAN1, RC), (Z_CAN0, RC)], 0.035, M["can"])
half_revolve("shell_cone_out", [(Z_CAN0, RC), (Z_PIPE0, RP)], 0.035, M["can"])
half_revolve("shell_pipe_out", [(Z_PIPE0, RP), (Z_BOT, RP)], 0.035, M["shell"])
M["inner"] = mat("inner", (0.30, 0.29, 0.32))
half_revolve("liner_in", [(Z_TOP, RP - 0.036), (Z_PIPE1, RP - 0.036), (Z_CAN1, RC - 0.036)], 0.006, M["inner"])
half_revolve("liner_out", [(Z_CAN0, RC - 0.036), (Z_PIPE0, RP - 0.036), (Z_BOT, RP - 0.036)], 0.006, M["inner"])
half_revolve("flange_top", [(Z_TOP + 0.03, RP + 0.16), (Z_TOP - 0.05, RP + 0.16)], 0.17, M["flange"])
half_revolve("flange_bot", [(Z_BOT + 0.05, RP + 0.16), (Z_BOT - 0.03, RP + 0.16)], 0.17, M["flange"])
# mounting mat (between can and brick) + brick skin
half_revolve("mat", [(ZS, RC - 0.035), (-ZS, RC - 0.035)], RC - 0.035 - RS - 0.012, M["mat_"])
half_revolve("skin", [(ZS, RS + 0.012), (-ZS, RS + 0.012)], 0.024, M["skin"])
# honeycomb walls: planes x = k*PITCH (seen edge-on in the front view) and planes y = j*PITCH (j >= 1)
NX = int(RS / PITCH)
for k in range(-NX, NX + 1):
    x = k * PITCH; ymax = math.sqrt(max(RS * RS - x * x, 0))
    if ymax < 0.03: continue
    box(f"wx{k}", (WALL, ymax, 2 * ZS), (x, ymax / 2, 0), M["cer"])
for j in range(1, NX + 1):
    y = j * PITCH; xm = math.sqrt(max(RS * RS - y * y, 0))
    if xm < 0.03: continue
    box(f"wy{j}", (2 * xm, WALL, 2 * ZS), (0, y, 0), M["wash"])
# lambda sensors: hex body + threaded boss + tip inside the gas + cable
for nm, (P0, sx) in (("l1", LAMBDA1), ("l2", LAMBDA2)):
    cyl(f"{nm}boss", 0.075, 0.10, P0 + Vector((sx * 0.05, 0, 0)), M["flange"], axis="X", seg=10)
    cyl(f"{nm}hex", 0.085, 0.10, P0 + Vector((sx * 0.16, 0, 0)), M["hexm"], axis="X", seg=6)
    cyl(f"{nm}body", 0.055, 0.30, P0 + Vector((sx * 0.36, 0, 0)), M["sens"], axis="X", seg=10)
    cyl(f"{nm}tip", 0.035, 0.16, P0 + Vector((-sx * 0.06, 0, 0)), M["sens"], axis="X", seg=8)
    cyl(f"{nm}cab", 0.025, 0.40, P0 + Vector((sx * 0.70, 0, 0)), M["wire"], axis="X", seg=6)

cam = make_camera(50)

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
# camera keys: (t, pos, target, lens). Timeline see compose_cat.py
CIN = Vector((0, 0, 1.30))
KEYS_MAIN = [
    (0.0, CIN + Vector((0.7, -4.4, 0.9)), CIN, 50),
    (1.5, CIN + Vector((0.7, -4.4, 0.9)), CIN, 50),
    (5.0, CIN + Vector((0.5, -4.0, 0.7)), CIN + Vector((0, 0, -0.15)), 50),
    (5.9, Vector((-4.6, -8.2, 5.4)), Vector((0, 0, 0.15)), 50),
    (7.8, Vector((-4.2, -8.6, 5.0)), Vector((0, 0, 0.15)), 50),
    (8.5, Vector((0.35, -3.0, 0.95)), Vector((0.05, 0, 0.50)), 50),
    (10.6, Vector((0.30, -3.0, 0.85)), Vector((0.05, 0, 0.44)), 50),
    (11.3, Vector((-0.10, -3.0, 0.05)), Vector((0.05, 0, -0.12)), 50),
    (12.8, Vector((-0.10, -3.0, -0.10)), Vector((0.05, 0, -0.30)), 50),
    (13.5, Vector((1.6, -5.6, -0.9)), Vector((0, 0, -1.25)), 50),
    (14.6, Vector((1.6, -5.6, -0.9)), Vector((0, 0, -1.25)), 50),
    (15.2, Vector((3.4, -11.0, 1.6)), Vector((0, 0, 0.05)), 50),
    (17.0, Vector((3.2, -11.6, 1.4)), Vector((0, 0, 0.05)), 50),
    (18.6, Vector((0.35, -1.9, 1.45)), Vector((0.05, 0, 0.55)), 50),
]
KEYS_XRAY = [(0.0, Vector((0.0, -16.0, 0.0)), Vector((0, 0, 0)), 50), (99, Vector((0.0, -16.0, 0.0)), Vector((0, 0, 0)), 50)]
KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
def cam_state(t):
    for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0) if t1 > t0 else 1
            k = k ** 2 if t0 >= 17.0 else smooth(k)
            aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
    t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

def set_state(t): cam_state(t)

def cam_data():
    bpy.context.view_layer.update()
    Mi = cam.matrix_world.inverted()
    return dict(Mi=[list(r) for r in Mi], th=12.0 / cam.data.lens)

def P2(v): p = proj(cam, v); return [p[0], p[1], p[2]]
def data_for(t):
    set_state(t); d = dict(t=t, cam=cam_data())
    d["l1"] = P2(LAMBDA1[0] + Vector((0.30, 0, 0))); d["l2"] = P2(LAMBDA2[0] + Vector((-0.30, 0, 0)))
    d["face"] = P2(Vector((-0.35, 0.05, ZS))); d["cell"] = P2(Vector((0.0, 0.02, 0.35)))
    d["can"] = P2(Vector((RC, 0, 0.2))); d["wall"] = P2(Vector((0.1, 0.03, 0.2)))
    d["out"] = P2(Vector((0, 0.05, -2.2))); d["in"] = P2(Vector((0, 0.05, 2.3)))
    return d

if __name__ == "__main__":
    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 4.0, 6.5, 9.5, 12.0, 14.0, 16.0, 18.6):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        # projection self-check (compose re-implements proj)
        set_state(9.5); d = cam_data(); p = Vector((0.1, 0.05, 0.4)); q = proj(cam, p)
        Mi = Matrix(d["Mi"]); c = Mi @ p
        print("proj", q[:2], "mine", (W / 2 + (c.x / -c.z) / d["th"] * H / 2, H / 2 - (c.y / -c.z) / d["th"] * H / 2))
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            render_frame(f"{out}/f{f:04d}.png", lambda tt: cam_state(0.0), t, 1 / FPS, 1)
            continue
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, 1)
        data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
