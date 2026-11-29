"""PACAR (Kling fallback, Blender): electric radiator fan. Front of car = -Y. Air flows +Y: grille -> radiator core -> puller fan
(behind the radiator, engine side) -> engine bay. Radiator, shroud, engine are fixed; only fan rotor, air particles, glow, camera move.
Timeline: 0-0.6 car stopped, fan off, coolant heating | 0.6 relay click, fan spins up | 4.5-6.6 slow motion |
6.6-8.3 driving: ram air through the grille, fan spins down to off | 8.3 engine off, fan after-run | 12.3+ end.
usage: python3 fan_scene.py <samples> <percent> <frame_start> <frame_end>"""
import bpy, math, sys, time, json, random, os
from mathutils import Vector, Matrix

SAMPLES, PCT, F0, F1 = [int(v) for v in sys.argv[-4:]]
FPS, N = 24, 300
DUR = N / FPS
OUTD = "/home/claude/blender/fan"

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def speed(t):  # slow motion 4.5-6.5 s
    segs = [(0, 1), (4.3, 1), (4.6, 0.22), (6.4, 0.22), (6.7, 1), (99, 1)]
    for (a, wa), (b, wb) in zip(segs, segs[1:]):
        if a <= t < b: return wa + (wb - wa) * (t - a) / (b - a)
    return 1
def fan_cmd(t):       # 0..1 fan motor speed (real time)
    if t < 0.6: return 0
    if t < 1.4: return ease((t - 0.6) / 0.8)
    if t < 6.8: return 1
    if t < 7.8: return 1 - ease((t - 6.8) / 1.0)      # ram air takes over, ECU switches the fan off
    if t < 8.5: return 0
    if t < 9.3: return ease((t - 8.5) / 0.8)          # after-run once the engine is switched off
    return 1
def ram(t):           # 0..1 vehicle speed air
    return ease((t - 6.6) / 0.7) * (1 - ease((t - 8.0) / 0.4))
def heat(t):          # coolant heat level shown in the core glow
    if t < 1.0: return 0.7 + 0.3 * t
    if t < 6.6: return 1.0 - 0.35 * ease((t - 1.5) / 4)
    if t < 8.3: return 0.65 - 0.2 * ease((t - 6.6) / 1.5)
    return 0.6 + 0.15 * ease((t - 8.3) / 0.6) - 0.15 * ease((t - 9.5) / 3)
_DT = 1 / 480; _S = [0.0]; _R = [0.0]
for i in range(int((DUR + 2) / _DT)):
    tt = (i + 0.5) * _DT; _S.append(_S[-1] + speed(tt) * _DT); _R.append(_R[-1] + speed(tt) * fan_cmd(tt) * _DT)
def interp(arr, t):
    x = t / _DT; i = min(int(x), len(arr) - 2); return arr[i] + (arr[i + 1] - arr[i]) * (x - i)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"

def mat(name, color, metal=0.0, rough=0.4, coat=0.0, emis=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1); b.inputs["Emission Strength"].default_value = es
    return m, b
alu, _ = mat("alu", (0.80, 0.81, 0.83), 1.0, 0.28)
block_m, _ = mat("block", (0.30, 0.31, 0.33), 1.0, 0.42)
cover, _ = mat("cover", (0.02, 0.12, 0.45), 0.0, 0.2, coat=1.0)
plastic, _ = mat("plastic", (0.02, 0.02, 0.025), 0.0, 0.42, coat=0.4)
tank_m, _ = mat("tank", (0.03, 0.03, 0.035), 0.0, 0.35, coat=0.5)
floor, _ = mat("floor", (0.006, 0.006, 0.008), 0.0, 0.4)
steel, _ = mat("steel", (0.8, 0.8, 0.82), 1.0, 0.18)
paint, _ = mat("paint", (0.5, 0.01, 0.01), 0.0, 0.18, coat=1.0)
motor_m, _ = mat("motor", (0.15, 0.15, 0.16), 1.0, 0.3)
hose_hot, hh_b = mat("hosehot", (0.03, 0.03, 0.03), 0.0, 0.5, emis=(1.0, 0.3, 0.05), es=0.0)
hose_cold, hc_b = mat("hosecold", (0.03, 0.03, 0.03), 0.0, 0.5, emis=(0.1, 0.45, 1.0), es=0.0)

