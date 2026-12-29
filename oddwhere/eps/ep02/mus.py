"""ep02 sound: a walking tune in F (tuba, plucks, glass bells, sleigh bells), 114 bpm = the robots' step"""
import numpy as np, soundfile as sf, json
from scipy.signal import resample_poly
sr=48000;vo,_=sf.read('vo.wav');vo=resample_poly(vo,2,1);d=json.load(open('cues.json'));C={c['s']:c for c in d['cues']};O=[c['s'] for c in d['cues']];ST={s:(0 if i==0 else C[s]['a']-.13) for i,s in enumerate(O)}
N=len(vo);m=np.zeros(N+sr*3);fx=np.zeros(N+sr*3);rg=np.random.default_rng(8);hz=lambda n:440*2**((n-69)/12);tt=lambda l:np.arange(int(sr*l))/sr
def add(b,s,t,g=1):
    i=int(t*sr)
    if 0<=i<len(b)-len(s):b[i:i+len(s)]+=s*g
def tuba(n,l=.34):
    t=tt(l);f=hz(n);return sum(np.sin(6.283*f*k*t+.3*k)*a for k,a in((1,1),(2,.5),(3,.28),(4,.12)))*np.minimum(1,t*70)*np.exp(-t*3.2)*np.minimum(1,(l-t)*30)
def pluck(n,l=.5):
    p=int(sr/hz(n));b=rg.uniform(-1,1,p);b=(b+np.roll(b,1))/2;o=np.zeros(int(sr*l));
    for i in range(0,len(o),p):
        e=min(p,len(o)-i);o[i:i+e]=b[:e];b=.984*(b+np.roll(b,1))/2
    return o*np.minimum(1,(l-tt(l))*20)
def bell(n,l=1.2):t=tt(l);return sum(np.sin(6.283*hz(n)*r*t)*np.exp(-t*w)*a for r,w,a in((1,4,1),(2.01,7,.4),(3.98,12,.25)))*np.minimum(1,t*500)
def sleigh():
    t=tt(.13);z=rg.normal(size=len(t));z=z-np.convolve(z,np.ones(6)/6,'same');return z*np.exp(-t*34)+.4*np.sin(6.283*6900*t)*np.exp(-t*40)
def thump(f0=120,l=.22):t=tt(l);return np.sin(6.283*(42*t+(f0-42)/22*(1-np.exp(-22*t))))*np.exp(-t*16)
def crunch(l=.12):t=tt(l);z=np.convolve(rg.normal(size=len(t)),np.ones(9)/9,'same');return z*np.exp(-t*30)*(1+.8*np.sign(np.sin(6.283*70*t)))
def whoosh(l=.32):z=np.convolve(rg.normal(size=int(sr*l)),np.ones(30)/30,'same');return z*np.hanning(len(z))
def slide(a,b,l):t=tt(l);f=a*(b/a)**(t/l);return np.sin(6.283*np.cumsum(f)/sr)*np.hanning(len(t))
b=.525;ch=[(41,[65,69,72]),(38,[62,65,69]),(46,[62,65,70]),(36,[64,67,72])]
mel=[77,None,81,84,None,82,81,None, 74,None,77,81,None,79,77,None, 74,77,82,None,81,None,77,None, 79,None,76,79,82,None,79,None]
q0,q1=ST['dig'],ST['out'];h0=ST['home'];k=0;t=0
while t<N/sr+1:
    r,c=ch[(k//8)%4];calm=q0<=t<q1;hm=h0<=t<h0+4.6;e=k%2
    if not calm and not hm:
        if k%4==0:add(m,tuba(r),t,.20)
        if k%4==2 or(k%8==7):add(m,tuba(r+7 if k%8<4 else r-5),t,.15)
        if e:
            for n in c:add(m,pluck(n),t,.085)
        add(m,sleigh(),t,.030 if e else .016)
    elif calm and e==0:add(m,pluck(c[(k//2)%3]-12,.6),t,.20)
    n=mel[k%32]
    if n and not calm and (t>ST['gate'] or t<2.4):add(m,bell(n-(12 if hm else 0)),t,.055 if not hm else .09)
    k+=1;t+=b/2
for s in O[1:]:add(fx,whoosh(),ST[s]-.16,.5)
for i in range(5):add(fx,thump(),.02+i*.525,.42);add(fx,crunch(),.03+i*.525,.20)
a=ST['army'];mm=C['army']['m'][0]
for i in range(34):add(fx,pluck(70+i//3,.12),mm-.1+1.3*(1-(1-i/34)**.45),.10)
L=ST['legs']
for i in range(7):
    z=L+i*22/24
    if z<ST['turn']-.1:add(fx,thump(100),z+.02,.42);add(fx,crunch(),z+.03,.2);add(fx,slide(260,520,.4),z+.2,.035)
a=ST['turn']
for i in range(18):
    if i*.27<ST['snail']-a-.1:add(fx,crunch(.08),a+i*.27,.10)
add(fx,slide(200,420,1.8),ST['snail']+.8,.05);w=C['snail']['m'][1]
for i,n in enumerate((77,81,84,89)):add(fx,bell(n,.6),w+.12+i*.09,.10)
g=C['dig']['m'][1]+.05
for i in range(3):add(fx,thump(150-20*i,.3),g+i*.42,.55);add(fx,crunch(.2),g+i*.42,.35)
for s in('out','back'):
    for i in range(16):
        if i*.29<ST[O[O.index(s)+1]]-ST[s]-.7:add(fx,crunch(.07),ST[s]+.3+i*.29,.09)
add(fx,slide(420,150,1.0),h0+.25,.09);add(fx,thump(90,.4),h0+1.25,.55)
for i,n in enumerate((65,69,72,77)):add(fx,bell(n),h0+1.45+i*.17,.11)
a=ST['street'];add(fx,slide(180,560,.4),a+.85,.13);add(fx,thump(),a+1.3,.3)
for i in range(5):add(fx,crunch(.07),a+1.55+i*.35,.16)
# a small pipe chord for tomorrow's story (own sound)
a=ST['end'];t_=tt(3.0)
for n in(53,60,65,69):add(fx,sum(np.sin(6.283*hz(n)*r*t_)*v for r,v in((1,1),(2,.4),(3,.2),(4,.1)))*np.minimum(1,t_*4)*np.minimum(1,(3-t_)*3),a+.9,.028)
m=m[:N];fx=fx[:N];env=np.convolve(abs(vo),np.ones(9600)/9600,'same');m*=1-.42*np.minimum(1,env/.03);m[-int(sr*.35):]*=np.linspace(1,0,int(sr*.35))
o=vo/abs(vo).max()*.85+m*.95+fx*.75;o=np.tanh(o*1.05)*.93;sf.write('mix.wav',np.stack([o,o],1),sr);print(np.sqrt((vo**2).mean()),np.sqrt((m**2).mean()),np.sqrt((fx**2).mean()))
