"""PACAR Wednesday mechanism: shifting 2nd -> 3rd, the 3-4 synchronizer.
Mainshaft along X (to the wheels). 3rd gear (+X side) and 4th gear (-X side) spin FREE on the mainshaft and are
always meshed with the countershaft gears below (input side, clutch pressed = disconnected from the engine).
Hub is splined to the mainshaft. Sleeve rotates with the hub and slides along it (pushed by the fork).
Blocker ring rotates with the hub (keyed). Its inner cone rubs on 3rd gear's cone -> input side slows to shaft speed
(upshift). Only then the sleeve passes the blocker teeth and slides over 3rd gear's dog teeth -> locked.
Fixed: fork does not rotate, shaft axes never move. All gear pairs mesh kinematically (exact tooth ratios).
usage: python3 synchro_scene.py <samples> <percent> <frame_start> <frame_end>"""
import bpy, bmesh, math, sys, time, json, os
from mathutils import Vector

SAMPLES, PCT, F0, F1 = [int(v) for v in sys.argv[-4:]]
FPS, N = 24, 300
DUR = N / FPS
OUTD = "/home/claude/blender/synchro"

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
# timeline (output seconds)
T_PUSH0, T_CONE, T_SYNC_END, T_LOCK, T_REL = 2.4, 3.1, 6.3, 7.0, 7.6
def speed(t):   # playback speed: slow motion during synchronising
    segs = [(0, 1), (2.9, 1), (3.2, 0.22), (6.6, 0.22), (7.0, 1), (99, 1)]
    for (a, wa), (b, wb) in zip(segs, segs[1:]):
        if a <= t < b: return wa + (wb - wa) * (t - a) / (b - a)
    return 1
WM = 0.30                       # mainshaft visual speed (rev / scene s), road speed -> constant
RATIO = 1.45                    # 2nd/3rd ratio step: 3rd gear spins 1.45x shaft speed right after leaving 2nd
def rel3(t):                    # 3rd gear speed / shaft speed
    if t < T_CONE: return RATIO
    if t < T_SYNC_END: return 1 + (RATIO - 1) * (1 - ease((t - T_CONE) / (T_SYNC_END - T_CONE)))
    return 1.0
def sleeve_x(t):                # 0 neutral, 0.035 sleeve chamfers on blocker teeth (blocked), 0.23 engaged
    if t < T_PUSH0: return 0.0
    if t < T_CONE: return 0.035 * ease((t - T_PUSH0) / (T_CONE - T_PUSH0))
    if t < T_SYNC_END: return 0.035
    if t < T_LOCK: return 0.035 + 0.195 * ease((t - T_SYNC_END) / (T_LOCK - T_SYNC_END))
    return 0.23
def blocker_x(t):               # blocker ring pressed onto the cone (small travel)
    return 0.015 * ease((t - T_PUSH0) / (T_CONE - T_PUSH0))
def friction(t):                # 0..1 cone friction work (speed difference x pressure)
    if t < T_CONE or t > T_SYNC_END + 0.1: return 0.0
    return min(1, (t - T_CONE) / 0.15) * (rel3(t) - 1) / (RATIO - 1)

# integrate in scene time
_DT = 1 / 960; _S = [0.0]; _M = [0.0]; _G = [0.0]
for i in range(int((DUR + 2) / _DT)):
    tt = (i + 0.5) * _DT; sp = speed(tt)
    _S.append(_S[-1] + sp * _DT); _M.append(_M[-1] + sp * WM * _DT); _G.append(_G[-1] + sp * WM * rel3(tt) * _DT)
def interp(arr, t):
    x = t / _DT; i = min(int(x), len(arr) - 2); return arr[i] + (arr[i + 1] - arr[i]) * (x - i)

# teeth: synchro splines / dog teeth / blocker teeth all ZS
ZS = 30; PS = 1.0 / ZS
# phase correction so the sleeve teeth line up with 3rd gear dog teeth at engagement (real chamfers index it)
mis = (interp(_G, T_SYNC_END) - interp(_M, T_SYNC_END)) % PS
if mis > PS / 2: mis -= PS
def gear3_rev(t):
    return interp(_G, t) - mis * ease((t - (T_SYNC_END - 0.5)) / 0.5)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"

def mat(name, color, metal=0.0, rough=0.4, coat=0.0, emis=None, es=0.0, aniso=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    b.inputs["Anisotropic"].default_value = aniso
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1); b.inputs["Emission Strength"].default_value = es
    return m, b
