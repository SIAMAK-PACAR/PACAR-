"""PACAR PIXEL scene: the LAMBDA (oxygen) SENSOR (EXHAUST & FUEL, 2026-12-24).
Classic heated zirconia thimble sensor screwed into the top of the exhaust pipe (upstream of the cat). Everything is a
half shell (back half, y >= 0) so the camera at -Y looks inside: pipe, slotted protection tube, zirconia thimble with
outer + inner platinum electrodes (layers shown much thicker than the real ~10 um), heater rod inside the thimble,
reference air space open up through the body to the cable, packing, hex body, cable. Nothing moves except the camera
and the heater colour; gas / air / ions are drawn in compose (projected with the per-frame camera stored in json).
Units: 1 = 10 mm. Pipe along X (gas flows +X), sensor axis = Z.

usage: python3 lambda_scene.py main <frame0> <frame1> <outdir> | xray <f0> <f1> <outdir> | stills <outdir>
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lambda_story import FPS

# ---------- geometry constants (compose imports these; keep import-safe) ----------
RPIPE, TPIPE, XP = 2.5, 0.15, 3.6
RT_O, RT_I, Z_TIP, Z_TTOP = 0.40, 0.30, 1.15, 3.6       # thimble outer / inner radius, tip z, top z
R_SH, T_SH, Z_SH0, Z_SH1 = 0.66, 0.05, 0.95, 2.55       # protection tube
R_HEAT, Z_HEAT0 = 0.11, 1.45
SLOTS = [(1.05, 1.25), (1.45, 1.65), (1.85, 2.05), (2.25, 2.40)]   # z ranges of the slot rows in the tube

if __name__ == "__main__":
    from pixel_render import *
    from mathutils import Vector, Matrix
    import bmesh
    MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"

    def half_rev(name, outer, inner, m, seg=28, cap=True):
        """surface of revolution about Z over angles 0..pi (y >= 0). outer/inner: lists of (z, r), same length."""
        bm = bmesh.new(); ang = [math.pi * i / seg for i in range(seg + 1)]
        O = [[bm.verts.new((max(r, 1e-3) * math.cos(a), max(r, 1e-3) * math.sin(a), z)) for a in ang] for z, r in outer]
        I = [[bm.verts.new((max(r, 1e-3) * math.cos(a), max(r, 1e-3) * math.sin(a), z)) for a in ang] for z, r in inner]
        n = len(outer)
        for k in range(n - 1):
            for i in range(seg):
                bm.faces.new((O[k][i], O[k][i + 1], O[k + 1][i + 1], O[k + 1][i]))
                bm.faces.new((I[k][i + 1], I[k][i], I[k + 1][i], I[k + 1][i + 1]))
            for e in (0, seg): bm.faces.new((O[k][e], I[k][e], I[k + 1][e], O[k + 1][e]))
        if cap:
            for k in (0, n - 1):
                for i in range(seg): bm.faces.new((O[k][i], O[k][i + 1], I[k][i + 1], I[k][i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return mesh_obj(name, bm, m)

    def band(name, z0, z1, ro, ri, m, seg=28):
        return half_rev(name, [(z1, ro), (z0, ro)], [(z1, ri), (z0, ri)], m, seg)

    sc = setup_scene(light="STUDIO")
    M = dict(pipe=mat("pipe", (0.56, 0.52, 0.52)), inner=mat("inner", (0.30, 0.27, 0.28)), tube=mat("tube", (0.70, 0.68, 0.66)),
             zr=mat("zr", (0.93, 0.88, 0.74)), pt=mat("pt", (0.30, 0.31, 0.38)), heat=mat("heat", (1.0, 0.42, 0.10)),
             body=mat("body", (0.74, 0.74, 0.78)), hexm=mat("hex", (0.42, 0.44, 0.50)), pack=mat("pack", (0.82, 0.80, 0.76)),
             grom=mat("grom", (0.16, 0.16, 0.18)), wire=mat("wire", (0.10, 0.10, 0.12)), cu=mat("cu", (0.85, 0.50, 0.25)),
             boss=mat("boss", (0.40, 0.38, 0.40)))
    # exhaust pipe (back half, along X): build as revolution about Z then rotate to X
    def pipe_part(name, x0, x1, a0, rr, th, m):
        """half pipe along X between x0..x1 over angles a0..pi-?: angle measured from the top (z+) toward the back (y+)."""
        bm = bmesh.new(); seg = 40; ang = [a0 + (math.pi - a0) * i / seg for i in range(seg + 1)]
        O = [[bm.verts.new((x, rr * math.sin(a), rr * math.cos(a))) for a in ang] for x in (x0, x1)]
        I = [[bm.verts.new((x, (rr - th) * math.sin(a), (rr - th) * math.cos(a))) for a in ang] for x in (x0, x1)]
        for i in range(seg):
            bm.faces.new((O[0][i], O[0][i + 1], O[1][i + 1], O[1][i])); bm.faces.new((I[0][i + 1], I[0][i], I[1][i], I[1][i + 1]))
            bm.faces.new((O[0][i + 1], O[0][i], I[0][i], I[0][i + 1])); bm.faces.new((O[1][i], O[1][i + 1], I[1][i + 1], I[1][i]))
        for e in (0, seg): bm.faces.new((O[0][e], I[0][e], I[1][e], O[1][e]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj(name, bm, m)
    HOLE = 0.97
    pipe_part("pipe_l", -XP, -HOLE, 0.0, RPIPE, TPIPE, M["pipe"]); pipe_part("pipe_r", HOLE, XP, 0.0, RPIPE, TPIPE, M["pipe"])
    pipe_part("pipe_m", -HOLE, HOLE, math.asin(HOLE / RPIPE), RPIPE, TPIPE, M["pipe"])
    # weld boss on top of the pipe + hex + body + grommet + cable (all half shells)
    band("boss", RPIPE - 0.05, 3.1, 0.95, 0.62, M["boss"])
    band("hex", 3.1, 3.9, 1.12, 0.62, M["hexm"], seg=3)            # seg=3 over 180 deg = hexagon half
    band("body", 3.9, 6.0, 0.72, 0.58, M["body"])
    band("grom", 6.0, 6.7, 0.52, 0.18, M["grom"])
    band("cable", 6.7, 10.5, 0.24, 0.0, M["wire"], seg=10)
    band("pack", 2.75, 3.55, 0.62, RT_O, M["pack"])               # talc / seal packing around the thimble
    # zirconia thimble: closed tip (rounded), open at the top
    tipo = [(Z_TIP + 0.40 * (1 - math.cos(a)), RT_O * math.sin(a)) for a in [math.pi / 2 * k / 6 for k in range(7)]]
    outer = [(Z_TTOP, RT_O + 0.06), (Z_TTOP - 0.25, RT_O + 0.06), (Z_TTOP - 0.27, RT_O)] + [(z, r) for z, r in reversed(tipo)]
    zi0 = Z_TIP + 0.10
    tipi = [(zi0 + 0.30 * (1 - math.cos(a)), RT_I * math.sin(a)) for a in [math.pi / 2 * k / 6 for k in range(7)]]
    inner = [(Z_TTOP, RT_I), (Z_TTOP - 0.25, RT_I), (Z_TTOP - 0.27, RT_I)] + [(z, r) for z, r in reversed(tipi)]
    half_rev("thimble", outer, inner, M["zr"], seg=28)
    # platinum electrodes (outer: tip -> 2.6, inner: tip -> 2.6); exaggerated thickness 0.02
    eo = [(2.6, RT_O + 0.022), (Z_TIP + 0.40, RT_O + 0.022)] + [(z, r + 0.022) for z, r in reversed(tipo)][1:]
    eo2 = [(2.6, RT_O + 0.002), (Z_TIP + 0.40, RT_O + 0.002)] + [(z, r + 0.002) for z, r in reversed(tipo)][1:]
    eo = [(z - (0.022 if r < 0.03 else 0), r) for z, r in eo]
    half_rev("el_out", eo, eo2, M["pt"], seg=28)
    ei = [(2.6, RT_I - 0.002), (zi0 + 0.30, RT_I - 0.002)] + [(z, max(r - 0.002, 0)) for z, r in reversed(tipi)][1:]
    ei2 = [(2.6, RT_I - 0.024), (zi0 + 0.30, RT_I - 0.024)] + [(z + (0.022 if r < 0.03 else 0), max(r - 0.024, 0)) for z, r in reversed(tipi)][1:]
    half_rev("el_in", ei, ei2, M["pt"], seg=28)
    # heater rod (full cylinder, centred) + its two wires + signal wire
    heater = cyl("heater", R_HEAT, 5.5 - Z_HEAT0, (0, 0, (5.5 + Z_HEAT0) / 2), M["heat"], seg=14)
    heat_tip = sphere("heater_tip", (0, 0, Z_HEAT0), R_HEAT, M["heat"])
    for nm, x, mm in (("w_sig", 0.42, "cu"), ("w_h1", -0.12, "wire"), ("w_h2", 0.12, "wire")):
        cyl(nm, 0.035, 6.6 - (3.6 if nm == "w_sig" else 5.5), (x, 0.15, (6.6 + (3.6 if nm == "w_sig" else 5.5)) / 2), M[mm], seg=6)
    # protection tube with slot rows: solid bands between the slots + bottom cap with a hole
    zs = [Z_SH0] + [v for s in SLOTS for v in s] + [Z_SH1]
    for k in range(0, len(zs), 2):
        band(f"tube{k}", zs[k], zs[k + 1], R_SH, R_SH - T_SH, M["tube"])
    for i, (a, b) in enumerate(SLOTS):          # posts between the slots so the tube reads as one part
        for ang in (0.35, 1.2, 1.95, 2.8):
            box(f"post{i}{ang}", (0.10, 0.06, b - a), (R_SH * math.cos(ang) * 0.96, R_SH * math.sin(ang) * 0.96, (a + b) / 2), M["tube"],
                rot=(0, 0, ang))
    half_rev("tube_cap", [(Z_SH0 + 0.03, R_SH), (Z_SH0 - 0.03, R_SH)], [(Z_SH0 + 0.03, 0.18), (Z_SH0 - 0.03, 0.18)], M["tube"])

    cam = make_camera(50)
    def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
    V = Vector
    TIP = V((0, 0, 1.75))
    KEYS_MAIN = [
        (0.0, TIP + V((1.3, -9.6, 1.1)), TIP + V((0.05, 0, 0.0)), 50),
        (1.5, TIP + V((1.3, -9.6, 1.1)), TIP + V((0.05, 0, 0.0)), 50),
        (5.0, TIP + V((1.0, -9.0, 0.9)), TIP + V((0.05, 0, 0.0)), 50),
        (5.9, V((-9.0, -24.0, 9.5)), V((0, 0, 3.6)), 50),
        (7.6, V((-8.4, -24.6, 9.0)), V((0, 0, 3.6)), 50),
        (8.4, V((0.55, -3.5, 2.15)), V((0.40, 0, 1.95)), 50),
        (10.6, V((0.52, -3.5, 2.05)), V((0.40, 0, 1.90)), 50),
        (12.8, V((0.50, -3.5, 2.00)), V((0.40, 0, 1.88)), 50),
        (13.5, V((5.0, -13.0, 5.5)), V((0, 0, 2.4)), 50),
        (14.6, V((5.4, -12.6, 5.2)), V((0, 0, 2.4)), 50),
        (15.3, V((0.0, -25.0, 2.4)), V((0, 0, 2.6)), 50),
        (17.0, V((0.0, -25.5, 2.4)), V((0, 0, 2.6)), 50),
        (18.65, TIP + V((0.5, -4.6, 0.4)), TIP + V((0.1, 0, 0.0)), 50),
    ]
    KEYS_XRAY = [(0.0, V((0.0, -30.0, 2.0)), V((0, 0, 2.0)), 50), (99, V((0.0, -30.0, 2.0)), V((0, 0, 2.0)), 50)]
    KEYS = KEYS_XRAY if MODE == "xray" else KEYS_MAIN
    def cam_state(t):
        for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0) if t1 > t0 else 1
                k = k ** 2 if t0 >= 17.0 else smooth(k)
                aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0 + (l1 - l0) * k); return
        t0, p0, g0, l0 = KEYS[-1]; aim(cam, p0, g0, l0)

    def set_state(t):
        cam_state(t)
        g = 0.85 + 0.15 * math.sin(t * 9.0)            # heater glow flicker (hot, always on)
        M["heat"].diffuse_color = (1.0, 0.30 + 0.18 * g, 0.06, 1)

    def cam_data():
        bpy.context.view_layer.update()
        Mi = cam.matrix_world.inverted()
        return dict(Mi=[list(r) for r in Mi], th=12.0 / cam.data.lens)

    if MODE == "stills":
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
        for t in (0.0, 6.5, 9.5, 14.0, 16.0, 18.6):
            render_frame(f"{out}/still_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        set_state(9.5); d = cam_data(); pp = Vector((0.35, 0.0, 1.9)); q = proj(cam, pp)
        Mi = Matrix(d["Mi"]); c = Mi @ pp
        print("proj", q[:2], "mine", (W / 2 + (c.x / -c.z) / d["th"] * H / 2, H / 2 - (c.y / -c.z) / d["th"] * H / 2))
        sys.exit()
    f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]; os.makedirs(out, exist_ok=True)
    data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            render_frame(f"{out}/f{f:04d}.png", lambda tt: set_state(0.0) or cam_state(0.0), t, 1 / FPS, 1); continue
        render_frame(f"{out}/f{f:04d}.png", set_state, t, 1 / FPS, 1)
        data[f] = dict(t=t, cam=cam_data())
    if data: json.dump(data, open(f"{out}/data_{MODE}_{f0:04d}.json", "w"))
