import numpy as np, json, subprocess, re
from numba import njit
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly, fftconvolve, lfilter
from scipy.ndimage import maximum_filter1d, uniform_filter1d
SR=48000; R=np.random.default_rng(7)
T=json.load(open('build/timing.json')); TOT=T['total']; N=round(TOT*SR)
S=[l['start'] for l in T['lines']]; E=[l['end'] for l in T['lines']]
PAD=SR*6
def bp(x,lo,hi,o=2):
    if lo and hi: s=butter(o,[lo,min(hi,23000)],'band',fs=SR,output='sos')
    elif lo: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,hi,'low',fs=SR,output='sos')
    return sosfilt(s,x)
def noise(d): return R.standard_normal(int(d*SR))
def tt(d): return np.arange(int(d*SR))/SR
def env(d,pts): 
    a=np.array(pts,float); return np.interp(tt(d),a[:,0],a[:,1])
def nrm(x): return x/(np.abs(x).max()+1e-9)
@njit(cache=True)
def ks(ex,n,P,g,b):
    D=int(P-b-0.2); fr=P-b-D; c=(1-fr)/(1+fr)
    y=np.zeros(n); px=0.;py=0.
    for i in range(n):
        v=ex[i] if i<len(ex) else 0.
        if i>D:
            s=g*((1-b)*y[i-D]+b*y[i-D-1])
            a=c*s+px-c*py; px=s; py=a; v+=a
        y[i]=v
    return y
def pluck(f,dur,kind):
    n=int(dur*SR); out=np.zeros(n)
    if kind=='san': cents=(-2.5,.4,2.8); t60=min(5,900/f+1.2); b=.22; hi=7500; pos=.12
    else: cents=(-2,2.2); t60=min(2.4,300/f+.7); b=.38; hi=4800; pos=.17
    for c in cents:
        P=SR/(f*2**(c/1200)); m=int(P); ex=bp(R.standard_normal(m*2),None,hi)[m:]; ex-=ex.mean()
        k=max(1,int(P*pos)); ex=np.concatenate([ex,np.zeros(k)])-.85*np.concatenate([np.zeros(k),ex])
        out+=ks(ex,n,P,10**(-3*P/(SR*t60)),b)
    out/=np.abs(out).max()+1e-9
    if kind=='tar': out=out+.7*bp(out,280,620)+.4*bp(out,1300,2600)
    else:
        k=bp(noise(.03),1500,6000)*np.exp(-tt(.03)*200); out[:len(k)]+=.10*k[:n]
    r=min(n,int(.05*SR)); out[-r:]*=np.linspace(1,0,r)
    return bp(nrm(out),90,None)
_c={}
def cp(f,d,k):
    q=(round(f,2),round(d,2),k,int(R.integers(3)))
    if q not in _c:_c[q]=pluck(f,d,k)
    return _c[q]
