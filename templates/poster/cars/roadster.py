"""Our own open two-seat roadster (PACAR design, no real model): hatch.py re-shaped, no roof, speedster humps, racetrack kerbs.
Run from templates/poster: python3 cars/roadster.py OUT s 0.5,3   (proj: python3 cars/roadster.py proj 1.5,2)"""
import sys; sys.argv=[sys.argv[0]]+sys.argv[1:]
import bpy, math, os, numpy as np, bmesh
from mathutils import Vector, Euler
import importlib.util
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','turbo.py')).read(); src=src[:src.index("def lathe(")]
exec(src)
S.cycles.transparent_max_bounces=8
LD=(-.35,.55,.75)
def emi(name,c):
    return mat(name,[c]*4)
def body_mat(name,tones,stripes=None):
    m=mat(name,tones,steps=(-.05,.38,.86)); nt=m.node_tree; n=nt.nodes; l=nt.links
    for x in n:
        if x.type=='VECT_MATH': x.inputs[1].default_value=Vector((.35,.45,.82)).normalized()
    if stripes:
        em=[x for x in n if x.type=='EMISSION'][0]; col=em.inputs[0].links[0].from_socket
        tc=n.new('ShaderNodeTexCoord'); sp=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'],sp.inputs[0])
        g=n.new('ShaderNodeNewGeometry'); sn=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Normal'],sn.inputs[0]); ab=n.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; l.new(sn.outputs[1],ab.inputs[0])
        side=n.new('ShaderNodeMath'); side.operation='GREATER_THAN'; side.inputs[1].default_value=.55; l.new(ab.outputs[0],side.inputs[0])
        sl=n.new('ShaderNodeMath'); sl.operation='MULTIPLY_ADD'; sl.inputs[1].default_value=-.03; l.new(sp.outputs[0],sl.inputs[0]); l.new(sp.outputs[2],sl.inputs[2])
        for z0,z1,c in stripes:
            a=n.new('ShaderNodeMath'); a.operation='GREATER_THAN'; a.inputs[1].default_value=z0; l.new(sl.outputs[0],a.inputs[0])
            b=n.new('ShaderNodeMath'); b.operation='LESS_THAN'; b.inputs[1].default_value=z1; l.new(sl.outputs[0],b.inputs[0])
            q=n.new('ShaderNodeMath'); q.operation='MULTIPLY'; l.new(a.outputs[0],q.inputs[0]); l.new(b.outputs[0],q.inputs[1])
            r=n.new('ShaderNodeMath'); r.operation='MULTIPLY'; l.new(q.outputs[0],r.inputs[0]); l.new(side.outputs[0],r.inputs[1])
            mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(r.outputs[0],mx.inputs[0]); l.new(col,mx.inputs[6]); mx.inputs[7].default_value=hexc(c); col=mx.outputs[2]
        l.new(col,em.inputs[0])
    return m
car=bpy.data.objects.new('car',None); S.collection.objects.link(car)
chas=bpy.data.objects.new('chas',None); S.collection.objects.link(chas); chas.parent=car
RED=['#0A4A50','#13878C','#3FCFC4','#C8FBF2']
paint=body_mat('paint',RED,[(.29,.35,'#2A1846'),(.375,.415,'#FFE27A'),(.44,.475,'#F0457E')])
paint2=body_mat('paint2',RED); glass=body_mat('glass',['#0B1530','#13264A','#1F4A78','#8FD3E8']); dark=body_mat('dark',['#080D1F','#0E1730','#1B2A4D','#33507F'])
rim=body_mat('rim',['#6A4A00','#C99A10','#FFE27A','#FFF6CC']); tyre=body_mat('tyre',['#070B1A','#0B1124','#131C38','#1E2B50'])
def add(me,mats,parent=chas,loc=None):
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(me.name,me); S.collection.objects.link(o); o.parent=parent
    if loc: o.location=loc
    return o
