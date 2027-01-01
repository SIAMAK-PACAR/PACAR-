"""PACAR poster Short: halogen vs xenon vs LED. A half-cut parabolic headlight reflector; the light source in its focus swaps.
Re-uses turbo.py helpers (mat, mesh, lathe round x, obj). Optical axis = x (light goes +x), cut plane y=0, camera looks along +y."""
import sys, os, math, json, numpy as np
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'turbo.py')).read(); exec(src[:src.index("root=bpy.data.objects.new")])
import head_tl as TL
from head_tl import ss, F, XR, RR
def empty(name,parent=None):
    o=bpy.data.objects.new(name,None); S.collection.objects.link(o); o.parent=parent; o.rotation_mode='XYZ'; return o
root=empty('root'); front=empty('front',root)
# colour world: forest green / hot pink / lemon / cream
CHROME=['#3B4A56','#8FA3B2','#D8E6EE','#FFFFFF']; HOUS=['#0E2A22','#1D4A3B','#2F7059','#7FBF9F']; LENS=['#5FA6A0','#8ED0C6','#C8F0E6','#F4FFFB']
BASE=['#2A1830','#6B3A6E','#B977B4','#F2C9EA']; METAL=['#5A4A2E','#A8915C','#E8D49A','#FFF6D6']; DARK=['#0B1612','#15261F','#24402F','#3C6650']
def glassmat(name,tones,alpha=.55):
    m=mat(name,tones); n=m.node_tree.nodes; l=m.node_tree.links; out=[x for x in n if x.type=='OUTPUT_MATERIAL'][0]; sh=out.inputs[0].links[0].from_socket
    t=n.new('ShaderNodeBsdfTransparent'); ms=n.new('ShaderNodeMixShader'); ms.inputs[0].default_value=alpha; l.new(sh,ms.inputs[1]); l.new(t.outputs[0],ms.inputs[2]); l.new(ms.outputs[0],out.inputs[0]); return m
def setcol(m,c):
    for e in m.node_tree.nodes:
        if e.type=='VALTORGB':
            for k in e.color_ramp.elements: k.color=hexc(c)
def mix(a,b,u):
    a=[int(a[i:i+2],16) for i in(1,3,5)]; b=[int(b[i:i+2],16) for i in(1,3,5)]; return '#%02X%02X%02X'%tuple(int(x+(y-x)*u) for x,y in zip(a,b))
# ---- reflector: thin paraboloid shell with a hole in the vertex for the bulb
def para(r): return r*r/(4*F)
N=18; rs=[.30+(RR-.30)*i/N for i in range(N+1)]
prof=[(para(r),r) for r in rs]+[(XR+.02,RR+.07),(XR-.09,RR+.07)]+[(para(r)-.08,r+.02) for r in rs[::-1]]
for cut,par in((1,root),(-1,front)):
    obj('refl',lathe(prof,128),mat('refl',CHROME,cut),par)
    hp=[(-.95,.36),(-.95,2.02),(-.78,2.18),(1.70,2.18),(1.70,2.06),(-.82,2.06),(-.82,.36)]
    obj('hous',lathe(hp,128),mat('hous',HOUS,cut),par)
    obj('bezel',lathe([(XR-.06,RR+.06),(XR-.06,2.07),(XR+.05,2.07),(XR+.05,RR+.06)],128),mat('bez',DARK,cut),par)
    obj('cap',lathe([(-.86,.36),(-.86,.52),(para(.52)-.08,.52),(para(.36)-.08,.36)],64),mat('neck',HOUS,cut),par)
lens=obj('lens',lathe([(1.69,.0001),(1.69,2.20),(1.80,2.22),(1.98,2.0),(2.10,1.45),(2.16,.0001)],128),glassmat('lens',LENS,.82),front)
for k in range(5):   # raised flutes on the lens so it reads as glass
    z=-1.6+.8*k; w=math.sqrt(max(.01,2.0**2-z*z))
    V=[(2.0,-w,z-.05),(2.0,w,z-.05),(2.0,w,z+.05),(2.0,-w,z+.05)]
    obj('fl',(V,[(0,1,2,3)]),mat('flm',['#E4FFF8']*4),front,smooth=False,fix=False)
# a pink stripe band round the housing
for cut,par in((1,root),(-1,front)):
    obj('hst',lathe([(.9,2.18),(.9,2.20),(1.15,2.20),(1.15,2.18)],128),mat('hst',['#FF4F8B']*4,cut),par,fix=False)
    obj('hst2',lathe([(1.22,2.18),(1.22,2.20),(1.30,2.20),(1.30,2.18)],128),mat('hst2',['#FFE14D']*4,cut),par,fix=False)