# radiator core: alu fins (fine horizontal lines) + vertical tubes, coolant heat glow fades top (hot) -> bottom (cooled)
core = bpy.data.materials.new("core"); core.use_nodes = True
nt = core.node_tree; cb = nt.nodes["Principled BSDF"]
cb.inputs["Metallic"].default_value = 1.0; cb.inputs["Roughness"].default_value = 0.45
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
def stripes(inp, freq):
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = freq
    nt.links.new(inp, mul.inputs[0]); sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SINE"; nt.links.new(mul.outputs[0], sn.inputs[0])
    return sn.outputs[0]
fins = stripes(sep.outputs[2], 900); tubes = stripes(sep.outputs[0], 110)
mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; nt.links.new(fins, mx.inputs[0]); nt.links.new(tubes, mx.inputs[1])
rmp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(mx.outputs[0], rmp.inputs[0])
rmp.color_ramp.elements[0].color = (0.16, 0.16, 0.17, 1); rmp.color_ramp.elements[1].color = (0.62, 0.63, 0.66, 1)
nt.links.new(rmp.outputs[0], cb.inputs["Base Color"])
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
nt.links.new(mx.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], cb.inputs["Normal"])
# heat gradient along object Z (core spans -0.6..0.6)
mr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(sep.outputs[2], mr.inputs[0]); mr.inputs[1].default_value = -0.6; mr.inputs[2].default_value = 0.6
hr = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(mr.outputs[0], hr.inputs[0])
hr.color_ramp.elements[0].color = (0.1, 0.35, 1.0, 1); hr.color_ramp.elements[1].color = (1.0, 0.25, 0.03, 1)
nt.links.new(hr.outputs[0], cb.inputs["Emission Color"])
core_es = cb.inputs["Emission Strength"]; core_es.default_value = 0.0
# fins catch more glow than tubes: multiply emission by (1-mask) softly is overkill; keep uniform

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
def cyl(radius, depth, loc, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    return bpy.context.object
def cyl_between(r, a, b, v=40):
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(r, d.length, (a + b) / 2, (0, 0, 0), v)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); return o
def box(loc, scale, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = scale
    bpy.ops.object.transform_apply(scale=True, rotation=True); return o
def bevel(o, w=0.03):
    m = o.modifiers.new("bv", "BEVEL"); m.width = w; m.segments = 3; return o
def tube_path(pts, r, m):
    for a, b in zip(pts, pts[1:]): finish(cyl_between(r, a, b), m)
    for p in pts[1:-1]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=32, ring_count=16); finish(bpy.context.object, m)

RZ = 0.75                         # radiator centre height
# ---- radiator (downflow): top tank (hot in), core, bottom tank (cooled out) ----
finish(box((0, 0, RZ), (2.2, 0.1, 1.2)), core, False)
finish(bevel(box((0, 0, RZ + 0.7), (2.3, 0.18, 0.2)), 0.04), tank_m)
finish(bevel(box((0, 0, RZ - 0.7), (2.3, 0.18, 0.2)), 0.04), tank_m)
for x in (-1.13, 1.13): finish(box((x, 0, RZ), (0.05, 0.12, 1.2)), steel)
finish(cyl(0.06, 0.1, (0.7, 0, RZ + 0.85)), steel); finish(cyl(0.075, 0.03, (0.7, 0, RZ + 0.91)), steel)   # filler cap
# ---- shroud + puller fan behind the core (engine side, +Y) ----
FY, FX = 0.27, 0.0
sh = box((FX, 0.14, RZ), (2.1, 0.03, 1.25)); boolean(sh, cyl(0.53, 0.3, (FX, 0.14, RZ), (math.pi / 2, 0, 0), 96)); finish(sh, plastic, False)
ring = cyl(0.56, 0.16, (FX, 0.22, RZ), (math.pi / 2, 0, 0), 96); boolean(ring, cyl(0.53, 0.4, (FX, 0.22, RZ), (math.pi / 2, 0, 0), 96)); finish(ring, plastic)
for a in (90, 210, 330):          # motor struts (fixed)
    r = math.radians(a); c = Vector((FX + 0.3 * math.cos(r), 0.36, RZ + 0.3 * math.sin(r)))
    finish(cyl_between(0.018, (FX + 0.1 * math.cos(r), 0.36, RZ + 0.1 * math.sin(r)), (FX + 0.55 * math.cos(r), 0.3, RZ + 0.55 * math.sin(r)), 16), plastic)
