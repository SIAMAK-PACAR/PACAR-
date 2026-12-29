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
# --- helpers
def chord(B,h,ds,g=.45,up=1):
    for j,d in enumerate(ds):
        tar(B,h+j*.03,d,g,2.4)
        if up: san(B,h+j*.03,d+7 if d<8 else d,g*.8,4)
def dark(B,a,d,g=.4,cut=460): B.add(drone(d,cut=cut,fifth=.2,att=.3),a,g);B.add(drone(d,73.42*2**(134/1200),cut=360,fifth=.1,att=.8),a,g*.35)
def seq(B,t0,q,ds,g=.46,d=.9,o=0,ins='t'):
    for i,x in enumerate(ds):
        if x is None: continue
        if 't' in ins: tar(B,t0+i*q,x+o,g,d)
        if 's' in ins: san(B,t0+i*q,x+o,g*.85,3)
def strs(B,L,g=.28,cut=1800):
    for t,d,l in L: B.add(bow(hz(d),l+.2,cut,.15),t,g)
def card(B,a,n):   # chapter card: big drum, open chord, n+1 knocks
    daf(B,a+.05,'B',1.1);chord(B,a+.05,(-7,0,4,7,11),.52);B.add(drone(1.5,cut=600,att=.1),a,.3)
    seq(B,a+.35,.14,(7,8,11,12,14),.44,.8,0,'st')
    for i in range(n+1): daf(B,a+.95+(i-n)*.13,'D',.5)
LUL=(7,None,9,8,7,None,5,4,None,5,7,None)
SONG=(7,9,11,12,11,9,8,9,11,9,8,7,5,7,8,7)
def heartb(B,a,z,st=.967,g=.6):
    t=a
    while t<z-.3: daf(B,t,'D',g);daf(B,t+.24,'O',g*.7);t+=st
# --- 0 the demon with the cure in his heart
def s0(B,a,z):
    c=a+3.85;r=a+5.35;daf(B,a+.03,'B',1.3);chord(B,a+.03,(-7,0,1,4,8),.52);dark(B,a,c-a+.2,.5);heartb(B,a+.24,c)
    strs(B,[(a+.5,1,1.2),(a+1.8,4,.9),(a+2.7,8,1.1)],.26);seq(B,a+1.95,.14,(7,8,11,14),.36,2.5,0,'s')
    B.add(drone(r-c+.2,cut=520),c,.32)
    for i in range(6): tar(B,c+i*.25,(0,1,0,3,1,0)[i],.46,.7);daf(B,c+i*.25,'O',.4)
    daf(B,r,'B',1.2);chord(B,r,(-7,0,4,7,11),.54)
    for i in range(int((z-r-.2)/.143)): tar(B,r+.2+i*.143,(7,8,11,9,12,14)[i%6],.46,.6);daf(B,r+.2+i*.143,'DtT'[i%3],.5)
sec(0,1,s0,-14)
# --- 1 lights go out
def s1(B,a,z):
    card(B,a,0);c=a+1.34;dark(B,c,z-c+.3,.42,560);o=(4.75,5.95,7.05)
    for i in range(int((z-c)/.27)):
        if i%4!=3: tar(B,c+.1+i*.27,(0,3,1,0,4,3,1,3)[i%8],.44*(1-.35*i*.27/(z-c)),.8);daf(B,c+.1+i*.27,'O' if i%2 else 'D',.34)
    strs(B,[(c+.3,8,1.3),(c+1.8,7,1.2)],.24)
    for i,x in enumerate(o): daf(B,a+x,'D',.6);tar(B,a+x,(4,1,-7)[i],.52,2);san(B,a+x,(11,8,7)[i],.34,3)
