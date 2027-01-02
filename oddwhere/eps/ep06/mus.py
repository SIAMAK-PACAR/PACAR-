"""ep06 sound: a small musette waltz in A minor for accordion (an instrument that is itself a bellows), upright bass and guitar, 176 bpm, own melody and synthesis.
Ticks and puffs of air follow the pictures. The band stops dead when the clocks stop, in the hook and again in the flood."""
import numpy as np, soundfile as sf, json, math
from scipy.signal import resample_poly,butter,sosfilt
sr=48000;vo,_=sf.read('vo.wav');vo=resample_poly(vo,2,1);d=json.load(open('cues.json'));C={c['s']:c for c in d['cues']};O=[c['s'] for c in d['cues']];ST={s:(0 if i==0 else C[s]['a']-.13) for i,s in enumerate(O)}
M=lambda s,i:C[s]['m'][i]
N=len(vo);m=np.zeros(N+sr*6);fx=np.zeros(N+sr*6);rg=np.random.default_rng(6);hz=lambda n:440*2**((n-69)/12);tt=lambda l:np.arange(int(sr*l))/sr
def add(b,s,t,g=1):
    i=max(0,int(t*sr));s=s[:max(0,len(b)-i)];b[i:i+len(s)]+=s*g
def bp(z,a,b):return sosfilt(butter(2,[a,b],'band',fs=sr,output='sos'),z)
def acc(n,l,br=1):      # two reeds slightly apart beat against each other: the musette sound
    t=tt(l+.06);o=0
    for det,g in((-.0045,.8),(.0045,.8),(0,.5)):
        f=hz(n)*(1+det);o=o+g*sum(np.sin(6.283*f*k*t+k*det*900)*a for k,a in((1,1),(2,.55),(3,.50),(4,.22),(5,.20),(6,.10),(7,.09),(9,.04)))
    return o*np.minimum(1,t/.022)*np.clip((l+.05-t)/.05,0,1)*(.85+.15*np.sin(np.pi*np.clip(t/l,0,1)))*br
