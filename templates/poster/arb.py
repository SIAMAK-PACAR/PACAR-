"""PACAR poster Short: the anti-roll bar (front axle, MacPherson-style struts). Re-uses turbo.py helpers (mat, mesh, lathe, obj)."""
import sys, os, math, json, numpy as np
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'turbo.py')).read(); exec(src[:src.index("root=bpy.data.objects.new")])
from arb_tl import leanf, wheels, phi, ARM, ss, fail, rattle
root=bpy.data.objects.new('root',None); S.collection.objects.link(root); root.rotation_mode='ZYX'
front=bpy.data.objects.new('front',None); S.collection.objects.link(front); front.parent=root
def zl(prof,n=48):
    v,f=lathe(prof,n); return [(p[1],p[2],p[0]) for p in v],f
def emp(name,parent=root):
    e=bpy.data.objects.new(name,None); S.collection.objects.link(e); e.parent=parent; return e
# colour world: mint / forest / mustard / tomato
BAR=['#0E2240','#1F4F7C','#3E8CC0','#B8E6F5']; RUB=['#0C121E','#1A2436','#2E3F58','#566E8C']; CLAMP=['#6B2A10','#B8501C','#EE8A3A','#FFD08A']
FRAME=['#08251E','#0F4A3C','#1E7A60','#7CCAA8']; LINK=['#2D3A4E','#7F95AB','#CFDCE6','#FFFFFF']; GOLD=['#7A3E0A','#D27C14','#FFC23D','#FFF0B8']
STRUT=['#3A1430','#7C2348','#C8455A','#F5967A']; TYRE=['#070B14','#0D1422','#18243A','#2A3C5A']; RIM=['#6B6A60','#BDB8A6','#F3EBD3','#FFFFFF']
SPRING=['#7A3E0A','#D27C14','#FFC23D','#FFF0B8']
# --- fixed: subframe beam + clamp tabs, bushings + clamps (cut) ---
X0=1.85; XB=1.12
obj('beam',zl([(-.22,.0001),(-.22,.001)]),mat('x',FRAME),root).hide_render=True
def box(name,x0,x1,y0,y1,z0,z1,m,parent=root,bev=.03):
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1)
    for v in b.verts: v.co=Vector(((x0+x1)/2+v.co.x*(x1-x0),(y0+y1)/2+v.co.y*(y1-y0),(z0+z1)/2+v.co.z*(z1-z0)))
    me=bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(m); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.parent=parent
    if bev: d=o.modifiers.new('b','BEVEL'); d.width=bev; d.segments=2
    return o
fm=mat('frame',FRAME)
box('beam',-1.95,1.95,.42,.95,-.30,.10,fm,bev=.05)
for sx in(-1,1):
    box('tab',sx*XB-.17,sx*XB+.17,.20,.46,-.36,.36,mat('tab',CLAMP))
    for nm,prof,tones,cc in(('rub',[(-.17,.142),(-.17,.27),(.17,.27),(.17,.142)],RUB,'#F2B134'),('clamp',[(-.16,.272),(-.16,.35),(.16,.35),(.16,.272)],CLAMP,CUT)):
        v,f=lathe(prof,64); v=[(p[0]+sx*XB,p[1],p[2]) for p in v]
        obj(nm+'b',(v,f),mat(nm+'b',tones,+1,cc),root); obj(nm+'f',(v,f),mat(nm+'f',tones,-1,cc),front)
# --- the bar: one tube mesh rebuilt each frame (twist shows as a helix stripe) ---
RB=.14; NS=36
def centre():
    P=[];side=[]
    for x in np.linspace(-X0,X0,44): P.append((x,0,0)); side.append(0)
    for sx in(1,-1):
        Q=[]
        for th in np.linspace(0,math.pi/2,12)[1:]: Q.append((sx*(X0+.36*math.sin(th)),-.36+.36*math.cos(th),0))
        for y in np.linspace(-.36,-ARM,10)[1:]: Q.append((sx*(X0+.36),y,0))
        if sx>0: P=P+Q; side+=[1]*len(Q)
        else: P=Q[::-1]+P; side=[-1]*len(Q)+side
    return np.array(P),np.array(side)
