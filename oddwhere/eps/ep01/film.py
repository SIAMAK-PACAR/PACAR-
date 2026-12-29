import os,bpy,math,random,sys,numpy as np
from mathutils import Vector,noise,Matrix
pct=int(sys.argv[1]);spp=int(sys.argv[2]);outp=sys.argv[3];SCN=sys.argv[4]
random.seed(7)
D=dict(land=((.80,.13,.022),(.92,.25,.05)),obj=(.86,.115,.03),pipe=((.74,.085,.02),(.86,.16,.04)),tuft=((.80,.09,.015),(.95,.27,.04)),ridge=((.14,.46,.44),(.40,.72,.62)),rm='strand',water=(.015,.15,.19),wr=.06,sky=((.16,.56,.60),(.018,.20,.33)),cream=(.80,.62,.42),acc=(.05,.36,.42),deco='pipes',clouds=0,dry=0,goo=None,peb=None,sun=(1,.89,.74),nt=16000,lens=47,ts=1)
WH=(.86,.88,.93)
Q={
'plant':dict(land=(WH,(.72,.79,.90)),obj=(.72,.012,.012),pipe=((.60,.008,.01),(.78,.02,.02)),tuft=((.75,.82,.92),(.93,.95,1)),ridge=((.55,.66,.80),(.85,.90,.96)),rm='peak',water=(.70,.004,.006),wr=.45,sky=((.72,.82,.92),(.25,.45,.70)),cream=WH,acc=(.10,.20,.34),deco='snow',nt=9000,ts=1.2),
'kiln':dict(land=((.17,.30,.045),(.36,.48,.10)),obj=(.72,.012,.014),pipe=((.86,.84,.80),(.93,.91,.88)),tuft=((.14,.27,.03),(.40,.50,.09)),rm='stripe',ridge=((.88,.87,.85),(.72,.012,.014)),water=(.03,.13,.15),sky=((.60,.76,.82),(.13,.33,.46)),cream=(.88,.86,.82),acc=(.03,.09,.06),deco='pines',clouds=4,ts=.8),
'waste':dict(land=((.80,.46,.17),(.90,.60,.27)),obj=(1.0,.56,.012),pipe=((.90,.42,.02),(1,.60,.03)),tuft=((.6,.38,.12),(.8,.55,.2)),ridge=((.78,.40,.12),(.90,.58,.24)),rm='peak',sky=((.60,.75,.80),(.12,.34,.58)),cream=(.93,.80,.58),acc=(.92,.23,.34),deco='pump',clouds=6,dry=1,goo=(.95,.27,.38),nt=0),
'lens':dict(land=((.80,.79,.77),(.90,.89,.87)),obj=(.012,.05,.62),pipe=((.01,.04,.52),(.02,.08,.70)),rm=None,sky=((.42,.66,.95),(.09,.26,.76)),cream=(.88,.87,.85),acc=(.55,.012,.012),deco='lenses',dry=1,peb=(.88,.87,.85),nt=0),
'cmp':dict(land=((.92,.36,.50),(.97,.50,.62)),obj=(.93,.34,.50),pipe=((.10,.14,.66),(.20,.26,.82)),tuft=((.05,.08,.35),(.12,.16,.55)),ridge=((.88,.27,.42),(.95,.42,.55)),rm='dome',sky=((.72,.90,.98),(.26,.60,.90)),cream=(.98,.78,.84),acc=(.12,.18,.72),deco='ribbed',dry=1,nt=130,ts=1.4),
'where':dict(land=((.84,.74,.58),(.92,.84,.70)),obj=(.04,.24,.55),pipe=((.025,.16,.42),(.10,.38,.68)),tuft=((.03,.18,.45),(.2,.5,.75)),ridge=((.80,.70,.55),(.90,.82,.68)),rm='dome',sky=((.55,.72,.86),(.10,.22,.44)),cream=(.92,.86,.76),acc=(.45,.15,.05),deco='btree',dry=1,nt=300,ts=1.2),
'fact':dict(land=((.72,.50,.33),(.84,.64,.45)),obj=(.90,.36,.27),pipe=((.92,.50,.40),(.96,.60,.50)),tuft=((.42,.42,.22),(.62,.55,.30)),ridge=((.55,.30,.20),(.70,.42,.28)),rm='peak',water=(.22,.52,.44),sky=((.86,.83,.68),(.25,.50,.50)),cream=(.90,.80,.60),acc=(.22,.52,.36),deco='pots',clouds=6,ts=1),
'spring':dict(land=((.88,.76,.54),(.95,.86,.68)),obj=(.93,.28,.48),pipe=((.42,.24,.70),(.62,.42,.85)),tuft=((.30,.10,.55),(.90,.25,.50)),ridge=((.42,.40,.60),(.60,.56,.72)),rm='peak',water=(.01,.42,.58),sky=((.66,.74,.88),(.28,.40,.68)),cream=(.96,.92,.86),acc=(.36,.14,.62),deco='mush',ts=.8),
'coin':dict(land=((.10,.30,.045),(.20,.47,.08)),obj=(.93,.26,.46),pipe=((.90,.24,.44),(.95,.36,.55)),tuft=((.07,.25,.03),(.26,.55,.09)),ridge=((.05,.18,.07),(.12,.32,.09)),rm='dome',water=(.28,.26,.38),sky=((.92,.78,.74),(.42,.40,.54)),cream=(.95,.36,.55),acc=(.95,.36,.55),deco='steps',clouds=5,nt=26000,ts=.75),
'cement':dict(land=((.80,.52,.28),(.90,.66,.40)),obj=(.95,.40,.06),pipe=((1,.55,.05),(1,.68,.12)),tuft=((.6,.3,.1),(.8,.5,.2)),rm=None,sky=((.68,.82,.80),(.05,.30,.40)),cream=(.88,.84,.78),acc=(.05,.36,.42),deco='arch',clouds=5,dry=1,nt=0),
'scale':dict(land=((.86,.87,.90),(.74,.80,.90)),obj=(.012,.05,.62),pipe=((.01,.04,.52),(.02,.08,.70)),tuft=((.75,.82,.92),(.93,.95,1)),ridge=((.70,.78,.90),(.90,.93,.98)),rm='peak',water=(.02,.12,.42),sky=((.62,.80,.95),(.10,.30,.72)),cream=WH,acc=(.75,.015,.015),deco='snow',nt=5000)}
KEY=SCN.rstrip('AB') if SCN not in Q else SCN
W=dict(D)
WORLD=os.environ.get('WORLD','own')      # own = each scene its own palette; or name of one world for the whole video
if WORLD=='own':W.update(Q.get(KEY,{}))
elif WORLD in Q:W.update(Q[WORLD])
VAR=dict(toilet=0,plant=1,kiln=2,waste=3,lens=1,cmp=2,where=3,fact=1,spring=2,coin=3,cement=1,scale=2,bin=0).get(KEY,0) if WORLD!='own' else 0
if VAR and WORLD=='desert':W['sky']=[None,((.30,.62,.60),(.05,.27,.36)),((.12,.42,.48),(.012,.13,.24)),((.50,.62,.52),(.05,.26,.36))][VAR]
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;col=S.collection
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
OR=mat('dune',W['land'][0],.85,W['land'][1],1.2,.9,22)
OR2=mat('cer',W['obj'],.22,None,bump=.03,bs=8,coat=.6)
PIPE=mat('pipe',W['pipe'][0],.45,W['pipe'][1],2,.15,30)
TUFT=mat('tuft',W['tuft'][0],.8,W['tuft'][1],.8,0)
TEAL=mat('ridge',W['ridge'][0],.8,W['ridge'][1],.5,.5,14)
GOLD=mat('gold',(1.0,.40,.006),.30,None,bump=.35,bs=9,metal=.7,coat=.3)
_b=next(x for x in GOLD.node_tree.nodes if x.type=='BSDF_PRINCIPLED');_b.inputs['Emission Color'].default_value=(1,.30,.0,1);_b.inputs['Emission Strength'].default_value=.22
WAT=mat('water',W['water'],W['wr'],None,bump=.10,bs=3.2)
DARK=mat('in',(.25,.03,.015),.5,bump=0)
def ob(n,me,m,smooth=True):
    o=bpy.data.objects.new(n,me);col.objects.link(o);me.materials.append(m)
    if smooth:me.shade_smooth()
    return o
