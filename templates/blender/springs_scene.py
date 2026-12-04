"""PACAR Tuning Truth: cut springs vs lowering springs vs coilovers. Three MacPherson-style struts side by side.
Left: stock damper + stock spring that gets 1 of 6 coils cut (5 left -> ~20% stiffer, car drops, cut end loose at full droop).
Middle: stock damper + shorter lowering spring (already lowered). Right: full-length adjustable coilover: the damper body
screws down into its threaded lower mount, so the car drops but bump travel (body top -> bump stop) stays the same.
Top mounts/strut towers = chassis; knuckle + damper body move with the wheel. Bump stops compress only on contact.
usage: python3 springs_scene.py <samples> <percent> <frame_start> <frame_end>"""
import bpy, math, sys, time, json, random, os
from mathutils import Vector

SAMPLES, PCT, F0, F1 = [int(v) for v in sys.argv[-4:]]
FPS, N = 24, 300
DUR = N / FPS
OUTD = "/home/claude/blender/springs"

def speed(t):  # slow motion 4.9-7.3 s
    segs = [(0, 1), (4.6, 1), (4.9, 0.25), (7.2, 0.25), (7.5, 1), (99, 1)]
    for (a, wa), (b, wb) in zip(segs, segs[1:]):
        if a <= t < b: return wa + (wb - wa) * (t - a) / (b - a)
    return 1
_S = [0.0]; _DT = 1 / 480
for i in range(int((DUR + 2) / _DT)): _S.append(_S[-1] + speed((i + 0.5) * _DT) * _DT)
def simt(t):
    x = t / _DT; i = min(int(x), len(_S) - 2); return _S[i] + (_S[i + 1] - _S[i]) * (x - i)
def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def hsin(t, a, d):  # half-sine bump 0..1..0 over [a, a+d]
    return math.sin(math.pi * (t - a) / d) if a <= t <= a + d else 0.0

S_B = simt(5.0)
def wheel(t):  # requested wheel travel (+ = bump, - = droop), same road for all three struts
    s = simt(t)
    w = 0.7 * hsin(t, 0.25, 0.6) - 0.25 * hsin(t, 0.85, 0.4)          # hook: quick real-speed bump
    w += 1.25 * hsin(s, S_B, 0.42) - 0.6 * hsin(s, S_B + 0.42, 0.34)   # big bump + dip (slow motion)
    w += 0.15 * hsin(s, S_B + 0.76, 0.25)                               # settle
    w += 0.55 * hsin(t, 8.4, 0.5)                                       # light bump, real speed
    w += 0.95 * hsin(t, 11.55, 0.55)                                    # final bump, real speed
    return w

T_CUT0, T_CUT1, T_DROP0, T_DROP1 = 2.55, 3.15, 3.25, 3.85     # cut, then car settles
T_ADJ0, T_ADJ1 = 3.3, 4.4                                        # coilover screwed down
T_KNOB0, T_KNOB1 = 10.0, 11.1                                    # damping knob clicks
LOW = 0.6; TOP_STOCK = 4.6; BS_LEN = 0.35; BS_MIN = 0.15

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"

def mat(name, color, metal=0.0, rough=0.4, coat=0.0, emis=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1); b.inputs["Emission Strength"].default_value = es
    return m, b
