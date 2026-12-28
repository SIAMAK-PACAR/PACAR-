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
# --- 0 lullaby, then the fight
def s0(B,a,z):
    c=a+2.05;B.add(drone(2.4,146.83,cut=620,att=.2),a,.24);seq(B,a+.08,.2,(7,None,9,8,7,None,5,4,5),.44,2,0,'s')
    daf(B,c,'B',1.2);chord(B,c,(-7,0,1,4,8),.52);dark(B,c,z-c+.3,.36)
    for i in range(18): tar(B,c+i*.155,(0,1,0,3,1,0,4,3,1)[i%9],.48,.6);daf(B,c+i*.155,'DtTDtTDTT'[i%9],.55)
sec(0,1,s0,-14.2)
# --- 1 gallop into the sunset; night
def s1(B,a,z):
    c=a+3.4;q=.143;n=int((c-a)/q);B.add(drone(c-a+.4,cut=600,att=.2),a,.28)
    for i in range(n): tar(B,a+i*q,(7,11,14,8,11,14,9,12,16)[i%9],.46*(1-.35*i/n),.6);tar(B,a+i*q,(0,0,1)[i%3],.36,.6);daf(B,a+i*q,'DtT'[i%3],.56*(1-.4*i/n))
    daf(B,a+.02,'B',.9);strs(B,[(a+.2,11,1.4),(a+1.8,9,1.3)],.24)
    B.add(drone(z-c+.4,cut=520,att=.5),c,.28);seq(B,c+.1,.26,LUL,.42,2.5,0,'s');dark(B,a+5.7,z-a-5.4,.34)
sec(1,2,s1,-14.2)
# --- 2 the lion
def s2(B,a,z):
    card(B,a,0);c=a+1.32;l=a+2.0;f=a+3.37;v=a+5.42;dark(B,c,v-c+.2,.44)
    for i in range(4): tar(B,c+.05+i*.17,(0,1,0,1)[i],.4,.6)
    daf(B,l,'B',1.2);chord(B,l,(-7,0,1,4,8),.5);riz(B,l+.2,.9,1,.36,'tar',15,(1,.6))
    n=int((v-f)/.15)
    for i in range(n): tar(B,f+i*.15,(0,0,1,3,1,0,4,3,1,5,4,3)[i%12],.5,.6);daf(B,f+i*.15,'DtTBtTDTT'[i%9],.6)
    daf(B,v,'B',1.2);chord(B,v,(-7,0,4,7,11,14),.54);seq(B,v+.3,.17,(7,9,11,12,14),.46,1,0,'st');B.add(drone(z-v+.3,146.83,cut=700,att=.2),v,.24)
sec(2,3,s2,-13.8)
# --- 3 a scolding with a warm heart
def s3(B,a,z):
    b_=a+1.9;c=a+3.5;B.add(drone(z-a+.3,cut=560,att=.3),a,.22)
    seq(B,a+.1,.22,(7,None,8,9,None,11,None,9),.42,1.2,0,'st')
    for i in range(7): tar(B,b_+i*.22,(4,3,4,5,4,3,1)[i],.46,.7);daf(B,b_+i*.22,'DtTtDtT'[i],.4)
    for i in range(11): tar(B,c+.05+i*.27,(0,4,1,4,0,3,-2,3,0,4,0)[i],.44,.6);daf(B,c+.05+i*.27,'O' if i%2==0 else 't',.36)
    strs(B,[(c+.2,9,.8),(c+1.1,8,.7),(c+1.9,7,.9)],.24)
sec(3,4,s3,-14.6)
# --- 4 thirst
def s4(B,a,z):
    card(B,a,1);c=a+1.32;h=a+5.58;dark(B,c,z-c+.3,.34,620)
    for t,d,l in((0,8,.9),(1.1,7,.8),(2.1,5,.8),(3.0,4,.9)): B.add(bow(hz(d),l+.25,1500,.25,5,.018),c+.1+t,.28);tar(B,c+.1+t,d-7,.42,2)
    for i in range(8): daf(B,c+.2+i*.5,'O',.3-.02*i)
    daf(B,h,'B',1.);chord(B,h,(-7,0,1),.44,0)