def fb(x,y,o=4,s=0): 
    return noise.fractal(Vector((x,y,s)),1.0,2.0,o)
def grid(n,x0,x1,y0,y1,nx,ny,f,m):
    v=[];fc=[]
    for j in range(ny+1):
        for i in range(nx+1):
            X=x0+(x1-x0)*i/nx;Y=y0+(y1-y0)*j/ny;v.append((X,Y,f(X,Y)))
    for j in range(ny):
        for i in range(nx):a=j*(nx+1)+i;fc.append((a,a+1,a+nx+2,a+nx+1))
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],fc);return ob(n,me,m)
def sm(a,b,x):t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
IS=(1.55,1.35) if KEY=='toilet' else (2.7,2.0)
CLR=1 if KEY=='toilet' else 1.7
def gz(x,y):
    cx=.9*math.sin(y*.28+.4)                      # winding water channel
    w=1.35+.10*max(0,-y)+.3*math.sin(y*.7)
    d=abs(x-cx-1.0)-w
    if W['dry']:d=9
    h=-.5+.62*sm(-.7,.5,d)+.30*sm(.3,2.5,d)*(1+fb(x*.5,y*.5))
    isl=math.exp(-(((x+.15)/IS[0])**2+((y-.2)/IS[1])**2)**2)
    h=max(h,-.5+.72*isl)
    h+=sm(3,9,abs(x-.2+(0,.7,-.6,.3)[VAR]))*(.25 if KEY in('lens','cement') else 2.4)*(1+.7*fb(x*.22,y*.22,3,5+VAR*3.3))+sm(6,16,y)*(.15 if KEY in('lens','cement') else 3.2)*(1+.8*fb(x*.18+3+VAR*4,y*.15,3,2))*(1-.5*math.exp(-((x-1)/2.5)**2))
    return h+.025*fb(x*4,y*4)
grid('g',-13,13,-9,20,300,320,gz,OR)
def rz(x,y):
    t=(y-24)/12;m=W['rm']
    if m=='strand':
        e=7.6+3.6*fb(x*.16+7+VAR*9,1.3,4)+1.6*fb(x*.6,4,3);st=.32*fb(x*5.5,y*.18,3)
        return max(-1,(e+st)*sm(0,.62,t)*(1.02-.25*sm(.6,1,t))+st)
    if m=='dome':
        z=-1
        for i,(cx,cy,R,h) in enumerate([(-11,31,5.5,10),(-4.5,33,4.6,8.2),(1.2,30,3.6,5.6),(6.5,32,5,9.6),(13,31,5,8)]):
            q=((x-cx)/R)**2+((y-cy)/5.5)**2
            if q<1:z=max(z,h*(1-q**1.6)**.62)
        return z+.10*fb(x*.8,y*.8,2)
    k=1.75 if m=='stripe' else 1.0
    z=-1
    for cx,cy,h,sl in [(-1.5 if m=='stripe' else -7,32,9.5 if m=='stripe' else 6.5,1.15),(6,34,6.5,1.0),(-10,33,7,1.0),(12,31,5.2,.9),(1.5,30,3.4,.8)]:
        z=max(z,h*(1.15 if m=='stripe' else 1)-sl*math.hypot((x-cx)*(1+.25*math.sin(math.atan2(y-cy,x-cx)*3+cx)),(y-cy)*1.5))
    return z+(.75*fb(x*.45,y*.45,5)+.25*fb(x*1.7,y*1.7,4) if z>-.5 else 0)
