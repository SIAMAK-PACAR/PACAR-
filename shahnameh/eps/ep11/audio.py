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

def stomp(B,a,z,q,n,p,g=.48,o=0):   # driving tar line with frame drum
    for i in range(int((z-a)/q)): tar(B,a+i*q,n[i%len(n)]+o,g,.6);daf(B,a+i*q,p[i%len(p)],.54)
SOAR=(7,None,9,11,None,12,14,None,12,11,None,9,11,None,None,None)
# --- 0 one before an army
def s0(B,a,z):
    c=a+1.75;h=a+3.72;f=a+5.62;daf(B,a+.03,'B',1.15);chord(B,a+.03,(-7,0,1,4,8),.56);stomp(B,a+.1,c,.143,(0,3,1,4,3,5,4,8),'DTtDTTDt',.5);dark(B,c,h-c+.1,.44)
    for i in range(7): daf(B,c+i*.28,'D',.5+.05*i);tar(B,c+i*.28,(0,1,0,3,1,4,5)[i],.46,.7)
    B.add(drone(f-h+.2,146.83,cut=640,att=.1),h,.28);seq(B,h+.05,.21,(14,12,11,9,8,7,5,4),.42,2.6,0,'st');daf(B,h+1.37,'B',1);chord(B,f,(0,1,7,8),.5);strs(B,[(f,8,1.1)],.3)
sec(0,1,s0,-14)
# --- 1 Sohrab, the map, the father
def s1(B,a,z):
    c=a+2.05;n=a+4.4;stomp(B,a,c,.143,(0,4,7,4,8,7,5,4),'DtTDtTDTT',.5);chord(B,a+.02,(-7,0,4,7),.5);strs(B,[(a+.2,7,1.4)],.24)
    B.add(drone(n-c+.1,cut=560),c,.3)
    for i in range(12): tar(B,c+i*.19,(4,7,5,4,3,4,1,3,0,1,3,4)[i],.44,.7);daf(B,c+i*.19,'DtTt'[i%4],.42)
    B.add(drone(z-n+.3,146.83,cut=480,att=.2),n,.28);seq(B,n+.05,.28,(11,9,8,None,7),.4,3,0,'s');strs(B,[(n+.1,4,1.3)],.26,1100)
sec(1,2,s1,-14.1)
# --- 2 the fortress, Hojir
def s2(B,a,z):
    c=a+2.9;g=a+4.95;B.add(drone(c-a+.2,146.83,cut=700,att=.3),a,.28);seq(B,a+.1,.25,(7,None,9,11,None,12,14,None,12,11),.42,2.8,0,'st');daf(B,a+1.58,'B',.9);chord(B,a+1.58,(-7,0,4,7,11),.5)
    dark(B,c,g-c+.1,.36);seq(B,c+.05,.25,(0,4,3,1,0,3,4,5),.48,.8);[daf(B,c+.05+i*.25,'D' if i%2==0 else 'O',.46) for i in range(8)]
    daf(B,g,'B',1);stomp(B,g,z,.136,(0,4,3,0,5,4,1,3),'DtTDtT',.5)
sec(2,3,s2,-14)
# --- 3 the clash, the lift, the captive
def s3(B,a,z):
    h=a+1.57;c=a+2.05;e=a+4.05;stomp(B,a,h,.12,(0,1,3,1,4,3,1,0),'DtTDtT',.5);riz(B,a+.7,.85,4,.34,'tar',15,(.3,1.3));daf(B,h,'B',1.2);chord(B,h,(-7,0,1,4,8),.58)
    B.add(drone(e-c+.1,146.83,cut=700,att=.1),c,.28);seq(B,c+.05,.18,(4,5,7,8,9,11,12,11,9,8),.44,1.2,0,'st')
    daf(B,e,'D',.9);seq(B,e+.03,.2,(4,3,1,0),.48,.9);dark(B,e,z-e+.2,.3)
sec(3,4,s3,-13.9)
# --- 4 tears; no!; Gordafarid
def s4(B,a,z):
    c=a+2.8;e=a+4.2;g=a+5.83;B.add(drone(c-a+.2,cut=420,att=.3),a,.3);strs(B,[(a+.1,8,1.3),(a+1.4,7,1.4)],.36,1300);san(B,a+.3,5,.36,4);san(B,a+1.1,4,.34,4);san(B,a+1.9,1,.34,4)
    dark(B,c,g-c+.1,.42);heartb(B,c+.1,e,.6,.6);riz(B,e,1.5,1,.34,'tar',15,(.3,1.4));daf(B,e+.7,'B',.9)
    daf(B,g,'B',1.25);chord(B,g,(-7,0,4,7,11,14),.6);B.add(drone(z-g+.2,146.83,cut=800,att=.05),g,.3);seq(B,g+.2,.19,(11,12,14,None,16,14,12,11,None,12),.42,2.4,0,'st');strs(B,[(g,7,1.0),(g+1.1,11,1.1)],.32)
    for i in range(10): daf(B,g+.2+i*.19,'DtTtDtTTDt'[i],.5)
