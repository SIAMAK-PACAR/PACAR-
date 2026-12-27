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
# --- 0 hook: the enchanted lute, then the trap closes
def chord(B,h,ds,g=.45,up=1):
    for j,d in enumerate(ds):
        tar(B,h+j*.03,d,g,2.4)
        if up: san(B,h+j*.03,d+7 if d<8 else d,g*.8,4)
SONG=(7,8,7,5,4,5,7,8,9,8,7,5,4,3,1,3,4,5,4,None)   # the minstrel's tune, as teased at the end of ep05
def lutes(B,t0,n,q=.21,g=.5,o=0):
    for i in range(n):
        d=SONG[i%20]
        if d is not None: tar(B,t0+i*q,d+o,g,1.4)
        if i%4==0: tar(B,t0+i*q,0 if i%8==0 else 1,g*.75,1.8)
def dark(B,a,d,g=.4,cut=460): B.add(drone(d,cut=cut,fifth=.2,att=.3),a,g);B.add(drone(d,73.42*2**(134/1200),cut=360,fifth=.1,att=.8),a,g*.35)
def s0(B,a,z):
    B.add(drone(z-a+.6,cut=560,att=.2),a,.3);daf(B,a+.1,'B',.7);lutes(B,a+.15,11,.21,.54)
    c=a+2.45
    for i in range(7): tar(B,c+i*.2,(7,5,4,3,1,0,1)[i],.46,.8);daf(B,c+i*.2,'D' if i%2==0 else 't',.36+.05*i)
    h=a+3.95;daf(B,h,'B',1.);chord(B,h,(-7,0,1,4,8),.46)
sec(0,1,s0,-14.4)
# --- 1 coronation, then a knock from the night
def s1(B,a,z):
    c=a+2.6;h=a+1.35;q=.19
    B.add(drone(c-a+.2,146.83,cut=750,att=.2),a,.24);tune(B,a+.05,q,(7,9,11,9,11,12),.46,'st')
    for i in range(6): daf(B,a+.05+i*q,'DtTDtT'[i],.5)
    daf(B,h,'B',.9);chord(B,h,(0,4,7,11,14),.5);tune(B,h+.35,.17,(14,12,14,16),.42,'s')
    dark(B,c,z-c+.4,.34)
    for i,d in enumerate((0,None,1,None,3,1,0,None,1,3,4,5)):
        if d is not None: tar(B,c+.2+i*.28,d,.44,1.4)
        if i%2==0: daf(B,c+.2+i*.28,'O',.26)
    B.add(bow(hz(8),1.4,1400,.5,4.5,.014),c+2,.16)
sec(1,2,s1,-14.4)
# --- 2 the song, paradise in 6/8, then the mask falls
def s2(B,a,z):
    c=a+1.65;m=a+5.2;h=a+6.92;lutes(B,a+.05,8,.2,.5);B.add(drone(c-a+.5,cut=560,att=.3),a,.24)
    n=18;q=(m-c)/n;W=(7,None,9,11,None,12,14,12,11,9,None,11,12,None,14,16,14,12)
    for i,d in enumerate(W):
        if d is not None: san(B,c+i*q,d,.46 if i%3==0 else .34,4);tar(B,c+i*q,d-7,.34,.8)
    pat(B,c,q,'D.tTDt'*3,.42);B.add(drone(m-c+.3,146.83,cut=750),c,.22);B.add(bow(hz(11),1.7,1900,.4),c+.2,.18);B.add(bow(hz(14),1.5,1900,.3),c+1.9,.18)
    dark(B,m,z-m+.3,.44)
    for i in range(8): tar(B,m+.05+i*.21,(7,8,7,5,4,3,1,1)[i],.46,1.);daf(B,m+.05+i*.21,'O' if i%2==0 else 't',.25+.04*i)
    daf(B,h,'B',1.2);chord(B,h,(-7,0,1,4,8),.52);riz(B,h+.15,.85,1,.36,'tar',15,(1.1,.4))
