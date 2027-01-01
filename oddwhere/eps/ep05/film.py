"""ep05 world: coral doorways standing in teal water under a violet and peach sky; the one strange thing is the hot pink water.
film.py PCT SPP OUT SCENE [N FRAMES]   12 frames per second, pose(t) in seconds, moments read from cues.json. ONLY=3,20 renders single frames"""
import os,bpy,math,random,sys,json
from mathutils import Vector,noise
pct=int(sys.argv[1]);spp=int(sys.argv[2]);outp=sys.argv[3];SCN=sys.argv[4];X5=sys.argv[5] if len(sys.argv)>5 else ''
ONLY=[int(q) for q in os.environ.get('ONLY','').split(',') if q]
random.seed(5);HERE=os.path.dirname(os.path.abspath(__file__))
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
FF=None
def txt(s,sz,loc,m,p=None,rot=(pi/2,0,0),dp=.03,F=0):
    global FD
    FD=FD or bpy.data.fonts.load(os.path.join(HERE,'../../kit/D.ttf'));c=bpy.data.curves.new('x','FONT');c.body=s;c.font=FD if not F else bpy.data.fonts.load(os.path.join(HERE,'../../kit/F.ttf'));c.size=sz;c.extrude=dp;c.align_x='CENTER';c.align_y='CENTER';c.materials.append(m);o=bpy.data.objects.new('x',c);col.objects.link(o);o.location=loc;o.rotation_euler=rot;return par(o,p)
def fb(x,y,o=4,s=0):return noise.fractal(Vector((x,y,s)),1.0,2.0,o)
def sm(a,b,x):t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def grid(x0,x1,y0,y1,nx,ny,f,m):
    v=[(x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny) for j in range(ny+1) for i in range(nx+1)];w=nx+1
    me=bpy.data.meshes.new('g');me.from_pydata([(x,y,f(x,y)) for x,y in v],[],[(j*w+i,j*w+i+1,j*w+i+w+1,j*w+i+w) for j in range(ny) for i in range(nx)]);return ob(me,m)

CUE={c['s']:c for c in json.load(open(os.path.join(HERE,'cues.json')))['cues']};ORD=list(CUE);ST0=0 if SCN not in CUE or SCN==ORD[0] else CUE[SCN]['a']-.13
MK=[x-ST0 for x in CUE.get(SCN,{}).get('m',[])] if SCN in CUE else []
cl=lambda v:max(0,min(1,v))
CORAL=mat('coral',(.88,.155,.07),.5,(.94,.24,.12),1.4,.10,22,coat=.25);CORD=mat('cord',(.50,.05,.04),.55);ROCK=mat('rock',(.60,.13,.13),.8,(.80,.25,.19),1.1,.35,7)
CREAM=mat('cream',(.95,.87,.74),.42,coat=.25);INK=mat('ink',(.030,.016,.17),.38,coat=.4);INKL=mat('inkl',(.17,.13,.62),.4,coat=.3);BRASS=mat('brass',(.95,.62,.16),.25,metal=1);YEL=mat('yel',(.98,.60,.03),.4,coat=.4)
PINK=mat('pink',(.96,.030,.30),.10,coat=1,emit=.32);PINKL=mat('pinkl',(1,.42,.66),.15,coat=1,emit=.25);CLEAR=mat('clear',(.45,.86,.95),.08,coat=1,emit=.20);FOAM=mat('foam',(.95,.99,1),.2,emit=.3);DARK=mat('dark',(.012,.006,.05),.5)
WOOD=mat('wood',(.80,.42,.13),.55,(.90,.55,.20),2.2,.12,14,coat=.2)
def seamat():
    m=bpy.data.materials.new('sea');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=bs(m);b.inputs['Base Color'].default_value=(.0,.255,.27,1);b.inputs['Roughness'].default_value=.10;b.inputs['Specular IOR Level'].default_value=.42
    g=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(.55,1.5,1);L.new(g.outputs['Object'],mp.inputs[0]);t=N.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=1.5;t.inputs['Detail'].default_value=2.5;L.new(mp.outputs[0],t.inputs['Vector']);p=N.new('ShaderNodeBump');p.inputs['Strength'].default_value=.22;p.inputs['Distance'].default_value=.22;L.new(t.outputs[0],p.inputs['Height']);L.new(p.outputs[0],b.inputs['Normal']);return m,mp
SEA,SEAM=seamat()
def glassmat():
    m=bpy.data.materials.new('gl');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();o=N.new('ShaderNodeOutputMaterial');x=N.new('ShaderNodeMixShader');t=N.new('ShaderNodeBsdfTransparent');g=N.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.04;t.inputs[0].default_value=(.93,.97,1,1);f=N.new('ShaderNodeLayerWeight');f.inputs[0].default_value=.16
    L.new(f.outputs['Fresnel'],x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(g.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0]);return m
GL=glassmat()
def sea(t):
    q=t*2*pi/3;SEAM.inputs['Location'].default_value=(.20*math.cos(q),.20*math.sin(q),.5*math.sin(q))
def doorway(x,y,w,h,th,m,rz=0,p=None,z=-.3):   # a door frame with a small ledge, standing in the water
    o=empty(p,(x,y,z));o.rotation_euler=(0,0,rz);d=th*1.5
    for s in(-1,1):box((th,d,h),(s*(w/2+th/2),0,h/2),m,th*.22,o,seg=4)
    box((w+2*th+.16,d+.1,th),(0,0,h+th/2),m,th*.25,o,seg=4);box((w+2*th+.5,d+.5,.30),(0,0,.32),m,.1,o,seg=4);return o
def world(k=0,doors=1,disc=(0,3.6)):
    bpy.ops.mesh.primitive_plane_add(size=400,location=(0,150,0));o=bpy.context.object;o.data.materials.append(SEA)
    if doors:
        R=random.Random(20+k)
        for x,y,w,h,m,rz in((-4.9,10,1.5,3.9,CORAL,.35),(5.3,12,1.9,5.2,CORAL,-.35),(-8.6,19,2.4,6.6,CORD,.3),(9.6,21,2.6,6.0,CORAL,-.3),(2.6,27,2.2,4.6,CORD,.1)):doorway(x+R.uniform(-.5,.5),y,w,h,w*.24,m,rz)
        for i in range(9):
            s=-1 if i%2 else 1;x=s*R.uniform(3.3,9);y=R.uniform(4,20);r=R.uniform(.35,1.1)*(1 if y>8 else .6);ico((x,y,-.05),r,ROCK,.35,1.6,i+k,R.uniform(.55,1.0))
        for s,x,y,h in((1,-7.4,14,4.6),(1,7.9,15.5,3.4),(1,-11.5,24,7.5),(1,13,26,8)):
            for j in range(4):ico((x+.35*math.sin(j*2+x),y,h*(j+.2)/4.2),h*.20*(1.15-.17*j),ROCK,.30,1.5,j+k+x,1.35)
    if disc:
        m=mat('sun',(1,.86,.55),.9,emit=1.0);o=cyl(4.1,.1,(disc[0],60,disc[1]+3),m,None,(pi/2,0,0),n=96,bev=0);o.visible_shadow=False