sec(4,5,s4,-14.2,HALL,.4)
# --- 5 armour; hair; alone
def s5(B,a,z):
    c=a+1.45;g=a+3.28;stomp(B,a,c,.18,(0,4,3,5,4,7,5,8),'DtTt',.46);B.add(drone(g-a+.1,cut=560),a,.28);seq(B,c+.05,.22,(7,8,7,5,None,4,5,7),.42,2.6,0,'st');daf(B,c+1.12,'B',.8);chord(B,c+1.12,(-7,0,4,7),.5)
    daf(B,g,'D',.8);stomp(B,g+.05,z,.13,(7,9,11,9,12,11,9,8),'DtTDtTDT',.5);strs(B,[(g+.3,7,1.0),(g+1.3,11,1.2)],.32);chord(B,g+1.05,(0,4,7,11,14),.52)
sec(5,6,s5,-13.9)
# --- 6 arrows, shield, charge
def s6(B,a,z):
    c=a+1.72;h=a+4.2;g=a+5.28;stomp(B,a,c,.143,(4,7,8,7,9,7,11,9),'DtTDtTDT',.5);dark(B,c,h-c+.1,.46);riz(B,c+.05,2.3,8,.26,'san',16,(1,.5));[(tar(B,c+.05+i*.24,(0,1,3,1,0,4,3,1,0,1)[i],.46,.8),daf(B,c+.05+i*.24,'O',.5)) for i in range(10)]
    B.add(drone(g-h+.1,cut=520),h,.3)
    for i in range(7): daf(B,h+i*.15,'D',.5);tar(B,h+i*.15,(0,0,1,0,3,1,4)[i],.44,.5)
    daf(B,g,'B',1.2);chord(B,g,(-7,0,1,4,8),.56);stomp(B,g+.06,z,.12,(0,3,1,4,3,5,4,8),'DTtDTTDt',.54)
sec(6,7,s6,-13.8)
# --- 7 lifted, the sword, two halves
def s7(B,a,z):
    c=a+1.25;s=a+2.9;k=a+4.2;g=a+5.55;dark(B,a,c-a+.1,.42);riz(B,a+.05,.62,1,.34,'tar',15,(.4,1.3));daf(B,a+.7,'B',1.1);chord(B,a+.7,(-7,0,1,8),.5)
    B.add(drone(s-c+.1,146.83,cut=640,att=.1),c,.28);seq(B,c+.05,.18,(4,5,7,8,9,11,9,8,9),.44,1.2,0,'st');riz(B,s+.1,1.1,7,.34,'san',15,(.3,1.4));dark(B,s,k-s,.36)
    daf(B,k,'B',1.25);chord(B,k,(-7,0,4,7,11,14),.62);B.add(drone(z-k+.2,146.83,cut=760,att=.05),k,.28);seq(B,k+.15,.17,(14,12,11,9,11,12,11,9),.42,1.8,0,'st');stomp(B,g,z,.13,(0,4,7,4,8,7,5,4),'DtTDtT',.5)
sec(7,8,s7,-13.8)
# --- 8 the helmet, the hair
def s8(B,a,z):
    c=a+2.05;h=a+4.15;g=a+5.85;stomp(B,a,c,.12,(0,1,3,1,4,3,5,4),'DtTDtTDT',.5);strs(B,[(a+.2,5,1.0),(a+1.1,8,1.0)],.28);dark(B,c,h-c+.1,.32);riz(B,c+.1,.65,4,.3,'san',14,(.3,1.2));daf(B,c+.75,'D',.9);seq(B,c+.8,.2,(7,8,9,11,12),.42,2.6,0,'st')
    daf(B,h,'B',1);chord(B,h,(0,4,7,11,14),.58);B.add(drone(g-h+.2,146.83,cut=800,att=.05),h,.34);seq(B,h+.25,.2,(14,16,18,16,14,12,14),.42,3.4,0,'s');strs(B,[(h+.05,11,1.0),(h+.9,14,1.0)],.34,2200)
    daf(B,g,'B',.9);chord(B,g,(0,1,7,8),.5)
