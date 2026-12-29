import bpy, sys, math, numpy as np, os
from mathutils import Vector, Matrix, Euler
import bmesh
FPS=30
def hexc(h):
    h=h.lstrip('#'); return tuple(((int(h[i:i+2],16)/255)/12.92 if int(h[i:i+2],16)/255<=.04045 else ((int(h[i:i+2],16)/255+.055)/1.055)**2.4) for i in(0,2,4))+(1,)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=int(os.environ.get('SPP','8')); S.cycles.use_denoising=False
S.cycles.use_adaptive_sampling=False; S.cycles.max_bounces=0; S.cycles.transparent_max_bounces=24; S.cycles.pixel_filter_type='BLACKMAN_HARRIS'; S.cycles.filter_width=1.6
S.view_settings.view_transform='Standard'; S.render.film_transparent=True; S.render.use_persistent_data=True
S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGBA'; S.render.image_settings.compression=15
PCT=int(os.environ.get('PCT','100')); S.render.resolution_x=1080; S.render.resolution_y=1920; S.render.resolution_percentage=PCT
S.world=bpy.data.worlds.new('w')
CUT='#FF5A3C'
def mat(name,tones,cut=0,cutcol=CUT,steps=(.02,.42,.8)):
    """tones dark->light (4). cut=+1 keep y>0 (back half), -1 keep y<0 (front half)."""
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear()
    out=n.new('ShaderNodeOutputMaterial'); em=n.new('ShaderNodeEmission')
    g=n.new('ShaderNodeNewGeometry'); dot=n.new('ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'
    dot.inputs[1].default_value=Vector((-.45,-.55,.75)).normalized(); l.new(g.outputs['Normal'],dot.inputs[0])
    r=n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation='CONSTANT'; e=r.color_ramp.elements
    e[0].position=0; e[0].color=hexc(tones[0]); e[1].position=steps[0]+.0001; e[1].color=hexc(tones[1])
    for p,c in zip(steps[1:],tones[2:]): x=e.new(p); x.color=hexc(c)
    l.new(dot.outputs['Value'],r.inputs[0]); col=r.outputs[0]
    if cut:
        mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(g.outputs['Backfacing'],mx.inputs[0]); l.new(col,mx.inputs[6]); mx.inputs[7].default_value=hexc(cutcol); col=mx.outputs[2]
    l.new(col,em.inputs[0]); sh=em.outputs[0]
    if cut:
        tc=n.new('ShaderNodeTexCoord'); sp=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'],sp.inputs[0])
        c=n.new('ShaderNodeMath'); c.operation='LESS_THAN' if cut>0 else 'GREATER_THAN'; c.inputs[1].default_value=0; l.new(sp.outputs[1],c.inputs[0])
        t=n.new('ShaderNodeBsdfTransparent'); ms=n.new('ShaderNodeMixShader'); l.new(c.outputs[0],ms.inputs[0]); l.new(sh,ms.inputs[1]); l.new(t.outputs[0],ms.inputs[2]); sh=ms.outputs[0]
    l.new(sh,out.inputs[0]); return m
def mesh(name,v,f,smooth=True,fix=True,ang=40):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,p)) for p in v],[],f)
    if fix:
        b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
    if smooth:
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(ang))
    return me
def lathe(prof,n=96,a0=0,a1=2*math.pi):
    """closed profile [(x,r)] revolved round x"""
    m=len(prof); v=[]; f=[]
    for i in range(n):
        a=2*math.pi*i/n
        for x,r in prof: v.append((x,r*math.cos(a),r*math.sin(a)))
    for i in range(n):
        j=(i+1)%n
        for k in range(m): f.append((i*m+k,i*m+(k+1)%m,j*m+(k+1)%m,j*m+k))
    return v,f
def sweep(secs):
    m=len(secs[0]); v=[p for s in secs for p in s]; f=[]
    for i in range(len(secs)-1):
        for k in range(m): f.append((i*m+k,i*m+(k+1)%m,(i+1)*m+(k+1)%m,(i+1)*m+k))
    # caps for a C-shaped section: quads between outer and inner arcs
    h=m//2
    for base in(0,(len(secs)-1)*m):
        for k in range(h-1): f.append((base+k,base+k+1,base+m-2-k,base+m-1-k))
    return v,f
