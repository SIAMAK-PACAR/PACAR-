"""PACAR poster Short: the diesel particulate filter (wall-flow DPF). Re-uses turbo.py helpers (mat, mesh, lathe, obj)."""
import sys, os, math, json, numpy as np
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'turbo.py')).read(); exec(src[:src.index("root=bpy.data.objects.new")])
from dpf_tl import soot, hot, flowspeed, ss
root=bpy.data.objects.new('root',None); S.collection.objects.link(root); root.rotation_mode='XYZ'
front=bpy.data.objects.new('front',None); S.collection.objects.link(front); front.parent=root
# colour world: lilac / plum / teal / amber
CAN=['#2A1846','#5A3A8E','#9E86CF','#EDE3FA']; PIPE=['#24163C','#4B3478','#8670B8','#D6CCF0']; CER=['#7A5A3A','#C29A6E','#EBCFA6','#FFF4E2']
PLUG=['#7A3A08','#D9731A','#FFAE3C','#FFE0A0']; CUTC='#FF8A3C'
R=1.32; RM=1.22; L0=-1.95; L1=1.95
prof=[(-3.7,.36),(-2.95,.36),(-2.25,R),(2.25,R),(2.95,.36),(3.7,.36),(3.7,.29),(2.95,.29),(2.20,R-.08),(-2.20,R-.08),(-2.95,.29),(-3.7,.29)]
obj('can_b',lathe(prof,96),mat('canb',CAN,+1,CUTC),root); obj('can_f',lathe(prof,96),mat('canf',CAN,-1,CUTC),front)
for x0 in(-3.7,3.5):
    pf=[(x0,.29),(x0,.46),(x0+.2,.46),(x0+.2,.29)]; obj('flange_b',lathe(pf,48),mat('flb',PIPE,+1,CUTC),root); obj('flange_f',lathe(pf,48),mat('flf',PIPE,-1,CUTC),front)
# monolith front half (falls away whole)
obj('mono_f',lathe([(L0,.0001),(L0,RM),(L1,RM),(L1,.0001)],96),mat('monof',CER,-1,'#8A6A4A'),front)
# monolith back half: wall plates seen face-on in the cut, channels between them
NC=10; HC=2*RM/NC; WT=.045
def box(name,x0,x1,y0,y1,z0,z1,m,parent=root,bev=0):
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1)
    for v in b.verts: v.co=Vector(((x0+x1)/2+v.co.x*(x1-x0),(y0+y1)/2+v.co.y*(y1-y0),(z0+z1)/2+v.co.z*(z1-z0)))
    me=bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(m); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.parent=parent
    if bev: d=o.modifiers.new('b','BEVEL'); d.width=bev; d.segments=2
    return o
wm=mat('wall',CER); pm=mat('plug',PLUG)
inm=mat('chin',['#8C7A6A','#A8927E','#BBA48E','#CDB79F']); outm=mat('chout',['#3E3360','#55488A','#6A5CA6','#8577C2'])
def zc(i): return -RM+HC*(i+.5)
def depth(z): return math.sqrt(max(0,RM*RM-z*z))
for i in range(NC+1):
    z=-RM+HC*i; d=depth(z if abs(z)<RM else RM*.999)
    if d>.05: box('wall',L0,L1,0,max(.05,d),z-WT/2,z+WT/2,wm)
for i in range(NC):
    z=zc(i); d=max(.05,depth(abs(z)+HC/2))
    box('back',L0,L1,.55,.56,z-HC/2,z+HC/2,inm if i%2==0 else outm)
    # inlet channels (even) closed at the outlet end, outlet channels (odd) closed at the inlet end
    x0,x1=(L1-.2,L1) if i%2==0 else (L0,L0+.2)
    box('plug',x0,x1,0,.55,z-HC/2+WT/2,z+HC/2-WT/2,pm)
# skin of the back half
v=[];f=[];n=64; pr=[(L0,RM),(L1,RM),(L1,RM+.06),(L0,RM+.06)]
for k in range(n+1):
    a=-math.pi/2+math.pi*k/n
    for x,r in pr: v.append((x,r*math.cos(a),r*math.sin(a)))
for k in range(n):
    for j in range(4): f.append((k*4+j,k*4+(j+1)%4,(k+1)*4+(j+1)%4,(k+1)*4+j))
obj('skin',(v,f),wm,root)
# soot layers on the walls of the inlet channels (grow, glow, burn away)
sootm=mat('soot',['#0B0A10','#16141E','#24212E','#3A3546']); sl=[]
for i in range(0,NC,2):
    z=zc(i)
    for sg in(-1,1):
        o=box('soot',L0+.05,L1-.2,0,.5,-.5,.5,sootm); o['z']=z+sg*(HC/2-WT/2); o['sg']=sg; sl.append(o)
def set_soot(th,glow):
    c=[hexc('#0B0A10'),hexc('#16141E'),hexc('#24212E'),hexc('#3A3546')]; g=[hexc('#8A1E10'),hexc('#E2481A'),hexc('#FF9A2E'),hexc('#FFE08A')]
    for e in sootm.node_tree.nodes:
        if e.type=='VALTORGB':
            for k,el in enumerate(e.color_ramp.elements): el.color=tuple(c[k][j]*(1-glow)+g[k][j]*glow for j in range(4))
    for o in sl:
        t_=max(1e-4,th); o.scale=(1,1,t_); o.location=(0,.0,o['z']-o['sg']*t_/2-o['sg']*0)
        o.hide_render=bool(th<.004)
