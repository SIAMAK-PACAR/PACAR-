"""PACAR poster Short: the blow-off valve (piston type) on the charge pipe, throttle plate and reference hose. Re-uses turbo.py helpers.
Valve axis = Blender z, charge pipe along x, cut plane y=0 (camera looks along +y)."""
import sys, os, math, json, numpy as np
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'turbo.py')).read(); exec(src[:src.index("root=bpy.data.objects.new")])
import bov_tl as TL
from bov_tl import ss
root=bpy.data.objects.new('root',None); S.collection.objects.link(root); root.rotation_mode='XYZ'
front=bpy.data.objects.new('front',None); S.collection.objects.link(front); front.parent=root
def empty(name,parent=root):
    o=bpy.data.objects.new(name,None); S.collection.objects.link(o); o.parent=parent; return o
# colour world: peach background, deep purple / turquoise / magenta / butter
HOUS=['#0A3A44','#117F86','#3FCFC4','#D6FBF3']; PIPE=['#1C1030','#3B2666','#6F57A8','#BBAAE8']; PIST=['#5A0F2E','#B0245A','#F0457E','#FFB3CA']
SPR=['#7A4A00','#D99400','#FFD23F','#FFF3B0']; TB=['#12304A','#24658C','#5FB0D6','#DDF3FF']; PLATE=['#5A5A6E','#B9B9CC','#F4F4FA','#FFFFFF']
HOSE=['#140A24','#2A1846','#4A3275','#7A63A8']; SEAL=['#0E0A18','#1E1630','#2E2446','#4A3C66']
CUTC='#FF4A3A'
def lathe_z(prof,n=96,x0=0,z0=0):
    """closed profile [(z,r)] revolved round a vertical axis at (x0,0)"""
    m=len(prof); v=[]; f=[]
    for i in range(n):
        a=2*math.pi*i/n
        for z,r in prof: v.append((x0+r*math.cos(a),r*math.sin(a),z0+z))
    for i in range(n):
        j=(i+1)%n
        for k in range(m): f.append((i*m+k,i*m+(k+1)%m,j*m+(k+1)%m,j*m+k))
    return v,f
def lathe_xz(prof,z0,n=96):
    v,f=lathe(prof,n); return [(a,b,c+z0) for a,b,c in v],f
def cutter(name,vf):
    me=mesh(name,vf[0],vf[1],smooth=False); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.hide_render=True; o.hide_viewport=True; return o
def both(name,vf,tones,cuts=(),cutcol=CUTC,front_too=True,smooth=True):
    """back half on root, front half on 'front'; cuts = boolean cutter objects"""
    out=[]
    for sgn,par in((+1,root),(-1,front)):
        if sgn<0 and not front_too: continue
        o=obj(name+('b' if sgn>0 else 'f'),vf,mat(name+str(sgn),tones,sgn,cutcol),par,smooth=smooth)
        for c in cuts:
            b=o.modifiers.new('b','BOOLEAN'); b.object=c; b.operation='DIFFERENCE'; b.solver='EXACT'
        out.append(o)
    return out
# ---- charge pipe with a hole under the valve and one for the hose barb
PR,PW=.52,.075
hole=cutter('hole',lathe_z([(-.1,.0001),(-.1,.29),(1.0,.29),(1.0,.0001)],48))
hole2=cutter('hole2',lathe_z([(0,.0001),(0,.06),(1.0,.06),(1.0,.0001)],24,x0=2.25))
both('pipe',lathe([(-3.35,PR-PW),(-3.35,PR),(2.85,PR),(2.85,PR-PW)],96),PIPE,[hole,hole2])
# pipe end rings (hose clamps) for scale
for x in(-2.7,2.45):
    both('clamp',lathe([(x-.09,PR-.01),(x-.09,PR+.045),(x+.09,PR+.045),(x+.09,PR-.01)],96),SEAL)