def csec(a,t,gap,n=48):
    A=np.linspace(gap,2*math.pi-gap,n)
    o=[((a+t)*math.cos(x),(a+t)*math.sin(x)) for x in A]; i=[(a*math.cos(x),a*math.sin(x)) for x in A[::-1]]
    return o+i
def scroll(x0,R,amin,amax,t,L,updir,n=90):
    """volute round x axis; big end at phi=0 (y=+R) with straight pipe. updir=+1: outlet up (grows with phi), -1: inlet from below (shrinks with phi)"""
    secs=[]; seq=[]
    for i in range(n+1):
        u=i/n; ph=-2*math.pi*(1-u)*.97 if updir>0 else 2*math.pi*u*.97
        w=u if updir>0 else 1-u
        a=amin+(amax-amin)*w**.8; seq.append((ph,a,None))
    pipe=[(0,amax*(1+.10*k/8),k/8*L) for k in range(1,9)]
    path=(seq+pipe) if updir>0 else ([(0,p[1],-p[2]) for p in pipe[::-1]]+seq)
    for ph,a,z in path:
        gap=math.radians(26) if z is None else math.radians(26)*max(0,1-abs(z)/(.45*L)) +1e-5
        Rc=R+a*.55-amin*.3
        s=[]
        for r,xx in csec(a,t,gap):          # section: local r points INWARD (opening to the axis)
            rad=Rc-r
            if z is None: s.append((x0+xx,rad*math.cos(ph),rad*math.sin(ph)))
            else: s.append((x0+xx,rad,z))
        secs.append(s)
    return sweep(secs), path
def obj(name,vf,m,parent=None,**k):
    me=mesh(name,vf[0],vf[1],**k); me.materials.append(m); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.parent=parent; return o
root=bpy.data.objects.new('root',None); S.collection.objects.link(root)
front=bpy.data.objects.new('front',None); S.collection.objects.link(front); front.parent=root
rotor=bpy.data.objects.new('rotor',None); S.collection.objects.link(rotor); rotor.parent=root; rotor.rotation_mode='XYZ'
ALU=['#1D4E79','#3F88B5','#8CC6DC','#E9F6F2']; IRON=['#3A1530','#7A2542','#B8434A','#F0895A']; STEEL=['#13213F','#2A3E68','#5A7299','#B9CBDD']
parts=[]
R=1.62
parts.append(('cscroll',scroll(1.18,R,.16,.47,.085,2.35,+1)[0],ALU))
parts.append(('cshroud',lathe([(3.05,1.0),(2.92,1.02),(2.9,.90),(1.75,.90),(1.42,1.42),(1.30,1.46),(1.22,1.44),(1.24,1.16),(1.36,.94),(1.62,.78),(2.0,.735),(2.75,.75),(3.05,.86)]),ALU))
parts.append(('cback',lathe([(.86,.3),(.86,1.50),(1.0,1.50),(1.0,1.12),(.95,1.08),(.95,.3)]),ALU))
parts.append(('tscroll',scroll(-1.18,R*.94,.15,.43,.11,2.35,-1)[0],IRON))
parts.append(('tshroud',lathe([(-2.75,.98),(-2.6,1.0),(-2.58,.92),(-1.8,.92),(-1.44,1.30),(-1.30,1.36),(-1.20,1.34),(-1.23,1.06),(-1.38,.86),(-1.62,.74),(-2.0,.72),(-2.75,.80)]),IRON))
parts.append(('tback',lathe([(-.98,.3),(-.98,1.02),(-1.0,1.42),(-.84,1.42),(-.84,.3)]),IRON))
parts.append(('c1',lathe([(-.90,.215),(-.90,.88),(-.62,.88),(-.55,.74),(.55,.74),(.62,.88),(.92,.88),(.92,.215),(.16,.215),(.16,.36),(.52,.36),(.52,.60),(-.52,.60),(-.52,.36),(-.16,.36),(-.16,.215)]),STEEL))
# oil feed boss (top) and drain (bottom): thick tubes along z
def ztube(x,y,z0,z1,ro,ri,n=40):
    v=[];f=[]
    pr=[(z0,ri),(z0,ro),(z1,ro),(z1,ri)]
    for i in range(n):
        a=2*math.pi*i/n
        for z,r in pr: v.append((x+r*math.cos(a),y+r*math.sin(a),z))
    for i in range(n):
        j=(i+1)%n
        for k in range(4): f.append((i*4+k,i*4+(k+1)%4,j*4+(k+1)%4,j*4+k))
    return v,f