def bass(n,l=.5):t=tt(l);f=hz(n);return sum(np.sin(6.283*f*k*t)*np.exp(-t*(4+2.5*k))/k**1.2 for k in range(1,6))*np.minimum(1,t*300)*np.clip((l-t)/.05,0,1)
def gtr(n,l=.16):t=tt(l);f=hz(n);return sum(np.sin(6.283*f*k*t)*np.exp(-t*(16+5*k))/k for k in range(1,8))*np.minimum(1,t*900)
def tick(f=1900,l=.06):t=tt(l);return (np.sin(6.283*f*t)+.5*np.sin(6.283*f*1.52*t))*np.exp(-t*110)
def puff(l=.5,a=300,b=2600):t=tt(l);return bp(rg.normal(size=len(t)),a,b)*np.minimum(1,t/.05)*np.exp(-t*5.5/l*.8)*np.clip((l-t)/.05,0,1)
def thump(f0=130,l=.25):t=tt(l);return np.sin(6.283*(48*t+(f0-48)/22*(1-np.exp(-22*t))))*np.exp(-t*15)
def bell(n,l=1.3):t=tt(l);f=hz(n);return sum(np.sin(6.283*f*k*t)*np.exp(-t*(3+2*k))*a for k,a in((1,1),(2.76,.5),(5.4,.25)))*np.minimum(1,t*800)
def bloop(f=500,l=.16,up=1.9):t=tt(l);q=f*(1+(up-1)*(t/l)**1.5);return np.sin(6.283*np.cumsum(q)/sr)*np.exp(-t*16)*np.minimum(1,t*400)
def noise(l,a,b):t=tt(l);return bp(rg.normal(size=len(t)),a,b)*np.sin(np.pi*np.clip(t/l,0,1))**.5
def slide(a,b,l,p=.8):t=tt(l);f=a+(b-a)*(t/l)**p;return np.sin(6.283*np.cumsum(f)/sr)*np.sin(np.pi*t/l)**.7
STOP1=3.42;ks=math.floor((M('flood',1)-ST['flood']-.05)/.62);STOP2=ST['flood']+ks*.62;BACK1=ST['pipe']+1.55;BACK2=ST['alone']+.1;END=N/sr
quiet=lambda t:STOP1-.01<=t<BACK1 or STOP2-.01<=t<BACK2
b=60/176
CH=[(45,(57,60,64)),(45,(57,60,64)),(40,(56,62,64)),(40,(56,62,64)),(40,(56,62,64)),(40,(56,62,64)),(45,(57,60,64)),(45,(57,60,64)),(38,(57,62,65)),(38,(57,62,65)),(45,(57,60,64)),(45,(57,60,64)),(40,(56,62,64)),(47,(56,62,65)),(45,(57,60,64)),(45,(57,60,64))]
# melody: (bar, beat, note, length in beats)
ME=[(0,0,76,1),(0,1,75,.5),(0,1.5,76,.5),(0,2,81,1),(1,0,84,2),(1,2,83,1),(2,0,80,1),(2,1,79,.5),(2,1.5,80,.5),(2,2,83,1),(3,0,86,2.6),(4,0,86,.5),(4,.5,84,.5),(4,1,83,1),(4,2,80,1),(5,0,76,2),(5,2,78,.5),(5,2.5,80,.5),(6,0,81,1),(6,1,83,.5),(6,1.5,84,.5),(6,2,88,1),(7,0,84,2.6),
(8,0,81,1),(8,1,80,.5),(8,1.5,81,.5),(8,2,86,1),(9,0,89,2),(9,2,86,1),(10,0,88,1),(10,1,84,1),(10,2,81,1),(11,0,76,2.5),(12,0,83,.5),(12,.5,84,.5),(12,1,83,.5),(12,1.5,82,.5),(12,2,83,1),(13,0,80,1),(13,1,77,1),(13,2,74,1),(14,0,72,1),(14,1,76,1),(14,2,80,1),(15,0,81,2.4)]
def play(t0,t1,g=1,bar0=0,mel=1):
    k=0;t=t0
    while t<t1-.05:
        r,c=CH[(k+bar0)%16]
        add(m,bass(r-0 if k%2==0 else r+7),t,.22*g)
        for q in(1,2):
            if t+q*b<t1-.05:
                for n in c:add(m,gtr(n),t+q*b,.034*g)
                add(m,bp(rg.normal(size=4000),3000,9000)*np.exp(-np.arange(4000)/700),t+q*b,.05*g)
        if mel:
            for (B,q,n,l) in ME:
                if B==(k+bar0)%16:
                    x=t+q*b
                    if x<t1-.05:add(m,acc(n,min(l*b*.93,t1-x),1),x,.030*g);add(m,acc(n-12,min(l*b*.93,t1-x),1),x,.012*g)
        else:
            for n in c:add(m,acc(n+12,3*b*.8,1),t,.008*g)
        k+=1;t+=3*b
play(0,STOP1,1.15);play(BACK1,ST['tick']-.1,.9,0);play(ST['tick'],ST['street']-.05,.75,8,0);play(ST['street'],ST['late']-.1,1,0);play(ST['late'],ST['grow']-.05,.75,8,0);play(ST['grow'],ST['flood'],1.1,4);play(ST['flood'],STOP2,.8,12);play(BACK2,ST['beer']-.1,.9,0);play(ST['beer'],END-1.3,1.05,0)
for n in(45,57,64,69,72,81):add(m,acc(n,1.0),END-1.25,.022)
# stop: the accordion runs out of air
for x in(STOP1,STOP2):
    t=tt(.9)
    for n in(64,69,76):f=hz(n)*(1-.30*(t/.9)**1.6);ph=np.cumsum(f)/sr*6.283;add(m,(np.sin(ph)+.5*np.sin(2*ph)+.4*np.sin(3*ph))*np.exp(-t*3.2)*np.clip((.9-t)/.3,0,1),x,.055)
    add(fx,thump(110,.5),x,.7);add(fx,tick(900,.12),x,.35)