# throttle body collar + butterfly plate
TX=1.55
both('tbody',lathe([(TX-.32,PR-.03),(TX-.32,PR+.13),(TX+.32,PR+.13),(TX+.32,PR-.03)],96),TB)
plateO=empty('plate'); plateO.location=(TX,0,0); plateO.rotation_mode='XYZ'
obj('plateb',lathe([(-.03,.0001),(-.03,PR-PW-.012),(.03,PR-PW-.012),(.03,.0001)],64),mat('plate',PLATE,+1,'#FF4A3A'),plateO)
obj('tshaft',lathe([(-.06,.0001),(-.06,.0001)],8),mat('x',PLATE),plateO)
# ---- valve: inlet tube, housing with side outlet hole, cap with hose barb, outlet trumpet
ZO=1.0
ohole=cutter('ohole',lathe_xz([(-1.0,.0001),(-1.0,.205),(-.2,.205),(-.2,.0001)],ZO,48))
both('inlet',lathe_z([(.30,.28),(.30,.345),(1.25,.345),(1.27,.325),(1.27,.28)],96),HOUS)
both('hous',lathe_z([(.70,.33),(.70,.74),(2.42,.74),(2.42,.84),(2.56,.84),(2.56,.62),(.84,.62),(.84,.33)],128),HOUS,[ohole])
both('cap',lathe_z([(2.56,.045),(2.56,.845),(2.80,.845),(2.80,.14),(3.00,.14),(3.04,.175),(3.10,.10),(3.10,.045)],128),HOUS)
both('trumpet',lathe_xz([(-.66,.205),(-.66,.27),(-1.28,.30),(-1.50,.42),(-1.58,.42),(-1.58,.36),(-1.36,.25),(-.9,.205)],ZO,96),HOUS)
# bolts on the cap flange (only small heads, both halves)
bm=mat('bolt',['#0D1730','#C98200','#F6C65B','#FFF0C2'])
for k in range(6):
    a=2*math.pi*k/6+math.pi/6; x,yy=.79*math.cos(a),.79*math.sin(a)
    v,f=lathe_z([(2.80,.0001),(2.80,.06),(2.86,.055),(2.88,.0001)],6); o=obj('bolt',([(p[0]+x,p[1]+yy,p[2]) for p in v],f),bm,root if yy>0 else front,smooth=False)
# ---- piston (cup, seal ring, soft seat ring) and spring: back halves only (hidden by the front housing before the slice)
pistO=empty('piston')
obj('pist',lathe_z([(0,.0001),(0,.585),(.36,.585),(.36,.44),(.29,.44),(.29,.0001)],96),mat('pist',PIST,+1,'#FFD6E2'),pistO)
obj('oring',lathe_z([(.11,.55),(.11,.6),(.17,.6),(.17,.55)],96),mat('oring',SEAL,+1,'#3A2E55'),pistO)
obj('seat',lathe_z([(-.02,.27),(-.02,.40),(.01,.40),(.01,.27)],96),mat('seatm',SEAL,+1,'#3A2E55'),pistO)
Z0=1.27; LIFT=.42; WIRE=.048; COILR=.34; NC=6.0
springm=mat('spring',SPR,+1,'#FF4A3A')
NS,NR=360,12
def spring_pts(zb,zt):
    V=[]
    for i in range(NS+1):
        u=i/NS; th=2*math.pi*NC*u; z=zb+WIRE+(zt-zb-2*WIRE)*u
        c=Vector((COILR*math.cos(th),COILR*math.sin(th),z)); tng=Vector((-math.sin(th)*COILR*2*math.pi*NC,math.cos(th)*COILR*2*math.pi*NC,(zt-zb))).normalized()
        nrm=Vector((math.cos(th),math.sin(th),0)); bn=tng.cross(nrm)
        for k in range(NR):
            a=2*math.pi*k/NR; V.append(tuple(c+WIRE*(math.cos(a)*nrm+math.sin(a)*bn)))
    return V
SF=[(i*NR+k,i*NR+(k+1)%NR,(i+1)*NR+(k+1)%NR,(i+1)*NR+k) for i in range(NS) for k in range(NR)]
sme=bpy.data.meshes.new('spring'); sme.from_pydata(spring_pts(Z0+.29,2.56),[],SF); sme.polygons.foreach_set('use_smooth',[True]*len(sme.polygons)); sme.materials.append(springm)
springO=bpy.data.objects.new('spring',sme); S.collection.objects.link(springO); springO.parent=root
def set_spring(zb):
    P=np.array(spring_pts(zb,2.56),dtype=np.float32).ravel(); sme.vertices.foreach_set('co',P); sme.update()
