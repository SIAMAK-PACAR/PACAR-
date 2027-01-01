"""Shared timeline + optics of the headlight Short (halogen vs xenon vs LED). No bpy.
Reflector: paraboloid round the x axis, x = r^2/(4F). Every ray from the focus (F,0) leaves parallel to +x.
A source off the focus (LED retrofit chips) sends rays out at angles: some go up = glare.
Cut plane = (x, z) plane of the part (y=0)."""
import math
F=.55; XR=1.556; RR=math.sqrt(4*F*XR)   # focal length, rim x, rim radius (~1.85)
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
# which source sits in the reflector and how far it is pulled back (0 = in place, 1 = out)
# halogen 0-5.7 | xenon 5.95-8.9 | LED 9.15-12.3 | retrofit LED 12.55-17.45 | halogen again 17.7-
SW=[('hal',-9,5.62),('xen',5.88,8.82),('led',9.08,12.28),('ret',12.52,17.42),('hal',17.68,99)]
def slide(t):
    """{name: pull-back 0..1} for every source that is at least partly visible"""
    out={}
    for n,a,b in SW:
        u=max(1-ss(a-.32,a,t), ss(b,b+.32,t))
        if u<.999: out[n]=min(out.get(n,1),u)
    return out
def glow(t):
    """brightness 0..1 of each source"""
    hal=ss(2.15,2.6,t)*(1-ss(5.35,5.55,t))
    xen=ss(6.22,6.3,t)*(1-ss(8.55,8.75,t))
    led=ss(9.33,9.36,t)*(1-ss(12.0,12.2,t))
    ret=ss(12.9,12.95,t)*(1-ss(17.1,17.3,t))
    return dict(hal=hal,xen=xen,led=led,ret=ret)
def xenwarm(t): return ss(6.3,7.6,t)       # xenon starts dim and bluish, then gets bright white
def spark(t): return math.exp(-((t-6.2)/.05)**2)
def kelvin(t):
    """colour temperature shown on the counter"""
    if t<5.7: return 3200
    if t<6.0: return 3200+1000*ss(5.7,6.0,t)
    if t<9.0: return 4200
    if t<9.3: return 4200+1800*ss(9.0,9.3,t)
    return 6000
# ---------- optics in the cut plane ----------
def hit(sx,sz,phi):
    """ray from (sx,sz) in direction phi: first hit on the reflector x=z^2/(4F), 0<x<XR. returns (x,z) or None"""
    dx,dz=math.cos(phi),math.sin(phi)
    # (sz+s dz)^2 = 4F (sx + s dx)  ->  dz^2 s^2 + (2 sz dz - 4F dx) s + sz^2 - 4F sx = 0
    a=dz*dz; b=2*sz*dz-4*F*dx; c=sz*sz-4*F*sx
    if abs(a)<1e-9: ss_=[-c/b] if abs(b)>1e-9 else []
    else:
        D=b*b-4*a*c
        if D<0: return None
        q=math.sqrt(D); ss_=[(-b-q)/(2*a),(-b+q)/(2*a)]
    for s in sorted(ss_):
        if s>1e-6:
            x,z=sx+s*dx,sz+s*dz
            if 0<x<XR and abs(z)>.30: return (x,z)
    return None
def reflect(sx,sz,phi,P):
    x,z=P; nx,nz=-1.0,z/(2*F)          # gradient of x - z^2/4F  (normal up to sign)
    L=math.hypot(nx,nz); nx,nz=nx/L,nz/L; dx,dz=math.cos(phi),math.sin(phi); d=dx*nx+dz*nz
    return dx-2*d*nx, dz-2*d*nz
def rays(src,angles,length=5.0):
    """list of polylines [(x,z),...] for rays from src hitting the reflector"""
    out=[]
    for phi in angles:
        P=hit(src[0],src[1],phi)
        if not P: continue
        ox,oz=reflect(src[0],src[1],phi,P); out.append([src,P,(P[0]+ox*length,P[1]+oz*length)])
    return out
# retrofit LED: flat chips on top and bottom of a bar, in front of / behind the focus and off the axis
RET_CHIPS=[(F-.10,.07),(F+.08,.07),(F-.10,-.07),(F+.08,-.07)]
SCL=1.35   # the sources are drawn 1.35x bigger round the focus so they read on a phone
def world(p): return (F+SCL*(p[0]-F), SCL*p[1])