chrome, _ = mat("chrome", (0.9, 0.9, 0.92), 1.0, 0.08)
steel, _ = mat("steel", (0.62, 0.63, 0.66), 1.0, 0.3)
dark, _ = mat("dark", (0.05, 0.05, 0.055), 0.6, 0.35, coat=0.4)
paint, _ = mat("paint", (0.55, 0.02, 0.015), 0.0, 0.2, coat=1.0)
stockspr, _ = mat("stockspr", (0.04, 0.04, 0.045), 0.3, 0.35, coat=0.6)
lowspr, _ = mat("lowspr", (0.02, 0.18, 0.75), 0.0, 0.25, coat=1.0)
coilspr, _ = mat("coilspr", (0.85, 0.06, 0.04), 0.0, 0.22, coat=1.0)
coilbody, _ = mat("coilbody", (0.12, 0.25, 0.75), 1.0, 0.25)
gold, _ = mat("gold", (0.95, 0.62, 0.15), 1.0, 0.25)
rubber, _ = mat("rubber", (0.02, 0.02, 0.02), 0.0, 0.7)
floor, _ = mat("floor", (0.006, 0.006, 0.008), 0.0, 0.6)
cutglow, cutglow_b = mat("cutglow", (1.0, 0.4, 0.05), 0.0, 0.4, emis=(1.0, 0.35, 0.05), es=0.0)
spark_m, _ = mat("spark", (1.0, 0.6, 0.15), 0.0, 0.5, emis=(1.0, 0.55, 0.12), es=25.0)
bsm = []
for k in range(3):
    bsm.append(mat(f"bstop{k}", (0.85, 0.65, 0.05), 0.0, 0.6, emis=(1.0, 0.05, 0.02), es=0.0))