sec(1,2,s1,-14.3,HALL,.42)
# --- 2 rest, then a beating
def s2(B,a,z):
    g=a+3.1;h=a+4.3;f=a+5.36;B.add(drone(g-a+.3,146.83,cut=640,att=.2),a,.24);seq(B,a+.08,.21,(7,9,11,None,12,11,9,8,None,7,5,None,4,None),.42,2.6,0,'st')
    for i in range(5): tar(B,g+.05+i*.22,(0,1,0,3,4)[i],.46,.5);daf(B,g+.05+i*.22,'t',.4)
    daf(B,h,'B',1.);chord(B,h,(0,1,4,8),.46);riz(B,h+.25,.7,1,.32,'tar',14,(1,.6))
    for i in range(int((z-f)/.13)): tar(B,f+i*.13,(7,4,8,5,9,4,11,8)[i%8],.5,.5);daf(B,f+i*.13,'DTtDTTDt'[i%8],.6)
sec(2,3,s2,-14.2)
# --- 3 riders, lasso, promise
def s3(B,a,z):
    l=a+3.46;c=a+4.33;p=a+5.72;k=a+7.2;q=.143;n=int((c-a)/q);B.add(drone(c-a+.2,cut=560,att=.15),a,.32);daf(B,a+.03,'B',1.)
    for i in range(n): tar(B,a+i*q,(0,1,3,0,4,3,1,5,4)[i%9]+(4 if a+i*q>l else 0),.48,.6);daf(B,a+i*q,'DtTDtTDTT'[i%9],.56)
    strs(B,[(a+.2,8,1.2),(a+1.7,7,1.4)],.24);daf(B,c,'B',1.3);chord(B,c,(-7,0,4,7,11),.54);seq(B,c+.3,.15,(7,8,9,11,12),.42,1)
    B.add(drone(z-p+.3,cut=560),p,.24)
    for i in range(6): tar(B,p+.05+i*.24,(4,5,4,7,5,8)[i],.42,.9);daf(B,p+.05+i*.24,'O',.32)
    chord(B,k,(0,4,7,11,14),.5);seq(B,k+.2,.13,(14,16,18,16,14,18),.36,3,0,'s');strs(B,[(k,11,1.4)],.24)
sec(3,4,s3,-13.9)
# --- 4 Arzhang
def s4(B,a,z):
    card(B,a,1);c=a+1.34;r=a+1.72;g=a+3.05;v=a+4.42;h=a+5.34;f=a+6.36;q=.135;dark(B,c,g-c,.4);daf(B,r,'B',1.3);chord(B,r,(-7,0,1,4,8),.54);riz(B,r+.25,.9,1,.36,'tar',15,(1,.6))
    for i in range(int((v-g)/q)): tar(B,g+i*q,(0,0,1,3,1,0,4,3,1,5,4,3)[i%12],.5,.6);daf(B,g+i*q,'DtTBtTDTT'[i%9],.6)
    dark(B,v,h-v+.2,.5)
    for i in range(6): tar(B,v+.02+i*.15,(0,1,3,4,5,7)[i],.5,.5);daf(B,v+.02+i*.15,'D',.4+.05*i)
    daf(B,h,'B',1.4);chord(B,h,(-7,0,4,7,11,14),.56);seq(B,h+.3,.11,(16,14,12,11,9,8),.36,1.5,0,'s')
    for i in range(int((z-f)/.143)): tar(B,f+i*.143,(7,9,11,12,11,9,14,12,11)[i%9],.48,.7);daf(B,f+i*.143,'DtT'[i%3],.52)
sec(4,5,s4,-13.8)
# --- 5 the neigh, the hope
def s5(B,a,z):
    c=a+1.55;k=a+2.3;h=a+3.85;daf(B,a+.05,'B',1.1);chord(B,a+.05,(0,4,7,11),.5);riz(B,a+.3,1.1,7,.34,'san',14,(1,.4));B.add(drone(h-c+.2,cut=520,fifth=.3),c,.3)
    for i in range(8): daf(B,c+i*.28,'D' if i%2==0 else 'O',.32+.03*i);tar(B,c+i*.28,(0,1,3,4,5,7,8,9)[i],.42,.9)
    strs(B,[(k,8,.7),(k+.7,9,.9)],.26);daf(B,h,'B',1.1);chord(B,h,(0,4,7,11,14),.54);B.add(drone(z-h+.3,146.83,cut=820,att=.1),h,.28);seq(B,h+.25,.18,(14,16,14,12,11,12,14,16),.42,3,0,'st');strs(B,[(h+.1,11,1.6)],.28)