sec(2,3,s2,-14.2,HALL,.4)
# --- 3 the boast climbs step by step; a blow; the colour drains
def s3(B,a,z):
    p=a+3.72;c=a+4.95;B.add(drone(p-a+.2,146.83,cut=700,att=.2),a,.24)
    for i,d in enumerate((0,4,7,None,7,8,None,9,None,11,None,12,14,None)):
        if d is not None: tar(B,a+.05+i*.24,d,.48,.9);san(B,a+.05+i*.24,d,.28)
        daf(B,a+.05+i*.24,'DtTtDtTtDtTtDT'[i],.42)
    daf(B,p,'B',1.2);chord(B,p,(-7,0,4,7,8),.52);riz(B,p+.2,.9,0,.36,'tar',14,(1,.5))
    dark(B,c,z-c+.3,.4)
    for i,d in enumerate((11,9,8,7,5,4,3,1,0)): tar(B,c+.05+i*.22,d,.44,1.);daf(B,c+.05+i*.22,'t' if i%2 else 'O',.3)
    B.add(bow(hz(8),1.8,1300,.2,7,.016),c+.1,.2)
sec(3,4,s3,-14.1)
# --- 4 gallop, warning, the march leaves
def s4(B,a,z):
    c=a+2.05;v=a+3.5;m=a+5.75;q=.14
    for i in range(14): tar(B,a+i*q,(0,4,7,0,4,8,0,4,9)[i%9],.44,.6);daf(B,a+i*q,'Dtt'[i%3],.5)
    B.add(drone(c-a+.3,cut=560),a,.32);chord(B,a+2.9,(0,4,8),.5);daf(B,a+2.9,'B',.9)
    dark(B,v,m-v+.2,.46)
    for i in range(9): tar(B,v+.05+i*.24,(1,0,1,3,1,4,3,1,0)[i],.44,.9);daf(B,v+.05+i*.24,'D' if i%3==0 else 'O',.36)
    B.add(bow(hz(1),2.1,1200,.4,5,.014),v,.2)
    for i in range(9): daf(B,m+i*.21,'DtTtDtTTD'[i],.5);tar(B,m+i*.21,(0,None,4,3,0,None,1,0,-2)[i] or 0,.42,.7)
    B.add(bow(hz(4),1.7,1700,.3),m,.24)
sec(4,5,s4,-14)
# --- 5 raid; a king in need; something wakes
def s5(B,a,z):
    c=a+3.5;m=a+5.3;h=a+6.35;q=.16;B.add(drone(c-a+.3,cut=520,fifth=.2,att=.15),a,.38)
    for i in range(22): tar(B,a+i*q,(0,0,1,0,0,1,3,1,0,1,0,-2)[i%12]+(0 if i<13 else 1),.46,.6);daf(B,a+i*q,'BtTDtTDtTDTT'[i%12],.55)
    B.add(drone(z-c+.3,cut=480),c,.3)
    for t,d in((.05,8),(.6,7),(1.15,4)): B.add(bow(hz(d),.75,1700,.12),c+t,.28);tar(B,c+t,d-7,.4,2)
    dark(B,m,z-m+.3,.46);daf(B,m+.35,'B',.7);riz(B,h-.5,.5,0,.4,'tar',15,(.3,1.4));daf(B,h,'B',1.3);chord(B,h,(-7,0,1,4,8),.52);B.add(bow(hz(0),1.2,1300,.08),h,.26)
sec(5,6,s5,-13.9)
# --- 6 quiet camp, then the cloud and the stones
def s6(B,a,z):
    c=a+1.3;m=a+2.75;h=a+4.75
    tune(B,a+.05,.27,(7,9,8,7,4),.4,'s');dark(B,a,z-a+.3,.36);B.add(bow(hz(1),2.6,1200,.8,5,.016),c,.22)
    for i in range(8): daf(B,m+i*.2,'D' if i%2==0 else 'O',.36+.05*i);tar(B,m+i*.2,(0,1,0,3,1,4,3,1)[i],.46,.8)
    daf(B,m,'B',1.)
    for i in range(12): daf(B,h+i*.14,'BtTDtTBTtDTT'[i],.7);tar(B,h+i*.14,(1,0,1,3,1,0,4,3,1,3,1,0)[i],.48,.6)
