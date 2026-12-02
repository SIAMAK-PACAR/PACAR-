"""PACAR: why brakes squeal. Fixed caliper (never moves), only disc + hub spin.
Phase 1: pads clamp (slow motion) -> friction-induced vibration (squeal).
Phase 2: time-lapse pad wear -> steel wear-indicator tab reaches the disc at ~2 mm left.
usage: python3 squeal_scene.py <samples> <percent> <frame_start> <frame_end>"""
import bpy, bmesh, math, sys, time, os, json
from mathutils import Vector

SAMPLES, PCT, F0, F1 = [int(v) for v in sys.argv[-4:]]
FPS, N = 24, 300
DUR = N / FPS
OUTD = "/home/claude/blender/squeal"
T_CLAMP0, T_CLAMP1, T_SLOW0, T_SLOW1, T_REL = 1.8, 2.1, 2.4, 5.2, 5.3
T_WEAR0, T_WEAR1 = 5.6, 7.6

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35

def mat(name, color, metal=0.0, rough=0.4, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    return m, b

steel, _ = mat("steel", (0.62, 0.63, 0.65), 1.0, 0.22)
face_m, _ = mat("disc", (0.6, 0.61, 0.63), 1.0, 0.28)
dark, _ = mat("hub", (0.06, 0.06, 0.07), 1.0, 0.35)
vane, _ = mat("vane", (0.18, 0.18, 0.19), 1.0, 0.5)
red, _ = mat("caliper", (0.55, 0.015, 0.01), 0.0, 0.18, coat=1.0)
cut_m, _ = mat("cutface", (0.5, 0.5, 0.52), 1.0, 0.45)
pad, _ = mat("pad", (0.16, 0.13, 0.11), 0.05, 0.9)
backing, _ = mat("backing", (0.03, 0.035, 0.05), 0.6, 0.35, coat=0.6)
shim, _ = mat("shim", (0.75, 0.76, 0.8), 1.0, 0.25)
tab_m, tab_b = mat("tab", (0.85, 0.7, 0.35), 1.0, 0.25)
tab_b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.15, 1)
floor, _ = mat("floor", (0.008, 0.008, 0.01), 0.0, 0.2)

def finish(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    if smooth:
        try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        except Exception: bpy.ops.object.shade_smooth()
    o.select_set(False); return o

def boolean(target, cutter, op="DIFFERENCE", keep=False):
    m = target.modifiers.new("b", "BOOLEAN"); m.object = cutter; m.operation = op; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = target; bpy.ops.object.modifier_apply(modifier=m.name)
    if not keep: bpy.data.objects.remove(cutter)

def ring_sector(r_in, r_out, z0, z1, a0, a1, segs=48):
    """annular sector between z0 and z1 (local disc axis = Z)."""
    bm = bmesh.new(); verts = []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * k / segs
        for r in (r_in, r_out):
            for zz in (z0, z1):
                verts.append(bm.verts.new((r * math.cos(a), r * math.sin(a), zz)))
    for k in range(segs):
        i, j = 4 * k, 4 * (k + 1)
        bm.faces.new([verts[i + 0], verts[i + 2], verts[j + 2], verts[j + 0]])
        bm.faces.new([verts[i + 1], verts[j + 1], verts[j + 3], verts[i + 3]])
        bm.faces.new([verts[i + 0], verts[j + 0], verts[j + 1], verts[i + 1]])
        bm.faces.new([verts[i + 2], verts[i + 3], verts[j + 3], verts[j + 2]])
    for i in (0, 4 * segs):
        bm.faces.new([verts[i + 0], verts[i + 1], verts[i + 3], verts[i + 2]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("sector"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("sector", me); bpy.context.collection.objects.link(o); return o

def empty_at(name, loc, parent):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    e.parent = parent; e.location = loc; return e

# ---------------- disc (local axis Z; 1 unit = 100 mm -> 320 mm vented disc) ----------------
R_DISC, T_FACE, GAP = 1.6, 0.085, 0.13
ZF = GAP / 2 + T_FACE                     # disc friction face plane |z|
for z in (GAP / 2 + T_FACE / 2, -(GAP / 2 + T_FACE / 2)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=R_DISC, depth=T_FACE, location=(0, 0, z)); f = bpy.context.object
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.9, depth=T_FACE * 3, location=(0, 0, z)); boolean(f, bpy.context.object)
    for ring, r in enumerate((1.12, 1.4)):
        for i in range(20):
            a = i * 2 * math.pi / 20 + ring * math.pi / 20
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.042, depth=0.5, location=(r * math.cos(a), r * math.sin(a), z))
            boolean(f, bpy.context.object)
    finish(f, face_m)
for i in range(40):
    a = i * 2 * math.pi / 40
    bpy.ops.mesh.primitive_cube_add(size=1, location=(1.25 * math.cos(a), 1.25 * math.sin(a), 0), rotation=(0, 0, a + 0.35))
    v = bpy.context.object; v.scale = (0.66, 0.03, GAP); finish(v, vane, smooth=False)
bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.92, depth=0.5, location=(0, 0, 0.32)); finish(bpy.context.object, steel)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.42, depth=0.55, location=(0, 0, 0.6)); finish(bpy.context.object, dark)
for i in range(5):
    a = i * 2 * math.pi / 5
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.055, depth=0.45, location=(0.65 * math.cos(a), 0.65 * math.sin(a), 0.75))
    finish(bpy.context.object, steel)
