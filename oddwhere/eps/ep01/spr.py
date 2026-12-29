import os,bpy,math
from mathutils import Vector,noise
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;col=S.collection
def mat(n,c,rough=.7,c2=None,scale=6,bump=.3,bs=40,metal=0,coat=0,sss=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=N['Principled BSDF'] if 'Principled BSDF' in N else next(x for x in N if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=coat
    if sss:b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Scale'].default_value=.05
    g=N.new('ShaderNodeNewGeometry')
    if c2:
        t=N.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=5;L.new(g.outputs['Position'],t.inputs['Vector'])
        r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.68;r.color_ramp.elements[0].color=(*c,1);r.color_ramp.elements[1].color=(*c2,1);L.new(t.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        t=N.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=bs;t.inputs['Detail'].default_value=6;L.new(g.outputs['Position'],t.inputs['Vector'])
        p=N.new('ShaderNodeBump');p.inputs['Strength'].default_value=bump;p.inputs['Distance'].default_value=.05;L.new(t.outputs[0],p.inputs['Height']);L.new(p.outputs[0],b.inputs['Normal'])
    return m
GOLD=mat('gold',(1.0,.40,.006),.30,None,bump=.35,bs=9,metal=.7,coat=.3)
_b=next(x for x in GOLD.node_tree.nodes if x.type=='BSDF_PRINCIPLED');_b.inputs['Emission Color'].default_value=(1,.30,.0,1);_b.inputs['Emission Strength'].default_value=.22

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1);o=bpy.context.object
for v in o.data.vertices:
    d=v.co.normalized();v.co=d*(1+.34*noise.noise(d*1.4+Vector((9,0,0)))+.16*noise.noise(d*3.1));v.co.z*=.78
o.data.materials.append(GOLD);o.data.shade_smooth()
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;b=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND');b.inputs[0].default_value=(.16,.45,.5,1)
l=bpy.data.lights.new('s','SUN');l.energy=6.5;l.color=(1,.89,.74);q=bpy.data.objects.new('s',l);col.objects.link(q);q.rotation_euler=(math.radians(50),0,math.radians(-38))
c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=2.9;q=bpy.data.objects.new('c',c);col.objects.link(q);q.location=(0,-8,0);q.rotation_euler=(math.pi/2,0,0);S.camera=q
S.render.engine='CYCLES';S.cycles.samples=32;S.cycles.use_denoising=True;S.render.film_transparent=True;S.render.resolution_x=S.render.resolution_y=160;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Punchy';S.view_settings.exposure=.12
S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA'
for i in range(8):
    o.rotation_euler=(i*.785,i*.785*.5,.4);S.render.filepath=os.path.abspath(f'spr/{i}.png');bpy.ops.render.render(write_still=True)
