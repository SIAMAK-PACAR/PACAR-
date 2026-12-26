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
# --- 0 hook: a riddle on two plucks, then the scale settles
def chord(B,h,ds,g=.45,up=1):
    for j,d in enumerate(ds):
        tar(B,h+j*.03,d,g,2.4)
        if up: san(B,h+j*.03,d+7 if d<8 else d,g*.8,4)
def s0(B,a,z):
    B.add(drone(z-a+.6,cut=600,att=.2),a,.32);daf(B,a+.2,'B',.8);tune(B,a+.3,.2,(0,4,7,9,8,7),.5,'st')
    c=1.5;q=(z-c)/9
    for i,d in enumerate((11,None,9,8,9,7,None,11,14)):
        if d is not None: tar(B,c+i*q,d,.46,.8);san(B,c+i*q,d,.25)
        daf(B,c+i*q,'D' if i%3==0 else 't',.4)
sec(0,1,s0,-14.5)
# --- 1 war drums; the mace; a comic crack
def s1(B,a,z):
    m=a+2.35;c=a+4.45;x=a+6.3;q=.19
    B.add(drone(m-a+.4,cut=480,fifth=.2,att=.2),a,.4)
    for i in range(12): daf(B,a+.05+i*q,'BtTDtTDtTDTT'[i],.6);tar(B,a+.05+i*q,(0,0,1,0,0,1,3,1,0,1,0,-2)[i],.46,.6)
    B.add(bow(hz(1),2.2,1300,.3,6,.012),a,.2)
    B.add(drone(z-m+.3,146.83,cut=700),m,.22);tune(B,m+.05,.17,(4,7,8,9,11),.44,'st');chord(B,m+.95,(0,4,7,11),.5);daf(B,m+.95,'B',.8)
    for i,d in enumerate((7,None,9,8,7,None)):
        if d is not None: tar(B,c+i*.3,d,.44,.8);daf(B,c+i*.3,'O',.34)
    for i,d in enumerate((5,3,1,0)): tar(B,x+i*.13,d,.46,.8)
sec(1,2,s1,-14)
# --- 2 wide open plain, running 6/8
def s2(B,a,z):
    n=30;q=(z-a)/n;W=(7,None,9,11,None,12,14,12,11,9,None,11,12,None,14,16,14,12,11,None,9,11,12,11,9,8,9,11,12,14)
    for i,d in enumerate(W):
        if d is not None: san(B,a+i*q,d,.46 if i%3==0 else .33);tar(B,a+i*q,d-7,.38,.8)
    pat(B,a,q,'D.tTDt'*5,.55);B.add(drone(z-a+.3,146.83,cut=750),a,.2)
sec(2,3,s2,-14)
# --- 3 three tests, each falls down the scale
def s3(B,a,z):
    B.add(drone(z-a+.3,cut=600),a,.22)
    for k,(t0,h) in enumerate(((0,1.35),(1.95,2.95),(3.6,4.75))):
        n=int((h-t0)/.17)
        for i in range(n): tar(B,a+t0+i*.17,(0,1,3,4,5,7,8)[i%7]+k,.4,.6);daf(B,a+t0+i*.17,'O' if i%2==0 else 't',.3)
        daf(B,a+h+.1,'B',.9)
        for i,d in enumerate((11,9,7,4,1)): san(B,a+h+.1+i*.075,d+k,.42);tar(B,a+h+.1+i*.075,d+k-7,.36,.8)
sec(3,4,s3,-14.2,ROOM,.35)
# --- 4 lioness gallop, then tender wonder
def s4(B,a,z):
    c=a+3.35;q=.14
    for i in range(24): tar(B,a+i*q,(0,4,7,0,4,8,0,4,7,3,4,1)[i%12],.44,.6);daf(B,a+i*q,'Dtt'[i%3] if i%6 else 'D',.5)
    B.add(drone(c-a+.3,cut=560),a,.32);B.add(bow(hz(7),1.3,1900,.2),a+.9,.24);B.add(bow(hz(8),1.1,1900,.2),a+2.1,.22)
    B.add(drone(z-c+.3,146.83,cut=750),c,.24);tune(B,c+.05,.24,(7,9,11,12,14,12,11,9,11,12,14,16,14),.44,'s');B.add(bow(hz(11),1.7,1900,.4),c+.5,.2);B.add(bow(hz(14),1.3,1900,.3),c+2.1,.2)
    for t in(0,.72,1.44,2.16): daf(B,c+t,'D',.4)
