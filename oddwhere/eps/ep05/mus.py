"""ep05 sound: a small 1949-style swing band in F (walking bass, vibraphone, brushes, 132 bpm), own synthesis, with water everywhere.
The band stops dead on "Nobody laughed", tumbles down on "disaster" and comes back quietly for Cambridge."""
import numpy as np, soundfile as sf, json
from scipy.signal import resample_poly,butter,sosfilt
sr=48000;vo,_=sf.read('vo.wav');vo=resample_poly(vo,2,1);d=json.load(open('cues.json'));C={c['s']:c for c in d['cues']};O=[c['s'] for c in d['cues']];ST={s:(0 if i==0 else C[s]['a']-.13) for i,s in enumerate(O)}
N=len(vo);m=np.zeros(N+sr*6);fx=np.zeros(N+sr*6);rg=np.random.default_rng(5);hz=lambda n:440*2**((n-69)/12);tt=lambda l:np.arange(int(sr*l))/sr
def add(b,s,t,g=1):
    i=max(0,int(t*sr));s=s[:max(0,len(b)-i)];b[i:i+len(s)]+=s*g
def bp(z,a,b):return sosfilt(butter(2,[a,b],'band',fs=sr,output='sos'),z)
def bass(n,l=.42):t=tt(l);f=hz(n);return sum(np.sin(6.283*f*k*t)*np.exp(-t*(3.5+2.5*k))/k**1.2 for k in range(1,6))*np.minimum(1,t*300)*np.clip((l-t)/.05,0,1)
def vib(n,l=1.5):t=tt(l);f=hz(n);return (np.sin(6.283*f*t)*np.exp(-t*2.3)+.22*np.sin(6.283*f*4*t)*np.exp(-t*9)+.05*np.sin(6.283*f*10*t)*np.exp(-t*30))*(1+.28*np.sin(6.283*5.5*t))*np.minimum(1,t*500)*np.clip((l-t)/.1,0,1)
def brush(l=.16,g=1):t=tt(l);return bp(rg.normal(size=len(t)),2500,9000)*np.minimum(1,t*60)*np.exp(-t*20)*g
def ride(l=.22):t=tt(l);return (bp(rg.normal(size=len(t)),6000,13000)+.3*np.sin(6.283*5200*t))*np.exp(-t*22)
def thump(f0=130,l=.25):t=tt(l);return np.sin(6.283*(48*t+(f0-48)/22*(1-np.exp(-22*t))))*np.exp(-t*15)
def bloop(f=500,l=.16,up=1.9):t=tt(l);q=f*(1+(up-1)*(t/l)**1.5);return np.sin(6.283*np.cumsum(q)/sr)*np.exp(-t*16)*np.minimum(1,t*400)
def noise(l,a,b):t=tt(l);return bp(rg.normal(size=len(t)),a,b)*np.sin(np.pi*np.clip(t/l,0,1))**.5
def whoosh(l=.6,a=300,b=3000):t=tt(l);return bp(rg.normal(size=len(t)),a,b)*np.sin(np.pi*t/l)**2
def slide(a,b,l,p=.8):t=tt(l);f=a+(b-a)*(t/l)**p;return np.sin(6.283*np.cumsum(f)/sr)*np.sin(np.pi*t/l)**.7
def clank(f=420,l=.3):t=tt(l);return sum(np.sin(6.283*f*k*t)*np.exp(-t*(14+6*k)) for k in(1,2.76,5.4))*np.minimum(1,t*900)
def water(b,t0,l,g,dens=16):      # running water: soft noise and many small bubbles
    add(b,noise(l,350,1900)*(1+.35*np.sin(6.283*2.1*tt(l))),t0,g*.16)
    for _ in range(int(l*dens)):add(b,bloop(rg.uniform(380,1300),rg.uniform(.05,.12),rg.uniform(1.3,2.2)),t0+rg.uniform(0,l-.1),g*rg.uniform(.05,.22))
