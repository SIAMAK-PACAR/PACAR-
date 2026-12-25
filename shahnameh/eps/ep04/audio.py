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
# --- 0 hook: big low question, then a comic squeeze
def s0(B,a,z):
    c=3.1;B.add(drone(z-a+.6,cut=600,att=.3),a,.35);daf(B,a+.25,'B',.8);daf(B,a+1.4,'B',.5)
    tune(B,a+.35,.3,(0,1,3,4,3,1,0,4),.5,'st');n=8;q=(z-c)/n
    for i,d in enumerate((7,None,8,7,10,None,9,8)):
        if d is not None: tar(B,c+i*q,d,.48,.7);tar(B,c+i*q,d-7,.35,.7)
        daf(B,c+i*q,'O' if i%2==0 else 't',.45)
sec(0,1,s0,-14.5)
# --- 1 warm couple; tilting scale; fading days
def s1(B,a,z):
    c=a+2.05;m=a+4.6;B.add(drone(z-a+.3,146.83,cut=700),a,.2)
    tune(B,a+.05,.25,(7,9,11,12,11,9,8,9),.45,'s');B.add(bow(hz(9),1.8,1900,.3),a+.1,.18)
    q=.32
    for i,d in enumerate((7,9,11,9,1,0,-2,0)): tar(B,c+i*q,d,.46,.9);daf(B,c+i*q,'O' if i%2 else 'D',.4)
    for i,d in enumerate((11,9,8,7,5,4)): san(B,m+i*.36,d,.42-.03*i,4)
    B.add(bow(hz(4),z-m,1500,.3,5,.01),m,.22);B.add(bow(hz(1),z-m-1,1400,.4,5,.01),m+1,.16)
sec(1,2,s1,-14.8)
# --- 2 sorrow, silence, then sudden light
def s2(B,a,z):
    c=a+2.78;h=a+4.2;f=a+5.4;B.add(drone(h-a+.3,cut=480,fifth=.2),a,.36);daf(B,a+1.3,'B',.7)
    for t,d,l in((.1,4,1.2),(1.3,3,1.4),(2.8,8,.7),(3.4,7,.9)): B.add(bow(hz(d),l+.2,1500,.2,5.5,.012),a+t,.28,.1)
    for t,d in((.1,0),(2.8,1),(3.4,0)): tar(B,a+t,d,.4,2.2)
    daf(B,h,'D',.7);tune(B,h,.15,(7,8,9,11,12,14,16,14),.42,'st');B.add(drone(z-h+.3,146.83,cut=800,att=.1),h,.25)
    for j,d in enumerate((0,4,7,9,11,14,18)): san(B,f+j*.06,d,.44,4,(j-3)*.2)
    B.add(bow(hz(14),z-f,2100,.1),f,.2)
sec(2,3,s2,-14.8,HALL,.4)
# --- 3 fire pulse; storm; arrival
def s3(B,a,z):
    c=a+3.8;h=a+5.15;q=.2375
    for i in range(16): tar(B,a+i*q,(0,4,3,4,0,4,1,3)[i%8],.36+.008*i,.6);daf(B,a+i*q,'D' if i%4==0 else 't',.35+.012*i)
    B.add(drone(z-a+.3,cut=560),a,.35);riz(B,c,1.3,1,.45,'tar',15,(.3,1.3));B.add(bow(hz(1),1.4,1300,.2,6.5,.014),c,.2)
    daf(B,h,'B',1.)
    for j,d in enumerate((-7,0,4,7,9,11,14)): tar(B,h+j*.03,d,.45,2.4);san(B,h+j*.03,d+7 if d<9 else d,.35,4)
    tune(B,h+.35,.17,(14,16,14,12,11,12,14),.42,'s')
sec(3,4,s3,-14)
# --- 4 calm voice, heroic vision, bowing lion
def s4(B,a,z):
    c=a+2.9;l=a+5.35;B.add(drone(z-a+.3,146.83,cut=700,att=.6),a,.24)
    for j,(t,d) in enumerate(((.1,7),(.5,9),(1.0,11),(1.95,14),(2.4,12))): san(B,a+t,d,.44,4)
    B.add(bow(hz(7),1.7,1700,.4),a+.1,.2)
    q=.35;daf(B,c,'B',.9)
    for i,d in enumerate((7,7,9,11,11,12,14)): tar(B,c+i*q,d,.5);tar(B,c+i*q,d-7,.42);daf(B,c+i*q,'D' if i%2==0 else 'T',.55)
    for t,d,k in((0,14,.7),(.7,12,.5),(1.2,11,.95)): B.add(bow(hz(d),k+.15,1900,.12),l+t,.26,.1);tar(B,l+t,d-7,.42,2.2)