finish(cyl(0.11, 0.18, (FX, 0.42, RZ), (math.pi / 2, 0, 0)), motor_m)   # motor (fixed)
bpy.ops.object.empty_add(location=(FX, FY, RZ)); fan = bpy.context.object
hub = cyl(0.12, 0.08, (FX, FY, RZ), (math.pi / 2, 0, 0)); finish(hub, plastic); hub.parent = fan; hub.matrix_parent_inverse = fan.matrix_world.inverted()
NB = 7
for k in range(NB):
    bpy.ops.mesh.primitive_cube_add(size=1); bl = bpy.context.object
    me = bl.data
    # blade: radial along X (0.12..0.51), chord along Z, thin in Y; pitched so that rotation about +Y pushes air towards +Y
    M = Matrix.Rotation(math.radians(360 / NB * k), 4, "Y") @ Matrix.Translation((0.315, 0, 0)) @ Matrix.Rotation(math.radians(-32), 4, "X") \
        @ Matrix.Diagonal((0.39, 0.012, 0.16, 1))
    me.transform(M); bl.location = (FX, FY, RZ)
    finish(bl, plastic, False); bl.parent = fan; bl.matrix_parent_inverse = fan.matrix_world.inverted()
# ---- hoses: upper (hot, engine outlet -> top tank), lower (cooled, bottom tank -> water pump) ----
tube_path([(0.7, 0.0, RZ + 0.72), (0.85, 0.5, RZ + 0.78), (0.6, 1.9, 1.3)], 0.07, hose_hot)
tube_path([(-0.8, 0.0, RZ - 0.72), (-0.85, 0.5, 0.15), (-0.5, 1.82, 0.45)], 0.07, hose_cold)
# ---- engine (transverse I4, simplified) ----
finish(bevel(box((0, 2.4, 0.55), (1.8, 1.0, 1.0))), block_m)
finish(bevel(box((0, 2.4, 1.17), (1.7, 0.9, 0.24))), alu)
finish(bevel(box((0, 2.42, 1.41), (1.55, 0.72, 0.24)), 0.06), cover)
for x in (-0.6, -0.2, 0.2, 0.6): finish(cyl(0.07, 0.12, (x, 2.42, 1.58)), plastic)
finish(cyl(0.28, 0.12, (-0.5, 1.88, 0.45), (math.pi / 2, 0, 0)), steel)     # water pump pulley (fixed in this shot)
# ---- front: bumper beam + grille frame (cut open) ----
grille = box((0, -0.65, RZ - 0.05), (2.5, 0.08, 1.2)); boolean(grille, box((0, -0.65, RZ - 0.05), (2.2, 0.4, 0.9)))
finish(bevel(grille, 0.03), paint)
for z in (-0.25, 0.0, 0.25): finish(box((0, -0.65, RZ - 0.05 + z), (2.2, 0.03, 0.025)), plastic, False)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -0.2)); finish(bpy.context.object, floor, False)

# ---- air particles: blue (outside air) -> orange after crossing the hot core ----
rnd = random.Random(11)
cold_m, _ = mat("air_c", (0.15, 0.55, 1.0), 0, 0.5, emis=(0.15, 0.55, 1.0), es=6.0)
hot_m, _ = mat("air_h", (1.0, 0.3, 0.04), 0, 0.5, emis=(1.0, 0.3, 0.04), es=3.5)
Y0, Y1 = -2.4, 1.25
parts = []
for i in range(90):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.045); oc = bpy.context.object; finish(oc, cold_m)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.045); oh = bpy.context.object; finish(oh, hot_m)
    parts.append(dict(oc=oc, oh=oh, u=rnd.random(), x=rnd.uniform(-0.9, 0.9), z=rnd.uniform(-0.5, 0.5), ram=i >= 45,
                      j=rnd.uniform(0.85, 1.15), spread=(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.1, 0.5))))
def ppos(p):
    u = p["u"]; y = Y0 + (Y1 - Y0) * u
    x, z = p["x"], RZ + p["z"]
    if not p["ram"] and y > -0.2:   # fan air converges to the fan opening then spreads into the bay
        k = ease((y + 0.2) / 0.45) * (1 - ease((y - 0.4) / 0.8)); x *= 1 - 0.52 * k; z = RZ + (z - RZ) * (1 - 0.52 * k)
    if y > 0.4: x += p["spread"][0] * (y - 0.4); z += p["spread"][1] * (y - 0.4)
    return Vector((x, y, z)), y > 0.06