sec(4,5,s4,-14.5,HALL,.42)
# --- 5 the ewe: hope climbs to the spring
def s5(B,a,z):
    c=a+2.8;m=a+4.55;B.add(drone(c-a+.3,146.83,cut=600,att=.4),a,.22);seq(B,a+.45,.17,(7,8,11,12,None,14,12,None,11,12,14,None),.42,1.8,0,'s')
    B.add(drone(m-c+.3,cut=600),c,.26)
    for i in range(12): tar(B,c+i*.145,(0,4,7,1,5,8,3,7,9,4,8,11)[i],.46,.7);daf(B,c+i*.145,'DtT'[i%3],.42+.02*i)
    daf(B,m,'B',.9);chord(B,m,(0,4,7,11,14),.52);B.add(drone(z-m+.3,146.83,cut=800,att=.15),m,.26);seq(B,m+.2,.12,(14,16,18,16,14,12,14,16,14,12,11),.36,3,0,'s');strs(B,[(m+.1,11,1.3)],.24)
sec(5,6,s5,-14.2,HALL,.42)
# --- 6 the dragon
def s6(B,a,z):
    card(B,a,2);c=a+1.42;h=a+3.35;k=a+4.12;w=a+5.38;dark(B,c,z-c+.3,.5)
    seq(B,c+.1,.24,(0,None,1,None,0,1,3,4),.42,1.2);strs(B,[(c+.2,1,1.6)],.22,1100);riz(B,h-.6,.6,1,.38,'tar',15,(.3,1.3));daf(B,h,'B',1.3);chord(B,h,(-7,0,1,4,8),.52)
    for i in range(3): daf(B,k+.02+i*.385,'B',.8);tar(B,k+.02+i*.385,(0,1,3)[i],.5,.7);daf(B,k+.2+i*.385,'T',.4)
    daf(B,w,'D',.7);chord(B,w,(0,4,8),.44);riz(B,w+.2,1.1,1,.32,'tar',13,(1,.5))
sec(6,7,s6,-14)
# --- 7 gone; the anger
def s7(B,a,z):
    c=a+3.1;p=a+5.0;h=a+6.32;dark(B,a,c-a+.2,.42)
    for i,d in enumerate((8,7,5,4,3,1,0)): tar(B,a+.3+i*.3,d,.44-.03*i,1.4)
    B.add(bow(hz(8),1.6,1100,.5,6,.016),a+1.2,.18)
    B.add(drone(z-c+.3,cut=520,fifth=.2),c,.34)
    for i in range(9): tar(B,c+.02+i*.21,(0,3,1,4,3,5,4,7,5)[i],.48,.7);daf(B,c+.02+i*.21,'DtT'[i%3],.44)
    for i in range(6): tar(B,p+i*.21,(7,7,8,7,8,9)[i],.5,.6);daf(B,p+i*.21,'D',.4+.05*i)
    daf(B,h,'B',1.2);chord(B,h,(-7,0,1,4,8),.54)
sec(7,8,s7,-14.1)
# --- 8 it returns; fear against love; the neigh; the light
def s8(B,a,z):
    h=a+1.05;c=a+2.45;n=a+4.95;r=a+7.05;dark(B,a,c-a+.2,.5);seq(B,a+.05,.25,(0,1,0,1),.42,.8);daf(B,h,'B',1.3);chord(B,h,(-7,0,1,4),.52,0);riz(B,h+.2,1,0,.34,'tar',14,(1,.4))
    B.add(drone(n-c+.3,cut=560),c,.26)
    for i in range(10): daf(B,c+i*.25,'D' if i%2==0 else 'O',.36+.02*i);tar(B,c+i*.25,(1,4)[i%2]+(1 if i>5 else 0),.4,.7)
    strs(B,[(c+.1,8,.7),(c+.9,9,.7),(c+1.7,11,.7)],.28)
    daf(B,n+.05,'B',1.2);chord(B,n+.05,(0,4,7,11,14),.52);riz(B,n+.3,1.3,7,.36,'san',14,(1,.5));dark(B,n+.6,r-n-.4,.3)
    daf(B,r,'B',1.3);chord(B,r,(-7,0,4,7,8,11),.54)
    for i in range(int((z-r-.3)/.15)): tar(B,r+.3+i*.15,(0,1,3,4,3,1,4,5,7)[i%9],.46,.6);daf(B,r+.3+i*.15,'DtTDtTDTT'[i%9],.5)
