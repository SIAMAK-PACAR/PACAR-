"""PACAR engine showcase: BMW M3 G80 / S58 3.0 twin-turbo inline-6 cutaway.
Bore 84.0, stroke 90.0 (2,993 cc), bore spacing ~91 mm (scale 1 unit = 100 mm). 7 main bearings.
Crank pins: 1+6 at 0 deg, 3+4 at 120 deg, 2+5 at 240 deg. Firing order 1-5-3-6-2-4 (every 120 deg). DOHC, cams at half crank speed.
Cyl 1 at pulley end (-X); timing chain at flywheel end (+X) as on BMW B58/S58.
Two equal mono-scroll turbos on exhaust side (+Y): cyl 1-3 -> turbo A, cyl 4-6 -> turbo B.
usage: python3 s58_scene.py <samples> <percent> <frame_start> <frame_end>"""
import bpy, math, sys, time, json
from mathutils import Vector

SAMPLES, PCT, F0, F1 = [int(v) for v in sys.argv[-4:]]
FPS, N = 24, 300
DUR = N / FPS

def omega(t):  # visual crank deg/s
    segs = [(0.0, 300), (1.0, 300), (1.4, 900), (2.35, 900), (2.6, 180), (6.4, 180), (6.7, 900),
            (7.4, 900), (8.2, 1500), (8.6, 1500), (9.6, 900), (DUR + 1, 900)]
    for (a, wa), (b, wb) in zip(segs, segs[1:]):
        if a <= t < b: return wa + (wb - wa) * (t - a) / (b - a)
    return 900
STEP = 1 / 240
def theta_raw(t):
    s, x = 0.0, 0.0
    while x < t:
        h = min(STEP, t - x); s += omega(x + h / 2) * h; x += h
    return s
OFFSET = -theta_raw(3.0) % 720           # cylinder 1 at TDC compression (fires) exactly at t = 3.0 s
def theta(t): return theta_raw(t) + OFFSET
FIRST_FIRE_T = 1.0

R, L, BORE = 0.45, 1.44, 0.84
COMP_H = 0.30
XPOS = {c: (c - 3.5) * 0.91 for c in range(1, 7)}
PHI = {c: math.radians(d) for c, d in {1: 0, 6: 0, 3: 120, 4: 120, 2: 240, 5: 240}.items()}
FIRE_ANG = {1: 0, 5: 120, 3: 240, 6: 360, 2: 480, 4: 600}   # 1-5-3-6-2-4
for c in XPOS: assert (FIRE_ANG[c] + math.degrees(PHI[c])) % 360 < 1e-6   # each cylinder at TDC when it fires
# pin position for crank angle a (rotation about X by a of point (0, 0, R)): y = -R sin a, z = R cos a
TDC_CROWN = R + L + COMP_H
DECK = TDC_CROWN + 0.08

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"