# ---- reference hose: from the cap barb over to the manifold side after the throttle
HP=[]
for u in np.linspace(0,1,14): HP.append((0,0,3.05+.35*u))
for u in np.linspace(0,1,40)[1:]:
    a=math.pi*(1-u); HP.append((1.125-1.125*math.cos(math.pi*u),0,3.40+.55*math.sin(math.pi*u)))
for u in np.linspace(0,1,30)[1:]: HP.append((2.25,0,3.40-(3.40-.66)*u))
HP=np.array(HP)
def tube(P,r,n=16):
    V=[];F=[]
    for i,p in enumerate(P):
        t=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; t=Vector(t).normalized(); a=Vector((0,1,0)); b=t.cross(a).normalized(); a=b.cross(t)
        for k in range(n):
            q=2*math.pi*k/n; V.append(tuple(Vector(p)+r*(math.cos(q)*a+math.sin(q)*b)))
    for i in range(len(P)-1):
        for k in range(n): F.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    return V,F
obj('hose',tube(HP,.085),mat('hose',HOSE),root)
obj('barb',lathe_z([(.45,.0001),(.45,.10),(.80,.10),(.80,.0001)],24,x0=2.25),mat('barbm',HOUS),root)
for z in(3.0,.78):
    obj('hclamp',lathe_z([(z-.05,.0001),(z-.05,.11),(z+.05,.11),(z+.05,.0001)],24,x0=(0 if z>2 else 2.25)),mat('hcl',SPR),root)