sec(8,9,s8,-14)
# --- 9 together
def s9(B,a,z):
    c=a+.78;k=a+3.0;h=a+5.08;B.add(drone(h-a+.2,cut=520,fifth=.3,att=.1),a,.36);q=.143
    for i in range(int((h-a)/q)):
        t=a+i*q;up=0 if t<k else 4
        tar(B,t,(0,1,3,0,1,4,0,3,5)[i%9]+up,.5,.6);daf(B,t,'BtTDtTDtT'[i%9],.6)
    daf(B,c,'B',1.1);strs(B,[(k,7,.6),(k+.65,9,.6),(k+1.3,11,.7)],.3)
    daf(B,h,'B',1.4);chord(B,h,(-7,0,4,7,11,14),.58);B.add(drone(z-h+.3,146.83,cut=800,att=.1),h+.3,.26);seq(B,h+.45,.16,(7,9,11,12,14,16),.46,1.2,0,'st')
sec(9,10,s9,-13.7)
# --- 10 a feast in a dream; the lute
def s10(B,a,z):
    card(B,a,3);c=a+1.4;l=a+5.62;q=.165;n=int((l-c)/q);W=(7,None,9,11,None,12,14,12,11,9,None,11,12,None,14,16,14,12,11,None,9,8,None,7)
    B.add(drone(l-c+.4,146.83,cut=750),c,.24)
    for i in range(n):
        d=W[i%24]
        if d is not None: san(B,c+i*q,d,.42 if i%3==0 else .32,4)
        if i%3==0: tar(B,c+i*q,(0,4)[i//3%2],.36,1);daf(B,c+i*q,'O',.28)
    strs(B,[(c+.4,11,1.6),(c+2.3,9,1.5)],.2,2000)
    B.add(drone(z-l+.3,cut=560),l,.24)
    for i in range(int((z-l)/.19)): tar(B,l+i*.19,SONG[i%16],.54,1.3);tar(B,l+i*.19,(0,4)[i//4%2],.3,.9) if i%2==0 else None;daf(B,l+i*.19,'DtTtDtTT'[i%8],.36)
sec(10,11,s10,-14.4,HALL,.4)
# --- 11 sweetness; the name; the mask burns
def s11(B,a,z):
    g_=a+2.6;n=a+3.58;d_=a+5.25;v=a+5.8;h=a+6.77;B.add(drone(n-a+.2,146.83,cut=700,att=.3),a,.22);seq(B,a+.1,.24,(11,None,12,14,None,12,11,9,None,11,None,8,9,None),.42,3,0,'s');strs(B,[(a+.4,9,1.2),(a+1.7,8,1.2)],.2)
    daf(B,n,'B',.8);chord(B,n,(0,4,7,11,14),.5);B.add(drone(d_-n+.2,146.83,cut=900,att=.1),n,.26);seq(B,n+.3,.2,(14,16,18,16,14),.36,3,0,'s')
    dark(B,d_,z-d_+.3,.5);riz(B,d_,.55,1,.4,'tar',16,(.3,1.4));daf(B,v,'B',1.2);chord(B,v,(-7,0,1,4,8),.5);B.add(bow(hz(1),1.2,1500,.1,7,.02),v,.24)
    daf(B,h,'B',1.2);chord(B,h,(-7,1,3,8),.5)
    for i in range(8): tar(B,h+.25+i*.22,(1,0,1,3,1,4,3,1)[i],.46,.7);daf(B,h+.25+i*.22,'D' if i%2==0 else 'T',.42)
sec(11,12,s11,-14)
# --- 12 the lasso; four ticks; the title
def s12(B,a,z):
    c=a+.95;m=a+2.2;h=a+3.55;dark(B,a,m-a+.2,.4,520)
    for i in range(6): daf(B,a+.03+i*.15,'DtT'[i%3],.5);tar(B,a+.03+i*.15,(0,1,3,4,5,7)[i],.48,.6)
    daf(B,c,'B',1.3);chord(B,c,(-7,0,4,7,11),.54);seq(B,c+.3,.16,(7,8,9,11),.42,.8)
    for i in range(4): t=m+.42+i*.14;daf(B,t,'D',.5+.08*i);san(B,t,(7,9,11,14)[i],.42,3);tar(B,t,(0,2,4,7)[i],.46,1)
    dark(B,h,1.6,.34);daf(B,h,'B',1.1);chord(B,h,(-7,0,4,7,11,14),.5);B.add(drone(z-h+.2,146.83,cut=620,att=.3,rel=2),h,.24)
    seq(B,h+.45,.25,(14,None,12,11,9,11,12),.42,2,0,'st');strs(B,[(h+.4,7,1.6)],.2);e=E[12]+.05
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
for i in(2,4,6,10): X.add(sweep(whoosh(.45,300,2600),0,0),at(i,0),.4);clank(at(i,.22),.3,0);spark(at(i,.35),14,.7,.08);swish(i,1.2 if i in(2,4) else 1.3,.4,.3)
# 0
snore(0,.15,.42);snore(0,1.15,.36)
swish(0,1.95);roar(at(0,2.1),1.2,.5);neigh(at(0,3.3),.22,-.4)
for t in(2.5,3.35,4.2):kick(0,t,.7)
# 1
run(1,.05,7,.8);neigh(at(1,1.0),.12,.2);wind(at(1,0),3.3,.16);swish(1,3.3);crackle(at(1,3.4),3.2,.22)
for j in range(9):chirp(at(1,3.6+j*.34),.6 if j%2 else -.6,.05)
snore(1,5.85,.36);purr(at(1,6.0),.8,.22,70)
# 2
wind(at(2,1.4),5.4,.12);X.add(nrm(bp(noise(.5),1500,7000)*np.exp(-tt(.5)*6)),at(2,1.7),.4,-.4);roar(at(2,1.95),1.2,.7);hit(2,2.78,.8);neigh(at(2,2.5),.2,.4)
for j in range(4):kick(2,3.72+j*.42,.9,(-1)**j*.2)
neigh(at(2,3.5),.2,.3);roar(at(2,4.2),.8,.4);X.add(sweep(whoosh(.5,300,2000),.2,-.6),at(2,4.95),.5);hit(2,5.95,1.);neigh(at(2,5.5),.2,.3,.9)
for j in range(5):pop(at(2,6.1+j*.14),900+j*60,.08,-.4)
# 3
for j in range(4):chirp(at(3,.3+j*.33),(-1)**j*.5,.12)
pop(at(3,.85),420,.26,-.3);swish(3,1.8,.4,.3);pop(at(3,1.95),340,.24,-.1);neigh(at(3,3.0),.09,.4,.5);swish(3,3.4,.4,.3);pop(at(3,3.55),300,.22,0);steps(3,[3.9+j*.42 for j in range(6)],.3,0);clank(at(3,4.3),.12,0);clank(at(3,5.15),.12,0)
# 4
wind(at(4,1.3),5.2,.42);steps(4,[1.5+j*.4 for j in range(3)],.25);swish(4,2.6,.3,.25);creak(at(4,2.85),.2);pop(at(4,3.95),1100,.24,0);X.add(nrm(bp(noise(.3),3000,9000)*np.exp(-tt(.3)*16)),at(4,4.0),.14)
swish(4,5.3,.35,.35,.2);hit(4,5.72,.9);X.add(nrm(bp(noise(.6),300,2500)*np.exp(-tt(.6)*7)),at(4,5.75),.35)
# 5
wind(at(5,0),2.8,.2)
for j in range(6):hoof(at(5,.5+j*.17),.3,-.5+j*.18)
baa(at(5,2.0),.24);pop(at(5,1.2),420,.2,-.2);swish(5,2.7,.4,.3)
for j in range(8):hoof(at(5,2.85+j*.2),.3,.3)
steps(5,[2.95+j*.39 for j in range(4)],.28,-.2);swish(5,4.45);water(at(5,4.6),1.9,.5);spark(at(5,4.7),20,1.2,.09);chirp(at(5,5.1),.5,.12);baa(at(5,5.5),.12)
# 6
wind(at(6,1.4),2.7,.28);snore(6,1.5,.34);rumble(at(6,1.7),2.2,.7);bigroar(at(6,3.1),1.0,.5,64);flame(6,3.4,.8,.6)
for j in range(4):kick(6,4.12+j*.385,.95);X.add(nrm(bp(noise(.3),200,1500)*np.exp(-tt(.3)*12)),at(6,4.14+j*.385),.25)
neigh(at(6,4.3),.24,.1,.9);shing(at(6,5.42),.32)
# 7
X.add(sweep(whoosh(1.6,2400,140),.4,-.1),at(7,.9),.5);rumble(at(7,.2),1.6,.4);pop(at(7,2.05),420,.2,-.3);pop(at(7,2.3),360,.2,-.5);swish(7,3.0);neigh(at(7,3.7),.07,.5,.5);swish(7,4.95,.3,.35);pop(at(7,4.95),320,.22,0);hit(7,6.34,.9);pop(at(7,6.35),240,.22,0)
# 8
snore(8,.05,.3);X.add(sweep(whoosh(.9,150,1400),.8,0),at(8,.3),.6);bigroar(at(8,1.05),1.2,.8,58);flame(8,1.25,1.1,.75);swish(8,2.35);pop(at(8,2.6),380,.24,-.5);pop(at(8,3.25),460,.24,.5)
for j in range(8):X.add(nrm(thud(70,.2)),at(8,2.6+j*.29),.5)
neigh(at(8,5.0),.5,0,1.3,680);kick(8,6.4,.6);swish(8,6.6,.6,.5);shing(at(8,7.3),.4);bigroar(at(8,7.5),.9,.4,64)
# 9
run(9,.02,2,.8,.4);neigh(at(9,.1),.2,.5,.6);X.add(nrm(bp(noise(.25),500,4500)*np.exp(-tt(.25)*20)),at(9,.8),.7);hit(9,.8,.9);bigroar(at(9,.9),1.8,.5,70)
for j in range(5):kick(9,1.4+j*.32,.4,.3)
X.add(sweep(whoosh(1.4,300,2600),-.6,.4),at(9,3.0),.6);bigroar(at(9,3.3),1.1,.3,76);shing(at(9,4.4),.3);X.add(sweep(whoosh(.3,900,7000),-.5,.5),at(9,4.95),.8);shing(at(9,5.08),.5);hit(9,5.1,1.);rumble(at(9,5.3),1.1,.45);hit(9,5.75,.8);spark(at(9,5.9),20,.8,.1)
# 10
for j,p in((1.7,-.5),(2.4,.4),(3.3,-.2),(4.3,.5)):chirp(at(10,j),p,.12)
water(at(10,1.5),4.2,.1);spark(at(10,1.9),26,1.8,.1)
for j in range(5):pop(at(10,1.95+j*.16),420+j*60,.15,-.3+j*.15)
steps(10,[1.6+j*.39 for j in range(4)],.24,-.4);X.add(nrm(thud(90,.2)),at(10,4.75),.4,-.3);wind(at(10,6.1),1.8,.16)
# 11
spark(at(11,.4),22,1.8,.09);steps(11,[.4+j*.4 for j in range(3)],.16,.4);clank(at(11,3.0),.1,-.3);spark(at(11,3.6),30,1.3,.13);X.add(sweep(whoosh(.9,400,3600),0,0),at(11,3.4),.4)
X.add(sweep(whoosh(.7,200,2400),0,0),at(11,5.2),.6);crackle(at(11,5.3),1.3,.4);hit(11,5.8,1.);X.add(nrm(bp(noise(.7),300,4000)*np.exp(-tt(.7)*6)),at(11,5.8),.6);bigroar(at(11,6.75),1.1,.36,150);rumble(at(11,6.75),1.8,.4)
for j in range(10):X.add(flap(.14),at(11,7.1+j*.17),.2,R.uniform(-.2,.7))
# 12
for j in range(3):X.add(sweep(whoosh(.28,500,2600),-.5,-.1),at(12,j*.2),.4)
X.add(sweep(whoosh(.45,500,3600),-.4,.5),at(12,.5),.6);hit(12,.97,.8);creak(at(12,1.0),.4);creak(at(12,1.35),.3);bigroar(at(12,1.1),.8,.24,160);swish(12,2.1)
for i in range(4):pop(at(12,2.24+i*.14),380+i*50,.16,-.3+i*.2);pop(at(12,2.65+i*.14),760+i*110,.22,-.3+i*.2)
swish(12,3.4,.6,.4);X.add(thud(45,1.3),at(12,3.55),.9);bigroar(at(12,4.3),1.5,.5);wind(at(12,3.6),4.,.18);neigh(at(12,6.6),.1,-.3,.7)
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
ev={'fight':(0,2.3,1.5),'lion':(2,3.7,1.6),'stomp':(6,4.1,1.2),'neigh':(8,5,1.2),'slash':(9,5,.8),'lasso':(12,.5,.8)}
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