def mat(name, color, metal=0.0, rough=0.4, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    return m, b
steel, _ = mat("steel", (0.75, 0.76, 0.78), 1.0, 0.18)
forged, _ = mat("forged", (0.42, 0.43, 0.45), 1.0, 0.3)
alu, _ = mat("alu", (0.82, 0.83, 0.85), 1.0, 0.3)
block_m, _ = mat("block", (0.28, 0.29, 0.31), 1.0, 0.45)
head_m, _ = mat("head", (0.42, 0.43, 0.45), 1.0, 0.38)
cover, _ = mat("cover", (0.02, 0.02, 0.025), 0.2, 0.25, coat=1.0)
redm, _ = mat("red", (0.62, 0.02, 0.02), 0.0, 0.2, coat=1.0)
liner, _ = mat("liner", (0.5, 0.5, 0.52), 1.0, 0.22)
dark, _ = mat("dark", (0.03, 0.03, 0.035), 0.3, 0.5)
turbo_m, _ = mat("turbo", (0.33, 0.31, 0.29), 1.0, 0.5)
floor, _ = mat("floor", (0.006, 0.006, 0.008), 0.0, 0.42)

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
def cyl_z(radius, length, loc, verts=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=length, location=loc); return bpy.context.object
def cyl_x(radius, length, loc, verts=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=length, location=loc, rotation=(0, math.pi / 2, 0))
    return bpy.context.object
def box(loc, scale, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = scale
    bpy.ops.object.transform_apply(scale=True, rotation=True); return o
def cut_front(o, y=0.0):                       # cutaway: remove everything at y < y (camera side)
    boolean(o, box((0, y - 5, 0), (20, 10, 20)))

# ---------------- crankshaft ----------------
bpy.ops.object.empty_add(); crank = bpy.context.object; crank.name = "crank"
parts = []
for k in range(7): parts.append(finish(cyl_x(0.27, 0.2, ((k - 3) * 0.91, 0, 0)), steel))   # 7 mains
parts.append(finish(cyl_x(0.17, 0.7, (-3.1, 0, 0)), steel))
parts.append(finish(cyl_x(0.72, 0.1, (-3.4, 0, 0), 96), forged))       # pulley
parts.append(finish(cyl_x(1.05, 0.08, (3.25, 0, 0), 128), forged))     # flywheel
for c, x in XPOS.items():
    a = PHI[c]; py, pz = -R * math.sin(a), R * math.cos(a)
    parts.append(finish(cyl_x(0.22, 0.22, (x, py, pz)), steel))
    for dx in (-0.17, 0.17):
        w = box((x + dx, py * 0.5, pz * 0.5), (0.08, 0.4, R + 0.32), (a, 0, 0)); parts.append(finish(w, forged, False))
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.56, depth=0.08, location=(x + dx, 0, 0), rotation=(0, math.pi / 2, 0))
        cw = bpy.context.object
        boolean(cw, box((x + dx, -0.6 * math.sin(a), 0.6 * math.cos(a)), (0.3, 1.2, 1.2), (a, 0, 0)))
        parts.append(finish(cw, forged))
for o in parts: o.parent = crank

# ---------------- pistons + rods ----------------
pistons, rods = {}, {}
for c, x in XPOS.items():
    bpy.ops.object.empty_add(); pe = bpy.context.object; pe.name = f"piston{c}"
    body = finish(cyl_z(BORE / 2 - 0.01, 0.46, (x, 0, COMP_H - 0.23)), alu); body.parent = pe
    for k in range(3):
        g = finish(cyl_z(BORE / 2 - 0.004, 0.02, (x, 0, COMP_H - 0.06 - 0.055 * k)), dark); g.parent = pe
    pin = finish(cyl_x(0.1, 0.66, (x, 0, 0)), steel); pin.parent = pe
    pistons[c] = pe
    bpy.ops.object.empty_add(); re = bpy.context.object; re.name = f"rod{c}"
    beam = box((x, 0, L / 2), (0.13, 0.17, L)); finish(beam, forged, False); beam.parent = re
    big = finish(cyl_x(0.28, 0.2, (x, 0, 0)), forged); big.parent = re
    small = finish(cyl_x(0.15, 0.18, (x, 0, L)), forged); small.parent = re
    rods[c] = re

# ---------------- block, liners, head (front half cut away) ----------------
flash_mats = {}
z0 = 0.75
blk = box((0, 0.0, (z0 + DECK) / 2), (5.75, 1.3, DECK - z0))
for c, x in XPOS.items(): boolean(blk, cyl_z(BORE / 2 + 0.06, DECK - z0 + 0.4, (x, 0, (z0 + DECK) / 2), 72))
cut_front(blk, 0.0); finish(blk, block_m)
cc = box((0, 0, 0.1), (5.85, 1.5, 1.6)); boolean(cc, cyl_x(0.85, 6.0, (0, 0, 0))); boolean(cc, box((0, 0, 1.2), (5.5, 1.3, 1.4)))
cut_front(cc, 0.0); finish(cc, block_m)
for c, x in XPOS.items():
    t = cyl_z(BORE / 2 + 0.06, DECK - z0, (x, 0, (z0 + DECK) / 2), 72)
    boolean(t, cyl_z(BORE / 2, DECK - z0 + 0.2, (x, 0, (z0 + DECK) / 2), 72)); cut_front(t, 0.0); finish(t, liner)
    m, b = mat(f"flash{c}", (0.35, 0.34, 0.33), 1.0, 0.4)
    b.inputs["Emission Color"].default_value = (1.0, 0.42, 0.08, 1); b.inputs["Emission Strength"].default_value = 0
    flash_mats[c] = b
    fl = cyl_z(BORE / 2 - 0.02, 0.07, (x, 0, DECK + 0.03), 48); finish(fl, m)
HEAD_Z = DECK + 0.09
hd = box((0, 0.0, HEAD_Z + 0.32), (5.75, 1.5, 0.64))
for c, x in XPOS.items(): boolean(hd, cyl_z(BORE / 2 - 0.02, 0.1, (x, 0, HEAD_Z - 0.02), 48))
cut_front(hd, -0.05); finish(hd, head_m)
vc = box((0, 0.62, HEAD_Z + 0.78), (5.8, 0.26, 0.3)); finish(vc, cover)      # cam cover, rear half only
# camshafts: intake (-Y, front) and exhaust (+Y, rear)
CAM_Z = HEAD_Z + 0.72
cams = []
for side, yc in (("in", -0.32), ("ex", 0.32)):
    bpy.ops.object.empty_add(location=(0, yc, CAM_Z)); ce = bpy.context.object
    sh = finish(cyl_x(0.075, 5.6, (0, yc, CAM_Z)), steel); sh.parent = ce
    for c, x in XPOS.items():
        center = FIRE_ANG[c] + (270 if side == "ex" else 450)    # crank deg of max lift
        a0 = math.pi - math.radians(center) / 2                  # lobe points down (-Z) at max lift
        for dx in (-0.18, 0.18):
            lb = box((x + dx, yc - 0.06 * math.sin(a0), CAM_Z + 0.06 * math.cos(a0)), (0.1, 0.2, 0.3), (a0, 0, 0))
            finish(lb, steel, False); lb.parent = ce
    for ch in ce.children: ch.location -= ce.location
    cams.append(ce)
    # cam sprocket at the flywheel end (timing chain side on S58)
    sp = finish(cyl_x(0.34, 0.06, (2.95, yc, CAM_Z), 64), forged); sp.parent = ce; sp.location -= ce.location
# ---------------- twin turbos (exhaust side, +Y): A for cyl 1-3, B for cyl 4-6 ----------------
wheels, TCS = [], []
for xc in (-1.365, 1.365):
    TC = Vector((xc, 1.3, HEAD_Z + 0.35)); TCS.append(TC)
    th1 = cyl_x(0.36, 0.36, TC + Vector((-0.22, 0, 0)), 64); finish(th1, turbo_m)            # turbine housing
    bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.14, location=TC + Vector((-0.22, 0, 0)), rotation=(0, math.pi / 2, 0))
    finish(bpy.context.object, turbo_m)
    cmp_h = cyl_x(0.42, 0.28, TC + Vector((0.3, 0, 0)), 64)
    boolean(cmp_h, cyl_x(0.31, 0.5, TC + Vector((0.45, 0, 0)), 64)); finish(cmp_h, alu)        # compressor housing (open inlet)
    bpy.ops.object.empty_add(location=TC + Vector((0.4, 0, 0))); wheel = bpy.context.object
    hub = finish(cyl_x(0.07, 0.22, TC + Vector((0.4, 0, 0)), 24), alu); hub.parent = wheel
    for k in range(10):
        a = k * 2 * math.pi / 10
        bl = box(TC + Vector((0.4, -0.16 * math.sin(a), 0.16 * math.cos(a))), (0.19, 0.02, 0.21), (a, 0.35, 0)); finish(bl, alu, False); bl.parent = wheel
    for ch in wheel.children: ch.location -= wheel.location
    wheels.append(wheel)
    finish(cyl_x(0.17, 0.26, TC + Vector((0.04, 0, 0)), 32), forged)                              # centre section
    dp = cyl_z(0.17, 1.4, TC + Vector((-0.22, 0.1, -0.9)), 48); finish(dp, turbo_m)                 # downpipe stub
    # exhaust manifold runners from its 3 cylinders to the turbine
    for c in ((1, 2, 3) if xc < 0 else (4, 5, 6)):
        p0 = Vector((XPOS[c], 0.75, HEAD_Z + 0.25)); p1 = TC + Vector((-0.22, -0.3, -0.05)); v = p1 - p0
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.09, depth=v.length, location=(p0 + p1) / 2)
        rn = bpy.context.object; rn.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); finish(rn, turbo_m)
