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
def tune(B,t0,q,ds,g=.45,ins='st',low=None):
    for i,d in enumerate(ds):
        if d is None: continue
        if 's' in ins: san(B,t0+i*q,d,g if i%2==0 else g*.75,3)
        if 't' in ins: tar(B,t0+i*q,d,g*.9 if i%2==0 else g*.65)
        if low is not None and i%low==0: tar(B,t0+i*q,d%7-7,g*.8)
# --- 0 hook: moonlit question, falling hair
def s0(B,a,z):
    B.add(drone(z-a+.6,146.83,cut=700,att=.4),a,.3); daf(B,a+.3,'B',.4)
    tune(B,a+.6,.3,(7,8,9,11,9,8),.45,'s'); tune(B,a+2.4,.26,(11,12,11,9,8,9,8,7,8,7),.42,'st')
    for j in range(8): san(B,a+4.85+j*.09,14-j,.36,3,(j-4)*.15)
    daf(B,a+5.55,'D',.6); tar(B,a+5.55,0,.5,2.4)
sec(0,1,s0,-15)
# --- 1 riding theme, then a warmer rumour, then the moon
def s1(B,a,z):
    c=a+3.6;m=a+7.35;q=3.6/12
    tune(B,a,q,(7,9,11,11,12,11,9,8,9,11,9,7),.5,'st',3); pat(B,a,q/2,'D.tTD.tT'*3,.55); B.add(drone(c-a+.3,cut=700),a,.28)
    q=(m-c)/12; tune(B,c,q,(4,7,8,7,9,8,8,9,11,9,8,9),.42,'t'); pat(B,c,q,'D.tO.tD.tOtt',.4)
    B.add(drone(z-c+.3,146.83,cut=700),c,.2)
    for t,d,l in((0,11,.9),(.85,12,.6),(1.4,14,1.6)): B.add(bow(hz(d),l+.2,2000,.2),m+t,.2,.1)
    tune(B,m,.2,(7,9,11,12,14,12,11,9,11,12,14,16,14),.32,'s'); daf(B,m+2.2,'D',.5)
sec(1,2,s1,-14.5,HALL,.3)
# --- 2 light 6/8 gossip, then two voices that answer each other
def s2(B,a,z):
    c=a+3.75;q=3.75/18
    for i,d in enumerate((7,None,8,9,None,8,7,8,9,11,None,9,8,None,9,8,7,8)):
        if d is not None: tar(B,a+i*q,d,.45 if i%3==0 else .32,.9)
        if i%6==0: san(B,a+i*q,d+7 if d else 7,.3)
    pat(B,a,q,'D.tOtt'*3,.42); B.add(drone(z-a+.3,146.83,cut=800),a,.18)
    for t,d,p in((0,7,-.6),(.35,9,-.6),(.7,11,.6),(1.05,9,.6),(1.4,8,-.6),(1.7,11,.6)): san(B,c+t,d,.45,4,p)
    B.add(bow(hz(9),1.9,1900,.4),c+.1,.18,-.4); B.add(bow(hz(11),1.7,1900,.4),c+.4,.18,.4)
    h=c+2.1;daf(B,h,'B',.6)
    for j,d in enumerate((0,4,7,9,11,14)): san(B,h+j*.05,d,.42,4)
    B.add(bow(hz(14),z-h,2100,.08),h,.2)
sec(2,3,s2,-14.5,HALL,.35)
# --- 3 tiptoe, then the braid
def s3(B,a,z):
    B.add(drone(z-a+.3,cut=450),a,.3); q=.31
    for i in range(8): tar(B,a+.2+i*q,(0,1,0,-1,0,1,3,1)[i],.42,.6); daf(B,a+.2+i*q,'O' if i%2==0 else 't',.32)
    tune(B,a+2.9,.24,(7,8,9),.35,'s')
    for j in range(16): san(B,a+3.6+j*.115,18-j if j<12 else 7+j%3,.34,3,np.sin(j)*.5)
    B.add(bow(hz(11),2.2,1800,.4),a+3.6,.2);B.add(bow(hz(9),z-a-5.8,1800,.2),a+5.8,.2)
    tune(B,a+6.3,.26,(9,11,12,11,9,8,7),.42,'st')