def loft(name,rings,mats,mi,sub=3,crease=None):
    """rings: list of half-sections (y>=0) from bottom centre to top centre; mirrored."""
    k=len(rings[0][1]); V=[];F=[];M=[]
    full=2*k-2
    for x,sec in rings_x(rings): 
        V+= [(x,y,z) for y,z in sec]+[(x,-y,z) for y,z in sec[-2:0:-1]]
    n=len(rings)
    for i in range(n-1):
        for j in range(full):
            F.append((i*full+j,i*full+(j+1)%full,(i+1)*full+(j+1)%full,(i+1)*full+j)); jj=j if j<k-1 else full-1-j; M.append(mi(i,jj))
    F.append(tuple(range(full))); M.append(mi(-1,0)); F.append(tuple((n-1)*full+j for j in range(full))[::-1]); M.append(mi(-2,0))
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.polygons.foreach_set('material_index',M); b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces)
    if crease:
        cl=b.edges.layers.float.new('crease_edge')
        for e in b.edges:
            a,c=e.verts[0].index,e.verts[1].index; ja,jc=a%full,c%full; f=lambda j:j if j<k else full-j
            if f(ja)==f(jc) and a//full!=c//full and f(ja) in crease: e[cl]=crease[f(ja)]
    b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=add(me,mats); s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub; return o
def rings_x(r): return r
st=[(-2.02,.62,.70,.62,.34,.56,.74,.76),(-1.96,.76,.84,.74,.28,.56,.78,.80),(-1.6,.84,.92,.82,.22,.55,.80,.83),(-1.1,.86,.94,.84,.20,.53,.80,.82),(-.5,.85,.91,.81,.19,.50,.78,.80),(0.2,.84,.89,.80,.19,.49,.76,.78),(.8,.84,.90,.79,.19,.48,.74,.77),(1.35,.85,.93,.79,.20,.47,.70,.73),(1.85,.82,.89,.74,.23,.45,.63,.66),(2.15,.70,.78,.64,.28,.42,.55,.57),(2.24,.56,.62,.52,.33,.41,.50,.51)]
R=[(x,[(0,zb),(a*.8,zb),(a,zb+.07),(b,zm),(c,zs),(c*.55,zc-.005),(0,zc)]) for x,a,b,c,zb,zm,zs,zc in st]
bodyo=loft('body',R,[paint,dark],lambda i,j:1 if j<=1 else 0,3,{4:.65,2:.5})
seat=body_mat('seat',['#140A24','#2A1846','#4A3275','#7A63A8'])
def slab(name,P0,P1,w,th,m,parent=None):
    """thin plate from bottom edge centre P0 to top edge centre P1, half width w"""
    (x0,z0),(x1,z1)=P0,P1; dx,dz=x1-x0,z1-z0; L=math.hypot(dx,dz); nx,nz=dz/L*th,-dx/L*th
    V=[(x0,-w,z0),(x0,w,z0),(x1,w,z1),(x1,-w,z1)]; V+= [(x+nx,y,z+nz) for x,y,z in V]
    F=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
    return add(me,[m],parent or chas)
slab('screenframe',(.62,.76),(.30,1.07),.72,.03,dark)
slab('screen',(.60,.79),(.325,1.045),.655,.036,body_mat('glass2',['#1F4A78','#3C7DB0','#8FD0EC','#E2F7FF']))
def blob(name,loc,sc,m):
    b_=bmesh.new(); bmesh.ops.create_uvsphere(b_,u_segments=32,v_segments=16,radius=1); me=bpy.data.meshes.new(name); b_.to_mesh(me); b_.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=add(me,[m]); o.location=loc; o.scale=sc; return o
for sy in(1,-1):
    blob('hump',(-1.25,sy*.34,.78),(.62,.24,.19),paint2)

# wheels + arches
def cyl(r,w,n=64,prof=None):
    pr=prof or [(-w/2,.0001),(-w/2,r-.02),(-w/2+.03,r),(w/2-.03,r),(w/2,r-.02),(w/2,.0001)]
    V=[];F=[];m=len(pr)
    for i in range(n):
        a=2*math.pi*i/n
        for y,q in pr: V.append((q*math.cos(a),y,q*math.sin(a)))
    for i in range(n):
        j=(i+1)%n
        for k in range(m-1): F.append((i*m+k,j*m+k,j*m+k+1,i*m+k+1))
    return V,F