TC = TCS[1]
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -1.0)); finish(bpy.context.object, floor, False)

# ---------------- animation ----------------
fl_lights = {}
for c, x in XPOS.items():
    bpy.ops.object.light_add(type="POINT", location=(x, -0.5, DECK - 0.15)); l = bpy.context.object
    l.data.color = (1.0, 0.45, 0.12); l.data.shadow_soft_size = 0.2; l.data.energy = 0; fl_lights[c] = l
def flash_level(c, th, t):
    if t < FIRST_FIRE_T: return 0.0
    d = (th - FIRE_ANG[c] + 0.01) % 720
    return math.exp(-d / 45.0) if d < 150 else 0.0
def boost(t):  # 0..1 visual turbo speed
    if t < 1.0: return 0.0
    if t < 6.5: return 0.12
    if t < 8.4: return 0.12 + 0.88 * ((t - 6.5) / 1.9) ** 1.5
    if t < 8.6: return 1.0
    return 0.25 + 0.75 * math.exp(-(t - 8.6) * 1.2)
log = []; wang = 0.0
for f in range(1, N + 1):
    t = (f - 1) / FPS; th = theta(t); thr = math.radians(th)
    crank.rotation_euler = (thr, 0, 0); crank.keyframe_insert("rotation_euler", frame=f)
    for ce in cams:
        ce.rotation_euler = (thr / 2, 0, 0); ce.keyframe_insert("rotation_euler", frame=f)
    wang += boost(t) * math.radians(31) if not (2.5 <= t < 6.5) else boost(t) * math.radians(8)
    for wh in wheels:
        wh.rotation_euler = (wang, 0, 0); wh.keyframe_insert("rotation_euler", frame=f)
    for c, x in XPOS.items():
        a = thr + PHI[c]
        py, pz = -R * math.sin(a), R * math.cos(a)
        zp = pz + math.sqrt(L * L - py * py)
        pistons[c].location = (0, 0, zp); pistons[c].keyframe_insert("location", frame=f)
        rods[c].location = (0, py, pz)
        rods[c].rotation_euler = (math.asin(py / L), 0, 0)   # rotates (0,0,L) to (-L sin b, L cos b) -> y offset -py
        rods[c].keyframe_insert("location", frame=f); rods[c].keyframe_insert("rotation_euler", frame=f)
        lv = flash_level(c, th, t)
        flash_mats[c].inputs["Emission Strength"].default_value = 160 * lv
        flash_mats[c].inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        fl_lights[c].data.energy = 1200 * lv; fl_lights[c].data.keyframe_insert("energy", frame=f)
    log.append(dict(f=f, t=round(t, 3), theta=round(th, 2)))