# hook: puff and tick together every .62 s
def beat(a,e,off,P=.62,g=1):
    k=0
    while a+off+k*P<e-.05:
        x=a+off+k*P
        if x>=a-.01:add(fx,puff(.42),max(0,x),.34*g)
        if x+.47<e:add(fx,tick(),max(0,x+.47),.30*g);add(fx,tick(1250),max(0,x+.47),.22*g)
        k+=1
beat(0,STOP1,-.30+.62);add(fx,puff(.3),0,.25);add(fx,tick(),.17,.3)
p=ST['pipe'];m0=M('pipe',0)
for i in range(4):add(fx,tick(500+60*i,.08),p+.5+i*.16,.10)
add(fx,slide(200,640,.8),m0-.32,.10);add(fx,noise(.7,300,2500),m0-.3,.30);[add(fx,bloop(420+120*i,.12),m0+.25+.09*i,.16) for i in range(3)]
beat(m0+.45,ST['puff'],0,1.05,1.1)
s=ST['puff']
for k in range(3):
    x=s+.25+1.28*k;add(fx,thump(120,.4),x,.65);add(fx,puff(1.0,200,1800),x,.55)
    for j in range(3):
        if x+.72+.09*j<ST['tick']:add(fx,tick(1700+200*j),x+.72+.09*j,.28)
# clock-hand wipes
for w in('puff','tap','grow','beer'):
    for j in range(7):add(fx,tick(1500+130*j),ST[w]+.06*j,.20)
    add(fx,noise(.45,600,5000),ST[w],.30);add(fx,bell(93,.9),ST[w]+.42,.05)
a,b_,c_,d_=C['tick']['m'];s=ST['tick']
for x in(s+.35,s+1.75,a+.55,b_+.02,c_+.02):
    add(fx,puff(.45,250,2200),x-.10,.50);add(fx,slide(180,330,.25),x,.10);add(fx,tick(800,.1),x+.10,.50);add(fx,tick(2100),x+.10,.30);add(fx,puff(.35,200,900),x+.55,.22)
add(fx,bell(88),d_+.05,.14)
s=ST['street']
for i in range(12):add(fx,bloop(520+35*i,.10,1.5),s+.05+.09*i,.16)
k=0
while s+1.3+k*.62<ST['tap']-.1:add(fx,tick(),s+1.3+k*.62,.16);k+=1
t=tt(.13)
for x in(s+3.1,s+3.34):q=420*(1-.35*t/.13);ph=np.cumsum(q)/sr*6.283;add(fx,(np.sin(ph)+.6*np.sin(2*ph)+.5*np.sin(3*ph)+.5*bp(rg.normal(size=len(t)),500,2500))*np.sin(np.pi*t/.13)**.6,x,.13)   # the poodle
s=ST['tap'];a,b_=C['tap']['m']
for x in(s+.15,s+1.55,s+2.05):add(fx,tick(700,.1),x,.25);add(fx,slide(900,1200,.25),x+.2,.03)
for x in(s+.55,b_-.45):add(fx,bloop(300,.25,2.3),x,.30);add(fx,thump(200,.15),x+1.0,.40);add(fx,bell(84,.6),x+1.0,.06)
for i in range(9):add(fx,bloop(rg.uniform(700,1100),.07,1.7),s+2.1+.45*i,.09)
for x in(a+.25,b_+.35):add(fx,bell(91,1.0),x,.11);add(fx,bell(96,1.0),x+.07,.09)
s=ST['hotel'];a=M('hotel',0)
for i in range(74):add(fx,tick(1400+12*i,.04),s+.15+.019*i,.085)
add(fx,bell(86,1),s+1.62,.10);add(fx,noise(.9,1500,7000),a-.15,.28)
for j in range(2):add(fx,thump(170,.2),a+.8+.6*j,.45);add(fx,bell(89+3*j,1),a+.8+.6*j,.08)
s=ST['late']
for x in(.25,2.45,4.65):
    add(fx,puff(2.3,200,1500),s+x,.40);add(fx,tick(1900),s+x+.60,.42);add(fx,tick(1000,.1),s+x+2.65,.42);add(fx,bell(93,.6),s+x+.60,.05);add(fx,bell(81,.8),s+x+2.65,.06)
