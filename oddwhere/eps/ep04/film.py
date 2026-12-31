"""ep04 world: yellow arches, sand and puffy clouds under a teal sky, one magenta thing (the weight).  film.py PCT SPP OUT SCENE [N FRAMES or 'depth']
animation: film.py 66 11 fin/hook hook 48  -> fin/hook/000.png ...   ONLY=3,20 renders single frames"""
import os,bpy,math,random,sys,json
from mathutils import Vector,noise
pct=int(sys.argv[1]);spp=int(sys.argv[2]);outp=sys.argv[3];SCN=sys.argv[4];X5=sys.argv[5] if len(sys.argv)>5 else ''
ONLY=[int(q) for q in os.environ.get('ONLY','').split(',') if q]
random.seed(4);HERE=os.path.dirname(os.path.abspath(__file__))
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
YEL=mat('yel',(.94,.47,.012),.42,(.98,.56,.03),1.2,.06,26,coat=.35);YELD=mat('yeld',(.70,.27,.006),.5)
SAND=mat('sand',(.86,.55,.21),.85,(.93,.66,.30),.5,.35,9);STONE=mat('stone',(.93,.70,.36),.7,(.96,.77,.45),1.5,.12,14)
CREAM=mat('cream',(.95,.86,.66),.45,coat=.2);CLD=mat('cld',(.95,.95,.95),.9,sss=.3);bs(CLD).inputs['Emission Color'].default_value=(.85,.93,1,1);bs(CLD).inputs['Emission Strength'].default_value=.16;PLUM=mat('plum',(.10,.008,.065),.35,coat=.4)
MAG=mat('mag',(.80,.008,.20),.25,coat=.7);TEAL=mat('teal',(.006,.17,.20),.4,coat=.4);TEALL=mat('teall',(.05,.50,.50),.4,coat=.4);BRASS=mat('brass',(.90,.55,.16),.25,metal=1)
WATER=mat('water',(.01,.42,.50),.08,coat=1);BREAD=mat('bread',(.50,.17,.035),.7,(.68,.28,.07),2.5,.3,16);CRUMB=mat('crumb',(.93,.74,.44),.9,bump=.4,bsc=30)
CLI=mat('cli',(.95,.95,.95),.9);bs(CLI).inputs['Emission Color'].default_value=(.90,.95,1,1);bs(CLI).inputs['Emission Strength'].default_value=.42
def glassmat():
    m=bpy.data.materials.new('gl');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();o=N.new('ShaderNodeOutputMaterial');x=N.new('ShaderNodeMixShader');t=N.new('ShaderNodeBsdfTransparent');g=N.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.04;t.inputs[0].default_value=(.90,.985,.98,1);f=N.new('ShaderNodeLayerWeight');f.inputs[0].default_value=.22
    L.new(f.outputs['Fresnel'],x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(g.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0]);return m
GL=glassmat()
cl=lambda v:max(0,min(1,v))
def puff(k,n=11,flat=.55):
    """one merged puffy cloud mesh, about 2 wide"""
    R=random.Random(k);bpy.ops.object.select_all(action='DESELECT');P=[(0,0,.22,.50),(-.45,0,.10,.40),(.42,.02,.12,.42)];L=[]
    for x0,y0,z0,r0 in list(P):
        for i in range(15):
            a=R.uniform(0,2*pi);h=R.uniform(-.25,1);q=math.sqrt(max(0,1-h*h));rr=r0*R.uniform(.34,.50);d=r0*.86;P.append((x0+d*q*math.cos(a),y0+d*q*math.sin(a),z0+d*h,rr))
    for x,y,z,r in P:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=r,location=(x,y,z));L.append(bpy.context.object)
    for o in L:o.select_set(True)
    bpy.context.view_layer.objects.active=L[0];bpy.ops.object.join();o=bpy.context.object;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    for v in o.data.vertices:
        if v.co.z<-.12:v.co.z=-.12+(v.co.z+.12)*(1-flat)
    m=o.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=.03;m.use_smooth_shade=True;s=o.modifiers.new('s','SMOOTH');s.factor=.5;s.iterations=3
    d=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o)
    for v in d.vertices:v.co+=v.co.normalized()*(.012*noise.noise(v.co*5+Vector((k,0,0))))
    d.materials.clear();d.materials.append(CLD);d.shade_smooth();return d
PF=[puff(k) for k in(1,2,3,5)]
PI={}
def cloud(loc,s,k=0,p=None,sz=1,inn=0):
    if inn and k%4 not in PI:PI[k%4]=PF[k%4].copy();PI[k%4].materials[0]=CLI
    o=bpy.data.objects.new('cl',PI[k%4] if inn else PF[k%4]);col.objects.link(o);o.location=loc;o.scale=(s,s,s*sz);return par(o,p)