sec(5,6,s5,-14,HALL,.42)
# --- 6 three drops
def s6(B,a,z):
    p=a+3.2;c=a+4.9;w=a+7.3;B.add(drone(p-a+.3,cut=520,att=.3),a,.26)
    for t,d,l in((.1,8,.9),(1.1,7,.9),(2.1,5,.9)): B.add(bow(hz(d),l+.25,1500,.25,5,.014),a+t,.3);tar(B,a+t,d-7,.4,2);san(B,a+t+.45,d,.3,3)
    B.add(drone(c-p+.2,cut=560),p,.24);seq(B,p+.05,.21,(4,5,7,None,8,7,5,None),.42,1.6,0,'t')
    dark(B,c,w-c+.1,.44)
    for i in range(3): t=c+.14+i*.42;daf(B,t,'D',.55);san(B,t,(7,11,14)[i],.5,4);tar(B,t,(0,4,7)[i],.44,1.5)
    strs(B,[(c+1.4,8,.9)],.24);daf(B,w,'B',1.);chord(B,w,(-7,0,4,7,11),.52);riz(B,w+.25,.9,4,.34,'tar',14,(.6,1.1))
sec(6,7,s6,-14.5,HALL,.42)
# --- 7 wait for noon
def s7(B,a,z):
    card(B,a,2);c=a+1.42;s=a+3.5;l=a+5.0;dark(B,c,s-c+.2,.38)
    for i in range(7): tar(B,c+.05+i*.29,(0,1,0,3,1,0,1)[i],.42,.6);daf(B,c+.05+i*.29,'O',.32)
    B.add(drone(l-s+.4,146.83,cut=700,att=.5),s,.26);seq(B,s+.05,.16,(0,1,3,4,5,7,8,9,11,12),.4,2.5,0,'st')
    B.add(drone(z-l+.3,cut=560),l,.22);seq(B,l,.24,LUL,.4,2.6,0,'s')
sec(7,8,s7,-14.5,HALL,.42)
# --- 8 into the dark
def s8(B,a,z):
    e=a+1.2;k=a+4.22;dark(B,a,z-a+.3,.44,420)
    for i in range(9): tar(B,a+.1+i*.42,(0,1,0,3,1,0,1,-2,0)[i],.38,1);daf(B,a+.1+i*.42,'O',.34)
    strs(B,[(e+.2,1,1.4),(e+1.8,3,1.2)],.24,1000)
    for t in(.15,.4): san(B,k+t,(8,7)[t>.2],.34,3)
sec(8,9,s8,-15,DREAM,.36)
# --- 9 the mountain wakes
def s9(B,a,z):
    m=a+1.2;e=a+1.8;f=a+2.6;r=a+5.1;dark(B,a,z-a+.3,.5);riz(B,m,1.3,0,.36,'tar',14,(.3,1.4));daf(B,e,'B',1.3);chord(B,e,(-7,0,1,4,8),.5)
    for i in range(9): daf(B,f+.05+i*.27,'D' if i%2==0 else 'O',.5);tar(B,f+.05+i*.27,(0,1,0,3,1,4,3,1,3)[i],.46,.7)
    strs(B,[(f+.2,8,1.1),(f+1.4,7,1.1)],.24,1300);daf(B,r,'B',1.4);chord(B,r,(-7,0,1,4,8,11),.56)
    for i in range(int((z-r-.3)/.15)): tar(B,r+.3+i*.15,(0,1,3,1,4,3,5,4,1)[i%9],.48,.6);daf(B,r+.3+i*.15,'DtTDtTDTT'[i%9],.52)