b=60/132;sw=.64;mu=C['laugh']['m'][0]-.05;back_=ST['many'];dis=C['game']['m'][3]+1.25;cam=ST['cam']+.9
ch=[((41,45,48,50),(69,72,76)),((38,42,45,48),(66,72,76)),((43,46,50,53),(65,70,74)),((36,40,43,46),(64,70,74))]
lead=[(0,81),(1.64,79),(2,77),(3.64,74),(5,77),(6.64,76),(8,74),(9.64,77),(10,81),(12,82),(13.64,79),(14,76)]
t=0;k=0
def quiet(t):return mu<=t<back_ or dis<=t<cam
while t<N/sr-.5:
    if quiet(t):t=back_ if t<back_ else cam;k=(k//16+1)*16;continue
    r,c=ch[(k//4)%4];g=.75 if t>=cam else 1
    add(m,bass(r[k%4]),t,.20*g);add(m,ride(),t,.030*g)
    if k%2:add(m,brush(),t,.10*g);add(m,ride(),t+b*sw,.022*g)
    if k%4 in(1,) or (k%8==6):
        for n in c:add(m,vib(n-0,1.0),t+(b*sw if k%8==6 else 0),.022*g)
    k+=1;t+=b
t=0
while t<N/sr:
    for q,n in lead:
        x=t+q*b
        if not quiet(x) and not quiet(x+.3) and x<N/sr-.8 and not (ST['garage']<x<ST['garage']+3.5):add(m,vib(n+(12 if int(t/(16*b))%4==3 else 0)*0,1.3),x,.045*(.75 if x>=cam else 1))
    t+=16*b
# sound of the pictures
water(fx,0,ST['what']+.3,1.15,22)
for x in('what','garage','cam'):add(fx,whoosh(.75,250,2200),ST[x]-.36,.75);[add(fx,bloop(rg.uniform(400,900),.1),ST[x]-.2+rg.uniform(0,.5),.10) for _ in range(7)]
water(fx,ST['what']+.4,3.0,.55)
for i in range(4):
    x=ST['money']-.55+.72*i+.12+.84
    if x>ST['money']:add(fx,bloop(260,.28,2.4),x,.42);add(fx,whoosh(.25,600,4000),x,.35);add(fx,vib(93+2*i,.9),x+.06,.05);add(fx,vib(98+2*i,.9),x+.13,.05)
f=C['flow']['m'];water(fx,ST['flow']+.2,5.4,.60)
for j,x in enumerate(f[:2]):add(fx,clank(620+90*j),x-.05,.10);add(fx,slide(260,620,.9),x+.15,.05)
for j in range(6):add(fx,thump(150,.18),f[2]+.05+j*.22,.35)
v=C['valve']['m'][0]
for j in range(6):add(fx,slide(700+60*j,960+60*j,.10),v+j*.125,.045);add(fx,clank(900,.1),v+j*.125,.035)
water(fx,v+.2,2.1,.75);add(fx,slide(240,760,1.6),v+.3,.05)
a=ST['garage']
for j in range(13):add(fx,clank(300+14*j,.14),a+.25+j*.075,.055);add(fx,noise(.07,500,3000),a+.25+j*.075,.12)
for j in range(4):add(fx,thump(200,.14),C['garage']['m'][1]+.18+j*.10,.42)
for j in range(5):add(fx,clank(1300,.2),a+1.9+j*.43,.035)
a=ST['plane'];l=2.0;t=tt(l);z=sum(np.sin(6.283*q*t+np.sin(6.283*3*t)*.4)/(i+1) for i,q in enumerate((74,111,148,222)));add(fx,z*(.7+.3*np.sin(6.283*22*t))*np.sin(np.pi*t/l)**.6,a-.12,.14);add(fx,thump(150,.35),a+1.22,.55);add(fx,clank(330,.4),a+1.22,.10)
a=C['clog']['m'][0];water(fx,ST['clog'],5.9,.22,6);add(fx,slide(300,720,.5),a+1.2,.06);add(fx,slide(900,1500,.35),a+1.65,.04)
t=tt(1.1);z=bp(rg.normal(size=len(t)),900,2600)*(.4+.6*(np.sin(6.283*3.1*t)>0))*np.sin(np.pi*t/1.1)**.5;add(fx,z,a+1.9,.10);[add(fx,np.sin(6.283*880*tt(x))*np.hanning(int(sr*x)),a+2.0+o,.045) for o,x in((0,.07),(.14,.07),(.28,.16),(.52,.07),(.66,.16))]
a=ST['laugh']
for j in range(30):add(fx,clank(rg.choice([520,590,660,740]),.08),a+1.5+j*.072+rg.uniform(0,.02),.040)
add(fx,brush(.3),mu,.25)
for j in range(14):add(fx,bloop(420+38*j,.10,1.6),ST['many']+.07+.085*j,.20)
add(fx,vib(93,1.2),C['many']['m'][0]+.05,.07);add(fx,clank(700,.3),C['many']['m'][0]+.05,.08)
g=C['game']['m'];[add(fx,clank(620+110*j),g[j]-.05,.10) for j in range(2)];add(fx,vib(89,1),g[2],.06)
for j in range(26):x=g[1]+.4+j*.2;add(fx,slide(620+(j%3)*80,820+(j%3)*80,.09),x,.022+.0008*j)
water(fx,g[1]+.4,g[3]-g[1]+.6,.50,9)
# the band falls over, then the flood
t=tt(1.1)
for n in(69,72,76,45):f_=hz(n)*(1-.55*(t/1.1)**1.3);add(m,np.sin(6.283*np.cumsum(f_)/sr)*np.exp(-t*1.2)*np.clip((1.1-t)/.3,0,1),dis-.15,.05)
add(fx,thump(90,.7),dis+.1,.8);add(fx,whoosh(1.3,200,3500),dis-.1,.9);water(fx,dis,ST['cam']-dis+.1,1.25,26)
a=ST['cam'];water(fx,a+.9,4.8,.40,8)
for j in range(11):add(fx,thump(140,.16),a+.55+j*.5,.34);add(fx,clank(260,.12),a+.8+j*.5,.035)
add(fx,clank(520,.5),C['cam']['m'][1]+.1,.14)
a=ST['end']
for j in range(6):add(fx,whoosh(.28,500,2500),a+.1+j*.42,.35);add(fx,clank(1500,.06),a+.25+j*.42,.06);add(fx,clank(1200,.06),a+.46+j*.42,.05)
m=m[:N];fx=fx[:N];env=np.convolve(abs(vo),np.ones(9600)/9600,'same');q=np.minimum(1,env/.03);m*=1-.40*q;fx*=1-.30*q;e=int(sr*.3);m[-e:]*=np.linspace(1,0,e);fx[-e:]*=np.linspace(1,0,e)
o=vo/abs(vo).max()*.85+m*1.0+fx*.75;o=np.tanh(o*1.05)*.93
sf.write('mix.wav',np.stack([o,o],1),sr);print('rms vo,mus,fx',*[round(float(np.sqrt((q**2).mean())),4) for q in(vo/abs(vo).max()*.85,m,fx*.75)])