def archp(w,h,n=28):   # closed outline: straight sides up to h, half circle on top
    return [(-w,0),(w,0)]+[(w*math.cos(a),h+w*math.sin(a)) for a in [i/n*pi for i in range(n+1)]]
def arch(x,y,w,h,th,dp,m,p=None,rz=0,z=0):   # free standing arch, legs th wide
    a=[(w,0)]+[(w*math.cos(q),h+w*math.sin(q)) for q in [i/28*pi for i in range(29)]]+[(-w,0)];v=w-th
    b=[(-v,0)]+[(-v*math.cos(q),h+v*math.sin(q)) for q in [i/28*pi for i in range(29)]]+[(v,0)]
    return poly(a+b,dp,m,(x,y,z),p,(pi/2,0,rz),bev=.04)
flat=lambda x,y:.10*fb(x*.35,y*.35)*sm(2.2,5,math.hypot(x,(y-1)*.8))+.03*math.sin(y*5+1.4*math.sin(x*.8))*sm(1.8,5,math.hypot(x,(y-1)*.7))+1.6*sm(11,30,y)*(.6+.5*fb(x*.12,3))+.5*sm(6,13,abs(x))
DR=[]    # drifting clouds
def world(arches=1,clouds=1,k=0):
    grid(-24,24,-14,36,190,220,flat,SAND)
    if arches:
        for x,y,w,h,m,rz in((-4.6,9,1.35,3.4,YEL,.35),(4.9,11,1.7,4.4,YEL,-.4),(-7.6,16,2.2,6.0,STONE,.3),(8.6,18,2.6,5.6,STONE,-.3),(1.6,20,1.5,3.0,YEL,.1),(-2.2,24,2.4,5.0,STONE,.2)):arch(x+k*.7*(-1)**int(y),y,w,h,w*.32,w*.55,m,None,rz,flat(x,y)-.25)
    if clouds:
        for i,(x,y,z,s) in enumerate(((-6.0,16,8.6,2.1),(5.2,14,7.2,1.5),(9,26,12.5,3.4),(-11,28,13,3.2),(-3.0,12,.35,1.0),(3.6,8.5,.25,.80),(-6.3,6.5,.2,.9),(7,14,.7,1.5))):DR.append((cloud((x,y,z),s,i+k),x,1 if z>2 else .35))
def drift(t,v=.22):
    for o,x,f in DR:o.location.x=x+v*f*t
class Clock:
    """own creature: a yellow arch with an arched face and a cloud breathing in its glass belly (the real clock looks different)"""
    def __init__(s,p=None,loc=(0,1,0),sc=1):
        s.r=empty(p,loc);s.r.scale=(sc,)*3;b=s.b=empty(s.r)
        hole=[(x,z+.62) for x,z in archp(.80,.72)];poly(archp(1.32,2.95),.95,YEL,(0,0,.18),b,bev=.06,hole=[(x,z) for x,z in hole])
        poly(archp(.86,.76),.06,TEALL,(0,.42,.77),b,bev=0)
        a=[(.90*u,v) for u,v in()];c=[(.90,0)]+[(.90*math.cos(q),.74+.90*math.sin(q)) for q in [i/28*pi for i in range(29)]]+[(-.90,0),(.90,0)]
        tube([(x,-.53,z+.76) for x,z in c],.055,CREAM,b);poly(archp(.80,.72),.02,GL,(0,-.47,.80),b,bev=0)
        poly(archp(.86,.52),.10,CREAM,(0,-.50,2.62),b,bev=.03);s.C=(0,-.58,3.22)
        for i in range(12):
            q=i/12*2*pi;x,z=.66*math.sin(q),.66*math.cos(q);
            if z<-.45:z=-.45
            box((.055 if i%3 else .10,.04,.13 if i%3 else .19),(x,-.57,3.22+z),PLUM,.012,b,rot=(0,q,0))
        s.M=empty(b,s.C);box((.075,.04,.62),(0,-.04,.25),PLUM,.015,s.M);s.H=empty(b,s.C);box((.11,.04,.42),(0,0,.16),PLUM,.015,s.H);cyl(.08,.12,(0,-.62,3.22),MAG,b,(pi/2,0,0),n=28)
        s.cl=cloud((0,0,.98),.70,1,b,inn=1)
        for x in(-.72,.72):q=ico((x,-.05,.12),.30,YELD,p=s.r);q.scale=(.34,.42,.24)
        box((1.0,.16,.14),(1.62,0,3.55),YELD,.05,b);w=cyl(.20,.12,(2.02,0,3.42),CREAM,b,(pi/2,0,0),n=32);s.ch=cyl(.022,1,(2.22,0,3),BRASS,b,n=10,bev=0);s.W=empty(b,(2.22,0,2.2));cyl(.27,.62,(0,0,-.31),MAG,s.W,bev=.07);tube([(.10*math.cos(q),0,.08+.10*math.sin(q)) for q in [i/16*2*pi for i in range(17)]],.028,BRASS,s.W)
    def set(s,br,wt,ang,sq=0):   # breath 0..1, weight height 0..1, hands (rad), squash
        s.cl.scale=(.50+.26*br,.50+.10*br,.50+.62*br);s.b.scale=(1+.03*br-sq*.05,1,1-.012*br+sq*.05);z=1.0+1.9*wt;s.W.location.z=z;s.ch.location.z=(z+.1+3.42)/2;s.ch.scale.z=3.42-z-.1;s.M.rotation_euler=(0,ang,0);s.H.rotation_euler=(0,ang/12+4.9,0)