sec(4,5,s4,-14.2)
# --- 5 petals
def s5(B,a,z):
    c=a+2.3;B.add(drone(z-a+.4,146.83,cut=650,att=.5),a,.24)
    for i in range(int((z-a)/.21)): san(B,a+i*.21,(7,9,11,14,12,11,9,12,16,14,11,9)[i%12],.36,4,np.sin(i*.7)*.6)
    B.add(bow(hz(7),2.2,1700,.4),a+.1,.2);B.add(bow(hz(11),1.2,1800,.25),c,.22);B.add(bow(hz(9),1.3,1800,.25),c+1.1,.2);chord(B,c,(0,4,7),.38,0)
sec(5,6,s5,-15,DREAM,.4)
# --- 6 question, shrug, and the name
def s6(B,a,z):
    c=a+2.95;m=a+6.2;h=a+7.37;B.add(drone(z-a+.3,146.83,cut=700,att=.5),a,.22)
    for t,d in((.1,7),(.45,8),(.8,9),(1.95,11),(2.2,12)): tar(B,a+t,d,.46);san(B,a+t,d,.25)
    for i,d in enumerate((4,3,1,3,None,1,0,None,1,3)):
        if d is not None: tar(B,c+i*.31,d,.44,1.2)
        if i%2==0: daf(B,c+i*.31,'O',.3)
    for i in range(6): daf(B,m+i*.19,'D' if i%2==0 else 'T',.35+.07*i);tar(B,m+i*.19,(0,1,3,4,5,7)[i],.45,.7)
    daf(B,h,'B',1.);chord(B,h,(-7,0,4,7,11,14),.5);tune(B,h+.35,.17,(14,16,14,12,14),.42,'s')
sec(6,7,s6,-14.4,HALL,.4)
# --- 7 warning, then the lion heart
def s7(B,a,z):
    h=a+3.6;B.add(drone(z-a+.3,cut=520,fifth=.3),a,.36)
    for i in range(12): tar(B,a+.05+i*.29,(0,1,0,3,1,0,1,4,3,1,0,1)[i],.4+.01*i,.8);daf(B,a+.05+i*.29,'D' if i%4==0 else 't',.36+.02*i)
    riz(B,h-.5,.5,1,.4,'tar',16,(.3,1.3));daf(B,h,'B',1.1);chord(B,h,(-7,0,4,7,8),.5);q=.2
    for i in range(7): daf(B,h+.2+i*q,'DTtDTtD'[i],.6);tar(B,h+.2+i*q,(7,8,7,4,5,4,7)[i],.46,.7)
sec(7,8,s7,-13.8)
# --- 8 throw, charge, roar, calm
def s8(B,a,z):
    c=a+2;r=a+3.4;m=a+5.2
    for i in range(8): tar(B,a+.05+i*.15,(0,4,7,8,0,4,7,9)[i],.44,.6);daf(B,a+.05+i*.15,'DtTt'[i%4],.45)
    chord(B,a+1.28,(0,4,7,11),.45);B.add(drone(r-a+.2,cut=540),a,.32);riz(B,c,1.25,1,.46,'tar',15,(.5,1.4))
    for i in range(9): daf(B,c+i*.14,'D' if i%2==0 else 'T',.4+.05*i)
    daf(B,r,'B',1.2);daf(B,r+.5,'B',.7);chord(B,r,(-7,0,4,7),.5,0);B.add(drone(m-r+.3,cut=460,fifth=.6,att=.05),r,.42);B.add(bow(hz(0),1.7,1300,.1),r,.26)
    B.add(drone(z-m+.3,146.83,cut=700),m,.22);tune(B,m,.23,(11,9,8,7,9,7,None,4),.42,'s');B.add(bow(hz(7),1.6,1700,.3),m,.2)