# gas dots: dirty (grey/orange) before the wall, clean (white/teal) after it
def dash_mesh():
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=2,radius=1); me=bpy.data.meshes.new('dash'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return me
dm=[mat('g1',['#6E6470']*4),mat('g2',['#9A8C90']*4),mat('g3',['#FF8A3C']*4)]; cm=[mat('c1',['#FFFFFF']*4),mat('c2',['#7FF0E0']*4),mat('c3',['#BDFBF2']*4)]
rs=np.random.RandomState(7); NP=84; PART=[]
for j in range(NP):
    ch=2*rs.randint(0,NC//2); up=1 if (ch==0 or (ch<NC-1 and rs.rand()<.5)) else -1; xc=rs.uniform(-1.4,1.5)
    a=bpy.data.objects.new('gd',dash_mesh()); a.data.materials.append(dm[j%3]); S.collection.objects.link(a); a.parent=root; a.rotation_mode='QUATERNION'
    b=bpy.data.objects.new('gc',dash_mesh()); b.data.materials.append(cm[j%3]); S.collection.objects.link(b); b.parent=root; b.rotation_mode='QUATERNION'
    zi=zc(ch); zo=zc(ch+up); yy=rs.uniform(-.08,.06)
    P=[(-4.2,yy*.5,rs.uniform(-.15,.15)),(-3.3,yy*.5,rs.uniform(-.18,.18)*1.2),(-2.6,yy,zi*.55),(L0-.15,yy,zi),(xc,yy,zi),(xc+.06,yy,(zi+zo)/2),(xc+.12,yy,zo),(L1+.15,yy,zo),(2.6,yy,zo*.55),(3.3,yy*.5,rs.uniform(-.18,.18)),(4.2,yy*.5,rs.uniform(-.15,.15))]
    P=np.array(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    PART.append(dict(a=a,b=b,P=P,d=d,cross=d[5],off=rs.uniform(0,1)))
def set_gas(phase,vis,trap):
    for j,p in enumerate(PART):
        T=p['d'][-1]; s=((p['off']*T)+phase)%T
        pos=np.array([np.interp(s,p['d'],p['P'][:,k]) for k in range(3)]); q=np.array([np.interp(min(T,s+.05),p['d'],p['P'][:,k]) for k in range(3)])
        tv=Vector(q-pos) if np.linalg.norm(q-pos)>1e-6 else Vector((1,0,0))
        e=min(1,s/.4,(T-s)/.4)*vis; r=.055*e; dirty=s<p['cross']
        for o,on in((p['a'],dirty),(p['b'],not dirty)):
            o.location=Vector(pos); o.rotation_quaternion=tv.to_track_quat('X','Z'); o.scale=(max(1e-4,r*2.6),max(1e-4,r),max(1e-4,r)); o.hide_render=bool((not on) or e<.03)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co
co.location=(0,-30,0); co.rotation_euler=(math.pi/2,0,0); cam.clip_end=80; OS=12.2; SY=.0
def back(a,b,x):
    u=min(1,max(0,(x-a)/(b-a))); c=1.4; return 1+(c+1)*(u-1)**3+c*(u-1)**2
PTS={}
def gasphase(t):
    n=max(1,int(t*40)); return sum(flowspeed((i+.5)*t/n) for i in range(n))*t/n
def setf(t):
    op=back(.95,2.0,t)*(1-ss(17.9,18.7,t)); op=op if t>.95 else 0
    front.location=(.2*op,-3.2*op,-4.4*op); front.rotation_euler=(.8*op,-.3*op,.2*op)
    hide=.97<op and 2.0<t<17.9
    for o in front.children: o.hide_render=bool(hide)
    th,glow=soot(t); set_soot(th,glow)
    set_gas(gasphase(t),ss(2.1,2.8,t)*(1-ss(17.0,17.6,t)),0)
    shake=ss(12.6,13.2,t)*(1-ss(16.9,17.5,t))
    tilt=-.60+.03*math.sin(t*.4)
    root.rotation_euler=(.05+.03*math.sin(t*.5)+.006*shake*math.sin(t*41),tilt,-.16+.06*math.sin(t*.35)+.12*ss(5.6,6.6,t)*(1-ss(8.4,9.2,t)))
    z=1.0+.04*(1-ss(0,.6,t))+.10*ss(5.6,6.6,t)*(1-ss(8.4,9.2,t))+.05*ss(12.3,13.3,t)*(1-ss(16.8,18,t)); root.scale=(z,)*3
    root.location=(-.05,0,-.25)
    cam.ortho_scale=OS; cam.shift_y=SY; bpy.context.view_layer.update()
    k=1920/OS
    def pr(v): w=root.matrix_world@Vector(v); return [540+w.x*k,960+SY*1920-w.z*k]
    PTS[int(round(t*FPS))]=dict(inlet=pr((-3.4,0,-.36)),outlet=pr((3.4,0,.36)),wall=pr((0,0,zc(4)+HC/2)),plug=pr((L1-.1,0,zc(2))),plugin=pr((L0+.1,0,zc(5))),soot=pr((-.6,0,zc(6)+HC/2-.05)),
        mid=pr((0,0,0)),top=pr((0,0,R)),bot=pr((0,0,-R)),can=pr((-1.0,0,-R)))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    out=a[0]; os.makedirs(out,exist_ok=True)
    fr=[int(float(x)*FPS) for x in a[2].split(',')] if a[1]=='s' else range(int(a[2]),int(a[3]),int(a[4]) if len(a)>4 else 1)
    for f in fr:
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p): continue
        setf(f/FPS); json.dump(PTS[f],open(f'{out}/{f:04d}.json','w')); S.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p)