def person(x,y,z,h,m,p=None,hat=0):
    e=empty(p,(x,y,z));e.scale=(h,)*3;cyl(.21,.70,(0,0,.35),m,e,r2=.10,bev=.03,n=20);ico((0,0,.86),.14,CREAM,.02,1,1,1.05,3,e)
    if hat:cyl(.19,.03,(0,0,.965),PLUM,e,bev=.01,n=24);cyl(.115,.24,(0,0,1.08),PLUM,e,bev=.015,n=24)
    return e
def glassbox(w,d,h,loc,p=None):
    e=empty(p,loc);box((w,d,h),(0,0,h/2),GL,.02,e,seg=2)
    for a in(-1,1):
        for b in(-1,1):box((.07,.07,h+.06),(a*w/2,b*d/2,h/2),BRASS,.015,e)
        for z in(0,h):box((w,.07,.07),(0,a*d/2,z),BRASS,.015,e);box((.07,d,.07),(a*w/2,0,z),BRASS,.015,e)
    return e
CAM=((.3,-11.6,1.7),(0,1,2.15),45);SKY=((.36,.80,.74),(.004,.20,.30));SUN=(5.4,(1,.90,.74),47,-42);pose=None;DAY=None
if SCN in('hook','wake','cover','calm'):
    world();K=Clock(loc=(-.42,1,0),sc=1.0)
    if SCN=='calm':
        for o,x,f in DR:o.hide_render=True
    def pose(t):
        if SCN=='calm':  # 0..1: everything winds down
            e=1-(1-t)**3;K.set(.5*(1-e),.55*(1-e),2.2+3.0*e);K.b.rotation_euler=(.05*e,.05*sm(.55,1,t),0);return
        v=t if SCN!='wake' else max(0,t-.35);s=1 if SCN!='wake' else sm(.3,1.0,t);b=.5-.5*math.cos(v*2*pi/1.5);b*=s
        K.set(b,(.12+.80*b),5.2+v*2.0944,.5*math.sin(v*2*pi/.75)*s);K.b.rotation_euler=(0,.022*math.sin(v*2*pi/1.5)*s,0);drift(.9*math.sin(t*2*pi/3) if SCN!='wake' else (1-sm(0,1.2,t))*-28,.6 if SCN!='wake' else 1)
elif SCN=='where':
    world();FL=[]
    for i in range(3):
        e=empty(None,(0,1.6,0));w=4.0-.35*i;box((w+.24,2.0,.16),(0,0,1.36),CREAM,.04,e);xs=(-1,0,1);u=w/3
        for x in xs:arch(x*u,-.55,u/2,.72,.15,.42,(YEL,STONE,YEL)[i],e)
        box((w,.12,1.36),(0,.72,.66),TEAL if i==2 else YELD,.02,e);FL.append(e)
    K=Clock(FL[2],(-.10,-.62,1.44-1.44),.0001);RT=empty(FL[2],(0,-1,0))
    K.r.location=(0,-.25,.02);K.r.scale=(.265,)*3
    cloud((-2.6,.5,.2),.7,2);cloud((2.7,.2,.15),.55,1)
    for x,m in((-1.2,PLUM),(1.2,TEALL)):person(x,-.35,0,.85,m,FL[0]);person(x*.9,-.35,0,.80,(TEALL,PLUM)[x>0],FL[1])
    tp=cloud((0,0,1.55),.95,0,FL[2],.7);poly(archp(.36,.0),.10,MAG,(1.05,-.35,1.46),FL[2])
    def pose(t):
        for i,e in enumerate(FL):
            u=cl((t-.12*i)/.22);z=1.45*i+6.5*(1-u*u)*(i>0 or 0)-(1-u)*2*(i==0);w=math.sin(cl((t-.12*i-.22)/.18)*pi)*(1-0);e.location.z=z-0.0*w;e.scale=(1+.04*w,1,1-.05*w)
        K.set(.5-.5*math.cos(t*4*pi),.3+.5*(.5-.5*math.cos(t*4*pi)),t*9);drift(t*3)
    CAM=((.3,-11.6,1.9),(0,1,2.25),43)
