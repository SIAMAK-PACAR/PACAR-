"""PACAR Tuning Truth: straight pipe & the backpressure myth.
Two half-cut exhausts along +X, camera on the -Y side (front halves removed):
  TOP (z=+1.15): stock-size pipe r=0.25 -> catalytic converter -> pipe -> straight-through muffler -> tailpipe
  BOTTOM (z=-1.15): oversized straight pipe r=0.36 (area x2.07), no cat, no muffler
Same engine, same pulses, same mass flow: gas speed = flow / area, so the big pipe's gas moves at 0.48x.
In the cat the frontal area is larger (minus the channel walls), so gas slows there too (honest).
Particles are moved directly in the render loop (no keyframes).
usage: python3 straightpipe_scene.py <samples> <percent> <frame_start> <frame_end>"""
import bpy, math, sys, time, json, random
from mathutils import Vector

SAMPLES, PCT, F0, F1 = [int(v) for v in sys.argv[-4:]]
FPS, N = 24, 312
DUR = N / FPS
OUTD = "/home/claude/blender/straightpipe"
import os; os.makedirs(f"{OUTD}/frames", exist_ok=True)

ZT, ZB = 1.15, -1.15
RS, RB = 0.25, 0.36           # inner radii: stock, oversized
CAT0, CAT1, RC = 2.6, 4.0, 0.5
MUF0, MUF1, RM = 5.4, 7.6, 0.55
XEND = 9.6

# ---------------- time warp: slow motion 5.0-8.5 s ----------------
def rate(t):
    segs = [(0, 1.0), (4.7, 1.0), (5.1, 0.28), (8.3, 0.28), (8.7, 1.0), (DUR + 1, 1.0)]
    for (a, ra), (b, rb) in zip(segs, segs[1:]):
        if a <= t < b: return ra + (rb - ra) * (t - a) / (b - a)
    return 1.0
_DT = 1 / 480; _TAU = [0.0]
for _i in range(int((DUR + 2) / _DT)): _TAU.append(_TAU[-1] + rate((_i + 0.5) * _DT) * _DT)
def tau(t):
    x = t / _DT; i = min(int(x), len(_TAU) - 2); return _TAU[i] + (_TAU[i + 1] - _TAU[i]) * (x - i)

V0 = 3.2                     # sim units / s in the stock pipe
PULSE = 0.55                 # one exhaust pulse every 0.42 sim-s (visual, slowed)
def v_stock(x):
    if CAT0 <= x < CAT1: return V0 * (RS / RC) ** 2 / 0.8      # cat: 80 % open frontal area
    if CAT0 - 0.3 <= x < CAT0: k = (x - (CAT0 - 0.3)) / 0.3; return V0 * (1 - 0.7 * k)
    if CAT1 <= x < CAT1 + 0.3: k = (x - CAT1) / 0.3; return V0 * (0.3 + 0.7 * k)
    return V0
def v_big(x): return V0 * (RS / RB) ** 2
def pos_after(age, vf, x0=0.0):
    x = x0; dt = 0.01; a = 0.0
    while a < age and x < XEND + 1:
        x += vf(x) * dt; a += dt
    return x
# precompute x(age) tables
AG = [i * 0.01 for i in range(1200)]
def table(vf):
    xs = [0.0]; x = 0.0
    for _ in AG[1:]: x += vf(x) * 0.01; xs.append(x)
    return xs
XT_S, XT_B = table(v_stock), table(v_big)
def x_of(tab, age):
    i = age / 0.01
    if i >= len(tab) - 1: return 99
    j = int(i); return tab[j] + (tab[j + 1] - tab[j]) * (i - j)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"; sc.view_settings.exposure = -0.3

def mat(name, color, metal=0.0, rough=0.4, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    return m, b
steel, _ = mat("steel", (0.80, 0.80, 0.82), 1.0, 0.18)
heat_m, _ = mat("heat", (0.62, 0.50, 0.55), 1.0, 0.22)        # stainless with heat tint (bluish-purple bronze)
alu, _ = mat("alu", (0.30, 0.31, 0.33), 1.0, 0.38)
cutface, _ = mat("cutface", (0.9, 0.9, 0.92), 1.0, 0.12)
packing, _ = mat("packing", (0.55, 0.50, 0.42), 0.0, 0.95)
floor, _ = mat("floor", (0.004, 0.003, 0.006), 0.0, 0.6)

# cat substrate: channel walls as fine bands
cat_m = bpy.data.materials.new("cat"); cat_m.use_nodes = True
nt = cat_m.node_tree; cb = nt.nodes["Principled BSDF"]
wave = nt.nodes.new("ShaderNodeTexWave"); wave.inputs["Scale"].default_value = 16; wave.bands_direction = "Z"
wave.inputs["Distortion"].default_value = 0; wave.wave_profile = "SAW"
tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (0.06, 0.05, 0.05, 1)
ramp.color_ramp.elements[1].position = 0.18; ramp.color_ramp.elements[1].color = (0.5, 0.47, 0.42, 1)
nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], cb.inputs["Base Color"])
cb.inputs["Roughness"].default_value = 0.75