spin_parts = [o for o in bpy.data.objects]
bpy.ops.object.empty_add(); spin = bpy.context.object; spin.name = "spin"
for o in spin_parts: o.parent = spin

# ---------------- caliper (fixed, 4-piston style body, cutaway on the outboard right side) ----------------
A0, A1 = math.radians(52), math.radians(128)
cal = ring_sector(1.02, 1.98, -0.5, 0.5, A0, A1)
bev = cal.modifiers.new("bev", "BEVEL"); bev.width = 0.08; bev.segments = 5
bpy.context.view_layer.objects.active = cal; bpy.ops.object.modifier_apply(modifier="bev")
slot = ring_sector(0.0, R_DISC + 0.12, -0.37, 0.37, A0 - 0.3, A1 + 0.3); boolean(cal, slot)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.42 + 1.5, 1.5, 0.2 + 0.5)); cutter = bpy.context.object
cutter.scale = (3.0, 3.0, 1.0); boolean(cal, cutter)          # cutaway: outboard leg removed for x > 0.42
finish(cal, red); cal.data.materials.append(cut_m)
for p in cal.data.polygons:                                    # paint the section faces bare metal
    c = p.center
    if (abs(c.x - 0.42) < 0.004 and p.normal.x > 0.9) or (abs(c.z - 0.2) < 0.004 and c.x > 0.42 and p.normal.z > 0.9): p.material_index = 1
for a in (A0 + 0.14, A1 - 0.14):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.07, depth=0.08, location=(1.85 * math.cos(a), 1.85 * math.sin(a), -0.52)); finish(bpy.context.object, steel, False)
    bpy.context.object.parent = cal
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.07, depth=0.08, location=(1.85 * math.cos(A1 - 0.14), 1.85 * math.sin(A1 - 0.14), 0.52)); finish(bpy.context.object, steel, False)
bpy.context.object.parent = cal

# ---------------- pads: holder empty sits at the backing-plate face; friction block scales toward it ----------------
TH0, TH_W, GAP_R, GAP_W = 0.11, 0.02, 0.012, 0.006       # 11 mm new, 2 mm worn, clearance
TAB = TH_W + GAP_W                                       # tab protrudes 2.6 mm past the backing face
PA0, PA1 = A0 + 0.12, A1 - 0.12
pads = []
for sgn in (1, -1):
    holder = bpy.data.objects.new(f"pad{sgn}", None); bpy.context.collection.objects.link(holder)
    fr = ring_sector(1.08, 1.58, -TH0, 0.0, PA0, PA1); fr.name = f"friction{sgn}"
    bk = ring_sector(1.06, 1.6, 0.0, 0.055, PA0 - 0.03, PA1 + 0.03)
    sh = ring_sector(1.07, 1.59, 0.055, 0.067, PA0 - 0.02, PA1 + 0.02)
    for o, m in ((fr, pad), (bk, backing), (sh, shim)):
        b = o.modifiers.new("bev", "BEVEL"); b.width = 0.006; b.segments = 2
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="bev"); finish(o, m)
        o.parent = holder
    # holder frame: local -z points toward the disc. For sgn=-1 flip.
    holder.scale = (1, 1, sgn)
    pads.append((holder, fr, sgn))