sec(3,4,s3,-15,DREAM,.35)
# --- 4 the kiss: slow bow; the lasso: pulse and climb
def s4(B,a,z):
    c=a+4.65;B.add(drone(c-a+.4,146.83,cut=700,att=.8),a,.25)
    for t,d,l in((.2,9,.8),(.95,11,.7),(1.6,12,.5),(2.05,11,.9),(2.95,8,.5),(3.4,9,1.1)): B.add(bow(hz(d),l+.25,1900,.18),a+t,.26,.1)
    for t,d in((.2,2),(1.6,4),(2.95,1)): san(B,a+t,d,.35,4); san(B,a+t+.25,d+4,.25,4)
    q=.225;n=int((z-c)/q)
    for i in range(n):
        d=(0,1,2,3,4,5,7,8,9,10,11,12,14,15,16,17)[min(15,i)]; tar(B,c+i*q,d,.46);san(B,c+i*q+q/2,d+4,.24); daf(B,c+i*q,'D' if i%2==0 else 'T',.4+.02*i)
    B.add(drone(z-c+.3,cut=700,att=.1),c,.3); daf(B,c+1.15,'B',.6)
sec(4,5,s4,-14.5,HALL,.35)
# --- 5 crack in the harmony, serpent shadow
def s5(B,a,z):
    h=a+3.0;k=a+4.3
    B.add(drone(z-a+.3,cut=480,fifth=.1),a,.42); san(B,a+.1,7,.4);san(B,a+.4,11,.4)
    daf(B,a+.95,'B',.8);B.add(bow(hz(8),2.2,1500,.1,6.5,.012),a+.95,.16,-.4);B.add(bow(hz(7)*2**(45/1200),2.2,1500,.15,6),a+.95,.16,.4)
    tune(B,h,.3,(0,1,3,1),.45,'t'); riz(B,h,1.3,-7,.4,'tar',13,(.3,1.2))
    daf(B,k,'B',1.); riz(B,k,z-k-.2,1,.4,'tar',14,(1.1,.6)); tune(B,k,.3,(1,0,-1,0,1,3,1),.5,'t')
    B.add(bow(hz(1),z-k,1100,.15,6.5,.014),k,.24)
sec(5,6,s5,-14.5)
# --- 6 the king's wrath and the marching army
def s6(B,a,z):
    c=a+4.95;B.add(drone(z-a+.3,cut=560),a,.4)
    tune(B,a,.3,(7,7,8,7),.45,'st',2);daf(B,a+1.3,'B',1.);riz(B,a+1.35,.95,0,.45,'tar',14,(1.2,.7))
    q=.33
    for i in range(8): tar(B,a+2.3+i*q,(0,0,1,0,3,1,0,1)[i],.5);tar(B,a+2.3+i*q,(0,0,1,0,3,1,0,1)[i]-7,.4);daf(B,a+2.3+i*q,'D' if i%2==0 else 't',.5)
    daf(B,c,'B',.9);k=(z-c)/8
    for i,d in enumerate((7,7,8,7,10,8,7,8)): tar(B,c+i*k,d,.5);tar(B,c+i*k,d-7,.5)
    pat(B,c,k/2,'D.DTD.DTD.DTDTTT',.7)
sec(6,7,s6,-14)
# --- 7 gallop, stop, lone brave voice
def s7(B,a,z):
    h=a+2.25;q=h/1 if 0 else 2.25/8
    for i in range(8): pat(B,a+i*q,q/3,'D.t',.55); tar(B,a+i*q,(7,8,7,8,10,8,10,11)[i],.45); tar(B,a+i*q,-7,.4)
    daf(B,h,'B',1.); B.add(drone(z-h+.3,cut=600,att=.1),h,.35)
    for t,d,l in((.1,7,.9),(.95,9,.5),(1.4,11,.9),(2.2,12,.6),(2.75,11,1.2)): B.add(bow(hz(d),l+.2,2000,.1),h+t,.28,.1); tar(B,h+t,d-7,.45,2.2)
    for t in(1.4,2.2,2.75): daf(B,h+t,'D',.6)
