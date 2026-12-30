"""ep03 world: cobalt sculptures on white pebbles, apricot sky, one red thing.  film.py PCT SPP OUT SCENE [N FRAMES or 'depth']
still: film.py 100 26 fin/church.png church depth      animation: film.py 66 11 fin/hook hook 48  -> fin/hook/000.png ..."""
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
COB=mat('cob',(.006,.030,.42),.26,(.010,.055,.60),1.1,.10,30,coat=.7)
COBD=mat('cobd',(.003,.012,.16),.3,coat=.5);LBL=mat('lbl',(.10,.28,.78),.35,coat=.4)
CHK=mat('chk',(.86,.85,.82),.7,(.93,.92,.90),2,.25,18);WHT=mat('wht',(.93,.93,.92),.35,coat=.3)
RED=mat('red',(.80,.010,.012),.22,coat=.7);INK=mat('ink',(.004,.006,.02),.4);STEEL=mat('steel',(.74,.78,.84),.24,metal=1)
PEB=[mat('p%d'%i,c,.55,d,2.5,.12,14) for i,(c,d) in enumerate((((.88,.87,.85),(.95,.94,.92)),((.56,.60,.68),(.72,.75,.80)),((.93,.92,.90),(.86,.83,.79))))]
CLOTH=mat('cloth',(.70,.012,.012),.85,(.80,.02,.015),4,.5,60)
# ---------- pebble world ----------
def pebbles(gz,x0=-7,x1=7,y0=-9,y1=13,n=5200,clear=(),s=1):
    ms=[]
    for k in range(9):
        o=ico((0,0,0),1,PEB[k%3],.22,1.3,k,.62,3);o.scale=(1,1,1);ms.append(o.data);bpy.data.objects.remove(o)
    R=random.Random(4)
    for i in range(n):
        y=y0+(y1-y0)*R.random()**1.25;w=1+.045*(y-y0);x=R.uniform(x0,x1)*w
        if any((x-a)**2/(p*p)+(y-b)**2/(q*q)<1 for a,b,p,q in clear):continue
        r=(.06+.13*R.random()**2.2)*(1+.03*max(0,y))*s;o=bpy.data.objects.new('p',ms[i%9]);col.objects.link(o);o.location=(x,y,gz(x,y)+r*.25);o.scale=(r*R.uniform(1,1.35),r,r);o.rotation_euler=(R.uniform(-.3,.3),R.uniform(-.3,.3),R.uniform(0,6.3))
def ground(gz,peb=True,**k):
    grid(-22,22,-14,34,150,170,gz,CHK)
    if peb:pebbles(gz,**k)
def cairn(x,y,r,n=4,z=0,m=None,k=0):
    for i in range(n):
        q=r*(1-.17*i);ico((x+.10*r*math.sin(i*2.1+k),y,z+q*.42),q,(m or CHK) if (i+k)%4!=2 else COB,.12,1.4,i+k,.55,4);z+=q*.88
def loop(x,y,r,z=0,rz=0,m=None,th=.24):   # smooth standing ring, own sculpture
    n=60;tube([(x+math.cos(rz)*r*math.cos(a),y+math.sin(rz)*r*math.cos(a),z+r*.95+r*math.sin(a)*(1.0+.25*math.sin(a))) for a in [i/n*2*pi for i in range(n+1)]],r*th,m or COB,None,[1+.35*math.sin(i/n*2*pi+2) for i in range(n+1)])
def wave(x,y,h,z=0,m=None,k=0):           # leaning finger
    n=30;tube([(x+.16*h*math.sin(i/n*3.2+k),y,z-.1+h*i/n) for i in range(n+1)],h*.11,m or COB,None,[1.25-.75*(i/n)**1.6 for i in range(n+1)]);ico((x+.16*h*math.sin(3.2+k),y,z-.1+h),h*.075,m or COB)