# gas particle material: colour/strength from object colour (Object Info)
gas = bpy.data.materials.new("gas"); gas.use_nodes = True; gn = gas.node_tree
for n_ in list(gn.nodes): gn.nodes.remove(n_)
oi = gn.nodes.new("ShaderNodeObjectInfo"); em = gn.nodes.new("ShaderNodeEmission"); out = gn.nodes.new("ShaderNodeOutputMaterial")
sep = gn.nodes.new("ShaderNodeSeparateColor"); mul = gn.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 14.0
gn.links.new(oi.outputs["Color"], em.inputs["Color"]); gn.links.new(oi.outputs["Alpha"], mul.inputs[0])
gn.links.new(mul.outputs[0], em.inputs["Strength"]); gn.links.new(em.outputs[0], out.inputs["Surface"])

def finish(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    if smooth:
        try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        except Exception: bpy.ops.object.shade_smooth()
    o.select_set(False); return o
def boolean(target, cutter, op="DIFFERENCE"):
    m = target.modifiers.new("b", "BOOLEAN"); m.object = cutter; m.operation = op; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = target; bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter)
def cyl_x(r, x0, x1, z, v=72):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=x1 - x0, location=((x0 + x1) / 2, 0, z), rotation=(0, math.pi / 2, 0))
    return bpy.context.object
def box(loc, scale):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = scale
    bpy.ops.object.transform_apply(scale=True); return o
def cut_front(o, y=0.0): boolean(o, box((0, y - 10, 0), (60, 20, 60)))
def tube(x0, x1, z, r, th=0.035, m=None):
    o = cyl_x(r + th, x0, x1, z); boolean(o, cyl_x(r, x0 - 0.1, x1 + 0.1, z)); cut_front(o); return finish(o, m or heat_m)
def cone_x(x0, x1, z, r0, r1, th=0.035):
    bpy.ops.mesh.primitive_cone_add(vertices=72, radius1=r0 + th, radius2=r1 + th, depth=x1 - x0, location=((x0 + x1) / 2, 0, z), rotation=(0, math.pi / 2, 0))
    o = bpy.context.object
    bpy.ops.mesh.primitive_cone_add(vertices=72, radius1=r0, radius2=r1, depth=x1 - x0 + 0.002, location=((x0 + x1) / 2, 0, z), rotation=(0, math.pi / 2, 0))
    boolean(o, bpy.context.object); cut_front(o); return finish(o, heat_m)
def flange(x, z, r):
    o = cyl_x(r + 0.12, x - 0.04, x + 0.04, z); boolean(o, cyl_x(r, x - 0.2, x + 0.2, z)); cut_front(o); finish(o, steel)

# ---------------- engine side: cylinder-head block with two exhaust ports ----------------
for z, r in ((ZT, RS), (ZB, RS)):
    hd = box((-0.75, 0.0, z), (1.5, 1.4, 1.15))
    port = cyl_x(r, -1.0, 0.1, z); boolean(hd, port)
    cut_front(hd); finish(hd, alu, False)
    flange(0.03, z, r)
# exhaust valve heads visible in the ports
for z in (ZT, ZB):
    v = cyl_x(0.2, -1.42, -1.38, z); cut_front(v); finish(v, steel)