sec(7,8,s7,-14.5)
# --- 8 stately caravan 4/4, then a calm oath
def s8(B,a,z):
    c=a+3.3;q=3.3/12;B.add(drone(z-a+.3,cut=650),a,.25)
    tune(B,a,q,(7,8,9,8,7,8,9,11,12,11,9,8),.45,'st',4); pat(B,a,q/2,'B...D.t.D.tTD.t.B.t.D.tT',.42)
    k=(z-c)/10
    for i,d in enumerate((4,7,9,11,9,8,7,9,11,14)): san(B,c+i*k,d,.42,4); san(B,c+(i+.5)*k,d-3,.24,4)
    for t,d,l in((.2,7,1.1),(1.2,9,1.1),(2.3,11,1.7)): B.add(bow(hz(d),l+.2,1700,.25),c+t,.2,.15)
sec(8,9,s8,-15,HALL,.4)
# --- 9 starry wonder
def s9(B,a,z):
    B.add(drone(z-a+.4,146.83,cut=700,att=1),a,.24);n=int((z-a)/.23);arp=(7,11,14,16,14,11,9,12,16,18,16,12)
    for i in range(n): san(B,a+.1+i*.23,arp[i%12],.28+.05*np.sin(i/2),4,np.sin(i*.7)*.6)
    for t,d,l in((.4,7,1.6),(2.7,9,1.3),(4,11,1.2)): B.add(bow(hz(d),l,1600,.4),a+t,.17,.1)
    h=a+5.2;daf(B,h,'B',.8)
    for j,d in enumerate((-7,0,4,7,9,11,14)): tar(B,h+j*.03,d,.42,2.4)
    B.add(bow(hz(14),z-h,2100,.1),h,.2)
sec(9,10,s9,-15,DREAM,.55)
# --- 10 riddles: curious plucks; the shot
def s10(B,a,z):
    c=a+5.62;q=.281;P=(7,None,8,None,9,8,7,None,8,None,9,None,11,9,8,None,11,None,12,11)
    for i,d in enumerate(P):
        if d is not None: tar(B,a+i*q,d,.44,.8)
        if i%4==0: tar(B,a+i*q,0,.4,1.)
    pat(B,a,q,'O.t.O.tt'*2+'O.tT',.4);B.add(drone(5.8,146.83,cut=600),a,.15)
    for t in(3.55,4.75): 
        for j,d in enumerate((11,14,16)): san(B,a+t+j*.06,d,.42,3)
    riz(B,c,.7,4,.4,'tar',15,(.3,1.2)); daf(B,c+.95,'B',1.); k=(z-c-.95)/6
    tune(B,c+.95,k,(11,12,11,14,12,14),.5,'st',2);pat(B,c+.95,k/2,'D.TtD.TtDTTT',.6);B.add(drone(z-c,cut=700,att=.05),c,.3)
