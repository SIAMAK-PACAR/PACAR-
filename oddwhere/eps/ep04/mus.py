"""ep04 sound: a light mechanical tune in G major (marimba, plucked bass, wood ticks at 108 bpm), own synthesis.
On the calm weather line the machine winds down to nothing; it starts again when the weather turns."""
import numpy as np, soundfile as sf, json
from scipy.signal import resample_poly,butter,sosfilt
sr=48000;vo,_=sf.read('vo.wav');vo=resample_poly(vo,2,1);d=json.load(open('cues.json'));C={c['s']:c for c in d['cues']};O=[c['s'] for c in d['cues']];ST={s:(0 if i==0 else C[s]['a']-.13) for i,s in enumerate(O)}
N=len(vo);m=np.zeros(N+sr*6);fx=np.zeros(N+sr*6);rg=np.random.default_rng(4);hz=lambda n:440*2**((n-69)/12);tt=lambda l:np.arange(int(sr*l))/sr
def add(b,s,t,g=1):
    i=max(0,int(t*sr));s=s[:max(0,len(b)-i)];b[i:i+len(s)]+=s*g
def bp(z,a,b):return sosfilt(butter(2,[a,b],'band',fs=sr,output='sos'),z)
def mar(n,l=.7):t=tt(l);f=hz(n);return (np.sin(6.283*f*t)*np.exp(-t*7)+.28*np.sin(6.283*f*3.93*t)*np.exp(-t*22)+.10*np.sin(6.283*f*9.2*t)*np.exp(-t*45))*np.minimum(1,t*700)
def pluck(n,l=.6):t=tt(l);f=hz(n);return sum(np.sin(6.283*f*k*t)*np.exp(-t*(5+3*k))/k for k in range(1,7))*np.minimum(1,t*500)
def tick(f=1900,q=80):t=tt(.07);return np.sin(6.283*f*t)*np.exp(-t*q)+.3*rg.normal(size=len(t))*np.exp(-t*260)
def thump(f0=130,l=.25):t=tt(l);return np.sin(6.283*(48*t+(f0-48)/22*(1-np.exp(-22*t))))*np.exp(-t*15)
def puff(l=.5,a=250,b=1400):t=tt(l);return bp(rg.normal(size=len(t)),a,b)*np.sin(np.pi*t/l)**2
def pad(ns,l):t=tt(l);return sum(np.sin(6.283*hz(n)*t*(1+q))*(.6+.4*np.sin(6.283*.35*t+n)) for n in ns for q in(-.0015,.0015))*np.minimum(1,t/.4)*np.clip((l-t)/.5,0,1)
def slide(a,b,l):t=tt(l);f=a+(b-a)*(t/l)**.8;return np.sin(6.283*np.cumsum(f)/sr)*np.sin(np.pi*t/l)**.7
b=60/108/2;calm=ST['calm']+.4;dead=C['calm']['m'][0]+1.6;wake=ST['wake']+.35
prog=[(43,[67,71,74,79]),(40,[64,67,71,76]),(36,[64,67,72,76]),(38,[66,69,74,78])]
pat=[0,None,2,1,None,3,None,2,1,None,3,None,2,None,1,3];k=0;t=0
while t<N/sr-.9:
    r,c=prog[(k//16)%4];step=b
    if calm<=t<wake:                                   # winding down: slower and slower, then silence
        z=(t-calm)/(dead-calm)
        if z>=1:t=wake;k=(k//16+1)*16;continue
        step=b*(1+3.2*z**1.6);g=1-.55*z
    else:g=1
    q=pat[k%16];low=0 if not calm<=t<wake else -12*0
    if q is not None:add(m,mar(c[q]+(12 if (k//32)%2 and k%16>7 else 0)),t,.085*g)
    if k%8 in(0,5):add(m,pluck(r),t,.12*g)
    add(m,tick(2300 if k%2 else 1700),t,.045*g*(1.4 if k%4==0 else 1))
    k+=1;t+=step
i=0;t=0
while t<N/sr:
    l=b*16
    if t+l<calm or t>=wake:add(m,pad([n-12 for n in prog[i%4][1][:3]],l+.4),t,.012)
    i+=1;t+=l
# breathing clock in the hook and after it wakes
for a0,e in((0,ST['where']),(ST['wake']+.35,ST['end'])):
    t=a0
    while t<e-.4:add(fx,puff(.75,200,900),t,.30);add(fx,tick(900,40),t+.72,.14);t+=1.5
for s in O[1:]:
    if s not in('calm','wake'):add(fx,puff(.38),ST[s]-.16,.5)
for j in range(3):a=ST['where']+(.12*j+.22)*48*55/47/11/1.15;add(fx,thump(170-20*j,.25),a,.5);add(fx,mar(55+j*4),a,.10)
add(fx,slide(700,180,.45),ST['no']+.45,.06);add(fx,slide(800,200,.45),ST['no']+1.25,.06);add(fx,thump(240,.07),ST['no']+1.95,.25);add(fx,thump(260,.07),ST['no']+2.2,.18)
for j in range(4):add(fx,puff(.35,300,1100),ST['push']+.1+j*.62,.40);add(fx,tick(1300,50),ST['push']+.3+j*.62,.18)
w=C['warm']['m'];add(fx,slide(260,560,1.7),w[0]+.2,.05);add(fx,puff(1.8,200,900),w[0]+.1,.40);add(fx,slide(560,240,1.7),w[1]+.2,.045)
for j in range(3):add(fx,mar(91+[0,3,7][j],1.0),w[1]+.5+j*.22,.04)
a=ST['lift'];add(fx,puff(1.4,200,1000),a+.1,.45);add(fx,slide(220,420,1.3),a+.15,.05);l=C['lift']['m'][0]
for j in range(9):add(fx,tick(700+40*(j%2),45),l+.4+j*.29,.16)
a=C['four']['m'][0]
for j in range(4):add(fx,mar(74+[0,2,4,7][j]),a+.5+j*.55,.10)
add(fx,mar(86,1.2),a+2.6,.10)
a=ST['loaf'];add(fx,slide(240,430,.8),a+.75,.06);add(fx,thump(120,.3),a+1.55,.35)
a=ST['man'];z=bp(rg.normal(size=int(sr*1.6)),1500,5000)*np.hanning(int(sr*1.6));add(fx,z,a+.4,.09)
z=bp(rg.normal(size=int(sr*2.4)),500,2600);z=z*np.repeat(rg.uniform(.2,1,240),len(z)//240+1)[:len(z)]*np.hanning(len(z));add(fx,z,a+1.9,.11)
a=ST['wheel'];t=0;st=.09
while t<2.6:add(fx,tick(1100,60),a+t,.16);t+=st;st*=1.14
add(fx,thump(110,.4),C['wheel']['m'][0],.5)
a=ST['move']
for j in range(9):add(fx,thump(150,.10),a+.1+j*.17,.16);add(fx,tick(520,40),a+.15+j*.17,.10)
for j in range(3):add(fx,puff(.22,2000,6000),C['move']['m'][0]+j*.2,.16)
add(fx,thump(230,.08),C['move']['m'][0]+.8,.3);add(fx,tick(1500,30),C['move']['m'][0]+.95,.2)
l=dead-calm;add(fx,slide(300,90,1.2),dead-1.0,.05);add(fx,thump(70,.5),dead,.45)
z=puff(1.8,150,1200);add(fx,z,ST['wake']-.5,.6);add(fx,mar(79,1.2),wake,.12);add(fx,mar(83,1.2),wake+.14,.12);add(fx,mar(86,1.4),wake+.28,.12)
for j in range(9):add(fx,slide(500+rg.uniform(-120,300),900+rg.uniform(0,500),.09),ST['end']+.1+j*.31,.07)
m=m[:N];fx=fx[:N];env=np.convolve(abs(vo),np.ones(9600)/9600,'same');m*=1-.38*np.minimum(1,env/.03);m[-int(sr*.3):]*=np.linspace(1,0,int(sr*.3))
o=vo/abs(vo).max()*.85+m*1.0+fx*.8;o=np.tanh(o*1.05)*.93
sf.write('mix.wav',np.stack([o,o],1),sr);print('rms vo,mus,fx',*[round(float(np.sqrt((q**2).mean())),4) for q in(vo,m,fx)])