WX=(1.30,-1.28); WR=.335; wheels=[]
for x in WX:
    for sy in(1,-1):
        b_=bmesh.new(); bmesh.ops.create_cone(b_,cap_ends=True,segments=64,radius1=.395,radius2=.395,depth=.7); bmesh.ops.rotate(b_,verts=b_.verts,matrix=Euler((math.pi/2,0,0)).to_matrix()); me=bpy.data.meshes.new('cut'); b_.to_mesh(me); b_.free(); c=add(me,[dark],chas,(x,sy*1.02,.335)); c.hide_render=True; c.hide_viewport=False
        b=bodyo.modifiers.new('b','BOOLEAN'); b.object=c; b.operation='DIFFERENCE'; b.solver='EXACT'
        # flare
        V=[];F=[];N=40; pr=[(.385,-.10),(.385,.03),(.43,.035),(.47,-.02),(.47,-.12)]
        for i in range(N+1):
            a=math.radians(-14)+math.radians(208)*i/N
            for r,y in pr: V.append((r*math.cos(a),y*sy,r*math.sin(a)))
        for i in range(N):
            for k in range(4): q=(i*5+k,i*5+k+1,(i+1)*5+k+1,(i+1)*5+k); F.append(q)
        F+= [tuple(range(5)),tuple(N*5+k for k in range(5))[::-1]]
        add(mesh('flare',V,F),[paint2],chas,(x,sy*.945,.335))
        w=bpy.data.objects.new('w',None); S.collection.objects.link(w); w.parent=car; w.location=(x,sy*.835,WR); wheels.append((w,x,sy))
        add(mesh('tyre',*cyl(0,0,prof=[(-.125,.245),(-.125,WR-.02),(-.095,WR),(.095,WR),(.125,WR-.02),(.125,.245),(.03,.235),(-.03,.235)]+[(-.125,.245)])),[tyre],w)
        add(mesh('rimr',*cyl(.24,.0,prof=[(sy*.128,.185),(sy*.135,.235),(sy*.115,.25),(sy*.05,.25),(sy*.05,.185)])),[rim],w)
        add(mesh('disc',*cyl(.2,.0,prof=[(sy*.03,.0001),(sy*.045,.20),(sy*.02,.20)])),[body_mat('dsc',['#3A465F','#56657F','#8796AB','#B9C6D3'])],w)
        for k in range(5):
            a=2*math.pi*k/5; V=[];F=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
            for y in(.130,.07):
                for r,h in((.03,-.045),(.215,-.030),(.215,.030),(.03,.045)): V.append((r*math.cos(a)-h*math.sin(a),sy*(y-.02*(r<.1)),r*math.sin(a)+h*math.cos(a)))
            add(mesh('sp',V,F,smooth=False),[rim],w)
        add(mesh('cap',*cyl(.05,.0,prof=[(sy*.10,.05),(sy*.14,.045),(sy*.145,.0001)])),[emi('cap','#FFB52E')],w)
def box(name,x0,x1,y0,y1,z0,z1,m,bev=.02,parent=chas):
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1); 
    for v in b.verts: v.co=Vector(((x0+x1)/2+v.co.x*(x1-x0),(y0+y1)/2+v.co.y*(y1-y0),(z0+z1)/2+v.co.z*(z1-z0)))
    me=bpy.data.meshes.new(name); b.to_mesh(me); b.free(); o=add(me,[m],parent)
    if bev: d=o.modifiers.new('b','BEVEL'); d.width=bev; d.segments=3
    return o
box('cockpit',-.95,.35,-.62,.62,.70,.795,seat,.03)
for sy in(1,-1):
    box('seatb',-.86,-.70,sy*.33-.20,sy*.33+.20,.72,1.08,seat,.04); box('head',-.88,-.74,sy*.33-.11,sy*.33+.11,1.06,1.20,seat,.04)