elif SCN=='no':
    world(k=1);OB=[]
    for i,x in enumerate((-1.62,0,1.62)):cyl(.70,.5,(x,.8,.2),(YEL,CREAM,YEL)[i],bev=.06);cyl(.60,.02,(x,.8,.455),TEAL,bev=0)
    e=empty(None,(-1.62,.8,.46));cyl(.44,1.45,(0,0,.73),PLUM,e,bev=.06);cyl(.445,.42,(0,0,1.22),BRASS,e,bev=.05);cyl(.17,.16,(0,0,1.53),CREAM,e,bev=.03);box((.30,.05,.08),(0,-.44,.62),CREAM,.01,e);box((.08,.05,.30),(0,-.44,.62),CREAM,.01,e);OB.append(e)
    e=empty(None,(0,.8,.46));box((.80,.62,.85),(0,0,.95),CREAM,.16,e,seg=6);[cyl(.06,.46,(x,0,.30),BRASS,e,n=16) for x in(-.2,.2)];tube([(0,0,1.3),(0,0,1.7),(.12,0,2.1),(-.10,0,2.5),(.05,0,2.85),(0,0,3.2)],.085,CREAM,e);OB.append(e)
    e=empty(None,(1.62,.8,.46));box((.95,.85,.12),(0,0,.72),MAG,.05,e);box((.95,.12,1.25),(0,.38,1.35),TEALL,.05,e);[box((.11,.11,.70),(a*.38,b*.32,.35),TEALL,.02,e) for a in(-1,1) for b in(-1,1)];OB.append(e)
    def pose(t):     # seconds in the scene: battery drops at .45, plug at 1.3, the chair stays empty and wobbles
        for e,t0 in((OB[0],.42),(OB[1],1.22)):
            u=max(0,t-t0);e.location.z=.46+(1.4*u-9*u*u);e.rotation_euler=(0,(.6 if t0<1 else .02)*u,0);e.scale=(1,)*3
            if e.location.z<-3.2:e.location.z=-3.2
        OB[2].rotation_euler=(0,.07*math.sin((t-1.9)*14)*math.exp(-(t-1.9)*2.2) if t>1.9 else 0,0);drift(t)
    CAM=((.2,-11.6,2.5),(0,1,1.95),45)
elif SCN=='push':
    world();poly(archp(2.2,2.15),.5,YEL,(0,1.4,-.35),bev=.08);poly(archp(1.95,2.12),.5,CREAM,(0,1.3,-.33),bev=.03);C=(0,.95,2.0)
    for i in range(12):
        q=i/12*2*pi;x,z=1.62*math.sin(q),1.62*math.cos(q);box((.12 if i%3 else .20,.06,.26 if i%3 else .40),(x,1.0,2.0+z),PLUM,.03,rot=(0,q,0))
    M=empty(None,C);box((.17,.09,1.55),(0,-.10,.62),PLUM,.04,M);H=empty(None,C);box((.24,.09,.95),(0,0,.36),PLUM,.04,H);cyl(.17,.24,(0,.88,2.0),MAG,None,(pi/2,0,0));pc=cloud((0,0,0),.62,3)
    ey=[ico((s*.17,-.55,.16),.055,PLUM,p=pc,sub=3) for s in(-1,1)];[setattr(e,'scale',(.09,.06,.12)) for e in ey]
    def pose(t):
        a=-.95+1.75*(t+.035*math.sin(t*8*pi));M.rotation_euler=(0,a,0);H.rotation_euler=(0,3.75+a/12,0)
        r=1.18;bx,bz=r*math.sin(a),r*math.cos(a);k=.58+.03*math.sin(t*8*pi);pc.location=(bx-.62*math.cos(a)-.05,.35,2.0+bz+.62*math.sin(a)-.10);pc.rotation_euler=(0,a*.35,0);pc.scale=(k*(1-.10*math.sin(t*8*pi)),k,k*(1+.10*math.sin(t*8*pi)));drift(t*3)
    CAM=((.3,-10.6,1.8),(0,1,2.0),45)
