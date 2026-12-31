"""PACAR poster Short: the planetary gear set (sun, 3 planets on a carrier, ring gear). Re-uses turbo.py helpers (mat, mesh, obj).
Gear axis = Blender y (camera looks along +y). Angles: rotation_euler.y = -angle so math angles (x->z) stay counter-clockwise."""
import sys, os, math, json, numpy as np
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'turbo.py')).read(); exec(src[:src.index("root=bpy.data.objects.new")])
import planet_tl as TL
from planet_tl import ss
root=bpy.data.objects.new('root',None); S.collection.objects.link(root); root.rotation_mode='XYZ'
front=bpy.data.objects.new('front',None); S.collection.objects.link(front); front.parent=root
def empty(name,parent=root):
    o=bpy.data.objects.new(name,None); S.collection.objects.link(o); o.parent=parent; return o
sunO=empty('sun'); ringO=empty('ring'); carO=empty('carrier'); plO=[empty('pl%d'%k,carO) for k in range(3)]
# colour world: cobalt / red / yellow / ivory / mint
SUN=['#6A3A00','#D98E00','#FFC93C','#FFF2B0']; PLA=['#4E0E1C','#B3202E','#F0453A','#FFA08A']; RING=['#5A4636','#B8977A','#EED9BD','#FFF7EA']
CARR=['#0B3F44','#1A8278','#4FCFB8','#CFF7EC']; COV=['#191C38','#3A4270','#8790BC','#E6E9F8']; PIN=['#2A2F55','#7A84B8','#D9DEF2','#FFFFFF']
def annulus(name,inner,outer,y0,y1,m,parent,ms=None):
    """inner/outer: lists of radius functions sampled at the same angles. inner=[(th,r)], outer=[(th,r)] same length."""
    n=len(inner); V=[]
    for (th,ri),(th2,ro) in zip(inner,outer):
        for y in(y0,y1): V.append((ri*math.cos(th),y,ri*math.sin(th)))
        for y in(y0,y1): V.append((ro*math.cos(th2),y,ro*math.sin(th2)))
    F=[]
    for i in range(n):
        a=4*i; b=4*((i+1)%n)
        F+= [(a,b,b+2,a+2),(a+1,a+3,b+3,b+1),(a,a+1,b+1,b),(a+2,b+2,b+3,a+3)]
    me=mesh(name,V,F,smooth=True,ang=30);
    for x in (ms or [m]): me.materials.append(x)
    o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.parent=parent; return o
def circ(P,r): return [(th,r) for th,_ in P]
def lathe_y(prof,n=96):
    """closed profile [(y,r)] revolved round the y axis"""
    m=len(prof); v=[]; f=[]
    for i in range(n):
        a=2*math.pi*i/n
        for y,r in prof: v.append((r*math.cos(a),y,r*math.sin(a)))
    for i in range(n):
        j=(i+1)%n
        for k in range(m): f.append((i*m+k,i*m+(k+1)%m,j*m+(k+1)%m,j*m+k))
    return v,f