sec(9,10,s9,-13.9)
# --- 10 the fight
def s10(B,a,z):
    c=a+2.35;l=a+4.25;u=a+5.52;h=a+7.14;q=.143;B.add(drone(c-a+.1,cut=520,fifth=.3,att=.1),a,.36)
    for i in range(int((c-a)/q)): tar(B,a+i*q,(0,1,3,0,1,4,0,3,5)[i%9],.5,.6);daf(B,a+i*q,'BtTDtTDtT'[i%9],.6)
    B.add(drone(l-c+.2,cut=520),c,.28);heartb(B,c+.05,l,.62,.5);strs(B,[(c+.1,4,.8),(c+.95,7,.9)],.28)
    daf(B,l,'B',.8);chord(B,l,(0,4,7,11,14),.5);B.add(drone(u-l+.1,146.83,cut=850,att=.1),l,.26);seq(B,l+.2,.13,(14,16,18,16,14,18),.38,3,0,'s')
    riz(B,u,1.5,4,.42,'tar',15,(.4,1.4))
    for i in range(10): daf(B,u+i*.15,'D',.35+.05*i)
    strs(B,[(u,7,.5),(u+.5,9,.5),(u+1,11,.6)],.3);daf(B,h,'B',1.5);chord(B,h,(-7,0,4,7,11,14),.6);B.add(drone(z-h+.2,146.83,cut=800,att=.1),h+.2,.26);seq(B,h+.4,.13,(11,12,14,16,18),.42,2.5,0,'st')
sec(10,11,s10,-13.6)
# --- 11 light again
def s11(B,a,z):
    e=a+3.2;j=a+4.5;k=a+6.02;w=a+6.82;B.add(drone(e-a+.3,cut=560,att=.3),a,.26)
    for i,t in enumerate((.97,1.67,2.37)): san(B,a+t,(7,11,14)[i],.52,4);tar(B,a+t,(0,4,7)[i],.44,2);daf(B,a+t,'O',.4)
    strs(B,[(a+.2,7,.9),(a+1.2,8,.8),(a+2.1,9,1.1)],.22)
    B.add(drone(j-e+.2,146.83,cut=900,att=.5),e,.28);seq(B,e+.1,.13,(7,8,9,11,12,14,16,18),.4,3,0,'st')
    daf(B,j,'B',1.2);chord(B,j,(-7,0,4,7,11,14),.58);W=(14,16,18,16,14,12,11,12,14)
    for i in range(int((z-j-.15)/.165)): t=j+.15+i*.165;tar(B,t,W[i%9]-7,.42,.9);san(B,t,W[i%9],.3,2.5);daf(B,t,'DtTtDtTt'[i%8],.46)
    daf(B,w,'B',.9);chord(B,w,(0,4,7,11,14),.5)
sec(11,12,s11,-13.9,HALL,.4)
# --- 12 the king who wants to fly
def s12(B,a,z):
    n=a+1.15;B.add(drone(z-a+.2,146.83,cut=640,att=.3,rel=2),a,.28);seq(B,a+.05,.12,(0,3,4,7,8,11,12,14),.42,2,0,'st');daf(B,n,'B',.9);chord(B,n,(-7,0,4,7,11,14),.5)
    seq(B,n+.35,.25,(14,None,12,11,9,11,12),.42,2,0,'st');strs(B,[(n+.3,7,1.6)],.2);e=E[12]+.05
    for j,d in enumerate((0,4,7,11,14)): san(B,e+j*.09,d,.36,4,(j-2)*.2)
    tar(B,e,-7,.42,2.4);daf(B,e,'D',.4)