elif SCN=='warm':
    world(k=2);cyl(1.75,.34,(0,1,.1),YEL,bev=.08,n=64);glassbox(2.3,1.7,2.2,(0,1,.30));c=cloud((0,1,.5),.6,1,inn=1);SN=ico((0,0,0),.58,mat('sn',(1,.60,.06),.5,emit=1.6),p=None);MO=ico((0,0,0),.46,mat('mo',(.80,.90,1),.6,emit=.8),.04,3)
    def pose(t):     # one day: noon at t=.32, midnight at t=.85
        a=(t-.32)*2*pi*.94;d=.5+.5*math.cos(a);SN.location=(3.0*math.sin(a),5.5,1.0+3.75*math.cos(a));MO.location=(-3.0*math.sin(a),5.5,1.0-3.75*math.cos(a))
        s=.42+.46*sm(0,1,d);c.scale=(s*1.10,s*.98,s*1.55);c.location.z=.44+.10*s;drift(t*4);DAY(sm(.15,.8,d))
    CAM=((.3,-11.0,1.8),(0,1,2.2),46)
elif SCN=='lift':
    world(k=1);glassbox(1.7,1.4,1.5,(-.62,1,.12));c=cloud((-.62,1,.3),.6,2,inn=1);pl=box((1.5,1.2,.12),(-.62,1,1.2),BRASS,.03);rod=cyl(.06,1,(-.62,.95,2),BRASS,n=16,bev=0)
    box((.30,.42,2.7),(-1.92,.95,1.3),YEL,.08);piv=empty(None,(-1.92,.95,2.62));box((3.75,.20,.20),(1.80,0,0),YEL,.06,piv);cyl(.20,.50,(-1.92,.95,2.62),CREAM,None,(pi/2,0,0),n=32)
    W=empty(None);cyl(.34,.74,(0,0,-.55),MAG,W,bev=.09);tube([(0,0,-.2),(0,0,.12)],.03,BRASS,W);G=empty(None,(1.42,1.75,.95));cyl(.66,.20,(0,0,0),CREAM,G,(pi/2,0,0),n=48);cyl(.16,.34,(0,0,0),PLUM,G,(pi/2,0,0),n=28)
    for i in range(14):q=i/14*2*pi;box((.17,.20,.17),(.72*math.sin(q),0,.72*math.cos(q)),CREAM,.03,G,rot=(0,q,0))
    for q in range(4):box((.12,.05,.34),(.38*math.sin(q*pi/2),-.12,.38*math.cos(q*pi/2)),TEALL,.02,G,rot=(0,q*pi/2,0))
    def pose(t):     # quick lift 0-.36, slow sink .42-1
        h=sm(.0,.36,t)-.85*cl((t-.42)/.58);a=-.12+.42*h;piv.rotation_euler=(0,-a,0);zr=2.62+1.30*math.tan(a);z0=zr-1.45;pl.location.z=z0;rod.location.z=(z0+zr)/2;rod.scale=(1,1,zr-z0)
        q=(z0-.20)/1.05;c.scale=(.66,.56,q);c.location.z=.16+.30*q;W.location=(-1.92+3.45*math.cos(a),.95,2.62+3.45*math.sin(a)-.12);G.rotation_euler=(0,3.4*cl((t-.42)/.58),0);drift(t*4)
    CAM=((.25,-10.9,1.8),(-.05,1,2.0),45)
elif SCN=='four':
    world(k=2);T0=(0,1);poly(archp(.66,3.75),.22,CREAM,(0,1.55,.2),bev=.05);poly(archp(.50,3.72),.06,TEAL,(0,1.40,.25),bev=.01);ico((0,1,.62),.88,MAG);liq=cyl(.34,1,(0,1,1),MAG,n=40,bev=.0);cyl(1.15,.3,(0,1,.0),YEL,bev=.07,n=60)
    for i in range(9):box((.62 if i%4==0 else .38,.10,.07),(.95+(.12 if i%4==0 else 0),1,1.55+i*.32),CREAM,.02)
    br=[box((.10,.10,1.28),(1.62,1,1.55+4*.32+2*.32),PLUM,.03),box((.34,.10,.10),(1.50,1,1.55+4*.32),PLUM,.03),box((.34,.10,.10),(1.50,1,1.55+8*.32),PLUM,.03)]
    c=cloud((-1.65,.6,1.0),.62,1);sm_=ico((-1.65,1.8,2.6),.42,mat('sn',(1,.55,.05),.5,emit=1.5))
    def pose(t):
        h=1.55+4*.32+4*.32*sm(.18,.72,t)+.03*math.sin(t*30)*sm(.72,.8,t)*(1-t);liq.scale=(1,1,h-.8);liq.location.z=(h+.8)/2
        for o in br:o.scale=(max(.001,sm(.6,.75,t)),)*3
        c.location.z=.8+.1*math.sin(t*9);sm_.location.z=.6+2.9*sm(.1,.7,t);drift(t*4)
    CAM=((.3,-11.4,1.9),(.0,1,2.2),45)
