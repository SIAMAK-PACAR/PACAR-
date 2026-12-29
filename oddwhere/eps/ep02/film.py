"""ep02 world: snow, red path, yellow walking robots.  film.py PCT SPP OUT SCENE [N FRAMES or 'depth']
still: film.py 100 26 fin/gate.png gate depth      animation: film.py 60 14 fin/walk walk 44  -> fin/walk/000.png ..."""
import os,bpy,math,random,sys,json
from mathutils import Vector,noise
from bpy_extras.object_utils import world_to_camera_view
pct=int(sys.argv[1]);spp=int(sys.argv[2]);outp=sys.argv[3];SCN=sys.argv[4];X5=sys.argv[5] if len(sys.argv)>5 else ''
ONLY=[int(q) for q in os.environ.get('ONLY','').split(',') if q]
random.seed(11);HERE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;col=S.collection;pi=math.pi
def bs(m):return next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
def mat(n,c,rough=.6,c2=None,scale=3,bump=0,bsc=20,coat=0,metal=0,sss=0,emit=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=bs(m)
    b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=rough;b.inputs['Coat Weight'].default_value=coat;b.inputs['Metallic'].default_value=metal
    if sss:b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Scale'].default_value=.08
    if emit:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emit
    g=N.new('ShaderNodeTexCoord')
    if c2:
        t=N.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=5;L.new(g.outputs['Object'],t.inputs['Vector']);r=N.new('ShaderNodeValToRGB');e=r.color_ramp.elements;e[0].position=.36;e[1].position=.66;e[0].color=(*c,1);e[1].color=(*c2,1);L.new(t.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        t=N.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=bsc;t.inputs['Detail'].default_value=6;L.new(g.outputs['Object'],t.inputs['Vector']);p=N.new('ShaderNodeBump');p.inputs['Strength'].default_value=bump;p.inputs['Distance'].default_value=.05;L.new(t.outputs[0],p.inputs['Height']);L.new(p.outputs[0],b.inputs['Normal'])
    return m
def brick(n,c1,c2,mo):
    m=mat(n,c1,.75);N=m.node_tree.nodes;L=m.node_tree.links;g=N.new('ShaderNodeTexCoord');s=N.new('ShaderNodeSeparateXYZ');a=N.new('ShaderNodeMath');k=N.new('ShaderNodeCombineXYZ');t=N.new('ShaderNodeTexBrick')
    L.new(g.outputs['Object'],s.inputs[0]);L.new(s.outputs[0],a.inputs[0]);L.new(s.outputs[1],a.inputs[1]);L.new(a.outputs[0],k.inputs[0]);L.new(s.outputs[2],k.inputs[1]);L.new(k.outputs[0],t.inputs['Vector'])
    for q,v in(('Color1',c1),('Color2',c2),('Mortar',mo)):t.inputs[q].default_value=(*v,1)
    t.inputs['Scale'].default_value=1;t.inputs['Brick Width'].default_value=.17;t.inputs['Row Height'].default_value=.075;t.inputs['Mortar Size'].default_value=.007
    L.new(t.outputs['Color'],bs(m).inputs['Base Color']);p=N.new('ShaderNodeBump');p.inputs['Strength'].default_value=.5;p.inputs['Distance'].default_value=.02;p.invert=True;L.new(t.outputs['Fac'],p.inputs['Height']);L.new(p.outputs[0],bs(m).inputs['Normal']);return m
SNOW=mat('snow',(.80,.85,.95),.65,(.90,.92,.96),.5,.35,9,sss=.15)
RED=mat('red',(.62,.006,.012),.55,(.78,.016,.02),1.6,.35,26)
REDG=mat('redg',(.72,.010,.016),.2,coat=.6)
BRA=brick('bra',(.15,.20,.27),(.21,.27,.35),(.50,.53,.56));BRB=brick('brb',(.46,.085,.05),(.56,.13,.075),(.66,.55,.47))
STONE=mat('stone',(.72,.66,.56),.6,None,bump=.25,bsc=14);ROOF=mat('roof',(.055,.075,.115),.5);DOOR=mat('door',(.02,.022,.03),.3,coat=.5);FRAME=mat('frame',(.26,.03,.02),.4)
YEL=mat('yel',(1,.50,.008),.25,coat=.6);BOOT=mat('boot',(.035,.045,.075),.35,coat=.4);STEEL=mat('steel',(.72,.76,.82),.22,metal=1);WHT=mat('wht',(.9,.9,.9),.3)
GLOW=mat('glow',(1,.50,.12),.4,emit=0);EYE=mat('eye',(.55,.9,1),.2,emit=1.4)
def par(o,p):
    if p:o.parent=p
    return o
def empty(p=None,loc=(0,0,0)):
    e=bpy.data.objects.new('e',None);col.objects.link(e);e.location=loc;return par(e,p)
def ob(me,m,p=None,smooth=True):
    o=bpy.data.objects.new('o',me);col.objects.link(o);me.materials.append(m)
    if smooth:me.shade_smooth()
    return par(o,p)
def box(sz,loc,m,bev=.03,p=None,rot=(0,0,0),seg=3):
    x,y,z=[q/2 for q in sz];v=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)];f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    me=bpy.data.meshes.new('b');me.from_pydata(v,[],f);o=ob(me,m,p);o.location=loc;o.rotation_euler=rot
    if bev:b=o.modifiers.new('b','BEVEL');b.width=min(bev,min(sz)*.45);b.segments=seg
    return o
