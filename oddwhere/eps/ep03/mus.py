"""ep03 sound: slow organ chords in D minor/F with a soft glass pulse, own synthesis (not the Cage piece).
Everything stops at the '17 months' line: only wind is left, until the next sentence."""
import numpy as np, soundfile as sf, json
from scipy.signal import resample_poly,butter,sosfilt
sr=48000;vo,_=sf.read('vo.wav');vo=resample_poly(vo,2,1);d=json.load(open('cues.json'));C={c['s']:c for c in d['cues']};O=[c['s'] for c in d['cues']];ST={s:(0 if i==0 else C[s]['a']-.13) for i,s in enumerate(O)}
N=len(vo);m=np.zeros(N+sr*6);fx=np.zeros(N+sr*6);rg=np.random.default_rng(3);hz=lambda n:440*2**((n-69)/12);tt=lambda l:np.arange(int(sr*l))/sr
def add(b,s,t,g=1):
    i=max(0,int(t*sr));s=s[:max(0,len(b)-i)];b[i:i+len(s)]+=s*g
def bp(z,a,b):return sosfilt(butter(2,[a,b],'band',fs=sr,output='sos'),z)
def pipe(n,l,at=.12,rel=.25):
    t=tt(l);f=hz(n);v=1+.0016*np.sin(6.283*4.7*t+n);o=sum(np.sin(6.283*f*k*t*1.0+.0025*f*k*np.sin(6.283*.7*t)+k*n)*a for k,a in((1,1),(2,.55),(3,.18),(4,.22),(6,.07),(8,.05)))
    ch=bp(rg.normal(size=len(t)),min(f*2,6000),min(f*2,6000)*1.6)*.10*np.exp(-t*9);return (o+ch)*np.minimum(1,t/at)*np.clip((l-t)/rel,0,1)*v
def glass(n,l=1.0):t=tt(l);return sum(np.sin(6.283*hz(n)*r*t)*np.exp(-t*w)*a for r,w,a in((1,5,1),(2.76,10,.35),(5.4,18,.12)))*np.minimum(1,t*400)
def thump(f0=130,l=.25):t=tt(l);return np.sin(6.283*(48*t+(f0-48)/22*(1-np.exp(-22*t))))*np.exp(-t*15)
def puff(l=.5):t=tt(l);return bp(rg.normal(size=len(t)),250,1400)*np.sin(np.pi*t/l)**2
def tick(f=1900):t=tt(.06);return np.sin(6.283*f*t)*np.exp(-t*90)
b=60/88/2;stop=C['air']['m'][1]+.1;re=ST['wrong']
prog=[(38,[62,65,69,74]),(34,[62,65,70,74]),(41,[60,65,69,72]),(36,[60,64,67,76])]
# organ bed
t=0;i=0;L=b*8
while t<N/sr:
    r,c=prog[i%4]
    for a0,a1 in((0,stop),(re,N/sr+2)):
        s=max(t,a0);e=min(t+L+.15,a1)
        if e-s>.3:
            add(m,pipe(r,e-s),s,.055)
            for j,n in enumerate(c):add(m,pipe(n,e-s,.10+.08*j),s,.021)
    t+=L;i+=1