sec(12,13,s12,-14.8,DREAM,.36)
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
def clink(t,g=.3,p=0,n=4):   # chain links
    for j in range(n):
        d=.16;x=tt(d);f=R.uniform(2400,4200);X.add(nrm(np.sin(2*np.pi*f*x)*np.exp(-x*40)+.5*np.sin(2*np.pi*f*1.53*x)*np.exp(-x*55)+.3*bp(noise(d),3000,9000)*np.exp(-x*90)),t+j*.055+R.uniform(0,.02),g*R.uniform(.5,1),p)
def rock(t,g=.7,p=0): X.add(nrm(thud(R.uniform(58,90),.45)+.6*np.pad(bp(noise(.3),200,1800)*np.exp(-tt(.3)*18),(0,int(.45*SR)-int(.3*SR)))),t,g,p)
def rumble(t,d,g=.5): X.add(nrm(bp(noise(d),30,160)+.3*bp(noise(d),160,500))*env(d,((0,0),(.25*d,1),(.7*d,.8),(d,0))),t,g)
def thunder(t,g=.7): X.add(nrm(bp(noise(1.6),40,900)*np.exp(-tt(1.6)*3)+.6*bp(noise(1.6),900,5000)*np.exp(-tt(1.6)*18)),t,g,R.uniform(-.4,.4))
def bigroar(t,d=1.7,g=.8,f=74):
    x=tt(d);o=np.sign(np.sin(2*np.pi*np.cumsum(f*(1+.4*np.sin(np.pi*x/d))+7*np.sin(2*np.pi*19*x))/SR))+.8*noise(d)[:len(x)];o=bp(o,60,420)+.7*bp(o,500,1200);X.add(nrm(o)*env(d,((0,0),(.1,1),(.7*d,.75),(d,0))),t,g)
def march(i,o,d,g=.3,st=.42):
    for j in range(int(d/st)):X.add(nrm(thud(105,.14)+.4*bp(noise(.14),300,2500)),at(i,o+j*st),g,R.uniform(-.3,.3))
def steps(i,ts,g=.3,p=0):
    for t in ts:X.add(nrm(thud(120,.12)),at(i,t),g,p)
def snore(i,o,g=.3,p=-.3): purr(at(i,o),.75,g,44);X.add(nrm(bp(noise(.5),1200,4200))*env(.5,((0,0),(.2,1),(.5,0))),at(i,o+.8),g*.3,p)
def kick(i,o,g=.8,p=0): X.add(thud(62,.5),at(i,o),g,p);X.add(nrm(bp(noise(.12),900,5000)*np.exp(-tt(.12)*35)),at(i,o),g*.45,p)
def baa(t,g=.2,p=.3):
    x=tt(.7);f=330*(1-.12*x/.7)*(1+.06*np.sign(np.sin(2*np.pi*9*x)));X.add(nrm(bp(np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)),600,2600))*np.sin(np.pi*x/.7)**.6,t,g,p)
def flame(i,o,d,g=.5): X.add(nrm(bp(noise(d),120,1400)*(1+.5*np.sin(2*np.pi*17*tt(d))))*env(d,((0,0),(.15*d,1),(.7*d,.8),(d,0))),at(i,o),g,-.3);crackle(at(i,o),d,g*.4)
def shing(t,g=.35):
    x=tt(.9);X.add(nrm(sum(np.sin(2*np.pi*f*(1+.04*x)*x)*np.exp(-x*k) for f,k in((2900,5),(4350,6),(6100,8)))+.6*bp(noise(.9),4000,11000)*np.exp(-x*14)),t,g,.1)