sec(6,7,s6,-13.8)
# --- 7 a bright morning that goes out
def s7(B,a,z):
    c=a+1.6;m=a+3.1;k=a+4.7;B.add(drone(z-a+.4,cut=600,att=.5),a,.26)
    for t,d in((.05,7),(.35,9),(.65,11),(.95,12)): san(B,a+t,d,.42,4)
    for t,d in((0,8),(.5,5),(1.,3)): tar(B,c+t,d,.44,1.6)
    B.add(bow(hz(8),1.5,1500,.2,6,.014),m,.24);riz(B,m,1.3,1,.32,'tar',12,(1,.3));daf(B,m+1.25,'B',.9)
    for t,d,l in((0,4,.9),(.9,3,.8),(1.7,1,.8),(2.5,3,.7),(3.2,0,.95)): B.add(bow(hz(d+7),l+.25,1700,.2),k+t,.3,.1);tar(B,k+t,d,.42,2);daf(B,k+t,'O',.3)
sec(7,8,s7,-14.6,HALL,.45)
# --- 8 roar; twelve thousand
def s8(B,a,z):
    r=a+.45;c=a+2.35;m=a+4;dark(B,a,z-a+.3,.5);daf(B,r,'B',1.3);chord(B,r,(-7,0,1,4),.5,0);riz(B,r+.3,1.4,0,.38,'tar',15,(1.2,.5))
    for i,d in enumerate((1,0,1,3,1,0,-2)): tar(B,c+.05+i*.23,d,.48,.8);daf(B,c+.05+i*.23,'D' if i%2==0 else 'T',.42)
    for i in range(18): daf(B,m+i*.185,'DtTDtTBtTDtTDTTDTT'[i],.4+.018*i);tar(B,m+i*.185,(0,0,1,0,0,3,1,1,4,3,1,4,5,4,3,1,1,0)[i],.42+.006*i,.7)
sec(8,9,s8,-13.9)
# --- 9 tiptoe, then remorse
def s9(B,a,z):
    c=a+3.25;h=a+5.85;B.add(drone(z-a+.4,cut=560,att=.5),a,.26)
    for i,d in enumerate((0,None,1,None,3,None,1,0,None,1,3,None)):
        if d is not None: tar(B,a+.1+i*.26,d+7,.4,.5)
        if i%2==0: daf(B,a+.1+i*.26,'t',.3)
    for t,d,l in((0,9,.7),(.7,8,.6),(1.3,7,.6),(1.9,5,.7)): B.add(bow(hz(d),l+.2,1800,.15),c+t,.3,.1);tar(B,c+t,d-7,.42,2)
    daf(B,h,'D',.6);chord(B,h,(0,4,7,8),.42);B.add(bow(hz(11),1.1,1900,.15),h,.26)
sec(9,10,s9,-14.6,HALL,.42)
# --- 10 two roads: a winding tune, a straight one; the answer
def s10(B,a,z):
    l=a+2.75;s_=a+4.6;k=a+5.6;h=a+7.4;r=a+8.35;B.add(drone(l-a+.3,146.83,cut=700,att=.3),a,.24)
    for i,d in enumerate((4,7,None,8,7,None,9,11,None,9)):
        if d is not None: tar(B,a+.05+i*.27,d,.46,1.1)
        if i%3==0: daf(B,a+.05+i*.27,'O',.32)
    B.add(drone(k-l+.2,cut=620),l,.26)
    for i in range(8): san(B,l+.15+i*.21,(7,9,8,11,9,12,11,14)[i],.42,3)
    for i in range(5): tar(B,s_+i*.19,(0,4,7,11,14)[i],.5,.7);daf(B,s_+i*.19,'D',.4)
    dark(B,k,h-k+.2,.46);riz(B,k+.1,1.5,1,.36,'tar',14,(.5,1.2));daf(B,k+.05,'B',.8)
    for i in range(5): daf(B,h+i*.19,'DtTTT'[i],.36+.08*i);tar(B,h+i*.19,(0,1,3,4,5)[i],.46,.7)
    daf(B,r,'B',1.2);chord(B,r,(-7,0,4,7,11,14),.54)