def far(gz):
    for x,y,r,k in((-9,21,4.2,1),(8.5,24,5.2,2),(-1.5,29,4.6,3),(15,27,5,5),(-17,26,5.5,4)):ico((x,y,gz(x,y)+r*.15),r,CHK,.22,1.1,k,.62,5)
    loop(-5.6,14.5,1.9,gz(-5.6,14.5),.5);wave(5.4,13,4.4,gz(5.4,13));wave(6.8,14.5,3.0,gz(6.8,14.5),LBL,1.2);cairn(-3.6,11.5,.95,5,gz(-3.6,11.5),k=2);cairn(3.7,17,1.5,4,gz(3.7,17),k=1)
flat=lambda x,y:.05*fb(x*.7,y*.7)+.9*sm(9,26,y)+.5*sm(6,12,abs(x))
class Organ:
    """own sculpture of a small organ: 8 pipes, rounded case, white keys"""
    HS=(2.05,2.55,3.1,3.75,3.35,2.8,2.3,1.85)
    def __init__(s,p=None,red=4,keys=True,pipes=True,bags=True):
        s.r=empty(p);s.P=[]
        box((3.5,1.5,1.0),(0,0,.5),COB,.22,s.r,seg=6);box((3.7,1.65,.16),(0,0,1.05),WHT,.06,s.r);box((3.3,.06,.5),(0,-.76,.42),COBD,.02,s.r)
        if keys:
            box((1.9,.55,.13),(0,-.92,.80),WHT,.04,s.r)
            for i in range(13):box((.125,.42,.06),(-.84+i*.14,-.95,.90),WHT,.012,s.r)
            for i in(0,1,3,4,5,7,8,10,11):box((.07,.24,.07),(-.77+i*.14,-.86,.95),INK,.01,s.r)
            if bags:
                for i in(1,4,6,9,11):ico((-.84+i*.14,-1.05,.985),.075,CLOTH,.15,2,i,.75,3,s.r)
        for i,h in enumerate(s.HS):
            x=-1.45+i*.415;e=empty(s.r,(x,.05,1.12));m=RED if i==red else COB;s.P.append(e)
            if not pipes:cyl(.10,.04,(0,0,.02),INK,e,bev=0);continue
            cyl(.05,.42,(0,0,.2),m,e,r2=.17,bev=0);cyl(.17,h,(0,0,.4+h/2),m,e,bev=.012,n=36);tor=.17
            box((.20,.05,.13),(0,-.155,.62),INK,.02,e);box((.24,.07,.03),(0,-.165,.71),WHT,.01,e);cyl(.135,.02,(0,0,.4+h+.003),INK,e,bev=0);cyl(.185,.07,(0,0,.4+h-.04),m,e,bev=.02,n=36)
def person(x,y,z,h,m,rz=0,k=0,p=None):
    e=empty(p,(x,y,z));e.scale=(h,)*3;e.rotation_euler=(0,0,rz);cyl(.20,.66,(0,0,.33),m,e,r2=.10,bev=.03,n=20);ico((0,0,.82),.135,m,.03,1,k,1.05,3,e);return e
def pig(p=None):
    e=empty(p);ico((0,0,.62),.52,COB,.05,1.3,2,.86,4,e).scale=(.70,.52,.52)
    ico((-.60,0,.78),.33,COB,.03,1.2,1,.95,4,e);cyl(.135,.20,(-.92,0,.74),LBL,e,(0,pi/2,0),bev=.04,n=28)
    for s in(-1,1):
        ico((-1.025,s*.05,.75),.026,INK,p=e,sub=2);ico((-.83,s*.17,.90),.036,INK,p=e,sub=2);q=ico((-.55,s*.22,1.07),.13,COB,p=e,sub=3);q.scale=(.06,.10,.15);q.rotation_euler=(s*-.5,-.3,0)
        for u in(-.34,.34):cyl(.11,.42,(u,s*.22,.21),COB,e,bev=.04,n=20)
    tube([(.66+.10*i/24,.075*math.sin(i*.62),.74+.075*math.cos(i*.62)) for i in range(25)],.028,RED,e);return e