def water(t,d,g=.3): X.add(nrm(bp(noise(d),700,5200)*(1+.4*np.sin(2*np.pi*5.3*tt(d))))*env(d,((0,0),(.25,1),(d-.3,.8),(d,0))),t,g,.1)
def hit(i,o,g=1.): X.add(thud(46,1.1),at(i,o),g)
def boom(t,g=.5): X.add(nrm(thud(52,.3)),t,g)
def glint(i,o,n=10,g=.1): spark(at(i,o),n,.5,g)
for i in(1,4,7): X.add(sweep(whoosh(.45,300,2600),0,0),at(i,0),.4);clank(at(i,.22),.3,0);spark(at(i,.35),14,.7,.08);swish(i,1.25,.4,.3)
# 0
bigroar(at(0,.02),1.2,.65,60);rumble(at(0,0),1.6,.4)
for j in range(4):boom(at(0,.24+j*.967),.7);boom(at(0,.46+j*.967),.4)
swish(0,1.75,.9,.35);glint(0,2.0,16,.12);swish(0,3.7);wind(at(0,3.85),1.6,.25);steps(0,[4.4+j*.2 for j in range(5)],.25);run(0,5.3,2,.7);neigh(at(0,5.7),.16,.2)
# 1
wind(at(1,1.4),6,.3);gallop(1,1.5,9,.62,.32)
for o,p in((4.75,-.4),(5.95,0),(7.05,.4)):X.add(nrm(bp(noise(.5),900,6000)*np.exp(-tt(.5)*9)),at(1,o),.4,p);X.add(thud(70,.4),at(1,o),.4,p)
# 2
for j in range(5):chirp(at(2,.2+j*.37),(-1)**j*.5,.12)
X.add(nrm(bp(noise(.8),250,1100))*env(.8,((0,0),(.35,1),(.8,0))),at(2,.95),.2,-.2);X.add(thud(80,.3),at(2,1.75),.5);snore(2,2.0,.3);snore(2,3.1,.26);steps(2,[3.2,3.45,3.7],.3,.4);swish(2,4.02,.3,.4);kick(2,4.3,.9);pop(at(2,4.36),700,.25,0)
for j in range(6):kick(2,5.42+j*.23,.5,(-1)**j*.3);pop(at(2,5.5+j*.23),500+60*j,.12,(-1)**j*.4)
# 3
run(3,.05,8,.75,.2);neigh(at(3,.5),.15,.3);shing(at(3,.7),.25);cheer(at(3,1.8),1.4,.2)
for j in range(2):X.add(sweep(whoosh(.28,500,2600),-.5,-.1),at(3,3.5+j*.2),.4)
X.add(sweep(whoosh(.45,500,3600),-.4,.5),at(3,3.9),.6);hit(3,4.32,.8);creak(at(3,4.4),.4);creak(at(3,4.8),.3);neigh(at(3,4.45),.17,.4);swish(3,5.6);pop(at(3,5.78),380,.22,-.2);creak(at(3,6.4),.16);pop(at(3,7.25),520,.24,.2);glint(3,7.4,18,.11)
# 4
run(4,1.36,1,.7,-.2);bigroar(at(4,1.72),1.1,.45,120);neigh(at(4,1.8),.16,-.3);run(4,3.05,3,.75)
for j in range(5):pop(at(4,3.2+j*.13),900-j*90,.13,.2+j*.1)
roar(at(4,4.45),.8,.6);swish(4,5.0,.35,.5);hit(4,5.34,1.);clank(at(4,5.34),.4,.2);X.add(sweep(whoosh(.8,2600,500),.1,.6),at(4,5.42),.5);glint(4,6.1,10,.12);march(4,6.38,1.5,.35,.17)
for j in range(4):roar(at(4,6.45+j*.35),.4,.16)
# 5
neigh(at(5,.04),.5,0,1.3,680);neigh(at(5,1.65),.1,.6,.9,680);clink(at(5,2.3),.25,-.3);clink(at(5,2.9),.2,-.3);pop(at(5,2.65),420,.2,-.1);swish(5,3.75);steps(5,[3.9,4.08,4.26,4.44],.35,-.3)
for j in range(5):clink(at(5,4.45+j*.12),.3,(-1)**j*.3)
cheer(at(5,4.5),1.2,.2)
# 6
for j in range(5):swish(6,.3+j*.45,.35,.16,.3)
swish(6,3.1);X.add(nrm(bp(noise(.35),2000,8000)*np.exp(-tt(.35)*12)),at(6,3.4),.2);swish(6,4.75)
for j in range(3):pop(at(6,5.03+j*.42),760+j*170,.3,-.4+j*.4);glint(6,5.05+j*.42,8,.12)
bigroar(at(6,6.3),.9,.22,70);shing(at(6,7.4),.4)
# 7
wind(at(7,1.4),2,.2);steps(7,[1.6,1.9],.2,-.4);pop(at(7,2.4),340,.24,-.2);swish(7,3.4);crackle(at(7,3.6),1.6,.12)
for j in range(4):snore(7,5.0+j*.45,.24,(-1)**j*.4)
steps(7,[5.95,6.2,6.45,6.7],.16,-.3)
# 8
snore(8,.05,.22,.4);steps(8,[.1+j*.39 for j in range(7)],.32,0);swish(8,1.05);wind(at(8,1.2),4.2,.26)
for o,p in((1.9,.5),(3.1,-.5),(4.3,.4)):pop(at(8,o),1500,.14,p);pop(at(8,o+.28),1350,.05,-p)
swish(8,2.6,.4,.25);pop(at(8,4.25),520,.18,-.1);pop(at(8,4.98),520,.18,.1)
# 9
pop(at(9,.4),1500,.12,.5);rumble(at(9,1.1),1.6,1.)
for j in range(6):rock(at(9,1.5+j*.17),.45,(-1)**j*.4)
bigroar(at(9,1.78),.9,.4,50);purr(at(9,2.8),2.0,.5,44);hit(9,5.12,.8);bigroar(at(9,5.18),1.6,.95,56);shing(at(9,5.6),.2)
for j in range(3):rock(at(9,5.8+j*.35),.4,(-1)**j*.5)
# 10
for j in range(6):kick(10,.1+j*.38,.6,(-1)**j*.2)
bigroar(at(10,.3),1.4,.42,72);creak(at(10,1.2),.3);swish(10,2.2)
for j in range(3):boom(at(10,2.4+j*.62),.6);boom(at(10,2.62+j*.62),.35)
glint(10,4.25,22,.13);X.add(sweep(whoosh(.9,250,2600),-.2,.2),at(10,5.55),.6);bigroar(at(10,5.8),1.2,.5,80);X.add(sweep(whoosh(.3,3000,300),0,.2),at(10,6.88),.8);hit(10,7.14,1.3);rumble(at(10,7.14),1.3,1.);thunder(at(10,7.16),.6)
for j in range(4):rock(at(10,7.3+j*.14),.5,(-1)**j*.5)
glint(10,7.6,20,.13)
# 11
for j,o in enumerate((.97,1.67,2.37)):pop(at(11,o),760+j*170,.34,0);glint(11,o,9,.13)
swish(11,3.1);X.add(sweep(whoosh(1.2,300,4200,.75),0,0),at(11,3.3),.4);glint(11,3.7,20,.1);hit(11,4.5,.5);cheer(at(11,4.55),1.6,.32);clank(at(11,5.13),.16,0);swish(11,5.9);clank(at(11,6.83),.24,0);glint(11,6.85,16,.12);cheer(at(11,6.95),1.4,.24)
# 12
wind(at(12,0),5.2,.4)
for j in range(12):X.add(flap(.3,120,1300),at(12,.2+j*.42),.4,(-1)**j*.45)
for o,p in((.5,.5),(1.7,-.5),(3.6,.4)):
    x=tt(.6);X.add(nrm(np.sin(2*np.pi*np.cumsum(2500-900*x/.6+60*np.sin(2*np.pi*22*x))/SR))*np.sin(np.pi*x/.6)**.7,at(12,o),.12,p)
X.add(thud(45,1.),at(12,1.17),.6)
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
ev={'roar0':(0,.1,1.),'neigh':(5,.1,1.2),'hit':(4,5.4,.7),'mountain':(9,1.3,1.2),'slam':(10,7.2,.7),'drops':(11,1,1.4)}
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
