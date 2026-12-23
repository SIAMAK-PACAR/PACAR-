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
# --- 1 courtly 6/8, eight bars
def s1(B,a,z):
    nb=16; q=(z-a)/nb; e=q/3
    B.add(drone(z-a+.3,146.83,cut=900),a,.16)
    A=[[7,None,8,9,None,8],[9,10,9,8,None,7],[8,None,9,8,7,6],[7,None,4,7,None,None],[11,None,10,11,12,11],[10,None,9,10,11,10],[9,10,11,12,11,12],[14,None,11,14,None,None]]
    for m,bar in enumerate(A):
        for i,d in enumerate(bar):
            if d is None: continue
            t=a+m*2*q+i*e; san(B,t,d,.5 if i%3==0 else .36)
            if i%3==0: tar(B,t,d,.35)
            if m>=4 and i in(2,5): san(B,t+e/2,d+1,.16)
        tar(B,a+m*2*q,(0,0,1,0,4,3,1,0)[m],.5); tar(B,a+m*2*q+q,(4,4,5,4,7,7,4,4)[m],.4)
        pat(B,a+m*2*q,e,'D.tOtt' if m%4!=3 else 'D.tOTT',.45)
sec(1,2,s1,-14.5,ROOM,.3)
# --- 2 snow wonder, then a week of whispering (soft clock pulse)
def s2(B,a,z):
    B.add(drone(z-a+.3,146.83,cut=600,att=.8),a,.22)
    for j,d in enumerate((14,12,11,9,8,7,9,11)): san(B,a+1.0+j*.13,d,.36,4,(j-3.5)*.15)
    c=a+3.05;q=(z-c)/14
    for i in range(14):
        daf(B,c+i*q,'O' if i%2==0 else 't',.45); tar(B,c+i*q,(0,1,0,-1)[i//2%4],.34,.8)
        if i%4==2: san(B,c+i*q,(8,7,6)[i//4%3],.3,3)
    B.add(bow(hz(8),z-c,1300,1),c,.1,-.3)
sec(2,3,s2,-15.5,HALL,.4)
# --- 3 uneasy, then hoofbeats of the frame drum
def s3(B,a,z):
    D=z-a; B.add(drone(D,cut=500,fifth=.1),a,.4)
    B.add(bow(hz(8),4.2,1400,1.2,6.5,.012),a,.15,-.5); B.add(bow(hz(7)*2**(45/1200),4.2,1400,1.5,6),a,.15,.5)
    riz(B,a+.4,1.4,1,.3); riz(B,a+2.1,2,1,.35,'tar',14,(.4,1.2)); daf(B,a+2.05,'B',.5); daf(B,a+4.2,'B',.6)
    q=(z-a-4.2)/8
    for i in range(8): pat(B,a+4.2+i*q,q/3,'D.t',.5)
    for i,d in enumerate((7,8,9,8)): tar(B,a+4.2+i*2*q,d,.45); tar(B,a+4.2+i*2*q,d-7,.4)
sec(3,4,s3,-15)
# --- 4 lonely lullaby on the bow, growing shadow, arrival
def s4(B,a,z):
    h=a+6.95
    B.add(drone(h-a,cut=420,att=1),a,.35)
    for t,d,l in((.3,11,1.0),(1.2,10,.8),(1.9,8,1.0),(2.8,9,.6),(3.3,7,1.2)): B.add(bow(hz(d),l+.25,1700,.25),a+t,.26,.1)
    for t,d in((.3,4),(1.9,1),(3.3,0)): san(B,a+t,d,.3,4)
    riz(B,a+4.1,2.8,-7,.45,'tar',12,(.2,1.3)); riz(B,a+4.9,2,1,.35,'tar',14,(.2,1.3))
    t=0;q=.62
    while t<2.9: daf(B,a+4+t,'D',.3+.16*t); t+=q; q*=.88
    daf(B,h,'B',1.1); daf(B,h+.02,'D',.8)
    for d in(-7,0,4,7,11): tar(B,h+.012*(d+7),d,.5,2.5); san(B,h+.012*(d+7),d,.45,4)
    B.add(drone(z-h+.6,cut=800,att=.05),h,.5); B.add(bow(hz(11),z-h,2000,.1),h,.2)
sec(4,5,s4,-14.5,DREAM,.3)
# --- 5 chicks: light plucks; mercy: warm tune; flight
def s5(B,a,z):
    q=3.68/8;B.add(drone(z-a+.3,146.83,cut=800),a,.18)
    for i,d in enumerate((7,9,8,9,11,9,8,7,8,10,9,10,12,11,9,8)): tar(B,a+i*q/2,d,.42 if i%2==0 else .3,.8); 
    pat(B,a,q/2,'D.t.D.tT'*2,.38)
    c=a+3.68
    for i,d in enumerate((4,7,9,11,9,7,3,7,8,10,8,7)): san(B,c+i*.23,d,.34,4,np.sin(i)*.4)
    for t,d,l in((0,11,.95),(.9,12,.5),(1.35,11,.5),(1.8,9,1.1)): B.add(bow(hz(d),l+.2,1900,.2),c+t,.22,.15)
    f=a+6.45;w=(z-f)/6
    for i,d in enumerate((7,8,9,11,12,14)): tar(B,f+i*w,d,.45);san(B,f+i*w,d,.45);tar(B,f+i*w,d-7,.3)
    pat(B,f,w/2,'D.TtD.TtDTTT',.5)
sec(5,6,s5,-15,HALL,.35)
# --- 6 seasons: one phrase repeated a step higher, then the boulder
def s6(B,a,z):
    h=a+4.62;q=(h-a)/16
    for m in range(4):
        for i,d in enumerate((0,2,4,2)):
            for o in(0,.5): san(B,a+(m*4+i+o)*q,d+m*2+7*(o>0),.4 if o==0 else .26,2.5); 
            tar(B,a+(m*4+i)*q,d+m*2,.3+.06*m)
        pat(B,a+m*4*q,q/2,'D.tTD.tT' if m<3 else 'D.tTDTTT',.35+.09*m); tar(B,a+m*4*q,m*2-7,.45)
    B.add(drone(h-a,cut=700),a,.25)
    daf(B,h,'B',.9);k=(z-h)/8
    for i,d in enumerate((7,7,9,11,12,11,9,11)): tar(B,h+i*k,d,.5);tar(B,h+i*k+k/2,d,.3);tar(B,h+i*k,d-7,.45);san(B,h+i*k,d,.45);B.add(bow(hz(d),k*1.15,2100,.04),h+i*k,.2)
    pat(B,h,k/4,'D..tT.t.D.D.T.tt'*2,.65);B.add(drone(z-h+.3,cut=800,att=.05),h,.4)
sec(6,7,s6,-14)
# --- 7 two dreams
def s7(B,a,z):
    B.add(drone(z-a+1,146.83,cut=700,att=1.5,rel=1.5),a,.25); D=z-a; n=int(D/.26)
    arp=[0,4,7,9,11,9,8,7, 3,5,8,10,12,10,8,7, 1,4,8,9,11,14,12,11]
    for i in range(n): san(B,a+.1+i*D/n,arp[i%24]-(0 if i*D/n<5.3 else 1),.3+.08*np.sin(i/3),4,np.sin(i*.7)*.6)
    for t,d,l in((.8,11,2),(2.9,10,1.4),(4.3,8,1.2),(5.5,8,2.4),(8,7,1.8),(9.9,6,2)): B.add(bow(hz(d),l,1500,.5),a+t,.14,.2)
    daf(B,a+5.35,'B',.6);riz(B,a+8,1.8,1,.3);daf(B,a+9.75,'B',.8);riz(B,a+10,1.8,0,.32)
sec(7,8,s7,-15.5,DREAM,.7)
# --- 8 climb, then prayer
def s8(B,a,z):
    p=a+3.9;q=3.9/8
    for i,d in enumerate((0,1,2,3,4,5,6,7)): tar(B,a+i*q,d,.5);tar(B,a+i*q,d-7,.4);daf(B,a+i*q,'D',.45+.03*i);daf(B,a+(i+.5)*q,'t',.4);san(B,a+(i+.5)*q,d+4,.28)
    B.add(drone(z-a+.4,cut=500),a,.35)
    B.add(bow(hz(7),z-p,1500,.4),p,.2,-.3);B.add(bow(hz(9),z-p,1500,.6),p,.17,.3);B.add(bow(hz(11),z-p-.3,1700,.8),p+.3,.15)
    for j,d in enumerate((7,9,11,14)): san(B,p+j*.25,d,.36,4)
sec(8,9,s8,-15,DREAM,.45)
# --- 9 gift of the feather, fire
def s9(B,a,z):
    B.add(drone(z-a+.4,146.83,cut=800,att=.8),a,.22)
    for i,(d,l) in enumerate(((7,1),(9,1),(8,1),(7,1),(4,1),(7,1),(9,1),(11,2))): 
        t=a+.3+i*.48; san(B,t,d,.42,4); tar(B,t,d-7,.28)
    for j in range(16): san(B,a+4+j*.11,(7,9,11,12,14)[j%5]+(j//5),.24,4,np.sin(j)*.6)
    f=a+5.75;daf(B,f,'B',.6);riz(B,f,1.4,0,.3);B.add(drone(z-f,cut=700,att=.1),f,.35)
    g=f+1.5;k=(z-g)/6
    for i,d in enumerate((7,8,9,11,12,11)): tar(B,g+i*k,d,.5);san(B,g+i*k,d,.42);B.add(bow(hz(d),k*1.2,2000,.05),g+i*k,.18)
    pat(B,g,k/2,'D.tTD.tTDTTT',.55)
sec(9,10,s9,-14.5,DREAM,.35)
# --- 10 flight, tears, triumph
def s10(B,a,z):
    c=a+2.02;q=2.02/8
    for i,d in enumerate((11,9,11,12,11,9,8,9)): tar(B,a+i*q,d,.5);san(B,a+i*q,d,.4);tar(B,a+i*q,d-7,.35)
    pat(B,a,q/2,'D.tTD.tT'*2,.6);B.add(drone(z-a+.3,cut=700,att=.1),a,.3)
    for t,d,l in((0,8,.7),(.65,7,.7),(1.3,9,.7),(1.95,11,.8)): B.add(bow(hz(d),l+.2,2000,.12),c+t,.32,.1);san(B,c+t,d-7,.35,4);san(B,c+t+.3,d-3,.25,4)
    h=a+4.72;daf(B,h,'B',1.);k=(z-h)/6
    for i,d in enumerate((7,9,11,12,11,14)): tar(B,h+i*k,d,.5);tar(B,h+i*k+k/2,d,.35);tar(B,h+i*k,d-7,.45);san(B,h+i*k,d,.45);B.add(bow(hz(d),k*1.15,2200,.04),h+i*k,.22)
    pat(B,h,k/4,'D..tT.t.D.D.T.ttTTDTDTTT',.7)
sec(10,11,s10,-13.5)
def s11(B,a,z):
    B.add(drone(z-a-.3,146.83,cut=600,att=1,rel=2),a,.2)
    for t,d in((.3,4),(.7,7),(1.1,8),(1.5,9),(2.15,11),(2.5,9),(2.85,8),(3.2,7),(3.6,9),(4.15,8),(4.6,9),(5.05,11),(5.5,12),(5.95,11)): san(B,a+t,d,.42,4)
    for t,d in((.3,0),(2.15,4),(4.15,1)): tar(B,a+t,d,.35,2.4)
    daf(B,a+2.15,'B',.5); B.add(bow(hz(11),2,1500,.3),a+2.15,.16); B.add(bow(hz(8),1.8,1300,.5),a+4.2,.12)
    e=E[11]+.05
    for j,d in enumerate((0,4,7,9,11,14)): san(B,e+j*.07,d,.34,4,(j-2.5)*.2)
    tar(B,e,-7,.4,2.4); tar(B,e,0,.35,2.4); daf(B,e,'D',.35)
sec(11,12,s11,-15.5,DREAM,.5)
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
# 0 baby appears, turning away
X.add(thud(120,.4),at(0,1.4),.4,.4);spark(at(0,1.4),10,.4);X.add(sweep(whoosh(.6,200,1800),.1,-.5),at(0,2.75),.5);cry(at(0,3.15),.7,430,.22)
# 1 gallop, bubble, curtain, sun
for j in range(6):
    for o,p in((0,-.3),(.1,-.1),(.27,.1)):hoof(at(1,.1+j*.57+o),.6,p)
X.add(nrm(np.sin(2*np.pi*np.cumsum(300+900*tt(.16)/.16)/SR)*np.sin(np.pi*tt(.16)/.16)),at(1,2.55),.25,.4)
X.add(sweep(whoosh(.8,250,2600,.4),-.7,.7),at(1,4.25),.6);spark(at(1,6.1),24,.9,.1)
# 2 hood flies off, snow, whispers
X.add(sweep(whoosh(.45,500,5000,.4),-.2,.6),at(2,.9),.7);spark(at(2,1),30,1.2,.1)
for j in range(7):
    d=.34;w=bp(noise(d),2200,6500)*np.repeat(R.uniform(.1,1,12),int(d*SR)//12+1)[:int(d*SR)]*np.sin(np.pi*tt(d)/d);X.add(nrm(w),at(2,3.1+j*.42),.22,(-1)**j*.5)
# 3 mocking pops, ride
for j in range(4):
    x=tt(.12);X.add(np.sin(2*np.pi*np.cumsum(420+90*j+500*x/.12)/SR)*np.sin(np.pi*x/.12),at(3,.4+j*.22),.28,(-.6,-.3,.4,.7)[j])
cry(at(3,1.3),.6,440,.16)
for j in range(3):
    for o in(0,.12,.3,.42):hoof(at(3,4.25+j*.62+o),.6,-.4+.3*j)
# 4 crying in the wind, giant wings, arrival
wind(at(4,0),6.9,.32)
for o,d,f in((.35,.7,430),(1.25,.55,460),(2.1,.8,420),(3.1,.6,450)):cry(at(4,o),d,f,.22)
for j,o in enumerate((3.9,4.6,5.25,5.85,6.4)):X.add(sweep(whoosh(.62,60,600,.5),.6-j*.25,.3-j*.2),at(4,o-.2),.5+.12*j)
X.add(thud(50,1.3),at(4,6.95),1.);spark(at(4,7),22,.8)
# 5 chicks, take-off, heart, flight
for j in range(13):chirp(at(5,.15+j*.26+R.uniform(0,.08)),(-.5,0,.5)[j%3])
for j in range(5):X.add(flap(),at(5,1.8+j*.27),.7*(1-.1*j),-.2+.2*j)
spark(at(5,4.6),16,.7,.09)
for j in range(6):X.add(flap(.26,90,1400),at(5,6.45+j*.27),.65,-.4+.15*j)
# 6 seasons tick, boulder heave
for j in range(4):X.add(sweep(whoosh(.35,500,3000),-.4,.4),at(6,.1+j*1.1),.3)
for j in range(3):chirp(at(6,.5+j*1.2),-.5,.12)
X.add(nrm(bp(noise(.6),70,700)*env(.6,((0,0),(.1,1),(.45,.7),(.6,0)))),at(6,4.72),.7);X.add(thud(58,1),at(6,5.28),.8);chirp(at(6,5.5),.5);chirp(at(6,5.8),-.5)
# 7 dream gallop, scene flip, accusation
w=whoosh(1.3,80,900,.5);X.add(sweep(w,-.5,.5),at(7,.8),.45)
for j in range(4):
    for o in(0,.1,.27):hoof(at(7,1.4+j*.57+o),.4,0)
X.add(sweep(whoosh(.7,3000,300,.4),.6,-.6),at(7,5.1),.5);X.add(thud(60,1),at(7,9.75),.7)
# 8 steps on rock, wind
wind(at(8,0),3.9,.45)
for j in range(6):X.add(nrm(thud(110,.18)+.4*bp(noise(.18),900,4500)*np.exp(-tt(.18)*35)),at(8,.35+j*.6),.55,-.3+.1*j)
# 9 feather shimmer, fire
X.add(sweep(whoosh(1.1,600,4200,.5),-.4,.5),at(9,3.95),.35);spark(at(9,4),34,1.5,.1)
d=3.1;fl=bp(noise(d),60,500)*.7;cr=np.zeros(int(d*SR))
for j in range(60):
    i=int(R.uniform(0,d-.05)*SR);k=bp(noise(.03),900,7000)*np.exp(-tt(.03)*160);cr[i:i+len(k)]+=k*R.uniform(.4,1.6)
X.add(nrm(fl/np.abs(fl).max()*.6+cr/np.abs(cr).max())*env(d,((0,0),(.3,1),(2.8,1),(3.1,0))),at(9,5.8),.6)
for j in range(5):X.add(flap(.28,80,1300),at(9,7.15+j*.32),.6)
X.add(sweep(whoosh(.9,120,1500,.6),-.3,.3),at(9,6.9),.6)
# 10 wings, robe, spear cheer
for j in range(6):X.add(flap(.26,90,1500),at(10,.05+j*.3),.6,-.3+.12*j)
X.add(nrm(bp(noise(.7),150,2200)*env(.7,((0,0),(.02,1),(.15,.45),(.7,0)))),at(10,4.75),.5);spark(at(10,4.75),30,.9,.11)
for j in range(4):X.add(thud(90,.25),at(10,5.0+j*.3),.4,(-1)**j*.5)
# 11 feather, hero, night breeze
spark(at(11,.2),26,1.8,.09);X.add(sweep(whoosh(.8,150,1800,.5),-.4,.4),at(11,1.9),.5)
for j in range(3):
    for o in(0,.1,.27):hoof(at(11,2.4+j*.55+o),.35,0)
wind(at(11,4),TOT-at(11,4)-.2,.4)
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
ev={'hoof':(1,.5,2),'pop':(2,.95,.5),'cry':(4,.4,2),'wings':(4,3.7,3),'arrive':(4,6.9,.8),'chicks':(5,.2,3),'boulder':(6,4.8,.8),'climb':(8,.3,3),'feather':(9,4,1.2),'fire':(9,6,2.5),'dress':(10,4.7,.8)}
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