CAM=((0,-11,2.2),(0,1,2.75),47);SKY=((1.0,.80,.52),(1.0,.40,.115));SUN=(5.2,(1,.93,.84),48,-40);pose=None
if SCN in('hook','wait','cover'):
    ground(flat,clear=((0,1,2.1,1.1),));far(flat)
    O=Organ();O.r.location=(0,1,.03);O.r.scale=(1.12,)*3
    if SCN=='wait':
        O.r.location=(.75,2.6,.03)
        box((1.5,.55,.14),(-1.5,-.55,.62),WHT,.05)
        for x in(-2.05,-.95):box((.16,.45,.6),(x,-.55,.3),COB,.05)
        b=empty(None,(-1.5,-.55,.70));cyl(.40,.95,(0,.02,.45),COB,b,r2=.20,bev=.05);[tube([(s*.22,-.02,.80),(s*.40,-.22,.50),(s*.20,-.42,.18)],.085,COB,b) for s in(-1,1)];hd=empty(b,(0,0,1.10));ico((0,0,.10),.25,LBL,.02,1,1,1.05,4,hd)
        for s in(-1,1):ico((s*.09,-.235,.14),.026,INK,p=hd,sub=2)
        tube([(0,-.22,.0),(.0,-.38,-.35),(.03,-.50,-.80),(0,-.55,-1.25),(.05,-.75,-1.62),(.10,-1.05,-1.72)],.13,WHT,hd,[1.0,1.25,1.05,.8,.6,.2])
        F=[]
        for s in(-1,1):
            tube([(-1.5+s*.16,-.75,.80),(-1.5+s*.17,-1.12,.74),(-1.5+s*.17,-1.16,.18)],.10,LBL);f=empty(None,(-1.5+s*.17,-1.12,.10));box((.19,.42,.14),(0,-.12,0),COB,.06,f);F.append(f)
        g=pig();g.location=(1.55,-1.0,.03);g.scale=(.85,)*3;g.rotation_euler=(0,0,.35)
    def pose(t):
        for i,e in enumerate(O.P):
            k=1+.035*math.sin(t*5.2+i*.9);e.scale=(1/k**.5,1/k**.5,k)
        if SCN=='hook':O.P[4].location.z=1.12+.34*max(0,math.sin(t*2.6-.2));O.P[4].rotation_euler=(0,.07*math.sin(t*5.2),0)
        elif SCN=='wait':
            F[0].rotation_euler=(-.42*max(0,math.sin(t*2*pi/1.0)),0,0);hd.rotation_euler=(.03*math.sin(t*pi*2/2),0,.16*math.sin(t*pi*2/2))
    CAM=((.3,-11.2,1.75),(0,1,2.75),45) if SCN!='wait' else ((.1,-11.2,1.9),(-.05,1,2.35),47)