s=ST['grow']
for i in range(60):x=s+.12+2.2*(i/60)**.8;add(fx,bloop(380+9*i+rg.uniform(-40,40),.08,1.5),x,.10);add(fx,tick(rg.uniform(1300,2400),.04),x+.02,.08)
s=ST['flood'];a=M('flood',0);beat(s,STOP2,0,.62,.8)
L=ST['alone']-a+.45;t=tt(L);w=bp(rg.normal(size=len(t)),120,1300)*(1+.4*np.sin(6.283*.55*t))*np.minimum(1,t/1.3)*np.clip((L-t)/.5,0,1);add(fx,w,a-.45,.30)
for i in range(34):add(fx,bloop(rg.uniform(300,800),rg.uniform(.06,.13),rg.uniform(1.4,2.2)),STOP2-.9+rg.uniform(0,2.6),.14)
s=ST['alone'];a,b_=C['alone']['m'];beat(s,a+.9,0,.62,.8)
add(fx,bloop(240,.22,3),a+1.0,.45);add(fx,puff(1.2,500,4000),a+1.05,.40)
x=a+1.05;i=0
while x<ST['beer']-.5:
    if not b_-.2<x<b_+.3:add(fx,thump(170+30*(i%2),.12),x,.30);add(fx,tick(1500 if i%2 else 1900),x,.16)
    x+=.449/1;i+=1
add(fx,bell(93,.5),b_+.15,.06)
s=ST['beer'];a,b_,c_=C['beer']['m'];k=0
while s+k*.78<c_+1.1:add(fx,puff(.5,250,1700),s+k*.78,.28);k+=1
l=b_-a;add(fx,noise(l,500,3000)*1.0,a,.20)
for i in range(18):add(fx,bloop(300+34*i,.10,1.4),a+.15+i*(l-.3)/18,.13)
add(fx,slide(300,900,1.15,1.1),b_+.1,.07);add(fx,bell(91,1),b_+1.45,.12);t=tt(.8);add(fx,puff(.9,200,1200),c_+1.15,.30)
s=ST['end'];add(fx,slide(800,160,1.3),s+.45,.09);[add(fx,bloop(700-45*i,.11,.6),s+.45+.11*i,.12) for i in range(12)];add(fx,bell(88,1),s+1.9,.14);add(fx,bell(93,1.2),s+1.98,.12)
m=m[:N];fx=fx[:N];env=np.convolve(abs(vo),np.ones(9600)/9600,'same');q=np.minimum(1,env/.03);m*=1-.50*q;fx*=1-.48*q;e=int(sr*.25);m[-e:]*=np.linspace(1,0,e);fx[-e:]*=np.linspace(1,0,e)
v=vo/abs(vo).max()*.85;m*=.72;fx*=.52;o=v+m+fx;o=np.tanh(o*1.05)*.93
sf.write('mix.wav',np.stack([o,o],1),sr);print('rms vo,mus,fx',*[round(float(np.sqrt((q**2).mean())),4) for q in(v,m,fx)])
print('ratio dB per scene (voice vs rest):',{s:round(20*math.log10(np.sqrt((v[int(C[s]['a']*sr):int(C[s]['b']*sr)]**2).mean())/np.sqrt(((m+fx)[int(C[s]['a']*sr):int(C[s]['b']*sr)]**2).mean())),1) for s in O})
