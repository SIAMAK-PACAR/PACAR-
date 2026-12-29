import numpy as np, soundfile as sf, json
from scipy.signal import resample_poly
sr=48000;vo,_=sf.read('vo.wav');vo=resample_poly(vo,2,1);d=json.load(open('cues.json'));st=dict((int(a),b) for a,b in json.load(open('st.json')))
N=len(vo);m=np.zeros(N+sr*2);fx=np.zeros(N+sr*2);rg=np.random.default_rng(3)
hz=lambda n:440*2**((n-69)/12)
def mar(n,l=.5,g=1):
    t=np.arange(int(sr*l))/sr;f=hz(n);return g*(np.sin(6.283*f*t)*np.exp(-t*9)+.35*np.sin(6.283*3.93*f*t)*np.exp(-t*26))*np.minimum(1,t*400)
def bass(n,l=.42):
    t=np.arange(int(sr*l))/sr;return (np.sin(6.283*hz(n)*t)+.25*np.sin(12.566*hz(n)*t))*np.exp(-t*5)*np.minimum(1,t*200)
def add(b,s,t,g=1):
    i=int(t*sr)
    if 0<=i<len(b)-len(s):b[i:i+len(s)]+=s*g
q=60/104/2;ch=[(57,[69,72,76,79]),(53,[65,69,72,76]),(50,[62,65,69,74]),(52,[64,68,71,74])]
pt=[0,2,1,3,None,2,1,None];k=0;t=0
while t<N/sr:
    bar=k//8;r,c=ch[bar%4];s=k%8;quiet=st[3]<=t<st[4]
    if pt[s] is not None and not(quiet and s%2):add(m,mar(c[pt[s]]+(12 if bar%8==7 and s>4 else 0)),t+(.03 if s%2 else 0),.16)
    if s in(0,3,6) and not quiet:add(m,bass(r-12),t,.26)
    if s in(2,6) and not quiet:
        z=rg.normal(size=int(sr*.05))*np.exp(-np.arange(int(sr*.05))/sr*90);add(m,z,t,.028)
    k+=1;t+=q
def slide(a,b,l=.22):
    t=np.arange(int(sr*l))/sr;f=a+(b-a)*t/l;return np.sin(6.283*np.cumsum(f)/sr)*np.hanning(len(t))
def whoosh(l=.35):
    z=rg.normal(size=int(sr*l));z=np.convolve(z,np.ones(24)/24,'same');return z*np.hanning(len(z))
def clink(n=88):
    t=np.arange(int(sr*.35))/sr;return sum(np.sin(6.283*hz(n)*r*t)*np.exp(-t*w) for r,w in((1,14),(2.76,22),(5.4,34)))/2
for a in (2.931,4.45,9.773,15.958,19.339,26.986,30.45,36.05,38.185,41.7,46.432,50.35,53.282,56.3,62.425):add(fx,whoosh(),a-.12,.5)
for i in range(13):add(fx,clink(84+int(rg.integers(0,9))),.05+i*.21,.045)
add(fx,slide(900,260),1.95,.16)
z=rg.normal(size=int(sr*4.8));z=np.convolve(z,np.ones(160)/160,'same')*np.hanning(len(z));add(fx,z,4.7,.55)
add(fx,slide(300,1100,1.6),7.0,.07)
for i in range(6):add(fx,mar(52,.25),12.8+i*.19,.12)
for i in range(6):add(fx,clink(86+i*2),18.1+i*.09,.06)
add(fx,slide(180,900,1.05),24.29,.12);add(fx,clink(91),25.35,.1)
add(fx,mar(81,.5),39.9,.25);add(fx,clink(93),39.95,.07)
for i in range(40):add(fx,clink(80+i//4),44.7+i*.022,.03)
add(fx,mar(45,.6),49.05,.4)
add(fx,slide(420,190,.4),60.55,.14);add(fx,mar(43,.5),60.6,.35)
for i in range(9):add(fx,clink(84+int(rg.integers(0,9))),63.6+i*.17,.04)
add(fx,slide(900,260),65.45,.16)
for n in(69,76,81):add(fx,mar(n,.9),65.2,.16)
m=m[:N];fx=fx[:N];env=np.convolve(abs(vo),np.ones(9600)/9600,'same');m*=1-.45*np.minimum(1,env/.03)
m[-int(sr*.5):]*=np.linspace(1,0,int(sr*.5))
o=vo/abs(vo).max()*.85+m*.8+fx*.8;o=np.tanh(o*1.05)*.93;sf.write('mix.wav',np.stack([o,o],1),sr)