SC=[0,134,390,498,702,836,1088]   # Chahargah on D, koron 2nd & 6th
def hz(deg,base=146.83): return base*2**((SC[deg%7]+1200*(deg//7))/1200)
class Bus:
    def __init__(s): s.x=np.zeros((N+PAD,2))
    def add(s,sig,t,g=1,pan=0):
        i=int(round(t*SR))
        if i<0: sig=sig[-i:]; i=0
        n=min(len(sig),N+PAD-i)
        if n<=0:return
        if sig.ndim==1:
            a=(pan+1)*np.pi/4; sig=np.stack([sig*np.cos(a),sig*np.sin(a)],1)*1.2
        s.x[i:i+n]+=g*sig[:n]
def san(B,t,deg,g=.5,d=3.,pan=None):
    B.add(cp(hz(deg,293.66),d,'san'),t+R.normal(0,.004),g*R.uniform(.9,1.05),R.uniform(-.5,.1) if pan is None else pan)
def tar(B,t,deg,g=.5,d=1.8,pan=.25): B.add(cp(hz(deg),d,'tar'),t+R.normal(0,.004),g*R.uniform(.9,1.05),pan)
def riz(B,t,d,deg,g=.4,k='tar',rate=13,sw=(.4,1)):
    n=max(2,int(d*rate))
    for j in range(n):
        a=g*np.interp(j/n,[0,1],sw)*(1 if j%2==0 else .75)
        (tar if k=='tar' else san)(B,t+j*d/n,deg,a,1.2)
def bow(f,d,cut=1800,att=.25,vib=5.2,depth=.007):
    t=tt(d); o=np.zeros(len(t))
    for c in(-5,4):
        ph=2*np.pi*np.cumsum(f*2**(c/1200)*(1+depth*np.minimum(t/.5,1)*np.sin(2*np.pi*vib*t+c)))/SR
        for h in range(1,int(min(24,9000/f))): o+=np.sin(h*ph+c*h)/h**1.1
    o=bp(o,None,cut)+.03*bp(R.standard_normal(len(t)),800,4000)
    e=np.minimum(1,t/att)*np.minimum(1,(d-t)/min(.4,d/3))
    return nrm(o)*np.clip(e,0,1)
def drone(d,f=73.42,cut=500,att=.6,rel=.8,fifth=.5):
    t=tt(d);o=np.zeros((len(t),2))
    for ch in(0,1):
        for m,a in((1,1),(1.4999,fifth),(2,.7),(4,.15)):
            for c in(-4+ch,3-ch):
                p=2*np.pi*f*m*2**(c/1200)*t+R.uniform(0,6)
                for h in range(1,9): o[:,ch]+=a*np.sin(h*p)/h*(1+.4*np.sin(2*np.pi*(.11*h+.07)*t+h))
        o[:,ch]=bp(o[:,ch],45,cut)
    return nrm(o)*np.clip(np.minimum(t/att,(d-t)/rel),0,1)[:,None]
def drum(f,d,mods,nz,lo,hi,drop=.35):
    t=tt(d);o=np.zeros(len(t))
    for m,a,k in mods:
        o+=a*np.sin(2*np.pi*np.cumsum(f*m*(1+drop*np.exp(-t*35)))/SR)*np.exp(-t*k)
    return nrm(o*np.minimum(1,t/.001)+nz*bp(R.standard_normal(len(t)),lo,hi)*np.exp(-t*60))
def jing(d=.25):
    o=np.zeros(int(d*SR))
    for _ in range(14):
        i=int(R.exponential(.035)*SR); 
        if i<len(o)-500: k=bp(R.standard_normal(len(o)-i),4500,12000)*np.exp(-tt(d)[:len(o)-i]*45); o[i:]+=k*R.uniform(.3,1)
    return nrm(o)
DUM=[drum(82,.7,((1,1,7),(1.59,.55,11),(2.14,.35,15),(2.9,.2,20)),.25,300,2500) for _ in range(3)]
TAK=[drum(330,.22,((1,.5,28),(1.6,.4,35),(2.4,.3,45)),.9,1500,7000,.05) for _ in range(4)]
TOM=[drum(128,.45,((1,1,11),(1.6,.35,18)),.2,500,3000,.2) for _ in range(3)]
BIG=drum(52,2.2,((1,1,2.6),(1.5,.6,4),(2.2,.5,6),(3.7,.3,9)),.6,150,1800,.7)
JG=[jing() for _ in range(5)]
def pick(l): return l[R.integers(len(l))]
def daf(B,t,k,g=.6):
    t+=R.normal(0,.003)
    if k=='D': B.add(pick(DUM),t,g); B.add(pick(JG),t,g*.12,.2)
    elif k=='T': B.add(pick(TAK),t,g*.5,.2); B.add(pick(JG),t,g*.16,.2)
    elif k=='t': B.add(pick(TAK),t,g*.24,-.2); B.add(pick(JG),t,g*.07,.2)
    elif k=='O': B.add(pick(TOM),t,g*.8,-.15)
    elif k=='B': B.add(BIG,t,g)
def pat(B,t0,step,s,g=.6):
    for i,c in enumerate(s):
        if c!='.': daf(B,t0+i*step,c,g)
def irgen(d,cut,pre=.015):
    n=int(d*SR);t=np.arange(n)/SR;o=R.standard_normal((n,2))
    for c in(0,1):
        o[:,c]=bp(o[:,c],180,cut)*.6+bp(o[:,c],180,1500)*.7
    o*=(10**(-3*t/d)*np.minimum(1,t/.004))[:,None]
    o=np.vstack([np.zeros((int(pre*SR),2)),o]); return o/np.sqrt((o**2).sum(0))
HALL=irgen(2.4,6000);DREAM=irgen(4.5,4500);ROOM=irgen(.9,6500)
def rev(x,ir,w): return x+w*np.stack([fftconvolve(x[:,c],ir[:,c])[:len(x)] for c in(0,1)],1)
b=[s-.25 for s in S]+[TOT]; b[0]=0
secs=[]
def sec(i0,i1,fn,target,ir=HALL,w=.35):
    B=Bus(); fn(B,b[i0],b[i1]); secs.append((B,b[i0],b[i1],target,ir,w))
# --- 0 hook
def s0(B,a,z):
    B.add(drone(z-a+.6,cut=700,att=.4),a,.45); daf(B,a+.35,'B',.45)
    for t,d in((.9,7),(1.15,8),(1.4,9),(1.95,8),(2.25,7),(2.7,6),(3.05,4),(3.35,5)): san(B,a+t,d,.5)
    riz(B,a+3.6,.95,7,.4,'san',14,(.3,1)); tar(B,a+.9,0,.5); tar(B,a+2.7,-3,.5)
sec(0,1,s0,-15)
# --- 1-2 courtly 6/8
def s1(B,a,z):
    nb=24; q=(z-a)/nb; e=q/3
    B.add(drone(z-a+.3,146.83,cut=900),a,.16)
    A=[[7,None,8,9,None,8],[9,10,9,8,None,7],[8,None,9,8,7,6],[7,None,4,7,None,None]]
    C=[[11,None,10,11,12,11],[10,None,9,10,11,10],[9,10,9,8,9,8],[7,8,6,7,None,None]]
    mel=A+A[:2]+[[8,9,8,7,6,5],[4,None,6,7,None,None]]+C
    for m,bar in enumerate(mel):
        for i,d in enumerate(bar):
            if d is None: continue
            t=a+m*2*q+i*e; san(B,t,d,.5 if i%3==0 else .36)
            if m>=4 and i%3==0: tar(B,t,d,.35)
            if m>=8 and i in(2,5): san(B,t+e/2,d+1,.16)
        for i,d in((0,(0,0,1,0,0,0,1,0,4,3,1,0)[m]),(3,(4,4,5,4,4,4,5,4,7,7,4,4)[m])): tar(B,a+m*2*q+i*e,d,.5)
        pat(B,a+m*2*q,e,'D.tOtt' if m%4!=3 else 'D.tOTT',.42 if m>=2 else .3)
sec(1,3,s1,-15,ROOM,.3)
# --- 3 dark hit
def s3(B,a,z):
    daf(B,a+.25,'B',1.); daf(B,a+.29,'D',.8)
    for d in(-7,-6,0,1): tar(B,a+.25,d,.6,2.5)
    B.add(drone(z-a+.4,cut=420,att=.05),a+.25,.55)
    B.add(bow(hz(1),z-a-1,900,1.5),a+1,.16,-.4); B.add(bow(hz(0),z-a-1,900,1.5),a+1,.16,.4)
    riz(B,a+2.2,1.1,1,.33); tar(B,a+3.35,0,.45); riz(B,a+4.2,1.4,-1,.35)
    daf(B,a+2.9,'B',.5)
sec(3,4,s3,-14.5)
# --- 4-5 dark ostinato
def s4(B,a,z):
    nb=20; q=(z-a)/nb; B.add(drone(z-a+.5,cut=480),a,.42)
    ost=[0,0,1,0,-2,-1,0,None]
    for m in range(5):
        for i,d in enumerate(ost):
            if d is not None: tar(B,a+(m*4+i/2)*q,d-(7 if i==0 else 0),.5 if i%4==0 else .33,1.4)
        daf(B,a+m*4*q,'D',.6); daf(B,a+(m*4+.45)*q,'D',.35); daf(B,a+(m*4+2)*q,'O',.4)
        if m>=2: 
            for i in(2.5,3,3.5,3.75): daf(B,a+(m*4+i)*q,'t',.45)
    for m,ph in((1,(8,7,5,4)),(2,(9,8,7,8)),(3,(5,4,3,1)),(4,(8,8,7,5))):
        for i,d in enumerate(ph): san(B,a+(m*4+i)*q+q/2,d,.33,3)
        B.add(bow(hz(ph[0]),2*q,1300),a+m*4*q,.13,-.3); B.add(bow(hz(ph[-1]),2.1*q,1300),a+(m*4+2)*q,.13,-.3)
sec(4,6,s4,-15)
# --- 6 dream
def s6(B,a,z):
    B.add(drone(z-a+1,146.83,cut=700,att=1.5,rel=1.5),a,.25); D=z-a; n=int(D/.26)
    arp=[0,4,7,9,11,9,8,7, 3,5,8,10,12,10,8,7, 1,4,8,9,11,14,12,11, 0,4,7,9,11,12,14,14]
    for i in range(n): san(B,a+.1+i*D/n,arp[i%32],.3+.08*np.sin(i/3),4,np.sin(i*.7)*.6)
    for t,d,l in((.8,11,2),(2.9,10,1.4),(4.3,8,1.6),(5.9,9,2)): B.add(bow(hz(d),l,1500,.5),a+t,.14,.2)
sec(6,7,s6,-16,DREAM,.8)
# --- 7 uneasy
def s7(B,a,z):
    D=z-a; B.add(drone(D,cut=500,fifth=.1),a,.4)
    B.add(bow(hz(8),D,1400,1.5,6.5,.012),a,.15,-.5); B.add(bow(hz(7)*2**(45/1200),D,1400,2.5,6),a,.15,.5)
    riz(B,a+.5,1.5,1,.3); riz(B,a+2.4,D-2.4,1,.35,'tar',14,(.4,1.2)); riz(B,a+3.2,D-3.2,8,.25,'san',15,(.2,1.2))
    t=0; q=.75
    while t<D-.1: daf(B,a+t,'D',.35+.06*t); daf(B,a+t+.17,'D',.22+.05*t); t+=q; q*=.92
sec(7,8,s7,-15)
# --- 8 stop, drum entry; march tempo shared with 9
def s8(B,a,z):
    q=(b[9]-b[8])/12; B.add(drone(z-a-1.2,cut=350,att=2.5,rel=.1),a+1.2,.25)
    pat(B,a+3*q,q/2,'D...D.T.',.55); pat(B,a+7*q,q/4,'D..tT.t.D.D.T.t.',.65)
    pat(B,a+11*q,q/4,'TTDT',.75)
    tar(B,a+7*q,0,.5); tar(B,a+9*q,0,.5); tar(B,a+10*q,1,.5); tar(B,a+11*q,-1,.5)
sec(8,9,s8,-14.5)
MEL=[(0,1),(0,.5),(1,.5),(2,1),(3,1), (4,1.5),(3,.5),(2,1),(4,1), (5,1),(4,.5),(5,.5),(6,1),(5,.5),(6,.5), (7,2),(8,1),(9,1)]
def s9(B,a,z):
    q=(z-a)/16; B.add(drone(z-a+.2,cut=700,att=.1),a,.3); t=0
    for d,l in MEL:
        tm=a+t*q; g=.45+.012*t
        tar(B,tm,d+7,g); tar(B,tm,d,g); san(B,tm,d,g*.8)
        if l>=1: riz(B,tm+q/2,(l-.5)*q,d+7,g*.55,'tar',14)
        B.add(bow(hz(d),l*q+.08,900+80*t,.05),tm,.1+.012*t,-.2); t+=l
    for m in range(4): pat(B,a+m*4*q,q/4,'D..tT.t.D.D.T.tt' if m<3 else 'D.tTD.tTDTDTTTTT',.6+.06*m)
sec(9,10,s9,-13.5)
def s10(B,a,z):
    st=a+.25; hit=S[10]+3.5; q=(hit-st)/10; B.add(drone(hit-a,cut=900,att=.05,rel=.05),a,.35)
    for i in range(4): daf(B,a+i*.0625,'T',.5)
    pat(B,st,q/4,('D.tTDtT.DDtTD.TT'*3)[:40],.8); 
    for i in range(0,10,2): daf(B,st+i*q,'B',.6)
    m=[7,7,8,7,9,8,7,6, 7,8,9,10,11,10,9,8, 9,11,12,11]
    for i,d in enumerate(m):
        t=st+i*q/2; tar(B,t,d,.5); tar(B,t+q/4,d,.33); tar(B,t,d-7,.45); san(B,t,d,.4)
        if i%2==0: B.add(bow(hz(d),q,2200,.03),t,.24,-.2); B.add(bow(hz(d-7),q,1200,.03),t,.24,.2)
    daf(B,hit,'B',1.1); daf(B,hit+.02,'D',.9); daf(B,hit+1.35,'B',.7)
    for d in(-7,-3,0,4,7): tar(B,hit+.012*(d+7),d,.55,2.5); san(B,hit+.012*(d+7),d,.4,4)
    B.add(drone(z-hit+.6,cut=600,att=.05,rel=1.2),hit,.5)
    B.add(bow(hz(0),z-hit,1000,.2),hit,.22); B.add(bow(hz(4),z-hit,1000,.2),hit,.16)
sec(10,11,s10,-12.5)
def s11(B,a,z):
    B.add(drone(z-a-.3,146.83,cut=600,att=1,rel=2),a,.2)
    for t,d in((.3,4),(.75,7),(1.2,8),(1.65,9),(2.5,8),(2.95,7),(3.4,9),(3.85,11),(4.7,10),(5.05,9),(5.4,8)): san(B,a+t,d,.42,4)
    for t,d in((.3,0),(2.5,3),(4.7,1)): tar(B,a+t,d,.35,2.4)
    B.add(bow(hz(9),1.9,1300,.5),a+1.7,.12); B.add(bow(hz(8),1.6,1300,.5),a+4.3,.1)
    e=E[11]+.05
    for j,d in enumerate((0,4,7,9,11,14)): san(B,e+j*.07,d,.34,4,(j-2.5)*.2)
    tar(B,e,-7,.4,2.4); tar(B,e,0,.35,2.4); daf(B,e,'D',.35)
sec(11,12,s11,-16,DREAM,.5)
# --- SFX
X=Bus()
def whoosh(d,lo,hi,peak=.6):
    n=int(d*SR);x=R.standard_normal(n);o=np.zeros(n);k=12
    for j in range(k):   # sweeping bands
        c=lo*(hi/lo)**(j/(k-1)); w=np.exp(-((np.linspace(0,1,n)-j/(k-1)*peak*1.4)/.16)**2); o+=bp(x,c*.7,c*1.4)*w
    return nrm(o*np.sin(np.pi*np.linspace(0,1,n)**(np.log(.5)/np.log(peak)))**1.5)
def sweep(sig,p0,p1):
    p=np.linspace(p0,p1,len(sig));a=(p+1)*np.pi/4;return np.stack([sig*np.cos(a),sig*np.sin(a)],1)*1.2
for i,s in enumerate(S): X.add(sweep(whoosh(.5,400,3500),(-1)**i*.7,-(-1)**i*.7),s-.25-(.15 if i else 0),.22)
def thud(f=60,d=.9): 
    t=tt(d);return nrm(np.sin(2*np.pi*np.cumsum(f*(1+1.2*np.exp(-t*30)))/SR)*np.exp(-t*7)+.8*bp(noise(d),80,900)*np.exp(-t*22)+.3*bp(noise(d),900,4000)*np.exp(-t*70))
# creak: stick-slip pulse train through wood resonances
d=1.7;t=tt(d);r=28+45*np.sin(np.pi*t/d)**2+8*np.sin(2*np.pi*2.3*t);ph=np.cumsum(r)/SR
p=(np.diff(np.floor(ph),prepend=0)>0)*R.uniform(.5,1,len(t));c=sum(a*bp(p,f*.96,f*1.04,1) for f,a in((310,1),(560,.9),(890,.8),(1450,.6),(2300,.4)))
X.add(nrm(c)*np.sin(np.pi*t/d)**.6,S[0],1.3,-.2); X.add(thud(65),S[0]+1.65,.75)
# sparkle/poof
for j in range(26):
    f=R.uniform(2200,7500);dd=.5;q=np.sin(2*np.pi*f*tt(dd))*np.exp(-tt(dd)*11);X.add(q,S[3]+.8+R.beta(1.2,2)*.8,.09,R.uniform(-.8,.8))
X.add(nrm(bp(noise(.7),150,2200)*env(.7,((0,0),(.02,1),(.15,.45),(.7,0)))),S[3]+.8,.5)
h=nrm(bp(noise(1.3),3800,10500)*env(1.3,((0,0),(.15,.7),(.5,1),(.8,.6),(1.3,0)))*(1+.35*np.sin(2*np.pi*27*tt(1.3))));X.add(sweep(h,-.5,.5),S[3]+2.4,.75)
# blade
X.add(sweep(whoosh(.42,900,8000,.45),-.8,.8),S[4]+.6,.5)
q=sum(a*np.sin(2*np.pi*f*tt(1.2))*np.exp(-tt(1.2)*k) for f,a,k in((2870,1,5),(4310,.7,7),(6130,.5,9),(7720,.3,12)));X.add(nrm(q)*np.minimum(1,tt(1.2)/.01),S[4]+.75,.13,.4)
# hooves (clip-clop, receding)
for j in range(5):
    for o,f in((0,520),(.13,430),(.3,560),(.43,400)):
        k=drum(f,.12,((1,1,60),(1.8,.5,80)),.5,300,1800,.1);k=nrm(k[:]+.6*np.pad(thud(95,.1),(0,len(k)))[:len(k)])
        X.add(k,S[5]+3.4+j*.58+o,.8*(1-.1*j),-.5+.22*j)
w=whoosh(1.9,60,700,.55);X.add(sweep(nrm(w+.5*bp(w,None,140)),-.6,.6),S[6]+2-.3,.6)
X.add(thud(55,1.1),S[8],1.);X.add(nrm(bp(noise(.12),700,5000)*np.exp(-tt(.12)*50)),S[8],.4)
for j in range(5):X.add(thud(180,.12),S[8]+.22+j*.07,.16*.7**j,.3)
# paper tear
d=.75;x=bp(noise(d),1200,11000);g=np.repeat(R.uniform(.1,1,int(d*110)+1)**2,SR//110+1)[:len(x)];X.add(sweep(nrm(x*g*env(d,((0,.0),(.03,.7),(.5,1),(.7,.8),(.75,0)))),-.4,.4),S[9]+.2,.85)
for j,o in enumerate((0,.21,.40,.62,.80,1.03,1.25)):
    f=bp(noise(.17),180,2600)*env(.17,((0,0),(.03,1),(.06,.5),(.08,.8),(.17,0)));X.add(nrm(f),S[9]+2.3+o,.75*(1-.07*j),.3*(-1)**j)
X.add(thud(46,1.4),S[10]+.45,1.15)
q=sum(np.sin(2*np.pi*f*tt(.9))*np.exp(-tt(.9)*k)/(m+1) for m,(f,k) in enumerate(((410,7),(987,9),(1630,12),(2710,16))));X.add(nrm(q),S[10]+.45,.28)
for j in range(34):
    o=1.5*R.beta(1.1,1.6);k=sum(np.sin(2*np.pi*f*R.uniform(.93,1.07)*tt(.16))*np.exp(-tt(.16)*q) for f,q in((2350,38),(3720,45),(5480,55),(7900,70)));X.add(nrm(k),S[10]+3.5+o,.75*R.uniform(.3,1),R.uniform(-.5,.5))
d=TOT-S[11]-.2;t=tt(d);wd=np.stack([bp(noise(d),250,900)*(1+.6*np.sin(2*np.pi*.23*t+c))+.4*bp(noise(d),900,2600)*(1+.8*np.sin(2*np.pi*.31*t+1+c)) for c in(0,.7)],1)
X.add(nrm(wd)*env(d,((0,0),(1,1),(3.5,.6),(d-.3,.0)))[:,None],S[11]+.2,.5)
sfx=rev(X.x,ROOM,.22)[:N]
# --- voice
_,v=wavfile.read('build/voice.wav');v=v.astype(float)/32768
v=resample_poly(v,320,147);v=np.pad(v,(0,max(0,N-len(v))))[:N]
def peq(x,f,g,Q):
    A=10**(g/40);w=2*np.pi*f/SR;al=np.sin(w)/(2*Q);B=[1+al*A,-2*np.cos(w),1-al*A];a=[1+al/A,-2*np.cos(w),1-al/A]
    return lfilter(np.array(B)/a[0],np.array(a)/a[0],x)
v=bp(v,80,None);v=peq(v,300,-1.5,1);v=peq(v,3500,2.5,.8)
@njit(cache=True)
def follow(x,at,re):
    y=np.zeros(len(x));e=0.
    for i in range(len(x)):
        c=at if x[i]>e else re;e=c*e+(1-c)*x[i];y[i]=e
    return y
co=lambda s:np.exp(-1/(s*SR))
l=10*np.log10(follow(v**2,co(.008),co(.12))+1e-10);ref=np.percentile(l[l>-45],50)
v*=10**(-np.maximum(0,l-(ref-4))*(1-1/2.8)/20)
def K(x): # K-weighting approx
    return bp(peq(peq(x,3000,2,.5),8000,3,.5),50,None)
sp=np.zeros(N,bool)
for l in T['lines']: sp[int(l['start']*SR):int(l['end']*SR)]=1
def lev(x,m): 
    x=x if x.ndim==2 else np.stack([x,x],1)/2**.5
    return 10*np.log10(sum((K(x[:,c])[m]**2).mean() for c in(0,1))+1e-12)
v*=10**((-16-lev(v,sp))/20)
# duck control: per-line gate (held through short breaths), 60ms lookahead
act=(follow(np.abs(v),co(.005),co(.06))>10**(-38/20)).astype(float)
act=maximum_filter1d(act,int(.30*SR)); act=np.roll(act,-int(.04*SR));act=np.clip(act,0,1)
duck=uniform_filter1d(act,int(.14*SR)); dm=10**(-11*duck/20);ds=10**(-3*duck/20)
music=np.zeros((N,2))
for B,a,z,tg,ir,w in secs:
    x=rev(B.x,ir,w)[:N]
    f=np.interp(np.arange(N)/SR,[z-.05,z+.7 if z<TOT-1 else z+9],[1,.0 if z<TOT-1 else 1]);x=x*f[:,None]
    if a==b[8]: pass
    m=np.zeros(N,bool);m[int(a*SR):int(z*SR)]=1;m&=sp
    x*=10**((-16+tg-lev(x*dm[:,None],m))/20)
    music+=x
# clean stop for the door slam
tn=np.arange(N)/SR;st=np.interp(tn,[S[8]-.22,S[8],S[8]+.5,S[8]+.55],[1,.12,.12,1]);music*=st[:,None]
gl=lambda x,c,th,r:None
# tame drum peaks on the music bus
pk=follow(np.abs(music).max(1),co(.001),co(.12));th=np.percentile(pk,93);music/= (np.maximum(pk,th)/th)[:,None]**.5
mus=music*dm[:,None]; sf=sfx*ds[:,None]*.30
fade=np.interp(tn,[TOT-.7,TOT-.005],[1,0])[:,None]
V=np.stack([v,v],1)/2**.5
mix=(V+mus+sf)*fade
def limit(x,c):
    p=np.zeros(N)
    for ch in(0,1): p=np.maximum(p,np.abs(resample_poly(x[:,ch],4,1)).reshape(-1,4).max(1))
    p=maximum_filter1d(p,3);g=np.minimum(1,c/(p+1e-9));L=int(.004*SR)
    g=-maximum_filter1d(-g,2*L+1)
    rel=follow(1-g,0.,co(.08)); g=1-rel
    return x*uniform_filter1d(g,L)[:,None],g
def meas(f):
    s=subprocess.run(['ffmpeg','-hide_banner','-i',f,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[1]
    return float(re.search(r'I:\s+(-?[\d.]+)',s)[1]),float(re.search(r'Peak:\s+(-?[\d.]+)',s)[1]),float(re.search(r'LRA:\s+(-?[\d.]+)',s)[1])
O='build/mix.wav';G=1.
for _ in range(6):
    y,g=limit(mix*G,10**(-1.4/20));d=(R.random(y.shape)-R.random(y.shape))/32768
    wavfile.write(O,SR,np.round((np.clip(y,-1,1)+d*.5)*32767).astype(np.int16))
    I,P,LR=meas(O);print('I',I,'TP',P,'LRA',LR,'maxGR',-20*np.log10(g.min()),'%time>3dB',100*(g<.708).mean())
    if abs(I+14)<.08:break
    G*=10**((-14-I)/20)
print('samples',len(y),N,N/SR,TOT)
print('overall V/M in speech',lev(V,sp)-lev(mus,sp),' V/(M+SFX)',lev(V,sp)-lev(mus+sf,sp))
gap=~sp;gap[:int(S[0]*SR)]=0
print('duck depth speech median',np.median(20*np.log10(dm[sp])),'gap min',20*np.log10(dm[gap].max()),'gap music lev',lev(mus,gap)-lev(V,sp))
for l in T['lines']:
    m=np.zeros(N,bool);m[int(l['start']*SR):int(l['end']*SR)]=1
    print(l['i'],'V/M %.1f V/(M+S) %.1f mix %.1f'%(lev(V,m)-lev(mus,m),lev(V,m)-lev(mus+sf,m),lev(y,m)))
ev={'creak':(0,0,1.6),'thud':(0,1.65,.3),'poof':(3,.8,.4),'hiss':(3,2.4,1.1),'blade':(4,.6,.4),'hoof':(5,3.4,2.5),'dwhoosh':(6,2,1.2),'slam':(8,.0,.3),'tear':(9,.2,.7),'flap':(9,2.3,1.3),'mace':(10,.45,.4),'chain':(10,3.5,1.2),'wind':(11,.5,4)}
for k,(i,o,d) in ev.items():
    m=np.zeros(N,bool);m[int((S[i]+o)*SR):int((S[i]+o+d)*SR)]=1
    print(k,'sfx-voice %.1f  sfx-music %.1f'%(lev(sf,m)-lev(V,sp),lev(sf,m)-lev(mus,m)))
wavfile.write('build/music_only.wav',SR,(np.clip(music*.5,-1,1)*32767).astype(np.int16))

for k in('san','tar'):
    for d in(-7,1,5,9,14):
        f=hz(d,293.66 if k=='san' else 146.83);x=pluck(f,2,k);F=np.abs(np.fft.rfft(x*np.hanning(len(x)),2**20));w=np.arange(len(F))*SR/2**20
        q=(w>f*.95)&(w<f*1.05);print(k,d,'cents err %.1f'%(1200*np.log2(w[q][F[q].argmax()]/f)))
w=[20*np.log10(np.sqrt((y[int(t*SR):int((t+.2)*SR)]**2).mean())+1e-9) for t in np.arange(E[11]-.4,TOT-.2,.2)];print('tail',np.round(w,1))
print('click check, max sample jump at',np.abs(np.diff(y,axis=0)).max(),np.abs(np.diff(y,axis=0)).max(1).argmax()/SR)
print('mono-sum change dB',lev(y.mean(1)*2**.5,sp)-lev(y,sp))