sec(8,9,s8,-14.1,DREAM,.36)
# --- 9 lasso, smile, trick
def s9(B,a,z):
    c=a+1.82;l=a+4.2;f=a+5.9;riz(B,a+.05,.65,4,.32,'tar',15,(.3,1.2));daf(B,a+.72,'D',1);chord(B,a+.72,(-7,0,3,7),.5);B.add(drone(c-a+.1,cut=520),a,.26);seq(B,a+1.0,.2,(4,3,1,0),.42,.8)
    B.add(drone(l-c+.2,146.83,cut=700,att=.2),c,.3);seq(B,c+.05,.24,(7,8,9,None,11,9,8,None,7,9),.4,3,0,'st');strs(B,[(c+.2,9,1.9)],.28,1500)
    for i in range(int((f-l)/.17)): tar(B,l+i*.17,(7,5,7,5,8,5,7,4,5,3)[i%10],.46,.4);daf(B,l+i*.17,'DtTt'[i%4],.5)
    B.add(drone(z-f+.2,146.83,cut=600),f,.28);seq(B,f+.05,.24,(4,5,7,None,8,9,11,None),.42,2.4,0,'st');chord(B,f+.6,(0,4,7,11),.42)
sec(9,10,s9,-14.4,HALL,.42)
# --- 10 in love; the gate; shut
def s10(B,a,z):
    c=a+2.6;g=a+4.6;k=a+6.28;B.add(drone(k-a,146.83,cut=720,att=.2),a,.28);seq(B,a+.05,.25,SONG,.42,2.8,0,'st');strs(B,[(a+.2,7,1.3),(a+1.6,11,1.3),(c+.5,9,1.5)],.3)
    for i in range(16): daf(B,a+.05+i*.25,'DttTttDt'[i%8],.36)
    seq(B,g+.05,.2,(11,12,14,12,11,9),.4,2,0,'s');riz(B,g+1.05,.55,8,.34,'san',16,(.3,1.4));daf(B,k,'B',1.35);chord(B,k,(-7,0,1,8),.6);seq(B,k+.4,.18,(4,3,1,0),.48,.9);dark(B,k,z-k+.2,.34)
sec(10,11,s10,-14.3,HALL,.42)
# --- 11 from the wall; Rostam
def s11(B,a,z):
    c=a+2.5;r=a+3.3;q=a+4.78
    for i in range(int((c-a)/.17)): tar(B,a+i*.17,(7,9,8,7,11,9,8,7,5,7,8,9,11,12)[i%14],.46,.5);daf(B,a+i*.17,'DtTtDTTt'[i%8],.5)
    B.add(drone(c-a+.1,146.83,cut=620),a,.24);daf(B,c,'B',1);chord(B,c,(0,4,7,11),.52);dark(B,r,q-r+.1,.52);daf(B,r,'B',1.3);chord(B,r,(-7,0,1,4,8),.58)
    for i in range(5): daf(B,r+.3+i*.24,'D',.6);tar(B,r+.3+i*.24,(0,1,0,3,4)[i],.5,.8)
    B.add(drone(z-q+.3,146.83,cut=520,att=.2),q,.28);seq(B,q+.1,.27,(11,None,9,8,7,None,5),.4,3,0,'s');strs(B,[(q+.1,7,1.6)],.32,1400)
sec(11,12,s11,-14.1)
# --- 12 empty; father and son
def s12(B,a,z):
    c=a+2.62;n=a+4.58;v=a+7.1;B.add(drone(c-a+.2,146.83,cut=540,att=.3),a,.28);seq(B,a+.05,.29,(7,None,8,9,None,8,7,5),.4,3,0,'st');B.add(drone(n-c+.2,cut=460),c,.3);strs(B,[(c,5,1.0),(c+.9,4,1.0)],.3,1200);seq(B,c+.1,.3,(4,3,None,1,0),.42,1.4)
    dark(B,n,v-n+.1,.5);daf(B,n,'B',1.2);chord(B,n,(-7,0,1,4,8),.54);stomp(B,n+.1,v,.17,(0,1,3,1,4,3,1,0),'DTtD',.5);daf(B,n+1.36,'B',1.1)
    daf(B,v,'B',1.2);chord(B,v,(-7,0,4,7,11,14),.56);B.add(drone(z-v+.2,146.83,cut=640,att=.1,rel=1.6),v,.28);e=max(E[12]+.05,v+.9);seq(B,v+.25,.2,(14,12,11),.4,2.6,0,'st')
    for j,d in enumerate((0,4,7,11,14)): san(B,e+j*.09,d,.36,4,(j-2)*.2)
    tar(B,e,-7,.42,2.4);daf(B,e,'D',.4)
sec(12,13,s12,-14.2)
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