sec(10,11,s10,-14.1)
# --- 11 tender goodbye, then the heroic gallop darkens
def s11(B,a,z):
    c=a+2.85;m=a+5.3;B.add(drone(c-a+.4,146.83,cut=650,att=.4),a,.24)
    for t,d,l in((.05,7,.75),(.8,9,.65),(1.45,8,.6),(2.05,7,.75)): B.add(bow(hz(d),l+.2,1800,.15),a+t,.3);san(B,a+t,d,.36,4);san(B,a+t+.3,d+4,.26,4)
    q=.143;n=int((z-c)/q)
    for i in range(n):
        k=c+i*q;dk=k>m;tar(B,k,(7,11,14,8,11,14,9,12,16)[i%9]-(7 if dk else 0),.46,.6);tar(B,k,(0,0,1)[i%3],.36,.6);daf(B,k,'DtT'[i%3],.58)
    daf(B,c,'B',1.);B.add(bow(hz(11),2.2,1900,.2),c+.1,.24);dark(B,m-.2,z-m+.4,.46)
sec(11,12,s11,-13.9)
# --- 12 seven drums, seven dangers; the title
def s12(B,a,z):
    dark(B,a,3.2,.4,520)
    for i in range(7): t=a+.42+i*.34;daf(B,t,'D' if i<6 else 'B',.5+.07*i);tar(B,t,(0,1,3,4,5,7,8)[i],.5,1.2);san(B,t,(0,1,3,4,5,7,8)[i]+7,.3,3)
    h=a+3.05;daf(B,h,'B',1.1);chord(B,h,(-7,0,4,7,11,14),.5);B.add(drone(z-h+.2,146.83,cut=620,att=.3,rel=2),h,.24)
    tune(B,h+.45,.27,(14,None,12,11,9,11,12),.42,'st');B.add(bow(hz(7),1.8,1800,.3),h+.4,.2);e=E[12]+.05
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
# 0
spark(.3,14,1.2,.08);swish(0,2.3)
for j in range(5):clink(2.9+j*.2,.16+.03*j,-.5+j*.25,3)
clank(at(0,3.8),.6,0);X.add(thud(48,1.1),at(0,3.82),1.);clink(at(0,3.9),.3,.2,6);pop(4.2,420,.2,-.4);pop(4.35,500,.2,0);pop(4.5,460,.2,.4)
# 1
X.add(sweep(whoosh(.55,2400,300),0,0),at(1,.8),.4);clank(at(1,1.35),.35,0);spark(at(1,1.4),24,.9,.11);cheer(at(1,1.45),1.2,.22);swish(1,2.45,.5,.3)
creak(at(1,2.95),.5);creak(at(1,3.3),.45);X.add(thud(58,.9),at(1,3.72),.7);wind(at(1,2.9),3.2,.25);steps(1,[3.8+j*.4 for j in range(6)],.34)
# 2
swish(2,1.55,.8,.45);spark(at(2,1.7),20,1.2,.09)
for j,p in((2.0,-.5),(2.5,.4),(3.2,-.2),(4.1,.5),(4.7,-.4)):chirp(at(2,j),p,.13)
for j in range(4):pop(at(2,1.98+j*.18),360+j*50,.13,-.4+j*.3)
for j in range(9):pop(at(2,3.32+j*.07),420+(j%4)*70,.1,-.6+j*.15)
swish(2,5.05);X.add(sweep(whoosh(.7,250,2600),0,0),at(2,6.4),.5);X.add(nrm(bp(noise(.5),300,5000)*np.exp(-tt(.5)*9)),at(2,6.92),.8);X.add(thud(50,1.1),at(2,6.92),1.);bigroar(at(2,7.05),.8,.34,110);pop(at(2,7.7),260,.2,.4)
# 3
for j in range(3):X.add(sweep(whoosh(.3,400,2200),-.2,.4),at(3,1.3+j*.5),.28);X.add(nrm(thud(95,.25)),at(3,1.65+j*.5),.5,.3)
spark(at(3,2.75),12,.6,.08);swish(3,3.15,.4,.3);X.add(sweep(whoosh(.3,2600,400),.3,0),at(3,3.5),.5);X.add(thud(48,1.2),at(3,3.72),1.2);X.add(nrm(bp(noise(.35),700,6000)*np.exp(-tt(.35)*15)),at(3,3.72),.6)
for j in range(4):X.add(nrm(bp(noise(.08),900,5000)*np.exp(-tt(.08)*45)),at(3,3.85+j*.1),.35,-.3+j*.2)
swish(3,4.8);X.add(sweep(whoosh(1.2,2200,200),0,0),at(3,5.2),.3)
for j in range(3):pop(at(3,5.8+j*.14),300+j*40,.2,-.4+j*.4)
for j in range(12):X.add(nrm(bp(noise(.04),1200,4000)*np.exp(-tt(.04)*90)),at(3,5.9+j*.09),.12,R.uniform(-.5,.5))
# 4
run(4,.1,5,.8,0);neigh(at(4,1.5),.18,.2);wind(at(4,0),2.1,.22);swish(4,1.9);pop(at(4,2.85),340,.28,-.2);X.add(sweep(whoosh(.8,200,1800),-.4,.4),at(4,3.4),.45);rumble(at(4,3.5),2.3,.5);bigroar(at(4,4.0),1.4,.26,62)
swish(4,5.6);march(4,5.8,1.8,.4,.21);run(4,5.9,4,.4,.3)
# 5
run(5,.05,5,.6,-.2);run(5,.25,5,.5,.3);neigh(at(5,.9),.13,.3);cheer(at(5,.5),1.7,.22);X.add(nrm(whoosh(.6,200,1800)),at(5,2.05),.5);crackle(at(5,2.1),3.1,.32);march(5,2.4,1.1,.34,.2);swish(5,3.35,.5,.3)
for j in range(7):steps(5,[4.5+j*.12],.26,-.3-j*.05)
rumble(at(5,5.3),2.3,.6);pop(at(5,5.62),130,.35,0);X.add(thud(42,1.4),at(5,6.35),1.2)
for j in range(5):rock(at(5,6.45+j*.17),.4,-.5+j*.25)
bigroar(at(5,6.75),.95,.42)
# 6
crackle(at(6,0),2.7,.18);wind(at(6,.8),5.5,.45);rumble(at(6,1.2),3.4,.5);thunder(at(6,3.2),.9);thunder(at(6,3.82),.8);bigroar(at(6,3.0),1.3,.42);swish(6,4.2,.4,.3)
for j in range(16):rock(at(6,4.35+.35+j*.1+.36),.5+.2*R.uniform(0,1),R.uniform(-.7,.7))
for j in range(4):clank(at(6,5.1+j*.3),.22,-.5+j*.3)
thunder(at(6,5.33),.7);creak(at(6,5.2),.4);creak(at(6,5.45),.35)
# 7
chirp(at(7,.3),-.4,.14);chirp(at(7,.95),.4,.12);pop(at(7,1.55),420,.16,0)
for j in range(3):pop(at(7,2.0+j*.2),260+j*30,.18,.2+j*.2)
X.add(sweep(whoosh(1.4,2600,150),0,0),at(7,3.1),.6);X.add(thud(44,1.2),at(7,4.3),.8);steps(7,[4.9+j*.63 for j in range(5)],.24,-.2);X.add(nrm(thud(100,.16)),at(7,6.05),.4,.5);clank(at(7,7.45),.4,-.1);clank(at(7,7.62),.2,-.1);wind(at(7,4.6),4.2,.2)
# 8
bigroar(at(8,.42),1.8,1.);X.add(thud(42,1.4),at(8,.45),1.2);rumble(at(8,.4),2.,.7)
for j in range(6):rock(at(8,.7+j*.24),.4,-.6+j*.24)
clink(at(8,2.5),.3,-.5,7);clink(at(8,3.1),.22,-.5,5);bigroar(at(8,2.6),1.2,.3,88);swish(8,3.85)
for j in range(14):X.add(nrm(thud(R.uniform(66,96),.3)),at(8,4.15+j*.11),.45,R.uniform(-.7,.7))
for j in range(12):pop(at(8,4.5+j*.1),420+j*22,.09,0)
clank(at(8,5.75),.35,0);clink(at(8,6.2),.25,0,8)
# 9
for j in range(3):purr(at(9,.15+j*1.05),.9,.34,46)
clink(at(9,.65),.16,-.4,3);X.add(nrm(bp(noise(.25),1500,6000))*env(.25,((0,0),(.05,1),(.25,0))),at(9,1.05),.22,-.1);steps(9,[1.65+j*.3 for j in range(5)],.18,.3)
X.add(nrm(bp(noise(.45),3500,9000))*env(.45,((0,0),(.08,1),(.35,.8),(.45,0))),at(9,1.85),.14,.3);swish(9,3.1);X.add(nrm(bp(noise(.35),900,5000))*env(.35,((0,0),(.1,1),(.2,.3),(.35,0))),at(9,3.45),.3,-.3)
for j in range(4):pop(at(9,3.45+j*.09),380+j*60,.13,.1+j*.1)
for t in(4.6,5.2):pop(at(9,t),900,.12,.3)
clink(at(9,5.95),.4,-.4,7);clink(at(9,6.05),.4,.4,7);wind(at(9,5.8),1.4,.25)
# 10
X.add(nrm(thud(110,.2)),at(10,1.65),.5);creak(at(10,1.7),.2);swish(10,2.6,.5,.3)
for j in range(9):X.add(nrm(bp(noise(.09),1800,6000))*env(.09,((0,0),(.03,1),(.09,0))),at(10,3.05+j*.18),.16,-.5+j*.05)
pop(at(10,3.7),360,.22,-.4);X.add(sweep(whoosh(.7,400,3200),0,.2),at(10,4.7),.45);pop(at(10,4.75),460,.22,.4);X.add(sweep(whoosh(.7,250,1200),.4,.4),at(10,5.6),.4);roar(at(10,5.85),1.1,.32)
for j in range(3):bigroar(at(10,6.0+j*.3),.6,.2,90+j*22)
swish(10,7.2);X.add(sweep(whoosh(.35,400,3000),-.3,.3),at(10,8.25),.45);X.add(thud(50,1.1),at(10,8.42),1.);spark(at(10,8.5),18,.8,.1)
# 11
chirp(at(11,.4),.5,.1);wind(at(11,0),2.9,.15)
for t in(.5,1.1,1.7):pop(at(11,t),880,.09,-.3)
neigh(at(11,1.9),.18,.3,.7);run(11,2.1,2,.4,.3);swish(11,2.7);run(11,2.85,9,.95,0);X.add(sweep(whoosh(1.3,1800,120),.6,-.4),at(11,5.0),.6);wind(at(11,5.0),2.,.45);thunder(at(11,5.7),.4);bigroar(at(11,6.0),.9,.24,58)
# 12
for j in range(7):pop(at(12,.2+j*.34),300+j*45,.24,-.5+j*.16)
roar(at(12,.25),.6,.2);X.add(nrm(bp(noise(.5),2500,8000))*env(.5,((0,0),(.1,1),(.5,0))),at(12,.9),.16,.4);bigroar(at(12,2.25),.8,.34);swish(12,2.75,.6,.4);X.add(thud(45,1.3),at(12,3.05),.9);spark(at(12,3.1),24,1.2,.1);neigh(at(12,3.7),.12,.1,.7);wind(at(12,3.0),4.2,.18)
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
ev={'lock':(0,3.8,.6),'div':(2,6.9,.8),'fist':(3,3.7,.6),'stones':(6,5.1,1.2),'roar':(8,.45,1.5),'guards':(8,4.2,1.5),'gallop':(11,3,2)}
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