# ---- the sources (each on its own empty, slides back along -x)
def helix(x0,x1,r,turns,rt,n=200,m=10):
    V=[];Fc=[]
    for i in range(n+1):
        u=i/n; a=2*math.pi*turns*u; c=Vector((x0+(x1-x0)*u,r*math.cos(a),r*math.sin(a)))
        tng=Vector(((x1-x0),-r*2*math.pi*turns*math.sin(a),r*2*math.pi*turns*math.cos(a))).normalized(); nr=Vector((0,math.cos(a),math.sin(a))); b=tng.cross(nr)
        for j in range(m): q=2*math.pi*j/m; V.append(tuple(c+rt*(math.cos(q)*nr+math.sin(q)*b)))
    for i in range(n):
        for j in range(m): Fc.append((i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j))
    return V,Fc
def rod(x0,z0,x1,z1,r=.014,n=10,y=0):
    V=[];Fc=[]; d=Vector((x1-x0,0,z1-z0)); L=d.length; d.normalize(); a=Vector((0,1,0)); b=d.cross(a)
    for p in((x0,y,z0),(x1,y,z1)):
        for j in range(n): q=2*math.pi*j/n; V.append(tuple(Vector(p)+r*(math.cos(q)*a+math.sin(q)*b)))
    for j in range(n): Fc.append((j,(j+1)%n,n+(j+1)%n,n+j))
    Fc+= [tuple(range(n))[::-1],tuple(range(n,2*n))]
    return V,Fc
def box(name,x0,x1,y0,y1,z0,z1,m,parent,bev=0):
    V=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]
    Fc=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=obj(name,(V,Fc),m,parent,smooth=False)
    if bev: d=o.modifiers.new('b','BEVEL'); d.width=bev; d.segments=2
    return o
SRC={k:empty(k,root) for k in('hal','xen','led','ret')}
metal=mat('metal',METAL); basem=mat('base',BASE); glass=glassmat('glass',['#7FB7C9','#BFE4EE','#E8FAFF','#FFFFFF'],.35)
# halogen (single-filament, axial coil like a low/high beam bulb)
h=SRC['hal']
obj('hb',lathe([(-1.32,.0001),(-1.32,.25),(-1.0,.25),(-1.0,.31),(-.93,.31),(-.93,.17),(.02,.17),(.08,.13),(.14,.13),(.14,.0001)],48),metal,h)
obj('hg',lathe([(.12,.0001),(.12,.145),(.86,.145),(.96,.10),(1.01,.0001)],48),glass,h)
film=mat('fil',['#6A2A10']*4); obj('coil',helix(F-.13,F+.13,.034,9,.011),film,h,smooth=False)
obj('lead1',rod(.14,.07,F-.13,.034),mat('wire',['#C9B98C']*4),h,smooth=False); obj('lead2',rod(.14,-.07,F+.16,-.07),mat('wire2',['#C9B98C']*4),h,smooth=False)
obj('lead3',rod(F+.16,-.07,F+.13,-.034),mat('wire3',['#C9B98C']*4),h,smooth=False)
# xenon (burner: quartz tube with a bulb in the middle, two electrodes, return wire outside)
x=SRC['xen']
obj('xb',lathe([(-1.32,.0001),(-1.32,.30),(-.93,.30),(-.93,.21),(-.06,.21),(0.0,.11),(0.0,.0001)],48),basem,x)
obj('xq',lathe([(0,.0001),(0,.055),(F-.15,.055),(F-.08,.10),(F+.08,.10),(F+.15,.055),(1.05,.055),(1.08,.0001)],48),glass,x)
elm=mat('el',['#DDE6F0']*4); obj('e1',rod(.05,0,F-.045,0,.013),elm,x,smooth=False); obj('e2',rod(F+.045,0,1.0,0,.013),elm,x,smooth=False)
obj('ret',rod(.02,-.2,1.02,-.2,.018),metal,x,smooth=False); obj('ret2',rod(1.02,-.2,1.02,0,.018),metal,x,smooth=False)
arcm=mat('arc',['#FFFFFF']*4)
b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=24,v_segments=12,radius=1); me=bpy.data.meshes.new('arc'); b.to_mesh(me); b.free(); me.materials.append(arcm)
arc=bpy.data.objects.new('arc',me); S.collection.objects.link(arc); arc.parent=x; arc.location=(F,0,0); arc.scale=(.05,.022,.022)
# OEM LED module: board on the axis, chip at the focus facing up into the reflector, heatsink fins behind the housing
l=SRC['led']
board=mat('board',['#7A3A12','#B8652A','#E89A58','#FFD3A0']); fin=mat('fin',CHROME)
box('lb',-1.0,.66,-.16,.16,-.09,-.012,board,l)
box('lneck',-1.0,-.86,-.30,.30,-.30,.30,basem,l)
for k in range(7): box('fin',-1.38,-1.0,-.36+.12*k-.025,-.36+.12*k+.025,-.42,.42,fin,l)
chip=mat('chip',['#3C6CFF']*4); phos=mat('phos',['#FFD23C']*4)
box('chip',F-.06,F+.06,-.06,.06,-.012,.012,chip,l); box('ph',F-.045,F+.045,-.045,.045,.012,.022,phos,l)
# retrofit LED bulb: a copper bar with flat chips on top and bottom, a fan at the back
r=SRC['ret']
obj('rb',lathe([(-1.32,.0001),(-1.32,.28),(-.93,.28),(-.93,.17),(.05,.17),(.10,.0001)],48),mat('rbase',['#1A1A22','#3A3A48','#6A6A80','#B0B0C8']),r)
box('bar',.05,.78,-.08,.08,-.055,.055,board,r)
rchip=[]
for cx,cz in TL.RET_CHIPS:
    s=1 if cz>0 else -1; rchip.append(box('rc',cx-.05,cx+.05,-.055,.055,s*.055,s*.072,mat('rch',['#FFD23C']*4),r))