def scream(t,g=.12,p=0,d=.8):   # eagle call
    x=tt(d);X.add(nrm(np.sin(2*np.pi*np.cumsum(2600-1000*x/d+70*np.sin(2*np.pi*24*x))/SR)+.4*np.sin(2*np.pi*np.cumsum(5200-2000*x/d)/SR))*np.sin(np.pi*x/d)**.7,t,g,p)
def flaps(i,o,d,st=.42,g=.4):
    for j in range(int(d/st)):X.add(flap(.3,120,1300),at(i,o+j*st),g,(-1)**j*.45)
def slide(t,d,f0,f1,g=.2,p=0): x=tt(d);X.add(np.sin(2*np.pi*np.cumsum(f0*(f1/f0)**(x/d))/SR)*np.sin(np.pi*x/d)**.5,t,g,p)
def peep(t,p=0,g=.13):
    for j in range(3):x=tt(.1);X.add(np.sin(2*np.pi*np.cumsum(2100+900*np.sin(np.pi*x/.1))/SR)*np.sin(np.pi*x/.1),t+j*.13,g,p)
def thump(i,o,g=.5,p=0): X.add(thud(70,.4),at(i,o),g,p)
def rustle(i,o,g=.3,p=0): X.add(nrm(bp(noise(.4),1200,7000)*np.exp(-tt(.4)*7)),at(i,o),g,p)
def twang(i,o,g=.5,p=0): X.add(nrm(bp(noise(.12),500,3500)*np.exp(-tt(.12)*30)),at(i,o),g,p);swish(i,o+.02,.35,.35)
def laugh(i,o,d,g=.3):
    for j in range(int(d/.17)):cheer(at(i,o+j*.17),.15,g*R.uniform(.6,1))