def slab(w,d,h=.34,loc=(0,1,0),m=None,p=None):return box((w,d,h),(loc[0],loc[1],loc[2]+h/2-.12),m or CORAL,.12,p,seg=5)
class Level:
    """water in a tank: front-to-back block with a moving top"""
    def __init__(s,w,d,loc,p,m=None,n=18):
        s.w,s.n=w,n;v=[];f=[]
        for y in(-d/2,d/2):
            for z in(0,1):
                for i in range(n+1):v.append((-w/2+w*i/n,y,z))
        q=n+1
        for i in range(n):f+=[(i,i+1,q+i+1,q+i),(2*q+i+1,2*q+i,3*q+i,3*q+i+1),(q+i,q+i+1,3*q+i+1,3*q+i)]
        f+=[(0,q,3*q,2*q),(n,2*q+n,3*q+n,q+n)];me=bpy.data.meshes.new('lv');me.from_pydata(v,[],f);s.o=ob(me,m or PINK,p,False);s.o.location=loc
        for pl in me.polygons:pl.use_smooth=pl.normal.z>.5 if 0 else False
    def set(s,h,t,amp=.025,tilt=0):
        q=s.n+1
        for k in(1,3):
            for i in range(q):x=i/s.n-.5;s.o.data.vertices[k*q+i].co.z=max(.004,h+(amp*math.sin(x*11+t*2*pi)+amp*.6*math.sin(x*19-t*4*pi)+tilt*x)*min(1,h*6))
        s.o.data.update()
class Stream:
    """falling water: a rope whose swellings run down. loops every second"""
    def __init__(s,r,p,m=None,nz=34,na=14):
        s.r,s.nz,s.na=r,nz,na;v=[(0,0,0)]*((nz+1)*na);f=[(j*na+i,j*na+(i+1)%na,(j+1)*na+(i+1)%na,(j+1)*na+i) for j in range(nz) for i in range(na)];me=bpy.data.meshes.new('st');me.from_pydata(v,[],f);s.o=ob(me,m or PINK,p)
    def set(s,x,y,z1,z0,t,on=1,dx=0):   # from z1 down to z0; dx = sideways throw
        s.o.hide_render=on<.02 or z1-z0<.02
        for j in range(s.nz+1):
            u=j/s.nz;z=z1+(z0-z1)*u;d=z1-z;rr=s.r*on*(1+.17*math.sin(d*7-t*2*pi)+.10*math.sin(d*13-t*4*pi+1))*(1-.18*u)*(1+.9*max(0,u-.93)/.07)
            for i in range(s.na):a=i/s.na*2*pi;s.o.data.vertices[j*s.na+i].co=(x+dx*math.sqrt(u)+rr*math.cos(a),y+rr*math.sin(a),z)
        s.o.data.update()
class Pipe:
    """clear pipe with water and light bubbles travelling along it"""
    def __init__(s,pts,r,p,m=None,nb=9,b=None):
        s.P=[Vector(q) for q in pts];tube(pts,r,GL,p);tube(pts,r*.74,m or PINK,p);s.B=[ico((0,0,0),r*.50,b or PINKL,p=p,sub=2) for _ in range(nb)];s.r=r;s.L=[0]
        for a,b in zip(s.P,s.P[1:]):s.L.append(s.L[-1]+(b-a).length)
    def set(s,t,v=.5,on=1):
        for i,o in enumerate(s.B):
            d=((i/len(s.B)+t*round(v*len(s.B))/len(s.B))%1)*s.L[-1];j=max(k for k in range(len(s.P)-1) if s.L[k]<=d+1e-9);u=(d-s.L[j])/(s.L[j+1]-s.L[j]);o.location=s.P[j].lerp(s.P[j+1],u)+Vector((0,-s.r*.55,0));o.scale=(s.r*.42*on+1e-4,)*3
def rounded(pts,r=.16,n=6):   # polyline with round corners
    V=[Vector(q) for q in pts];R=[V[0]]
    for a,b,c in zip(V,V[1:],V[2:]):
        p=b+(a-b).normalized()*r;q=b+(c-b).normalized()*r
        for i in range(n+1):u=i/n;R.append(p*(1-u)**2+b*2*u*(1-u)+q*u*u)
    return [tuple(q) for q in R+[V[-1]]]
def tank(w,d,h,loc,p,m=None,fr=None):
    e=empty(p,loc);fr=fr or CREAM;box((w,.03,h),(0,-d/2,h/2),GL,0,e);[box((.03,d,h),(s*w/2,0,h/2),GL,0,e) for s in(-1,1)]
    box((w+.10,d+.10,.07),(0,0,0),fr,.025,e)
    for a in(-1,1):
        for b in(-1,1):box((.06,.06,h),(a*w/2,b*d/2,h/2),fr,.02,e)
        box((w+.06,.06,.06),(0,a*d/2,h),fr,.02,e);box((.06,d,.06),(a*w/2,0,h),fr,.02,e)
    return e,Level(w-.07,d-.07,(0,0,.035),e,m)
def wheel(loc,r,m,p=None,hub=None):   # valve wheel facing the viewer
    e=empty(p,loc);tube([(r*math.cos(q),0,r*math.sin(q)) for q in [i/40*2*pi for i in range(41)]],r*.16,m,e)
    for i in range(4):q=i*pi/2+.4;tube([(0,0,0),(r*math.cos(q),0,r*math.sin(q))],r*.11,m,e)
    cyl(r*.26,r*.35,(0,0,0),hub or CREAM,e,(pi/2,0,0),n=24);return e
def dial(loc,r,p):
    e=empty(p,loc);cyl(r,.06,(0,0,0),CREAM,e,(pi/2,0,0),n=40);cyl(r*1.14,.05,(0,.03,0),YEL,e,(pi/2,0,0),n=40)
    for i in range(7):q=-1.9+i*3.8/6;box((r*.07,.03,r*.2),(r*.78*math.sin(q),-.035,r*.78*math.cos(q)),INK,0,e,rot=(0,q,0))
    n=empty(e,(0,-.05,0));box((r*.1,.03,r*.75),(0,0,r*.28),CORAL,.005,n);return n