def cyl(r,h,loc,m,p=None,rot=(0,0,0),r2=None,bev=.02,n=40):
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=r if r2 is None else r2,depth=h);o=bpy.context.object;o.location=loc;o.rotation_euler=rot;o.data.materials.append(m);o.data.shade_smooth()
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3;b.limit_method='ANGLE'
    return par(o,p)
def tube(pts,r,m,p=None,rad=None):
    c=bpy.data.curves.new('c','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=6;c.use_fill_caps=True;s=c.splines.new('POLY');s.points.add(len(pts)-1)
    for i,(q,z) in enumerate(zip(s.points,pts)):
        q.co=(*z,1)
        if rad:q.radius=rad[i]
    s.use_smooth=True;c.materials.append(m);o=bpy.data.objects.new('t',c);col.objects.link(o);return par(o,p)
def ico(p0,r,m,amp=0,f=2,k=0,sq=1,sub=4,p=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1);o=bpy.context.object
    for v in o.data.vertices:
        d=v.co.normalized();v.co=d*(1+amp*noise.noise(d*f+Vector((k*7,0,k))));v.co.z*=sq
    o.location=p0;o.scale=(r,)*3;o.data.materials.append(m);o.data.shade_smooth();return par(o,p)
def poly(pts,dp,m,loc,p=None,rot=(pi/2,0,0),bev=.012,hole=None):
    c=bpy.data.curves.new('p','CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=dp/2;c.bevel_depth=bev
    for P in [pts]+([hole] if hole else []):
        s=c.splines.new('POLY');s.points.add(len(P)-1);s.use_cyclic_u=True
        for q,z in zip(s.points,P):q.co=(*z,0,1)
    c.materials.append(m);o=bpy.data.objects.new('p',c);col.objects.link(o);o.location=loc;o.rotation_euler=rot;return par(o,p)
FD=None
def txt(s,sz,loc,m,p=None,rot=(pi/2,0,0),dp=.03):
    global FD
    FD=FD or bpy.data.fonts.load(os.path.join(HERE,'../../kit/D.ttf'));c=bpy.data.curves.new('x','FONT');c.body=s;c.font=FD;c.size=sz;c.extrude=dp;c.align_x='CENTER';c.align_y='CENTER';c.materials.append(m);o=bpy.data.objects.new('x',c);col.objects.link(o);o.location=loc;o.rotation_euler=rot;return par(o,p)
def fb(x,y,o=4,s=0):return noise.fractal(Vector((x,y,s)),1.0,2.0,o)
def sm(a,b,x):t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def grid(x0,x1,y0,y1,nx,ny,f,m):
    v=[(x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny) for j in range(ny+1) for i in range(nx+1)];w=nx+1
    me=bpy.data.meshes.new('g');me.from_pydata([(x,y,f(x,y)) for x,y in v],[],[(j*w+i,j*w+i+1,j*w+i+w+1,j*w+i+w) for j in range(ny) for i in range(nx)]);return ob(me,m)
def ribbon(c,w,z,m=None):
    """red path along centre line c(list of xy)"""
    v=[];f=[]
    for i,(x,y) in enumerate(c):
        a=Vector(c[max(0,i-1)]);b=Vector(c[min(len(c)-1,i+1)]);d=(b-a).normalized();nn=Vector((-d.y,d.x))
        for q in(-1,-.94,.94,1):v.append((x+nn.x*w*q,y+nn.y*w*q,z(x,y) if abs(q)<1 else z(x,y)-.12))
    for i in range(len(c)-1):
        for j in range(3):k=i*4+j;f.append((k,k+4,k+5,k+1))
    me=bpy.data.meshes.new('r');me.from_pydata(v,[],f);return ob(me,m or RED)
# ---------- houses ----------
def win(x,y,z,w,h,p,lit=True):
    box((w+.12,.07,h+.12),(x,y,z),STONE,.015,p);box((w,.08,h),(x,y-.01,z),GLOW if lit else DOOR,.005,p);box((.025,.10,h),(x,y-.012,z),FRAME,.004,p)
    for q in(-.18,.16):box((w,.10,.022),(x,y-.012,z+h*q),FRAME,.004,p)
    for s in(-1,1):box((.09,.05,h+.05),(x+s*(w/2+.10),y-.045,z),FRAME,.01,p,(0,0,s*.35))
def gate(x,y,p,k=1,sty=0):
    """stone framed door with a carved head"""
    for s in(-1,1):box((.13*k,.16,1.02*k),(x+s*.36*k,y,.51*k),STONE,.02,p);box((.19*k,.2,.09*k),(x+s*.36*k,y,1.02*k),STONE,.015,p);box((.19*k,.2,.08*k),(x+s*.36*k,y,.04*k),STONE,.015,p)
    box((.98*k,.18,.13*k),(x,y,1.12*k),STONE,.02,p)
    if sty==0:P=[(.46*k*math.cos(t),.34*k*math.sin(t)) for t in [i/20*pi for i in range(21)]];H=[(.30*k*math.cos(t),.05*k+.20*k*math.sin(t)) for t in [i/20*pi for i in range(21)]]
    else:P=[(-.52*k,0),(.52*k,0),(.52*k,.06*k),(0,.40*k),(-.52*k,.06*k)];H=[(-.26*k,.07*k),(.26*k,.07*k),(0,.26*k)]
    poly(P,.14,STONE,(x,y,1.19*k),p,hole=H);poly(P,.06,REDG,(x,y+.02,1.19*k),p)
    box((.60*k,.08,1.02*k),(x,y+.02,.52*k),DOOR,.01,p);box((.012,.10,1.0*k),(x,y+.01,.52*k),STONE,0,p)
    for s in(-1,1):
        o=cyl(.045*k,.03,(x+s*.10*k,y-.035,.56*k),YEL,p,(pi/2,0,0),bev=.006,n=20)
def house(x,y,w,d,h,p,br=None,sty=0,dormer=True,rh=.72,lit=True):
    br=br or BRA;b2=BRB if br is BRA else BRA
    box((w,d,h),(x,y,h/2),br,.02,p)
    for z in(.10,h*.60,h-.07):box((w+.05,d+.05,.085),(x,y,z),b2 if z>.2 else STONE,.012,p)
    f=y-d/2;gate(x,f-.03,p,.92,sty)
    for s in(-1,1):win(x+s*w*.27,f-.02,h*.80,.24,.46,p,lit)
    # tiled roof between stepped side walls, snow on the upper half
    a=math.atan2(rh,d/2+.12);L=math.hypot(rh,d/2+.12);ti=empty(p,(x,y-d/2-.12,h+.02));ti.rotation_euler=(a,0,0);tb=empty(p,(x,y+d/2+.12,h+.02));tb.rotation_euler=(a,0,pi)
    for q in(ti,tb):
        box((w-.06,L,.05),(0,L/2,0),ROOF,.01,q);n=int((w-.1)/.105)
        for i in range(n):cyl(.036,L+.02,((i-(n-1)/2)*.105,L/2-.01,.035),ROOF,q,(pi/2,0,0),bev=0,n=10)
        box((w-.08,L*.60,.13),(0,L*.72,.085),SNOW,.06,q,seg=4)
        for i in range(int(w/.16)):ico((-w/2+.13+i*.16,L*.43+.03*math.sin(i*2.3+x),.075),.085,SNOW,p=q,sub=2,sq=.75)
    box((w,.16,.12),(x,y,h+rh+.03),ROOF,.03,p);box((w-.05,.20,.09),(x,y,h+rh+.11),SNOW,.04,p,seg=4)
    for s in(-1,1):
        X=x+s*(w/2+.0)
        for dd,zz in((d+.10,.28),(d*.64,rh*.72+.05),(d*.30,rh+.28)):
            box((.13,dd,zz),(X,y,h+zz/2-.02),br,.01,p);box((.22,dd+.12,.055),(X,y,h+zz),ROOF,.015,p);box((.20,dd+.10,.075),(X,y,h+zz+.055),SNOW,.035,p,seg=4)
            for e in(-1,1):cyl(.02,.16,(X,y+e*(dd/2+.07),h+zz+.05),ROOF,p,(e*-.7,0,0),bev=0,n=10)
    if dormer:   # small roof window
        fy=y-d*.30;fz=h+rh*.40;box((.46,.5,.40),(x,fy+.12,fz+.12),b2,.015,p);win(x,fy-.14,fz+.13,.24,.24,p,lit)
        for s in(-1,1):box((.34,.62,.045),(x+s*.14,fy+.09,fz+.41),ROOF,.012,p,(0,s*.62,0));box((.31,.58,.07),(x+s*.15,fy+.10,fz+.455),SNOW,.03,p,(0,s*.62,0),4)
def block(p):
    """the three buildings on one slab; origin = top of robots"""
    box((3.95,2.35,.17),(0,0,.085),STONE,.04,p);box((3.8,2.2,.05),(0,0,.19),SNOW,.02,p);q=empty(p,(0,0,.2))
    house(-1.27,.05,1.16,1.9,1.62,q,BRA,1);house(0,.0,1.26,2.0,2.02,q,BRB,0,rh=.85);house(1.27,.05,1.16,1.9,1.62,q,BRA,1)
# ---------- robots ----------
def rmesh():
    """robot parts, origin at the ground under the foot"""
    e=[box((.30,.36,.24),(0,0,.34),YEL,.06,seg=4),box((.31,.10,.05),(0,-.16,.40),BOOT,.015),cyl(.055,.05,(0,-.185,.32),EYE,None,(pi/2,0,0),n=24),cyl(.10,.10,(0,0,.18),STEEL,None),box((.30,.46,.13),(0,-.03,.075),BOOT,.055,seg=4),box((.31,.47,.035),(0,-.03,.02),REDG,.012)]
    return e
ALL=[]
class Robot:
    def __init__(s,p,k=1,top=True):
        s.k=k;s.e=empty(p);s.e.scale=(k,)*3
        for o in rmesh():o.parent=s.e
        s.rod=None
        if top:s.rod=cyl(.065,1,(0,0,0),STEEL,p,bev=0);s.cap=box((.26*k,.26*k,.05),(0,0,0),STEEL,.012,p)
    def put(s,x,y,z,H=None,rz=0):
        s.e.location=(x,y,z);s.e.rotation_euler=(0,0,rz)
        if s.rod:
            z0=z+.44*s.k;h=max(.02,H-z0);s.rod.location=(x,y,z0+h/2);s.rod.scale=(s.k,s.k,h);s.cap.location=(x,y,H-.025)
def pinst(p,k):
    """light joined copy for crowds"""
    bpy.ops.object.select_all(action='DESELECT');o=rmesh()+[cyl(.065,.16,(0,0,.52),STEEL),box((.24,.24,.05),(0,0,.61),STEEL,.012)]
    for q in o:q.select_set(True)
    bpy.context.view_layer.objects.active=o[0];bpy.ops.object.convert(target='MESH');bpy.ops.object.join();me=bpy.context.object.data
    R=bpy.context.object.matrix_world.copy();me.transform(R);bpy.data.objects.remove(bpy.context.object);return me
def step(ph,st):
    """foot offset and lift for a cycle phase 0..1: 0-.5 on the ground, .5-1 in the air"""
    ph%=1
    if ph<.5:return st*(.5-2*ph)*.5*2,0
    q=(ph-.5)*2;e=q*q*(3-2*q);return st*(-.5+e),math.sin(pi*q)
class Walker:
    """block on feet. pose(pos along heading, cycle phase, heading)"""
    def __init__(s,nx=5,ny=3,H=.92,st=.62,k=1.32):
        s.r=empty();s.b=empty(s.r);block(s.b);s.H=H;s.st=st;s.nx=nx;s.ny=ny;s.R=[]
        for i in range(nx):
            for j in range(ny):s.R.append((Robot(s.r,k),-1.68+3.36*i/(nx-1),-.95+1.9*j/(ny-1),(i+j)%2))
    def pose(s,x,y,z,rz,ph,lift=1,amp=1,hd=0):
        """hd = walking direction relative to the front (0 = towards the front, -y)"""
        s.r.location=(x,y,z);s.r.rotation_euler=(0,0,rz);H=s.H*lift;b=.035*math.sin(ph*4*pi)*amp;s.b.location=(0,0,H+b);s.b.rotation_euler=(0,.012*math.sin(ph*2*pi)*amp,0)
        for q,u,v,g in s.R:
            o,l=step(ph+g*.5,s.st*amp);sz=-1
            q.put(u+math.sin(hd)*-o*sz*-1,v-math.cos(hd)*o,-.72*(1-lift)+l*.30*amp,H+b,0)
# ---------- landscape ----------
def tree(x,y,h,z=0,kind=0):
    if kind==0:   # heavy snow tree
        cyl(h*.045,h*.4,(x,y,z+h*.15),FRAME,bev=0,n=12)
        for i in range(5):r=h*(.27-.045*i);ico((x,y,z+h*(.30+.155*i)),r,SNOW,.35,2.6,i+x,.62,4)
    else:         # red ball tree with a snow cap
        cyl(h*.03,h*.6,(x,y,z+h*.3),FRAME,bev=0,n=12);ico((x,y,z+h*.72),h*.24,REDG,.10,3,x);ico((x,y,z+h*.80),h*.215,SNOW,.22,3,x+2,.82)
def hills(gz):
    def rz(x,y):
        z=-1
        for cx,cy,h,s in((-9,36,8.5,1.25),(-2.2,40,5.6,.95),(6.5,37,10,1.35),(14,38,7,1.1),(-17,38,8,1.1)):z=max(z,h-s*math.hypot((x-cx)*(1+.2*math.sin(math.atan2(y-cy,x-cx)*3+cx)),(y-cy)*1.3))
        return z+(.6*fb(x*.45,y*.45,5) if z>-.6 else 0)
    grid(-28,28,24,46,330,130,rz,mat('mt',(.40,.55,.80),.8,(.72,.82,.95),.35,.3,3))
def forest(L,gz):
    for x,y,h,*k in L:tree(x,y,h,gz(x,y)-.05,k[0] if k else 0)
FOR=[(-3.6,5,3.6),(-4.9,7.5,5),(3.7,6,4.2),(5.2,9,5),(-3.4,11,3.6,1),(3.4,13,4.2),(-5.8,14,5),(6.6,15,5.5),(-2.9,18,4),(2.9,20,4,1),(4.9,21,5),(-5,22,5)]
CAM=((0,-11,2.2),(0,1,2.75),47);SKY=((.36,.62,1.0),(.012,.075,.36));SUN=(6.0,(1,.90,.80),50,-38);pose=None;MARK={}
zero=lambda x,y:0
def ground(gz,x0=-14,x1=14,y0=-10,y1=30,n=230):grid(x0,x1,y0,y1,n,int(n*1.3),gz,SNOW)
if SCN=='walk':
    cx=lambda y:.55*math.sin(max(0,y-3)*.22)*min(1,max(0,y-3)/6)*3
    gz=lambda x,y:-.10+.20*sm(2.3,3.1,abs(x-cx(y)))+1.5*sm(3.2,8,abs(x-cx(y)))*(.8+.7*fb(x*.2,y*.2,3))+.05*fb(x*.8,y*.8)+.9*sm(14,30,y)
    ground(gz);ribbon([(cx(-10+i*.25),-10+i*.25) for i in range(150)],2.25,lambda x,y:max(0,.9*sm(14,30,y)-.02));hills(gz);forest(FOR+[(-3.3,1.6,1.8,1)],gz)
    W=Walker();T0=3.0
    def pose(t):   # t in seconds
        ph=t/1.05;W.pose(0,2.9-W.st*2*ph,0,math.radians(-7+2.5*math.sin(t*2)),ph)
    CAM=((.35,-10.2,1.55),(.0,1,2.75),44)
elif SCN=='gate':
    gz=lambda x,y:.02+.06*fb(x*.7,y*.7)+1.3*sm(4,9,abs(x))*(.8+.7*fb(x*.2,y*.2,3))+.9*sm(9,24,y)
    ground(gz);hills(gz);forest([(-3.5,4.2,4.4),(3.9,5.5,5),(-5,8,5.5),(2.9,9,4,1),(5.4,12,5)],gz);ribbon([(-.0+.8*math.sin(i*.12),-10+i*.2) for i in range(48)],.62,lambda x,y:.13)
    e=empty(None,(0,.9,-.02));block(e);e.rotation_euler=(0,0,math.radians(24));e.scale=(1.08,)*3
    CAM=((-.2,-10.4,1.3),(.05,1,2.55),45)
elif SCN=='fork':
    gz=lambda x,y:.0+.05*fb(x*.7,y*.7)+1.2*sm(5,10,abs(x))*(.8+.7*fb(x*.2,y*.2,3))+.9*sm(11,26,y)
    ground(gz);hills(gz);forest([(-3.4,7.6,3.8),(3.6,7,4.4),(0,10.5,3.4,1),(-5.6,11,5),(5.8,12,5),(-1.6,15,4),(2.0,16,4)],gz)
    ribbon([(0,-10+i*.25) for i in range(39)],.95,lambda x,y:.09)
    for s in(-1,0.02,1):ribbon([(s*2.6*(q/14)**1.5*2.2,-1.0+q*.9) for q in range(0,16)],.72,lambda x,y:.085+gz(x,y)*.9)
    cyl(.10,4.0,(0,.6,2.0),FRAME);ico((0,.6,4.02),.2,SNOW,sq=.7)
    for z,s,r,m in((3.35,1,-10,REDG),(2.55,-1,8,YEL),(1.75,1,-5,REDG)):
        q=empty(None,(0,.45,z));q.rotation_euler=(0,math.radians(r*.35),math.radians(r));P=[(-.65,-.3),(1.0,-.3),(1.42,0),(1.0,.3),(-.65,.3)];P=[(a*s,b) for a,b in P][::s];poly(P,.10,m,(0,0,0),q,bev=.03);txt('?',.52,(.28*s,-.10,0),WHT,q);box((1.5,.16,.07),(.18*s,0,.34),SNOW,.03,q)
    CAM=((.25,-10.6,2.1),(0,1,2.75),47)
elif SCN=='army':
    gz=lambda x,y:-.03+.03*fb(x*.7,y*.7);ground(gz,-16,16,-14,40,160)
    box((9.6,14.4,.10),(0,0,.0),RED,.05);me=pinst(None,1);A=[]
    for i in range(18):
        for j in range(24):
            o=bpy.data.objects.new('r',me);col.objects.link(o);A.append((o,-4.42+i*.52,-6.56+j*.57))
    print('robots',len(A));forest([(-6.6,2,3.5),(6.8,4,4),(-6.4,8.5,4,1),(6.3,10,4.5),(-3,11,4),(2,12,4.4),(-7,-3.5,3)],gz)
    def pose(t):
        for o,x,y in A:
            w=math.sin(t*4.2-math.hypot(x*.8,y+7)*.75);o.location=(x,y,.05+.34*max(0,w)**1.5);o.rotation_euler=(0,0,.10*w)
    CAM=((0,-16.5,9.2),(0,-.6,.9),43)
elif SCN=='legs':
    gz=lambda x,y:-.05+.05*fb(x*.9,y*.9)+1.0*sm(4.5,10,y);ground(gz,-10,10,-10,30,170);hills(gz)
    box((60,3.6,.12),(0,.4,-.03),RED,.04)
    TR=empty();
    for i in range(-6,7):box((.10,3.4,.02),(i*1.6,.4,.035),mat('ln',(.95,.86,.80),.6),.004,TR)
    for i in range(-3,4):
        for z,h in((5.2,3.4),(7.5,4.4)):tree(i*3.2+(1.3 if z>6 else 0),z,h,.4,1 if (i==0 and z<6) else 0)
    B=empty();box((9,2.6,.30),(0,.4,2.62),STONE,.05,B)
    for x in(-2.55,0,2.55):house(x,.55,2.2,2.2,5.6,empty(B,(0,0,2.77)),BRB if x==0 else BRA,0,False)
    ST=1.6;R=[Robot(None,2.35),Robot(None,2.35)]
    def pose(t):    # t = cycle 0..1, camera travels with the slab, so the ground moves
        TR.location=(-(t%1)*ST*1.0,0,0);H=2.47+.05*math.sin(t*4*pi);B.location=(0,0,H-2.47)
        for q,g,y,x0 in((R[0],0,-.45,-.62),(R[1],.5,.95,.62)):
            ph=(t+g)%1
            if ph<.5:o=.4*ST*(.5-2*ph)*1.25;o=ST*(.25-ph);l=0
            else:u=(ph-.5)*2;e=sm(0,1,u);o=ST*(-.25+.5*e);l=math.sin(pi*u)
            q.put(x0+o,y,.03+.55*l,H-.52*l*1,math.radians(62))
        MARK.clear();MARK.update(a=(-.62+ST*(.25-(t%1)) if t%1<.5 else 0,-.45,.5))
    CAM=((.35,-10.8,1.9),(0,.6,1.42),44)
elif SCN in('turn','map'):
    gz=lambda x,y:-.04+.04*fb(x*.7,y*.7)+.9*sm(8,14,max(abs(x),abs(y-2)))*(1+.6*fb(x*.2,y*.2,3));ground(gz,-22,22,-16,34,200)
    # west, then north: home at the right, parking spot far left
    HX,HY=(3.1,-2.2);CX,CY=(-2.9,-2.2);PY=5.6;C0=2.7
    pts=[(HX+2.6-i*.2,HY) for i in range(int((HX+2.6-CX-C0)/.2))]+[(CX+C0-C0*math.sin(a),CY+C0-C0*math.cos(a)) for a in [i/14*pi/2 for i in range(15)]]+[(CX,CY+C0+.2+i*.2) for i in range(int((PY+1.6-CY-C0)/.2))]
    ribbon(pts,1.62 if SCN=='map' else 2.25,lambda x,y:.03)
    if SCN=='map':   # the original spot, marked
        box((4.3,2.7,.05),(HX,HY,.05),WHT,.02);box((4.0,2.4,.07),(HX,HY,.05),mat('pad',(.05,.16,.40),.6),.02)
    forest([(-6.6,-3,2.8),(-6.8,1,3.2),(-6.4,5,3,1),(1.0,1.6,2.4),(4.4,1.4,2.8),(1.6,4.6,2.8,1),(5.8,4.8,3.4),(0.9,8,3),(4,8.4,3.3),(-6.2,9.5,3.6),(-2.6,11,3.4),(7.2,-5.5,2.6),(-4.9,-6,2.4),(0.2,-6.4,2.2,1)],gz)
    W=Walker(st=.5);K=.88;W.r.scale=(K,)*3;L1=HX-CX;L2=PY-CY;c0=C0*.785
    def route(u):    # u 0..1 along the way out, the heading turns at the corner
        d=u*(L1+L2-2*C0+2*c0);c=C0*.785
        if d<L1-C0:return HX-d,HY,0
        d-=L1-C0
        if d<2*c:a=sm(0,1,d/(2*c));q=d/(2*c)*pi/2;return CX+C0-C0*math.sin(q),CY+C0-C0*math.cos(q),-a*pi/2
        return CX,CY+C0+d-2*c,-pi/2
    def pose(t):
        if SCN=='turn':u=.25+.46*t
        else:u=t
        x,y,a=route(u);W.pose(x,y,.05,a,u*(L1+L2)/(W.st*2*K),amp=.9 if 0<u<1 else 0,hd=-pi/2)
        MARK.update(h=(x,y,3.2))
    if SCN=='turn':CAM=((-1.0,-14.6,8.2),(-1.6,-.3,1.3),45)
    else:CAM=((1.6,-17.5,17.5),(.05,2.0,.3),43)
elif SCN=='snail':
    gz=lambda x,y:-.05+.06*fb(x*.7,y*.7)+1.1*sm(5,11,y)*(.9+.6*fb(x*.2,y*.2,3))+.25*sm(-3.2,-5,y);ground(gz);hills(gz);forest([(-4.2,8,4),(-1.9,9.5,4.6),(1.6,8.6,3.6,1),(4.0,9.5,5),(6.4,10,4.6),(-6.6,10,5)],gz)
    box((60,6.6,.10),(0,1.1,-.02),RED,.04)
    W=Walker(st=.3);W.r.scale=(.9,)*3
    SN=empty();BD=mat('sb',(.80,.42,.30),.35,(.90,.58,.42),5,.4,30,coat=.4,sss=.2);SH=mat('sh',(.30,.62,.80),.25,(.62,.84,.92),4,coat=.7)
    n=26;tube([(-1.55+2.9*i/n,0,.10+.13*math.sin(i/n*pi)+.62*max(0,(i/n-.80)/.2)**1.5) for i in range(n+1)],.24,BD,SN,[.15+.95*min(1,i/n*3.0) if i<21 else 1.0-.05*(i-20) for i in range(n+1)])
    ico((1.42,0,.80),.25,BD,p=SN);EY=[]
    for s in(-1,1):
        q=empty(SN,(1.45,s*.10,.92));EY.append(q);tube([(0,0,0),(.10,s*.07,.28),(.16,s*.10,.52)],.045,BD,q);ico((.17,s*.105,.57),.09,DOOR,p=q,sub=3)
    P=[];Rr=[];a=0
    for i in range(230):
        a=i/230*2*pi*2.8;g=math.exp(-a*.155);P.append((-.10-.66*g*math.cos(a+.3)*1.0,(.0),.98+.66*g*math.sin(-a-.3)*-1));Rr.append(g)
    tube(P,.46,SH,SN,Rr);SN.scale=(1.0,)*3
    for i in(0,):tube([(P[k][0],-.46*Rr[k]*.93,P[k][2]) for k in range(20,225)],.035,WHT,SN,[Rr[k] for k in range(20,225)])
    def pose(t):    # seconds
        W.pose(-.55+.13*t,2.3,.03,0,t*.5,hd=pi/2);q=.05*math.sin(t*5);SN.location=(-3.9+1.75*t,-1.55,.05);SN.scale=(1.12*(1+q),1.12,1.12*(1-q*.6))
        for i,e in enumerate(EY):e.rotation_euler=(.10*math.sin(t*4+i),.14*math.sin(t*3+i*2),0)
    CAM=((.3,-13.4,2.1),(0,1,1.98),46)
elif SCN in('digA','digB'):
    G=2.9;gz=lambda x,y:G+.04*fb(x*.8,y*.8)+1.0*sm(3.2,8,y)*(.9+.6*fb(x*.2,y*.2,3));grid(-14,14,-.55,30,220,260,gz,SNOW);hills(lambda x,y:0)
    forest([(-2.7,3.6,2.6),(2.5,4.2,2.9),(.9,6,2.4,1),(-4,8,4),(4.4,9,4)],gz)
    EA=mat('ea',(.20,.085,.055),.9,(.30,.14,.09),2,.8,8)
    # empty lot: outline and little flags where the houses stood
    box((3.5,1.5,.05),(0,.85,G+.05),mat('pad',(.05,.16,.40),.6),.02)
    for x in(-1.75,1.75):
        for y in(.1,1.6):cyl(.035,.8,(x,y,G+.4),STEEL,bev=0,n=12);poly([(0,0),(.42,.13),(0,.28)],.02,REDG,(x,y,G+.50))
    if SCN=='digA':
        o=grid(-9,9,0,1,300,130,lambda x,y:0,EA);m=o.data
        for v in m.vertices:
            z=G-.02-v.co.y*8;x=v.co.x;v.co=(x,-.55-.10*fb(x*.9,z*.9)-.05*fb(x*3,z*3,3,4),z)
        for i in range(60):x,z=random.uniform(-3,3),random.uniform(-3.4,G-.4);ico((x,-.60,z),random.uniform(.05,.17),random.choice([STONE,ROOF,STONE]),.3,2,i,.8,3)
        ribbon([(-9+i*.2,-.5) for i in range(91)],.12,lambda x,y:G+.02,SNOW)
    else:
        CON=mat('con',(.70,.74,.80),.7,None,bump=.2);W2=mat('w2',(.86,.88,.92),.6);LMP=mat('lm',(1,.86,.62),.4,emit=5)
        for x in(-6.2,6.2):box((7.8,6,9),(x,2.42,G-4.52),EA,.03)
        box((5,.3,9),(0,4.6,G-4.5),W2,0);HT=1.16
        box((5,6,6),(0,2.40,G-.12-3*HT-3.05),EA,.02)
        for k in range(4):z=G-.12-k*HT;box((5,5.2,.17),(0,2.05,z),CON,.02)
        for k in range(3):
            z=G-.20-k*HT
            for x in(-1.2,1.2):box((.16,.16,HT),(x,.3,z-HT/2),CON,.02)
            for x in(-1.7,0,1.7):
                box((.9,.10,.04),(x,.4,z-.03),LMP,.01);l=bpy.data.lights.new('a','AREA');l.energy=26;l.size=.8;l.color=(1,.88,.70);q=bpy.data.objects.new('a',l);col.objects.link(q);q.location=(x,.5,z-.10)
        def car(x,z,m,r=0):
            q=empty(None,(x,.35,z));q.rotation_euler=(0,0,r);q.scale=(.9,)*3;box((.95,.46,.22),(0,0,.20),m,.07,q);box((.52,.42,.17),(-.03,0,.37),DOOR,.07,q);box((.42,.40,.05),(-.03,0,.485),m,.02,q)
            for a in(-.28,.28):
                for b in(-.22,.22):cyl(.10,.07,(a,b,.10),BOOT,q,(pi/2,0,0),n=20,bev=.01)
        z1=G-.12-HT+.085
        for x,m in((-1.72,REDG),(-.55,YEL),(.55,WHT),(1.75,REDG)):car(x,z1,m)
        for x,m in((-1.75,WHT),(-.5,REDG),(.6,mat('bl',(.05,.25,.6),.2,coat=.5)),(1.75,YEL)):car(x,z1-HT,m)
        z3=z1-2*HT
        for x,m in((-1.62,REDG),(0,YEL),(1.62,mat('gr',(.02,.42,.30),.25,coat=.5))):   # three metro lines
            box((.98,3,.84),(x,1.6,z3+.50),W2,.16,seg=6);box((1.0,.10,.24),(x,.12,z3+.22),m,.04);box((.80,.08,.40),(x,.10,z3+.62),DOOR,.08,seg=5)
            for a in(-.33,.33):cyl(.06,.05,(x+a,.06,z3+.22),LMP,None,(pi/2,0,0),n=20,bev=.01)
    CAM=((.0,-11.6,2.2),(0,1,1.45),42)
elif SCN=='home':
    gz=lambda x,y:.0+.05*fb(x*.7,y*.7)+1.2*sm(4,9,abs(x))*(.8+.7*fb(x*.2,y*.2,3))+.9*sm(9,24,y);ground(gz);hills(gz);forest(FOR[:8]+[(-3.1,.6,1.7,1)],gz)
    ribbon([(0,-10+i*.25) for i in range(34)],.8,lambda x,y:.08);box((4.5,2.8,.05),(0,1,.06),WHT,.02)
    W=Walker();g=bs(GLOW);g.inputs['Emission Color'].default_value=(1,.42,.08,1)
    LS=[]
    for x in(-1.27,0,1.27):l=bpy.data.lights.new('p','POINT');l.color=(1,.55,.2);l.shadow_soft_size=.2;q=bpy.data.objects.new('p',l);col.objects.link(q);q.location=(x,-.9,1.1);LS.append(l)
    def pose(t):    # 0..1 sits down, then the lamps come on one by one
        k=sm(.05,.55,t);W.pose(0,1,.03,0,0,lift=1-.80*k-.012*math.sin(min(1,max(0,(t-.55)/.2))*pi),amp=0);e=sm(.62,.80,t)
        g.inputs['Emission Strength'].default_value=1.7*e
        for i,l in enumerate(LS):l.energy=26*sm(.62+.07*i,.72+.07*i,t)
    SKY=((.72,.42,.52),(.03,.06,.26));SUN=(1.5,(1,.62,.55),68,-55);CAM=((.2,-12.4,1.9),(0,1,2.25),46)
elif SCN=='street':
    gz=lambda x,y:-.02+.04*fb(x*.7,y*.7)+.9*sm(9,24,y);ground(gz);hills(gz);forest([(-3.4,7,5),(3.4,7.5,5.4),(0,9,5.2),(-5.8,9,6),(6,9.5,6)],gz);box((60,2.0,.08),(0,-1.1,.0),RED,.03)
    for x,w,h,b,s in((-2.35,1.5,2.2,BRB,1),(2.35,1.5,2.0,BRB,1),(4.1,1.6,2.6,BRA,0),(-4.1,1.6,2.5,BRA,0)):house(x,1.3,w,1.9,h,empty(None,(0,0,0)),b,s)
    M=empty();house(0,1.3,1.9,2.0,2.35,M,BRA,0,rh=1.0);box((2.0,2.1,.12),(0,1.3,-.02),STONE,.03,M);R=[(Robot(None),x,y,i%2) for i,x in enumerate((-.72,-.24,.24,.72)) for y in(.55,1.9)]
    def pose(t):    # seconds: sits, stands up, shuffles
        k=sm(.55,.95,t)+.10*math.sin(max(0,min(1,(t-.8)/.35))*pi);M.location=(0,0,.62*k+.02);M.rotation_euler=(0,.03*math.sin(t*9)*sm(1.0,1.3,t),0)
        for q,x,y,g in R:l=max(0,math.sin((t-1.2)*9+g*pi))*.20 if t>1.2 else 0;q.put(x,y,-.62*(1-min(1,k))+l,M.location.z-.05)
    CAM=((.25,-12.2,1.6),(0,1,2.12),46)
elif SCN=='organ':
    gz=lambda x,y:.0+.05*fb(x*.7,y*.7)+1.2*sm(4,9,abs(x))*(.8+.7*fb(x*.2,y*.2,3))+.9*sm(9,24,y);ground(gz);hills(gz);forest([(-3.7,5,4),(3.8,5.6,4.6),(-5.4,9,5),(5.4,10,5)],gz)
    ribbon([(0,-10+i*.25) for i in range(40)],.8,lambda x,y:.08)
    box((3.5,1.5,.95),(0,1,.5),REDG,.06);box((3.7,1.7,.14),(0,1,1.02),STONE,.03);box((3.6,.3,.10),(0,.30,1.10),SNOW,.045,seg=4);box((1.5,.35,.09),(0,.12,.80),STONE,.02)
    for i in range(12):box((.105,.30,.05),(-.66+i*.12,.08,.86),WHT if i%3 else DOOR,.01)
    for i,h in enumerate((2.0,2.6,3.3,2.7,2.1,1.6)):
        x=-1.4+i*.56;cyl(.20,h,(x,1.1,1.45+h/2),STEEL,bev=.015);cyl(.07,.4,(x,1.1,1.25),STEEL,r2=.2,bev=0);box((.22,.10,.13),(x,.915,1.80),DOOR,.03);ico((x,1.1,1.45+h),.20,SNOW,sq=.5,sub=3)
    CAM=((.2,-10.6,1.8),(0,1,2.6),46)
# ---------- light, camera, render ----------
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,60,-.6 if not SCN.startswith('dig') else -9));bpy.context.object.data.materials.append(SNOW)
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links;bg=next(x for x in N if x.type=='BACKGROUND')
tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');r=N.new('ShaderNodeValToRGB');L.new(tc.outputs['Generated'],sp.inputs[0]);L.new(sp.outputs['Z'],r.inputs[0]);L.new(r.outputs[0],bg.inputs[0])
e=r.color_ramp.elements;e[0].color=(*SKY[0],1);e[1].color=(*SKY[1],1);e[1].position=.36
sun=bpy.data.lights.new('s','SUN');sun.energy=SUN[0];sun.angle=.03;sun.color=SUN[1];so=bpy.data.objects.new('s',sun);col.objects.link(so);so.rotation_euler=(math.radians(SUN[2]),0,math.radians(SUN[3]))
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);col.objects.link(co);cam.lens=CAM[2];cam.sensor_fit='VERTICAL';cam.sensor_height=36;co.location=CAM[0];co.rotation_euler=(Vector(CAM[1])-co.location).to_track_quat('-Z','Y').to_euler();S.camera=co
S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.04;S.cycles.max_bounces=5;S.render.use_persistent_data=True
S.render.threads_mode='FIXED';S.render.threads=int(os.environ.get('TH','2'))
S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=pct;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Punchy';S.view_settings.exposure=-.05;S.render.image_settings.file_format='PNG'
# time of frame i, scenes differ
FT=dict(walk=lambda i,n:i/15,army=lambda i,n:i/12,snail=lambda i,n:i/12,street=lambda i,n:i/12,legs=lambda i,n:i/n,turn=lambda i,n:i/(n-1),map=lambda i,n:i/(n-1),home=lambda i,n:i/(n-1)).get(SCN)
if X5.isdigit():
    n=int(X5);os.makedirs(outp,exist_ok=True)
    for i in (ONLY or range(int(os.environ.get('F0','0')),int(os.environ.get('F1',n)),int(os.environ.get('INC','1')))):
        fn=f'{outp}/{i:03d}.png'
        if os.path.exists(fn) and not ONLY:continue
        pose(FT(i,n));S.render.filepath=os.path.abspath(outp)+f'/_t{os.getpid()}.png';bpy.ops.render.render(write_still=True);os.rename(S.render.filepath,fn)
else:
    if pose:pose(0)
    S.render.filepath=outp;bpy.ops.render.render(write_still=True)
    if X5=='depth':
        m=bpy.data.materials.new('dep');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();e=N.new('ShaderNodeEmission');cd=N.new('ShaderNodeCameraData');dv=N.new('ShaderNodeMath');dv.operation='DIVIDE';dv.inputs[0].default_value=2.5;o=N.new('ShaderNodeOutputMaterial');L.new(cd.outputs['View Z Depth'],dv.inputs[1]);L.new(dv.outputs[0],e.inputs[0]);L.new(e.outputs[0],o.inputs[0])
        S.view_layers[0].material_override=m;bg.inputs[1].default_value=0;S.cycles.samples=4;S.cycles.use_denoising=False;S.cycles.max_bounces=0;S.view_settings.view_transform='Raw';S.view_settings.look='None';S.view_settings.exposure=0;S.render.resolution_percentage=pct//2;S.render.image_settings.color_mode='BW';S.render.image_settings.color_depth='16';S.render.filepath=outp.replace('.png','_d.png');bpy.ops.render.render(write_still=True)