if W['rm']:grid('r',-24,24,24,38,*((900,110) if W['rm']=='strand' else (420,150)),rz,TEAL)
if W['rm']=='stripe':
    N=TEAL.node_tree.nodes;L=TEAL.node_tree.links;b_=next(q for q in N if q.type=='BSDF_PRINCIPLED');g=N.new('ShaderNodeNewGeometry');wv=N.new('ShaderNodeTexWave');wv.bands_direction='Z';wv.inputs['Scale'].default_value=.36;wv.inputs['Distortion'].default_value=3.2;wv.inputs['Detail'].default_value=3;wv.inputs['Detail Scale'].default_value=.35
    rr=N.new('ShaderNodeValToRGB');rr.color_ramp.elements[0].color=(*W['ridge'][0],1);rr.color_ramp.elements[1].color=(*W['ridge'][1],1);rr.color_ramp.elements[0].position=.60;rr.color_ramp.elements[1].position=.64
    L.new(g.outputs['Position'],wv.inputs['Vector']);L.new(wv.outputs[0],rr.inputs[0]);L.new(rr.outputs[0],b_.inputs['Base Color'])
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,60,-.02 if not W['dry'] else (-.05 if W['rm'] else .30)));bpy.context.object.data.materials.append(WAT if not W['dry'] else OR)
# lathe with elliptical section
def lathe(n,prof,m,sx=1,sy=1,seg=96,off=lambda z:(0,0),loc=(0,0,0)):
    v=[];f=[]
    for r,z in prof:
        ox,oy=off(z)
        for i in range(seg):a=i/seg*2*math.pi;v.append((loc[0]+ox+r*sx*math.cos(a),loc[1]+oy+r*sy*math.sin(a),loc[2]+z))
    for j in range(len(prof)-1):
        for i in range(seg):k=(i+1)%seg;f.append((j*seg+i,j*seg+k,(j+1)*seg+k,(j+1)*seg+i))
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);o=ob(n,me,m);s=o.modifiers.new('s','SUBSURF');s.levels=s.render_levels=2;return o
def box(n,sz,loc,m,bev=.07,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot);o=bpy.context.object;o.scale=sz;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=6;o.data.materials.append(m);o.data.shade_smooth();return o
# gold nuggets
nm=[]
for k in range(7):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1);o=bpy.context.object;me=o.data
    for v in me.vertices:
        d=v.co.normalized();q=1+.34*noise.noise(d*1.4+Vector((k*9,0,0)))+.16*noise.noise(d*3.1+Vector((0,k*7,0)));v.co=d*q
        v.co.z*=.78
    me.materials.append(GOLD);me.shade_smooth();nm.append(me);bpy.data.objects.remove(o)
def nug(p,r):
    o=bpy.data.objects.new('n',random.choice(nm));col.objects.link(o);o.location=p;o.scale=(r,)*3;o.rotation_euler=[random.random()*6 for _ in range(3)]
pl=[]
def tryn(p,r,k=.80):
    if all((p-q).length>(r+s)*k for q,s in pl):pl.append((p,r));nug(p,r);return True
# pipe cacti
def tube(pts,r,m=PIPE):
    c=bpy.data.curves.new('c','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=8;c.use_fill_caps=False
    s=c.splines.new('POLY');s.points.add(len(pts)-1)
    for q,p in zip(s.points,pts):q.co=(*p,1)
    c.materials.append(m);o=bpy.data.objects.new('p',c);col.objects.link(o);o.modifiers.new('s','SOLIDIFY').thickness=.05
    for sp in c.splines:sp.use_smooth=True
def ring(p,r,axis='Z',h=.13):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=h,location=p,rotation=(0,math.pi/2,0) if axis=='X' else (0,0,0));o=bpy.context.object;b=o.modifiers.new('b','BEVEL');b.width=.025;b.segments=3;o.data.materials.append(PIPE);o.data.shade_smooth()
def cactus(x,y,h,r,arms):
    z=gz(x,y)-.3
    tube([(x,y,z),(x,y,z+h)],r)
    for q in(.33,.66):ring((x,y,z+h*q),r*1.22)
    ring((x,y,z+h),r*1.25,h=.18)
    bpy.ops.mesh.primitive_cylinder_add(radius=r*1.0,depth=.02,location=(x,y,z+h+.095));bpy.context.object.data.materials.append(DARK)
    for s,zf,l,u in arms:
        a=r*.72;z0=z+h*zf;R=.42
        pts=[(x,y,z0),(x+s*(l-R),y,z0)]+[(x+s*(l-R+R*math.sin(t)),y,z0+R-R*math.cos(t)) for t in np.linspace(0,math.pi/2,14)]+[(x+s*l,y,z0+R+u)]
        tube(pts,a);ring((x+s*(r+.12),y,z0),a*1.3,'X');ring((x+s*l,y,z0+R+u),a*1.3,h=.15);ring((x+s*l,y,z0+R+.02),a*1.25)
        bpy.ops.mesh.primitive_cylinder_add(radius=a,depth=.02,location=(x+s*l,y,z0+R+u+.08));bpy.context.object.data.materials.append(DARK)

def cyl(r,h,loc,m,bev=.03,rot=(0,0,0),r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=72,radius1=r,radius2=r if r2 is None else r2,depth=h,location=loc,rotation=rot);o=bpy.context.object
    b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=4;b.limit_method='ANGLE';o.data.materials.append(m);o.data.shade_smooth();return o
def tor(R0,r,loc,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R0,minor_radius=r,major_segments=96,minor_segments=24,location=loc,rotation=rot);o=bpy.context.object;o.data.materials.append(m);o.data.shade_smooth();return o
def heap(cx,cy,z0,R0,H,n,r0=.09,r1=.16):
    for _ in range(n):
        r=random.uniform(r0,r1);a=random.random()*6.283;d=math.sqrt(random.random())*R0
        tryn(Vector((cx+d*math.cos(a),cy+d*math.sin(a),z0+random.random()*H*(1-(d/R0)**1.4)+r*.4)),r)
def coins(x,y,z,n,r=.5,h=.085):
    for i in range(n):
        o=cyl(r,h*.9,(x+random.gauss(0,.012),y+random.gauss(0,.012),z+h*(i+.5)),GOLD,.018)
HOTM=mat('hot',(1,.25,.03),.5,bump=0);_h=next(q for q in HOTM.node_tree.nodes if q.type=='BSDF_PRINCIPLED');_h.inputs['Emission Color'].default_value=(1,.22,.02,1);_h.inputs['Emission Strength'].default_value=6
CR=mat('cream',W['cream'],.5,bump=.08,bs=12)
TC=mat('tealcer',W['acc'],.25,None,bump=.03,bs=8,coat=.5)
def truck(ox,oy,oz,k=1,rz=0,body=None):
    body=body or OR2;b0=set(bpy.data.objects)
    box('ch',(3.3,1.15,.16),(0,0,.42),TC,.04);box('cab',(.95,1.2,1.15),(-1.25,0,1.05),body,.16);box('win',(.40,1.22,.42),(-1.45,0,1.3),TC,.05);box('ws',(.05,1.0,.42),(-1.73,0,1.3),TC,.02)
    box('bed',(2.15,1.3,1.35),(.55,0,1.2),body,.14)
    for i in range(6):box('rb',(.09,1.38,1.2),(-.3+i*.36,0,1.2),body,.03)
    for x in(-1.2,.55,1.3):
        for y in(-.6,.6):cyl(.36,.26,(x,y,.36),TC,.06,(math.pi/2,0,0));cyl(.15,.3,(x,y,.36),CR,.03,(math.pi/2,0,0))
    e=bpy.data.objects.new('e',None);col.objects.link(e)
    for o in set(bpy.data.objects)-b0-{e}:o.parent=e
    e.location=(ox,oy,oz);e.rotation_euler=(0,0,rz);e.scale=(k,)*3