sw=bpy.data.meshes.new('sw'); b_=bmesh.new(); bmesh.ops.create_circle(b_,cap_ends=False,segments=32,radius=.17); b_.to_mesh(sw); b_.free()
swo=add(sw,[dark]); swo.location=(.05,.33,.98); swo.rotation_euler=(0,math.radians(-62),0); swo.modifiers.new('sk','SKIN'); 
for v in swo.data.skin_vertices[0].data: v.radius=(.025,.025)
lampM=emi('lamp','#FFF6D8'); lampOff='#9FB4C4'; tail=emi('tail','#FF2E2E')
lamps=[]
for sy in(1,-1):
    box('hl',2.02,2.19,sy*.30 if sy>0 else -.58,.58 if sy>0 else -.30,.43,.51,dark,.02); lamps.append(box('hl2',2.10,2.21,.33 if sy>0 else -.55,.55 if sy>0 else -.33,.445,.50,lampM,.015))
    box('ind',1.90,2.10,sy*.68-.06,sy*.68+.06,.40,.45,emi('ind','#FF9A1F'),.015)
    box('mir',.50,.64,sy*.83-.08,sy*.83+.08,.86,.95,paint2,.035)
box('grille',2.06,2.245,-.26,.26,.42,.48,dark,.02); box('intake',2.02,2.21,-.55,.55,.28,.37,dark,.03); box('lip',1.90,2.30,-.74,.74,.215,.245,dark,.012)
box('duck',-2.04,-1.90,-.66,.66,.76,.80,dark,.015)
box('tl',-2.07,-1.96,-.66,.66,.62,.70,tail,.02); box('diff',-2.08,-1.85,-.60,.60,.27,.38,dark,.03)
for sy in(1,-1): box('sk',-.86,.88,sy*.875-.03,sy*.875+.03,.17,.245,dark,.02)
# hood scoop + louvres

beams=[]
bmat=emi('beam','#7A6FB0')
for sy in(1,-1):
    me=bpy.data.meshes.new('beam'); me.from_pydata([(2.2,sy*.36,-.012),(2.2,sy*.60,-.012),(9.5,sy*2.3,-.012),(9.5,sy*.15,-.012)],[],[(0,1,2,3)]); beams.append(add(me,[bmat],car))
smk=[]; smm=[emi('sm1','#FFF1D6'),emi('sm2','#F3C9A0')]
rs=np.random.RandomState(4)
for i in range(26):
    b_=bmesh.new(); bmesh.ops.create_icosphere(b_,subdivisions=4,radius=1); me=bpy.data.meshes.new('smk'); b_.to_mesh(me); b_.free(); o=add(me,[smm[i%2]],None); smk.append((o,rs.uniform(0,1.1),1 if i%2 else -1,rs.uniform(-.25,.25),rs.uniform(.5,1)))