# ---------------- TOP: stock system ----------------
tube(0.0, CAT0 - 0.3, ZT, RS)
cone_x(CAT0 - 0.3, CAT0, ZT, RS, RC); tube(CAT0, CAT1, ZT, RC); cone_x(CAT1, CAT1 + 0.3, ZT, RC, RS)
sub = cyl_x(RC - 0.005, CAT0 + 0.02, CAT1 - 0.02, ZT); cut_front(sub, 0.03); finish(sub, cat_m, False)
tube(CAT1 + 0.3, MUF0 - 0.25, ZT, RS)
cone_x(MUF0 - 0.25, MUF0, ZT, RS, RM); tube(MUF0, MUF1, ZT, RM); cone_x(MUF1, MUF1 + 0.25, ZT, RM, RS)
core = cyl_x(RS + 0.02, MUF0 - 0.25, MUF1 + 0.25, ZT); boolean(core, cyl_x(RS, MUF0 - 0.4, MUF1 + 0.4, ZT))
for i in range(14):                               # perforations (only the back half survives the cut)
    for a in (-60, -20, 20, 60):
        x = MUF0 + 0.12 + i * 0.145; zz = ZT + (RS + 0.01) * math.sin(math.radians(a)); yy = (RS + 0.01) * math.cos(math.radians(a))
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.035, depth=0.2, location=(x, yy, zz), rotation=(math.radians(90 - a), 0, 0) if False else (0, 0, 0))
        h = bpy.context.object; h.rotation_euler = Vector((0, yy, zz - ZT)).to_track_quat("Z", "X").to_euler(); boolean(core, h)
cut_front(core); finish(core, steel)
pk = cyl_x(RM - 0.01, MUF0 + 0.02, MUF1 - 0.02, ZT); boolean(pk, cyl_x(RS + 0.03, MUF0 - 0.2, MUF1 + 0.2, ZT)); cut_front(pk, 0.02); finish(pk, packing, False)
tube(MUF1 + 0.25, XEND, ZT, RS)
# hangers / clamps for realism
for x in (1.4, 4.75, 8.6):
    c = cyl_x(RS + 0.07, x - 0.05, x + 0.05, ZT); boolean(c, cyl_x(RS + 0.035, x - 0.2, x + 0.2, ZT)); cut_front(c); finish(c, steel)

# ---------------- BOTTOM: oversized straight pipe ----------------
cone_x(0.0, 0.35, ZB, RS, RB); tube(0.35, XEND, ZB, RB)
for x in (1.4, 4.75, 8.6):
    c = cyl_x(RB + 0.07, x - 0.05, x + 0.05, ZB); boolean(c, cyl_x(RB + 0.035, x - 0.2, x + 0.2, ZB)); cut_front(c); finish(c, steel)

bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -2.4)); finish(bpy.context.object, floor, False)

# ---------------- gas particles ----------------
random.seed(5)
PER = 12
base_mesh = None
pool = {"T": [], "B": []}
for key in pool:
    for i in range(PER * 26):
        if base_mesh is None:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.032); o = bpy.context.object; finish(o, gas); base_mesh = o.data
        else:
            o = bpy.data.objects.new(f"g{key}{i}", base_mesh); sc.collection.objects.link(o)
        o.visible_shadow = False
        o.scale = (0.001,) * 3
        pool[key].append(o)
# random per-particle offsets inside a pulse
OFFS = [(random.gauss(0, 0.09), random.uniform(0, 1), random.uniform(0, 2 * math.pi)) for _ in range(PER)]
glow_l = {}
for key, z in (("T", ZT), ("B", ZB)):
    ls = []
    for k in range(3):
        bpy.ops.object.light_add(type="POINT", location=(0, -0.05, z)); l = bpy.context.object
        l.data.color = (1.0, 0.45, 0.12); l.data.shadow_soft_size = 0.2; l.data.energy = 0; ls.append(l)
    glow_l[key] = ls

def gas_color(heat):          # hot orange-white -> cooler orange-red
    return (1.0, 0.25 + 0.45 * heat, 0.05 + 0.25 * heat ** 2)
def place_particles(t):
    T = tau(t)
    for key, tab, z, rr in (("T", XT_S, ZT, RS), ("B", XT_B, ZB, RB)):
        objs = pool[key]; used = 0; pulse_x = []
        kmax = int(T / PULSE)
        for k in range(kmax, max(-1, kmax - 26), -1):
            age = T - k * PULSE
            if age < 0: continue
            for j, (dx, rf, ang) in enumerate(OFFS):
                a2 = age + dx * 0.12
                if a2 < 0: continue
                x = x_of(tab, a2) + dx * (0.35 if key == "T" else 0.6) * min(1, a2 / 0.6)
                if x < -0.9 or x > XEND + 0.3: continue
                r_here = rr
                if key == "T":
                    if CAT0 <= x < CAT1: r_here = RC - 0.06
                    elif MUF0 <= x < MUF1: r_here = RS
                r_here -= 0.06
                rad = r_here * math.sqrt(rf)
                yy, zz = rad * math.cos(ang), rad * math.sin(ang)
                if key == "T" and CAT0 + 0.02 <= x < CAT1 - 0.02: yy = -abs(yy) - 0.05      # in front of the cut substrate
                heat = max(0.0, 1 - a2 / (3.2 if key == "T" else 4.5))
                fade = min(1, (XEND + 0.3 - x) / 0.6)
                o = objs[used]; used += 1
                o.location = (x, yy, z + zz)
                s = 1.0 + 0.5 * heat
                o.scale = (s, s, s)
                o.color = (*gas_color(heat), (0.35 + 0.65 * heat) * fade)
            if 0 < x_of(tab, age) < XEND: pulse_x.append(x_of(tab, age))
        for o in objs[used:]: o.scale = (0.001,) * 3
        for i, l in enumerate(glow_l[key]):
            if i < len(pulse_x):
                l.location = (pulse_x[i], -0.15, z); l.data.energy = 22
            else: l.data.energy = 0