sec(10,11,s10,-14.5,ROOM,.35)
# --- 11 wedding dance 6/8
def s11(B,a,z):
    c=a+1.55;tune(B,a+.1,.2,(7,9,11,12,14,12,14),.45,'st');daf(B,a+.1,'B',.6);nb=6;q=(z-c)/nb;e=q/3
    W=(11,None,12,14,None,12, 11,12,11,9,None,7, 9,None,11,12,11,9, 11,14,12,11,9,7)[:nb*3]
    for i,d in enumerate(W):
        if d is None: continue
        san(B,c+i*e,d,.5 if i%3==0 else .36);tar(B,c+i*e,d,.42);san(B,c+i*e+e/2,d+1,.14)
        if i%3==0: B.add(bow(hz(d),q*1.1,2200,.05),c+i*e,.22);tar(B,c+i*e,(0,4,0,4,1,0)[i//3],.45)
    pat(B,c,e/2,'D..tT.D.tTtT'*3,.68);B.add(drone(z-a+.3,cut=750,att=.2),a,.26)
sec(11,12,s11,-13.5)
def s12(B,a,z):
    B.add(drone(z-a-.3,146.83,cut=650,att=.6,rel=1.8),a,.22); tune(B,a+.3,.3,(4,7,8,9,8),.4,'s')
    h=a+1.85;daf(B,h,'B',.9)
    for d in(-7,0,4,7,11): tar(B,h+.012*(d+7),d,.5,2.5); san(B,h+.012*(d+7),d,.42,4)
    tune(B,h+.75,.36,(9,11,12,11,14),.4,'s');B.add(bow(hz(11),2,1600,.3),h+.6,.16)
    e=E[12]+.05
    for j,d in enumerate((0,4,7,9,11,14)): san(B,e+j*.07,d,.34,4,(j-2.5)*.2)
    tar(B,e,-7,.4,2.4); tar(B,e,0,.35,2.4); daf(B,e,'D',.35)
sec(12,13,s12,-15,DREAM,.45)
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

at=lambda i,o:(S[i]-.28 if i else 0)+o   # scene-local time, same as t in scenes.js
def flap(d=.24,lo=140,hi=1900): return nrm(bp(noise(d),lo,hi)*env(d,((0,0),(.25*d,1),(.45*d,.5),(.6*d,.7),(d,0))))
def spark(t,n,sp=.8,g=.09):
    for j in range(n):
        f=R.uniform(2200,7500);q=np.sin(2*np.pi*f*tt(.5))*np.exp(-tt(.5)*11);X.add(q,t+R.beta(1.2,2)*sp,g,R.uniform(-.8,.8))
def hoof(t,g=.7,p=0):
    k=drum(R.uniform(400,560),.12,((1,1,60),(1.8,.5,80)),.5,300,1800,.1);X.add(nrm(k+.6*np.pad(thud(95,.1),(0,len(k)))[:len(k)]),t,g,p)
def cry(t,d,f0,g=.3):   # soft baby "waa": harmonic tone through two vowel formants
    x=tt(d);f=f0*(1+.22*np.sin(np.pi*np.minimum(1,x/d*1.15))+.012*np.sin(2*np.pi*7*x));ph=2*np.pi*np.cumsum(f)/SR
    o=sum(np.sin(h*ph)/h**.8 for h in range(1,14));o=bp(o,850,1500)+.6*bp(o,2500,3800)+.25*o
    X.add(nrm(o)*np.sin(np.pi*x/d)**.7,t,g,-.1)
def wind(t,d,g=.45):
    x=tt(d);w=np.stack([bp(noise(d),250,900)*(1+.6*np.sin(2*np.pi*.33*x+c))+.4*bp(noise(d),900,2600)*(1+.8*np.sin(2*np.pi*.41*x+1+c)) for c in(0,.7)],1);X.add(nrm(w)*env(d,((0,0),(.6,1),(d-.6,.8),(d,0)))[:,None],t,g)
def chirp(t,p,g=.16):
    for j in range(2):
        x=tt(.09);X.add(np.sin(2*np.pi*np.cumsum(2900+R.uniform(-300,500)+1500*np.sin(np.pi*x/.09))/SR)*np.sin(np.pi*x/.09),t+j*.12,g,p)
def pop(t,f=420,g=.25,p=0): x=tt(.12);X.add(np.sin(2*np.pi*np.cumsum(f+500*x/.12)/SR)*np.sin(np.pi*x/.12),t,g,p)
def gallop(i,o,n,step=.57,g=.55,p=0):
    for j in range(n):
        for q in(0,.1,.27):hoof(at(i,o+j*step+q),g,p)
def cheer(t,d,g=.2):  # soft crowd: many detuned vowel tones + breath
    x=tt(d);o=.5*bp(noise(d),500,1800)
    for _ in range(14):
        f=R.uniform(150,420);o+=.35*bp(np.sign(np.sin(2*np.pi*np.cumsum(f*(1+.12*np.sin(np.pi*x/d)+.01*np.sin(2*np.pi*R.uniform(4,7)*x)))/SR)),600,1500)
    X.add(nrm(o)*env(d,((0,0),(.25*d,1),(.6*d,.8),(d,0))),t,g)
def creak(t,g=.3): x=tt(.35);X.add(nrm(np.sign(np.sin(2*np.pi*np.cumsum(60+50*x/.35)/SR))*bp(noise(.35),500,2500)),t,g,-.3)
# 0 night wind, braid unrolls
wind(at(0,.1),5.6,.32);X.add(sweep(whoosh(.5,300,2500),-.4,.4),at(0,2.2),.4);X.add(sweep(whoosh(.9,2600,250,.6),.3,-.3),at(0,4.65),.8);spark(at(0,5.4),20,.7,.1)
# 1 ride, camp, moonrise
gallop(1,.05,6);X.add(sweep(whoosh(.5,300,2500),-.6,.6),at(1,3.45),.4);pop(at(1,5.8));X.add(sweep(whoosh(.9,200,2400,.5),-.3,.3),at(1,7.3),.5);spark(at(1,8.2),30,1.8,.1)
# 2 bubble, hearts
pop(at(2,1.05),380,.25,-.3);pop(at(2,2.95),520,.22,.3);X.add(sweep(whoosh(.5,300,2500),-.6,.6),at(2,3.6),.4);X.add(sweep(whoosh(1.2,300,2200,.6),-.7,0),at(2,4.5),.3);spark(at(2,5.85),26,1,.11)
# 3 steps, snore, braid
for j in range(7):X.add(nrm(thud(120,.12)+.3*bp(noise(.12),900,4000)*np.exp(-tt(.12)*45)),at(3,.3+j*.36),.3,-.6+.08*j)
for j in range(3):
    d=.8;X.add(nrm(bp(noise(d),120,700)*(1+np.sign(np.sin(2*np.pi*27*tt(d))))*np.sin(np.pi*tt(d)/d)),at(3,.5+j*2.2),.2,.6)
X.add(sweep(whoosh(1.7,2400,300,.6),.3,-.1),at(3,3.6),.55);spark(at(3,5.3),16,.6,.09);pop(at(3,6.25),500,.2,-.2)
# 4 kiss, lasso spin and hook, climbing
X.add(nrm(bp(noise(.07),1500,5000)*np.sin(np.pi*tt(.07)/.07)),at(4,1.35),.35);spark(at(4,1.4),14,.9,.08);pop(at(4,2.95),360,.25,-.3)
for j in range(2):X.add(sweep(whoosh(.3,300,1500),-.4,.2),at(4,4.6+j*.2),.5)
X.add(sweep(whoosh(.8,250,2800,.6),-.5,.4),at(4,5),.7);X.add(thud(180,.3),at(4,5.8),.7,.2);creak(at(4,6.0))
for j in range(5):X.add(nrm(thud(130,.15)+.4*bp(noise(.15),900,4500)*np.exp(-tt(.15)*35)),at(4,6.45+j*.36),.45,.1)
# 5 crack, hiss
X.add(nrm(bp(noise(.4),900,6000)*np.exp(-tt(.4)*14)+.7*thud(90,.4)),at(5,.95),.7);X.add(sweep(whoosh(1.1,80,900,.6),-.4,.4),at(5,4.1),.8)
for j,o in enumerate((4.6,5.5)):X.add(nrm(bp(noise(.7),4500,11000)*np.sin(np.pi*tt(.7)/.7)**2*(1+.5*np.sin(2*np.pi*24*tt(.7)))),at(5,o),.3,(-.5,.5)[j])
# 6 wrath, thunder, march
X.add(thud(55,1.1),at(6,1.3),1.)
for o in(5.2,6.2):X.add(nrm(bp(noise(1.2),40,500)*env(1.2,((0,0),(.03,1),(.3,.5),(1.2,0)))),at(6,o),.75,.3)
for j in range(6):X.add(nrm(bp(noise(.16),200,2500)*np.exp(-tt(.16)*22)),at(6,5.05+j*.36),.35,-.4)
gallop(6,5,3,.65,.4,-.2)
# 7 gallop, skid, heroic wind
gallop(7,.05,4,.55,.65,-.2);X.add(nrm(bp(noise(.6),300,3000)*env(.6,((0,0),(.04,1),(.25,.5),(.6,0)))),at(7,2.2),.6,-.2);wind(at(7,2.9),3.2,.35);X.add(sweep(whoosh(.5,300,2200),.5,-.3),at(7,3.65),.45)
# 8 heavy steps, soft trumpet, coins, oath
for j in range(5):X.add(thud(48,.6),at(8,.2+j*.62),.75,(-1)**j*.3)
d=.9;x=tt(d);ph=2*np.pi*np.cumsum(330+260*np.sin(np.pi*(x/d)**.7)+14*np.sin(2*np.pi*31*x))/SR;X.add(nrm(bp(sum(np.sin(h*ph)/h**.7 for h in range(1,12)),500,3500))*np.sin(np.pi*x/d)**.6,at(8,.55),.26,.3)
for j in range(10):X.add(np.sin(2*np.pi*R.uniform(3200,5600)*tt(.2))*np.exp(-tt(.2)*28),at(8,.5+j*.3+R.uniform(0,.1)),.08,-.3)
spark(at(8,5.6),22,.9,.1)
# 9 stars
spark(at(9,.2),40,4.5,.08);X.add(sweep(whoosh(1.2,300,2600,.6),-.5,.5),at(9,3),.35);X.add(thud(60,1),at(9,5.2),.6);spark(at(9,5.3),40,1.2,.12)
# 10 board, answers, gallop, shot
pop(at(10,2.55),330,.3)
for j in range(6):pop(at(10,2.8+j*.09),500+60*j,.1,-.5+.2*j)
pop(at(10,3.55),620,.3);X.add(sweep(whoosh(.35,500,3000),-.4,.4),at(10,4.1),.3);pop(at(10,4.75),620,.3)
gallop(10,5.65,4,.55,.5,-.3);creak(at(10,5.75),.25);X.add(nrm(np.sin(2*np.pi*190*tt(.3))*np.exp(-tt(.3)*22)+.4*bp(noise(.3),1500,6000)*np.exp(-tt(.3)*50)),at(10,6.34),.7,-.2)
X.add(sweep(whoosh(.45,900,5000,.4),-.3,.9),at(10,6.36),.7);X.add(nrm(thud(170,.3)+.7*bp(noise(.3),900,5000)*np.exp(-tt(.3)*24)),at(10,6.7),.8,.4);cheer(at(10,6.75),1.3,.3)
# 11 approval, party
spark(at(11,.4),16,.7,.1);cheer(at(11,1.4),1.5,.26)
for j in range(16):X.add(nrm(bp(noise(.06),900,3500)*np.exp(-tt(.06)*70)),at(11,1.7+j*.3),.24,(-1)**j*.6)
spark(at(11,3.8),24,1.2,.1);cheer(at(11,5.2),1.3,.22)
# 12 cradle, hero, card
creak(at(12,.4),.1);X.add(thud(52,1.2),at(12,1.85),.9);X.add(sweep(whoosh(.7,150,1800,.5),-.4,.4),at(12,1.6),.5);spark(at(12,2.5),26,1.6,.09)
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
    m=np.zeros(N,bool);m[int(a*SR):int(z*SR)]=1;m&=sp
    x*=10**((-16+tg-lev(x*dm[:,None],m))/20)
    music+=x
tn=np.arange(N)/SR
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
ev={'braid':(0,4.5,.9),'ride':(1,.2,3),'steps':(3,.2,2),'lasso':(4,4.7,1),'climb':(4,6.2,1.8),'crack':(5,.7,.5),'hiss':(5,4.3,1),'army':(6,4.8,1.6),'skid':(7,2,.6),'elephant':(8,.2,2.5),'shot':(10,6.05,.8),'party':(11,1.5,3)}
for k,(i,o,d) in ev.items():
    m=np.zeros(N,bool);m[int((S[i]+o)*SR):int((S[i]+o+d)*SR)]=1
    print(k,'sfx-voice %.1f  sfx-music %.1f'%(lev(sf,m)-lev(V,sp),lev(sf,m)-lev(mus,m)))
wavfile.write('build/music_only.wav',SR,(np.clip(music*.5,-1,1)*32767).astype(np.int16))

for k in('san','tar'):
    for d in(-7,1,5,9,14):
        f=hz(d,293.66 if k=='san' else 146.83);x=pluck(f,2,k);F=np.abs(np.fft.rfft(x*np.hanning(len(x)),2**20));w=np.arange(len(F))*SR/2**20
        q=(w>f*.95)&(w<f*1.05);print(k,d,'cents err %.1f'%(1200*np.log2(w[q][F[q].argmax()]/f)))
w=[20*np.log10(np.sqrt((y[int(t*SR):int((t+.2)*SR)]**2).mean())+1e-9) for t in np.arange(E[12]-.4,TOT-.2,.2)];print('tail',np.round(w,1))
print('click check, max sample jump at',np.abs(np.diff(y,axis=0)).max(),np.abs(np.diff(y,axis=0)).max(1).argmax()/SR)
print('mono-sum change dB',lev(y.mean(1)*2**.5,sp)-lev(y,sp))