elif SCN=='loaf':
    world(k=1);c=cloud((0,.9,.35),.95,0);LF=empty(None,(0,.9,1));P=[(-1.05,0),(1.05,0),(1.12,.55)]+[(1.22*math.cos(a)*(1+.0),.86+.46*math.sin(a)) for a in [i/20*pi for i in range(21)]]+[(-1.12,.55)]
    poly(P,1.15,BREAD,(0,0,0),LF,bev=.14);poly([(x*.98,.07+z*.90) for x,z in P],.06,CRUMB,(0,-.71,0),LF,bev=.02)
    for x in(-.62,0,.62):o=ico((x,-.05,1.36),.2,CRUMB,.1,3,x,p=LF,sub=4);o.scale=(.10,.52,.10);o.rotation_euler=(0,0,.5)
    R=empty(None,(1.95,.7,0));box((.50,.10,3.3),(0,0,1.65),CREAM,.03,R)
    for i in range(13):box((.32 if i%2==0 else .16,.03,.035),(-.25+(.16 if i%2==0 else .08),-.06,.25+i*.24),PLUM,.003,R)
    zb=1.0;ar=empty(None,(1.42,.55,1.5));AR=[box((.34,.08,.05),(0,0,z),MAG,.01,ar) for z in(0,.48)]
    def pose(t):
        h=.48*(sm(.22,.42,t)+.06*math.sin((t-.42)*26)*math.exp(-(t-.42)*7)*(t>.42));LF.location.z=1.02+h;c.scale=(.98-.08*h,.80,.92+.95*h);c.location.z=.30;LF.rotation_euler=(0,.03*math.sin(t*14)*(1-t),0)
        ar.location.z=1.09;AR[1].location.z=max(.02,h);drift(t*3)
    CAM=((.3,-10.0,1.7),(.15,1,1.75),46)
elif SCN=='man':
    world(k=2);box((5.0,3.0,.35),(0,2.0,.06),STONE,.06);arch(0,2.6,2.05,1.95,.38,.7,TEAL,None,0,.2);K=Clock(None,(-.10,2.2,.24),.72);AB=person(1.42,.75,.24,1.35,TEAL,hat=1);arm=empty(AB,(-.12,-.06,.62));tube([(0,0,0),(-.30,-.02,.16)],.05,TEAL,arm)
    CU=[]
    for s in(-1,1):
        e=empty(None,(s*1.72,1.55,.25));n=40;v=[];f=[]
        for j in range(2):
            for i in range(n+1):v.append((-s*1.70*i/n,.09*math.sin(i*1.25),3.75*j-.0))
        me=bpy.data.meshes.new('cu');me.from_pydata(v,[],[(i,i+1,n+2+i,n+1+i) for i in range(n)]);o=ob(me,MAG,e);CU.append(e)
    tube([(-1.9,1.55,4.02),(1.9,1.55,4.02)],.07,BRASS);PP=[]
    for r in range(3):
        for i in range(6+r%2):x=(i-(5+r%2)/2)*.78;PP.append((person(x,-1.1-r*.75,0,.72,(PLUM,TEALL,TEAL,YELD)[(i*3+r)%4],hat=(i+r)%3==0),i*1.7+r))
    def pose(t):     # curtains open .08-.4
        u=sm(.06,.34,t)
        for e in CU:e.scale=(1-.80*u,1+1.6*u,1)
        K.set(.5-.5*math.cos(t*8*pi),.2+.6*(.5-.5*math.cos(t*8*pi)),t*14);arm.rotation_euler=(0,.55*sm(.3,.42,t)+.12*math.sin(t*20),0)
        for e,f in PP:e.location.z=.14*max(0,math.sin(t*26+f))*sm(.3,.4,t)*(1-sm(.75,1,t))
        drift(t*4)
    CAM=((.0,-12.2,3.1),(0,1,2.25),44)
