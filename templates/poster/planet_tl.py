"""Shared timeline of the planetary gear set Short (no bpy).
Simple planetary set: sun ZS=24, planets ZP=18 (x3), ring ZR=60  (ZR = ZS + 2*ZP, (ZS+ZR)/3 integer -> 3 equal planets mesh).
Willis: (ZS+ZR)*carrier = ZS*sun + ZR*ring.
Mode 1 (2.15-5.6)  ring held, sun in, carrier out: 1 + ZR/ZS = 3.5 : 1 reduction.
Mode 2 (5.7-8.8)   carrier held: ring = -ZS/ZR * sun = -0.4 (reverse).
Mode 3 (8.9-12.1)  two members locked together: everything turns 1:1.
Fault (12.2-17.5)  ring should be held but its clutch/brake slips: input revs flare, output lags."""
import math
ZS,ZP,ZR=24,18,60
W1=.45                     # visual sun speed (rev/s) that stands for 3500 rpm
K=3500/W1
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
def modes(t):
    """weights of mode 1, 2, 3 and the fault (sum <= 1)"""
    m2=ss(5.45,5.95,t)*(1-ss(8.6,9.1,t)); m3=ss(8.6,9.1,t)*(1-ss(11.9,12.4,t)); fa=ss(12.6,13.2,t)*(1-ss(16.8,17.4,t))
    run=ss(1.9,2.6,t)*(1-ss(17.2,17.9,t))
    return m2,m3,fa,run
def slip(t):
    """0..1 how much the ring brake slips (with a little judder)"""
    _,_,fa,_=modes(t); return fa*(.75+.25*math.sin(t*7.3)*math.sin(t*2.9+1))
def speeds(t):
    """(sun, ring, carrier) in rev/s"""
    m2,m3,fa,run=modes(t)
    sl=slip(t)
    ws=W1*(1+.55*sl)*run
    # ring: 0 in mode 1, -0.4*sun in mode 2, = sun in mode 3.
    # Slipping: the car holds the carrier back (it lags a little) while the engine flares, so the reaction torque
    # drags the badly held ring backwards.
    wcf=W1/(1+ZR/ZS)*(1-.25*sl)*run
    wr=ws*(-ZS/ZR*m2 + 1.0*m3) + ((ZS+ZR)*wcf-ZS*ws)/ZR*(1 if sl>0 else 0)
    wc=(ZS*ws+ZR*wr)/(ZS+ZR)
    return ws,wr,wc
_cache={}
def angles(t):
    """integrated angles (rev) of sun, ring, carrier"""
    n=max(1,int(t*80)); a=[0,0]
    for i in range(n):
        x=(i+.5)*t/n; s,r,_=speeds(x); a[0]+=s*t/n; a[1]+=r*t/n
    s,r=a; c=(ZS*s+ZR*r)/(ZS+ZR); return s,r,c
def counter(t):
    """(input rpm, output rpm) shown on screen"""
    m2,m3,fa,run=modes(t); ws,wr,wc=speeds(t)
    out=wc*(1-m2)+wr*m2
    return ws*K, out*K
def held(t):
    """which member is held: weights for ring, carrier"""
    m2,m3,fa,run=modes(t); return (1-m2-m3)*ss(2.0,2.4,t)*(1-ss(17.2,17.6,t)), m2
M=.085                      # module (Blender units)
RS,RP,RR=ZS*M/2,ZP*M/2,ZR*M/2; RC=RS+RP
def profile(Z,internal=False,n=6):
    """gear outline as [(theta, r)] increasing theta. External: teeth point out; internal: teeth point in."""
    r=Z*M/2; a=math.pi/Z
    if internal: rt,rr_=r-M*.95,r+M*1.2; ht,hp,hr=.30*a,.47*a,.62*a
    else: rt,rr_=r+M*.95,r-M*1.2; ht,hp,hr=.30*a,.47*a,.62*a
    P=[]
    for j in range(Z):
        c=2*math.pi*j/Z
        g=c+math.pi/Z            # gap centre
        P+=[(c-hr,rr_ if False else None)]
        P.pop()
        # flank: root -> pitch -> tip (rounded tip)
        for u in [0,.5,1]:
            P.append((c-hr+(hr-hp)*u*2 if u<=.5 else c-hp+(hp-ht)*(u-.5)*2, rr_+(r-rr_)*u*2 if u<=.5 else r+(rt-r)*(u-.5)*2))
        for u in range(1,n): P.append((c-ht+2*ht*u/n, rt+(0 if internal else 0)))
        for u in [1,.5,0]:
            P.append((c+hr-(hr-hp)*u*2 if u<=.5 else c+hp-(hp-ht)*(u-.5)*2, rr_+(r-rr_)*u*2 if u<=.5 else r+(rt-r)*(u-.5)*2))
        for u in range(1,n): P.append((c+hr+(2*a-2*hr)*u/n, rr_))
    return P
def phase(k): return 2*math.pi*k/3+math.pi-math.pi/ZP
def poses(s,r,c):
    """radians: sun angle, ring angle, carrier angle, [(planet centre angle, planet angle)]"""
    S,R_,C=[2*math.pi*x for x in (s,r,c)]
    pl=[(C+2*math.pi*k/3, C-(S-C)*ZS/ZP+phase(k)) for k in range(3)]
    return S,R_,C,pl