steel, _ = mat("steel", (0.78, 0.79, 0.81), 1.0, 0.22, aniso=0.4)
dark, _ = mat("darksteel", (0.32, 0.33, 0.35), 1.0, 0.32)
g3m, _ = mat("gear3", (0.85, 0.62, 0.30), 1.0, 0.25)          # 3rd gear: warm-tinted steel to tell it apart
brass, brass_b = mat("brass", (0.95, 0.68, 0.30), 1.0, 0.28, emis=(1.0, 0.35, 0.05), es=0.0)
sleeve_m, _ = mat("sleeve", (0.55, 0.70, 0.95), 1.0, 0.2, coat=0.5)
fork_m, _ = mat("fork", (0.04, 0.04, 0.045), 0.0, 0.35, coat=0.6)
cone_m, cone_b = mat("cone", (0.7, 0.7, 0.72), 1.0, 0.3, emis=(1.0, 0.35, 0.05), es=0.0)
floor, _ = mat("floor", (0.006, 0.006, 0.008), 0.0, 0.35)

def finish(o, m, smooth_angle=30):
    o.data.materials.clear(); o.data.materials.append(m)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_angle))
    except Exception: pass
    o.select_set(False); return o

def ring_prism(name, inner, outer, x0, x1):
    """inner/outer: lists of (radius, angle) with the same length; extruded along X from x0 to x1."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); n = len(inner)
    def v(r, a, x): return bm.verts.new((x, r * math.cos(a), r * math.sin(a)))
    fi = [v(r, a, x0) for r, a in inner]; fo = [v(r, a, x0) for r, a in outer]
    bi = [v(r, a, x1) for r, a in inner]; bo = [v(r, a, x1) for r, a in outer]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fi[i], fo[i], fo[j], fi[j]))      # front
        bm.faces.new((bi[j], bo[j], bo[i], bi[i]))      # back
        bm.faces.new((fo[i], bo[i], bo[j], fo[j]))      # outer
        bm.faces.new((fi[j], bi[j], bi[i], fi[i]))      # inner
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o

def toothed(Z, r_root, r_tip, phase=0.0, inward=False):
    """4 points per tooth (root, tip, tip, root). phase in fraction of a pitch."""
    a = 2 * math.pi / Z; pts = []
    for k in range(Z):
        c = (k + phase) * a
        for da, r in ((-0.30, r_root), (-0.15, r_tip), (0.15, r_tip), (0.30, r_root)):
            pts.append((r, c + da * a))
    return pts
def circle_like(pts, r): return [(r, a) for _, a in pts]

def gear(name, Z, m, x0, x1, bore, matl, phase=0.0):
    rp = m * Z / 2
    out = toothed(Z, rp - 1.25 * m, rp + m, phase)
    o = ring_prism(name, circle_like(out, bore), out, x0, x1)
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = 0.006; bv.segments = 2; bv.limit_method = "ANGLE"
    return finish(o, matl)
def cyl_x(r, x0, x1, matl, verts=96, name="cyl"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=x1 - x0, location=((x0 + x1) / 2, 0, 0), rotation=(0, math.pi / 2, 0))
    o = bpy.context.object; o.name = name
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = 0.008; bv.segments = 2
    return finish(o, matl)
def cone_x(r0, r1, x0, x1, matl, rin=0.0):
    pts0 = [(r0, 2 * math.pi * k / 96) for k in range(96)]; pts1 = [(r1, a) for _, a in pts0]
    me = bpy.data.meshes.new("cone"); bm = bmesh.new()
    A = [bm.verts.new((x0, r0 * math.cos(a), r0 * math.sin(a))) for _, a in pts0]
    B = [bm.verts.new((x1, r1 * math.cos(a), r1 * math.sin(a))) for _, a in pts0]
    Ai = [bm.verts.new((x0, rin * math.cos(a), rin * math.sin(a))) for _, a in pts0]
    Bi = [bm.verts.new((x1, rin * math.cos(a), rin * math.sin(a))) for _, a in pts0]
    for i in range(96):
        j = (i + 1) % 96
        bm.faces.new((A[i], B[i], B[j], A[j])); bm.faces.new((Ai[j], A[j], A[i], Ai[i])); bm.faces.new((Bi[i], B[i], B[j], Bi[j]))
        bm.faces.new((Ai[i], Bi[i], Bi[j], Ai[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("cone", me); bpy.context.collection.objects.link(o); return finish(o, matl, 60)
def group(name, loc=(0, 0, 0)):
    bpy.ops.object.empty_add(location=loc); e = bpy.context.object; e.name = name; return e
def parent(ch, p):
    ch.parent = p; ch.matrix_parent_inverse = p.matrix_world.inverted()

# ---------------- geometry ----------------
MOD = 0.07; Z3, Z3C, Z4, Z4C = 32, 24, 26, 30         # 32+24 = 26+30 = 56 teeth -> same centre distance
CD = MOD * (Z3 + Z3C) / 2; CZ = -CD                     # countershaft axis at z = -1.96
SR_ROOT, SR_TIP = 0.55, 0.62                            # hub splines / dog teeth / blocker teeth
SL_TIP, SL_ROOT, SL_OUT = 0.57, 0.645, 0.86             # sleeve internal teeth (between the hub splines)

shaft = group("mainshaft"); cyl_x(0.2, -3.2, 3.6, steel, name="shaftbar").parent = shaft
for xs in (-1.6, 1.6, 2.6):   # spline rings / collars on the shaft for visible rotation
    parent(gear("spl", 18, 0.024, xs, xs + 0.12, 0.15, dark), shaft)
hub = gear("hub", ZS, (SR_ROOT + SR_TIP) / ZS, -0.25, 0.25, 0.2, dark)   # visual: outline uses explicit radii below
bpy.data.objects.remove(hub)
hub = ring_prism("hub", [(0.2, a) for _, a in toothed(ZS, SR_ROOT, SR_TIP)], toothed(ZS, SR_ROOT, SR_TIP), -0.25, 0.25)
finish(hub, dark); parent(hub, shaft)

sleeve = group("sleeve")      # sleeve: rotates with the shaft, slides along X
inner = toothed(ZS, SL_ROOT, SL_TIP, 0.5)
for x0, x1, ro in ((-0.25, -0.12, SL_OUT), (-0.12, 0.12, 0.74), (0.12, 0.25, SL_OUT)):   # fork groove in the middle
    s = ring_prism("sl", inner, circle_like(inner, ro), x0, x1); bv = s.modifiers.new("bv", "BEVEL"); bv.width = 0.01; bv.segments = 2; bv.limit_method = "ANGLE"
    finish(s, sleeve_m); parent(s, sleeve)

def side(sign, matl_gear, Zg, label):
    """sign +1: 3rd gear side (+X), -1: 4th gear side (-X). Returns (gear_group, blocker_group)."""
    gg = group(label)
    a, b = sorted((sign * 0.38, sign * 0.48)); parent(finish(ring_prism("dog", [(0.25, q) for _, q in toothed(ZS, SR_ROOT, SR_TIP)], toothed(ZS, SR_ROOT, SR_TIP), a, b), matl_gear), gg)
    a, b = sorted((sign * 0.48, sign * 0.53)); parent(cyl_x(0.64, a, b, matl_gear), gg)
    a, b = sorted((sign * 0.53, sign * 0.98)); parent(gear("g", Zg, MOD, a, b, 0.25, matl_gear), gg)
    # friction cone on the gear (narrow end towards the hub)
    c = cone_x(0.43, 0.47, sign * 0.26, sign * 0.38, cone_m if sign > 0 else matl_gear, 0.22)
    parent(c, gg)
    bg = group("blk")
    a, b = sorted((sign * 0.27, sign * 0.36))
    bl = ring_prism("blkteeth", [(0.5, q) for _, q in toothed(ZS, SR_ROOT, SR_TIP, 0.5)], toothed(ZS, SR_ROOT, SR_TIP, 0.5), a, b)
    finish(bl, brass); parent(bl, bg)
    parent(cone_x(0.5, 0.5, sign * 0.255, sign * 0.37, brass, 0.445), bg)   # ring body over the cone
    return gg, bg
g3, blk3 = side(+1, g3m, Z3, "gear3")
g4, blk4 = side(-1, steel, Z4, "gear4")

# countershaft (input side, turns opposite) with its 3rd/4th gears
cs = group("counter", (0, 0, CZ))
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.22, depth=6.2, location=(0.2, 0, CZ), rotation=(0, math.pi / 2, 0)); finish(bpy.context.object, steel); parent(bpy.context.object, cs)
def phase_b(Za, Zb):  # tooth/gap interleave at the contact point
    return ((0.5 - Za / 4 + Zb / 4) % 1)
c3 = ring_prism("c3", [(0.22, q) for _, q in toothed(Z3C, MOD * Z3C / 2 - 1.25 * MOD, MOD * Z3C / 2 + MOD)],
                toothed(Z3C, MOD * Z3C / 2 - 1.25 * MOD, MOD * Z3C / 2 + MOD, phase_b(Z3, Z3C)), 0.53, 0.98)
c3.location = (0, 0, CZ); finish(c3, steel); parent(c3, cs)
c4 = ring_prism("c4", [(0.22, q) for _, q in toothed(Z4C, MOD * Z4C / 2 - 1.25 * MOD, MOD * Z4C / 2 + MOD)],
                toothed(Z4C, MOD * Z4C / 2 - 1.25 * MOD, MOD * Z4C / 2 + MOD, phase_b(Z4, Z4C)), -0.98, -0.53)
c4.location = (0, 0, CZ); finish(c4, steel); parent(c4, cs)
for xs in (-2.4, 2.2):
    cc = gear("cspl", 16, 0.026, xs, xs + 0.1, 0.15, dark); cc.location = (0, 0, CZ); parent(cc, cs)
# NOTE: gear-side tooth phase. Main gear teeth are at angles (k+0)*pitch; the toothed() angle origin is +Y and runs
# towards +Z; the contact point for the main gear is at -Z (-90 deg) and for the counter gear at +Z (+90 deg).

# shift fork (does NOT rotate) + rail
fork = group("fork")
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.05)); p = bpy.context.object; p.scale = (0.16, 0.22, 0.6)
bpy.ops.object.transform_apply(scale=True); finish(p, fork_m); parent(p, fork)   # single arm from the half-ring up to the rail
bpy.ops.mesh.primitive_torus_add(major_radius=0.78, minor_radius=0.045, location=(0, 0, 0), rotation=(0, math.pi / 2, 0), major_segments=96)
t_ = bpy.context.object; finish(t_, fork_m); parent(t_, fork)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.07, depth=5.0, location=(0.3, 0, 1.35), rotation=(0, math.pi / 2, 0))
rail = bpy.context.object; finish(rail, steel)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.12, depth=0.34, location=(0, 0, 1.35), rotation=(0, math.pi / 2, 0))
boss = bpy.context.object; finish(boss, fork_m); parent(boss, fork)
# the fork only straddles the top half of the sleeve: cut the lower half of the torus ring away
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.6)); cut = bpy.context.object; cut.scale = (1, 3, 1.2)
m_ = t_.modifiers.new("b", "BOOLEAN"); m_.object = cut; m_.operation = "DIFFERENCE"
bpy.context.view_layer.objects.active = t_; bpy.ops.object.modifier_apply(modifier="b"); bpy.data.objects.remove(cut)

bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, CZ - 1.4)); finish(bpy.context.object, floor)

# ---------------- world, lights, camera ----------------
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.003, 0.004, 0.007, 1)
def light(loc, energy, color, size, tgt=(0.2, 0, -0.4)):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return l
light((2.0, -3.0, 5.0), 1300, (1.0, 0.96, 0.92), 4.0)
light((-5.0, 3.0, 2.0), 1600, (0.25, 0.5, 1.0), 2.0)
light((5.0, 3.5, 1.0), 1300, (1.0, 0.45, 0.12), 1.5)
sweep = light((4, -4, 3), 0, (0.8, 0.9, 1.0), 1.0)
bpy.ops.object.light_add(type="POINT", location=(0.32, -0.75, 0.25)); hot_l = bpy.context.object
hot_l.data.color = (1.0, 0.4, 0.08); hot_l.data.shadow_soft_size = 0.2
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 40; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 3.2

TAU = 2 * math.pi
log = []
for f in range(1, N + 1):
    t = (f - 1) / FPS
    m_rev = interp(_M, t); g_rev = gear3_rev(t)
    shaft.rotation_euler = (m_rev * TAU, 0, 0); shaft.keyframe_insert("rotation_euler", frame=f)
    sx = sleeve_x(t)
    sleeve.location = (sx, 0, 0); sleeve.rotation_euler = (m_rev * TAU, 0, 0)
    sleeve.keyframe_insert("location", frame=f); sleeve.keyframe_insert("rotation_euler", frame=f)
    fork.location = (sx, 0, 0); fork.keyframe_insert("location", frame=f)
    # blocker ring: keyed to the hub, dragged half a tooth ahead while the gear is faster (blocking position)
    off = 0.0 if t >= T_SYNC_END else 0.5 * PS * min(1, max(0, (t - T_PUSH0) / 0.4))
    blk3.location = (blocker_x(t), 0, 0); blk3.rotation_euler = ((m_rev + off - 0.5 * PS) * TAU, 0, 0)
    blk3.keyframe_insert("location", frame=f); blk3.keyframe_insert("rotation_euler", frame=f)
    blk4.rotation_euler = ((m_rev - 0.5 * PS) * TAU, 0, 0); blk4.keyframe_insert("rotation_euler", frame=f)
    # dog teeth start at phase 0 -> sleeve internal teeth (phase .5) interleave when gear3_rev == m_rev (mod pitch)
    g3.rotation_euler = (g_rev * TAU, 0, 0); g3.keyframe_insert("rotation_euler", frame=f)
    c_rev = -g_rev * Z3 / Z3C                                  # countershaft turns the other way
    cs.rotation_euler = (c_rev * TAU, 0, 0); cs.keyframe_insert("rotation_euler", frame=f)
    g4.rotation_euler = (-c_rev * Z4C / Z4 * TAU, 0, 0); g4.keyframe_insert("rotation_euler", frame=f)
    fr = friction(t)
    cone_b.inputs["Emission Strength"].default_value = 3.0 * fr; cone_b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    brass_b.inputs["Emission Strength"].default_value = 0.6 * fr; brass_b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    hot_l.data.energy = 25 * fr; hot_l.data.keyframe_insert("energy", frame=f)
    # camera: dramatic low close start, orbit; push in on the synchro for slow motion; pull out when locked
    tgt = Vector((0.25, 0, -0.75)).lerp(Vector((0.3, 0, -0.15)), ease((t - 2.2) / 1.0) * (1 - ease((t - 7.2) / 1.2)))
    ang = math.radians(-24 + 32 * (t / DUR))
    dist = 5.0 + 1.4 * ease(t / 2.2) - 3.2 * ease((t - 2.2) / 1.2) + 3.2 * ease((t - 7.2) / 1.6) + 0.4 * ease((t - 10) / 2.5)
    hgt = 0.35 * dist
    cam.location = tgt + Vector((dist * math.sin(ang), -dist * math.cos(ang), hgt))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (Vector((0.25, 0, 0)) - cam.location).length
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f); cam.data.keyframe_insert("dof.focus_distance", frame=f)
    sw = max(0.0, 1 - abs(t - 0.4) / 0.45) + max(0.0, 1 - abs(t - 6.9) / 0.45) + max(0.0, 1 - abs(t - 11.8) / 0.5)
    sweep.location = (5 - 10 * ((t % 3) / 3), -4, 3); sweep.data.energy = 2600 * sw
    sweep.keyframe_insert("location", frame=f); sweep.data.keyframe_insert("energy", frame=f)
    log.append(dict(f=f, t=round(t, 3), rel3=round(rel3(t), 4), sleeve=round(sx, 4), fr=round(fr, 3), sp=round(speed(t), 3)))
os.makedirs(f"{OUTD}/frames", exist_ok=True)
json.dump(log, open(f"{OUTD}/events.json", "w"))

from bpy_extras.object_utils import world_to_camera_view
if F0 == 1:
    pts = {"shaft": (2.9, 0.0, 0.2), "gear3": (0.75, -0.6, 1.0), "gear4": (-0.75, -0.6, 0.75), "counter": (1.6, -0.22, CZ),
           "sleeve": (0.0, -0.55, -0.62), "blocker": (0.3, -0.35, -0.48), "dog": (0.43, -0.4, -0.45), "fork": (0.0, -0.8, 0.9),
           "hub": (-0.1, -0.35, -0.45)}
    proj = []
    for f in range(1, N + 1):
        sc.frame_set(f); row = {}
        for n_, p in pts.items():
            v = world_to_camera_view(sc, cam, Vector(p)); row[n_] = [round(v.x, 4), round(1 - v.y, 4)]
        proj.append(row)
    json.dump(proj, open(f"{OUTD}/proj.json", "w"))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
for f in range(F0, F1 + 1):
    if os.path.exists(f"{OUTD}/frames/f{f:04d}.jpg"): continue
    sc.frame_set(f)
    sc.render.filepath = f"{OUTD}/frames/f{f:04d}.jpg"
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"frame {f} {time.time() - t0:.1f}s", flush=True)