elif SCN in('church','pig'):
    ground(flat,clear=((0,2.6,2.0,2.4),)+(((.4,-3.5,2.2,2.6),) if SCN=='pig' else ()),n=5200);far(flat);B=empty(None,(0,2.4,0))
    box((3.0,4.2,2.5),(0,0,1.25),CHK,.05,B);poly([(-1.68,0),(1.68,0),(0,1.55)],4.4,COB,(0,0,2.48),B,bev=.04);poly([(-1.42,.06),(1.42,.06),(0,1.32)],.1,CHK,(0,-2.24,2.50),B)
    box((1.35,1.35,5.2),(-2.05,.4,2.6),CHK,.05,B);cyl(1.12,2.0,(-2.05,.4,6.15),COB,B,(0,0,pi/4),r2=.02,bev=0,n=4);ico((-2.05,.4,7.2),.12,RED,p=B)
    for z in(3.0,4.3):
        for x in(-2.3,-1.8):box((.24,.10,.62),(x,-.29,z),INK,.10,B,seg=5)
    cyl(1.0,1.5,(1.9,1.0,.75),CHK,B);cyl(1.12,.9,(1.9,1.0,1.93),COB,B,r2=.03,bev=0)
    arch=lambda w,h:[(-w,0),(w,0)]+[(w*math.cos(a),h+w*math.sin(a)) for a in [i/20*pi for i in range(21)]]
    poly(arch(.72,1.15),.16,COB,(0,-2.13,.02),B,bev=.03);poly(arch(.56,1.12),.18,INK,(0,-2.15,.02),B,bev=0);D=empty(B,(-.56,-2.27,.02));poly([(a+.56,b) for a,b in arch(.55,1.12)],.07,RED,(0,0,0),D,bev=.012)
    ico((.92,-.05,.75),.05,WHT,p=D,sub=3);cyl(.40,.06,(0,-2.24,3.12),INK,B,(pi/2,0,0));cyl(.30,.10,(0,-2.27,3.12),LBL,B,(pi/2,0,0))
    G=pig();G.scale=(.98,)*3
    def pose(t):    # 0..1 door opens, pig walks out
        D.rotation_euler=(0,0,-1.95*sm(.0,.25,t));w=sm(.18,.85,t);G.location=(-.0-.35*w,1.3-2.9*w,.05+.05*abs(math.sin(w*14)));G.rotation_euler=(.05*math.sin(w*14),0,pi/2-.75*sm(.7,1,t))
        if SCN=='church':D.rotation_euler=(0,0,0);G.location=(0,40,-5)
    CAM=((.6,-13.2,2.0),(-.35,1,3.3),44) if SCN=='church' else ((.35,-8.3,1.25),(-.25,0,1.75),42)
elif SCN=='slow':
    ground(flat,clear=((0,1,1.6,1.2),));far(flat);e=empty(None,(0,1,0))
    b,t_=1.55,.62;H=5.0;v=[(-b,-1,0),(b,-1,0),(b,1,0),(-b,1,0),(-t_,-.5,H),(t_,-.5,H),(t_,.5,H),(-t_,.5,H)];me=bpy.data.meshes.new('m');me.from_pydata(v,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);o=ob(me,COB,e,False);q=o.modifiers.new('b','BEVEL');q.width=.14;q.segments=5;me.shade_smooth()
    box((3.6,2.4,.3),(0,0,.12),WHT,.10,e);an=math.atan2(.5,H)
    pl=empty(e,(0,-.80,2.55));pl.rotation_euler=(-an,0,0);poly([(-.86,-1.75),(.86,-1.75),(.50,2.05),(-.50,2.05)],.06,WHT,(0,0,0),pl,bev=.02)
    for i in range(13):box((.34 if i%3 else .56,.05,.03),(0,-.06,-1.0+i*.23),INK,.005,pl)
    A=empty(e,(0,-1.02,.75));tube([(0,0,0),(0,0,4.9)],.05,STEEL,A);box((.62,.22,.42),(0,-.05,3.55),RED,.10,A,seg=5);ico((0,0,0),.16,WHT,p=A)
    cairn(-3.0,.2,.6,3,0,k=1)
    def pose(t):A.rotation_euler=(-.10,.40*math.sin((t-.5)*pi),0)     # one single swing
    CAM=((.3,-11.6,1.9),(0,1,2.95),45)