GW=.30   # half width of the gears
# sun gear + input shaft (comes out to the front through the cover)
sp=TL.profile(TL.ZS); annulus('sung',circ(sp,.30),sp,-GW,GW,mat('sun',SUN),sunO)
obj('sunhub',lathe_y([(-1.75,.0001),(-1.75,.22),(-1.66,.30),(-.30,.30),(-.30,.0001)],64),mat('shaft',['#1B2B4B','#6D86AB','#D6E3EC','#FFFFFF']),sunO)
obj('shaftback',lathe_y([(.30,.0001),(.30,.24),(.9,.24),(.9,.0001)],48),mat('shaft2',['#1B2B4B','#6D86AB','#D6E3EC','#FFFFFF']),sunO)
stripe=mat('stripe',['#1A1E3A']*4)
v,f=lathe_y([(-1.45,.296),(-1.45,.305),(-.42,.305),(-.42,.296)],64); f=[q for i,q in enumerate(f) if (i//4)%16<3]; obj('shaftmark',(v,f),stripe,sunO,fix=False)
# sun face marks: three dark dots near the root so its turning reads
dotm=mat('dot',['#1A1E3A']*4); wdot=mat('wdot',['#FFF7EA']*4)
def disc(name,x,z,y,r,m,parent,n=32,h=.012):
    pr=[(y-h,.0001),(y-h,r),(y+h,r),(y+h,.0001)]; v,f=lathe_y(pr,n); v=[(a+x,b,c+z) for a,b,c in v]; return obj(name,(v,f),m,parent,smooth=False,fix=False)
for k in range(3):
    a=2*math.pi*k/3+.5; disc('sd',.66*math.cos(a),.66*math.sin(a),-GW-.005,.075,dotm,sunO)
# planets: gear with a bore, white dot near the rim
pp=TL.profile(TL.ZP); plm=mat('planet',PLA)
for k,o in enumerate(plO):
    annulus('plg%d'%k,circ(pp,.20),pp,-GW*.98,GW*.98,plm,o)
    disc('pd',.50,0,-GW-.005,.07,wdot,o)
    o.location=(TL.RC*math.cos(2*math.pi*k/3),0,TL.RC*math.sin(2*math.pi*k/3))
# carrier: plate behind the gears with three pins through the planets, output shaft to the back
cm=mat('carrier',CARR); pinm=mat('pin',PIN)
cpro=[]
for i in range(240):
    th=2*math.pi*i/240; d=min(abs(((th-2*math.pi*k/3+math.pi)%(2*math.pi))-math.pi) for k in range(3))
    cpro.append((th,1.30+.62*math.exp(-(d/.42)**2)))
annulus('cplate',circ(cpro,.26),cpro,GW+.04,GW+.20,cm,carO)
obj('cshaft',lathe_y([(GW+.2,.0001),(GW+.2,.36),(1.4,.36),(1.4,.0001)],48),cm,carO)
for k in range(3):
    a=2*math.pi*k/3; x,z=TL.RC*math.cos(a),TL.RC*math.sin(a)
    v,f=lathe_y([(-GW-.10,.0001),(-GW-.10,.17),(-GW-.04,.19),(GW+.05,.19),(GW+.05,.0001)],40); obj('pin',([(p[0]+x,p[1],p[2]+z) for p in v],f),pinm,carO)
# a red band on the carrier plate so its slow turn reads
v=[];f=[]
for i,(th,r) in enumerate(cpro):
    if (i//20)%3==0:
        b=len(v);
        for rr in(.62,.98): v.append((rr*math.cos(th),GW+.035,rr*math.sin(th)))
        if i%20!=19: v_=1
for k in range(3):
    a0=2*math.pi*k/3+math.pi/3-.28; A=np.linspace(a0,a0+.56,12); V=[];F=[]
    for th in A:
        for rr in(.70,1.05): V.append((rr*math.cos(th),GW+.03,rr*math.sin(th)))
    for i in range(len(A)-1): F.append((2*i,2*i+1,2*i+3,2*i+2))
    obj('cband',(V,F),mat('cb',['#F0453A']*4),carO,smooth=False,fix=False)
# ring gear: internal teeth inside a drum
rp=TL.profile(TL.ZR,True); rm=mat('ring',RING)
annulus('ringg',rp,circ(rp,2.95),-GW,GW,rm,ringO)
obj('drum',lathe_y([(-.46,2.80),(-.46,2.98),(.62,2.98),(.62,2.80),(.32,2.80),(.32,2.72),(-.32,2.72),(-.32,2.80)],128),rm,ringO)
for k in range(6):
    a=2*math.pi*k/6; disc('rd',2.82*math.cos(a),2.82*math.sin(a),-.47,.07,mat('rdm',['#F0453A']*4),ringO,24,.01)
# front cover (flies off): plate with bolts and a hole for the input shaft
cvm=mat('cover',COV); bm=mat('bolt',['#0D1730','#C98200','#F6C65B','#FFF0C2'])
obj('cover',lathe_y([(-.66,.34),(-.66,3.02),(-.46,3.02),(-.46,2.6),(-.52,2.5),(-.52,.62),(-.58,.50),(-.58,.34)],128),cvm,front)
obj('coverboss',lathe_y([(-.80,.31),(-.80,.62),(-.66,.70),(-.62,.31)],64),cvm,front)
for k in range(8):
    a=2*math.pi*k/8+math.pi/8; x,z=2.72*math.cos(a),2.72*math.sin(a)
    v,f=lathe_y([(-.74,.0001),(-.74,.11),(-.66,.13),(-.62,.0001)],6); obj('bolt',([(p[0]+x,p[1],p[2]+z) for p in v],f),bm,front,smooth=False)
ring_stripe=mat('cst',['#F0453A']*4)
obj('coverstripe',lathe_y([(-.667,1.55),(-.667,1.75),(-.665,1.75),(-.665,1.55)],128),ring_stripe,front,fix=False)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co
co.location=(0,-30,0); co.rotation_euler=(math.pi/2,0,0); cam.clip_end=80; OS=12.2; SY=float(os.environ.get('SY','.0'))
def back(a,b,x):
    u=min(1,max(0,(x-a)/(b-a))); c=1.4; return 1+(c+1)*(u-1)**3+c*(u-1)**2
PTS={}
def setf(t):
    op=back(.95,2.0,t)*(1-ss(17.6,18.6,t)); op=op if t>.95 else 0
    front.location=(-3.4*op,-7.0*op,-5.2*op); front.rotation_euler=(.9*op,.6*op,.35*op)
    hide=.97<op and 2.0<t<17.6
    for o in front.children: o.hide_render=bool(hide)
    s,r,c=TL.angles(t); Sa,Ra,Ca,P=TL.poses(s,r,c)
    sl=TL.slip(t); jud=.03*sl*math.sin(t*37)
    sunO.rotation_euler=(0,-Sa,0); ringO.rotation_euler=(0,-(Ra+jud),0); carO.rotation_euler=(0,-Ca,0)
    for k,o in enumerate(plO): o.rotation_euler=(0,-(P[k][1]-Ca),0)
    shake=ss(12.6,13.2,t)*(1-ss(16.9,17.5,t))
    m2,m3,fa,run=TL.modes(t)
    root.rotation_euler=(-.40+.03*math.sin(t*.45)+.004*shake*math.sin(t*43),0,.34+.05*math.sin(t*.33)+.003*shake*math.sin(t*51))
    z=.82+.04*(1-ss(0,.6,t))+.03*ss(2.2,3.0,t)*(1-ss(17.2,18.2,t)); root.scale=(z,)*3
    root.location=(-.05,0,-.2)
    cam.ortho_scale=OS; cam.shift_y=SY; bpy.context.view_layer.update()
    k=1920/OS
    def pr(v,par=root): w=par.matrix_world@Vector(v); return [540+w.x*k,960+SY*1920-w.z*k]
    # circle frame of the gear plane (front face) for 2D arrows: centre and the two in-plane unit vectors
    c0=pr((0,-GW,0)); ux=pr((1,-GW,0)); uz=pr((0,-GW,1))
    PTS[int(round(t*FPS))]=dict(c=c0,ux=[ux[0]-c0[0],ux[1]-c0[1]],uz=[uz[0]-c0[0],uz[1]-c0[1]],
        sun=pr((.55,-GW,.55),sunO), planet=pr((0,-GW,0),plO[0]), ring=pr((2.6*math.cos(2.2),-GW,2.6*math.sin(2.2))), pin=pr((0,-GW-.1,0),plO[1]),
        drum=pr((2.98*math.cos(-.6),.1,2.98*math.sin(-.6))), shaft=pr((0,-1.7,0)), cv=pr((0,-.66,0)), cvx=pr((1,-.66,0)), cvz=pr((0,-.66,1)), top=pr((0,0,3.0)), bot=pr((0,0,-3.0)))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    out=a[0]; os.makedirs(out,exist_ok=True)
    fr=[int(float(x)*FPS) for x in a[2].split(',')] if a[1]=='s' else range(int(a[2]),int(a[3]),int(a[4]) if len(a)>4 else 1)
    for f in fr:
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p): continue
        setf(f/FPS); json.dump(PTS[f],open(f'{out}/{f:04d}.json','w')); S.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p)
