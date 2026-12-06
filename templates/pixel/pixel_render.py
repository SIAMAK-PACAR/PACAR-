"""PACAR PIXEL - Blender (bpy) helpers for the low-res Workbench layer.

Import from a scene script:
    import sys; sys.path.insert(0, "/path/to/templates/pixel"); from pixel_render import *
    setup_scene()                       # 270x480 Workbench, Standard view transform, transparent film, outlines
    m = mat("steel", (0.6, 0.62, 0.66))
    o = cyl("piston", r, depth, loc, m)   # also box(), half_tube(), tube_between(), torus()
    cam = make_camera()
    ...per frame: set object transforms yourself, then
    render_frame(path, set_state, t, dt, k)   # k sub-frames averaged = motion blur for fast parts
    proj(cam, Vector) -> (px, py) in the 270x480 grid (top-left origin)

Rules of the style: low res IS the pixel grid; outline near black; subject fills 60-80 % of the width.
"""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

W, H = 270, 480

def setup_scene(light="STUDIO", outline=(0.02, 0.02, 0.04), cavity=True, shadow=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sh = sc.display.shading
    sh.light = light
    if light == "STUDIO":
        try: sh.studio_light = "outdoor.sl"
        except Exception: pass
    sh.color_type = "MATERIAL"
    sh.show_object_outline = True; sh.object_outline_color = outline
    sh.show_cavity = cavity
    if cavity:
        sh.cavity_type = "BOTH"; sh.cavity_ridge_factor = 1.2; sh.cavity_valley_factor = 1.4
    sh.show_shadows = shadow
    if shadow: sh.shadow_intensity = 0.35
    sc.display.light_direction = (0.45, -0.35, 0.82)
    sc.render.dither_intensity = 0.0
    try: sc.display.render_aa = "OFF"           # hard pixel edges
    except Exception: pass
    return sc

def mat(name, rgb, a=1.0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, a); return m

def _link(o, m=None):
    bpy.context.scene.collection.objects.link(o)
    if m is not None: o.data.materials.append(m)
    return o

def mesh_obj(name, bm, m=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return _link(bpy.data.objects.new(name, me), m)

def box(name, size, loc=(0, 0, 0), m=None, rot=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    o = mesh_obj(name, bm, m); o.location = loc
    if rot is not None: o.rotation_euler = rot
    return o

def cyl(name, r, depth, loc=(0, 0, 0), m=None, seg=20, axis="Z", r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    if axis == "X": bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
    if axis == "Y": bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    o = mesh_obj(name, bm, m); o.location = loc; return o

def half_tube(name, r_in, r_out, depth, m=None, seg=24, keep="+X"):
    """open tube along local Z, only the half with local x>0 (keep='+X') kept: a cutaway liner."""
    bm = bmesh.new()
    sgn = 1 if keep == "+X" else -1
    ang = [(-math.pi / 2 + math.pi * i / seg) for i in range(seg + 1)]
    rings = []
    for z in (-depth / 2, depth / 2):
        ro = [bm.verts.new((sgn * r_out * math.cos(a), r_out * math.sin(a), z)) for a in ang]
        ri = [bm.verts.new((sgn * r_in * math.cos(a), r_in * math.sin(a), z)) for a in ang]
        rings.append((ro, ri))
    (o0, i0), (o1, i1) = rings
    for k in range(seg):
        bm.faces.new((o0[k], o0[k + 1], o1[k + 1], o1[k]))
        bm.faces.new((i0[k + 1], i0[k], i1[k], i1[k + 1]))
        bm.faces.new((o0[k + 1], o0[k], i0[k], i0[k + 1]))
        bm.faces.new((o1[k], o1[k + 1], i1[k + 1], i1[k]))
    for e in (0, seg):   # cut faces
        bm.faces.new((o0[e], i0[e], i1[e], o1[e]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m)

def torus(name, R, r, loc=(0, 0, 0), m=None, axis="X", seg=(28, 10)):
    bm = bmesh.new()
    for i in range(seg[0]):
        pass
    me = bpy.data.meshes.new(name)
    verts, faces = [], []
    for i in range(seg[0]):
        u = 2 * math.pi * i / seg[0]
        for j in range(seg[1]):
            v = 2 * math.pi * j / seg[1]
            x = (R + r * math.cos(v)) * math.cos(u); y = (R + r * math.cos(v)) * math.sin(u); z = r * math.sin(v)
            verts.append((x, y, z))
    for i in range(seg[0]):
        for j in range(seg[1]):
            a = i * seg[1] + j; b = ((i + 1) % seg[0]) * seg[1] + j
            c = ((i + 1) % seg[0]) * seg[1] + (j + 1) % seg[1]; d = i * seg[1] + (j + 1) % seg[1]
            faces.append((a, b, c, d))
    me.from_pydata(verts, [], faces); me.update(); bm.free()
    o = _link(bpy.data.objects.new(name, me), m); o.location = loc
    if axis == "X": o.rotation_euler = (0, math.pi / 2, 0)
    if axis == "Y": o.rotation_euler = (math.pi / 2, 0, 0)
    return o

def tube_between(name, p0, p1, r, m=None, seg=12):
    """cylinder from p0 to p1 (for rods, pipes). Returns object; use place_between() to move it each frame."""
    o = cyl(name, r, 1.0, (0, 0, 0), m, seg=seg); place_between(o, p0, p1); return o

def place_between(o, p0, p1, width_scale=None):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    o.location = (p0 + p1) / 2
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    s = o.scale.copy(); o.scale = (s.x if width_scale is None else width_scale[0], s.y if width_scale is None else width_scale[1], d.length)

def pipe_path(name, pts, r, m=None):
    return [tube_between(f"{name}{i}", a, b, r, m) for i, (a, b) in enumerate(zip(pts, pts[1:]))] + \
           [_sphere(f"{name}j{i}", p, r, m) for i, p in enumerate(pts[1:-1])]

def _sphere(name, loc, r, m=None):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
    o = mesh_obj(name, bm, m); o.location = loc; return o
sphere = _sphere

def make_camera(lens=50):
    cd = bpy.data.cameras.new("cam"); cd.lens = lens; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
    c = bpy.data.objects.new("cam", cd); bpy.context.scene.collection.objects.link(c)
    bpy.context.scene.camera = c; return c

def aim(cam, pos, target, lens=None, roll=0.0):
    cam.location = Vector(pos)
    d = Vector(target) - Vector(pos)
    q = d.to_track_quat("-Z", "Y"); cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = q @ Matrix.Rotation(roll, 4, "Z").to_quaternion()
    if lens: cam.data.lens = lens

def proj(cam, p):
    sc = bpy.context.scene; bpy.context.view_layer.update()
    v = world_to_camera_view(sc, cam, Vector(p))
    return (float(v.x * W), float((1 - v.y) * H), float(v.z))

def render_frame(path, set_state, t, dt, k=1, shutter=0.6):
    """set_state(t) poses the scene. k>1 renders k sub-frames over shutter*dt and averages (motion blur)."""
    sc = bpy.context.scene
    if k <= 1:
        set_state(t); sc.render.filepath = path; bpy.ops.render.render(write_still=True); return
    from PIL import Image
    acc = None
    for i in range(k):
        ts = t + (i / (k - 1) - 0.5) * shutter * dt
        set_state(ts); sc.render.filepath = path + f".sub{i}.png"; bpy.ops.render.render(write_still=True)
        a = np.asarray(Image.open(sc.render.filepath).convert("RGBA")).astype(np.float32)
        a[..., :3] *= a[..., 3:4] / 255.0                       # premultiply
        acc = a if acc is None else acc + a
        import os; os.remove(sc.render.filepath)
    acc /= k
    rgb = np.where(acc[..., 3:4] > 0, acc[..., :3] / np.maximum(acc[..., 3:4], 1e-3) * 255.0, 0)
    out = np.concatenate([np.clip(rgb, 0, 255), acc[..., 3:4]], -1).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(path)