CP,CS=centre(); NP=len(CP)
T=np.gradient(CP,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; Nn=np.tile([0,0,1.],(NP,1)); B=np.cross(T,Nn)
A=np.linspace(0,2*math.pi,NS,endpoint=False)
F=[];MI=[]
for i in range(NP-1):
    for k in range(NS):
        F.append((i*NS+k,i*NS+(k+1)%NS,(i+1)*NS+(k+1)%NS,(i+1)*NS+k)); a=math.degrees(A[k])
        MI.append(1 if (CS[i]==0 and CS[i+1]==0 and 30<=a<=52) else 0)
F.append(tuple(range(NS))[::-1]); MI.append(0); F.append(tuple((NP-1)*NS+k for k in range(NS))); MI.append(0)
barme=bpy.data.meshes.new('bar'); barme.from_pydata([(0,0,0)]*(NP*NS),[],F); barme.polygons.foreach_set('material_index',MI)
barme.materials.append(mat('bar',BAR)); barme.materials.append(mat('stripe',['#B8860B','#FFC23D','#FFE07A','#FFF6D0']))
barme.polygons.foreach_set('use_smooth',[True]*len(barme.polygons)); baro=bpy.data.objects.new('bar',barme); S.collection.objects.link(baro); baro.parent=root
def rotx(p,a): c,s=math.cos(a),math.sin(a); return np.stack([p[...,0],p[...,1]*c-p[...,2]*s,p[...,1]*s+p[...,2]*c],-1)
def angles(pL,pR):
    x=CP[:,0]; a=pL+(pR-pL)*(x+X0)/(2*X0); a[CS==1]=pR; a[CS==-1]=pL; return a
def set_bar(pL,pR):
    a=angles(pL,pR); ring=CP[:,None,:]+RB*(np.cos(A)[None,:,None]*Nn[:,None,:]+np.sin(A)[None,:,None]*B[:,None,:])
    V=np.empty_like(ring)
    for i in range(NP): V[i]=rotx(ring[i],a[i])
    barme.vertices.foreach_set('co',V.reshape(-1)); barme.update()
# end eyes
eyes={}
for sx in(-1,1):
    e=emp('arm'+str(sx)); v,f=lathe([(-.09,.0001),(-.09,.17),(.09,.17),(.09,.0001)],40); v=[(p[0]+sx*(X0+.36),p[1]-ARM,p[2]) for p in v]
    obj('eye',(v,f),mat('eye',BAR),e); eyes[sx]=e
# --- struts, wheels (move with wheel lift h) ---
XS=2.62; YS=-ARM; XW=3.12; ZW=-1.05
cor={}
for sx in(-1,1):
    c=emp('corner'+str(sx)); c.location=(0,0,0); cor[sx]=c
    obj('tube',zl([(-.95,.0001),(-.95,.16),(.95,.16),(.98,.10),(.98,.0001)]),mat('tube',STRUT),c).location=(sx*XS,YS,0)
    obj('seat',zl([(.95,.0001),(.95,.30),(1.03,.30),(1.03,.0001)]),mat('seat',STRUT),c).location=(sx*XS,YS,0)
    box('brk',min(sx*XS,sx*(X0+.40)),max(sx*XS,sx*(X0+.40)),YS-.06,YS+.06,.80,.95,mat('brk',STRUT),c)
    box('knuckle',min(sx*XS,sx*(XW-.25)),max(sx*XS,sx*(XW-.25)),YS-.16,YS+.16,ZW-.30,ZW+.30,mat('kn',STRUT),c,.06)
    w=emp('wheel'+str(sx),c); w.location=(sx*XW,YS,ZW); w.rotation_mode='XYZ'; cor[str(sx)+'w']=w
    obj('tyre',lathe([(-.24,.62),(-.24,.86),(-.19,.95),(.19,.95),(.24,.86),(.24,.62)],72),mat('tyre',TYRE),w)
    obj('rim',lathe([(-.12*sx,.0001),(.13*sx,.0001),(.13*sx,.62),(-.12*sx,.62)],60),mat('rim',RIM),w)
    obj('hub',lathe([(.13*sx,.0001),(.21*sx,.0001),(.21*sx,.17),(.13*sx,.20)],6),mat('hubc',GOLD),w)
    for k in range(5):
        a=2*math.pi*k/5; b_=box('spk',.12*sx-.02,.15*sx+.02,-.07,.07,.18,.58,mat('spk',['#0D1422','#18243A','#2A3C5A','#3D557A']),w,0); b_.rotation_euler=(a,0,0)
# fixed: piston rod, spring (scaled), top mount
for sx in(-1,1):
    obj('rod',zl([(0,.0001),(0,.075),(1.85,.075),(1.85,.0001)],24),mat('rod',LINK),root).location=(sx*XS,YS,0)
    obj('top',zl([(1.70,.0001),(1.70,.32),(1.86,.32),(1.86,.0001)]),mat('top',FRAME),root).location=(sx*XS,YS,0)
def helix(r=.24,w=.055,turns=4.2,n=360,m=12):
    V=[];Fh=[]
    for i in range(n+1):
        u=i/n; a=2*math.pi*turns*u; c=Vector((r*math.cos(a),r*math.sin(a),u)); t=Vector((-r*math.sin(a)*2*math.pi*turns,r*math.cos(a)*2*math.pi*turns,1)).normalized(); nn=Vector((math.cos(a),math.sin(a),0)); bb=t.cross(nn)
        for k in range(m): q=2*math.pi*k/m; V.append(tuple(c+w*(math.cos(q)*nn+math.sin(q)*bb)))
    for i in range(n):
        for k in range(m): Fh.append((i*m+k,i*m+(k+1)%m,(i+1)*m+(k+1)%m,(i+1)*m+k))
    return V,Fh
springs={sx:obj('spring',helix(),mat('spr',SPRING),root) for sx in(-1,1)}
# --- drop links: rod + two ball-joint housings (cut open: you see the ball) ---
links={}
for sx in(-1,1):
    rod=obj('lrod',zl([(-.5,.0001),(-.5,.075),(.5,.075),(.5,.0001)],24),mat('lrod',LINK),root); rod.rotation_mode='QUATERNION'
    hs=[]
    for j in range(2):
        hb=emp('h',root); hb.rotation_mode='QUATERNION'; prof=[(-.19,.0001),(-.19,.19),(.16,.19),(.20,.08),(.20,.0001)]
        obj('hb',zl(prof),mat('hb',LINK,+1),hb); hf=emp('hf',root); hf.rotation_mode='QUATERNION'; obj('hf',zl(prof),mat('hf',LINK,-1),hf)
        ball=obj('ball',zl([(-.135,.0001)]+[(-.135*math.cos(a),.135*math.sin(a)) for a in np.linspace(.05,math.pi-.05,14)]+[(.135,.0001)]),mat('ball',GOLD),hb)
        hs.append((hb,hf,ball))
    links[sx]=(rod,hs)
# --- force dots along the bar (card 3) ---
def dash_mesh():
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3,radius=1); me=bpy.data.meshes.new('dash'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return me
dots=[]; dm=[mat('d1',['#FFF6D0']*4),mat('d2',['#FF5A3C']*4),mat('d3',['#FFC23D']*4)]
for j in range(46):
    me=dash_mesh(); me.materials.append(dm[j%3]); o=bpy.data.objects.new('dot',me); S.collection.objects.link(o); o.parent=root; o.rotation_mode='QUATERNION'; dots.append(o)
CD=np.r_[0,np.cumsum(np.linalg.norm(np.diff(CP,axis=0),axis=1))]; CL=CD[-1]
def set_dots(pL,pR,dirn,phase,vis):
    a=angles(pL,pR)
    for j,o in enumerate(dots):
        s=((j/len(dots))*CL+phase*dirn)%CL; i=min(NP-2,int(np.searchsorted(CD,s)-1)); i=max(0,i); u=(s-CD[i])/(CD[i+1]-CD[i])
        p=CP[i]*(1-u)+CP[i+1]*u; ang=a[i]*(1-u)+a[i+1]*u; off=(Nn[i]*.13); q=rotx(np.array(p+off),ang); t=Vector(tuple(rotx(np.array(CP[i+1]-CP[i]),ang)))*dirn
        e=min(1,s/.4,(CL-s)/.4)*vis; r=.055*e; o.location=Vector(q); o.rotation_quaternion=t.to_track_quat('X','Z'); o.scale=(max(1e-4,r*3.4),max(1e-4,r),max(1e-4,r)); o.hide_render=bool(e<.03)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co
co.location=(0,-30,0); co.rotation_euler=(math.pi/2,0,0); cam.clip_end=80; OS=13.2; SY=.03
def back(a,b,x):
    u=min(1,max(0,(x-a)/(b-a))); c=1.4; return 1+(c+1)*(u-1)**3+c*(u-1)**2
PTS={}
def setf(t):
    op=back(.95,2.0,t)*(1-ss(17.9,18.7,t)); op=op if t>.95 else 0
    fall=Vector((.3*op,-3.0*op,-4.6*op)); front.location=fall; front.rotation_euler=(.9*op,.25*op,-.2*op)
    hide=.97<op and 2.0<t<17.9
    for o in front.children: o.hide_render=bool(hide)
    hR,hL,eR,eL=wheels(t); pL,pR=phi(eL),phi(eR)
    set_bar(pL,pR); eyes[-1].rotation_euler=(pL,0,0); eyes[1].rotation_euler=(pR,0,0)
    spin=t*5.5
    for sx,h,p in((-1,hL,pL),(1,hR,pR)):
        cor[sx].location=(0,0,h); cor[str(sx)+'w'].rotation_euler=(spin*sx,0,0)
        sp=springs[sx]; base=1.03+h; sp.location=(sx*XS,YS,base); sp.scale=(1,1,(1.70-base))
        pl=phi(eR+2*leanf(t)) if sx==1 else p
        E=Vector(tuple(rotx(np.array([sx*(X0+.36),-ARM,0.]),pl))); Q=Vector((sx*(X0+.40),YS,.80+h))
        E=E+Vector((0,0,.21)); Q=Q-Vector((0,0,.21))
        rod,hs=links[sx]; d=Q-E; rod.location=(E+Q)/2; rod.rotation_quaternion=d.to_track_quat('Z','Y'); rod.scale=(1,1,max(.05,d.length-.2))
        for (hb,hf,ball),P in zip(hs,(E,Q)):
            hb.location=P; hb.rotation_quaternion=d.to_track_quat('Z','Y'); hf.location=P+fall*(1 if True else 0); hf.rotation_quaternion=hb.rotation_quaternion; [setattr(c_,'hide_render',bool(hide)) for c_ in hf.children]
        if sx==1:
            j=.045*fail(t)*rattle(t); hs[0][2].location=(0,0,j)
    tw=pR-pL; dirn=1 if tw>=0 else -1
    vis=ss(8.9,9.4,t)*(1-ss(11.6,12.1,t))*min(1,abs(math.degrees(tw))/4)
    set_dots(pL,pR,dirn,t*2.6,vis)
    shake=.012*fail(t)*rattle(t)
    yaw=-.55+.06*math.sin(t*.45)-.16*ss(2.3,3.4,t)*(1-ss(4.9,5.7,t))+.18*ss(8.6,9.4,t)*(1-ss(11.6,12.4,t)); pit=.80+.04*math.sin(t*.5)+.10*ss(5.4,6.2,t)*(1-ss(8.4,9.0,t))
    z=.96+.05*(1-ss(0,.6,t))+.08*ss(5.4,6.4,t)*(1-ss(8.2,9,t))+.06*ss(12.3,13.4,t)*(1-ss(16.8,18,t))
    root.rotation_euler=(pit,shake,yaw); root.scale=(z,)*3; root.location=(.62,0,.42+.03*shake)
    cam.ortho_scale=OS; cam.shift_y=SY
    bpy.context.view_layer.update()
    k=1920/OS
    def pr(v): w=root.matrix_world@Vector(v); return [540+w.x*k,960+SY*1920-w.z*k]
    EL=Vector(tuple(rotx(np.array([-(X0+.36),-ARM,0.]),pL))); ER=Vector(tuple(rotx(np.array([(X0+.36),-ARM,0.]),pR)))
    PTS[int(round(t*FPS))]=dict(bushL=pr((-XB,0,.28)),bushR=pr((XB,0,.28)),barmid=pr((0,0,.1)),linkL=pr((-(X0+.38),YS,.4+(EL.z+.8+hL)/2-.4)),linkR=pr((X0+.38,YS,.4+(ER.z+.8+hR)/2-.4)),
        eyeL=pr(tuple(EL)),eyeR=pr(tuple(ER)),wheelL=pr((-XW,YS,ZW+hL+.95)),wheelR=pr((XW,YS,ZW+hR+.95)),beam=pr((.6,.7,.1)),bot=pr((0,0,-2.1)))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    out=a[0]; os.makedirs(out,exist_ok=True)
    fr=[int(float(x)*FPS) for x in a[2].split(',')] if a[1]=='s' else range(int(a[2]),int(a[3]),int(a[4]) if len(a)>4 else 1)
    for f in fr:
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p): continue
        setf(f/FPS); json.dump(PTS[f],open(f'{out}/{f:04d}.json','w')); S.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p)