# glass pulse, offbeat pattern; rests in the opening of 'air'
pat=[0,None,2,3,None,1,2,None,3,None,1,2,None,0,3,1];k=0;t=0
while t<N/sr-1.2:
    q=pat[k%16];c=prog[(k//8)%4][1]
    if q is not None and not(C['air']['m'][0]<=t<re) and not(ST['slow']<=t<ST['years']):
        add(m,glass(c[q]+12),t,.050)
    if k%4==0 and not(ST['air']<=t<re) and not(ST['slow']<=t<ST['years']):add(m,thump(95,.2),t,.16)
    k+=1;t+=b
# effects
for i in range(2):add(fx,pipe(76,.5,.04),.35+i*2.42,.05)            # red pipe hops
for s in('church','pig','keys','crowd','ticket','wait'):add(fx,puff(.4),ST[s]-.15,.55)
add(fx,thump(200,.3),ST['pig']+.15,.35)
for i in range(6):add(fx,thump(170,.09),ST['pig']+.55+i*.24,.20)
def oink(f):t=tt(.16);p=np.cumsum(f*(1+.25*np.sin(6.283*3*t)))/sr;return bp(np.sign(np.sin(6.283*p))*(1+.8*np.sin(6.283*34*t)),500,1700)*np.sin(np.pi*t/.16)
add(fx,oink(170),ST['pig']+1.75,.10);add(fx,oink(200),ST['pig']+1.97,.10)
a=ST['slow']
for i in range(5):add(fx,tick(1500 if i%2 else 1900),a+.5+i*1.0,.30);add(fx,thump(260,.08),a+.5+i*1.0,.22)
m_=C['years']['m']
def swoop(a,b,l):t=tt(l);f=a+(b-a)*t/l+260*np.sin(np.pi*t/l);return np.sin(6.283*np.cumsum(f)/sr)*np.sin(np.pi*t/l)
add(fx,swoop(520,300,1.7),m_[1]-.1,.05);add(fx,thump(),m_[1]+1.6,.4);add(fx,glass(62),m_[1]+1.6,.10)
add(fx,swoop(300,480,1.0),m_[2]+1.9,.05);add(fx,thump(),m_[2]+2.9,.3)
add(fx,swoop(420,640,1.8),m_[3]+.35,.05);add(fx,thump(),m_[3]+2.15,.4);add(fx,glass(81),m_[3]+2.15,.10)
for j in range(5):t0=ST['keys']+(.22+.13*j)*35/12;add(fx,thump(120,.22),t0,.45);add(fx,pipe((62,65,69,74,77)[j],max(.4,ST['crowd']-t0)),t0,.028)
a=ST['crowd']+.3+.55*55/12
add(fx,swoop(700,330,2.3),ST['crowd']+.4,.035);add(fx,thump(),a,.5)
for n in(69,81):add(fx,pipe(n,3.2,.03),a,.05)
z=bp(rg.normal(size=int(sr*1.8)),500,2600);z=z*np.repeat(rg.uniform(.2,1,180),len(z)//180+1)[:len(z)]*np.hanning(len(z));add(fx,z,a+.05,.12)
# wind
l=re-ST['air']+.1;t=tt(l);z=bp(rg.normal(size=len(t)),180,900)*(.55+.45*np.sin(6.283*t/1.5))*np.clip(t/1.0,0,1)*np.clip((l-t)/.15,0,1);up=np.clip((t-(stop-ST['air']))/.6,0,1);add(fx,z*(.35+.65*up),ST['air'],.75)
add(fx,thump(90,.45),re+.5,.5);w=C['wrong']['m'][0]
for j in range(11):add(fx,glass(62+[0,3,5,7,10,12,15,17,19,22,24][j],.5),w-.15+(.26+j*.055)*35/12,.085);add(fx,thump(210,.08),w-.15+(.26+j*.055)*35/12,.14)
add(fx,glass(86,1.6),C['ticket']['m'][0]+1.0,.08)
for j in range(4):add(fx,thump(230,.07),ST['wait']+.5+j*.75,.20)
for j in range(8):add(fx,tick(2300 if j%2 else 1800),ST['end']+.1+j*.5,.16)
m=m[:N];fx=fx[:N];env=np.convolve(abs(vo),np.ones(9600)/9600,'same');m*=1-.38*np.minimum(1,env/.03);m[-int(sr*.3):]*=np.linspace(1,0,int(sr*.3))
o=vo/abs(vo).max()*.85+m*1.0+fx*.8;o=np.tanh(o*1.05)*.93
sf.write('mix.wav',np.stack([o,o],1),sr);print('rms vo,mus,fx',*[round(float(np.sqrt((q**2).mean())),4) for q in(vo,m,fx)])