CAM=((.15,-10.2,2.05),(0,1.2,2.75));CACT=True

if KEY=='toilet':
    Z=.16
    root=bpy.data.objects.new('T',None);col.objects.link(root)
    parts=[]
    parts.append(lathe('bowl',[(.0,0),(.40,0),(.41,.05),(.34,.12),(.30,.35),(.34,.55),(.50,.78),(.62,.98),(.66,1.10),(.66,1.16),(.60,1.17),(.54,1.13),(.46,.95),(.30,.75),(0,.70)],OR2,1,1.18,off=lambda z:(0,.12-.12*min(1,z))))
    parts.append(lathe('seat',[(.50,1.17),(.50,1.225),(.53,1.245),(.66,1.245),(.70,1.225),(.70,1.18),(.50,1.17)],OR2,1,1.18))
    parts.append(box('tank',(1.45,.52,1.15),(0,1.10,1.72),OR2,.11))
    parts.append(box('tl',(1.56,.62,.13),(0,1.10,2.35),OR2,.05))
    parts.append(box('neck',(.62,.75,.95),(0,.72,.62),OR2,.12))
    parts.append(box('btn',(.26,.16,.06),(0,1.10,2.44),GOLD,.025))
    lid=lathe('lid',[(0,0),(.66,0),(.70,.02),(.70,.06),(.66,.09),(0,.10)],OR2,1,1.12);lid.rotation_euler=(math.radians(82),0,0);lid.location=(0,.83,1.97);parts.append(lid)
    for p in parts:p.parent=root
    root.location=(-.15,.25,Z);root.rotation_euler=(0,0,math.radians(-24))
    RM=root.matrix_basis.copy();RM=Matrix.Translation(root.location)@Matrix.Rotation(math.radians(-24),4,'Z')
    for _ in range(9000):
        r=random.uniform(.085,.15);a=random.random()*6.283;d=math.sqrt(random.random())*.50
        top=1.12+.62*(1-(d/.56)**1.5);z=random.uniform(1.12,top)
        tryn(RM@Vector((d*math.cos(a),d*1.12*math.sin(a)-.02,z)),r)
    for _ in range(1600): # spill down the front
        r=random.uniform(.07,.14);y=random.uniform(-2.3,-.55);x=random.gauss(0,.40+.16*abs(y));p=RM@Vector((x,y,0));g=gz(p.x,p.y)
        if g>-.12:tryn(Vector((p.x,p.y,g+r*random.choice([.55,.55,1.5]) if abs(x)<.5 and y>-1.5 else g+r*.5)),r)

elif SCN=='plant':
    for i in range(4):
        box('w',(1.0,2.2,1.3),(-1.75+i*1.0,1.1,.75),OR2,.05)
        me=bpy.data.meshes.new('r');X=-2.25+i;me.from_pydata([(X,0,1.4),(X+1,0,1.4),(X,0,2.05),(X,2.2,1.4),(X+1,2.2,1.4),(X,2.2,2.05)],[],[(0,1,2),(5,4,3),(0,2,5,3),(1,4,5,2),(0,3,4,1)]);ob('r',me,PIPE,False)
        for k in(-.22,.22):box('wi',(.26,.06,.34),(-1.75+i+k,-.01,.95),TC,.02)
    for x,h in((1.55,3.9),(2.15,3.0)):cyl(.26,h,(x,1.7,h/2),PIPE,.03,r2=.20);tor(.23,.06,(x,1.7,h),CR);tor(.24,.05,(x,1.7,h*.7),CR)
    tube([(-.6,-.1,.55),(-.6,-1.35,.55)],.26);tor(.28,.07,(-.6,-1.35,.55),PIPE,(math.pi/2,0,0));heap(-.6,-1.75,.02,.55,.35,500)
elif KEY=='kiln':
    lathe('k',[(1.75,0),(1.8,.4),(1.75,1.4),(1.5,2.3),(1.0,3.05),(.62,3.45),(.55,3.9),(.62,3.95),(.62,4.15),(.45,4.15),(.45,3.8)],PIPE,loc=(-.1,.9,.1))
    for z,r in((.55,1.83),(1.45,1.78),(2.35,1.52)):tor(r,.07,(-.1,.9,z+.05),OR2)
    cyl(.78,.5,(-.1,-.82,1.05),OR2,.08,(math.pi/2,0,0));cyl(.60,.54,(-.1,-.84,1.05),HOTM if SCN=='kiln' else DARK,.02,(math.pi/2,0,0))
    for i in range(5):cyl(.045,1.25,(-.5+i*.2,-1.13,1.05),TC,.01)
    L0=bpy.data.lights.new('f','POINT');L0.energy=140 if SCN=='kiln' else 0;L0.color=(1,.35,.08);L0.shadow_soft_size=.4;lo=bpy.data.objects.new('f',L0);col.objects.link(lo);lo.location=(-.1,-1.9,.9)
    CAM=((.4,-10.4,2.2),(-.05,1.2,2.9))
elif SCN=='waste':
    truck(-.15,.5,.14,1.05,math.radians(-28))
    for _ in range(200):
        x=random.uniform(-1,1);y=random.uniform(-.55,.55);v=Matrix.Rotation(math.radians(-28),4,'Z')@Vector((.58+x,y,0))*1.05
        tryn(Vector((v.x-.15,v.y+.5,.14+2.0+random.random()*.55*(1-abs(x)*.7))),random.uniform(.11,.18))
    for x,y in((-1.5,-1.35),(-.75,-1.75),(.1,-1.5)):
        lathe('s',[(0,0),(.34,0),(.42,.12),(.44,.4),(.36,.62),(.16,.74),(.13,.80),(.24,.95),(.2,.96),(.1,.84)],CR,loc=(x,y,gz(x,y)+.02))