sec(4,5,s4,-14.2)
# --- 5 three careful steps
def s5(B,a,z):
    B.add(drone(z-a+.4,146.83,cut=650,att=.6),a,.22);n=int((z-a)/.29)
    for i in range(n): san(B,a+i*.29,(7,11,9,12)[i%4]+(0,0,1,2)[min(3,int((a+i*.29-a)/1.85))],.3,3,np.sin(i)*.5)
    for t,d in((2.35,0),(4.15,1),(5.85,4)):
        daf(B,a+t,'B',.5)
        for j in range(3): tar(B,a+t+j*.05,d+j*2,.44,2.2)
    B.add(bow(hz(7),z-a-2.3,1500,.6),a+2.3,.15)
sec(5,6,s5,-15,DREAM,.4)
# --- 6 steps, burst of joy, playful lion cub
def s6(B,a,z):
    c=a+1.85;m=a+4.12;q=.23
    for i in range(8): tar(B,a+i*q,(0,4,1,4,3,4,1,4)[i],.4,.6);daf(B,a+i*q,'O' if i%2==0 else 't',.34)
    B.add(drone(z-a+.3,cut=700),a,.24);daf(B,c+.55,'B',.9);riz(B,c,.5,7,.35,'san',16,(.3,1.2));tune(B,c+.55,.19,(11,12,14,16,14,12,11,12,14),.5,'st',3);pat(B,c+.55,.095,'D.tTD.tT'*2,.55)
    k=(z-m)/12
    for i,d in enumerate((11,None,9,11,None,9,12,11,9,8,9,7)):
        if d is not None: san(B,m+i*k,d,.44);tar(B,m+i*k,d,.38,.8)
    pat(B,m,k,'D.tO.tD.tOtt',.42)
sec(6,7,s6,-14.2)
# --- 7 healing, waking, naming
def s7(B,a,z):
    c=a+3.0;r=a+4.8;m=a+7.1;h=a+8.3-.02;B.add(drone(z-a+.3,146.83,cut=700,att=.8),a,.22)
    for i in range(11): san(B,a+.1+i*.26,(14,12,11,9,11,12,14,16,14,12,11)[i],.32,4,np.sin(i*.8)*.6)
    for t,d,l in((0,7,.8),(.8,9,.9),(1.8,11,.7),(2.5,12,1.5)): B.add(bow(hz(d),l+.2,1800,.2),c+t,.24,.1);san(B,c+t,d-3,.32,4)
    tune(B,r+.7,.22,(11,12,14,12,11,9,8,7),.42,'st');q=.3
    for i in range(4): daf(B,m+i*q,'D' if i%2==0 else 'T',.4+.08*i);tar(B,m+i*q,(4,7,9,11)[i],.45)
    daf(B,h,'B',1.)
    for j,d in enumerate((-7,0,4,7,11,14)): tar(B,h+j*.02,d,.48,2.4);san(B,h+j*.02,d+7 if d<8 else d,.4,4)
sec(7,8,s7,-14.5,HALL,.4)
# --- 8 sewing dance, toy parade, caravan
def s8(B,a,z):
    c=a+3.35;m=a+5.6;q=3.35/18
    for i,d in enumerate((7,None,9,8,None,7,8,None,11,9,None,8,9,11,9,8,7,8)):
        if d is not None: tar(B,a+i*q,d,.46 if i%3==0 else .34,.8);san(B,a+i*q,d,.2)
    pat(B,a,q,'D.tOtt'*3,.42);B.add(drone(z-a+.3,cut=700),a,.22)
    k=2.25/8
    for i,d in enumerate((11,11,12,14,12,11,9,11)): san(B,c+i*k,d,.5);tar(B,c+i*k,d-7,.45);daf(B,c+i*k,'D' if i%2==0 else 'T',.5)
    k=(z-m)/12;tune(B,m,k,(7,9,11,11,12,11,9,8,9,11,9,7),.5,'st',3);pat(B,m,k/2,'D.tTD.tT'*3,.55)