sec(8,9,s8,-13.9)
# --- 9 pressure builds, nothing gives
def s9(B,a,z):
    h=a+2.7;s_=a+4.6;B.add(drone(z-a+.3,cut=560),a,.3)
    for i in range(12): tar(B,a+.05+i*.2,i//2,.36+.012*i,.7);daf(B,a+.05+i*.2,'O' if i%2==0 else 't',.28+.02*i)
    daf(B,h,'B',1.1);riz(B,h,1.3,4,.36,'tar',15,(1.1,.5));B.add(bow(hz(5),1.4,1400,.2,7,.014),h,.18)
    daf(B,s_,'D',.6);chord(B,s_,(0,4,7,11,14),.44);tune(B,s_+.3,.16,(11,12,14,16,14),.42,'s')
sec(9,10,s9,-14.4)
# --- 10 the price: a proud slow theme
def s10(B,a,z):
    c=a+2.9;p=a+4.75;m=a+5.95
    for i,d in enumerate((7,None,8,9,None,11,9,None,12)):
        if d is not None: tar(B,a+.05+i*.3,d,.44,.9)
        if i%3==0: daf(B,a+.05+i*.3,'O',.32)
    B.add(drone(z-a+.4,cut=700,att=.8),a,.3)
    for t,d,l in((0,4,.6),(.55,7,.7),(1.2,8,.7),(1.85,11,1.25)): B.add(bow(hz(d),l+.2,1900,.15),c+t,.28,.1);tar(B,c+t,d-7,.4,2)
    daf(B,p,'B',1.);chord(B,p,(-7,0,4,7,11),.46);q=.33
    for i,d in enumerate((7,7,9,11,12,11,14,14)): tar(B,m+i*q,d,.48);tar(B,m+i*q,d-7,.42);daf(B,m+i*q,'D' if i%2==0 else 'T',.42+.03*i)
sec(10,11,s10,-14.2,HALL,.4)
# --- 11 joy, fire gallop, triumph
def s11(B,a,z):
    c=a+2.5;h=a+4.7;tune(B,a+.05,.155,(7,9,11,9,11,12,11,12),.46,'st');pat(B,a+.05,.155,'DtTtDtTt',.45);B.add(drone(z-a+.3,146.83,cut=750),a,.22)
    chord(B,a+1.85,(0,4,7,11,14),.46);daf(B,a+1.85,'B',.8);q=2.2/18
    for i in range(18): tar(B,c+i*q,(7,11,14,8,11,14,9,12,16)[i%9]-(0 if i<9 else 0),.44,.6);tar(B,c+i*q,(0,0,1)[i%3],.34,.6);daf(B,c+i*q,'DtT'[i%3],.6)
    daf(B,h,'B',1.2);chord(B,h,(-7,0,4,7,11,14),.5);k=(z-h-.3)/9
    for i,d in enumerate((14,None,16,14,12,11,12,14,None)):
        if d is not None: san(B,h+.3+i*k,d,.5);tar(B,h+.3+i*k,d-7,.44);B.add(bow(hz(d),k*1.4,1900,.06),h+.3+i*k,.14)
        daf(B,h+.3+i*k,'DtTDtTDTD'[i],.5)
sec(11,12,s11,-13.8)
# --- 12 the enchanted lute, then night over Mazandaran
def s12(B,a,z):
    c=a+4.3;q=.21
    for i,d in enumerate((7,8,7,5,4,5,7,8,9,8,7,5,4,3,1,3,4,5,4,None)):
        if d is not None: tar(B,a+.05+i*q,d,.46,1.4)
        if i%4==0: tar(B,a+.05+i*q,0 if i%8==0 else 1,.36,1.8);daf(B,a+.05+i*q,'O',.25)
    B.add(drone(z-a-.3,cut=560,att=.6,rel=1.8),a,.28);B.add(bow(hz(8),1.6,1400,.5,4.5,.014),a+2,.16)
    h=a+5.4;daf(B,h,'B',.9);chord(B,h,(-7,0,4,5,11),.42);tune(B,h+.5,.3,(12,11,9,8,7),.38,'s');e=E[12]+.05
    for j,d in enumerate((0,4,7,8,11)): san(B,e+j*.09,d,.34,4,(j-2)*.2)
    tar(B,e,-7,.4,2.4);daf(B,e,'D',.35)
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
def neigh(t,g=.17,p=0,d=.8,f=620):
    x=tt(d);X.add(nrm(bp(np.sign(np.sin(2*np.pi*np.cumsum(f-.42*f*x/d+60*np.sin(2*np.pi*13*x))/SR)),700,3200))*np.sin(np.pi*x/d)**.7,t,g,p)
def roar(t,d=1.6,g=.6):
    x=tt(d);o=np.sign(np.sin(2*np.pi*np.cumsum(118*(1+.35*np.sin(np.pi*x/d))+9*np.sin(2*np.pi*23*x))/SR))+.7*noise(d)[:len(x)];o=bp(o,120,520)+.8*bp(o,650,1500);X.add(nrm(o)*env(d,((0,0),(.08,1),(.7*d,.75),(d,0))),t,g,-.2)
def run(i,o,n,g=.4,p=0): gallop(i,o,n,.43,g,p)
# 0
X.add(thud(45,1.2),.25,.8);neigh(.55,.2,0,.85);swish(0,1.35);creak(1.7,.25);X.add(thud(70,.6),1.98,.7,.4);creak(2.4,.22);spark(2.75,14,.8,.09)
# 1
run(1,.1,5,.6,-.2);run(1,.3,4,.45,.3);crackle(at(1,.1),2.1,.2);cheer(at(1,.4),1.7,.2);swish(1,2.2);clank(at(1,2.95),.3,.2);X.add(sweep(whoosh(.5,300,3000),.3,0),at(1,2.95),.5);spark(at(1,3.6),14,.6,.09);swish(1,4.3,.5,.3)
pop(at(1,4.75),420,.25,.4);creak(at(1,5.6),.35);creak(at(1,5.95),.4);X.add(nrm(bp(noise(.4),700,6000)*np.exp(-tt(.4)*14)),at(1,6.22),.7,-.2);X.add(thud(62,.9),at(1,6.35),1.,-.2)
# 2
run(2,.2,9,.42,-.4);run(2,.4,9,.42,.4);run(2,4.1,4,.75,0);pop(at(2,2.35),480,.22,-.4);pop(at(2,2.95),540,.22,.4);swish(2,3.9);neigh(at(2,4.4),.13,.3)
# 3
for k,a_ in enumerate((1.35,2.95,4.75)):
    X.add(sweep(whoosh(.4,2200,300),-.1,.1),at(3,a_-.05),.4);X.add(thud(66-k*6,.8),at(3,a_+.14),1.,0);neigh(at(3,a_+.22),.12,.4,.4,520-k*60);X.add(nrm(bp(noise(.5),300,2500)*np.exp(-tt(.5)*9)),at(3,a_+.14),.4);pop(at(3,a_+.3),300,.2,.4)
for t in(.15,.45,.75,2.05,2.3,2.5,3.7,3.95,4.15):X.add(nrm(thud(120,.12)),at(3,t),.3,-.2)
# 4
run(4,.15,8,.75,0);wind(at(4,0),3.4,.25);purr(at(4,1.0),1.4,.5,58);neigh(at(4,2.6),.15,.5);swish(4,3.25);run(4,4.15,3,.4,-.4)
for j in range(8):pop(at(4,5.65+j*.055),380+j*45,.1,-.6+j*.17)
spark(at(4,6.1),14,.6,.09)
# 5
for j in range(10):pop(at(5,.38+j*.15),420+(j%4)*70,.12,-.5+j*.1)
spark(at(5,.6),24,1.4,.09);swish(5,2.15,.5,.3);wind(at(5,2.3),2.2,.15);spark(at(5,2.5),22,1.8,.08)
# 6
chirp(at(6,.4),.4,.12);chirp(at(6,1.3),-.4,.1);pop(at(6,1.95),360,.25,-.3);swish(6,2.8,.5,.3)
for j in range(3):pop(at(6,4.35+j*.3),260+j*30,.2,.2+j*.2)
swish(6,6.05);spark(at(6,6.3),12,.8,.07);X.add(thud(50,1.1),at(6,7.37),.9);spark(at(6,7.4),28,.9,.12);neigh(at(6,7.75),.1,.3,.5)
# 7
for j in range(4):X.add(nrm(thud(110,.12)),at(7,1.5+j*.16),.35,-.5)
for j in range(4):X.add(sweep(whoosh(.35,400,1800),-.6,-.3),at(7,2.0+j*.3),.3)
X.add(sweep(whoosh(.5,300,2600),-.5,.1),at(7,2.95),.45);neigh(at(7,3.55),.24,.3,.9,560);roar(at(7,3.6),1.4,.42);X.add(thud(52,1.),at(7,3.72),1.);X.add(sweep(whoosh(.9,2600,300),0,-.8),at(7,3.8),.5)
# 8
for j in range(3):X.add(sweep(whoosh(.32,400,2000),-.4,.1),at(8,.05+j*.27),.35)
X.add(sweep(whoosh(.5,300,3400),-.4,.3),at(8,.8),.65);X.add(nrm(bp(noise(.12),900,5000)*np.exp(-tt(.12)*30)),at(8,1.26),.5,.2);neigh(at(8,1.35),.14,.3,.5);swish(8,1.85);run(8,2.0,3,1.,.2);neigh(at(8,2.2),.2,.3,.8,520)
roar(at(8,3.38),1.7,.8);X.add(thud(44,1.3),at(8,3.4),1.);X.add(nrm(bp(noise(.8),300,1800))*env(.8,((0,0),(.1,1),(.8,0))),at(8,3.75),.25,.5);swish(8,5.05,.5,.25);run(8,5.2,4,.3,-.1);chirp(at(8,6.1),.3,.1)
# 9
X.add(nrm(thud(110,.15)),at(9,1.65),.4);X.add(sweep(whoosh(.4,250,2200),-.1,.1),at(9,2.35),.5);X.add(thud(46,1.2),at(9,2.7),1.)
for j in range(5):X.add(nrm(bp(noise(.08),900,5000)*np.exp(-tt(.08)*45)),at(9,2.75+j*.13),.4,-.3+j*.15)
creak(at(9,3.1),.3);creak(at(9,3.6),.3);X.add(nrm(bp(noise(.35),200,1500))*env(.35,((0,0),(.08,1),(.2,.4),(.35,0))),at(9,4.95),.35,.4);spark(at(9,4.6),20,1.1,.09)
# 10
for j in range(5):X.add(nrm(np.sin(2*np.pi*(2900+j*330)*tt(.2))*np.exp(-tt(.2)*22)),at(10,.75+j*.07),.16,-.3)
pop(at(10,1.6),360,.25,-.3);swish(10,2.75,.5,.3)
for j in range(5):pop(at(10,3.45+j*.14),400+j*50,.15,-.1+j*.15)
X.add(thud(50,1.1),at(10,4.5),.6);spark(at(10,4.55),24,1.,.1);swish(10,5.8);crackle(at(10,5.95),2.6,.15);X.add(sweep(whoosh(.5,300,3000),.5,.3),at(10,6.95),.5);clank(at(10,7.4),.22,.3)
# 11
for j in range(5):pop(at(11,.25+j*.19),300-j*8,.13,-.4)
X.add(sweep(whoosh(.55,300,3000),-.4,.1),at(11,1.25),.6);X.add(thud(78,.5),at(11,1.86),.7);swish(11,2.35);run(11,2.5,5,.9,0);X.add(sweep(whoosh(.8,200,2400),.2,-.3),at(11,2.5),.6);crackle(at(11,2.5),2.3,.34);swish(11,4.55);neigh(at(11,4.95),.22,0,.95);X.add(thud(48,1.1),at(11,4.75),.8);cheer(at(11,5.0),1.9,.2);spark(at(11,5.1),22,1.4,.09)
# 12
wind(at(12,4.1),4.4,.32);swish(12,4.15,.6,.35);X.add(thud(45,1.2),at(12,5.4),.6);purr(at(12,6.3),1.2,.2,48);spark(at(12,5.2),12,1.,.06)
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
ev={'army':(1,.1,2),'crack':(1,6.2,.6),'splat':(3,4.8,.6),'mare':(4,.3,2),'roar':(8,3.4,1.4),'press':(9,2.7,1),'fire':(11,2.5,2)}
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