elif SCN=='wheel':
    world();E=empty(None,(0,1,2.05));tube([(1.62*math.cos(q),0,1.62*math.sin(q)) for q in [i/64*2*pi for i in range(65)]],.13,YEL,E);cyl(.26,.34,(0,0,0),CREAM,E,(pi/2,0,0),n=36);BL=[]
    for i in range(8):q=i/8*2*pi;tube([(0,0,0),(1.6*math.cos(q),0,1.6*math.sin(q))],.05,BRASS,E);BL.append((ico((0,0,0),.23,MAG if i==0 else CREAM,p=E),q))
    for s in(-1,1):tube([(0,1+s*.42,2.05),(s*.0-.72,1+s*.42,.0)],.09,YELD);tube([(0,1+s*.42,2.05),(.72,1+s*.42,0)],.09,YELD)
    tube([(0,.5,2.05),(0,1.5,2.05)],.10,BRASS);w=None
    def pose(t):     # turns, slows down, stops at .72, rocks back
        u=min(t,.70)/.70;a=6.6*(1-(1-u)**2.2)-(.16*math.sin((t-.70)*22)*math.exp(-(t-.70)*7) if t>.70 else 0);E.rotation_euler=(0,a,0)
        for o,q in BL:
            r=1.05+.32*math.cos(-q-a+0);k=math.cos(q-a) ;r=1.02+.34*(1 if k>0 else -1)*min(1,abs(k)*3);o.location=(r*math.cos(q),-.18,r*math.sin(q))
        drift(min(t,.7)*5)
    CAM=((.3,-11.2,1.8),(0,1,2.0),45)
elif SCN=='move':
    world(k=1);C0=empty(None,(0,.8,0));box((3.7,1.7,.20),(0,0,.62),CREAM,.05,C0);WH=[]
    for x in(-1.3,1.3):
        for y in(-.92,.92):e=empty(C0,(x,y,.36));cyl(.36,.16,(0,0,0),PLUM,e,(pi/2,0,0),n=36);cyl(.13,.19,(0,0,0),BRASS,e,(pi/2,0,0),n=20);[box((.07,.18,.52),(0,0,0),CREAM,.01,e,rot=(0,q,0)) for q in(0,pi/2)];WH.append(e)
    K=Clock(C0,(-.45,.15,.70),.74);[box(s,l,m,.04,C0,rot=(0,0,r)) for s,l,m,r in(((.85,.8,.62),(1.32,-.1,1.03),TEALL,.1),((.62,.6,.46),(1.36,-.05,1.58),YEL,-.2))]
    D=empty(C0,(1.36,-.2,1.82));cyl(.04,.9,(0,0,.45),PLUM,D,n=14);cloud((0,0,.92),.30,2,D,1.5);tube([(-1.8,0,.70),(-2.35,0,1.15),(-2.6,0,1.2)],.06,BRASS,C0)
    def pose(t):
        x=-6.2+12.6*t if 0 else -4.6*(1-sm(0,.42,t))+.35*t+5.2*sm(.86,1.25,t);C0.location.x=x
        for e in WH:e.rotation_euler=(0,x/.36,0)
        b=abs(math.sin(x*2.2));C0.location.z=.05*b;C0.rotation_euler=(0,.018*math.sin(x*2.2),0);K.set(.0,.0,1.1);D.rotation_euler=(0,.35*math.sin(t*22),0);K.b.rotation_euler=(0,.03*math.sin(x*3),0)
        drift(t*2)
    CAM=((.3,-11.4,1.9),(0,1,2.0),45)
elif SCN=='end':
    world(k=2);box((3.3,1.3,.30),(0,1,.12),CREAM,.10);box((3.0,1.5,2.35),(0,1.3,1.75),YEL,.28,seg=7);box((2.45,.10,1.75),(0,.57,1.80),TEAL,.18,seg=6);box((2.9,.9,.20),(0,-.35,.13),YELD,.07)
    for r in range(3):
        for i in range(10):box((.22,.20,.12),(-1.17+i*.26,-.12-r*.24,.28),MAG if (r,i)==(1,7) else CREAM,.03)
    nx=40;me=bpy.data.meshes.new('wa');me.from_pydata([(-1.14+2.28*i/nx,y,z) for y in(-.0,) for z in(0,1) for i in range(nx+1)],[],[(i,i+1,nx+2+i,nx+1+i) for i in range(nx)]);wa=ob(me,WATER);wa.location=(0,.50,1.0);FI=empty(None,(0,.44,1.5));f=ico((0,0,0),.2,MAG,p=FI);f.scale=(.23,.05,.14);poly([(0,0),(.2,.14),(.2,-.14)],.03,MAG,(.17,0,0),FI,bev=.01);ico((-.12,-.05,.04),.028,CREAM,p=FI,sub=2)
    dr=[(ico((0,0,0),.075,WATER,sub=3),i) for i in range(5)]
    def pose(t):
        for i in range(nx+1):x=-1.14+2.28*i/nx;wa.data.vertices[nx+1+i].co.z=.92+.10*math.sin(x*3.2+t*5.0)+.05*math.sin(x*6.5-t*7)
        wa.data.update();FI.location=(.75-.7*t,.42,1.42+.07*math.sin(t*6))
        for o,i in dr:u=(t*1.1+i*.2)%1;o.location=(1.18+.55*u,.42,1.55+1.1*u-2.7*u*u);o.scale=(.075*(u<.93),)*3
        drift(t)
    CAM=((.3,-10.8,2.2),(0,1,1.80),45)