elif KEY=='lens':
    tor(1.55,.17,(0,.6,2.45),OR2,(math.pi/2,0,math.radians(10)));tube([(0,.6,.95),(0,.6,-.2)],.2);ring((0,.6,.8),.27);ring((0,.6,.35),.25)
    cyl(1.5,.05,(0,.72,2.45),TC,.01,(math.pi/2,0,math.radians(10)))
    for _ in range(1500):
        a=random.random()*6.283;d=math.sqrt(random.random())*1.25;r=random.uniform(.10,.24);tryn(Vector((d*math.cos(a),.50+d*math.cos(a)*.17,2.45+d*math.sin(a))),r,.95)
    if SCN=='lensA':
        for q,_r in pl:pass
        for o in list(bpy.data.objects):
            if o.name.startswith('n') and o.type=='MESH' and o.data in nm:o.data=o.data
        for me in nm:me.materials.clear();me.materials.append(CR)
    for _ in range(0):
        x,y=random.uniform(-2.4,2.2),random.uniform(-2.0,.0);r=random.uniform(.03,.07)
        o=bpy.data.objects.new('d',nm[0].copy());o.data.materials.clear();o.data.materials.append(CR);col.objects.link(o);o.location=(x,y,gz(x,y)+r*.4);o.scale=(r,)*3
    CAM=((.3,-10.2,2.3),(0,1.2,2.8))
elif SCN in('cmpA','cmpB'):
    for x in(-1.15,1.05):cyl(.85,.34,(x,.6,.2),CR,.05)
    z=.37;cyl(.6,.08,(-1.15,.6,z+.04),GOLD,.02)
    if SCN=='cmpB':
        cyl(.62,3.9,(1.05,.6,z+1.95),GOLD,.05)
    CAM=((.0,-10.6,2.3),(0,1.2,2.6))
elif SCN=='where':
    P=[(-1.6,.8,3.3,.24),(-.75,1.5,4.1,.26),(.25,.9,3.0,.23),(1.15,1.6,3.8,.25),(1.75,.5,2.4,.21)]
    for i,(x,y,h,r) in enumerate(P):
        s0=-1 if x>0 else 1
        tube([(x,y,-.2),(x,y,h)]+[(x,y-.5+.5*math.cos(t),h+.5*math.sin(t)) for t in np.linspace(.1,math.pi,20)]+[(x,y-1.0,h-.3)],r);ring((x,y-1.0,h-.3),r*1.25);ring((x,y,h*.5),r*1.22);ring((x,y,.6),r*1.22)
        if i!=2:heap(x,y-1.0,max(0,gz(x,y-1)),.38,.3,140,.07,.12)
        for k in range(5):tryn(Vector((x+random.gauss(0,.05),y-1.0,h-.6-k*.42)),.09)