for k in range(6):
    a=2*math.pi*k/6; V=[(-1.50,0,0),(-1.50,.36*math.cos(a-.35),.36*math.sin(a-.35)),(-1.50,.36*math.cos(a+.2),.36*math.sin(a+.2))]
    obj('fan',(V,[(0,1,2)]),mat('fanm',['#6A6A80']*4),r,smooth=False,fix=False)
obj('fanring',lathe([(-1.55,.33),(-1.55,.40),(-1.32,.40),(-1.32,.33)],48),mat('fr',['#1A1A22','#3A3A48','#6A6A80','#B0B0C8']),r)
fanO=[o for o in r.children if o.name.startswith('fan') and not o.name.startswith('fanring')]
# camera
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co
co.location=(0,-30,0); co.rotation_euler=(math.pi/2,0,0); cam.clip_end=80; OS=float(os.environ.get('OS','10.4'))
def back(a,b,x):
    u=min(1,max(0,(x-a)/(b-a))); c=1.4; return 1+(c+1)*(u-1)**3+c*(u-1)**2
PTS={}
def setf(t):
    op=back(.95,2.0,t)*(1-ss(17.9,18.75,t)); op=op if t>.95 else 0
    front.location=(3.0*op,-6.5*op,-5.5*op); front.rotation_euler=(.6*op,-.5*op,-.4*op)
    hide=.97<op and 2.0<t<17.9
    for o in front.children: o.hide_render=bool(hide)
    sl=TL.slide(t)
    for k,o in SRC.items():
        u=sl.get(k,1); o.hide_render=u>=.999; o.scale=(TL.SCL,)*3; o.location=(F*(1-TL.SCL)-3.6*u**1.3,0,0)
        for c in o.children: c.hide_render=o.hide_render
    g=TL.glow(t)
    setcol(film,mix('#6A2A10','#FFF4C8',g['hal']))
    w=TL.xenwarm(t); arc.hide_render=bool(g['xen']<.05 or x.hide_render); arc.scale=(.05,.022+.01*w,.022+.01*w)
    setcol(arcm,mix('#9FB8FF','#FFFFFF',w))
    setcol(chip,mix('#3C6CFF','#FFFFFF',g['led'])); setcol(phos,mix('#FFD23C','#FFFBE8',g['led']))
    for o in rchip: o.data.materials[0]=o.data.materials[0]
    for m_ in {o.data.materials[0] for o in rchip}: setcol(m_,mix('#FFD23C','#FFFBE8',g['ret']))
    fa=t*40*g['ret']
    for o in fanO: o.rotation_euler=(fa,0,0)
    root.rotation_euler=(-.10+.02*math.sin(t*.5),-.58+.03*math.sin(t*.37),-.45+.04*math.sin(t*.29))
    z=1.0+.04*(1-ss(0,.6,t)); root.scale=(z,)*3
    root.location=(-.45,0,-.35)
    cam.ortho_scale=OS; bpy.context.view_layer.update()
    k=1920/OS
    def pr(v,par=root): w_=par.matrix_world@Vector(v); return [540+w_.x*k,960-w_.z*k]
    c0=pr((0,0,0)); ux=pr((1,0,0)); uz=pr((0,0,1)); uy=pr((0,-1,0))
    PTS[int(round(t*FPS))]=dict(c=c0,ux=[ux[0]-c0[0],ux[1]-c0[1]],uz=[uz[0]-c0[0],uz[1]-c0[1]],uy=[uy[0]-c0[0],uy[1]-c0[1]],
        focus=pr((F,0,0)), refl=pr((para(1.35),0,1.35)), hous=pr((.3,-1.2,-1.75)), lens=pr((2.1,-.6,-.9)), fin=pr((-1.2,0,.42),l), chip=pr((F,0,.02),l),
        base=pr((-1.1,0,.3),h), rfan=pr((-1.5,0,.36),r), rchip=pr((F,0,.07),r), glass=pr((.9,0,.12),h))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    out=a[0]; os.makedirs(out,exist_ok=True)
    fr=[int(float(x)*FPS) for x in a[2].split(',')] if a[1]=='s' else range(int(a[2]),int(a[3]),int(a[4]) if len(a)>4 else 1)
    for f in fr:
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p): continue
        setf(f/FPS); json.dump(PTS[f],open(f'{out}/{f:04d}.json','w')); S.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p)