# ---------- light, camera, render ----------
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,90,-.6));bpy.context.object.data.materials.append(SAND)
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links;bg=next(x for x in N if x.type=='BACKGROUND')
tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');r=N.new('ShaderNodeValToRGB');L.new(tc.outputs['Generated'],sp.inputs[0]);L.new(sp.outputs['Z'],r.inputs[0]);L.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.30;b2=N.new('ShaderNodeBackground');b2.inputs[0].default_value=(.80,.88,1,1);b2.inputs[1].default_value=.62;lp=N.new('ShaderNodeLightPath');mx=N.new('ShaderNodeMixShader');L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);L.new(b2.outputs[0],mx.inputs[1]);L.new(bg.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],next(x for x in N if x.type=='OUTPUT_WORLD').inputs[0])
e=r.color_ramp.elements;e[0].color=(*SKY[0],1);e[1].color=(*SKY[1],1);e[1].position=.36
sun=bpy.data.lights.new('s','SUN');sun.energy=SUN[0];sun.angle=.03;sun.color=SUN[1];so=bpy.data.objects.new('s',sun);col.objects.link(so);so.rotation_euler=(math.radians(SUN[2]),0,math.radians(SUN[3]))
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);col.objects.link(co);cam.lens=CAM[2];cam.sensor_fit='VERTICAL';cam.sensor_height=36;co.location=CAM[0];co.rotation_euler=(Vector(CAM[1])-co.location).to_track_quat('-Z','Y').to_euler();S.camera=co
if SCN=='warm':
    def DAY(d):
        m=lambda a,b:a+(b-a)*d
        e[0].color=(m(.10,SKY[0][0]),m(.10,SKY[0][1]),m(.36,SKY[0][2]),1);e[1].color=(m(.008,SKY[1][0]),m(.010,SKY[1][1]),m(.09,SKY[1][2]),1);sun.energy=m(.9,SUN[0]);sun.color=(m(.30,1),m(.45,.90),m(1,.74));b2.inputs[1].default_value=m(.55,.62);b2.inputs[0].default_value=(m(.25,.80),m(.35,.88),1,1)
S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.04;S.cycles.max_bounces=5;S.render.use_persistent_data=True
S.render.threads_mode='FIXED';S.render.threads=int(os.environ.get('TH','2'))
S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=pct;S.view_settings.view_transform='Khronos PBR Neutral';S.view_settings.exposure=-.42;S.render.image_settings.file_format='PNG'
# time of frame i, scenes differ
FT=dict(hook=lambda i,n:i/12,wake=lambda i,n:i/12,no=lambda i,n:i/12,end=lambda i,n:i/12).get(SCN,lambda i,n:i/(n-1))
if X5.isdigit():
    n=int(X5);os.makedirs(outp,exist_ok=True)
    for i in (ONLY or range(int(os.environ.get('F0','0')),int(os.environ.get('F1',n)),int(os.environ.get('INC','1')))):
        fn=f'{outp}/{i:03d}.png'
        if os.path.exists(fn) and not ONLY:continue
        pose(FT(i,n));S.render.filepath=os.path.abspath(outp)+f'/_t{os.getpid()}.png';bpy.ops.render.render(write_still=True);os.rename(S.render.filepath,fn)
else:
    if pose:pose(float(os.environ.get('T','0')))
    S.render.filepath=outp;bpy.ops.render.render(write_still=True)
    if X5=='depth':
        m=bpy.data.materials.new('dep');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();e=N.new('ShaderNodeEmission');cd=N.new('ShaderNodeCameraData');dv=N.new('ShaderNodeMath');dv.operation='DIVIDE';dv.inputs[0].default_value=2.5;o=N.new('ShaderNodeOutputMaterial');L.new(cd.outputs['View Z Depth'],dv.inputs[1]);L.new(dv.outputs[0],e.inputs[0]);L.new(e.outputs[0],o.inputs[0])
        S.view_layers[0].material_override=m;bg.inputs[1].default_value=0;b2.inputs[1].default_value=0;S.cycles.samples=4;S.cycles.use_denoising=False;S.cycles.max_bounces=0;S.view_settings.view_transform='Raw';S.view_settings.look='None';S.view_settings.exposure=0;S.render.resolution_percentage=pct//2;S.render.image_settings.color_mode='BW';S.render.image_settings.color_depth='16';S.render.filepath=outp.replace('.png','_d.png');bpy.ops.render.render(write_still=True)