# ground shadow + road
road=[emi('road','#2A2342'),emi('line','#FFF1D0'),emi('edge','#E8383D'),emi('verge','#2F7A5C')]
def quad(name,x0,x1,y0,y1,z,m,parent=None):
    me=bpy.data.meshes.new(name); me.from_pydata([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[],[(0,1,2,3)]); return add(me,[m],parent)
ground=bpy.data.objects.new('ground',None); S.collection.objects.link(ground)
quad('verge',-120,60,-60,60,-.03,road[3],None); quad('road',-120,60,-4.6,4.6,-.02,road[0],None)
kerbs=[quad('k',i*2,i*2+2,y-.35,y+.35,-.015,road[1] if i%2 else road[2],None) for y in(-4.3,4.3) for i in range(-60,30)]
dashes=[quad('d',i*4-100,i*4-98,2.0,2.16,-.014,road[1],ground) for i in range(40)]
sh=mesh('shadow',[(1.95*math.cos(a)*1.17*(1+.0),.99*math.sin(a)*(1.0),0) if 0 else (2.28*np.sign(math.cos(a))*abs(math.cos(a))**.35,-.25+1.18*np.sign(math.sin(a))*abs(math.sin(a))**.4,0) for a in np.linspace(0,2*math.pi,80,endpoint=False)],[tuple(range(80))],smooth=False,fix=False)
shadow=add(sh,[emi('shd','#15102A')],car,(0,0,-.008))
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co; cam.lens=50; cam.sensor_fit='VERTICAL'; cam.sensor_height=36
def look(pos,tgt,lens,roll=0):
    co.location=pos; d=Vector(tgt)-Vector(pos); q=d.to_track_quat('-Z','Y'); co.rotation_mode='QUATERNION'; co.rotation_quaternion=q; cam.lens=lens
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
# local time: 0 car parked; 1.2 lights + start; 1.8-3.4 revs; 3.6 launch; 4.6 driving shot; 6.6 gone
def carx(t): return 0 if t<3.55 else 0.0
def drive(t): u=max(0,t-3.55); return 9*u*u if u<1.2 else 9*1.44+21.6*(u-1.2)
def setf(t):
    lampcol=hexc('#FFF6D8') if (t>1.15 and not 1.25<t<1.32) else hexc('#6F8AA3')
    for e in lampM.node_tree.nodes:
        if e.type=='VALTORGB':
            for c in e.color_ramp.elements: c.color=lampcol
    rev=sum(math.exp(-((t-c)/w)**2)*a for c,w,a in((1.35,.12,.5),(2.1,.22,.8),(2.95,.30,1.1)))
    vib=(.004 if t>1.2 else 0)+.006*rev
    sq=ss(3.5,3.75,t)*(1-ss(4.6,5.4,t))
    chas.location=(0,0,vib*math.sin(t*150)-.012*sq); chas.rotation_euler=(.012*rev*math.sin(t*9),-.030*sq+.004*rev,0)
    d=drive(t); spin=d/WR+ (28*max(0,t-3.4)*math.exp(-max(0,t-3.4)*1.6) if t>3.4 else 0)
    for w,x,sy in wheels: w.rotation_euler=(0,(spin if x<0 else d/WR),0)
    ground.location=(-(d%4),0,0)
    for q in kerbs: q.location=(-(d%4),0,0)
    for b in beams: b.hide_render=bool(not(t>1.15 and not 1.25<t<1.32))
    for o,t0,sy,j,k in smk:
        u=t-3.42-t0*.9; vis=0<u<1.5; o.hide_render=bool(not vis)
        if vis: r=(.12+.62*k*u**.6)*(1-max(0,u-.9)/.6); o.scale=(r,r,r*.85); o.location=(-1.55-1.4*u-drive(t)*.28+(0),sy*.8+j+sy*.35*u,.12+.55*u*k)
    # camera: slow push-in, then tracking, then car leaves toward the right
    u=ss(0,3.4,t); az=math.radians(44-8*u+26*ss(3.6,5.6,t)); dist=13.6-1.5*u+.6*ss(3.6,4.8,t); h=1.55-.45*u-.25*ss(3.6,4.8,t)
    out=max(0,t-5.35); car.location=(9.5*out**2,0,0)
    look((dist*math.cos(az),dist*math.sin(az),h),(.12,0,1.18),62)
def proj(t,p):
    from bpy_extras.object_utils import world_to_camera_view
    setf(t); bpy.context.view_layer.update(); v=world_to_camera_view(S,co,car.matrix_world@Vector(p)); return (v.x*1080,(1-v.y)*1920)
if __name__=='__main__' and sys.argv[1]=='proj': print('PROJ',[proj(float(x),(1.35,0,.62)) for x in sys.argv[2].split(',')]); sys.exit()
if __name__=='__main__':
    a=sys.argv[1:]; out=a[0]; os.makedirs(out,exist_ok=True)
    fr=[int(float(x)*FPS) for x in a[2].split(',')] if a[1]=='s' else range(int(a[2]),int(a[3]),int(a[4]) if len(a)>4 else 1)
    for f in fr:
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p): continue
        setf(f/FPS); S.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p)