# ---- world, lights, camera ----
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.003, 0.004, 0.007, 1)
def light(loc, energy, color, size, tgt=(0, 0, 0.8)):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return l
light((4.0, 1.0, 6.0), 1500, (1.0, 0.96, 0.92), 4.0)
light((-6.0, -3.0, 3.0), 1700, (0.25, 0.5, 1.0), 2.0)
light((5.0, 4.0, 2.0), 1300, (1.0, 0.45, 0.12), 1.5)
sweep = light((4, -4, 4), 0, (0.8, 0.9, 1.0), 1.0)
bpy.ops.object.light_add(type="POINT", location=(0.6, 0.05, RZ + 0.3)); hot_l = bpy.context.object
hot_l.data.color = (1.0, 0.35, 0.08); hot_l.data.shadow_soft_size = 0.4
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 35; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0

log = []; prev_t = 0.0
FAN_RPS = 2.4                       # visual rotor speed (rev per second of scene time); real fans spin far faster
for f in range(1, N + 1):
    t = (f - 1) / FPS; s = interp(_S, t); dt = t - prev_t; prev_t = t
    fan.rotation_euler = (0, interp(_R, t) * 2 * math.pi * FAN_RPS, 0); fan.keyframe_insert("rotation_euler", frame=f)
    h = heat(t)
    core_es.default_value = 0.25 + 1.1 * h; core_es.keyframe_insert("default_value", frame=f)
    hh_b.inputs["Emission Strength"].default_value = 0.4 + 1.6 * h; hh_b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    hc_b.inputs["Emission Strength"].default_value = 0.5 + 1.2 * fan_cmd(t) * 0.8 + ram(t); hc_b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    hot_l.data.energy = 30 + 90 * h; hot_l.data.keyframe_insert("energy", frame=f)
    fc, rm, sp = fan_cmd(t), ram(t), speed(t)
    for p in parts:
        rate = (0.55 * fc if not p["ram"] else 0) + (1.6 * rm if p["ram"] else 0.6 * rm)
        p["u"] += rate * p["j"] * sp * dt
        if p["u"] > 1: p["u"] -= 1
        active = (fc > 0.15 and not p["ram"]) or (rm > 0.15)
        pos, after = ppos(p); k = min(1, p["u"] / 0.08, (1 - p["u"]) / 0.08)
        for o, on in ((p["oc"], not after), (p["oh"], after)):
            o.location = pos; vis = active and on
            o.scale = (max(0.001, k),) * 3 if vis else (0.001,) * 3
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
    # camera: dramatic low close start on the fan, pull out + orbit, push in for slow-mo, wide for ram air
    target = Vector((0.1, 0.35, RZ - 0.05)).lerp(Vector((0.0, -0.3, RZ)), ease((t - 6.4) / 1.2) * (1 - ease((t - 8.4) / 1.0)))
    ang = math.radians(48 - 26 * (t / DUR))
    dist = 3.7 - 0.5 * ease(t / 2.4) - 0.6 * ease((t - 4.3) / 1.6) + 1.3 * ease((t - 6.5) / 1.4) - 0.9 * ease((t - 9.0) / 2.5)
    hgt = 1.25 + 0.35 * ease(t / 2.4) - 0.3 * ease((t - 4.3) / 1.6)
    cam.location = target + Vector((dist * math.cos(ang), dist * math.sin(ang) + 0.6, hgt))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (Vector((FX, FY, RZ)) - cam.location).length
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f); cam.data.keyframe_insert("dof.focus_distance", frame=f)
    sw = max(0.0, 1 - abs(t - 0.5) / 0.5) + max(0.0, 1 - abs(t - 6.8) / 0.5) + max(0.0, 1 - abs(t - 12.0) / 0.5)
    sweep.location = (5 - 9 * ((t % 3) / 3), -4, 4); sweep.data.energy = 2600 * sw
    sweep.keyframe_insert("location", frame=f); sweep.data.keyframe_insert("energy", frame=f)
    log.append(dict(f=f, t=round(t, 3), fan=round(fc, 3), ram=round(rm, 3), heat=round(h, 3)))
os.makedirs(f"{OUTD}/frames", exist_ok=True)
json.dump(log, open(f"{OUTD}/events.json", "w"))

from bpy_extras.object_utils import world_to_camera_view
if F0 == 1:
    pts = {"fan": (FX + 0.35, FY + 0.05, RZ + 0.25), "radiator": (-0.75, -0.05, RZ + 0.2), "hot": (0.85, 0.5, RZ + 0.78),
           "cold": (-0.85, 0.5, 0.2), "grille": (0.95, -0.65, RZ + 0.3), "motor": (FX, 0.5, RZ), "engine": (0.5, 2.4, 1.5)}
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
