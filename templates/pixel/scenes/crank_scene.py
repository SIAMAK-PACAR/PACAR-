"""PACAR PIXEL scene: crankshaft + counterweights of an inline-4 (2026-12-22, ENGINE PARTS, copper/teal).
Units: 1 = 100 mm. Stroke 92.8, rod 144, bore 82.5 (EA888-class numbers), spacing 92. Crank axis = X, cylinders vertical.
Flat-plane crank: pins 1+4 at 0 deg, 2+3 at 180 deg; firing order 1-3-4-2 (asserted). Crank parented to one empty.
Close views (t < CUT1) hide cylinder 1's front web, nose and pulley so pin, rod and counterweight read; wide views hide liner/head.
usage: python3 crank_scene.py main|xray <f0> <f1> <out>   |   python3 crank_scene.py stills <out>
"""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MODE = sys.argv[-4] if len(sys.argv) >= 5 and sys.argv[-4] in ("main", "xray") else "stills"
FPS = 24
R, L, CH, BORE, SP = 0.464, 1.44, 0.31, 0.825, 0.92
RB = BORE / 2; DECK = R + L + CH + 0.006; HEAD0 = DECK + 0.075
CUT1, NOWT0, NOWT1, OIL0 = 7.4, 11.4, 13.0, 9.4
END = 16.2
SEGS = [(0.0, 1.5, 0), (1.5, 3.6, 112.5), (3.6, 7.4, 225), (7.4, 11.4, 450), (11.4, 13.0, 900), (13.0, 14.2, 18000), (14.2, END, None)]
F0, F1 = 18000.0, 36000.0
def rate(t):
    for a, b, w in SEGS:
        if a <= t < b: return w if w is not None else F0 + (F1 - F0) * (t - a) / (b - a)
    return F1
def integ(t):
    s = 0.0
    for a, b, w in SEGS:
        if t <= a: break
        e = min(t, b)
        s += F0 * (e - a) + (F1 - F0) * (e - a) ** 2 / (2 * (b - a)) if w is None else w * (e - a)
    return s
def crank(t): return 28.0 + integ(t)                      # frozen 28 deg after cylinder 1's firing TDC during the hook
CYLS = [dict(num=k + 1, x=(k - 1.5) * SP, phi=p) for k, p in enumerate((0.0, 180.0, 180.0, 0.0))]
FT = {1: 0.0, 3: 180.0, 4: 360.0, 2: 540.0}
for c in CYLS:
    c["F"] = FT[c["num"]]; assert abs((c["F"] + c["phi"]) % 360) < 1e-6
assert [c["num"] for c in sorted(CYLS, key=lambda c: c["F"])] == [1, 3, 4, 2]
def phase(c, a): return (a - c["F"]) % 720
def piston_s(c, a):
    g = math.radians(a + c["phi"]); return R * math.cos(g) + math.sqrt(L * L - (R * math.sin(g)) ** 2)
def dirv(c, a): g = math.radians(a + c["phi"]); return (-math.sin(g), math.cos(g))
MAINX = [(k - 2) * SP for k in range(5)]
def pull_kg(rpm, m=1.0): return m * (R * 0.1) * (rpm * math.pi / 30) ** 2 / 9.80665   # force of m kg on the crankpin circle, in kgf