# thread texture for coilover body / perch (helical stripes)
def threaded(name, base, pitch=0.035):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    at = nt.nodes.new("ShaderNodeMath"); at.operation = "ARCTAN2"; nt.links.new(sep.outputs[1], at.inputs[0]); nt.links.new(sep.outputs[0], at.inputs[1])
    a2 = nt.nodes.new("ShaderNodeMath"); a2.operation = "MULTIPLY"; a2.inputs[1].default_value = pitch / (2 * math.pi); nt.links.new(at.outputs[0], a2.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(sep.outputs[2], ad.inputs[0]); nt.links.new(a2.outputs[0], ad.inputs[1])
    dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "MULTIPLY"; dv.inputs[1].default_value = 2 * math.pi / pitch; nt.links.new(ad.outputs[0], dv.inputs[0])
    sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SINE"; nt.links.new(dv.outputs[0], sn.inputs[0])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.01
    nt.links.new(sn.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.28
    return m
thr_body = threaded("thrbody", (0.12, 0.25, 0.75)); thr_gold = threaded("thrgold", (0.95, 0.62, 0.15))

def finish(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    if smooth:
        try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        except Exception: bpy.ops.object.shade_smooth()
    o.select_set(False); return o
def cyl(radius, depth, loc, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    return bpy.context.object
def box(loc, scale):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = scale
    bpy.ops.object.transform_apply(scale=True); return o
def bevel(o, w=0.03):
    m = o.modifiers.new("bv", "BEVEL"); m.width = w; m.segments = 3; return o
def empty(loc=(0, 0, 0)):
    bpy.ops.object.empty_add(location=loc); return bpy.context.object
def parent(o, p):
    o.parent = p; o.location = o.location - p.location; return o
def spring(R, r, coils, m, name):
    bpy.ops.mesh.primitive_circle_add(vertices=20, radius=r, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.name = name
    bpy.ops.object.transform_apply(rotation=True)
    for v in o.data.vertices: v.co.x += R
    # fill not needed: screw sweeps the ring into a tube
    sm = o.modifiers.new("Screw", "SCREW"); sm.angle = 2 * math.pi; sm.steps = 64; sm.render_steps = 64
    sm.iterations = coils; sm.screw_offset = 0.5; sm.use_normal_calculate = True; sm.use_smooth_shade = True
    o.data.materials.append(m); return o

XS = (-1.15, 0.0, 1.15)
STR = []
for k, x in enumerate(XS):
    s = {}
    # wheel side (moves with wheel travel): knuckle, hub, lower mount
    wh = empty((x, 0, 0)); s["wheel"] = wh
    parent(finish(bevel(box((x, 0, 0.2), (0.62, 0.5, 0.55)), 0.05), dark), wh)
    parent(finish(cyl(0.3, 0.12, (x, -0.31, 0.15), (math.pi / 2, 0, 0), 64), steel), wh)      # hub flange
    parent(finish(cyl(0.12, 0.1, (x, -0.4, 0.15), (math.pi / 2, 0, 0)), chrome), wh)
    for j in range(5):
        a = 2 * math.pi * j / 5
        parent(finish(cyl(0.028, 0.16, (x + 0.2 * math.cos(a), -0.42, 0.15 + 0.2 * math.sin(a)), (math.pi / 2, 0, 0), 16), chrome), wh)
    # damper body (moves with wheel; on the coilover it also slides down into its threaded lower mount)
    bd = empty((x, 0, 0)); s["body"] = bd
    if k < 2:
        parent(finish(cyl(0.22, 2.3, (x, 0, 0.4 + 1.15)), dark), bd)
        parent(finish(cyl(0.44, 0.06, (x, 0, 1.3)), steel), bd)                                     # welded lower spring seat
        parent(finish(cyl(0.12, 0.05, (x, 0, 2.725)), steel), bd)                                   # body cap / rod seal
        s["seat_rel"] = 1.33; s["body_top"] = 2.75
    else:
        parent(finish(cyl(0.29, 0.75, (x, 0, 0.42 + 0.0)), dark), wh)                               # threaded lower mount (on knuckle)
        parent(finish(cyl(0.31, 0.08, (x, 0, 0.83)), gold), wh)                                    # lock ring
        th = finish(cyl(0.2, 2.0, (x, 0, 0.7 + 1.0), (0, 0, 0), 64), thr_body); parent(th, bd)   # threaded body
        parent(finish(cyl(0.34, 0.12, (x, 0, 1.86), (0, 0, 0), 64), thr_gold), bd)               # threaded spring perch
        parent(finish(cyl(0.36, 0.04, (x, 0, 1.93)), gold), bd)
        parent(finish(cyl(0.11, 0.05, (x, 0, 2.725)), steel), bd)
        s["seat_rel"] = 1.95; s["body_top"] = 2.75
    # chassis side (strut tower): tower plate, top mount, upper seat, rod, bump stop
    ch = empty((x, 0, TOP_STOCK)); s["top"] = ch
    parent(finish(bevel(box((x, 0.05, TOP_STOCK + 0.32), (1.02, 1.0, 0.14)), 0.04), paint), ch)
    parent(finish(cyl(0.3, 0.12, (x, 0, TOP_STOCK + 0.19)), rubber), ch)
    parent(finish(cyl(0.44 if k < 2 else 0.36, 0.06, (x, 0, TOP_STOCK - 0.03)), steel), ch)      # upper spring seat
    parent(finish(cyl(0.06, 2.6, (x, 0, TOP_STOCK - 1.3)), chrome), ch)  # piston rod
    parent(finish(cyl(0.07, 0.1, (x, 0, TOP_STOCK + 0.44), (0, 0, 0), 6), steel), ch)           # top nut
    if k == 2:
        kn = finish(cyl(0.09, 0.1, (x, 0, TOP_STOCK + 0.54), (0, 0, 0), 24), gold); parent(kn, ch)  # damping knob
        mk = finish(box((x + 0.05, 0, TOP_STOCK + 0.6), (0.08, 0.025, 0.02)), chrome); mk.parent = kn; mk.location = mk.location - kn.location
        s["knob"] = kn
    # bump stop: hangs on the rod under the top mount; scale in Z about its top when squeezed
    bt = empty((x, 0, TOP_STOCK - 0.06)); s["bs"] = bt
    o = finish(cyl(0.12, BS_LEN, (x, 0, TOP_STOCK - 0.06 - BS_LEN / 2), (0, 0, 0), 32), bsm[k][0]); parent(o, bt)
    for j in range(3):
        parent(finish(cyl(0.135, 0.03, (x, 0, TOP_STOCK - 0.06 - 0.09 - 0.09 * j), (0, 0, 0), 32), bsm[k][0]), bt)
    STR.append(s)

# springs (origin = bottom of wire on the lower seat; height set by screw_offset per frame)
WR = (0.065, 0.065, 0.05)
SP = [spring(0.38, 0.065, 6, stockspr, "stock6"), spring(0.38, 0.065, 6, lowspr, "low6"), spring(0.29, 0.05, 7, coilspr, "coil7")]
cut5 = spring(0.38, 0.065, 5, stockspr, "cut5")
for o, x in zip(SP, XS): o.location.x = x
cut5.location.x = XS[0]
# cut glow ring on the top coil + sparks
bpy.ops.mesh.primitive_torus_add(major_radius=0.38, minor_radius=0.08, location=(XS[0], 0, 4.3)); glow = finish(bpy.context.object, cutglow)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -1.25)); finish(bpy.context.object, floor, False)

rnd = random.Random(11)
SPK = []
CUTP = Vector((XS[0] + 0.38, -0.05, 4.32))
for i in range(46):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, segments=8, ring_count=6); o = bpy.context.object; finish(o, spark_m)
    o.scale = (1, 1, 2.2)
    SPK.append(dict(o=o, t0=T_CUT0 + rnd.uniform(0, T_CUT1 - T_CUT0 - 0.15), v=Vector((rnd.uniform(0.6, 2.6), rnd.uniform(-2.2, -0.4), rnd.uniform(-0.2, 2.2))), life=rnd.uniform(0.35, 0.6)))

# ---------------- world, lights, camera ----------------
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.003, 0.004, 0.007, 1)
def light(loc, energy, color, size, tgt=(0, 0, 2.5)):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return l
light((-2.5, -7.0, 7.0), 1800, (1.0, 0.96, 0.92), 4.0)
light((-6.0, 3.0, 4.0), 2400, (0.25, 0.5, 1.0), 2.0)
light((6.0, 3.0, 5.0), 2200, (1.0, 0.45, 0.12), 2.0)
light((0, 4, 8), 900, (0.9, 0.9, 1.0), 3.0)
sweep = light((-4, -5, 4), 0, (0.8, 0.9, 1.0), 1.0)
bpy.ops.object.light_add(type="POINT", location=(CUTP.x, CUTP.y - 0.3, CUTP.z)); cut_l = bpy.context.object
cut_l.data.color = (1.0, 0.45, 0.1); cut_l.data.shadow_soft_size = 0.1
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 35; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6

FL = {"cut": 2.85, "low": 3.5, "coil": 3.2}   # free lengths (cut spring is short: loose at full droop)
log = []
for f in range(1, N + 1):
    t = (f - 1) / FPS; s = simt(t); wq = wheel(t)
    ev = dict(f=f, t=round(t, 3), w=round(wq, 3))
    for k, st in enumerate(STR):
        # static chassis height + coilover adjust offset
        if k == 0: top = TOP_STOCK - LOW * ease((t - T_DROP0) / (T_DROP1 - T_DROP0)); adj = 0
        elif k == 1: top = TOP_STOCK - LOW; adj = 0
        else: a = ease((t - T_ADJ0) / (T_ADJ1 - T_ADJ0)); top = TOP_STOCK - LOW * a; adj = LOW * a
        gap = (top - 0.06 - BS_LEN) - st["body_top"] + adj * 0          # body-top to bump-stop gap at static
        gap = (top - 0.06 - BS_LEN) - (st["body_top"] - adj)
        wa = wq; squeeze = 0.0; jolt = 0.0
        if wq > gap:                                          # contact with the bump stop
            squeeze = min(wq - gap, BS_LEN - BS_MIN); wa = gap + squeeze; jolt = wq - wa   # rest goes into the chassis
        top_now = top + jolt
        st["wheel"].location = (XS[k], 0, wa); st["wheel"].keyframe_insert("location", frame=f)
        st["body"].location = (XS[k], 0, wa - adj); st["body"].keyframe_insert("location", frame=f)
        st["top"].location = (XS[k], 0, top_now); st["top"].keyframe_insert("location", frame=f)
        st["bs"].location = (XS[k], 0, top_now - TOP_STOCK + TOP_STOCK - 0.06); st["bs"].keyframe_insert("location", frame=f)
        st["bs"].scale = (1 + 0.5 * squeeze / (BS_LEN - BS_MIN), 1 + 0.5 * squeeze / (BS_LEN - BS_MIN), (BS_LEN - squeeze) / BS_LEN)
        st["bs"].keyframe_insert("scale", frame=f)
        b = bsm[k][1]; b.inputs["Emission Strength"].default_value = 14.0 * min(1, squeeze / 0.06)
        b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        lo = wa - adj + st["seat_rel"]; hi = top_now - 0.06
        dist = hi - lo
        if k == 0:
            cut = t >= T_CUT1
            L = min(FL["cut"], dist) if cut else dist
            for o, vis in ((SP[0], not cut), (cut5, cut)):
                o.hide_render = not vis; o.hide_viewport = not vis
                o.keyframe_insert("hide_render", frame=f)
                o.location = (XS[0], 0, lo + WR[0]); o.keyframe_insert("location", frame=f)
                n = 6 if o is SP[0] else 5
                o.modifiers["Screw"].screw_offset = (L - 2 * WR[0]) / n
                o.keyframe_insert('modifiers["Screw"].screw_offset', frame=f)
            ev["gap_cut"] = round(dist - L, 3)
        else:
            o = SP[k]; n = 6 if k == 1 else 7; L = dist
            o.location = (XS[k], 0, lo + WR[k]); o.keyframe_insert("location", frame=f)
            o.modifiers["Screw"].screw_offset = (L - 2 * WR[k]) / n; o.keyframe_insert('modifiers["Screw"].screw_offset', frame=f)
        ev[f"sq{k}"] = round(squeeze, 3); ev[f"jolt{k}"] = round(jolt, 3); ev[f"top{k}"] = round(top_now, 3)
        if k == 2:
            kk = ease((t - T_KNOB0) / (T_KNOB1 - T_KNOB0)); clicks = math.floor(kk * 8 + 1e-6)
            st["knob"].rotation_euler = (0, 0, -clicks * math.radians(30)); st["knob"].keyframe_insert("rotation_euler", frame=f)
            for fc in []: pass
            ev["clicks"] = clicks
    # cut glow follows the left tower (only during the cut)
    gl = max(0.0, min(1, (t - T_CUT0) / 0.1, (T_CUT1 + 0.25 - t) / 0.3))
    glow.location = (XS[0], 0, STR[0]["top"].location.z - 0.06 - 0.28); glow.keyframe_insert("location", frame=f)
    glow.scale = (1, 1, 1) if gl > 0.01 else (0.001,) * 3; glow.keyframe_insert("scale", frame=f)
    cutglow_b.inputs["Emission Strength"].default_value = 18 * gl; cutglow_b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    cut_l.data.energy = 220 * gl * (0.7 + 0.3 * math.sin(t * 90)); cut_l.data.keyframe_insert("energy", frame=f)
    for p in SPK:
        age = t - p["t0"]
        if 0 <= age <= p["life"]:
            pos = CUTP + p["v"] * age + Vector((0, 0, -4.9 * age * age)); p["o"].location = pos
            d = p["v"] + Vector((0, 0, -9.8 * age)); p["o"].rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            sc_ = max(0.001, 1 - age / p["life"]); p["o"].scale = (sc_, sc_, 2.2 * sc_)
        else:
            p["o"].scale = (0.001,) * 3
        p["o"].keyframe_insert("location", frame=f); p["o"].keyframe_insert("rotation_euler", frame=f); p["o"].keyframe_insert("scale", frame=f)
    ev["glow"] = round(gl, 3)
    # camera: push-in, drift to the cut, close on the bump stops in slow motion, pull back, end orbit
    tgt = Vector((0, 0, 3.7))
    tgt = tgt.lerp(Vector((-0.6, 0, 4.1)), ease((t - 2.2) / 0.6) * (1 - ease((t - 3.9) / 0.7)))
    tgt = tgt.lerp(Vector((-0.1, 0, 3.9)), ease((t - 4.7) / 0.5) * (1 - ease((t - 7.6) / 0.8)))
    dist = 11.0 - 2.0 * ease(t / 2.2) - 2.0 * ease((t - 2.2) / 0.6) + 2.0 * ease((t - 3.9) / 0.7) \
        - 1.2 * ease((t - 4.7) / 0.5) + 1.2 * ease((t - 7.6) / 0.8) - 0.6 * ease((t - 8.5) / 4)
    ang = math.radians(-90 - 16 + 12 * ease(t / 6) + 10 * ease((t - 8) / 4.5))
    hgt = 0.9 + 0.4 * math.sin(t * 0.4)
    cam.location = tgt + Vector((dist * math.cos(ang), dist * math.sin(ang), hgt))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (tgt - cam.location).length
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f); cam.data.keyframe_insert("dof.focus_distance", frame=f)
    sw = max(0.0, 1 - abs(t - 0.35) / 0.4) + max(0.0, 1 - abs(t - 9.8) / 0.5) + max(0.0, 1 - abs(t - 12.4) / 0.5)
    sweep.location = (-5 + 10 * ((t % 3) / 3), -5, 5); sweep.data.energy = 3000 * sw
    sweep.keyframe_insert("location", frame=f); sweep.data.keyframe_insert("energy", frame=f)
    log.append(ev)