# wear-indicator tab: spring-steel clip on the leading edge of the OUTBOARD pad backing plate
hold_out, fr_out, _ = pads[0]
ta = PA0 - 0.045
tab_parts = []
for (r0, r1, z0, z1, da) in ((1.38, 1.5, -TAB, 0.067, 0.018), (1.38, 1.5, 0.055, 0.075, 0.07)):
    o = ring_sector(r0, r1, z0, z1, ta - da / 2 if da < 0.05 else ta - 0.012, ta + da / 2 if da < 0.05 else ta + 0.06, segs=4)
    finish(o, tab_m, smooth=False); o.parent = hold_out; tab_parts.append(o)
e_tab = empty_at("e_tab", (1.44 * math.cos(ta), 1.44 * math.sin(ta), -TAB), hold_out)
e_pad = empty_at("e_pad", (1.33 * math.cos(math.radians(68)), 1.33 * math.sin(math.radians(68)), -0.06), hold_out)
e_shim = empty_at("e_shim", (1.55 * math.cos(math.radians(70)), 1.55 * math.sin(math.radians(70)), 0.061), hold_out)
e_contact = empty_at("e_contact", (1.33 * math.cos(math.radians(62)), 1.33 * math.sin(math.radians(62)), -0.0), None)

# ---------------- assembly ----------------
bpy.ops.object.empty_add(); root = bpy.context.object
for o in [spin, cal, e_contact] + [h for h, _, _ in pads]: o.parent = root
e_cal = empty_at("e_cal", (1.9 * math.cos(math.radians(108)), 1.9 * math.sin(math.radians(108)), 0.3), root)
e_disc = empty_at("e_disc", (1.45 * math.cos(math.radians(-20)), 1.45 * math.sin(math.radians(-20)), ZF), root)
root.rotation_euler = (math.radians(90), 0, 0)          # disc face toward -Y (camera side), caliper on top
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -2.05)); finish(bpy.context.object, floor, False)

# ---------------- motion ----------------
def rps(t):        # visual disc speed, rev/s
    pts = [(0, 1.5), (T_CLAMP0, 1.5), (T_SLOW0, 0.22), (T_SLOW1, 0.12), (T_REL + 0.3, 0.7), (99, 0.7)]
    for (a, wa), (b, wb) in zip(pts, pts[1:]):
        if a <= t < b: return wa + (wb - wa) * ease((t - a) / (b - a))
    return 0.7
def thickness(t): return TH0 + (TH_W - TH0) * ease((t - T_WEAR0) / (T_WEAR1 - T_WEAR0))
def clearance(t):
    if t < T_WEAR0:
        k = ease((t - (T_CLAMP0 - 0.05)) / 0.3) * (1 - ease((t - T_REL) / 0.3))
        return GAP_R * (1 - k)
    return GAP_R + (GAP_W - GAP_R) * ease((t - T_WEAR0) / (T_WEAR1 - T_WEAR0))
def scrape(t): return ease((t - (T_WEAR1 - 0.05)) / 0.25)

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.003, 0.004, 0.007, 1)
def light(loc, energy, color, size, tgt=(0, 0, 0.8)):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return l
light((4.0, -5.0, 4.5), 1000, (1.0, 0.96, 0.92), 3.0)
light((-5.0, 2.5, 3.0), 1700, (0.25, 0.5, 1.0), 1.5)
light((5.0, 2.0, 1.5), 1300, (1.0, 0.45, 0.12), 1.2)
light((0, -2, 6), 250, (1, 1, 1), 4)
sweep = light((4, -3.5, 2.5), 0, (0.85, 0.92, 1.0), 0.6)
bpy.ops.object.light_add(type="POINT", location=(0, 0, 0)); hot = bpy.context.object
hot.data.color = (1.0, 0.6, 0.2); hot.data.shadow_soft_size = 0.02; hot.parent = root
hot.location = (1.44 * math.cos(ta), 1.44 * math.sin(ta), ZF + 0.04)

bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 50; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0

def sph(yaw, pitch, d):
    yaw, pitch = math.radians(yaw), math.radians(pitch)
    return Vector((d * math.sin(yaw) * math.cos(pitch), -d * math.cos(yaw) * math.cos(pitch), d * math.sin(pitch)))