# ---- flows (bright dots)
def dash_mesh():
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=2,radius=1); me=bpy.data.meshes.new('dash'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return me
def path_arr(P):
    P=np.array(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return P,d
PATHS={}
PATHS['boost']=path_arr([(x,0,0) for x in np.linspace(-3.7,3.1,40)])
vp=[(x,0,.05) for x in np.linspace(-3.7,-.35,20)]+[(-.25+.25*math.sin(u*math.pi/2),0,.05+.9*u) for u in np.linspace(0,1,10)[1:]]
vp+=[(-.2*math.sin(u*math.pi),0,.95+.40*u) for u in np.linspace(0,1,8)[1:]]
vp+=[(-.05-.40*u,0,1.35-.32*u) for u in np.linspace(0,1,8)[1:]]+[(x,0,ZO) for x in np.linspace(-.5,-1.6,12)[1:]]+[(-1.6-1.1*u,0,ZO+.45*u*u) for u in np.linspace(0,1,10)[1:]]
PATHS['vent']=path_arr(vp)
PATHS['vac']=path_arr([(p[0],-.13,p[2]) for p in HP]+[(2.25,-.13,.35)])
FL={}
def flow(kind,cols,n,rad,spread,seed):
    P,d=PATHS[kind]; L=[]; ms=[mat(kind+str(i),[c]*4) for i,c in enumerate(cols)]
    for j in range(n):
        me=dash_mesh(); me.materials.append(ms[j%len(ms)]); o=bpy.data.objects.new(kind,me); S.collection.objects.link(o); o.parent=root; o.rotation_mode='QUATERNION'; L.append(o)
    FL[kind]=dict(P=P,d=d,o=L,rad=rad,off=np.random.RandomState(seed).uniform(-1,1,(n,3))*np.array(spread))
def set_flow(kind,phase,vis,tail=.5):
    F=FL[kind]; n=len(F['o']); T=F['d'][-1]
    for j,o in enumerate(F['o']):
        s=((j+.37*(j%3))/n*T+phase)%T; p=np.array([np.interp(s,F['d'],F['P'][:,k]) for k in range(3)]); q=np.array([np.interp(min(T,s+.06),F['d'],F['P'][:,k]) for k in range(3)])
        t=q-p; t=Vector(t if np.linalg.norm(t)>1e-6 else (0,0,1)); o.location=Vector(p+F['off'][j]); o.rotation_quaternion=t.to_track_quat('X','Z')
        e=min(1,s/tail,(T-s)/tail)*vis; r=F['rad']*e; o.scale=(max(1e-4,r*4.2),max(1e-4,r),max(1e-4,r)); o.hide_render=bool(e<.02)
flow('boost',['#18B7E8','#7FE3F5','#FFFFFF'],52,.045,(0,.30,.30),1)
flow('vent',['#FFE27A','#FFFFFF','#FFB13B'],60,.062,(0,.10,.10),2)
flow('vac',['#FF2E8A','#FFFFFF'],22,.055,(0,0,0),3)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co
co.location=(0,-30,0); co.rotation_euler=(math.pi/2,0,0); cam.clip_end=80; OS=11.6; SY=float(os.environ.get('SY','.02'))
def back(a,b,x):
    u=min(1,max(0,(x-a)/(b-a))); c=1.4; return 1+(c+1)*(u-1)**3+c*(u-1)**2
PTS={}
_ph={'boost':0.,'vent':0.,'vac':0.,'tt':0.}
def phases(t):
    """integrated flow positions (speed follows the physics)"""
    n=max(1,int(t*60)); pb=pv=pc=0.
    for i in range(n):
        x=(i+.5)*t/n; dt=t/n
        pb+=dt*(1.2+5.0*TL.thr(x)*min(1,TL.boost(x)+.25)*TL.run(x)); pv+=dt*(1.0+6.5*TL.vent(x)); pc+=dt*1.6
    return pb,pv,pc
def setf(t):
    op=back(.95,1.9,t)*(1-ss(17.6,18.6,t)); op=op if t>.95 else 0
    front.location=(0,-4.0*op,-6.0*op*op); front.rotation_euler=(-1.1*op,0,.12*op)
    hide=.97<op and 2.0<t<17.6
    for o in front.children: o.hide_render=bool(hide)
    th=TL.thr(t); plateO.rotation_euler=(0,-(0.16+th*(math.pi/2-.22)),0)
    li=TL.lift(t); pistO.location=(0,0,Z0+LIFT*li); set_spring(Z0+LIFT*li+.29)
    shake=.0
    yaw=-.42+.05*math.sin(t*.35); pit=.20+.03*math.sin(t*.5)
    root.rotation_euler=(pit,0,yaw)
    z=1.0+.05*(1-ss(0,.6,t))+.03*ss(2.2,3.0,t)*(1-ss(17.2,18.2,t)); root.scale=(z,)*3
    root.location=(.18,0,-1.75*z)
    pb,pv,pc=phases(t); r=TL.run(t)
    set_flow('boost',pb,ss(2.1,2.8,t)*max(.15,TL.thr(t))*min(1,TL.boost(t)*1.6+.35)*(1-ss(17.4,17.8,t)))
    set_flow('vent',pv,TL.vent(t)*r,.35)
    set_flow('vac',pc,TL.vac(t)*ss(2.0,2.5,t),.3)
    cam.ortho_scale=OS; cam.shift_y=SY; bpy.context.view_layer.update()
    k=1920/OS
    def pr(v,par=root): w=par.matrix_world@Vector(v); return [540+w.x*k,960+SY*1920-w.z*k]
    PTS[int(round(t*FPS))]=dict(piston=pr((-.35,0,.2),pistO),spring=pr((-.30,0,2.2)),hose=pr(tuple(HP[40])),plate=pr((TX,0,0)),outlet=pr((-1.58,0,ZO+.25)),
        mouth=pr((-1.6,0,ZO)),pipeL=pr((-3.35,0,0)),pipeR=pr((2.85,0,0)),under=pr((0,0,.9)),ptop=pr((0,0,Z0+LIFT*li+.36)),
        top=pr((0,0,3.45)),bot=pr((0,0,-.55)),capL=pr((-.84,0,2.8)),capR=pr((.84,0,2.8)),base=pr((0,0,.6)),tb=pr((TX,0,.66)))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    out=a[0]; os.makedirs(out,exist_ok=True)
    fr=[int(float(x)*FPS) for x in a[2].split(',')] if a[1]=='s' else range(int(a[2]),int(a[3]),int(a[4]) if len(a)>4 else 1)
    for f in fr:
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p): continue
        setf(f/FPS); json.dump(PTS[f],open(f'{out}/{f:04d}.json','w')); S.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p)