json.dump(log, open("/home/claude/blender/s58_theta.json", "w"))

# ---------------- world, lights, camera ----------------
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.003, 0.004, 0.007, 1)
def light(loc, energy, color, size, tgt=(0, 0, 1.2)):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l
light((2.0, -7.0, 8.0), 2200, (1.0, 0.96, 0.92), 4.0)
light((-9.0, 3.0, 3.5), 2600, (0.25, 0.5, 1.0), 2.0)
light((9.0, 3.0, 2.5), 2000, (1.0, 0.45, 0.12), 1.5)
light((0.0, -5.0, -0.5), 500, (0.6, 0.7, 1.0), 3.0)
sweep = light((-6, -6, 3), 0, (0.8, 0.9, 1.0), 1.0)
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 30; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.5
target = Vector((0.0, 0.0, 1.5))
for f in range(1, N + 1):
    t = (f - 1) / FPS; k = t / DUR
    ang = math.radians(-128 + 62 * k)                 # front-left -> front-right orbit (camera on -Y side)
    dist = 13.2 - 2.6 * min(1, t / 3.0)
    hgt = 8.4 - 1.4 * k
    cam.location = Vector((dist * math.cos(ang), dist * math.sin(ang), hgt))
    tgt = target + Vector((0, 0, -0.65))               # engine sits in the upper part of the frame
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (target - cam.location).length
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    cam.data.keyframe_insert("dof.focus_distance", frame=f)
    sw = max(0.0, 1 - abs(t - 0.6) / 0.6) + max(0.0, 1 - abs(t - 6.6) / 0.5)
    sweep.location = (-8 + 16 * ((t % 6) / 6), -7, 3); sweep.data.energy = 2500 * sw
    sweep.keyframe_insert("location", frame=f); sweep.data.keyframe_insert("energy", frame=f)

from bpy_extras.object_utils import world_to_camera_view
if F0 == 1:
    proj = []
    for f in range(1, N + 1):
        sc.frame_set(f); t = (f - 1) / FPS; th = theta(t); row = {}
        for c, x in XPOS.items():
            v = world_to_camera_view(sc, cam, Vector((x, 0, DECK - 0.1)))
            row[c] = [v.x, 1 - v.y, flash_level(c, th, t)]
        tv = world_to_camera_view(sc, cam, TC + Vector((0.4, 0, 0)))
        row["turbo"] = [tv.x, 1 - tv.y, boost(t)]
        proj.append(row)
    json.dump(proj, open("/home/claude/blender/s58_flash2d.json", "w"))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    sc.render.filepath = f"/home/claude/blender/frames/f{f:04d}.jpg"
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"frame {f} {time.time() - t0:.1f}s", flush=True)