SHOTS = [(0.0, (0.0, 0.0, 0.55), sph(20, 12, 7.4)), (1.7, (0.2, 0.0, 0.95), sph(30, 18, 5.6)),
         (2.9, (0.85, -0.25, 1.15), Vector((2.6, -0.75, -0.45))), (5.4, (0.85, -0.25, 1.15), Vector((2.4, -0.7, -0.4))),
         (7.5, (0.85, -0.22, 1.15), Vector((2.0, -0.6, -0.3))), (9.7, (0.85, -0.22, 1.15), Vector((1.9, -0.75, -0.25))),
         (12.5, (0.45, 0.0, 1.0), Vector((3.0, -3.2, 0.3)))]
def cam_at(t):
    for (a, ta_, oa), (b, tb, ob) in zip(SHOTS, SHOTS[1:]):
        if t < b:
            k = ease((t - a) / (b - a)); return Vector(ta_).lerp(Vector(tb), k), oa.lerp(ob, k)
    return Vector(SHOTS[-1][1]), SHOTS[-1][2]
log = []; ang = 0.0
for f in range(1, N + 1):
    t = (f - 1) / FPS
    if f > 1: ang += 2 * math.pi * rps(t) / FPS
    spin.rotation_euler = (0, 0, -ang); spin.keyframe_insert("rotation_euler", frame=f)
    th, cl = thickness(t), clearance(t)
    for h, fr, sgn in pads:
        h.location = (0, 0, sgn * (ZF + cl + th)); h.keyframe_insert("location", frame=f)
        fr.scale = (1, 1, th / TH0); fr.keyframe_insert("scale", frame=f)
    s = scrape(t)
    tab_b.inputs["Emission Strength"].default_value = 0.0
    tab_b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    hot.data.energy = 0.0; hot.data.keyframe_insert("energy", frame=f)
    # camera: wide hero -> push in on caliper (slow-mo) -> orbit right to the cutaway (wear + tab)
    tgt, off = cam_at(t)
    cam.location = tgt + off
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (tgt - cam.location).length
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f); cam.data.keyframe_insert("dof.focus_distance", frame=f)
    sw = max(0.0, 1 - abs(t - 0.5) / 0.5) + max(0.0, 1 - abs(t - 7.7) / 0.5) + max(0.0, 1 - abs(t - 11.6) / 0.6)
    ph = (t % 4) / 4
    sweep.location = (4.5 - 9 * ph, -3.5, 2.6); sweep.data.energy = 2400 * sw
    sweep.rotation_euler = (Vector((0, 0, 1.0)) - sweep.location).to_track_quat("-Z", "Y").to_euler()
    sweep.keyframe_insert("location", frame=f); sweep.keyframe_insert("rotation_euler", frame=f); sweep.data.keyframe_insert("energy", frame=f)
    log.append(dict(f=f, t=round(t, 3), rps=round(rps(t), 3), th_mm=round(th * 100, 2), clamp=round(1 - cl / GAP_R, 3) if t < T_WEAR0 else 0.0, scrape=round(s, 3)))
os.makedirs(f"{OUTD}/frames", exist_ok=True)
json.dump(log, open(f"{OUTD}/events.json", "w"))

from bpy_extras.object_utils import world_to_camera_view
if F0 == 1 and not os.path.exists(f"{OUTD}/proj.json"):
    ems = {"tab": e_tab, "pad": e_pad, "shim": e_shim, "contact": e_contact, "cal": e_cal, "disc": e_disc}
    proj = []
    for f in range(1, N + 1):
        sc.frame_set(f); row = {}
        for n_, e in ems.items():
            v = world_to_camera_view(sc, cam, e.matrix_world.translation); row[n_] = [round(v.x, 4), round(1 - v.y, 4)]
        proj.append(row)
    json.dump(proj, open(f"{OUTD}/proj.json", "w"))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
for f in range(F0, F1 + 1):
    if os.path.exists(f"{OUTD}/frames/f{f:04d}.jpg"): continue
    sc.frame_set(f)
    sc.render.filepath = f"{OUTD}/frames/f{f:04d}.jpg"
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"frame {f} {time.time() - t0:.1f}s", flush=True)