# ---------------- world, lights ----------------
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.006, 0.003, 0.012, 1)
def light(loc, energy, color, size, tgt=(4.5, 0, 0)):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return l
light((3.0, -8.0, 7.0), 700, (1.0, 0.95, 0.92), 5.0)          # key
light((-3.0, 6.0, 5.0), 1800, (0.55, 0.25, 1.0), 3.0)          # purple rim
light((12.0, 4.0, 3.0), 900, (1.0, 0.42, 0.1), 3.0)          # orange rim
light((4.5, -4.0, -3.5), 500, (0.5, 0.3, 1.0), 6.0)            # purple underfill
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 35; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0

def smooth(a): a = max(0.0, min(1.0, a)); return a * a * (3 - 2 * a)
def cam_at(t):
    # 0-2 s: macro at the ports (top pipe), pulses blasting out; 2-4.5 s pull back to the 3/4 reveal of both pipes;
    # 4.5-8.7 s slow slide along the pipes during slow motion; 8.7-13 s settle wide with a slow orbit
    A_loc, A_tgt = Vector((-0.6, -1.5, ZT + 0.8)), Vector((2.5, 0, ZT - 0.1))
    B_loc, B_tgt = Vector((-3.2, -5.0, 3.4)), Vector((4.2, 0, -0.3))
    C_loc, C_tgt = Vector((0.4, -5.6, 2.6)), Vector((6.0, 0, -0.2))
    D_loc, D_tgt = Vector((-2.4, -7.0, 3.2)), Vector((4.6, 0, -0.2))
    if t < 1.6:
        k = t / 1.6; return A_loc + Vector((0.5 * k, -0.4 * k, 0)), A_tgt + Vector((0.7 * k, 0, 0))
    A_loc2, A_tgt2 = A_loc + Vector((0.5, -0.4, 0)), A_tgt + Vector((0.7, 0, 0))
    if t < 4.4:
        k = smooth((t - 1.6) / 2.8); return A_loc2.lerp(B_loc, k), A_tgt2.lerp(B_tgt, k)
    if t < 8.7:
        k = smooth((t - 4.4) / 4.3); return B_loc.lerp(C_loc, k), B_tgt.lerp(C_tgt, k)
    k = smooth((t - 8.7) / 4.3); return C_loc.lerp(D_loc, k), C_tgt.lerp(D_tgt, k)

from bpy_extras.object_utils import world_to_camera_view
pts = {"port": (-0.3, 0, ZT + 0.05), "cat": (3.3, 0, ZT + RC), "muffler": (6.5, 0, ZT + RM), "stockpipe": (1.2, 0, ZT + RS),
       "bigpipe": (2.0, 0, ZB - RB), "tail_t": (9.0, 0, ZT), "tail_b": (9.0, 0, ZB), "mid_t": (1.3, 0, ZT), "mid_b": (1.3, 0, ZB)}
proj = []
for f in range(1, N + 1):
    t = (f - 1) / FPS; loc, tgt = cam_at(t)
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (tgt - loc).length
    bpy.context.view_layer.update()
    row = {}
    for n_, p in pts.items():
        v = world_to_camera_view(sc, cam, Vector(p)); row[n_] = [round(v.x, 4), round(1 - v.y, 4)]
    row["tau"] = round(tau(t), 4); proj.append(row)
if F0 == 1: json.dump(dict(proj=proj, pulse=PULSE, xs=XT_S[:800:5], xb=XT_B[:800:5]), open(f"{OUTD}/proj.json", "w"))

sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
for f in range(F0, F1 + 1):
    t = (f - 1) / FPS; loc, tgt = cam_at(t)
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (tgt - loc).length
    place_particles(t)
    sc.frame_current = f
    sc.render.filepath = f"{OUTD}/frames/f{f:04d}.jpg"
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"frame {f} {time.time() - t0:.1f}s", flush=True)