elif SCN=='years':
    # three stones with a bridge arc each side: the ball flies back 639 years, then the same way forward
    ground(flat,clear=((0,.6,.6,.6),(-2.15,.6,.7,.7),(2.15,.6,.7,.7)));far(flat)
    for x,h,m in((-2.15,1.5,CHK),(0,1.5,CHK),(2.15,1.5,CHK)):cyl(.62,h,(x,.6,h/2),m,r2=.56,bev=.06);cyl(.62,.12,(x,.6,h+.04),COB,bev=.03)
    # organ of 1361 left, today's small one right, mirror line in the middle
    def mini(x,n,k):
        e=empty(None,(x,.6,1.6));e.scale=(1.3,)*3;box((1.0,.5,.34),(0,0,.17),COB,.07,e)
        for i in range(n):hh=.55+.55*(1-abs(i-(n-1)/2)/(n/2));cyl(.055,hh,(-.36+.72*i/(n-1),0,.34+hh/2),COB if i!=n//2 else LBL,e,bev=.01,n=20)
    mini(-2.15,7,1);mini(2.15,7,1)
    for s in(-1,1):
        for i in range(1,16):a=i/16*pi;ico((s*(1.07-1.07*math.cos(a)),.6,1.95+2.7*math.sin(a)),.055,WHT,p=None,sub=2)
    BL=ico((0,0,0),.27,RED)
    def pose(t):    # 0..1 back  1..2 forward (1 -> 0 -> right)
        if t<1:u=sm(0,1,t);a=u*pi;x=-(1.07-1.07*math.cos(a));z=1.95+2.7*math.sin(a)
        elif t<1.5:u=sm(1,1.5,t);x=-2.14*(1-u);z=1.95+2.7*math.sin(u*pi)
        else:u=sm(1.5,2.5,t);a=u*pi;x=1.07-1.07*math.cos(a);z=1.95+2.7*math.sin(a)
        if abs(x)>1.9:z+=1.15*(abs(x)-1.9)/.24
        BL.location=(x,.45,z)
    CAM=((.2,-12.2,2.1),(0,1,2.75),44)
elif SCN=='keys':
    ground(flat,clear=((0,1,4.5,2.2),));far(flat);box((9,3.2,1.1),(0,1.6,.4),COB,.16);box((9,.5,2.4),(0,3.0,1.2),COB,.16);K=[];U=.80
    for i in range(-5,6):e=empty(None,(i*U,2.4,1.10));box((U-.05,2.9,.32),(0,-1.55,0),WHT,.06,e,seg=4);K.append(e)
    for i in(-5,-4,-2,-1,0,2,3,5):box((.46,1.55,.42),(i*U+U/2,1.75,1.36),INK,.07,seg=4)
    BG=[]
    for j,i in enumerate((-3,-1,0,2,4)):
        b=empty(None,(i*U,0,0));ico((0,0,.30),.36,CLOTH,.13,1.6,j,.80,5,b);n=ico((0,0,.62),.13,CLOTH,.2,3,j,1.0,3,b);tube([(.10*math.cos(a),.10*math.sin(a),.55) for a in [q/12*2*pi for q in range(13)]],.028,WHT,b);BG.append((b,i,.06+.13*j))
    def pose(t):
        for e in K:e.rotation_euler=(0,0,0)
        for b,i,t0 in BG:
            f=cl((t-t0)/.16);z=1.26+4.2*(1-f*f);d=sm(.95,1,f);w=max(0,1-(t-t0-.16)/.12) if f>=1 else 0
            b.location=(i*U,.05,z-.16*d);b.scale=(1+.16*w,1+.16*w,1-.24*w);K[i+5].rotation_euler=(.068*d,0,0)
    cl=lambda v:max(0,min(1,v))
    CAM=((.5,-7.4,4.6),(0,.9,1.75),41)
elif SCN=='crowd':
    ground(flat,clear=((0,3,2.1,1.2),),n=3800);far(flat);O=Organ(bags=True,red=5);O.r.location=(0,3.0,.03);O.r.scale=(1.05,)*3;PP=[];R=random.Random(3)
    for r in range(9):
        y=1.1-r*.72;n=8+(r%2)
        for i in range(n):
            x=(i-(n-1)/2)*.70+R.uniform(-.12,.12)
            if abs(x)<.30+.02*r:continue
            q=R.random();PP.append((person(x,y+R.uniform(-.12,.12),0,R.uniform(.72,.92),COB if q<.5 else LBL if q<.75 else WHT,k=i),R.uniform(0,6)))
    def pose(t):    # 0..1 the new pipe comes down, people jump
        u=1-(1-min(1,t/.55))**2.2;O.P[5].location.z=1.12+3.0*(1-u)
        for e,f in PP:e.location.z=.02+.26*max(0,math.sin((t-.55)*22+f*.35))*sm(.55,.62,t)
    CAM=((.0,-12.4,5.4),(0,1.4,2.0),44)
elif SCN=='air':
    ground(flat,clear=((0,1,2.4,1.4),));far(flat);O=Organ(red=99,pipes=False,bags=False);O.r.location=(0,3.3,.03);O.r.scale=(1.25,)*3;BB=[]
    for s in(-1,1):
        x=s*1.12;box((1.9,1.5,.22),(x,.2,.20),WHT,.07);top=empty(None,(x,.95,.32));box((1.9,1.5,.20),(0,-.75,0),COB,.07,top);F=[]
        for i in range(5):F.append(box((1.7-.02*(i%2)*8,1.3-.16*(i%2),.10),(x,.2,.3),LBL if i%2 else COB,.04))
        ico((0,-1.0,.22),.17,RED if s>0 else WHT,p=top);BB.append((top,F,s))
    def pose(t):    # loop 0..1
        for top,F,s in BB:
            a=.16+.62*(.5+.5*math.sin(t*2*pi+(s>0)*pi));top.rotation_euler=(-a,0,0)
            for i,f in enumerate(F):b=a*(i+.6)/5;f.rotation_euler=(-b,0,0);f.location=(f.location.x,.95-.72*math.cos(b),.32+.72*math.sin(b))
    CAM=((.3,-9.6,2.6),(0,1,2.05),45)
elif SCN=='wrong':
    ground(flat,clear=((0,2,3.2,2.6),),n=4200);far(flat);S2=[]
    for i in range(28):
        c=i%7;r=i//7;x=(c-3)*.74;z=.36+r*.72;o=ico((x,2.0,z),.36,COB if i<17 else RED,.05,1.3,i,.92,4);S2.append((o,i,z))
    box((5.5,.9,.16),(0,2.0,-.02),WHT,.06)
    def pose(t):    # 17 stand there, 11 more drop in
        for o,i,z in S2:
            if i<17:o.location.z=z
            else:u=max(0,min(1,(t-.10-(i-17)*.055)/.16));o.location.z=z+6*(1-u*u)
    CAM=((.3,-11.0,2.0),(0,1,2.75),45)
elif SCN=='ticket':
    ground(flat,clear=((0,.6,1.6,.7),));far(flat);E=empty(None,(0,.6,2.25))
    w,h=1.55,1.95;n=9;P=[(-w,-h),(w,-h)]
    for i in range(n):P+=[(w,-h+2*h*(i+.35)/n),(w-.13,-h+2*h*(i+.5)/n),(w,-h+2*h*(i+.65)/n)]
    P+=[(w,h),(-w,h)]
    for i in range(n)[::-1]:P+=[(-w,-h+2*h*(i+.65)/n),(-w+.13,-h+2*h*(i+.5)/n),(-w,-h+2*h*(i+.35)/n)]
    poly(P,.10,STEEL,(0,0,0),E,bev=.03)
    for s in(-1,1):
        q=empty(E,(0,0,0));q.rotation_euler=(0,0,0 if s<0 else pi);txt('ADMIT ONE',.36,(0,-.085,1.25),COB,q);txt('2640',.98,(0,-.085,.30),RED,q);txt('THE END',.42,(0,-.085,-.60),COB,q);box((2.3,.03,.035),(0,-.07,-1.05),COB,.005,q)
        for i in range(8):cyl(.055,.10,(-.95+i*.27,-.07,-1.45),COB,q,(pi/2,0,0),bev=.01,n=16)
    box((1.9,.8,.34),(0,.6,.12),COB,.10)
    def pose(t):E.rotation_euler=(0,0,.52*math.cos(t*pi))
    CAM=((.2,-10.4,1.7),(0,1,2.55),46)
elif SCN=='clock':
    ground(flat,clear=((0,1,1.5,1.0),(.6,-2.2,1.2,.6)));far(flat);box((2.7,1.2,.3),(0,1,.12),WHT,.1);box((2.3,1.0,.5),(0,1,.5),COB,.12);C=(0,.9,2.75)
    for x in(-.85,.85):cyl(.10,3.0,(x,1.2,2.0),COB)
    cyl(1.55,.55,C,COB,None,(pi/2,0,0),bev=.10,n=72);cyl(1.32,.60,C,WHT,None,(pi/2,0,0),bev=.03,n=72)
    for i in range(12):a=i/12*2*pi;box((.08 if i%3 else .13,.05,.24 if i%3 else .34),(1.08*math.sin(a),.58,2.75+1.08*math.cos(a)),COBD,.015,rot=(0,a,0))
    M=empty(None,(0,.55,2.75));box((.10,.05,1.05),(0,0,.42),INK,.02,M);Hh=empty(None,(0,.55,2.75));box((.14,.05,.74),(0,-.03,.28),INK,.02,Hh);cyl(.12,.10,(0,.52,2.75),RED,None,(pi/2,0,0))
    # winding key lying unused in the pebbles
    k=empty(None,(.15,-2.1,.34));k.scale=(1.15,)*3;k.rotation_euler=(.25,1.25,0);tube([(0,0,0),(0,0,.85)],.09,RED,k)
    for s in(-1,1):tube([(0+s*(.26-.26*math.cos(a)),0,1.02+.24*math.sin(a)) for a in [i/20*2*pi for i in range(21)]],.07,RED,k)
    def pose(t):M.rotation_euler=(0,.5+t*2*pi*.5,0);Hh.rotation_euler=(0,-1.0+t*pi/12,0)
    CAM=((.25,-10.6,1.8),(0,1,2.55),46)
# ---------- light, camera, render ----------
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,60,-.6));bpy.context.object.data.materials.append(CHK)
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links;bg=next(x for x in N if x.type=='BACKGROUND')
tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');r=N.new('ShaderNodeValToRGB');L.new(tc.outputs['Generated'],sp.inputs[0]);L.new(sp.outputs['Z'],r.inputs[0]);L.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.30;b2=N.new('ShaderNodeBackground');b2.inputs[0].default_value=(.80,.88,1,1);b2.inputs[1].default_value=.62;lp=N.new('ShaderNodeLightPath');mx=N.new('ShaderNodeMixShader');L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);L.new(b2.outputs[0],mx.inputs[1]);L.new(bg.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],next(x for x in N if x.type=='OUTPUT_WORLD').inputs[0])
e=r.color_ramp.elements;e[0].color=(*SKY[0],1);e[1].color=(*SKY[1],1);e[1].position=.36
sun=bpy.data.lights.new('s','SUN');sun.energy=SUN[0];sun.angle=.03;sun.color=SUN[1];so=bpy.data.objects.new('s',sun);col.objects.link(so);so.rotation_euler=(math.radians(SUN[2]),0,math.radians(SUN[3]))
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);col.objects.link(co);cam.lens=CAM[2];cam.sensor_fit='VERTICAL';cam.sensor_height=36;co.location=CAM[0];co.rotation_euler=(Vector(CAM[1])-co.location).to_track_quat('-Z','Y').to_euler();S.camera=co
S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.04;S.cycles.max_bounces=5;S.render.use_persistent_data=True
S.render.threads_mode='FIXED';S.render.threads=int(os.environ.get('TH','2'))
S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=pct;S.view_settings.view_transform='Khronos PBR Neutral';S.view_settings.exposure=-.42;S.render.image_settings.file_format='PNG'
# time of frame i, scenes differ
FT=dict(hook=lambda i,n:i/12,wait=lambda i,n:i/12,years=lambda i,n:2.5*i/(n-1),air=lambda i,n:i/n,clock=lambda i,n:i/12).get(SCN,lambda i,n:i/(n-1))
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