# 0
neigh(at(0,.05),.28,-.2,1.0);shing(at(0,.08),.3);run(0,.2,3,.4,-.2);rumble(at(0,1.8),1.9,.5);march(0,1.8,1.9,.34,.28);pop(at(0,1.9),360,.24,-.3);hit(0,2.3,.8);swish(0,3.65,.6,.5);clank(at(0,3.8),.2,0);slide(at(0,3.9),1.1,420,900,.1);clank(at(0,5.09),.4,.1);clank(at(0,5.4),.2,.2);thump(0,5.09,.6);hit(0,5.64,.8)
# 1
run(1,.02,4,.66,.1);neigh(at(1,.4),.12,-.3);swish(1,1.95);rustle(1,2.1,.35);run(1,2.35,4,.24,0);swish(1,4.28);crackle(at(1,4.4),1.5,.26);glint(1,4.5,12,.1);pop(at(1,4.55),420,.2,.3)
# 2
wind(at(2,.05),2.6,.3);run(2,.3,5,.24,-.2);glint(2,1.6,14,.1);swish(2,2.8);clank(at(2,3.0),.2,.2);thump(2,4.05,.6);clank(at(2,4.1),.2,.1);creak(at(2,4.9),.45);cheer(at(2,5.1),1.7,.2);run(2,5.1,4,.6,.1)
# 3
run(3,.02,3,.6,-.4);run(3,.1,3,.5,.4);swish(3,1.1,.5,.4);clank(at(3,1.57),.5,0);hit(3,1.57,.9);glint(3,1.6,16,.13);slide(at(3,2.1),.7,260,760,.16);run(3,2.3,3,.34,.4);clank(at(3,2.9),.14,.3);hit(3,4.06,.9);creak(at(3,4.3),.25);glint(3,4.3,10,.08)
# 4
wind(at(4,.05),2.9,.34);[pop(at(4,.3+j*.33),900,.06,(-1)**j*.4) for j in range(7)]
boom(at(4,3.0),.7);boom(at(4,3.2),.4);boom(at(4,3.7),.8);boom(at(4,3.9),.5);X.add(sweep(whoosh(.5,300,3000),-.5,.5),at(4,4.1),.4);hit(4,4.9,.8);glint(4,4.75,8,.1);shing(at(4,5.85),.36);hit(4,5.85,.9);glint(4,5.9,18,.13);wind(at(4,5.9),2.1,.24)
# 5
swish(5,.05,.5,.4);clank(at(5,.6),.45,0);clank(at(5,.72),.25,.3);glint(5,.6,16,.13);rustle(5,1.6,.35);rustle(5,1.95,.25);X.add(sweep(whoosh(.5,300,2600),0,0),at(5,2.1),.4);clank(at(5,2.57),.45,0);clink(at(5,2.62),.25,0,5);creak(at(5,3.3),.45);run(5,3.4,6,.62,0);neigh(at(5,4.3),.2,.1,.9)
# 6
run(6,.02,4,.5,-.1);[twang(6,.2+j*.294,.5,.2) for j in range(5)]
for j in range(16):swish(6,1.75+j*.15,.3,.3,(-1)**j*.5);thump(6,1.95+j*.15,.3,(-1)**j*.5)
neigh(at(6,2.2),.18,0)
for j in range(7):thump(6,4.2+j*.15,.8,.1);X.add(nrm(bp(noise(.08),700,3500)*np.exp(-tt(.08)*50)),at(6,4.2+j*.15),.6,.1)
run(6,5.3,5,.75,0);neigh(at(6,5.4),.24,0,1);wind(at(6,5.28),1.9,.4)
# 7
swish(7,.2,.5,.5);clank(at(7,.72),.45,0);clink(at(7,.75),.35,.1,7);hit(7,.72,.8);slide(at(7,1.3),.7,260,760,.16);neigh(at(7,1.6),.12,.3);shing(at(7,3.05),.45);glint(7,3.7,10,.12);swish(7,4.08,.3,.6);X.add(nrm(bp(noise(.2),400,5000)*np.exp(-tt(.2)*28)),at(7,4.28),.9,0);hit(7,4.28,.8);swish(7,4.5,.6,.3);rock(at(7,5.55),.5,-.1);thump(7,5.28,.6,.3);run(7,5.55,2,.6,.4)
# 8
run(8,.02,4,.66,-.2);run(8,.1,4,.44,.3);wind(at(8,.05),2,.34);swish(8,2.15,.4,.4);clank(at(8,2.6),.3,.1);X.add(sweep(whoosh(.9,300,4200),-.3,.3),at(8,2.8),.5);clink(at(8,2.85),.2,0,5);glint(8,4.15,26,.14);X.add(sweep(whoosh(1.1,250,2200),.4,-.4),at(8,4.1),.5);hit(8,5.87,.6);pop(at(8,5.9),420,.26,0)
# 9
for j in range(3):swish(9,.02+j*.2,.3,.3,(-1)**j*.5)
creak(at(9,.75),.4);thump(9,.72,.6);swish(9,1.72);glint(9,2.15,16,.12);pop(at(9,3.05),520,.2,.3);laugh(9,4.22,1.6,.5);cheer(at(9,4.25),1.6,.26);swish(9,5.8);clink(at(9,6.05),.24,0,5);creak(at(9,6.5),.3);glint(9,6.5,20,.13)
# 10
run(10,.05,5,.26,-.1);[chirp(at(10,.2+j*.45),(-1)**j*.5,.1) for j in range(5)];pop(at(10,.35),460,.2,-.3);run(10,2.65,4,.24,-.1);creak(at(10,3.1),.45);creak(at(10,3.5),.4);steps(10,[4.65+j*.33 for j in range(3)],.3);glint(10,5.45,10,.13);creak(at(10,5.7),.5);hit(10,6.28,1.3);X.add(nrm(thud(70,.8)+.5*bp(noise(.8),100,1400)*np.exp(-tt(.8)*9)),at(10,6.28),1.1);clank(at(10,6.34),.35,0);rock(at(10,6.78),.3,.2)
# 11
laugh(11,.1,2.2,.34);glint(11,.4,10,.07);swish(11,2.4);hit(11,2.52,.6);thunder(at(11,3.32),.8);neigh(at(11,3.5),.28,0,1.1);rumble(at(11,3.35),1.4,.5);swish(11,4.66,.4,.2);glint(11,4.85,18,.12);boom(at(11,5.2),.5);boom(at(11,5.4),.3);boom(at(11,6.0),.5);boom(at(11,6.2),.3)
# 12
for j in range(4):chirp(at(12,.1+j*.4),(-1)**j*.5,.1)
run(12,.05,4,.24,-.1);creak(at(12,1.0),.25);pop(at(12,1.35),360,.2);wind(at(12,2.5),2.1,.44);run(12,2.8,3,.1,.5);thunder(at(12,4.6),.7);steps(12,[4.75+j*.35 for j in range(4)],.5,-.3);steps(12,[4.9+j*.35 for j in range(4)],.5,.3);clank(at(12,6.0),.55,0);shing(at(12,6.02),.3);hit(12,6.0,.9);X.add(thud(45,1.),at(12,7.1),.5);pop(at(12,7.7),440,.18,0);glint(12,7.1,14,.1)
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
ev={'hook':(0,.1,1.),'lift':(3,1.5,.6),'cut':(7,4.0,.6),'gate':(10,6.0,.6)}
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