parts.append(('oilin',ztube(0,0,.34,1.25,.17,.075),STEEL)); parts.append(('oilnut',ztube(0,0,.95,1.12,.27,.10,6),STEEL))
parts.append(('oilout',ztube(0,0,-1.3,-.70,.30,.19),STEEL))
for n,vf,t in parts:
    obj(n+'_b',vf,mat(n+'b',t,+1),root); obj(n+'_f',vf,mat(n+'f',t,-1),front)
bm=mat('bolt',['#0D1730','#C98200','#F6C65B','#FFF0C2'])
# rotor
GOLD=['#8A3B12','#D9791E','#FFC24A','#FFF3C4']; WH=['#24456E','#7FB4D6','#DDF1F6','#FFFFFF']; HOT=['#5A1230','#C8323A','#FF8A3C','#FFE08A']
obj('shaft',lathe([(-1.75,.0001),(-1.75,.12),(1.95,.12),(1.95,.0001)],48),mat('shaft',['#1B2B4B','#6D86AB','#D6E3EC','#FFFFFF']),rotor)
stripe=mat('stripe',['#FF5A3C']*4)
v,f=lathe([(-.52,.119),(-.52,.127),(.52,.127),(.52,.119)],48); f=[q for i,q in enumerate(f) if (i//4)%24<5]; obj('shaftmark',(v,f),stripe,rotor,fix=False)
brg=mat('brg',GOLD)
bears=[obj('bear',lathe([(x-.13,.128),(x-.13,.21),(x+.13,.21),(x+.13,.128)],48),mat('brgb',GOLD,+1,'#FFB52E'),root) for x in(-.33,.33)]
nut=obj('nut',lathe([(1.9,.0001),(1.9,.17),(2.12,.15),(2.2,.0001)],6),bm,rotor,smooth=False)
def wheel(x0,sgn,Rin,Rout,hub0,depth,nb,wrap,m,mh,split=True,name='w'):
    """x0 = back plate, blades grow away from the centre housing (direction sgn). Rin = tip radius at the open end."""
    N=18; prof=[(x0,.0001),(x0,Rout*.985),(x0+sgn*.045,Rout*.985)]
    hub=[]
    for i in range(N+1):
        s=i/N; r=Rout*.98-(Rout*.98-hub0)*math.sin(s*math.pi/2)**.75; x=x0+sgn*(.05+depth*(1-math.cos(s*math.pi/2))**.9); hub.append((x,r)); prof.append((x,r))
    prof+= [(x0+sgn*(depth+.12),hub0*.8),(x0+sgn*(depth+.12),.0001)]
    obj(name+'hub',lathe(prof,72),mh,rotor)
    for b in range(nb*(2 if split else 1)):
        half=split and b%2; th0=2*math.pi*b/(nb*(2 if split else 1)); V=[];F=[]; M=int(N*(.62 if half else 1)); K=7
        for i in range(M+1):
            s=i/N; hx,hr=hub[i]
            tr=Rout-(Rout-Rin)*min(1,s*1.25)**.9; tx=x0+sgn*(.05+.13+ (depth-.13)*s**1.25)
            th=th0+wrap*s**1.7
            for k in range(K+1):
                u=k/K; r=hr+(tr-hr)*u; x=hx+(tx-hx)*u; t=th+.10*wrap*u*s; V.append((x,r*math.cos(t),r*math.sin(t)))
        for i in range(M):
            for k in range(K): a=i*(K+1)+k; F.append((a,a+1,a+K+2,a+K+1))
        o=obj(name+'bl',(V,F),m,rotor); md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.035; md.offset=0
wheel(1.02,+1,.70,1.10,.26,.92,6,-.95,mat('cw',WH),mat('cwh',['#24456E','#5B97C0','#A9D6E8','#F2FBFB']),name='cw')
wheel(-1.02,-1,.68,1.0,.27,.85,10,-.55,mat('tw',HOT),mat('twh',['#5A1230','#A3263C','#E8573A','#FFB45C']),False,'tw')
# flows
def curve_pts(kind):
    P=[]
    if kind=='ex':
        for z in np.linspace(-3.3,0,30): P.append((-1.18,1.62*.94+.2,z))
        for u in np.linspace(0,1,120):
            ph=2*math.pi*.85*u; r=1.72-.2*u if u<.55 else 1.61-(u-.55)/.45*.75; x=-1.18-.0*u; P.append((x,r*math.cos(ph),r*math.sin(ph)))
        ph0=2*math.pi*.85
        for u in np.linspace(0,1,70)[1:]:
            ph=ph0+2.2*u; r=.86-.42*u**.5; P.append((-1.18-.5*u-2.3*u**2,r*math.cos(ph),r*math.sin(ph)))
    else:
        for u in np.linspace(0,1,70):
            ph=-5.2-2.0*(1-u); r=.42+.10*u; P.append((4.1-2.35*u,r*math.cos(ph),r*math.sin(ph)))
        for u in np.linspace(0,1,40)[1:]:
            ph=-5.2+1.2*u; r=.52+.75*u**1.3; P.append((1.75-.62*u**.6,r*math.cos(ph),r*math.sin(ph)))
        for u in np.linspace(0,1,80)[1:]:
            ph=-4.0+4.0*u; r=1.27+.55*min(1,u*2); P.append((1.13+.05*u,r*math.cos(ph),r*math.sin(ph)))
        for z in np.linspace(0,3.3,40)[1:]: P.append((1.18,1.82,z))
    P=np.array(P); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return P,d
def dash_mesh():
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3,radius=1); me=bpy.data.meshes.new('dash'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return me
FL={}
def flow(kind,cols,n,rad,off):
    P,d=curve_pts(kind); L=[]; ms=[mat(kind+str(i),[c]*4) for i,c in enumerate(cols)]
    for j in range(n):
        me=dash_mesh(); me.materials.append(ms[j%len(ms)]); o=bpy.data.objects.new(kind,me); S.collection.objects.link(o); o.parent=root; o.rotation_mode='QUATERNION'; L.append(o)
    FL[kind]=dict(P=P,d=d,o=L,rad=rad,off=np.random.RandomState(off).uniform(-1,1,(n,3)))
flow('ex',['#FF3B2F','#FF7A1A','#FFD23F'],92,.062,1); flow('air',['#18B7E8','#7FE3F5','#FFFFFF'],88,.06,2)
oilm=mat('oil',['#C98200','#FFB400','#FFD54A','#FFF2B0']); oil=[]
for j in range(16):
    me=dash_mesh(); me.materials.append(oilm); o=bpy.data.objects.new('oil',me); S.collection.objects.link(o); o.parent=root; oil.append(o)
def set_flow(kind,phase,vis):
    F=FL[kind]; n=len(F['o']); T=F['d'][-1]
    for j,o in enumerate(F['o']):
        s=((j+.37*(j%3))/n*T+phase)%T; p=np.array([np.interp(s,F['d'],F['P'][:,k]) for k in range(3)]); q=np.array([np.interp(min(T,s+.06),F['d'],F['P'][:,k]) for k in range(3)])
        t=q-p; t=Vector(t if np.linalg.norm(t)>1e-6 else (0,0,1)); o.location=Vector(p+F['off'][j]*.17); o.rotation_quaternion=t.to_track_quat('X','Z')
        e=min(1,s/.5,(T-s)/.5)*vis; r=F['rad']*e; o.scale=(max(1e-4,r*4.6),max(1e-4,r),max(1e-4,r)); o.hide_render=bool(e<.02)
def set_oil(phase,vis):
    for j,o in enumerate(oil):
        s=(j/len(oil)+phase)%1; side=-1 if j%2 else 1
        if s<.4: p=(0,-.0,1.5-1.13*s/.4)
        elif s<.7: u=(s-.4)/.3; p=(side*.42*math.sin(u*math.pi),-.24,.34-.68*u)
        else: u=(s-.7)/.3; p=(0,-.05,-.34-1.1*u)
        o.location=p; r=.062*vis*(1 if .02<s<.97 else .3); o.scale=(max(r,1e-4),max(r,1e-4),max(r*1.35,1e-4)); o.hide_render=bool(vis<.02)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co
co.location=(0,-20,0); co.rotation_euler=(math.pi/2,0,0); cam.clip_end=60
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
def back(a,b,x):
    u=min(1,max(0,(x-a)/(b-a))); c=1.4; return 1+(c+1)*(u-1)**3+c*(u-1)**2
# timeline (seconds): 0 whole, .75 slice, 1.0-1.9 open, 2-7 exhaust, 7-12 air, 12-18 failure, 18-19.4 close
PTS={}
def spin_at(t):
    # integral of angular speed (rad per s)
    def w(x): return 1.2+ (10*ss(2.2,5,x)+8*ss(6.6,10,x))*(1-.72*ss(12.2,13.6,x))*(1-ss(16.4,18.2,x))
    n=max(1,int(t*60)); return sum(w((i+.5)*t/n) for i in range(n))*t/n
def setf(t):
    op=back(.95,2.0,t)*(1-ss(17.9,18.7,t)); op=op if t>.95 else 0
    front.location=(-.4*op,-3.4*op,-4.9*op); front.rotation_euler=(1.0*op,-.35*op,.25*op)
    hide=.97<op and 2.0<t<17.9
    for o in front.children: o.hide_render=bool(hide)
    yaw=-.30-.16*math.sin(t*.42)+ .55*ss(2.2,3.6,t)*(1-ss(6.4,7.6,t)) -.42*ss(6.6,8,t)*(1-ss(11.4,12.4,t)); pit=.24+.05*math.sin(t*.6)
    z=1+.10*(1-ss(0,.5,t))+.16*ss(2.4,4,t)*(1-ss(6.2,7.2,t))+.16*ss(7,8.6,t)*(1-ss(11,12.2,t))+.34*ss(12.2,13.6,t)*(1-ss(16.8,18,t))
    fx=-.75*ss(2.4,4,t)*(1-ss(6.2,7.2,t))+.75*ss(7,8.6,t)*(1-ss(11,12.2,t))
    shake=ss(12.6,14.4,t)*(1-ss(16.6,17.6,t))
    root.rotation_euler=(pit+.012*shake*math.sin(t*61),-.34+0.07*math.sin(t*.5)+.010*shake*math.sin(t*53),yaw)
    root.scale=(z,)*3
    root.location=(-fx*z+.03*shake*math.sin(t*71),0,.02*shake*math.sin(t*83))
    a=spin_at(t); rotor.rotation_euler=(a,0,0); 
    wob=.075*shake; rotor.rotation_euler=(a,wob*math.sin(t*23),wob*math.cos(t*23)); rotor.location=(0,.045*shake*math.sin(t*23),.045*shake*math.cos(t*23))
    set_flow('ex',t*4.2,ss(2.1,3.0,t)*(1-.75*ss(12.4,13.4,t))*(1-ss(16.8,17.5,t))); set_flow('air',t*4.6,ss(6.7,7.8,t)*(1-.8*ss(12.4,13.4,t))*(1-ss(16.8,17.5,t)))
    set_oil(t*.55 if t<13 else 13*.55,ss(2.0,2.6,t)*(1-ss(12.3,13.2,t)))
    cam.ortho_scale=12.3; cam.shift_y=.088
    bpy.context.view_layer.update()
    k=1920/cam.ortho_scale; PTS[int(round(t*FPS))]={n:[540+(root.matrix_world@Vector(p)).x*k,960+.088*1920-(root.matrix_world@Vector(p)).z*k] for n,p in dict(turb=(-1.9,-.5,-.3),comp=(1.75,-.75,.2),shaft=(0,-.13,0),oil=(0,-.1,1.2),out=(-2.9,0,0),low=(-1.18,0,-1.9)).items()}
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    out=a[0]; os.makedirs(out,exist_ok=True)
    if a[1]=='s': fr=[int(float(x)*FPS) for x in a[2].split(',')]
    else: fr=range(int(a[2]),int(a[3]),int(a[4]) if len(a)>4 else 1)
    for f in fr:
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p): continue
        setf(f/FPS); import json; json.dump(PTS[f],open(f'{out}/{f:04d}.json','w')); S.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p)
