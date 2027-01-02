"""ep06 world: pink desert with periwinkle cacti that carry clocks; the one strange thing is the lime puff of air that runs through their roots.
film.py PCT SPP OUT SCENE [N FRAMES]   12 frames per second, pose(t) in seconds, moments read from cues.json. ONLY=3,20 renders single frames"""
import numpy as np
import os,bpy,math,random,sys,json
from mathutils import Vector,noise
pct=int(sys.argv[1]);spp=int(sys.argv[2]);outp=sys.argv[3];SCN=sys.argv[4];X5=sys.argv[5] if len(sys.argv)>5 else ''
ONLY=[int(q) for q in os.environ.get('ONLY','').split(',') if q]
random.seed(6);HERE=os.path.dirname(os.path.abspath(__file__))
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
def bk(v):v=cl(v);return 1e-3 if v<=0 else max(1e-3,1+2.2*(v-1)**3+1.2*(v-1)**2)
PE=(.105,.15,.78);LIME=(.66,1.0,.02)
CREAM=mat('cream',(.97,.90,.78),.42,coat=.25);INK=mat('ink',(.035,.018,.26),.38,coat=.4);PERI=mat('peri',PE,.5,(.17,.24,.90),2.2,.08,16,coat=.2);PERIL=mat('peril',(.34,.42,.96),.45,coat=.3)
PK=mat('pk',(.93,.19,.33),.5,(.97,.27,.40),1.6,.08,18,coat=.25);PKL=mat('pkl',(1,.52,.56),.5,coat=.2);MAG=mat('mag',(.52,.035,.20),.55,(.66,.07,.27),1.2,.3,6);CORAL=mat('coral',(1,.24,.10),.4,coat=.5)
LI=mat('li',LIME,.35,coat=.6,emit=.35);GOLD=mat('gold',(.95,.60,.18),.28,metal=1);DARK=mat('dark',(.02,.008,.10),.6);FOAM=mat('foam',(1,.97,.90),.5,emit=.12);BEER=mat('beer',(1,.50,.04),.15,coat=1,emit=.35);WHITE=mat('wh',(1,.98,.95),.5)
def sandmat():
    m=mat('sand',(.90,.235,.33),.9,(.98,.36,.42),.35);N=m.node_tree.nodes;L=m.node_tree.links;b=bs(m);g=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(0,0,.35);L.new(g.outputs['Object'],mp.inputs[0]);w=N.new('ShaderNodeTexWave');w.inputs['Scale'].default_value=1.15;w.inputs['Distortion'].default_value=5;w.inputs['Detail'].default_value=2;w.inputs['Detail Scale'].default_value=.7;L.new(mp.outputs[0],w.inputs['Vector']);p=N.new('ShaderNodeBump');p.inputs['Strength'].default_value=.45;p.inputs['Distance'].default_value=.10;L.new(w.outputs[1],p.inputs['Height'])
    t=N.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=60;L.new(g.outputs['Object'],t.inputs['Vector']);q=N.new('ShaderNodeBump');q.inputs['Strength'].default_value=.18;q.inputs['Distance'].default_value=.03;L.new(t.outputs[0],q.inputs['Height']);L.new(p.outputs[0],q.inputs['Normal']);L.new(q.outputs[0],b.inputs['Normal']);return m
SAND=sandmat()
def pufmat():    # colour comes from the mesh: periwinkle pipe that glows lime where the puff is
    m=bpy.data.materials.new('pf');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=bs(m);a=N.new('ShaderNodeAttribute');a.attribute_name='ac';x=N.new('ShaderNodeMixRGB');x.inputs[1].default_value=(*PE,1);x.inputs[2].default_value=(*LIME,1);L.new(a.outputs['Fac'],x.inputs[0]);L.new(x.outputs[0],b.inputs['Base Color']);L.new(x.outputs[0],b.inputs['Emission Color']);q=N.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=.55;L.new(a.outputs['Fac'],q.inputs[0]);L.new(q.outputs[0],b.inputs['Emission Strength']);b.inputs['Roughness'].default_value=.35;b.inputs['Coat Weight'].default_value=.5;return m
PUF=pufmat()
def glassmat():
    m=bpy.data.materials.new('gl');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();o=N.new('ShaderNodeOutputMaterial');x=N.new('ShaderNodeMixShader');t=N.new('ShaderNodeBsdfTransparent');g=N.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.04;t.inputs[0].default_value=(.90,.94,1,1);f=N.new('ShaderNodeLayerWeight');f.inputs[0].default_value=.20
    q=N.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=.38;L.new(f.outputs['Fresnel'],q.inputs[0]);L.new(q.outputs[0],x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(g.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0]);return m
GL=glassmat()
def seamat():
    m=bpy.data.materials.new('sea');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=bs(m);b.inputs['Base Color'].default_value=(.02,.035,.36,1);b.inputs['Roughness'].default_value=.10;b.inputs['Specular IOR Level'].default_value=.5
    g=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(.55,1.5,1);L.new(g.outputs['Object'],mp.inputs[0]);t=N.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=1.5;t.inputs['Detail'].default_value=2.5;L.new(mp.outputs[0],t.inputs['Vector']);p=N.new('ShaderNodeBump');p.inputs['Strength'].default_value=.35;p.inputs['Distance'].default_value=.25;L.new(t.outputs[0],p.inputs['Height']);L.new(p.outputs[0],b.inputs['Normal']);return m,mp
def rounded(pts,r=.16,n=6):
    V=[Vector(q) for q in pts];R=[V[0]]
    for a,b,c in zip(V,V[1:],V[2:]):
        k=min(r,(a-b).length*.48,(c-b).length*.48);p=b+(a-b).normalized()*k;q=b+(c-b).normalized()*k
        for i in range(n+1):u=i/n;R.append(p*(1-u)**2+b*2*u*(1-u)+q*u*u)
    return R+[V[-1]]
def resample(P,d):
    P=[Vector(p) for p in P];L_=[0]
    for a,b in zip(P,P[1:]):L_.append(L_[-1]+(b-a).length)
    n=max(4,int(L_[-1]/d));R=[];j=0
    for i in range(n+1):
        s=L_[-1]*i/n
        while j<len(P)-2 and L_[j+1]<s:j+=1
        R.append(P[j].lerp(P[j+1],(s-L_[j])/max(1e-9,L_[j+1]-L_[j])))
    return R,L_[-1]