class Machine:
    """own simplified water machine (the real one looks different), about 3.9 high"""
    def __init__(s,loc=(0,1,0),sc=1,p=None,wm=None,bub=None,signs=0):
        s.r=empty(p,loc);s.r.scale=(sc,)*3;b=s.r
        box((2.55,.14,3.55),(0,.30,2.05),INK,.10,b,seg=5);[box((.22,.60,.5),(x,.25,.18),CORAL,.06,b) for x in(-.95,.95)];box((2.75,.24,.14),(0,.30,3.86),CREAM,.05,b)
        _,s.A=tank(1.15,.50,.62,(-.15,-.06,3.02),b,wm);_,s.T=tank(2.05,.46,.26,(-.10,-.06,2.20),b,wm);_,s.L=tank(.60,.46,.72,(-.82,-.06,1.18),b,wm);_,s.R=tank(.60,.46,.72,(.62,-.06,1.18),b,wm);_,s.B=tank(2.05,.52,.52,(-.10,-.06,.40),b,wm)
        s.S=[Stream(q,b,wm) for q in(.10,.055,.10,.055)];s.P=Pipe(rounded([(.80,-.06,.58),(1.16,-.06,.58),(1.16,-.06,4.02),(-.15,-.06,4.02),(-.15,-.06,3.70)]),.085,b,wm,13,bub)
        s.V=[wheel((-.82,-.36,2.12),.15,CORAL,b),wheel((.62,-.36,2.12),.15,CORAL,b)];s.D=[dial((-.98,.16,3.35),.21,b),dial((.72,.16,2.84),.17,b)];s.sg=[]
        if signs:
            for x,w in((-.82,'TAXES'),(.62,'SAVINGS')):g=empty(b,(x,-.42,1.00));box((1.10,.05,.36),(0,0,0),YEL,.05,g);txt(w,.205,(0,-.035,-.005),INK,g,dp=.008);s.sg.append(g)
    def set(s,t,a=.42,tr=.13,l=.35,r=.35,b=.30,on=(1,1,1,1),pv=1,am=.016):
        s.A.set(a,t,am);s.T.set(tr,t,am);s.L.set(l,t,am);s.R.set(r,t,am);s.B.set(b,t,am);z=.035
        s.S[0].set(-.15,-.06,3.02,2.20+tr,t,on[0]);s.S[1].set(-.82,-.06,2.18,1.20+l,t,on[1]);s.S[2].set(-.10,-.06,2.18,.42+b,t,on[2]);s.S[3].set(.62,-.06,2.18,1.20+r,t,on[3]);s.P.set(t,.25,pv)
        s.D[0].rotation_euler=(0,.5*math.sin(t*2*pi/3)+.4,0);s.D[1].rotation_euler=(0,-.6+.35*math.sin(t*4*pi/3),0)
def person(x,y,z,h,m,p=None,hm=None):
    o=empty(p,(x,y,z));o.scale=(h,)*3;cyl(.19,.68,(0,0,.34),m,o,r2=.10,bev=.03,n=22);ico((0,0,.85),.145,hm or CREAM,p=o,sub=3);return o
def limb(p,a,b,r,m):return tube([a,b],r,m,p)
class Pump:
    """the one yellow part that came from the plane"""
    def __init__(s,loc,sc,p=None):
        s.r=empty(p,loc);s.r.scale=(sc,)*3;o=s.r;cyl(.42,1.0,(0,0,0),YEL,o,(0,pi/2,0),bev=.08);[cyl(.47,.10,(x,0,0),CREAM,o,(0,pi/2,0),bev=.03) for x in(-.32,.0,.32)];cyl(.15,.5,(0,0,.5),YEL,o,bev=.03);cyl(.23,.10,(0,0,.74),INK,o,bev=.02);cyl(.15,.4,(-.68,0,0),YEL,o,(0,pi/2,0),bev=.03);cyl(.23,.10,(-.9,0,0),INK,o,(0,pi/2,0),bev=.02);box((.9,.5,.12),(0,0,-.46),INK,.04,o)
        s.w=wheel((0,-.50,0),.27,CORAL,o,INK)
CAM=((.3,-11.6,1.9),(0,1,2.15),45);SKY=((1,.50,.40),(.20,.125,.62));SUN=(5.0,(1,.88,.76),50,-40);pose=None