elif SCN=='fact':
    for i in range(46):
        x=random.uniform(-3.0,2.6);y=random.uniform(-.9,4.5);w=random.uniform(.32,.6);h=random.uniform(.35,1.0);z=max(gz(x,y),0)
        box('f',(w,w,h),(x,y,z+h/2-.05),random.choice([OR2,PIPE,CR]),.03);cyl(.07,h*.9,(x+w*.2,y,z+h*1.2),TC,.01)
    for R0,x,z,n,rt in((1.05,-.45,3.1,14,.0),(.70,1.12,3.85,10,.2)):
        v=[];N0=n*8
        for k in range(N0):
            a=k/N0*6.283+rt;q=R0*(1.0 if k%8<4 else .80);v.append((q*math.cos(a),q*math.sin(a)))
        cu=bpy.data.curves.new('g','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=.16;cu.bevel_depth=.03;cu.bevel_resolution=3
        for pts in(v,[(R0*.3*math.cos(-t/40*6.283),R0*.3*math.sin(-t/40*6.283)) for t in range(40)]):
            sp=cu.splines.new('POLY');sp.points.add(len(pts)-1);sp.use_cyclic_u=True
            for q,p in zip(sp.points,pts):q.co=(*p,0,1)
        cu.materials.append(GOLD);o=bpy.data.objects.new('g',cu);col.objects.link(o);o.location=(x,.6,z);o.rotation_euler=(math.pi/2,0,0)
    CAM=((.2,-10.4,3.0),(0,1.2,2.7))
elif SCN=='spring':
    for i in range(26):
        a=i/26*6.283;r=random.uniform(.26,.42);o=bpy.data.objects.new('st',nm[i%7].copy());o.data.materials.clear();o.data.materials.append(PIPE if i%3 else CR);col.objects.link(o);o.location=(-.1+1.55*math.cos(a),.4+1.25*math.sin(a),.2);o.scale=(r,r,r*.8);o.rotation_euler=(0,0,a*3)
    cyl(1.5,.1,(-.1,.4,.26),WAT,.01)
    heap(-.1,.4,.18,1.05,.12,500,.08,.15)
    for k,x in enumerate((-.75,-.1,.55)):
        tube([(x+.20*math.sin(t*3.2+k),.4,.55+t*.62*(1.15 if k==1 else .95)) for t in np.linspace(0,4.4,70)],.13,CR)
elif SCN in('coinA','coinB'):
    for x in(-1.15,1.05):cyl(.85,.34,(x,.6,.2),CR,.05)
    coins(-1.15,.6,.37,15,.56,.097)
    if SCN=='coinB':coins(1.05,.6,.37,40,.56,.097)
    CAM=((.0,-10.6,2.3),(0,1.2,2.6))
elif SCN=='cement':
    for r0 in range(5):
        for i in range(5-r0):
            box('c',(.74,.62,.46),(-1.75+i*.80+r0*.40,.6+random.gauss(0,.03),.38+r0*.49),CR if (i+r0)%4 else OR2,.05,(0,0,random.gauss(0,.03)))
    truck(1.45,-1.0,.08,.0001)
elif KEY=='scale':
    cyl(.75,.25,(0,.6,.2),PIPE,.06);cyl(.13,3.7,(0,.6,2.1),PIPE,.02);cyl(.24,.3,(0,.6,3.95),OR2,.08)
    t=math.radians(0 if SCN=='scaleA' else 11);dx,dz=1.55*math.cos(t),1.55*math.sin(t)
    tube([(-dx,.6,3.95-dz),(dx,.6,3.95+dz)],.09,OR2)
    for sg in(-1,1):
        X,Z0=sg*dx,3.95+sg*dz
        for a in(0,2.09,4.19):tube([(X,.6,Z0),(X+.72*math.cos(a),.6+.72*math.sin(a),Z0-1.55)],.018,CR)
        lathe('pan',[(0,-.28),(.4,-.24),(.70,-.08),(.80,.03),(.76,.05),(.4,-.12),(0,-.16)],OR2,loc=(X,.6,Z0-1.58))
    truck(-dx,.6,3.95-dz-1.68,.40,math.radians(-20),TC)
    heap(dx,.6,3.95+dz-1.72,.42,.35,300,.10,.16)
elif SCN=='bin':
    lathe('b',[(0,0),(.78,0),(.82,.05),(.98,2.0),(1.05,2.05),(1.05,2.15),(.95,2.15),(.90,2.0),(.75,.3)],PIPE,loc=(-.1,.6,.12))
    for i in range(18):
        a=i/18*6.283;tube([(-.1+.84*math.cos(a),.6+.84*math.sin(a),.3),(-.1+.97*math.cos(a),.6+.97*math.sin(a),1.95)],.045)
    heap(-.1,.6,2.0,.86,.85,2500,.12,.2)
    lathe('ld',[(0,.30),(.5,.26),(.95,.12),(1.08,0),(1.08,-.08),(.9,0),(0,.1)],OR2,loc=(0,0,0)).location=(1.25,-.35,.95)
    o=bpy.data.objects[-1] if 0 else None
    for q in bpy.data.objects:
        if q.name.startswith('ld'):q.rotation_euler=(math.radians(8),math.radians(72),math.radians(-20))
    for _ in range(300):
        x,y=random.uniform(-1.9,.8),random.uniform(-1.9,-.5);r=random.uniform(.07,.14);tryn(Vector((x,y,gz(x,y)+r*.5)),r)
def deco_pipes():
    if VAR==0:
        cactus(-2.35,3.6,6.3,.27,[(1,.52,.80,1.0),(-1,.38,.85,2.0)])
        cactus(2.75,5.0,4.9,.25,[(-1,.42,.9,1.3),(1,.33,.95,1.9)])
        cactus(-4.3,9.5,5.6,.27,[(1,.5,.8,.9)])
        cactus(4.4,11.5,4.8,.24,[(1,.45,.8,1.0)])
    elif VAR==1:
        cactus(2.75,4.2,6.0,.27,[(-1,.50,.80,1.2),(1,.36,.85,1.8)]);cactus(-2.9,6.2,4.6,.25,[(1,.42,.8,1.0)]);cactus(-4.6,10,6.4,.3,[(1,.4,.9,1.6)]);cactus(4.7,11,5.0,.26,[(-1,.5,.8,.9)])
    elif VAR==2:
        cactus(-3.1,4.6,4.4,.26,[(1,.45,.8,1.2)]);cactus(3.2,6.6,7.0,.30,[(-1,.55,.9,1.2),(1,.4,.9,1.4)]);cactus(-5.2,11,6.2,.28,[(1,.5,.8,1.4)]);cactus(1.6,14,5,.24,[(1,.5,.7,.9)])
    else:
        cactus(-2.75,5.4,7.0,.30,[(1,.46,.9,1.6)]);cactus(-4.4,7.8,5.0,.27,[(1,.4,.8,.8)]);cactus(3.4,8.2,5.4,.27,[(-1,.5,.85,1.5)]);cactus(5.6,13,6.5,.3,[(-1,.4,.9,1.6)])
def blob(p,r,m,k=0,amp=.25,sub=4,sq=.8,f=2.2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=p);o=bpy.context.object
    for v in o.data.vertices:
        d=v.co.normalized();v.co=d*(1+amp*noise.noise(d*f+Vector((k*7,0,k))));v.co.z*=sq
    o.scale=(r,r,r);o.data.materials.append(m);o.data.shade_smooth();return o
def ribbed(x,y,h,r,arms,m=None):
    m=m or PIPE;z=gz(x,y)-.2
    def col_(pts,R):
        n=len(pts);v=[];f=[];S0=66
        for j,p in enumerate(pts):
            e=min(1,math.sqrt(max(0,1-max(0,(j-(n-7))/6)**2)))if j>n-7 else 1
            for i in range(S0):a_=i/S0*6.283;q=R*e*(1+.09*math.cos(a_*11));v.append((p[0]+q*math.cos(a_),p[1]+q*math.sin(a_),p[2]))
        for j in range(n-1):
            for i in range(S0):k=(i+1)%S0;f.append((j*S0+i,j*S0+k,(j+1)*S0+k,(j+1)*S0+i))
        me=bpy.data.meshes.new('rb');me.from_pydata(v,[],f);ob('rb',me,m)
    def top(x0,y0,z0,z1,R):return [(x0,y0,z0+(z1-z0-R)*i/8) for i in range(9)]+[(x0,y0,z1-R+R*math.sin(q)) for q in np.linspace(.26,1.57,6)]
    col_(top(x,y,z,z+h,r),r)
    for sg,zf,l,u in arms:
        z0=z+h*zf;tube([(x,y,z0)]+[(x+sg*l*math.sin(t),y,z0+l*.8*(1-math.cos(t))) for t in np.linspace(.1,1.57,14)],r*.62,m);col_(top(x+sg*l,y,z0+l*.75,z0+l*.75+u,r*.66),r*.66)
def spiky(x,y,r):
    o=blob((x,y,gz(x,y)+r*.7),r,PIPE,1,.0,4,.92);me=o.data;n0=[(v.co.copy(),v.normal.copy()) for v in me.vertices]
    v=[];f=[]
    for c_,nn in n0[::1]:
        t=nn.orthogonal().normalized()*.045;u_=nn.cross(t).normalized()*.045;i=len(v);v+=[c_+t,c_-t*.5+u_*.87,c_-t*.5-u_*.87,c_+nn*.085];f+=[(i,i+1,i+3),(i+1,i+2,i+3),(i+2,i,i+3)]
    if len(v)<60000:
        m2=bpy.data.meshes.new('sp');m2.from_pydata(v,[],f);q=ob('sp',m2,PIPE,False);q.location=o.location;q.scale=(r,)*3
def pine(x,y,h):
    z=max(gz(x,y),0)
    for i in range(5):cyl(h*(.27-.045*i),h*.34,(x,y,z+h*(.25+.17*i)),TC if KEY=='kiln' else CR,.004,r2=.0)
def mush(x,y,h,r):
    z=max(gz(x,y),0);lathe('ms',[(.0,0),(.22*r,0),(.17*r,h*.5),(.2*r,h)],CR,loc=(x,y,z));lathe('mc',[(0,-.02),(.6*r,-.05),(r,0),(.97*r,.22*r),(.75*r,.48*r),(.4*r,.64*r),(0,.70*r)],OR2,loc=(x,y,z+h))
def arch(x,y,w_,h,th,dp,rz_=0):
    cu=bpy.data.curves.new('a','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=dp;cu.bevel_depth=.02
    def pr(W0,H0):return [(W0,-.5),(W0,H0)]+[(W0*math.cos(t),H0+W0*math.sin(t)) for t in np.linspace(.05,3.09,40)]+[(-W0,H0),(-W0,-.5)]
    pts=pr(w_,h)+pr(w_-th,h)[::-1];sp=cu.splines.new('POLY');sp.points.add(len(pts)-1);sp.use_cyclic_u=True
    for q,p in zip(sp.points,pts):q.co=(*p,0,1)
    cu.materials.append(PIPE);o=bpy.data.objects.new('a',cu);col.objects.link(o);o.location=(x,y,gz(x,y));o.rotation_euler=(math.pi/2,0,rz_)
dk=W['deco']
if dk=='pipes':deco_pipes()
elif dk in('snow','pines'):
    for x,y,h in [(-3.3,3.4,3.4),(-4.4,5.5,4.6),(-2.9,7.5,3.6),(3.3,4.6,3.6),(4.3,6.8,4.6),(2.7,9,3.4),(-5.6,9,5),(5.8,10,5),(-1.6,11,3),(.9,12.5,3),(3.6,13,4),(-3.8,13,4),(-2.6,1.6,1.7),(3.0,2.2,1.6)]:pine(x,y,h)
elif dk=='pump':
    ribbed(2.35,3.6,4.9,.21,[(-1,.40,.6,1.7),(1,.30,.6,1.2)],PIPE);ribbed(-3.1,5.2,3.8,.19,[(1,.45,.5,1.0)],PIPE)
    for x,y,q in((2.25,1.3,.52),(-2.35,2.9,.55),(3.2,3.0,.6)):
        z=gz(x,y);v=[];f=[]
        for j in range(17):
            t=j/16*math.pi
            for i in range(80):a_=i/80*6.283;k=q*math.sin(t)*(1+.10*abs(math.cos(a_*5)));v.append((x+k*math.cos(a_),y+k*math.sin(a_),z+q*.85*(1-math.cos(t))))
        for j in range(16):
            for i in range(80):k=(i+1)%80;f.append((j*80+i,j*80+k,(j+1)*80+k,(j+1)*80+i))
        me=bpy.data.meshes.new('pk');me.from_pydata(v,[],f);ob('pk',me,OR2);cyl(.05,.35,(x,y,z+q*1.8),PIPE,.01,r2=.012)
elif dk=='lenses':
    for x,y,q in((-3.4,4.6,1.0),(3.0,6.6,.95),(-1.7,12,.9),(1.2,16,.9),(4.6,15,.9),(-5,17,.9),(2.6,25,.9),(-.8,27,.9),(-7,28,.9),(6.5,30,.9)):
        tor(q*.95,q*.12,(x,y,q*1.45+.1),PIPE,(math.pi/2,0,.25));cyl(q*.11,q*.6,(x,y,q*.3+.1),PIPE,.01)
elif dk=='ribbed':
    ribbed(-2.6,3.3,6.4,.34,[(1,.36,.85,2.3),(-1,.28,.9,2.6)]);ribbed(3.1,5.4,4.6,.28,[(-1,.42,.7,1.4),(1,.3,.7,1.5)])
    for x,y,q in((-2.5,1.2,.42),(-3.0,.3,.55),(-1.95,.2,.26),(2.35,.0,.40),(2.75,1.6,.55),(-1.9,-2.1,.33),(1.75,-2.3,.42),(.2,5.5,.35),(1.2,6.4,.3)):spiky(x,y,q)
elif dk=='btree':
    for x,y,h,k in((-3.0,3.6,4.4,1),(3.2,4.8,3.8,2),(-4.6,9,4.6,3),(4.4,11,4.4,4),(.6,14,3.4,5)):
        z=gz(x,y)
        for j in range(5):
            a_=j*1.256+k;tube([(x+.55*h*.25*q*q*math.cos(a_)*1.6,y+.3*q*q*math.sin(a_),z+h*q*.78) for q in np.linspace(0,1,14)],.075,TC)
        for j in range(26):a_=random.random()*6.283;d_=math.sqrt(random.random())*h*.36;blob((x+d_*math.cos(a_),y+d_*math.sin(a_)*.8,z+h*(.86-.28*(d_/(h*.36))**2)+random.random()*.1),h*random.uniform(.075,.13),PIPE if j%3 else OR2,j+k,.45,3,.8,1.8)
    for x,y,q in((-2.6,.2,.8),(2.75,.8,.7),(-3.3,-1.0,.9),(2.6,-2.0,.5)):blob((x,y,.2),q,OR2,int(q*30),.35,4,.75)
elif dk=='pots':
    for x,y,q in((-2.35,-1.2,.42),(2.5,-.6,.36),(-2.9,2.2,.5)):
        z=max(gz(x,y),0);lathe('pt',[(0,0),(.62*q,0),(.8*q,.95*q),(.95*q,.95*q),(.95*q,1.25*q),(.8*q,1.25*q),(.75*q,1.0*q),(0,1.0*q)],OR2,loc=(x,y,z));tube([(x,y,z+q),(x,y,z+q*3.6)],q*.24,TC);blob((x,y,z+q*3.6),q*.24,TC,1,0,3,1);tube([(x,y,z+q*2)]+[(x+q*.75*math.sin(t),y,z+q*2+q*.4*(1-math.cos(t))) for t in np.linspace(.1,1.57,8)]+[(x+q*.75,y,z+q*3.1)],q*.16,TC);blob((x+q*.75,y,z+q*3.1),q*.16,TC,1,0,3,1)
elif dk=='mush':
    for x,y,h,q in((-2.55,.6,1.5,.95),(2.7,2.2,1.9,1.1),(-3.3,4.2,1.7,1.0),(2.2,-1.5,.65,.42),(2.75,-1.0,.45,.3),(-1.9,-1.5,.5,.36),(3.6,7,2,1.1)):mush(x,y,h,q)
    for i in range(34):
        x=random.choice([-1,1])*random.uniform(1.9,4.2);y=random.uniform(-2.4,9);q=random.uniform(.16,.46)
        if gz(x,y)>-.1:blob((x,y,max(gz(x,y),0)+q*.2),q,random.choice([PIPE,OR2,TC,CR]),i,.5,4,.75,4.5)
elif dk=='steps':
    for i in range(16):box('st',(1.5-.03*i,.42,.16),(.0+.9*math.sin(i*.35)*.8,3.4+i*.5,.25+i*.23),OR2,.02)
    arch(.0+.9*math.sin(5.4)*.8,12.2,1.1,3.6,.35,.5)
elif dk=='arch':
    arch(-2.5,5.0,1.5,5.0,.42,.75,math.radians(24));arch(2.9,7.5,1.7,1.9,.42,.7,math.radians(-28))
if W['goo']:
    GOO=mat('goo',W['goo'],.9,tuple(min(1,q*1.12) for q in W['goo']),3,.9,60,sss=.2)
    def gg(x,y):
        q=fb(x*.55+4,y*.62+2,2)+.10-.10*sm(4,8,y);e=sm(-.02,.16,q)
        return gz(x,y)+(-.12+.42*math.sqrt(e)*(1+.35*fb(x*1.3,y*1.3,2)) if q>-.02 else -.3)
    grid('goo',-6,6,-7,7,380,440,gg,GOO)
if W['peb']:
    PB=mat('peb',W['peb'],.8,None,bump=.15,bs=20);pm=[]
    for me in nm[:5]:
        q=me.copy();q.materials.clear();q.materials.append(PB);pm.append(q)
    for i in range(15000):
        y=-7.5+27*random.random()**1.7;x=random.uniform(-1,1)*(2.2+(y+8)*.42)
        o=bpy.data.objects.new('pb',pm[i%5]);col.objects.link(o);r_=random.uniform(.045,.115)*(1+.03*(y+7));o.location=(x,y,gz(x,y)+r_*.25);o.scale=(r_,r_,r_*.8);o.rotation_euler=[random.random()*6 for _ in range(3)]
if W['clouds']:
    CL=mat('cl',(.97,.93,.90),1,bump=0,sss=.6);cq=next(q for q in CL.node_tree.nodes if q.type=='BSDF_PRINCIPLED');cq.inputs['Emission Color'].default_value=(1,.92,.88,1);cq.inputs['Emission Strength'].default_value=.22
    for i,(x,z,q) in enumerate([(-9,20,2.2),(8,17.5,1.9),(-3.5,24,1.5),(10.5,24.5,2),(2.5,20.5,1.0),(-12,14.5,1.6)][:W['clouds']]):
        for j in range(22):
            dx=random.gauss(0,1.25)*q;hh=max(.1,1-abs(dx)/(2.9*q));blob((x+dx,46+random.random()*2,z+random.random()*hh*q*1.1),q*(.32+.42*hh)*random.uniform(.8,1.1),CL,i*30+j,.35,3,.85,2.4)
# tufts
def tuftmesh(k):
    v=[];f=[];R=random.Random(k)
    for b in range(70):
        a=R.random()*6.283;t=R.uniform(.1,1.0);L=R.uniform(.5,1);w=.016;dx,dy=math.cos(a),math.sin(a);i0=len(v)
        for s in range(4):
            q=s/3;rr=.06+t*L*q*q*.8;z=L*(q-.25*t*q*q)
            ww=w*(1-q*.8);v+=[(dx*rr-dy*ww,dy*rr+dx*ww,z),(dx*rr+dy*ww,dy*rr-dx*ww,z)]
        for s in range(3):f.append((i0+2*s,i0+2*s+1,i0+2*s+3,i0+2*s+2))
    me=bpy.data.meshes.new('t');me.from_pydata(v,[],f);me.materials.append(TUFT);return me
tm=[tuftmesh(i) for i in range(6)];n=0
for _ in range(W['nt']):
    x=random.uniform(-7,7);y=random.uniform(-5.6,14);g=gz(x,y)
    if g<.14 or (x+.15)**2/(3.2*CLR**2)+(y-.1)**2/(3.6*CLR)<1 or (KEY!='toilet' and -8<y<0 and abs(x)<1.2):continue
    if fb(x*.45+11+VAR*5,y*.45,3)<-.02:continue
    o=bpy.data.objects.new('t',random.choice(tm));col.objects.link(o);s=W['ts']*random.uniform(.16,.42)*(1 if y<4 else 1.3);o.location=(x,y,g-.03);o.scale=(s,s,s*random.uniform(.8,1.25));o.rotation_euler=(0,0,random.random()*6);n+=1
print('tufts',n,'gold',len(pl))
# light
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links
bg=next(x for x in N if x.type=='BACKGROUND') if any(x.type=='BACKGROUND' for x in N) else N.new('ShaderNodeBackground')
tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');r=N.new('ShaderNodeValToRGB');L.new(tc.outputs['Generated'],sp.inputs[0]);L.new(sp.outputs['Z'],r.inputs[0]);L.new(r.outputs[0],bg.inputs[0])
r.color_ramp.elements[0].color=(*W['sky'][0],1);r.color_ramp.elements[1].color=(*W['sky'][1],1);r.color_ramp.elements[1].position=.55
sun=bpy.data.lights.new('s','SUN');sun.energy=6.5;sun.angle=.02;sun.color=W['sun'];so=bpy.data.objects.new('s',sun);col.objects.link(so);so.rotation_euler=(math.radians(50),0,math.radians(-38))
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);col.objects.link(co);cam.lens=W['lens'];cam.sensor_fit='VERTICAL';cam.sensor_height=36
co.location=CAM[0] if SCN!='banner' else (0,-9,2.3);tgt=Vector(CAM[1] if SCN!='banner' else (0,1.2,3.75));co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler();S.camera=co
S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.03;S.cycles.max_bounces=6
RES=os.environ.get('RES','1080x1920').split('x');S.render.resolution_x=int(RES[0]);S.render.resolution_y=int(RES[1]);S.render.resolution_percentage=pct
S.view_settings.view_transform='AgX'
try:S.view_settings.look='AgX - Punchy'
except Exception as e:print(e)
S.view_settings.exposure=.12;S.render.filepath=outp;S.render.image_settings.file_format='PNG'
bpy.ops.render.render(write_still=True)
if len(sys.argv)>5:
    m=bpy.data.materials.new('dep');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();e=N.new('ShaderNodeEmission');cd=N.new('ShaderNodeCameraData');dv=N.new('ShaderNodeMath');dv.operation='DIVIDE';dv.inputs[0].default_value=2.5;o=N.new('ShaderNodeOutputMaterial');L.new(cd.outputs['View Z Depth'],dv.inputs[1]);L.new(dv.outputs[0],e.inputs[0]);L.new(e.outputs[0],o.inputs[0])
    S.view_layers[0].material_override=m;bg.inputs[1].default_value=0;S.cycles.samples=4;S.cycles.use_denoising=False;S.cycles.max_bounces=0;S.view_settings.view_transform='Raw';S.view_settings.look='None';S.view_settings.exposure=0;S.render.resolution_percentage=pct//2;S.render.image_settings.color_mode='BW';S.render.image_settings.color_depth='16';S.render.filepath=outp.replace('.png','_d.png');bpy.ops.render.render(write_still=True)