sec(8,9,s8,-14)
# --- 9 pause, leap, proud laugh
def s9(B,a,z):
    h=a+1.22;c=a+3.15;tune(B,a+.05,.29,(4,3,1,0),.42,'t');B.add(drone(z-a+.3,cut=600),a,.25)
    for j in range(7): san(B,h+j*.06,(7,8,9,11,12,14,16)[j],.42)
    daf(B,h+.5,'B',.9);tune(B,h+.6,.2,(14,12,11,12,14,None),.44,'st');k=(z-c)/6
    for i,d in enumerate((7,11,14,14,12,14)): tar(B,c+i*k,d,.48);tar(B,c+i*k,d-7,.44);daf(B,c+i*k,'D' if i%3==0 else 'T',.6)
sec(9,10,s9,-14)
# --- 10 busy kitchen 6/8
def s10(B,a,z):
    n=30;q=(z-a)/n;W=(7,None,8,9,None,8,7,8,9,11,None,9,12,None,11,9,8,9,11,None,12,14,None,12,11,9,8,9,8,7)
    for i,d in enumerate(W):
        if d is not None: tar(B,a+i*q,d,.48 if i%3==0 else .35,.7);san(B,a+i*q,d,.2)
        if i%6==0: tar(B,a+i*q,(0,4,0,1,0)[i//6],.42,1.2)
    pat(B,a,q,'D.tOtt'*5,.5);B.add(drone(z-a+.3,cut=650),a,.18)
sec(10,11,s10,-14,ROOM,.35)
# --- 11 danger, the young hero, the blow
def s11(B,a,z):
    b_=a+2.45;c=a+4.45;l=a+7.25;h=a+8.3;B.add(drone(h-a+.2,cut=500,fifth=.2),a,.42)
    for i in range(4): tar(B,a+.1+i*.58,(0,1,0,-2)[i],.5,1.6);tar(B,a+.1+i*.58,(0,1,0,-2)[i]-7,.45,1.6);daf(B,a+.1+i*.58,'B',.55)
    daf(B,b_,'B',1.);riz(B,b_,1.9,1,.42,'tar',14,(1.2,.8));q=.2
    for i in range(9): daf(B,b_+i*q,'D' if i%2==0 else 'T',.5)
    for i,d in enumerate((0,4,7,7,8,7,10,11)): tar(B,c+i*.35,d,.52);tar(B,c+i*.35,d-7,.42);daf(B,c+i*.35,'D' if i%2==0 else 't',.55)
    riz(B,l,.95,4,.45,'tar',16,(.4,1.4));B.add(bow(hz(8),1,1500,.3),l,.2)
    daf(B,h,'B',1.2)
    for j,d in enumerate((-7,0,4,7,11,14)): tar(B,h+.05+j*.03,d,.5,2.2);san(B,h+.05+j*.03,d+7 if d<8 else d,.38,3)
    tune(B,h+.45,.17,(14,12,14,16),.45,'st');B.add(drone(z-h+.3,146.83,cut=800,att=.1),h,.25)
sec(11,12,s11,-13.8)
# --- 12 a light question, then the promise of Rakhsh
def s12(B,a,z):
    c=a+4.4;q=.3
    for i,d in enumerate((7,None,8,9,None,11,None,4,3,1,0,None,1,3)):
        if d is not None: tar(B,a+.1+i*q,d,.46,.8)
        if i%2==0: daf(B,a+.1+i*q,'O' if i%4==0 else 't',.38)
    B.add(drone(z-a-.3,146.83,cut=650,att=.6,rel=1.8),a,.2);h=a+5.15;daf(B,c,'D',.6);k=.16
    for i in range(12): pat(B,c+i*.32,.107,'D.t',.3) if c+i*.32<E[12]-.1 else None
    for d in(-7,0,4,7,11): tar(B,h+.012*(d+7),d,.46,2.5);san(B,h+.012*(d+7),d,.4,4)
    tune(B,h+.5,.3,(9,11,12,11,14),.4,'s');e=E[12]+.05
    for j,d in enumerate((0,4,7,9,11,14)): san(B,e+j*.07,d,.34,4,(j-2.5)*.2)
    tar(B,e,-7,.4,2.4);tar(B,e,0,.35,2.4);daf(B,e,'D',.35)
sec(12,13,s12,-15,DREAM,.4)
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
def trumpet(t,g=.28,p=.2,d=.9):
    x=tt(d);ph=2*np.pi*np.cumsum(330+260*np.sin(np.pi*(x/d)**.7)+14*np.sin(2*np.pi*31*x))/SR;X.add(nrm(bp(sum(np.sin(h*ph)/h**.7 for h in range(1,12)),500,3500))*np.sin(np.pi*x/d)**.6,t,g,p)
def crackle(t,d,g=.2):
    X.add(nrm(bp(noise(d),200,900))*env(d,((0,0),(.3,1),(d-.3,.8),(d,0))),t,g*.7)
    for j in range(int(d*14)):X.add(nrm(bp(noise(.02),1500,8000)*np.exp(-tt(.02)*200)),t+R.uniform(0,d),g*R.uniform(.3,1),R.uniform(-.4,.4))
def clank(t,g=.4,p=.3):
    x=tt(.35);X.add(nrm(sum(np.sin(2*np.pi*f*x)*np.exp(-x*k) for f,k in((1250,14),(2130,18),(3370,24),(4710,30)))+.4*bp(noise(.35),2000,8000)*np.exp(-x*60)),t,g,p)
def purr(t,d=1.1,g=.4,f=62):  # soft lion rumble
    x=tt(d);o=np.sign(np.sin(2*np.pi*np.cumsum(f*(1+.35*np.sin(np.pi*x/d)))/SR))+.5*noise(d)[:len(x)];X.add(nrm(bp(o,90,900))*np.sin(np.pi*x/d)**1.3,t,g,-.3)
def swish(i,o,d=.5,g=.4,p=.5):X.add(sweep(whoosh(d,300,2500),-p,p),at(i,o),g)
# 0
X.add(thud(45,1.3),at(0,.3),.9);swish(0,2.85);creak(at(0,3.3),.3);creak(at(0,4.1),.3);cry(at(0,3.3),.9,390,.22);pop(at(0,4.3),420,.2)
# 1
spark(at(1,.5),14,1.2,.08);swish(1,1.9);X.add(thud(75,.6),at(1,2.95),.85,-.4);creak(at(1,2.75),.3);swish(1,4.45,.5,.35,-.5)
# 2
X.add(sweep(whoosh(.5,1500,300),.2,0),at(2,1.2),.35);clank(at(2,1.72),.4,0);swish(2,2.6,.5,.3);wind(at(2,2.8),1.6,.3);swish(2,4.05);creak(at(2,4.95),.25);spark(at(2,5.4),34,1.4,.12)
# 3
X.add(sweep(whoosh(.7,200,1800),-.2,.2),at(3,.3),.6);crackle(at(3,.5),3.2,.22);X.add(sweep(whoosh(.6,400,4000),0,.2),at(3,2.3),.6);spark(at(3,2.4),20,1,.1);wind(at(3,3.6),2.9,.55)
X.add(nrm(bp(noise(1.2),40,500)*env(1.2,((0,0),(.03,1),(.3,.5),(1.2,0)))),at(3,4.1),.6,.2)
for j in range(5):X.add(flap(.3),at(3,4.75+j*.36),.5,-.1)
# 4
for j in range(4):X.add(flap(.3),at(4,.1+j*.7),.22,-.4)
pop(at(4,1.72),330,.25,.3);swish(4,2.75);X.add(thud(50,1.1),at(4,3.2),.9);purr(at(4,4.7),1.2,.42);purr(at(4,5.9),1.2,.3,50);spark(at(4,6.4),12,.7,.07)
# 5
for j in range(9):X.add(flap(.28),at(5,.1+j*.78),.16,.1)
for o in(2.35,4.15,5.85):pop(at(5,o),480,.3);spark(at(5,o+.1),12,.6,.08)
# 6
for j in range(4):X.add(nrm(thud(120,.12)+.3*bp(noise(.12),900,4000)*np.exp(-tt(.12)*45)),at(6,.15+j*.34),.35,-.5+.1*j)
X.add(sweep(whoosh(.7,300,2600),0,0),at(6,1.85),.5);cry(at(6,2.45),.7,400,.26);cry(at(6,3.15),.5,430,.18);cheer(at(6,2.5),1.4,.2);spark(at(6,2.4),26,1.2,.1);swish(6,3.97,.5,.3);purr(at(6,5.6),.5,.25,120);pop(at(6,5.4),520,.2,.4)
# 7
spark(at(7,.3),36,2.6,.1);swish(7,2.85,.5,.3);chirp(at(7,3.2),.4,.12);chirp(at(7,4.2),-.4,.1);pop(at(7,4.72),380,.25);swish(7,6.95);X.add(thud(52,1.1),at(7,8.27),.8);spark(at(7,8.3),26,.9,.12)
# 8
for j in range(8):X.add(sweep(whoosh(.16,1200,4500),-.2,.2),at(8,.3+j*.4),.22)
spark(at(8,3.1),12,.5,.08);swish(8,3.2);pop(at(8,3.4),300,.28);creak(at(8,4.0),.2);creak(at(8,4.8),.2);swish(8,5.45,.5,.3);gallop(8,5.65,6,.55,.5,.2)
# 9
creak(at(9,.5),.18);X.add(sweep(whoosh(.5,250,2600),.3,.2),at(9,1.2),.65);X.add(thud(70,.6),at(9,1.75),.9,.3);swish(9,3.0);clank(at(9,3.6),.3,0);cheer(at(9,3.7),.9,.16)
# 10
for j in range(10):pop(at(10,.1+j*.1),360+(j%5)*50,.1,-.6+.13*(j%10))
for j in range(3):pop(at(10,1.3+j*.33),240,.22,-.1)
swish(10,2.4,.5,.3)
for j in range(9):
    X.add(nrm(bp(noise(.07),900,4500)*np.exp(-tt(.07)*50)),at(10,2.8+j*.39),.26,-.3)
    if j%2==0:clank(at(10,2.95+j*.39),.12,.5)
# 11
for j in range(4):X.add(thud(46,.6),at(11,.15+j*.58),.8,0);clank(at(11,.4+j*.58),.16,.5)
trumpet(at(11,.7),.24);clank(at(11,2.47),.6,.4);X.add(nrm(bp(noise(.4),900,6000)*np.exp(-tt(.4)*14)),at(11,2.47),.5,.4);trumpet(at(11,2.75),.3,-.1);cheer(at(11,2.9),1.3,.16)
for j in range(5):X.add(thud(48,.5),at(11,2.7+j*.38),.7,-.1)
swish(11,4.28);X.add(thud(80,.5),at(11,5.95),.4,-.3);X.add(sweep(whoosh(.45,300,3000),-.4,.1),at(11,5.8),.55);clank(at(11,6.25),.3,-.2)
X.add(sweep(whoosh(.95,250,3600,.8),-.5,.1),at(11,7.35),.8);X.add(nrm(thud(95,.6)+.7*bp(noise(.6),700,4500)*np.exp(-tt(.6)*18)),at(11,8.27),1.);X.add(thud(42,1.1),at(11,8.6),1.,.2);spark(at(11,8.4),20,1,.1);cheer(at(11,8.6),.9,.2)
# 12
hoof(at(12,.5),.3,.2);hoof(at(12,.9),.3,.2);X.add(sweep(whoosh(.45,300,2000),-.4,.1),at(12,1.75),.45);X.add(thud(75,.5),at(12,2.2),.8);creak(at(12,2.2),.3)
x=tt(.7);X.add(nrm(bp(np.sign(np.sin(2*np.pi*np.cumsum(620-260*x/.7+60*np.sin(2*np.pi*13*x))/SR)),700,3200))*np.sin(np.pi*x/.7),at(12,2.4),.17,.4)
pop(at(12,3.05),360,.2,-.3);swish(12,4.2,.7,.4);gallop(12,4.6,5,.55,.42,0);spark(at(12,5.1),22,1.4,.09)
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
ev={'gate':(0,3,1.5),'pan':(1,2.6,.6),'fire':(3,.5,2.5),'arrive':(3,4.7,1.2),'lion':(4,4.4,1.2),'feather':(7,.2,2),'cart':(8,5.4,2),'leap':(9,1,.8),'chain':(11,2.2,1),'blow':(11,8,.8),'rakhsh':(12,4.3,2)}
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