os.makedirs(f"{OUTD}/frames", exist_ok=True)
json.dump(log, open(f"{OUTD}/events.json", "w"))

from bpy_extras.object_utils import world_to_camera_view
if F0 == 1:
    proj = []
    for f in range(1, N + 1):
        sc.frame_set(f); row = {}
        for k in range(3):
            st = STR[k]; wz = st["wheel"].location.z; tz = st["top"].location.z
            row[f"hub{k}"] = (XS[k], -0.45, wz + 0.15); row[f"tower{k}"] = (XS[k], -0.5, tz + 0.39)
            row[f"bs{k}"] = (XS[k] + 0.12, 0, tz - 0.25); row[f"spring{k}"] = (XS[k] + 0.38, -0.1, (tz + wz) / 2 + 0.5)
            row[f"perch{k}"] = (XS[k] + 0.34, -0.2, st["body"].location.z + st["seat_rel"])
        row["stock"] = [(-1.8, -0.5, TOP_STOCK + 0.39), (1.8, -0.5, TOP_STOCK + 0.39)]
        row["low"] = [(-1.8, -0.5, TOP_STOCK - LOW + 0.39), (1.8, -0.5, TOP_STOCK - LOW + 0.39)]
        row["knob"] = (XS[2], 0, st["top"].location.z + 0.55); row["cut"] = tuple(CUTP)
        out = {}
        for n_, p in row.items():
            ps = p if isinstance(p, list) else [p]
            vs = []
            for q in ps:
                v = world_to_camera_view(sc, cam, Vector(q)); vs.append([round(v.x, 4), round(1 - v.y, 4)])
            out[n_] = vs if isinstance(p, list) else vs[0]
        proj.append(out)
    json.dump(proj, open(f"{OUTD}/proj.json", "w"))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
frames = [int(a) for a in os.environ.get("FRAMES", "").split(",") if a] or range(F0, F1 + 1)
for f in frames:
    if os.path.exists(f"{OUTD}/frames/f{f:04d}.jpg") and not os.environ.get("FORCE"): continue
    sc.frame_set(f)
    sc.render.filepath = f"{OUTD}/frames/f{f:04d}.jpg"
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"frame {f} {time.time() - t0:.1f}s", flush=True)