class Sweep:
    """ribbed or smooth body along a path; can bulge (puffs) and change colour there"""
    def __init__(s,path,r,m,p=None,ribs=0,amp=.13,d=.07,na=None,dome=0,spikes=0,cap=1):
        P,s.len=resample(path,d);na=na or (ribs*6 if ribs else 20);s.na=na;s.n=len(P);T=[(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized() for i in range(len(P))]
        nrm=Vector((0,1,0)) if abs(T[0].y)<.9 else Vector((0,0,1));s.C=np.array(P);s.R=np.zeros((s.n,na,3));s.arc=np.linspace(0,s.len,s.n);s.r=r
        rr=np.ones(s.n)
        if dome:
            e=s.len-s.arc;k=e<r*dome;rr[k]=np.sqrt(np.maximum(1e-4,1-((r*dome-e[k])/(r*dome))**2))
        for i,t in enumerate(T):
            nrm=(nrm-t*nrm.dot(t)).normalized();bi=t.cross(nrm)
            for k in range(na):
                a=k/na*2*pi;q=r*rr[i]*(1+(amp*math.cos(ribs*a) if ribs else 0));s.R[i,k]=(nrm*math.cos(a)+bi*math.sin(a))*q
        f=[(j*na+k,j*na+(k+1)%na,(j+1)*na+(k+1)%na,(j+1)*na+k) for j in range(s.n-1) for k in range(na)]+([tuple(range(na))[::-1],tuple(range((s.n-1)*na,s.n*na))] if cap else [])
        me=bpy.data.meshes.new('sw');me.from_pydata((s.C[:,None]+s.R).reshape(-1,3).tolist(),[],f);s.at=me.attributes.new('ac','FLOAT','POINT');s.o=ob(me,m,p)
        if spikes:
            v=[];g=[];h=.05*spikes
            for i in range(2,s.n-1,4):
                for k in range(ribs):
                    d_=Vector(s.R[i,k*(na//ribs)]);b0=Vector(s.C[i])+d_;d_.normalize();t=T[i];bi=d_.cross(t)
                    for q in(-1,0,1):
                        e=(d_+bi*q*.9+t*.25*(1-abs(q))).normalized()*h*2;w=.006*spikes+.004;z=len(v);v+=[b0+t*w,b0+bi*w-t*w*.5,b0-bi*w-t*w*.5,b0+e];g+=[(z,z+1,z+3),(z+1,z+2,z+3),(z+2,z,z+3)]
            me=bpy.data.meshes.new('sp');me.from_pydata(v,[],g);ob(me,CREAM,p,False)
    def puff(s,L_,B=.9,w=.34):   # L_ = list of (position along the path, strength)
        g=np.zeros(s.n)
        for x,k in L_:g=np.maximum(g,k*np.exp(-((s.arc-x)/w)**2))
        me=s.o.data;me.vertices.foreach_set('co',(s.C[:,None]+s.R*(1+B*g)[:,None,None]).reshape(-1).astype(np.float32));s.at.data.foreach_set('value',np.repeat(np.clip(g*1.5,0,1),s.na).astype(np.float32));me.update()
def clock(r,loc,p=None,m=None,nose=1,n=48,rim=1):   # returns [minute hand, hour hand, root]
    e=empty(p,loc);cyl(r,.16*r+.03,(0,0,0),CREAM,e,(pi/2,0,0),bev=.02,n=n)
    if rim:cyl(r*1.16,.26*r+.03,(0,.09*r,0),m or PERI,e,(pi/2,0,0),bev=.05*r,n=n)
    y=-.08*r-.02
    for i in range(12):q=i*pi/6;k=i%3==0;box((r*(.085 if k else .045),.02,r*(.20 if k else .11)),(r*.80*math.sin(q),y,r*.80*math.cos(q)),INK,0,e,rot=(0,q,0))
    hh=empty(e,(0,y-.02,0));box((r*.13,.025,r*.56),(0,0,r*.22),INK,.01,hh);mh=empty(e,(0,y-.05,0));box((r*.095,.025,r*.84),(0,0,r*.33),LI,.01,mh);cyl(r*.10,.05,(0,y-.06,0),INK,e,(pi/2,0,0),bev=.01,n=20);return [mh,hh,e]
def setc(c,mi):c[0].rotation_euler=(0,mi/60*2*pi,0);c[1].rotation_euler=(0,mi/720*2*pi,0)
def tk(x,w=.22):   # whole steps with a small overshoot
    i=math.floor(x);return i-1+bk((x-i)/w) if x>=0 else -1
T0=10*60+52        # the clocks stop just before eleven
def sag(x,y,h,r,arms=(),p=None,sp=1,m=None,ribs=10):
    """saguaro; arms = (side, height, reach, length)"""
    e=empty(p,(x,y,0));Sweep([(0,0,-.3),(0,0,h)],r,m or PERI,e,ribs,dome=1.0,spikes=sp)
    for s,z,q,l in arms:Sweep(rounded([(s*r*.5,0,z),(s*(r+q),0,z),(s*(r+q),0,z+l)],q*.9,8),r*.66,m or PERI,e,8,dome=1.0,spikes=sp)
    return e
def pear(x,y,sc,k=0,p=None,fl=1):   # prickly pear made of pads
    e=empty(p,(x,y,0));e.scale=(sc,)*3;e.rotation_euler=(0,0,(k*1.3)%.8-.4)
    for a,b,c,q,t in((0,0,.55,.62,0),(-.42,.02,1.35,.46,-.5),(.45,-.02,1.28,.50,.55),(.08,.05,1.72,.36,.05),(-.80,.0,1.95,.32,-.6)):
        o=ico((a,b,c),q,PERI if (k+int(a*10))%2 else PERIL,0,p=e,sub=3);o.scale=(q*.82,q*.26,q*1.05);o.rotation_euler=(0,t,0)
        for i in range(7):w=i*2.4;ico((a+q*.5*math.cos(w)*(i/7)**.5,b-q*.25,c+q*.7*math.sin(w)*(i/7)**.5),.022,CREAM,p=e,sub=1)
    if fl:[ico((a,b,c),.10,CORAL,.3,3,i,.9,p=e,sub=3) for i,(a,b,c) in enumerate(((-.95,0,2.24),(.66,0,1.74),(.10,.04,2.10)))]
    return e
def barrel(x,y,r,p=None):
    e=empty(p,(x,y,0));Sweep([(0,0,-.15*r),(0,0,r*1.45)],r,PERIL,e,14,.10,dome=.95,spikes=.9,d=r*.09);ico((0,0,r*1.5),r*.26,CORAL,.35,3,x,.7,p=e,sub=3);return e
def land(x,y,k=0,flat=3.6,fy=6.5,dz=1.0):
    d=max(0,abs(x)-flat)/3.5;e=max(0,y-fy)/7;q=sm(0,1,max(d,e) if y>-3 else d*.5);return q*dz*(.75+1.5*fb(x*.13+k*3,y*.11,3,k))-.02+.03*fb(x*.7,y*.7,2)
def world(k=0,cact=1,flat=3.6,fy=6.5,dz=1.0,mesa=1,hole=None):
    f=lambda x,y:land(x,y,k,flat,fy,dz)+(hole(x,y) if hole else 0)
    grid(-15,15,-10,24,170,190,f,SAND);grid(-90,90,23.8,150,90,60,lambda x,y:f(x,y)+.8*sm(24,60,y)*(1+fb(x*.05,y*.05,2,k)),SAND)
    R=random.Random(60+k)
    if mesa:
        for i,(x,y,w,h) in enumerate(((-13,42,7,7.5),(11,50,8,9.5),(-27,60,11,10.5),(27,46,7,6.5),(0,75,9,5.5))):
            n=40;v=[];q=18
            for j in range(q+1):
                z=j/q;rr=w*(.62+.38*(1-z)**2.2+.05*math.sin(z*16))*(1 if j<q else .6)
                for a in range(n):t=a/n*2*pi;s=rr*(1+.22*noise.noise(Vector((math.cos(t)*1.6+i*5,math.sin(t)*1.6,z*.9)))+.06*noise.noise(Vector((math.cos(t)*6,math.sin(t)*6+i,z*.5))));v.append((x+R.uniform(-.1,.1)+s*math.cos(t),y+s*.6*math.sin(t),h*z-.3))
            me=bpy.data.meshes.new('ms');me.from_pydata(v,[],[(j*n+a,j*n+(a+1)%n,(j+1)*n+(a+1)%n,(j+1)*n+a) for j in range(q) for a in range(n)]+[tuple(range(q*n,(q+1)*n))]);ob(me,MAG if i%2 else PK)
    if cact:
        for i,(x,y,h) in enumerate(((-5.2,7.5,3.4),(5.4,9,4.3),(-8.5,14,5.2),(8.8,15,4.6),(-3.4,19,3.8),(3.8,22,4.6),(12,22,5),(-13,21,5))):
            x+=R.uniform(-.5,.5);e=sag(x,y,h,.33+.02*h,((1,h*.38,.34,h*.30),(-1,h*.50,.30,h*.24)) if i%3 else ((-1,h*.42,.34,h*.28),),sp=1.3 if y<12 else 0);e.location.z=f(x,y)
        for i,(x,y,s) in enumerate(((3.9,3.6,.62),(-4.1,4.2,.72),(6.4,5.4,.8),(-7.2,9,.9))):pear(x+R.uniform(-.3,.3),y,s,i+k).location.z=f(x,y)-.05
        for i in range(12):s=-1 if i%2 else 1;x=s*R.uniform(3.2,8);y=R.uniform(-1,11);r=R.uniform(.12,.38);ico((x,y,f(x,y)+r*.2),r,MAG if i%3 else PKL,.35,1.5,i,.7,sub=3)
    return f
class CC:
    """clock cactus: a saguaro with a clock for a head; the trunk swells when the puff arrives"""
    def __init__(s,x,y,h,r,z=0,arms=1,cr=None,sp=1,p=None,d=.07):
        s.e=empty(p,(x,y,z));s.h=h;s.T=Sweep([(0,0,-.3),(0,0,h)],r,PUF,s.e,10,.13,spikes=0,d=d);cr=cr or r*2.1;s.c=clock(cr,(0,-r*.35,h+cr*.86),s.e);s.hd=s.c[2]
        if sp:
            for q in((1,h*.34,.30,h*.30),(-1,h*.50,.26,h*.24))[:arms+1 if arms else 0]:Sweep(rounded([(q[0]*r*.5,0,q[1]),(q[0]*(r+q[2]),0,q[1]),(q[0]*(r+q[2]),0,q[1]+q[3])],q[2]*.9,8),r*.62,PERI,s.e,8,dome=1,spikes=sp)
        f=ico((cr*.72,0,cr*.95),cr*.22,CORAL,.35,3,x,.8,p=s.hd,sub=3)
    def set(s,ph,mi,on=1):   # ph: seconds since the last puff came in at the ground
        s.T.puff([(.1+s.h*1.1*cl(ph/.45),on*(1-sm(.42,.62,ph)))] if 0<=ph<.62 else [],.62,.30);setc(s.c,mi);q=1+.10*on*math.exp(-((ph-.50)/.10)**2);s.hd.scale=(q,)*3
CAM=((.3,-11.6,2.3),(0,1,2.15),45);SKY=((1,.80,.70),(.13,.26,.86));SUN=(5.2,(1,.90,.78),48,-42);pose=None
CAMS=[None]

def sc_hook(cover=0):
    world(0,cact=0,fy=16);H=[];R=random.Random(4)
    for i,(x,y,h,r) in enumerate(((0,.6,2.35,.36),(-2.15,2.3,2.2,.28),(2.2,2.6,2.7,.28),(-1.55,5.2,3.9,.30),(1.45,5.6,3.5,.30),(-4.2,6.4,3.0,.30),(4.5,7.0,3.6,.30),(-.1,8.8,4.7,.30),(-3.2,10.5,4.6,.3),(3.4,11,4.9,.3),(-6.6,11,3.9,.3),(7,12,4.3,.3))):H.append(CC(x,y,h,r,land(x,y,0,3.6,16),cr=.80 if i==0 else .62+.02*y,sp=1.2 if i<3 else 0,arms=1 if i<3 else 0,d=.07 if i<3 else .14))
    pear(-3.0,-.6,.55,1);barrel(1.75,-.9,.34);ST=(CUE['hook']['m'][0] if 'm' in CUE['hook'] else 4)-.60
    def pose(t):
        for i,c in enumerate(H):
            P=.62;u=t+.30;k=math.floor(u/P);ph=u-k*P;st=math.floor((ST+.3)/P)
            if k<st:c.set(ph,T0-st+k+(bk((ph-.45)/.14) if ph>.45 else 0));c.e.scale=(1,1,1);c.hd.rotation_euler=(0,0,0);c.e.rotation_euler=(0,0,0)
            else:
                v=u-st*P;c.set(9,T0+.0+.5*math.exp(-v*6)*math.sin(v*34));d=sm(.05+.02*i,.45+.02*i,v);wob=math.exp(-v*4)*math.sin(v*18)*.06;c.e.scale=(1+.05*d,1+.05*d,1-.15*d+wob);c.hd.rotation_euler=(.20*d,(.20 if i%2 else -.20)*d,0)
    CAMS[0]=((.25,-10.6,2.2),(0,1,2.45),45);return pose
def sc_pipe():
    world(1,hole=lambda x,y:.0);C=CC(0,.6,1.9,.34,cr=.95,sp=1.2);HO=[None];pear(2.3,1.6,.72,2);barrel(-2.0,.1,.42)
    N=90;pa=[(0,.6,-3.2),(0,.6,3)];S1=Sweep(pa,.17,PUF,None,0,d=.07)      # the root is a hose
    heap=[ico((.62*math.cos(a)*(1+.2*math.sin(a*3)),.6+.5*math.sin(a),.02),.26,SAND,.3,2,i,.7,sub=3) for i,a in enumerate([j*.63 for j in range(10)])]
    cl_=[cyl(.24,.12,(0,.6,z),CREAM,bev=.02) for z in(0,1)]
    def pose(t):
        m=MK[0];u=sm(.55,1.15,t);v=sm(m-.35,m+.45,t);z=.28*u+1.75*v+.05*math.sin(t*5)*v-.12*sm(.35,.55,t)*(1-u);C.e.location.z=z;C.e.rotation_euler=(0,.10*math.sin(t*6)*(1-v)*sm(.3,.6,t)+.05*math.sin(t*3)*v,0)
        ph=(t-m-.45)/1.05;k=math.floor(ph) if ph>=0 else -1;f=ph-k if ph>=0 else 9
        C.T.puff([],.6);setc(C.c,T0+(tk(ph-.45,.16)+1 if ph>.45 else 0))
        S1.o.location=(.05*math.sin(t*3)*v,0,z-3.05);S1.puff([(s,1) for s in [3.2+(3.4)*((ph-j*.5)%1) for j in range(1)]] if ph>=0 else [],.85,.30)
        if ph>=0:C.T.puff([(-3.4+3.2+4.3*(ph%1)*1.0-1.9+.2,1)],.45,.3)
        for i,o in enumerate(cl_):o.location=(.05*math.sin(t*3)*v,.6,z-.32-.95*i);o.hide_render=z-.32-.95*i<-.1
        for i,o in enumerate(heap):q=.45+.75*u;o.scale=(.26*q,)*3
    CAMS[0]=((.3,-11.2,2.7),(0,1,2.95),45);return pose
def station(x,y,z,sc,p=None):
    """central station: dome, chimney and a big piston"""
    e=empty(p,(x,y,z));e.scale=(sc,)*3;box((2.5,1.7,1.25),(0,0,.62),PK,.07,e,seg=4);box((2.75,1.95,.16),(0,0,1.28),CREAM,.05,e);[box((.15,.16,1.15),(a,-.90,.60),CREAM,.04,e) for a in(-1.15,-.42,.42,1.15)]
    o=ico((.35,0,1.34),.80,PERIL,p=e,sub=4);o.scale=(.80,.72,.72);ico((.35,0,2.12),.10,GOLD,p=e,sub=3);poly([(-.28,0),(.28,0),(.28,.62)]+[(.28*math.cos(a),.62+.28*math.sin(a)) for a in [i/12*pi for i in range(13)]]+[(-.28,.62)],.06,INK,(0,-.88,.02),e)
    for a in(-.80,.80):box((.34,.05,.5),(a,-.87,.66),INK,.02,e)
    cyl(.20,2.5,(-.85,.25,1.9),CREAM,e,r2=.15,bev=.03);cyl(.22,.14,(-.85,.25,3.15),CORAL,e,bev=.03);return e
def sc_puff():
    # the desert is cut open: front wall of earth with the pipe in it
    z0=1.55;f=world(2,fy=7,hole=lambda x,y:z0-sm(-.35,-.5,y)*8 if y<.1 else z0)
    v=[];n=90;q=24
    for j in range(q+1):
        for i in range(n+1):x=-9+18*i/n;z=z0-.02-4.6*j/q;v.append((x,-.50+.10*fb(x*.8,z*1.6,3,3)-(.05 if int((z*2.2+.25*math.sin(x*.7)))%2 else 0),z))
    me=bpy.data.meshes.new('cut');me.from_pydata(v,[],[(j*(n+1)+i,(j+1)*(n+1)+i,(j+1)*(n+1)+i+1,j*(n+1)+i+1) for j in range(q) for i in range(n)]);ob(me,MAG)
    R=random.Random(2);[ico((R.uniform(-3.4,3.4),-.52,R.uniform(-2,.55)),R.uniform(.08,.22),PKL if i%2 else PK,.3,1.5,i,.7,sub=3) for i in range(16)]
    st=station(-1.62,.75,z0,.80);zp=.45;yp=-.62;PX=(-.10,.82,1.74);MP=Sweep(rounded([(-1.62,yp+.9,z0-.1),(-1.62,yp,z0-.3),(-1.62,yp,zp),(3.9,yp,zp)],.35,8),.19,PUF,d=.06);BR=[];CK=[]
    [cyl(.27,.14,(x,yp,zp),CREAM,None,(0,pi/2,0),bev=.03) for x in(-.75,.36,1.28)]
    for i,x in enumerate(PX):BR.append(Sweep([(x,yp,zp),(x,yp,z0+.05)],.12,PUF,d=.05));CK.append(CC(x,-.22+.18,1.05+.45*(i%2),.19,z0,cr=.44,sp=1,arms=0))
    SM=[ico((0,0,0),1,WHITE,.25,2,i,sub=3) for i in range(6)];pis=empty(st,(.95,.2,1.35));cyl(.20,.7,(0,0,.2),GOLD,pis,bev=.02);cyl(.28,.12,(0,0,.58),INK,pis,bev=.03)
    box((9,.10,.10),(0,-.66,zp-.42),CREAM,.02) if 0 else None
    def pose(t):
        P=1.28;u=t-.25;k=max(0,math.floor(u/P));ph=max(0,u-k*P);s0=MP.len-5.52;x=.2+(MP.len+.6)*ph/1.0;MP.puff([(x,1)] if u>0 else [],.80,.42)
        for i,(b,c) in enumerate(zip(BR,CK)):
            a=(s0+PX[i]+1.62-.2)/(MP.len+.6);q=ph-a;b.puff([(1.3*q/.25,1)] if 0<q<.3 and u>0 else [],.7,.25);c.set(q-.16 if u>0 else 9,8*60+20+k+(bk((q-.55)/.12) if q>.55 else 0) if u>0 else 500)
        pis.location.z=1.35+.42*(1-sm(0,.16,ph))*(u>0)+.42*sm(.75,1.2,ph);st.scale=(.80*(1+.03*math.exp(-ph*9)),.8,.80*(1-.05*math.exp(-ph*9)))
        for i,o in enumerate(SM):w=(t*.5+i/6)%1;o.location=(-1.62-.68+.35*w*math.sin(i*2)+.5*w,.95,z0+2.65+1.5*w);q=.06+.26*w;o.scale=(q*(1-sm(.8,1,w))+1e-4,)*3
    CAMS[0]=((.25,-11.4,2.5),(.1,1,2.0),45);return pose
def sc_tick():
    world(3,flat=4.2);box((5.2,2.0,.34),(0,1.1,.05),CREAM,.10,seg=5)
    W=empty(None,(.55,1.0,3.15));R_=1.18;n=60;P=[]
    for i in range(n):
        a=i/n*2*pi;d=2*pi/n
        for q,r in((-.5,R_*.93),(-.15,R_*.93),(.28,R_*1.075),(.42,R_*1.075)):P.append((r*math.sin(a+q*d),r*math.cos(a+q*d)))
    poly(P[::-1],.24,PERI,(0,0,0),W,bev=.006,hole=[(R_*.70*math.cos(a),R_*.70*math.sin(a)) for a in [j/48*2*pi for j in range(48)]])
    for i in range(6):a=i*pi/3;box((.14,.15,R_*.80),(.5*R_*.75*math.sin(a),0,.5*R_*.75*math.cos(a)),PERIL,.03,W,rot=(0,a,0))
    cyl(.24,.34,(0,-.02,0),CREAM,W,(pi/2,0,0),bev=.04);a=0;ico((0,-.16,R_*.83),.085,CORAL,p=W,sub=3)
    M=empty(W,(0,-.26,0));box((.13,.05,1.02),(0,0,.40),LI,.02,M);box((.20,.55,3.3),(.55,1.30,1.75),INK,.06);cyl(.11,.8,(.55,1.1,3.15),GOLD,None,(pi/2,0,0))
    # bellows
    bx=-1.30;zb=.40;nz=72;na=40;v=[];f=[(j*na+k,j*na+(k+1)%na,(j+1)*na+(k+1)%na,(j+1)*na+k) for j in range(nz) for k in range(na)]
    for j in range(nz+1):
        for k in range(na):a=k/na*2*pi;r=.52+.13*math.cos(j/nz*6*2*pi+pi);v.append((r*math.cos(a),r*math.sin(a),j/nz))
    me=bpy.data.meshes.new('bl');me.from_pydata(v,[],f);B=ob(me,LI);B.location=(bx,1.0,zb);cyl(.70,.16,(bx,1.0,.33),INK,bev=.04);top=cyl(.66,.14,(bx,1,1),INK,bev=.04);rod=empty(None,(bx,1,1));box((.15,.15,1.10),(0,0,.52),GOLD,.03,rod);arm=box((.62,.12,.13),(.20,0,1.05),GOLD,.03,rod);ico((.50,0,1.05),.11,CORAL,p=rod,sub=3)
    H=Sweep(rounded([(-4.6,.2,.42),(-2.9,.2,.42),(-2.2,.6,.42),(bx-.3,1.0,.42)],.5,8),.17,PUF,d=.06)
    box((.5,.5,1.0),(-.15,1.5,.5),INK,.05) if 0 else None
    def pose(t):
        a,b,c,d=MK;B0=[.35,1.75,a+.55,b+.02,c+.02];  # puffs: slow look first, then the three words together
        g=0;ti=0;L_=[]
        for i,x in enumerate(B0):
            hold=.55 if i<3 else .42;up=sm(x,x+.22,t)*(1-sm(x+hold,x+hold+.30,t));g=max(g,up);ti+=bk((t-x-.08)/.16) if t>x+.08 else 0
            s=(t-x+.42)/.45*H.len
            if -.3<s<H.len+.3:L_.append((s,1))
        H.puff(L_,.85,.34);h=.62+.62*g;B.scale=(1+.10*g,1+.10*g,h);top.location.z=zb+h+.06;rod.location.z=zb+h+.10;W.rotation_euler=(0,-ti*2*pi/60,0) if 0 else (0,ti*2*pi/60,0)
        rod.rotation_euler=(0,0,0)
    CAMS[0]=((.2,-10.2,2.6),(-.05,1,2.45),45);return pose
def sc_street():
    world(0,cact=0,fy=30,flat=7);LP=[];box((2.7,40,.10),(0,15,-.0),PKL,.02)
    for s in(-1,1):box((.22,40,.20),(s*1.42,15,.02),CREAM,.05)
    for i in range(6):
        for s in(-1,1):
            y=1.3+i*3.1;e=empty(None,(s*1.78,y,0));cyl(.24,.34,(0,0,.17),INK,e,r2=.17,bev=.04);cyl(.075,2.9,(0,0,1.6),INK,e,r2=.06,bev=0,n=18);cyl(.13,.10,(0,0,2.3),GOLD,e,bev=.02);c=clock(.46,(0,0,3.45),e,INK);cyl(.13,.20,(0,0,2.92),INK,e,bev=.03);o=ico((0,0,4.08),.13,LI,p=e,sub=3);LP.append((e,c,o,i*2+(s>0)))
    for i in range(6):
        for s in(-1,1):x=s*(4.3+.3*(i%2));e=sag(x,2.6+i*3.1,2.6+.5*(i%3),.34,((-s,1.0,.3,.7),),sp=1.1 if i<3 else 0)
    # poodle
    D=empty(None,(-.12,2.4,.05));D.scale=(1.65,)*3
    def fl(x,y,z,r,k,p=D,m=CREAM):return ico((x,y,z),r,m,.22,4.5,k,sub=4,p=p)
    fl(0,.25,.36,.33,1);fl(0,.02,.62,.28,2);[cyl(.055,.42,(s*.15,-.12,.28),CREAM,D,n=14,bev=.01) for s in(-1,1)];[fl(s*.15,-.14,.09,.10,3+s) for s in(-1,1)];[fl(s*.26,.22,.14,.15,6+s) for s in(-1,1)];tl=empty(D,(0,.50,.40));tube([(0,0,0),(0,.12,.32)],.03,CREAM,tl);fl(0,.14,.40,.12,9,tl)
    HD=empty(D,(0,-.02,.86));fl(0,.02,.12,.20,10,HD);fl(0,.04,.34,.20,11,HD);[fl(s*.22,.05,.02,.13,12+s,HD) for s in(-1,1)];[fl(s*.25,.05,-.12,.11,15+s,HD) for s in(-1,1)];o=ico((0,-.20,.06),.10,CREAM,p=HD,sub=3);o.scale=(.085,.17,.075);ico((0,-.36,.09),.040,INK,p=HD,sub=3);[ico((s*.085,-.155,.17),.030,INK,p=HD,sub=3) for s in(-1,1)];tube([(.16*math.cos(a),.03+.16*math.sin(a),-.08) for a in [i/24*2*pi for i in range(25)]],.035,LI,HD)
    def pose(t):
        for e,c,o,i in LP:
            e.scale=(1,1,bk((t-.05-.09*i)/.26));x=t/.62;setc(c,9*60+13+tk(x,.25)+1);q=.13*(1+.45*math.exp(-((x%1)-.1)**2/.01));o.scale=(q,)*3
        k=tk(t/1.24,.14)+1;side=1 if int(k)%2 else -1;a=side*.5*(1-2*cl(0));y=(k%2);HD.rotation_euler=(-.28,.0,.55*(1-2*abs((k%2)-1)) if k>=0 else 0);HD.location.z=.86+.03*abs(math.sin(t*5));tl.rotation_euler=(0,.5*math.sin(t*14),0)
    CAMS[0]=((0,-9.8,2.0),(0,1,2.25),45);return pose
def sc_tap():
    world(1);box((5.0,.35,3.5),(0,1.5,1.85),CREAM,.14,seg=5);box((5.3,.9,.3),(0,1.3,.10),PK,.10,seg=5);TP=[];X=(-1.55,0,1.55);M=(PERIL,CORAL,LI)
    for i,(x,n) in enumerate(zip(X,('WATER','GAS','TIME'))):
        g=empty(None,(x,1.25,3.05));box((1.28,.08,.40),(0,0,0),INK,.06,g);txt(n,.25,(0,-.055,-.005),CREAM if i<2 else LI,g,dp=.008);e=empty(None,(x,1.3,2.35));cyl(.17,.9,(0,-.35,0),GOLD,e,(pi/2,0,0),bev=.03);cyl(.24,.10,(0,-.0,0),GOLD,e,(pi/2,0,0),bev=.03);tube(rounded([(0,-.7,0),(0,-1.0,0),(0,-1.0,-.34)],.16,8),.13,GOLD,e);cyl(.165,.10,(0,-1.0,-.34),GOLD,e,bev=.02);cyl(.05,.32,(0,-.62,.24),GOLD,e,bev=0,n=12)
        w=empty(e,(0,-.62,.42));box((.56,.13,.10),(0,0,0),M[i],.045,w);box((.13,.56,.10),(0,0,0),M[i],.045,w);TP.append((g,e,w))
    DW=[ico((0,0,0),.1,PERIL,sub=3) for _ in range(4)];FL=ico((0,.3,0),1,mat('fl',(1,.30,.03),.4,emit=.9),sub=4);F2=ico((0,.3,0),1,CREAM,sub=3)
    CK=[clock(.44,(0,0,0),None,PERI),clock(.44,(0,0,0),None,PERI)];TG=[]
    for j,(s,w) in enumerate((('5',.86),('4',.86))):
        g=empty(None,(0,0,0));box((.62,.06,.56),(0,0,0),CORAL,.06,g);txt(s,.42,(0,-.045,0),CREAM,g,dp=.01);TG.append(g)
    def pose(t):
        a,b=MK
        for i,(g,e,w) in enumerate(TP):
            s=(.45,1.55,.85)[i] if 0 else (1.55,2.05,.15)[i];g.scale=(bk((t-s)/.22),)*3;e.scale=(bk((t-s+.15)/.25),)*3;w.rotation_euler=(0,0,3*sm(s+.1,s+.6,t))
        for i,o in enumerate(DW):u=(t*1.1+i/4)%1;on=t>2.0;o.location=(X[0],.3,1.96-1.65*u*u);o.scale=(.085*on+1e-4,.085*on+1e-4,.12*on+1e-4)
        q=sm(2.4,2.6,t)*(1+.12*math.sin(t*23));FL.location=(X[1],.3,1.78-.0);FL.scale=(.15*q+1e-4,.15*q+1e-4,.30*q+1e-4);FL.location.z=1.98-.30*q;F2.location=(X[1],.22,1.98-.15*q);F2.scale=(.07*q+1e-4,.07*q+1e-4,.14*q+1e-4)
        for j,(c,g,s0) in enumerate(zip(CK,TG,(.55,b-.45))):
            z1=1.60;u=t-s0;gr=bk(u/.5)*(.45 if u<.5 else 1);fa=max(0,u-.55);z=z1-.5*9*fa*fa;zl=.72;x=X[2]
            if z<zl:z=zl+.20*abs(math.sin((fa-.44)*9))*math.exp(-(fa-.44)*5)
            k=sm(.0,.35,u-1.05);tx=(X[0]+.45,X[1]+.75)[j];sc=min(1,.35+.65*cl(u/.5)) if u>0 else 1e-3;xx=x+(tx-x)*sm(1.0,1.6,u);c[2].location=(xx,-.15,z);c[2].rotation_euler=(0,-(x-xx)/.5,0);c[2].scale=(sc,)*3;setc(c,7*60+20+j*3+tk(t/.62,.25))
            tt_=(a+.25,b+.35)[j];g.location=(tx+.0,-.55,z+.0);g.location=(tx+.42,-.50,.62+.62);g.scale=(bk((t-tt_)/.25),)*3;g.rotation_euler=(0,.12*math.sin(t*4+j),0)
    CAMS[0]=((.25,-10.6,2.3),(0,1,1.85),45);return pose
def sc_hotel():
    world(2,flat=4.5);nx,nz=12,12;W_,H_=3.0,4.1;y=1.9;box((W_+.35,1.2,H_+.55),(0,y+.6,(H_+.55)/2),PK,.06);box((W_+.7,1.5,.18),(0,y+.6,H_+.62),CREAM,.05);poly([(-W_/2-.25,0),(W_/2+.25,0),(W_/2-.15,.62),(-W_/2+.15,.62)],1.2,PERI,(0,y+.6,H_+.70),bev=.04)
    box((.62,.1,.78),(0,y-.02,.42),INK,.04);box((1.1,.5,.10),(0,y-.2,.90),LI,.03);g=empty(None,(0,y-.15,H_+1.02));box((1.5,.08,.38),(0,0,0),CREAM,.05,g);txt('HOTEL',.27,(0,-.055,-.005),INK,g,dp=.01);ck=[]
    PO=[((i-(nx-1)/2)*W_/nx,1.30+(j+.5)*(H_-.75)/nz-.25) for j in range(nz) for i in range(nx)];PO+=[(x,.72) for x in(-1.2,-.72,.72,1.2)];assert len(PO)==148
    base=clock(.098,(0,0,-9),None,INK,n=20)
    def dup(o,p):
        c=o.copy();col.objects.link(c);c.parent=p
        for h in o.children:dup(h,c)
        return c
    bpy.context.view_layer.update();E=[]
    for i,(x,z) in enumerate(PO):
        c=dup(base[2],None);c.location=(x,y-.03,z);E.append((c,i))
    BL=[]
    for s,n in((-1,'TIME'),(1,'WATER')):
        e=empty(None,(s*1.42,-.15,3.75));pp=box((1.08,.03,1),(0,0,-.5),CREAM,.0,e);r=cyl(.13,1.10,(0,-.02,0),CREAM,e,(0,pi/2,0),bev=.02);cyl(.10,1.35,(0,0,.06),GOLD,e,(0,pi/2,0),bev=.02);tx=empty(e,(0,-.035,0));txt(n,.27,(0,0,-.42),INK,tx,dp=.004);ln=[box((.74-(.2 if k%2 else 0),.01,.045),(-.1 if k%2 else 0,0,-.78-.19*k),PERIL,0,tx) for k in range(5)];to=empty(tx,(0,0,-2.02));box((.92,.012,.44),(0,0,0),LI,.03,to);txt('£56',.33,(0,-.015,0),INK,to,dp=.004,F=1).data.offset=.008;BL.append((e,pp,r,tx,ln,to))
    def pose(t):
        a=MK[0]
        for c,i in E:k=bk((t-.15-.0095*i)/.16);c.scale=(k,)*3;c.children[-3].rotation_euler if 0 else None
        for j,(e,pp,r,tx,ln,to) in enumerate(BL):
            u=sm(a-.15+.55*j*0,a+.75,t);L_=.02+2.45*u;e.scale=(bk((t-a+.35)/.22),)*3;pp.scale=(1,1,L_);pp.location.z=-L_/2;r.location.z=-L_;r.rotation_euler=(0,pi/2,0);tx.children[0].hide_render=L_<.62
            for k,o in enumerate(ln):o.hide_render=L_<.9+.19*k
            to.scale=(bk((t-(a+.8+.6*j))/.25),)*3;e.rotation_euler=(.03*math.sin(t*3+j),0,.0)
    CAMS[0]=((.2,-11.4,2.6),(0,1,2.55),45);return pose
def sc_late():
    world(3,cact=0,flat=6,fy=24,dz=.8);station(-1.25,1.3,0,.90)
    P=rounded([(-1.0,.5,.16),(-.6,-.35,.16),(1.5,-.5,.16),(2.5,1.6,.16),(1.6,5.0,.16),(-2.2,6.4,.16),(-2.4,10.5,.16),(1.9,11.5,.16),(1.9,16.3,.16)],1.7,14);MP=Sweep(P,.20,PUF,d=.09);A=CC(1.35,-.25,1.35,.24,cr=.58,sp=1.1,arms=0);B=CC(1.9,16.3,2.0,.42,cr=1.10,sp=0,arms=0,d=.16);Bs=sag(5.2,19,4,.45,((-1,2,.5,1.4),),sp=0);sag(-5.2,13,4.4,.42,((1,1.7,.4,1.2),),sp=0);sag(-4.4,6.5,2.8,.33,((-1,1.1,.3,.8),),sp=1);sag(4.3,7.5,3.2,.35,((1,1.2,.3,.9),),sp=1);pear(3.4,3.0,.6,1)
    [ico((x,y,.1),r,MAG,.35,1.5,x,.7,sub=3) for x,y,r in((-3.2,4.2,.3),(3.3,4.0,.22),(-3.6,9.5,.5),(3.6,12,.5))]
    sec=[0]
    def pose(t):
        a,b=MK;st=(.25,2.45,4.65);  # two slow puffs
        L_=[];n1=n2=0;pA=pB=9
        for s in st:
            u=(t-s)/2.25
            if 0<u<1.05:L_.append((-.3+(MP.len+.4)*u,1))
            q=t-s-.10
            if q>0:n1+=bk((q-.45)/.14) if q>.45 else 0;pA=q
            q=t-s-2.15
            if q>0:n2+=bk((q-.45)/.14) if q>.45 else 0;pB=q
        MP.puff(L_,1.1,.62);A.set(pA,10*60+9+n1);B.set(pB,10*60+9+n2)
        for c,m_ in((A,a+.9),(B,b+.35)):q=1+.14*math.exp(-((t-m_)/.16)**2);c.hd.scale=(c.hd.scale[0]*q,)*3
    CAMS[0]=((.1,-11.6,6.2),(.1,3.2,1.75),45);return pose
def sc_grow():
    world(0,cact=0,flat=20,fy=45);R=random.Random(9);b=empty(None,(0,0,-20));Sweep([(0,0,-.2),(0,0,1.0)],.13,PERI,b,8,d=.1);c=clock(.34,(0,-.04,1.28),b,n=24)
    def dup(o,p,d=None):
        c=o.copy();col.objects.link(c);c.parent=p
        for h in o.children:dup(h,c)
        return c
    setc(c,T0-50);bpy.context.view_layer.update();E=[]
    for j in range(30):
        y=-2.6+j*1.05+.012*j*j
        for i in range(-16,17):
            x=(i+.5*(j%2))*1.0+R.uniform(-.14,.14)
            if abs(x)>3.6+.34*(y+3):continue
            e=dup(b,None);yy=y+R.uniform(-.15,.15);e.location=(x,yy,0);h=R.uniform(.85,1.25);E.append((e,h,math.hypot(x,(yy+1)*.55)))
    print('clocks',len(E))
    def pose(t):
        for e,h,d in E:
            s=.12+d*.155;k=bk((t-s)/.26);p=1+.10*math.exp(-((t-s-.9)%1.0-.1)**2/.006)*(t>s+.9);e.scale=(h*k,h*k,h*k*p);e.hide_render=t<s
    CAMS[0]=((.1,-12.2,6.6),(0,4.0,1.55),45);return pose
def sc_flood():
    dz=lambda x,y:-.0;world(1,cact=0,flat=5,fy=12);st=station(-.15,2.2,.0,.98);m,mp=seamat();bpy.ops.mesh.primitive_plane_add(size=300,location=(0,120,-1));W=bpy.context.object;W.data.materials.append(m)
    C=[CC(1.66,.3,2.30,.26,cr=.60,sp=1.1,arms=0),CC(-1.78,.1,1.95,.23,cr=.52,sp=1.1,arms=0),CC(2.35,5.4,3.9,.28,cr=.62,sp=0,arms=0),CC(-2.35,6.0,4.3,.28,cr=.64,sp=0,arms=0)];MP=Sweep(rounded([(.75,1.6,.22),(.75,.3,.22),(1.66,.3,.22)],.3,8),.15,PUF,d=.06)
    SM=[ico((0,0,0),1,WHITE,.25,2,i,sub=3) for i in range(6)];BU=[ico((0,0,0),1,LI,sub=3) for _ in range(10)];bt=empty(None,(0,0,0));poly([(-.55,.22),(-.38,-.05),(.38,-.05),(.55,.22)],.34,CORAL,(0,0,0),bt,bev=.03);box((.05,.05,.75),(0,0,.5),GOLD,.01,bt);poly([(.05,.25),(.05,.85),(.50,.30)],.02,CREAM,(0,0,0),bt,bev=.005)
    sag(-4.9,9,3.6,.4,((1,1.4,.3,1),),sp=0);sag(5.2,10,4.2,.4,((-1,1.6,.3,1),),sp=0)
    def pose(t):
        a,b,c=MK;z=-.12+1.20*sm(a-.35,b+.1,t)+.45*sm(b,c+.5,t)+.03*math.sin(t*3);W.location.z=z-.10*(1-sm(a-.35,a,t));q=t*1.1;mp.inputs['Location'].default_value=(.25*math.cos(q),.25*math.sin(q)-.3*t,.3*t)
        P=.62;k=math.floor(t/P);ph=t-k*P;ks=math.floor((b-.05)/P);dead=k>=ks
        for i,o in enumerate(C):
            if dead:v=t-ks*P;o.set(9,T0+.5*math.exp(-v*6)*math.sin(v*34));d=sm(c-b+.0,c-b+.4,v);o.hd.rotation_euler=(.18*d,(.20 if i%2 else -.20)*d,0)
            else:o.set(ph,T0-ks+k+(bk((ph-.45)/.14) if ph>.45 else 0));o.hd.rotation_euler=(0,0,0)
        MP.puff([(2.2*ph/.4-.2,1)] if not dead and ph<.45 else [],.8,.3);s_=sm(b-.4,b+.2,t)
        for i,o in enumerate(SM):w=(t*.55+i/6)%1;o.location=(-.15-.83+.35*w*math.sin(i*2)+.5*w,2.45,3.25+1.5*w);q=(.08+.30*w)*(1-sm(.8,1,w))*(1-s_);o.scale=(q+1e-4,)*3
        for i,o in enumerate(BU):w=(t*.9+i*.37)%1;on=sm(b-.9,b-.5,t)*(1-sm(c+.2,c+.7,t));q=(.05+.09*(i%3)/2)*on*(1-sm(.85,1,w));o.location=(-.35+1.3*math.sin(i*2.2),.55-.3*math.cos(i),z+.0+.75*w);o.scale=(q+1e-4,)*3
        bt.location=(-3.6+1.0*(t-a),-1.3,z+.06);bt.rotation_euler=(0,.14*math.sin(t*3.2),0);bt.scale=(1e-3 if t<a+.1 else 1,)*3
    CAMS[0]=((.2,-11.2,3.1),(0,1,2.25),45);return pose
def sc_alone():
    world(2);zl=.62;e=empty(None,(0,.4,zl));c=clock(1.0,(0,0,1.15),e,CORAL);o=c[2]
    for s in(-1,1):b=ico((s*.60,.12,1.18),.36,GOLD,p=o,sub=4);b.scale=(.36,.36,.27);b.rotation_euler=(0,s*.55,0);ico((s*.72,.12,1.40),.06,INK,p=o,sub=2)
    tube([(-.17,.12,1.20)]+[(-.17*math.cos(a),.12,1.42+.17*math.sin(a)) for a in [i/14*pi for i in range(15)]]+[(.17,.12,1.20)],.045,GOLD,o);[ico((s*.28,-.17,.20),1,INK,p=o,sub=3) for s in(-1,1)] if 0 else None
    LG=[]
    for s in(-1,1):l=empty(e,(s*.38,.05,.28));cyl(.07,.72,(0,0,-.36),INK,l,bev=.02,n=18);q=ico((0,-.12,-.76),1,LI,p=l,sub=3);q.scale=(.17,.30,.13);LG.append(l)
    AR=[]
    for s in(-1,1):l=empty(e,(s*1.05,.05,1.05));tube([(0,0,0),(s*.28,-.10,-.20),(s*.34,-.22,.08)],.055,INK,l);ico((s*.34,-.22,.12),.10,CREAM,p=l,sub=3);AR.append(l)
    HO=[None];HM=bpy.data.materials['pf'];N=40
    ref=[Vector((0,0,0))]*N
    h=Sweep([(0,0,0),(0,0,3.6)],.13,PUF,None,0,d=.09);n=h.n;R0=h.R.copy();nz_=cyl(.19,.22,(0,0,0),CREAM,bev=.03);pf=[ico((0,0,0),1,LI,.15,2,i,sub=3) for i in range(5)];soc=cyl(.26,.25,(-3.05,1.4,.10),CREAM,bev=.04)
    CU=[ico((0,0,0),1,PKL,.2,2,i,sub=2) for i in range(6)]
    def bez(P,u):a,b,c_,d=P;return a*(1-u)**3+b*3*u*(1-u)**2+c_*3*u*u*(1-u)+d*u**3
    def pose(t):
        a,b=MK;wk=sm(a+.9,a+1.35,t);x=1.05*sm(a+.95,b-.05,t)+2.9*sm(b+.35,b+2.35,t)*1.0;st=t*7.0;am=wk*(1-sm(b-.25,b,t)*(1-sm(b+.2,b+.5,t)))
        e.location=(-.25+x,.4,zl+.04+.09*abs(math.sin(st))*am);LG[0].rotation_euler=(0,.45*math.sin(st)*am,0);LG[1].rotation_euler=(0,-.45*math.sin(st)*am,0);e.rotation_euler=(0,.05*math.sin(st)*am,0);[l.rotation_euler.__setitem__(1,(.35*math.sin(st+i*pi)*am)) for i,l in enumerate(AR)]
        at=t<a+1.0;ph=(t/.62)%1;k=tk(t/.62,.22)+1;sq=1+.06*math.exp(-((ph-.1)/.1)**2);o.scale=(sq,)*3;setc(c,9*60+41+k)
        A=Vector((-3.05,1.4,.1));free=sm(a+.95,a+1.35,t);D0=Vector((e.location.x-.98,.62,zl+.95));D1=Vector((-1.15,-.55,.16));D=D0.lerp(D1,free);D.z+=.9*math.sin(free*pi)*.6+.05*abs(math.sin(t*9))*math.exp(-max(0,t-a-1.3)*3)*free
        P=(A,A+Vector((.0,0,1.5*(1-free)+.15)),D+Vector((-.9,.1,.1+.3*(1-free))),D);C_=np.array([bez(P,i/(n-1)) for i in range(n)]);C_[:,2]=np.maximum(C_[:,2],.13)
        T=np.gradient(C_,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];nr=np.array((0,1.,0));RR=np.zeros_like(R0);an=np.arange(h.na)/h.na*2*pi
        for i in range(n):nr=nr-T[i]*nr.dot(T[i]);nr/=np.linalg.norm(nr);bi=np.cross(T[i],nr);RR[i]=.13*(np.outer(np.cos(an),nr)+np.outer(np.sin(an),bi))
        h.C=C_;h.R=RR;s=(t%.62)/.62*4.1-.3;h.puff([(s,1)] if t<b+.1 else [],.85,.3);nz_.location=C_[-1];nz_.rotation_euler=Vector(T[-1]).to_track_quat('Z','Y').to_euler()
        for i,o_ in enumerate(pf):u=((t-a-1.3)/.62+i/5)%1;on=(t>a+1.35)*(1-sm(b-.1,b+.5,t));o_.location=(C_[-1][0]+.15+.9*u,C_[-1][1]-.1,.22+.35*u+.1*math.sin(i));q=(.05+.15*u)*(1-u)*1.8*on;o_.scale=(q+1e-4,)*3
        for i,o_ in enumerate(CU):u=(t*2.2+i/6)%1;q=.10*(1-u)*am;o_.location=(e.location.x-.35-.7*u,.35,.08+.35*u*(i%2+.5));o_.scale=(q+1e-4,)*3
    CAMS[0]=((.2,-10.9,2.3),(0,1,1.95),45);return pose
def sc_beer():
    world(3);box((5.0,1.7,.95),(0,1.1,.47),PK,.10,seg=5);box((5.25,1.95,.16),(0,1.1,1.0),CREAM,.06,seg=5);[box((.16,.06,.72),(x,.22,.47),PKL,.03) for x in(-2,-1.2,-.4,.4,1.2,2)]
    MP=Sweep(rounded([(-3.6,1.75,1.45),(3.6,1.75,1.45)],.3),.17,PUF,d=.06);[cyl(.25,.13,(x,1.75,1.45),CREAM,None,(0,pi/2,0),bev=.03) for x in(-2.2,0,2.2)]
    # mug
    mg=empty(None,(-1.12,.75,1.10));cyl(.62,.10,(0,0,.05),GL,mg);v=[];n=48
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.64,depth=1.5,end_fill_type='NOTHING');o=bpy.context.object;o.location=(0,0,.78);o.data.materials.append(GL);o.data.shade_smooth();o.parent=mg;tube(rounded([(-.62,0,1.25),(-1.10,0,1.25),(-1.10,0,.35),(-.62,0,.35)],.25,8),.085,PERIL,mg);[tube([(.65*math.cos(a),.65*math.sin(a),z) for a in [i/40*2*pi for i in range(41)]],.035,PERIL,mg) for z in(.05,1.53)]
    be=cyl(.57,1,(0,0,.5),BEER,mg,bev=0);FO=[ico((.38*math.cos(i*1.05)*(i>0),.38*math.sin(i*1.05)*(i>0),0),.30,FOAM,.12,3,i,.85,p=mg,sub=3) for i in range(7)];tp=empty(None,(-1.12,1.75,1.45));tube(rounded([(0,0,0),(0,0,1.85),(0,-1.0,1.85),(0,-1.0,1.55)],.35,8),.11,GOLD,tp);box((.12,.12,.46),(0,-.62,2.15),CORAL,.04,tp);sr=cyl(.07,1,(-1.12,.75,2.4),BEER,bev=0,n=16);BB=[ico((0,0,0),1,FOAM,p=mg,sub=2) for _ in range(9)]
    # ice cream
    ic=empty(None,(1.15,.75,1.08));cyl(.06,1.15,(0,0,.62),mat('cone',(.95,.52,.20),.6,(.99,.64,.30),6,.3,18),ic,r2=.46,bev=.01,n=32);cyl(.50,.10,(0,0,1.18),bpy.data.materials['cone'],ic,bev=.03);tube([(.34*math.cos(a),.34*math.sin(a),.03) for a in [i/30*2*pi for i in range(31)]],.05,GOLD,ic);[tube([(.32*math.cos(a),.32*math.sin(a),.03),(.30*math.cos(a),.30*math.sin(a),.72)],.03,GOLD,ic) for a in(.5,2.6,4.7)];tube([(.30*math.cos(a),.30*math.sin(a),.72) for a in [i/30*2*pi for i in range(31)]],.04,GOLD,ic)
    Q=[];N_=130
    for i in range(N_+1):u=i/N_;a=u*3.3*2*pi;r=.34*(1-u)**.8;Q.append((r*math.cos(a),r*math.sin(a),1.26+.92*u))
    sw=empty(ic,(0,0,0));SB=tube(Q,.24,PKL,sw,[max(.12,1-.72*(i/N_)) for i in range(N_+1)]);ch=ico((0,0,2.32),.15,CORAL,p=ic,sub=3);tp2=empty(None,(1.15,1.75,1.45));tube(rounded([(0,0,0),(0,0,2.75),(0,-1.0,2.75),(0,-1.0,2.55)],.35,8),.11,GOLD,tp2);
    def pose(t):
        a,b,c=MK;P=.78;ph=(t%P)/P;st=1;pos=-.4+ph*3.0;en=1-sm(c+1.05,c+1.45,t);MP.puff([(pos+3.0*j,en) for j in range(-1,4)],.80,.34)
        f=sm(a+.15,b-.05,t);h=.03+1.15*f;be.scale=(1,1,h);be.location.z=.10+h/2;be.hide_render=f<=.01;on=sm(a,a+.15,t)*(1-sm(b-.15,b+.05,t));zt=1.10+.1+h;sr.scale=(max(1e-3,on)*(1+.1*math.sin(t*30)),max(1e-3,on),max(.01,2.98-zt));sr.location.z=(2.98+zt)/2;sr.hide_render=on<.05
        k=sm(a+.45,b+.15,t)
        for i,o in enumerate(FO):q=.30*k*(1+.05*math.sin(t*5+i));o.scale=(q+1e-4,)*3;o.location.z=.12+h+.10*k+(.14*k if i==0 else 0)
        for i,o in enumerate(BB):u=(t*.8+i*.37)%1;o.location=(.48*math.sin(i*2.4),-.48*abs(math.cos(i*2.4))-.06,.15+u*max(0,h-.2));o.scale=(.035*(f>.15)+1e-4,)*3
        g=sm(b+.1,b+1.25,t);SB.data.bevel_factor_end=max(.001,g);SB.hide_render=g<=.01;sw.rotation_euler=(0,0,-1.2*g);j=bk((t-b-1.3)/.25);ch.scale=(.15*j,)*3;ch.location.z=2.32+.6*(1-cl(j))
        s=1+.04*math.sin(t*2*pi/P);ic.scale=(s,s,2-s);mg.rotation_euler=(0,.02*math.sin(t*2*pi/P),0)
    CAMS[0]=((.15,-10.8,2.9),(0,1,2.4),45);return pose
def sc_end():
    world(1);box((3.4,2.6,.30),(0,1.2,.05),CREAM,.10,seg=5);b=empty(None,(0,1.2,.2));r=1.0;H=3.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=H,end_fill_type='NOTHING');o=bpy.context.object;o.location=(0,0,H/2+.15);o.data.materials.append(GL);o.data.shade_smooth();o.parent=b;cyl(r*1.07,.34,(0,0,.17),PERI,b,bev=.08,n=64);cyl(r*1.07,.34,(0,0,H+.15),PERI,b,bev=.08,n=64);cyl(.40,.30,(0,0,H+.45),GOLD,b,bev=.06)
    F=cyl(r*.93,1,(0,0,1),LI,b,bev=0,n=64);SG=empty(b,(0,-1.18,1.72));box((1.66,.08,.66),(0,0,0),INK,.08,SG);tx=[txt('EMPTY',.40,(0,-.055,0),CREAM,SG,dp=.01),txt('FULL!',.46,(0,-.055,0),LI,SG,dp=.01)];DR=[ico((0,0,0),1,LI,p=b,sub=3) for _ in range(8)]
    def pose(t):
        f=1-sm(.45,1.75,t);h=max(.01,2.75*f);F.scale=(1,1,h);F.location.z=.34+h/2;F.hide_render=f<.01;k=t>1.85;tx[0].hide_render=1;tx[1].hide_render=not k;SG.scale=(bk((t-1.85)/.25),)*3
        for i,o in enumerate(DR):u=(t*1.6+i/8)%1;on=(f>.01)*(t>.45);o.location=((1 if i%2 else -1)*(1.0+1.3*u),-.3,.35+.9*u-1.25*u*u);o.scale=(.10*on+1e-4,)*3
        b.rotation_euler=(0,.03*math.sin(t*5)*(1-k),0);q=bk((t-1.85)/.3) if k else 1;b.scale=(1+.06*math.sin(min(1,max(0,t-1.85)/.35)*pi),)*3
    return pose
def sc_cover():
    world(1);C=CC(-.1,.3,2.0,.42,cr=1.12,sp=1.3);pear(2.15,1.2,.66,2);barrel(-1.95,-.2,.42)
    def pose(t):C.set(.22,T0);C.T.puff([(1.15,1)],.80,.42)
    CAMS[0]=((.3,-9.8,2.2),(0,1,2.35),45);return pose
pose=globals()['sc_'+SCN]()
if CAMS[0]:CAM=CAMS[0]
# ---------- light, camera, render ----------
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links;bg=next(x for x in N if x.type=='BACKGROUND')
tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');r=N.new('ShaderNodeValToRGB');L.new(tc.outputs['Generated'],sp.inputs[0]);L.new(sp.outputs['Z'],r.inputs[0]);L.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.30;b2=N.new('ShaderNodeBackground');b2.inputs[0].default_value=(.80,.88,1,1);b2.inputs[1].default_value=.62;lp=N.new('ShaderNodeLightPath');mx=N.new('ShaderNodeMixShader');L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);L.new(b2.outputs[0],mx.inputs[1]);L.new(bg.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],next(x for x in N if x.type=='OUTPUT_WORLD').inputs[0])
e=r.color_ramp.elements;e[0].color=(*SKY[0],1);e[1].color=(*SKY[1],1);e[1].position=.36
sun=bpy.data.lights.new('s','SUN');sun.energy=SUN[0];sun.angle=.03;sun.color=SUN[1];so=bpy.data.objects.new('s',sun);col.objects.link(so);so.rotation_euler=(math.radians(SUN[2]),0,math.radians(SUN[3]))
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);col.objects.link(co);cam.lens=CAM[2];cam.sensor_fit='VERTICAL';cam.sensor_height=36;co.location=CAM[0];co.rotation_euler=(Vector(CAM[1])-co.location).to_track_quat('-Z','Y').to_euler();S.camera=co
S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.04;S.cycles.max_bounces=int(os.environ.get('MB','5'));S.cycles.diffuse_bounces=int(os.environ.get('DB','4'));S.cycles.denoising_quality=os.environ.get('DQ','HIGH');S.cycles.denoising_prefilter=os.environ.get('DP','ACCURATE');S.render.use_persistent_data=True
S.render.threads_mode='FIXED';S.render.threads=int(os.environ.get('TH','2'))
S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=pct;S.view_settings.view_transform='Khronos PBR Neutral';S.view_settings.exposure=-.42;S.render.image_settings.file_format='PNG'
FPS=12
if X5.isdigit():
    n=int(X5);os.makedirs(outp,exist_ok=True)
    for i in (ONLY or range(int(os.environ.get('F0','0')),int(os.environ.get('F1',n)),int(os.environ.get('INC','1')))):
        fn=f'{outp}/{i:03d}.png'
        if os.path.exists(fn) and not ONLY:continue
        pose(i/FPS);S.render.filepath=os.path.abspath(outp)+f'/_t{os.getpid()}.png';import time;t_=time.time();bpy.ops.render.render(write_still=True);os.rename(S.render.filepath,fn);print('FT',i,round(time.time()-t_,1),flush=True)
else:
    if pose:pose(float(os.environ.get('T','0')))
    S.render.filepath=outp;bpy.ops.render.render(write_still=True)
    if X5=='depth':
        m=bpy.data.materials.new('dep');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();e=N.new('ShaderNodeEmission');cd=N.new('ShaderNodeCameraData');dv=N.new('ShaderNodeMath');dv.operation='DIVIDE';dv.inputs[0].default_value=2.5;o=N.new('ShaderNodeOutputMaterial');L.new(cd.outputs['View Z Depth'],dv.inputs[1]);L.new(dv.outputs[0],e.inputs[0]);L.new(e.outputs[0],o.inputs[0])
        S.view_layers[0].material_override=m;bg.inputs[1].default_value=0;b2.inputs[1].default_value=0;S.cycles.samples=4;S.cycles.use_denoising=False;S.cycles.max_bounces=0;S.view_settings.view_transform='Raw';S.view_settings.look='None';S.view_settings.exposure=0;S.render.resolution_percentage=pct//2;S.render.image_settings.color_mode='BW';S.render.image_settings.color_depth='16';S.render.filepath=outp.replace('.png','_d.png');bpy.ops.render.render(write_still=True)