if __name__ == "__main__" or os.environ.get("CRANK_BUILD"):
    from pixel_render import *
    from scipy.spatial import ConvexHull
    sc = setup_scene(light="STUDIO")
    M = {k: mat(k, v) for k, v in dict(
        piston=(0.86, 0.86, 0.84), ring=(0.10, 0.10, 0.12), rod=(0.30, 0.56, 0.60), rodc=(0.22, 0.42, 0.46), pin=(0.95, 0.96, 0.98),
        web=(0.50, 0.56, 0.58), cw=(0.90, 0.42, 0.16), main=(0.74, 0.78, 0.80), cap=(0.13, 0.30, 0.33), shell=(0.98, 0.80, 0.34),
        liner=(0.44, 0.50, 0.50), jacket=(0.10, 0.50, 0.50), head=(0.36, 0.50, 0.50), plug=(0.92, 0.92, 0.96), fly=(0.24, 0.30, 0.32),
        dark=(0.12, 0.16, 0.18), mark=(0.98, 0.85, 0.3)).items()}
    def extrude_yz(name, pts, x0, x1, m):
        bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in pts]; b = [bm.verts.new((x1, y, z)) for y, z in pts]
        bm.faces.new(a[::-1]); bm.faces.new(b); n = len(pts)
        for i in range(n): j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj(name, bm, m)
    root = bpy.data.objects.new("crankE", None); sc.collection.objects.link(root)
    def par(o, p=root): o.parent = p; return o
    circ = lambda y, z, r, n=32: [(y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    pts = circ(0, R, 0.29) + circ(0, 0, 0.33); WEB = [pts[i] for i in ConvexHull(pts).vertices]
    a0, a1 = -162, -18                                    # counterweight fan, opposite the pin (pin = +Z)
    FAN = [(0.33 * math.cos(math.radians(a)), 0.33 * math.sin(math.radians(a))) for a in range(a1, a0 - 1, -9)] + \
          [(0.76 * math.cos(math.radians(a)), 0.76 * math.sin(math.radians(a))) for a in range(a0, a1 + 1, 6)]
    FRONT1, CWS, LINER, WIDEONLY, REST = [], [], [], [], []
    cyls = {}
    for c in CYLS:
        g = math.radians(c["phi"]); n = c["num"]
        e = bpy.data.objects.new(f"thr{n}", None); sc.collection.objects.link(e); par(e); e.location = (c["x"], 0, 0); e.rotation_euler = (g, 0, 0)
        par(cyl(f"pin{n}", 0.235, 0.30, (0, 0, R), M["pin"], axis="X", seg=24), e)
        for s in (-1, 1):
            xa, xb = sorted((s * 0.135, s * 0.265))
            if s == -1 and n > 1: REST.append(bpy.data.objects[f"pin{n}"])
            w = par(extrude_yz(f"web{n}{s}", WEB, xa, xb, M["web"]), e); k = par(extrude_yz(f"cw{n}{s}", FAN, xa - 0.012, xb + 0.012, M["cw"]), e)
            CWS.append(k)
            if n > 1: REST += [w, k]
            if n == 1 and s == -1: FRONT1 += [w, k]
        rodE = bpy.data.objects.new(f"rod{n}", None); sc.collection.objects.link(rodE)
        for nm, r, d, m in (("big", 0.335, 0.20, "rod"), ("shl", 0.262, 0.205, "shell"), ("pn", 0.235, 0.21, "pin")):
            par(cyl(f"{nm}{n}", r, d, (0, 0, 0), M[m], axis="X", seg=24), rodE)
        par(extrude_yz(f"shank{n}", [(-0.12, 0.27), (0.12, 0.27), (0.07, L - 0.12), (-0.07, L - 0.12)], -0.06, 0.06, M["rod"]), rodE)
        par(extrude_yz(f"shk{n}", [(-0.06, 0.34), (0.06, 0.34), (0.03, L - 0.22), (-0.03, L - 0.22)], -0.07, 0.07, M["rodc"]), rodE)
        for s in (-1, 1): par(cyl(f"bolt{n}{s}", 0.035, 0.36, (-0.07, s * 0.29, 0), M["pin"], seg=8), rodE)
        par(cyl(f"small{n}", 0.16, 0.16, (0, 0, L), M["rod"], axis="X", seg=20), rodE)
        par(cyl(f"wp{n}", 0.10, 0.18, (0, 0, L), M["pin"], axis="X", seg=16), rodE)
        pe = bpy.data.objects.new(f"pis{n}", None); sc.collection.objects.link(pe)
        for nm, r, z0, z1, m in (("crown", RB - 0.008, 0.13, CH, "piston"), ("r1", RB - 0.002, 0.23, 0.255, "ring"), ("r2", RB - 0.002, 0.165, 0.19, "ring")):
            par(cyl(f"{nm}{n}", r, z1 - z0, (0, 0, (z0 + z1) / 2), M[m], seg=28), pe)
        o = par(half_tube(f"skirt{n}", RB - 0.07, RB - 0.008, 0.33, m=M["piston"]), pe); o.location = (0, 0, -0.035)   # front half open: the rod shows
        o = par(half_tube(f"skirtb{n}", RB - 0.07, RB - 0.008, 0.33, m=M["piston"], keep="-X"), pe); o.location = (0, 0, -0.035); WIDEONLY.append(o)
        cyls[n] = (rodE, pe)
    for i, x in enumerate(MAINX):
        o = par(cyl(f"main{i}", 0.29, 0.40, (x, 0, 0), M["main"], axis="X", seg=24))
        sh = half_tube(f"mshell{i}", 0.295, 0.335, 0.24, m=M["shell"]); sh.rotation_euler = (0, math.pi / 2, 0); sh.location = (x, 0, 0)
        m = mat(f"cap{i}", (0.13, 0.30, 0.33)); M[f"cap{i}"] = m
        cp = extrude_yz(f"mcap{i}", [(-0.50, 0.0), (-0.50, -0.42), (0.50, -0.42), (0.50, 0.0)] + [(0.335 * math.cos(math.radians(a)), 0.335 * math.sin(math.radians(a))) for a in range(0, -181, -15)], -0.11, 0.11, m)
        cp.location = (x, 0, 0)
        if i == 0: FRONT1 += [o, sh, cp]
        if i > 1: REST += [o, sh, cp]
    FRONT1.append(par(cyl("nose", 0.18, 0.5, (MAINX[0] - 0.40, 0, 0), M["main"], axis="X", seg=20)))
    FRONT1.append(par(cyl("pulley", 0.42, 0.14, (MAINX[0] - 0.50, 0, 0), M["dark"], axis="X", seg=28)))
    FRONT1.append(par(box("pmark", (0.03, 0.06, 0.22), (MAINX[0] - 0.58, 0, 0.27), M["mark"])))
    FLY = [par(cyl("fly", 1.05, 0.16, (MAINX[4] + 0.36, 0, 0), M["fly"], axis="X", seg=40)), par(cyl("flyr", 1.10, 0.08, (MAINX[4] + 0.38, 0, 0), M["web"], axis="X", seg=40))]
    x1 = CYLS[0]["x"]; LB = L - R + 0.12
    for nm, ri, ro, z0, z1, m in (("lin", RB, RB + 0.05, LB, DECK, "liner"), ("jac", RB + 0.05, RB + 0.14, LB + 0.25, DECK - 0.02, "jacket"), ("gsk", RB, RB + 0.14, DECK, HEAD0, "dark")):
        o = half_tube(nm, ri, ro, z1 - z0, m=M[m]); o.location = (x1, 0, (z0 + z1) / 2); LINER.append(o)
    LINER.append(box("head", (0.5, 2 * RB + 0.28, 0.30), (x1 + 0.25, 0, HEAD0 + 0.15), M["head"]))
    LINER.append(cyl("plug", 0.06, 0.30, (x1, 0, HEAD0 + 0.16), M["plug"], seg=10))

    cam = make_camera(50)
    def pose(a, t):
        root.rotation_euler = (math.radians(a), 0, 0)
        for c in CYLS:
            rodE, pe = cyls[c["num"]]; u = dirv(c, a); s = piston_s(c, a)
            p = Vector((c["x"], R * u[0], R * u[1])); d = Vector((c["x"], 0, s)) - p
            rodE.location = p; rodE.rotation_euler = (math.atan2(-d.y, d.z), 0, 0); pe.location = (c["x"], 0, s)
        close = MODE != "xray" and t < CUT1
        for o in FRONT1: o.hide_render = close
        for o in LINER: o.hide_render = not close
        for o in WIDEONLY + REST: o.hide_render = close
        for c in CYLS[1:]:                                 # close view: only cylinder 1's moving set
            for e in cyls[c["num"]]:
                for ch in e.children: ch.hide_render = close
        nw = MODE != "xray" and NOWT0 <= t < NOWT1
        for o in CWS:
            if not close: o.hide_render = nw
        for i in range(5):
            M[f"cap{i}"].diffuse_color = (0.95, 0.16, 0.10, 1) if nw else (0.13, 0.30, 0.33, 1)
        for o in FLY: o.hide_render = close
    def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
    V = Vector
    C1 = V((x1, 0, 0.0))
    # px per unit = 1000 / distance; crank centre at screen y = 240 + target_z * scale (cards live above y ~ 145)
    KEYS = [(0.0, C1 + V((-11.3, -1.2, 1.9)), C1 + V((0, 0, 0.97)), 50), (1.5, C1 + V((-11.3, -1.2, 1.9)), C1 + V((0, 0, 0.97)), 50),
            (3.4, C1 + V((-10.8, -1.2, 1.7)), C1 + V((0, 0, 0.92)), 50),
            (4.0, C1 + V((-8.7, -0.9, 0.9)), C1 + V((0, 0, 0.45)), 50), (7.39, C1 + V((-8.4, -0.9, 0.9)), C1 + V((0, 0, 0.45)), 50),
            (7.4, V((-11.7, -9.0, 7.2)), V((0.10, 0, 1.12)), 50), (9.0, V((-10.6, -10.8, 6.5)), V((0.15, 0, 1.12)), 50),
            (9.8, V((-1.9, -6.4, 2.2)), V((-0.72, 0, 0.42)), 50), (11.2, V((-1.4, -6.4, 2.0)), V((-0.72, 0, 0.42)), 50),
            (11.7, V((-9.8, -11.4, 5.6)), V((0.15, 0, 1.08)), 50), (13.0, V((-9.4, -11.7, 5.6)), V((0.15, 0, 1.08)), 50),
            (14.2, V((-10.1, -11.0, 6.6)), V((0.15, 0, 1.12)), 50), (END, V((-5.6, -4.0, 3.2)), V((-0.75, 0, 0.62)), 50)]
    def cam_state(t):
        if MODE == "xray": aim(cam, V((0, -20, 0.8)), V((0, 0, 0.8)), 50); return
        for (t0, p0, g0, l0), (t1, p1, g1, l1) in zip(KEYS, KEYS[1:]):
            if t0 <= t < t1:
                k = smooth((t - t0) / (t1 - t0)); aim(cam, p0.lerp(p1, k), g0.lerp(g1, k), l0); return
        aim(cam, *KEYS[-1][1:3], 50)
    def set_state(t): pose(crank(t), t); cam_state(t)
    def data_for(t):
        a = crank(t); d = dict(t=t, a=a, cyl={})
        q = lambda x, y, z: proj(cam, V((x, y, z)))[:2]
        for c in CYLS:
            u = dirv(c, a); s = piston_s(c, a); x = c["x"]; mx = x - SP / 2
            d["cyl"][c["num"]] = dict(p=phase(c, a), crown=q(x, 0, s + CH), cl=q(x, -RB + .05, s + CH), cr=q(x, RB - .05, s + CH), rl=q(x, -RB + .05, DECK + .05), rr=q(x, RB - .05, DECK + .05),
                up=q(x, 0, s + CH + 0.35), up2=q(x, 0, s + CH + 0.75), pin=q(x, R * u[0], R * u[1]), pout=q(x, (R + .60) * u[0], (R + .60) * u[1]), wp=q(x, 0, s),
                cw=q(x, -.55 * u[0], -.55 * u[1]), cout=q(x, -1.08 * u[0], -1.08 * u[1]), rodm=q(x, R * u[0] * .5, (R * u[1] + s) / 2),
                oil=[q(mx, 0, .85), q(mx, 0, .30), q(mx, 0, 0), q(x - .2, .55 * R * u[0], .55 * R * u[1]), q(x, R * u[0], R * u[1]), q(x, (R + .25) * u[0], (R + .25) * u[1])])
        d["main"] = [q(x, 0, 0) for x in MAINX]; d["mainlo"] = [q(x, 0, -0.42) for x in MAINX]; d["plug"] = q(x1, 0, HEAD0); d["fly"] = q(MAINX[4] + .36, 0, .9)
        return d

if __name__ == "__main__":
    out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
    if MODE == "stills":
        for t in (0.0, 2.6, 4.6, 6.4, 7.45, 8.8, 10.3, 12.4, 14.0, 16.1):
            render_frame(f"{out}/s_{t:05.2f}.png", set_state, t, 1 / FPS, 1)
        MODE = "xray"; render_frame(f"{out}/s_xray.png", set_state, 0.0, 1 / FPS, 1); sys.exit()
    f0, f1 = int(sys.argv[-3]), int(sys.argv[-2]); data = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        if MODE == "xray":
            def st(tt): pose(28 + tt * 18000.0, 0); cam_state(0)
            render_frame(f"{out}/f{f:04d}.png", st, t, 1 / FPS, 5); continue
        dpf = rate(t) / FPS; k = 1 if dpf < 25 else min(8, int(math.ceil(dpf / 25)) + 1)
        lo = next(a for a, b, w in SEGS if a <= t < b) if t < END else 0
        def st(tt, lo=lo): set_state(max(lo, tt))          # blur never crosses a cut
        render_frame(f"{out}/f{f:04d}.png", st, t, 1 / FPS, k)
        set_state(t); data[f] = data_for(t)
    if data: json.dump(data, open(f"{out}/data_main_{f0:04d}.json", "w"))