def sc_hook(cover=0):
    world(0);n=6;zt=1.62;dz=zt/n;dy=.46;y0=.35      # stairs come down toward us
    for i in range(n):box((3.0,dy+.1+ (3 if i==n-1 else 0),dz*(i+1)+.3),(0,y0-dy*(n-1-i)+ (1.5 if i==n-1 else 0)+.0,dz*(i+1)/2-.15),CREAM if i%2 else CORAL,.04,seg=4)
    M=Machine((.0,1.35,zt-.05),.66)
    P=[(y0+.75,zt)]                                  # path of the leak: treads and risers
    for i in range(n-1,-1,-1):
        f=y0-dy*(n-1-i)-dy/2-.05;P+=[(f-.03,dz*(i+1)),(f-.045,dz*i if i else .02)]
    P.append((P[-1][0]-1.15,.02));Q=[]
    for a,b in zip(P,P[1:]):
        k=max(3,int(math.hypot(b[0]-a[0],b[1]-a[1])/.045));Q+=[(a[0]+(b[0]-a[0])*i/k,a[1]+(b[1]-a[1])*i/k) for i in range(k)]
    Q.append(P[-1]);m_=len(Q);S_=[0]
    for a,b in zip(Q,Q[1:]):S_.append(S_[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
    NR=[]
    for i in range(m_):
        a=Q[max(0,i-2)];b=Q[min(m_-1,i+2)];d=Vector((b[0]-a[0],b[1]-a[1]));d.normalize();NR.append((d.y*1,-d.x) if 1 else 0)
    nx=26;v=[(0,0,0)]*(m_*(nx+1));f=[(j*(nx+1)+i,(j+1)*(nx+1)+i,(j+1)*(nx+1)+i+1,j*(nx+1)+i+1) for j in range(m_-1) for i in range(nx)];me=bpy.data.meshes.new('fl');me.from_pydata(v,[],f);FL=ob(me,PINK)
    E=S_[-1]
    PE=person(2.02,-1.05,.12,1.55,INKL);mop=empty(PE,(-.10,-.16,.50));limb(mop,(0,0,.28),(0,0,-.44),.018,WOOD);[limb(mop,(0,0,-.40),(.09*math.cos(q),.09*math.sin(q),-.52),.022,CREAM) for q in [i*.9 for i in range(7)]];limb(PE,(.06,-.10,.56),(-.10,-.17,.60),.03,INKL);slab(1.3,1.5,.34,(2.15,-1.1,-.05))
    DR=[ico((0,0,0),.05,PINK,p=None,sub=3) for _ in range(10)]
    def pose(t):
        M.set(t,a=.40,b=.44,am=.03);sea(t)
        for j in range(m_):
            s=S_[j];u=s/E;W=.36+.62*u+.07*math.sin(s*3.1-t*2*pi)+.05*math.sin(s*7.3-t*4*pi);last=sm(.84,1.0,u);W*=1+.55*last;ny,nz=NR[j]
            if j==m_-1:W*=.9
            for i in range(nx+1):
                x=(i/nx*2-1);e=1-abs(x)**5;w=.030*math.sin(s*9-t*4*pi+2.2*math.sin(x*3))+.022*math.sin(s*17-t*6*pi+x*9);h=(.075+w)*e-.035*(1-e);h*=(1-.55*last)*(1 if j<m_-3 else .3)
                FL.data.vertices[j*(nx+1)+i].co=(.05*math.sin(s*1.4)+x*W*(1+.05*math.sin(s*5+(x>0)*2)),Q[j][0]-abs(ny)*h*1.0,Q[j][1]+abs(nz)*h)
        FL.data.update();mop.rotation_euler=(.12,.38*math.sin(t*2*pi),0);PE.rotation_euler=(0,.05*math.sin(t*2*pi),0)
        for i,o in enumerate(DR):
            u=(t+i*.37)%1;j=int((.12+.72*((i*.618)%1))*m_);x=.55*math.sin(i*2.4);o.location=(x+.35*u*math.sin(i*5),Q[j][0]-.55*u-.05,Q[j][1]+.10+1.1*u-1.9*u*u);q=.05*(.6+.5*math.sin(i*3)**2)*(1 if u<.85 else .01);o.scale=(q,)*3
    return pose
def sc_what():
    world(1);slab(5.2,2.6,.5,(0,1.3,0));M=Machine((-.45,1.2,.30),.98);P=person(1.72,.75,.34,3.75,INKL);a=empty(P,(-.09,-.05,.60));limb(a,(0,0,0),(-.17,-.04,.06),.032,INKL)
    R=empty(None,(2.45,.7,.35));box((.30,.08,3.75),(0,0,1.875),CREAM,.03,R);[box((.20 if i%5==0 else .11,.03,.03),(-.05+(0 if i%5==0 else -.045),-.045,.02+i*3.7/20),INK,0,R) for i in range(21)];txt('2 m',.19,(0,-.05,3.90),CREAM,R) if 0 else None
    def pose(t):
        u=lambda a,b:sm(a,b,t);M.set(t,a=.05+.40*u(0,.8),tr=.02+.13*u(.5,1.1),l=.02+.36*u(.9,2.0),r=.02+.28*u(1.1,2.3),b=.02+.32*u(1.0,2.4),on=(u(.3,.6),u(.7,1),u(.7,1),u(.8,1.1)));a.rotation_euler=(0,.35*math.sin(t*3),0);P.location.z=.34+.05*abs(math.sin(t*4));R.scale=(1,1,max(.01,u(2.5,3.0)));sea(t)
    return pose
def sc_money():
    world(2);slab(4.2,2.6,.4,(0,1,0));e_,LV=tank(3.0,1.5,1.25,(0,1,.34),None);tp=empty(None,(0,1,4.45));cyl(.36,.9,(0,0,.25),INK,tp,bev=.05);cyl(.46,.16,(0,0,-.2),YEL,tp,bev=.04)
    DP=[]
    for i in range(4):
        n=28;m=18;v=[];f=[]
        for j in range(m+1):
            q=j/m*pi;rr=math.sin(q)*(1-math.cos(pi-q)*-.0)*((1-math.cos(pi-q))/2+.0)**.0;z=math.cos(q);rr=math.sin(q)*(.5-.5*z)**.55;z=z*1.25 if z>0 else z
            for k in range(n):v.append((rr*math.cos(k/n*2*pi),rr*math.sin(k/n*2*pi),z))
        f=[(j*n+k,(j+1)*n+k,(j+1)*n+(k+1)%n,j*n+(k+1)%n) for j in range(m) for k in range(n)];me=bpy.data.meshes.new('d');me.from_pydata(v,[],f);d=empty(None);o=ob(me,PINK,d);c=empty(d,(0,-.80,-.28));cyl(.60,.07,(0,0,0),CREAM,c,(pi/2,0,0),bev=.02,n=48);txt('£',1.05,(0,-.05,-.02),INK,c,dp=.02,F=1).data.offset=.035;DP.append(d)
    CO=[(ico((0,0,0),.07,PINK,sub=2),i) for i in range(14)]
    def pose(t):
        sea(t);h=.45+.16*t;hit=0
        for i,d in enumerate(DP):
            s=t-(-.55+.72*i);g=sm(-.35,.12,s);z=4.15-.35*g-(4.6*max(0,s-.12)**2 if s>.12 else 0);top=.38+h;dead=z<top-.1
            d.location=((0,.45,-.45,.1)[i]*sm(.1,.4,s),.75,z);q=.62*g;d.scale=(1e-4,)*3 if dead or g<=0 else (q*(1-.12*sm(.12,.5,s)),q*(1-.1*sm(.12,.5,s)),q*(1+.15*sm(.12,.5,s)))
            ti=.12+math.sqrt(max(0,(3.8-top)/4.6));sp=s-ti
            if 0<sp<.6:hit=max(hit,1-sp/.6)
            if 0<=sp<.55:
                for o,k in CO:a=k/14*2*pi;o.location=((0,.45,-.45,.1)[i]+1.1*sp*math.cos(a),.75+.5*sp*math.sin(a),top+3.2*sp*(.7+.3*(k%3))-6.5*sp*sp);o.scale=(.10*(1-sp),)*3
        if not hit:
            for o,k in CO:o.location.z=-2
        LV.set(h,t*1.5,.035+.09*hit)
    return pose
def sc_flow():
    world(0,disc=None);M=Machine((.02,1.2,-.02),1.16,signs=1);slab(4.4,2.2,.3,(0,1.3,-.1))
    def pose(t):
        m=MK;u=lambda a,b:sm(a,b,t);f0=u(.25,.6);tx=u(m[0]-.1,m[0]+.2);sv=u(m[1]-.1,m[1]+.2);pu=u(m[2]-.05,m[2]+.3)
        M.set(t,a=.52-.26*u(.3,m[2])+.24*u(m[2]+.3,m[2]+1.3),tr=.02+.14*u(.4,.9),l=.02+.50*u(m[0]+.1,m[0]+1.5),r=.02+.50*u(m[1]+.1,m[1]+1.3),b=.10+.26*u(.9,m[2])-.12*u(m[2],m[2]+1.4),on=(f0,tx,u(.7,1.0),sv),pv=pu)
        for g,a in zip(M.sg,m):k=cl((t-a+.05)/.25);q=1+2.2*(k-1)**3+1.2*(k-1)**2 if k>0 else 1e-3;g.scale=(max(1e-3,q),)*3
        M.V[0].rotation_euler=(0,2.5*tx,0);M.V[1].rotation_euler=(0,2.5*sv,0);sea(t)
    return pose
def sc_valve():
    world(1);slab(5.4,2.6,.36,(0,1.2,0));pi_=rounded([(-3.6,1.5,3.35),(-1.25,1.5,3.35),(-1.25,1.5,2.75)],.3);tube(pi_,.24,INK);cyl(.33,.14,(-1.25,1.5,2.75),YEL,bev=.03);W=wheel((-1.95,1.0,3.35),.72,CORAL,None,CREAM);cyl(.1,.5,(-1.95,1.25,3.35),BRASS,None,(pi/2,0,0));_,LV=tank(1.5,1.1,1.45,(-1.25,1.5,.26),None);ST=Stream(.19,None)
    bd=empty(None,(1.28,1.1,.3));box((2.35,.16,3.0),(0,0,1.75),CREAM,.06,bd);box((2.55,.30,.16),(0,0,3.3),INK,.05,bd);[box((.16,.4,.5),(x,.05,.12),INK,.04,bd) for x in(-.8,.8)]
    for i in range(1,8):box((2.15,.01,.012),(0,-.083,.42+i*.34),INKL,0,bd)
    for i in range(1,7):box((.012,.01,2.6),(-1.07+i*.306,-.083,1.75),INKL,0,bd)
    g=lambda u:1.05+.10*math.sin(u*16)*(1-sm(.42,.5,u))+1.55*sm(.42,.80,u)-.12*math.sin((u-.8)*30)*sm(.8,.84,u)*(1-u)*4
    c=bpy.data.curves.new('ln','CURVE');c.dimensions='3D';c.bevel_depth=.045;c.bevel_resolution=3;s=c.splines.new('POLY');s.points.add(119);c.materials.append(PINK);lo=bpy.data.objects.new('ln',c);col.objects.link(lo);lo.parent=bd;pen=empty(bd);cyl(.10,.5,(0,-.20,.30),YEL,pen,bev=.02,rot=(-.35,0,0));cyl(.10,.16,(0,-.10,.02),INK,pen,bev=0,r2=.02,rot=(pi-.35,0,0))
    def pose(t):
        a=MK[0];w=sm(a-.05,a+.75,t);W.rotation_euler=(0,-4.2*w-.05*math.sin(t*9)*(1-w),0);U=.05+.95*cl(t/4.0);k=(a+.15)/4.0
        G=lambda u:.95+.09*math.sin(u*22)+1.62*sm(k,k+.42,u)
        for i,p in enumerate(s.points):u=U*i/119;p.co=(-1.05+2.1*u,-.10,G(u),1)
        pen.location=(-1.05+2.1*U,-.10,G(U));ST.set(-1.25,1.5,2.75,.32+.25+.75*sm(a+.2,3.9,t),t,.42+.9*w);LV.set(.25+.75*sm(a+.2,3.9,t),t,.03+.03*w);sea(t)
    return pose
def sc_garage():
    world(2);slab(5.6,4.4,.36,(0,1.8,0));b=(0,1.9,.22);W,H,D=3.9,3.25,2.3
    box((W,.16,H),(0,1.9+D/2,.22+H/2),INKL,.02);[box((.30,D,H),(s*W/2,1.9,.22+H/2),CORAL,.06) for s in(-1,1)];box((.34,.3,H),(-W/2,.75,.22+H/2),CORAL,.06);box((.34,.3,H),(W/2,.75,.22+H/2),CORAL,.06);box((W+.3,.34,.55),(0,.75,.22+H-.1),CORAL,.06)
    poly([(-W/2-.35,0),(W/2+.35,0),(0,1.05)],D+.5,CREAM,(0,1.9,.22+H+.10),bev=.05)
    M=Machine((-.35,2.0,.20),.70);P=person(1.05,1.15,.22,1.95,YEL);a=empty(P,(-.08,-.06,.60));limb(a,(0,0,0),(-.17,-.04,.05),.033,YEL);limb(a,(-.17,-.05,.05),(-.17,-.05,.24),.020,INK);ico((-.17,-.05,.25),.045,INK,p=a,sub=2)
    box((.62,.5,.4),(-1.42,1.0,.42),WOOD,.03);box((.42,.4,.3),(-1.46,1.0,.77),YEL,.03);tube([(.55+.14*math.cos(i*.5),1.15+.14*math.sin(i*.5),.27+i*.004) for i in range(50)],.035,CORD);l=ico((.9,1.75,2.72),.11,mat('bulb',(1,.85,.5),.5,emit=6),sub=3);limb(None,(.9,1.75,2.78),(.9,1.75,3.5),.015,INK)
    n=8;DO=[box((W-.25,.10,(H-.5)/n-.02),(0,0,0),CREAM if i%2 else YEL,.03) for i in range(n)]
    BK=[]
    for i,(c,w) in enumerate(((INK,.95),(CORAL,.85),(CREAM,.9),(INKL,.8))):o=empty(None,(1.72,.25,0));box((w,.62,.19),(0,0,0),c,.03,o);box((w-.06,.56,.13),(.05,-.02,0),CREAM,.01,o);BK.append(o)
    txt('SOCIOLOGY',.115,(0,-.318,0),CREAM,BK[0],dp=.006)
    def pose(t):
        u=sm(.25,1.3,t);h=(H-.5)/n;M.set(t,am=.012);a.rotation_euler=(0,.25*math.sin(t*7),0);P.location.z=.22+.04*abs(math.sin(t*7));sea(t)
        for i,o in enumerate(DO):
            z=.22+h*(i+.5)+u*(H-.42);zt=.22+H-.45
            o.location=(0,.72,z) if z<zt else (0,.80+min(1.6,z-zt),zt+.1);o.rotation_euler=(0 if z<zt else pi/2,0,0)
        for i,o in enumerate(BK):
            s=cl((t-MK[1]-.10*i+.1)/.28);o.location.z=.32+.20*i+3.8*(1-s*s) if s>0 else -5;o.rotation_euler=(0,0,.10*math.sin(i*2.1+1))
    return pose
def sc_plane():
    world(0);A=empty(None,(0,2.2,3.0));A.scale=(.80,)*3;f=ico((0,0,0),1,CREAM,p=A);f.scale=(.62,2.6,.66);ico((0,-2.05,.08),.50,GL,p=A);ico((0,-.9,.52),.36,INK,p=A).scale=(.30,.7,.30);tube([(-3.1,.1,.30),(-1.5,0,.05),(0,0,-.05),(1.5,0,.05),(3.1,.1,.30)],.16,CORAL,A,rad=(.45,.85,1.15,.85,.45));
    w_=box((6.1,1.3,.16),(0,.3,.02),CORAL,.07,A);PR=[]
    for x in(-2.15,-1.12,1.12,2.15):
        cyl(.27,1.1,(x,-.55,.06),INK,A,(pi/2,0,0),r2=.20,bev=.05);p=empty(A,(x,-1.16,.06));ico((0,-.02,0),.10,YEL,p=p,sub=3);[box((.10,.03,.92),(0,0,0),CREAM,.01,p,rot=(0,q,.0)) for q in(0,pi/3,2*pi/3)];PR.append(p)
    box((2.3,.55,.10),(0,2.5,.35),CORAL,.04,A);[box((.10,.75,.95),(x,2.55,.55),CORAL,.05,A) for x in(-1.1,1.1)]
    [box((.34,1.1,.05),(s*.42,-.2,-.72),INK,.02,A,rot=(0,s*1.1,0)) for s in(-1,1)]
    Pu=Pump((0,1.5,1),.80);rp=cyl(.03,1,(0,1.5,2),INK,bev=0,n=10);slab(2.6,2.0,.4,(0,1.5,0))
    def pose(t):
        y=sm(0,1.25,t);b=.06*math.sin(t*5);A.location=(.15*math.sin(t*2.2),2.0,3.35+b);A.rotation_euler=(-.10,.05*math.sin(t*2.6),0);z=2.15+(0.83-2.15)*(1-(1-y)**2)+.05*math.sin(max(0,t-1.2)*16)*math.exp(-max(0,t-1.2)*6);Pu.r.location=(.05*math.sin(t*4),1.5,z);Pu.w.rotation_euler=(0,t*3,0);Pu.r.rotation_euler=(0,.10*math.sin(t*5)*(1-y),0)
        zt=3.0+b;zb=z+.58;rp.location=(.05*math.sin(t*4),1.5,(zt+zb)/2);rp.scale=(1,1,max(.01,zt-zb))
        for i,p in enumerate(PR):p.rotation_euler=(0,t*12*.37*2*pi/3+i,0)
        sea(t)
    return pose
def sc_clog():
    world(1);C=empty(None,(0,1.1,.9));C.scale=(1.12,)*3;n=44;k=32;v=[];f=[]       # shoe: lofted along x, toe left
    def sec(u):   # u 0 heel .. 1 toe -> half width, bottom z, top z
        w=.72*math.sqrt(max(0,1-max(0,(.16-u)/.17)**2))*(1 if u<.60 else math.sqrt(max(0,1-((u-.60)/.405)**2)))+.01;zb=-.62+.13*sm(.20,.30,u)*(1-sm(.40,.52,u))+.95*sm(.70,1.02,u)**1.6;zt=.74-.14*sm(.05,.32,u)+.34*sm(.34,.50,u)-.62*sm(.52,.84,u)+.42*sm(.86,1.0,u);h=max(.05,zt-zb);m_=(zt+zb)/2;k_=1 if .05<u<.97 else math.sqrt(max(.02,1-((.05-u)/.06)**2)) if u<=.05 else math.sqrt(max(.02,1-((u-.97)/.031)**2));return w,m_-h/2*k_,m_+h/2*k_
    for i in range(n+1):
        u=i/n;w,zb,zt=sec(u)
        for j in range(k):
            a=j/k*2*pi;c,s=math.cos(a),math.sin(a);v.append((1.95-3.9*u,w*abs(c)**.75*(1 if c>0 else -1),(zb+zt)/2+(zt-zb)/2*abs(s)**.75*(1 if s>0 else -1)))
    f=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(n) for j in range(k)]+[tuple(range(k)),tuple(reversed(range(n*k,(n+1)*k)))]
    me=bpy.data.meshes.new('cg');me.from_pydata(v,[],f);o=ob(me,WOOD,C);hol=ico((1.02,0,.80),1,DARK,p=C);hol.scale=(.80,.52,.72);hol.hide_render=True;q=o.modifiers.new('h','BOOLEAN');q.object=hol;q.operation='DIFFERENCE';q.solver='EXACT'
    for x in(-.50,-.68,-.86):tube([(x,-(.74+.06*(x+.55))*abs(math.cos(a))**.75*(1 if math.cos(a)>0 else -1),.02+(.66+.55*(x+.55))*abs(math.sin(a))**.75) for a in [.35+i/16*(pi-.7) for i in range(17)]],.030,CORAL,C)
    R=empty(C,(1.02,0,.2));box((.92,.50,.62),(0,0,0),INK,.07,R,seg=4);cyl(.19,.05,(-.20,-.26,0),YEL,R,(pi/2,0,0),n=32);[box((.26,.02,.03),(-.20,-.29,-.09+.06*i),INK,0,R) for i in range(4)];kn=[wheel((.24,-.27,z),.075,CREAM,R) for z in(-.14,.13)];an=empty(R,(.34,0,.30));cyl(.025,1.25,(0,0,.62),BRASS,an,n=12,bev=0);ico((0,0,1.28),.075,PINK,p=an,sub=3)
    RG=[]
    for i in range(3):
        g=empty(C,(1.36,0,1.9));tube([(math.cos(q),0,math.sin(q)) for q in [j/48*2*pi for j in range(49)]],.045,PINK,g);RG.append(g)
    def pose(t):
        a=MK[0];up=sm(a+1.15,a+1.75,t)*(1-sm(a+3.1,a+3.6,t));R.location.z=-.02+.95*up;an.scale=(1,1,max(.02,sm(a+1.6,a+2.0,t)*(1-sm(a+2.9,a+3.2,t))))
        C.location.z=.50+.06*math.sin(t*2.1);C.rotation_euler=(.05*math.sin(t*1.7),.035*math.sin(t*2.1+1),-.22+.10*math.sin(t*.9));kn[0].rotation_euler=(0,t*4,0);on=sm(a+1.9,a+2.1,t)*(1-sm(a+2.8,a+3.0,t))
        for i,g in enumerate(RG):u=(t*.9+i/3)%1;g.location=(1.36,0,.5+.95*up+1.28);q=(.15+.85*u)*on;g.scale=(max(1e-4,q),max(1e-4,on*(1-u)*1.1),max(1e-4,q))
        sea(t)
    return pose
def sc_laugh():
    world(2);HD=[];skin=(CREAM,CORAL,INKL,YEL,PINKL);r_=random.Random(3)
    for r in range(3):
        y=.2+r*1.15;z=.10+r*1.02;box((5.3,1.15,z+.5),(0,y+.15,(z+.5)/2-.5+.12),CORD if r%2 else CORAL,.07)
        for i in range(3 if r!=1 else 4):
            x=(i-(1 if r!=1 else 1.5))*(1.52 if r!=1 else 1.36);h=empty(None,(x,y,z+.05));body=(INK,INKL,INK)[(i+r)%3];cyl(.46,.55,(0,0,.24),body,h,r2=.24,bev=.07,n=28);H=empty(h,(0,0,.86));s=skin[(i*2+r)%3 if r!=1 else (0,3,0,1)[i]]
            s=CREAM if (i+r)%2==0 else (YEL if r==1 else PINKL) ;ico((0,0,0),.42,s,p=H);ey=[ico((q*.15,-.385,.09),1,INK,p=H,sub=3) for q in(-1,1)];mo=ico((0,-.375,-.14),1,DARK,p=H,sub=3);tg=ico((0,-.40,-.20),1,CORAL,p=H,sub=3)
            k=(i+2*r)%4
            if k in(0,2):box((.86,.86,.06),(0,0,.46),INK,.01,H,rot=(0,0,.5));cyl(.30,.22,(0,0,.35),INK,H,n=28);tube([(0,0,.5),(.34,-.24,.5),(.36,-.28,.20)],.02,YEL,H)
            if k in(1,2):[tube([(q*.16+.125*math.cos(a),-.43,.09+.125*math.sin(a)) for a in [j/20*2*pi for j in range(21)]],.018,BRASS,H) for q in(-1,1)];tube([(-.04,-.44,.09),(.04,-.44,.09)],.016,BRASS,H)
            if k==3:tube([(-.20,-.40,-.07),(-.07,-.44,-.03),(0,-.44,-.05),(.07,-.44,-.03),(.20,-.40,-.07)],.045,INK,H)
            if k==1:[ico((.36*math.cos(a),.05,.20+.20*math.sin(a)),.15,CORD,.2,2,a,p=H,sub=3) for a in(.1,.7,1.3,1.9,2.5,3.0)]
            HD.append((H,ey,mo,tg,r_.uniform(0,6),x))
    def pose(t):
        a=3.0 if not MK else 2.0;st=sm(MK[0]-.12,MK[0]+.08,t);la=sm(1.3,1.7,t)*(1-st)
        for H,ey,mo,tg,f,x in HD:
            b=abs(math.sin(t*9+f));H.location.z=.86+.10*la*b+.05*st*math.exp(-max(0,t-MK[0])*5);H.rotation_euler=(-.20*la*b,.12*la*math.sin(t*9+f),0);q=la
            mo.scale=(.05+.13*q+.035*st,.04,.018+q*(.07+.07*b)+.075*st);mo.location.z=-.14-.02*q;tg.scale=(.085*q+1e-4,.025,.035*q+1e-4)
            for e_ in ey:e_.scale=(.045+.012*st,.03,(.06*(1-.78*q)+.025*st))
        sea(t)
    CAMS[0]=((.2,-10.6,2.9),(0,1,2.05),45);return pose
CAMS=[None]
def sc_many():
    world(0);M=Machine((0,0,0),1);M.set(0,am=.012);root=M.r;root.scale=(.48,)*3
    def dup(o,p):
        c=o.copy();col.objects.link(c);c.parent=p
        for ch in o.children:dup(ch,c)
        return c
    bpy.context.view_layer.update();MS=[root]+[dup(root,None) for _ in range(13)];PO=[]
    for r,(n,y,z) in enumerate(((3,-.7,.0),(4,1.6,.75),(4,4.1,1.6),(3,6.9,2.55))):
        slab(7.6 if r else 5.6,1.5,.3+z,(0,y+.15,0),CORAL if r%2==0 else CORD)
        for i in range(n):PO.append(((i-(n-1)/2)*(1.52+.12*r),y,z+.16))
    fl=empty(MS[1]);cyl(.03,1.5,(0,.3,4.55),BRASS,fl,bev=0,n=10) if 0 else None;FG=empty(None,(PO[1][0],PO[1][1]+.1,2.0));cyl(.02,1.0,(0,0,.45),BRASS,FG,n=10,bev=0);box((1.25,.04,.36),(0,-.03,.86),YEL,.02,FG);txt('HARVARD',.19,(0,-.06,.855),INK,FG,dp=.008)
    def pose(t):
        M.set(t,am=.012);sea(t)
        for i,(o,p) in enumerate(zip(MS,PO)):k=cl((t-.05-.085*i)/.22);q=(1+2.2*(k-1)**3+1.2*(k-1)**2) if k>0 else 1e-3;o.location=p;o.scale=(.48*max(q,1e-3),)*3
        k=cl((t-MK[0])/.3);q=(1+2.2*(k-1)**3+1.2*(k-1)**2) if k>0 else 1e-3;FG.scale=(max(1e-3,q),)*3
    return pose
def sc_game():
    world(1);slab(6.2,2.6,.36,(0,1.3,0));_,LV=tank(1.35,1.1,2.9,(0,1.3,.26),None);GO=empty(None,(0,.70,1.70));box((1.62,.07,.09),(0,0,0),YEL,.02,GO);box((.80,.08,.30),(0,-.03,.26),YEL,.05,GO);txt('GOAL',.20,(0,-.08,.255),INK,GO,dp=.008);WS=[];PS=[];AR=[];SG=[]
    for s,nm,c in((-1,'TAXES',CORAL),(1,'BANK',CORAL)):
        doorway(s*1.92,1.5,1.25,2.45,.22,CORAL,0,None,.0);box((1.2,.08,2.3),(s*1.92,1.85,1.35),INKL,0)
        g=empty(None,(s*1.92,1.15,2.90));box((1.50,.07,.42),(0,0,0),YEL,.05,g);txt(nm,.27,(0,-.05,-.005),INK,g,dp=.01);SG.append(g)
        p=person(s*2.12,1.15,.26,1.55,(INK if s<0 else CREAM),None,CREAM if s<0 else YEL);PS.append(p);w=wheel((s*1.36,.85,1.15),.26,CORAL if 0 else PINKL,None,INK);cyl(.05,.9,(s*1.36,.92,.70),BRASS,bev=0,n=12);WS.append(w);ar=empty(p,(-s*.07,-.08,.58));limb(ar,(0,0,0),(-s*.36,-.10,.0),.034,INK if s<0 else CREAM);AR.append(ar)
        q=Pipe(rounded([(s*1.36,1.3,.36),(s*1.36,1.3,.62),(s*.6,1.3,.62)],.1),.08,None,None,5);WS.append(q)
    OV=[Stream(.13,None) for _ in range(4)];SP=[ico((0,0,0),.07,PINK,sub=3) for _ in range(16)];ta,tb,tg,td=[None]*4
    PU=ico((0,0,0),1,PINK);
    def pose(t):
        a,b,g,d=MK;k0,k1=sm(a-.1,a+.15,t),sm(b-.1,b+.15,t);pl=sm(b+.3,b+.9,t)
        am=.10+.62*sm(b+.3,d+.9,t);lev=1.05+.35*sm(a,b,t)-.25*sm(b,g,t)+am*math.sin((t-b)*2*pi/1.55)*pl*(1-sm(d+.7,d+1.3,t));ov=sm(d+.75,d+1.35,t);lev=lev*(1-ov)+2.88*ov;LV.set(min(2.88,lev),t,.03+.05*am,tilt=.18*am*math.cos((t-b)*4.05)*(1-ov))
        for i,(s,ta) in enumerate(((-1,a),(1,b))):
            r=sm(ta,ta+.2,t)*t*(1);q=sm(ta-.05,ta+.2,t);sp=2+4*am;WS[2*i].rotation_euler=(0,s*(2.4*math.sin(t*sp*(.9+.13*i)+i*2))*q,0);AR[i].rotation_euler=(.0,s*.30*math.sin(t*sp*(.9+.13*i)+i*2)*q,0);WS[2*i+1].set(t,.4,q);SG[i].scale=(max(1e-3,min(1,cl((t-ta+.1)/.2)*(1.0))),)*3
            jump=sm(d+.8,d+1.0,t);PS[i].location.z=.26+.10*abs(math.sin(t*5+i))*q*(1-jump)+.22*jump*abs(math.sin(t*9+i))
        GO.scale=(max(1e-3,sm(g-.1,g+.12,t)),)*3;zt=3.16
        for o,x,y in zip(OV,(-.74,.74,-.35,.40),(1.1,1.1,.66,.66)):o.set(x,y,zt,zt-(zt-.28)*sm(d+1.1,d+1.6,t),t*1.5,ov)
        PU.location=(0,.78,.25);q=sm(d+1.5,d+2.5,t);PU.scale=(1.45*q+1e-4,.66*q+1e-4,.05*q+1e-4)
        for i,o in enumerate(SP):u=(t*1.3+i*.29)%1;x=math.sin(i*2.4);o.location=(x*(.3+1.5*u),.9-.6*abs(math.cos(i)),3.2+1.0*u-3.1*u*u);o.scale=(.075*ov*(u<.95)+1e-4,)*3
        sea(t)
    return pose
def sc_cam():
    world(2);slab(5.4,2.6,.36,(0,1.3,0));M=Machine((.55,1.6,.20),.90,wm=CLEAR,bub=FOAM);Pu=Pump((-1.30,.55,.73),.92);H=Pipe(rounded([(-1.30,.55,1.42),(-1.30,.55,2.35),(-1.30,1.3,2.35),(-.95,1.3,2.35),(-.95,1.3,4.15),(.10,1.55,4.15),(.10,1.55,3.45)],.18),.10,None,CLEAR,13,FOAM)
    G=[]
    SPK=[]
    def pose(t):
        on=sm(.5,1.0,t);b=MK[0];M.set(t,a=.05+.38*sm(.8,1.9,t),tr=.02+.13*sm(1.1,1.8,t),l=.02+.34*sm(1.4,2.8,t),r=.02+.30*sm(1.5,3.0,t),b=.02+.30*sm(1.5,3.0,t),on=(sm(1.0,1.3,t),sm(1.3,1.6,t),sm(1.3,1.6,t),sm(1.3,1.6,t)),pv=0);H.set(t,.25,on)
        k=1+.05*math.sin(t*4*pi)*on+.16*math.exp(-((t-MK[1]-.1)/.22)**2);Pu.r.scale=(.92*k,.92*k,.92*(2-k) if k<1.06 else .92*k);Pu.w.rotation_euler=(0,-t*2*pi*on,0);sea(t)
    return pose
def sc_end():
    world(0);PI=[];CK=[]
    for i,(x,y,h,r) in enumerate(((-1.75,1.6,2.5,.30),(0,1.0,1.7,.36),(1.75,1.7,3.0,.30))):
        tube(rounded([(x,y+.9,-.3),(x,y+.9,h),(x,y-.2,h)],.45,10),r,CORAL);cyl(r*1.35,.22,(x,y-.25,h),YEL,None,(pi/2,0,0),bev=.04);cyl(r*.92,.05,(x,y-.35,h),DARK,None,(pi/2,0,0),bev=0);cyl(r*1.35,.2,(x,y+.9,.6),YEL,bev=.04)
        for j in range(2):
            e=empty(None);cyl(.5,.16,(0,0,0),CREAM,e,(pi/2,0,0),bev=.04,n=48);cyl(.56,.12,(0,.04,0),INK,e,(pi/2,0,0),bev=.03,n=48);[box((.05,.03,.12),(.38*math.sin(q),-.09,.38*math.cos(q)),INK,0,e,rot=(0,q,0)) for q in [k*pi/2 for k in range(4)]];mh=empty(e,(0,-.10,0));box((.055,.03,.36),(0,0,.14),CORAL,0,mh);hh=empty(e,(0,-.10,0));box((.07,.03,.24),(0,0,.09),INK,0,hh);CK.append((e,mh,hh,x,y,h,i*.33+j*1.0))
    def pose(t):
        sea(t)
        for e,mh,hh,x,y,h,d in CK:
            u=((t+.9-d)/2.0)%1;q=sm(0,.18,u)*(1-sm(.9,1,u));e.location=(x+.35*math.sin(d*7+u*5)*u,y-.5-1.1*u,h+1.35*u*u+.15*math.sin(u*6));e.scale=(max(1e-3,q*.95),)*3;e.rotation_euler=(0,.25*math.sin(u*7+d),0);mh.rotation_euler=(0,(t+d)*6,0);hh.rotation_euler=(0,(t+d)*.5+2,0)
    return pose
pose=globals()['sc_'+('hook' if SCN=='cover' else SCN)]()
if CAMS[0]:CAM=CAMS[0]
# ---------- light, camera, render ----------
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links;bg=next(x for x in N if x.type=='BACKGROUND')
tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');r=N.new('ShaderNodeValToRGB');L.new(tc.outputs['Generated'],sp.inputs[0]);L.new(sp.outputs['Z'],r.inputs[0]);L.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.30;b2=N.new('ShaderNodeBackground');b2.inputs[0].default_value=(.80,.88,1,1);b2.inputs[1].default_value=.62;lp=N.new('ShaderNodeLightPath');mx=N.new('ShaderNodeMixShader');L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);L.new(b2.outputs[0],mx.inputs[1]);L.new(bg.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],next(x for x in N if x.type=='OUTPUT_WORLD').inputs[0])
e=r.color_ramp.elements;e[0].color=(*SKY[0],1);e[1].color=(*SKY[1],1);e[1].position=.36
sun=bpy.data.lights.new('s','SUN');sun.energy=SUN[0];sun.angle=.03;sun.color=SUN[1];so=bpy.data.objects.new('s',sun);col.objects.link(so);so.rotation_euler=(math.radians(SUN[2]),0,math.radians(SUN[3]))
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);col.objects.link(co);cam.lens=CAM[2];cam.sensor_fit='VERTICAL';cam.sensor_height=36;co.location=CAM[0];co.rotation_euler=(Vector(CAM[1])-co.location).to_track_quat('-Z','Y').to_euler();S.camera=co
S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.04;S.cycles.max_bounces=5;S.render.use_persistent_data=True
S.render.threads_mode='FIXED';S.render.threads=int(os.environ.get('TH','2'))
S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=pct;S.view_settings.view_transform='Khronos PBR Neutral';S.view_settings.exposure=-.42;S.render.image_settings.file_format='PNG'
FPS=12
if X5.isdigit():
    n=int(X5);os.makedirs(outp,exist_ok=True)
    for i in (ONLY or range(int(os.environ.get('F0','0')),int(os.environ.get('F1',n)),int(os.environ.get('INC','1')))):
        fn=f'{outp}/{i:03d}.png'
        if os.path.exists(fn) and not ONLY:continue
        pose(i/FPS);S.render.filepath=os.path.abspath(outp)+f'/_t{os.getpid()}.png';bpy.ops.render.render(write_still=True);os.rename(S.render.filepath,fn)
else:
    if pose:pose(float(os.environ.get('T','0')))
    S.render.filepath=outp;bpy.ops.render.render(write_still=True)
    if X5=='depth':
        m=bpy.data.materials.new('dep');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();e=N.new('ShaderNodeEmission');cd=N.new('ShaderNodeCameraData');dv=N.new('ShaderNodeMath');dv.operation='DIVIDE';dv.inputs[0].default_value=2.5;o=N.new('ShaderNodeOutputMaterial');L.new(cd.outputs['View Z Depth'],dv.inputs[1]);L.new(dv.outputs[0],e.inputs[0]);L.new(e.outputs[0],o.inputs[0])
        S.view_layers[0].material_override=m;bg.inputs[1].default_value=0;b2.inputs[1].default_value=0;S.cycles.samples=4;S.cycles.use_denoising=False;S.cycles.max_bounces=0;S.view_settings.view_transform='Raw';S.view_settings.look='None';S.view_settings.exposure=0;S.render.resolution_percentage=pct//2;S.render.image_settings.color_mode='BW';S.render.image_settings.color_depth='16';S.render.filepath=outp.replace('.png','_d.png');bpy.ops.render.render(write_still=True)
