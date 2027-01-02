"""Sound of the long film. Re-uses the finished per-line music and effects of the episodes (made from their own timing), plays new music for the new
scenes with the same instruments, then mixes under the new voice."""
import json,os,re,subprocess,sys,numpy as np,soundfile as sf,shutil
SR=48000;HERE=os.getcwd();F=json.load(open('build/film.json'));T=json.load(open('build/timing.json'));L=T['lines'];TOT=T['total'];N=round(TOT*SR)
S0=[l['start']-.28 if i else 0 for i,l in enumerate(L)]
def stems(e):
    o=f'{HERE}/build/st{e}.npz'
    if os.path.exists(o): return o
    d=f'{HERE}/build/tmp{e}/build';os.makedirs(d,exist_ok=True);shutil.copy(f'../ep{e}/build/timing.json',d)
    t=json.load(open(d+'/timing.json'));n=int((t['total'])*22050);v=np.zeros(n);rng=np.random.default_rng(1)
    for l in t['lines']: a,b=int(l['start']*22050),int(l['end']*22050);v[a:b]=rng.standard_normal(b-a)*.15
    sf.write(d+'/voice.wav',v,22050,subtype='PCM_16')
    s=open(f'../ep{e}/audio.py').read();i=s.index('mus=music*dm[:,None]')
    s=s[:i]+f"\nnp.savez({o!r},m=music.astype('float32'),x=(sfx*.30).astype('float32'),S=np.array(S))\n"
    open(f'{HERE}/build/tmp{e}/a.py','w').write(s);subprocess.check_call([sys.executable,'a.py'],cwd=f'{HERE}/build/tmp{e}');return o
M=np.zeros((N+SR*12,2),'float32');X_=np.zeros((N+SR*12,2),'float32')
def put(B,a,t,g=1.):
    i=int(t*SR)
    if i<0: a=a[-i:];i=0
    n=min(len(a),len(B)-i);B[i:i+n]+=a[:n]*g
def slc(a,t0,d,tail=.6):
    i=max(0,int(t0*SR));n=int((d+tail)*SR);y=a[i:i+n].copy();k=int(tail*SR);f=np.ones(len(y));m=min(k,len(y));f[-m:]=np.linspace(1,0,m);q=int(.02*SR);f[:q]*=np.linspace(0,1,q);return y*f[:,None]
def dur(i): return (S0[i+1] if i<len(L)-1 else TOT)-S0[i]
Z={}
for i,f in enumerate(F):
    e,k=f['sc'].split(':')
    if e=='new': continue
    if e not in Z: Z[e]=np.load(stems(e))
    z=Z[e];k=int(k);S=z['S'];a=S[k]-.28 if k else 0;b=(S[k+1]-.28) if k+1<len(S) else a+12
    nxt=i+1<len(F) and F[i+1]['pre']>1;d=min(b-a,(L[i]['end']-S0[i]+.5) if nxt else dur(i)+.05,f.get('mx',99))
    put(M,slc(z['m'],a,d),S0[i]);put(X_,slc(z['x'],a,d,.4),S0[i])
# ---- instruments of episode 8 for the new scenes
src=open('../ep08/audio.py').read();H=src[:src.index('# --- 0 the demon')];sf_a=src.index('# --- SFX');sf_b=src.index("for i in(1,4,7): X.add");SX=src[sf_a:sf_b]
os.makedirs('build/tmpn/build',exist_ok=True);json.dump(dict(total=22.,lines=[dict(i=0,start=.28,end=20.)]),open('build/tmpn/build/timing.json','w'))
G={};os.chdir('build/tmpn');open('h.py','w').write(H);exec(compile(H,os.path.abspath('h.py'),'exec'),G);SX=SX.replace("for i,s in enumerate(S): X.add","for i,s in enumerate([]): X.add");open('sx.py','w').write(SX);exec(compile(SX,os.path.abspath('sx.py'),'exec'),G);os.chdir(HERE)
globals().update({k:v for k,v in G.items() if k not in('SR','F','T','L','TOT','N','S0','M','Z','HERE','S','E','b','R')});R=G['R']
NM={}
def scene(n):
    def w(fn): NM[n]=fn;return fn
    return w
@scene('wrestle')
def _(B,z):
    dark(B,0,2.,.5);heartb(B,.05,1.95,.6,.7)
    for i in range(11): tar(B,.1+i*.16,(0,1,0,3,1,0,4,3,1,5,4)[i],.46,.6)
    swish(0,1.75,.5,.6);hit(0,2.22,1.3);rumble(2.22,1.3,.9);daf(B,2.22,'B',1.5);chord(B,2.22,(-7,0,1,4,8),.58);dark(B,2.6,z-2.4,.42);strs(B,[(2.9,8,1.3),(4.3,7,1.1),(5.5,5,1.7)],.3,1400);daf(B,5.3,'B',.9);seq(B,5.5,.24,(7,8,11,8,7,5,4),.36,3,0,'s')
    for o in(4.25,5.6,5.85,6.1): pop(o,640,.2,0)
@scene('back')
def _(B,z):
    B.add(drone(z+.3,146.83,cut=620,att=.3),0,.28);Q_=(14,12,11,9,8,7,5,4)
    for i in range(int(3.9/.15)): san(B,.05+i*.15,Q_[i%8]-(i//8)*2,.34,2.2)
    for j in range(13): pop(.15+j*.3,1500 if j%2 else 1150,.1,(-1)**j*.3)
    for o in(0,1.75,2.95): swish(0,o,.45,.35);glint(0,o+.1,12,.12);daf(B,o+.02,'D',.6)
    daf(B,4.05,'B',1.);chord(B,4.05,(0,4,7,11),.5);seq(B,4.3,.2,(7,9,8,7,5,None,4,5),.42,1.6,0,'t');cry(4.5,.7,390,.18);cry(5.5,.6,370,.16)
def ridefn(B,z,cuts,q=.143):
    B.add(drone(z+.3,cut=560,att=.2),0,.3);P_=(7,9,11,12,11,9,14,12,11)
    for i in range(int(z/q)): tar(B,i*q,P_[i%9]-(0 if i*q<cuts[-1] else 7),.46,.7);daf(B,i*q,'DtTDtTDTT'[i%9],.5)
    for c in cuts: swish(0,c-.05,.5,.5);daf(B,c,'B',.9)
    gallop(0,.05,int(z/.43),.43,.4)
@scene('ride')
def _(B,z):
    ridefn(B,z,(3.9,5.1,6.5));neigh(.5,.16);strs(B,[(.2,7,1.4),(1.8,9,1.6)],.26);wind(3.9,1.4,.3)
    X=G['X'];X.add(nrm(bp(noise(1.7),900,7000))*env(1.7,((0,0),(.3,1),(1.4,.9),(1.7,0))),5.05,.3);thunder(5.3,.7);wind(6.4,1.8,.35);purr(6.9,1.2,.25,48)
@scene('map')
def _(B,z):
    B.add(drone(z+.2,cut=560),0,.28)
    for i in range(7): daf(B,.65+i*.3,'D',.4+.04*i);tar(B,.65+i*.3,(0,1,3,4,5,7,8)[i],.5,1.4);san(B,.65+i*.3,(7,8,10,11,12,14,15)[i],.36,3);pop(.65+i*.3,480+i*70,.2,-.5+i*.15)
    gallop(0,.4,7,.42,.16);riz(B,3.1,.8,4,.34,'tar',14,(.5,1.2));hit(0,3.97,.9);daf(B,3.97,'B',1.4);chord(B,3.97,(-7,0,4,7,11,14),.6);glint(0,4.1,20,.12)
@scene('wait')
def _(B,z):
    dark(B,0,3.8,.5);bigroar(.2,1.6,.35,56);heartb(B,.1,3.6,.9,.5);strs(B,[(.4,1,1.4),(1.9,3,1.4)],.28,1100);gallop(0,.2,4,.8,.16)
    B.add(drone(z-3.5,cut=420,fifth=.3),3.65,.28);seq(B,3.9,.33,(7,None,8,7,5,None,4,None,5,4),.38,3,0,'s')
    for o in(4.2,5.6,7.0): pop(o,1500,.16,.5);pop(o+.28,1350,.05,-.5)
    clink(4.6,.2,-.3);clink(6.3,.16,-.3)
@scene('king')
def _(B,z):
    hit(0,.55,.9);daf(B,.55,'B',1.2);chord(B,.55,(0,4,7,11),.5);glint(0,.9,12,.1);swish(0,1.75,.4,.3);dark(B,1.85,z-1.6,.5);daf(B,1.9,'B',1.1)
    for i in range(int((z-2)/.27)):
        if i%4!=3: tar(B,2.1+i*.27,(0,1,3,1,0,-2,0,1)[i%8],.44,.9);daf(B,2.1+i*.27,'O' if i%2 else 'D',.36)
    strs(B,[(2.4,8,1.2),(3.8,7,1.5)],.26,1200);march(0,2.2,3.2,.16,.54)
@scene('tree')
def _(B,z):
    q=.143
    for i in range(int(2.3/q)): tar(B,i*q,(7,9,11,9,12,11,9,8,7)[i%9],.44,.7);daf(B,i*q,'DtTDtTDTT'[i%9],.45)
    gallop(0,.05,5,.43,.4);riz(B,2.7,.9,0,.4,'tar',15,(.4,1.4));creak(2.8,.4);creak(3.2,.45);rumble(2.8,1.2,.7)
    hit(0,3.65,1.);thunder(3.62,.4);daf(B,3.65,'B',1.4);chord(B,3.65,(-7,0,4,7,11,14),.58);seq(B,3.95,.15,(11,12,14,16,14,12,11,9),.42,2,0,'st')
    swish(0,5.65,.8,.6);hit(0,6.45,1.2);rumble(6.45,1.1,.8);neigh(6.5,.2,.4);neigh(6.7,.16,.5,.9,540);daf(B,6.45,'B',1.4);chord(B,6.45,(0,1,4,8),.52)
    for i in range(int((z-6.8)/q)): daf(B,6.8+i*q,'DtT'[i%3],.5);tar(B,6.8+i*q,(0,3,4)[i%3],.44,.6)
@scene('hand')
def _(B,z):
    B.add(drone(3.8,cut=520),0,.3)
    for i in range(7): tar(B,.1+i*.3,(4,5,4,7,5,4,3)[i],.44,1.);daf(B,.1+i*.3,'O',.35)
    clank(.5,.14);creak(2.,.35);creak(2.5,.35);riz(B,2.,1.5,1,.36,'tar',14,(.5,1.2));hit(0,3.75,.9);creak(3.8,.5);creak(4.2,.5);creak(4.7,.4);daf(B,3.75,'B',1.3);chord(B,3.75,(-7,0,4,7,11),.56)
    for i in range(11): tar(B,4.+i*.14,(7,11,9,12,11,14,12,16,14,11,12)[i],.46,.6);daf(B,4.+i*.14,'DtT'[i%3],.5)
    swish(0,5.45);dark(B,5.5,z-5.3,.4);steps(0,[5.6+j*.2 for j in range(6)],.3,-.3);seq(B,5.7,.3,(4,3,1,0,None,1,0,None,-2,0),.42,1.4,0,'t');pop(7.25,420,.24,-.2);strs(B,[(7.3,7,1.9)],.24)
@scene('war')
def _(B,z):
    q=.135
    for i in range(int(2.5/q)): tar(B,i*q,(0,0,1,3,1,0,4,3,1,5,4,3)[i%12],.48,.6);daf(B,i*q,'DtTBtTDTT'[i%9],.55)
    cheer(.05,1.3,.35);march(0,0,1.3,.3,.14)
    for j in range(8): clank(1.35+j*.15,.28,(-1)**j*.4)
    dark(B,2.5,2.,.42);gallop(0,2.5,5,.4,.6);riz(B,3.2,1.25,4,.44,'tar',15,(.3,1.5));daf(B,2.55,'B',1.)
    hit(0,4.5,1.3);clank(4.5,.5);daf(B,4.5,'B',1.5);chord(B,4.5,(-7,0,4,7,11,14),.6);neigh(4.6,.2,.4);seq(B,4.8,.14,(14,12,11,9,8,7),.4,1.5,0,'st')
    dark(B,6.05,z-5.8,.55);B.add(drone(1.9,196.,cut=1500,att=.9,rel=.2),6.1,.2);glint(0,6.15,40,.14);wind(6.1,2.2,.5);rumble(6.9,2.,1.)
    for j in range(7): rock(7.0+j*.16,.45,(-1)**j*.4)
    hit(0,7.95,1.3);daf(B,7.95,'B',1.5);chord(B,7.95,(-7,0,1,4,8),.6);strs(B,[(8.3,8,1.5)],.28,1200)
@scene('lift')
def _(B,z):
    B.add(drone(2.9,cut=500),0,.28)
    for i in range(9): tar(B,.1+i*.3,(0,3,1,0,0,3,1,-2,0)[i],.44,.9);daf(B,.1+i*.3,'O',.35)
    for o in(.3,1.1,1.9): creak(o,.3);steps(0,[o+.1,o+.3],.3)
    pop(1.85,620,.2,0);riz(B,2.95,1.2,0,.44,'tar',15,(.3,1.6));rumble(3.,1.2,1.)
    for j in range(8): rock(3.1+j*.13,.3,(-1)**j*.5)
    daf(B,4.2,'B',1.6);chord(B,4.2,(-7,0,4,7,11,14),.62);cheer(4.25,1.4,.42);glint(0,4.25,26,.14);seq(B,4.45,.14,(14,16,18,16,14,18,16,14),.42,2.5,0,'st')
    steps(0,[5.75+j*.17 for j in range(5)],.6,-.3);hit(0,6.8,1.3);rumble(6.8,1.,.9);daf(B,6.8,'B',1.4);chord(B,6.8,(0,4,7,11),.52)
@scene('crack')
def _(B,z):
    dark(B,0,4.2,.46);heartb(B,.1,4.1,.8,.6);swish(0,2.,.5,.4);riz(B,2.,2.1,1,.36,'tar',13,(.4,1.3));clank(2.6,.2);pop(.95,380,.22,-.2);pop(2.0,420,.22,-.2)
    for j in range(7): rock(4.15+j*.12,.4,(-1)**j*.4)
    hit(0,5.,1.4);thunder(5.,.8);rumble(5.,1.3,1.);daf(B,5.,'B',1.6);chord(B,5.,(-7,0,4,7,11,14),.62)
    for i in range(int((z-5.3)/.143)): tar(B,5.3+i*.143,(7,9,11,12,11,9,14,12,11)[i%9],.46,.7);daf(B,5.3+i*.143,'DtT'[i%3],.5)
@scene('olad')
def _(B,z):
    W_=(14,16,18,16,14,12,11,12,14);B.add(drone(z+.3,146.83,cut=800,att=.2),0,.26);daf(B,.05,'B',1.1)
    for i in range(int(z/.165)): tar(B,i*.165,W_[i%9]-7,.42,.9);san(B,i*.165,W_[i%9],.3,2.5);daf(B,i*.165,'DtTtDtTt'[i%8],.44)
    cheer(.2,1.5,.3);clank(.8,.2,0);glint(0,.85,18,.12)
@scene('who')
def _(B,z):
    dark(B,0,3.2,.36,420);seq(B,.1,.36,(7,None,8,11,None,8,7,None),.38,3.2,0,'s');strs(B,[(.5,8,1.4),(2.,7,1.1)],.26,1200);hit(0,3.15,.7);daf(B,3.15,'B',1.2);chord(B,3.15,(0,4,7,11,14),.56);glint(0,3.2,24,.13)
    B.add(drone(z-2.9,146.83,cut=820,att=.1),3.15,.28);seq(B,3.5,.2,(14,16,14,12,11,12,14,16,18,16,14,12),.4,3,0,'st');strs(B,[(4.5,11,1.7)],.3)
@scene('late')
def _(B,z):
    dark(B,0,3.1,.5)
    for i in range(9): daf(B,.1+i*.3,'D' if i%2==0 else 'O',.45);tar(B,.1+i*.3,(0,1,0,3,1,4,3,1,0)[i],.44,.8)
    clank(1.35,.5);shing(1.35,.3);clank(2.2,.3);B.add(drone(z-2.8,cut=420,fifth=.5,att=.6,rel=1.),3.05,.3)
    for t,d,l in((3.1,8,1.1),(4.1,7,1.),(5.,5,1.3)): B.add(bow(hz(d),l+.3,1500,.3,5,.015),t,.42)
    for o,d in((3.2,4),(4.2,3),(5.1,1)): san(B,o,d+7,.4,4)
    for o in(3.9,4.9): pop(o,1400,.12,.2)
@scene('poet')
def _(B,z):
    B.add(drone(4.6,cut=560,att=.5),0,.28);seq(B,.1,.3,(7,8,9,None,11,9,8,7,None,5,7,None,8,7,5,4),.42,3.4,0,'s');crackle(0,10.4,.12)
    for j in range(9): X=G['X'];X.add(nrm(bp(noise(.16),2500,7500))*env(.16,((0,0),(.05,1),(.16,0))),.35+j*.42,.14,-.2)
    daf(B,4.4,'B',1.);chord(B,4.4,(0,4,7,11,14),.54);glint(0,4.4,30,.13);q=.15
    for i in range(int((z-4.7)/q)): tar(B,4.7+i*q,(7,9,11,12,14,12,11,9)[i%8],.42,.8);daf(B,4.7+i*q,'DtTtDtTt'[i%8],.42)
    for i in range(7): pop(5.4+i*.24,480+i*70,.2,-.5+i*.15)
    gallop(0,4.6,9,.55,.16);daf(B,8.,'B',1.2);chord(B,8.,(-7,0,4,7,11,14),.58)
@scene('end')
def _(B,z):
    B.add(drone(z,146.83,cut=720,att=.3,rel=2.5),0,.3);q=.165;U=(7,9,11,12,11,9,8,9,11,9,8,7,5,7,8,7)
    for i in range(7): pop(.2+i*.13,480+i*70,.18,-.5+i*.15)
    for i in range(int((z-2.6)/q)):
        g=1 if i*q>4.2 else .8;tar(B,i*q,U[i//2%16] if i%2==0 else U[i//2%16]-7,.44*g,1.);daf(B,i*q,'DtTtDtTt'[i%8],.46*g)
        if i%4==0: san(B,i*q,U[i//2%16]+7,.34,3)
    daf(B,4.3,'B',1.3);chord(B,4.3,(0,4,7,11,14),.56);hit(0,4.35,.6);glint(0,4.4,18,.12);e=z-2.4;daf(B,e,'B',1.2);chord(B,e,(-7,0,4,7,11,14),.6)
DREAMS={'wait','late','back','poet'}
def render(fn,z,tg,name):
    G['X'].x[:]=0;globals()['X']=G['X'];B=Bus();fn(B,z);m=rev(B.x,DREAM if name in DREAMS else HALL,.38);x=rev(G['X'].x,ROOM,.22)*.30
    k=slice(0,int(z*SR));l=10*np.log10((bp(m[k].mean(1),60,9000)**2).mean()+1e-12);return m*10**((tg-l)/20),x
LV=[10*np.log10((M[int(S0[i]*SR):int((S0[i]+4)*SR)].mean(1)**2).mean()+1e-12) for i,f in enumerate(F) if not f['sc'].startswith('new')];ref=float(np.median(LV));print('ref music',ref)
for i,f in enumerate(F):
    e,k=f['sc'].split(':')
    if e!='new': continue
    nxt=i+1<len(F) and F[i+1]['pre']>1;z=(L[i]['end']-S0[i]+.5) if nxt else dur(i);m,x=render(NM[k],z,ref,k);last=i==len(F)-1
    put(M,slc(m,0,z,.6 if not last else .05),S0[i]);put(X_,slc(x,0,z,.4),S0[i])
# chapter cards
for i,f in enumerate(F):
    if f['pre']>1:
        t=L[i]['start']-f['pre']-.15;D=f['pre']+.1;big=i==2
        def cd(B,z):
            swish(0,0,.5,.6);a=.38;daf(B,a,'B',1.5);chord(B,a,(-7,0,4,7,11,14) if big else (-7,0,4,7,11),.6);B.add(drone(z,cut=640,att=.1),a,.34);seq(B,a+.3,.14,(7,8,11,12,14,16,14,12,11,12,14) if big else (7,8,11,12,14,12,14),.46,1.,0,'st')
            for j in range(3): daf(B,a+.75+j*.15,'D',.5)
            glint(0,a+.05,22,.13);swish(0,z-.45,.5,.5)
        m,x=render(cd,D,ref+2.5,'card');put(M,slc(m,0,D,.5),t);put(X_,slc(x,0,D,.3),t)
M=M[:N];X_=X_[:N]
# ---- voice chain of the episodes
vc=src[src.index('# --- voice'):src.index('# duck control')].replace("from",'from');V_={k:G[k] for k in G};V_.update(N=N,T=T,TOT=TOT,SR=SR);V_['N']=N;open('build/vc.py','w').write(vc);exec(compile(vc,os.path.abspath('build/vc.py'),'exec'),V_);v=V_['v'];follow=V_['follow'];co=V_['co']
from scipy.ndimage import maximum_filter1d as mf,uniform_filter1d as uf
act=(follow(np.abs(v),co(.005),co(.06))>10**(-38/20)).astype('float32');act=np.clip(np.roll(mf(act,int(.30*SR)),-int(.04*SR)),0,1);duck=uf(act,int(.14*SR));dm=10**(-11*duck/20);ds=10**(-3*duck/20)
pk=follow(np.abs(M).max(1).astype(float),co(.001),co(.12));th=np.percentile(pk,93);M/=((np.maximum(pk,th)/th)[:,None]**.5).astype('float32')
mix=np.stack([v,v],1)/2**.5+M*dm[:,None]+X_*ds[:,None]
fade=np.interp(np.arange(N)/SR,[0,.03,TOT-1.,TOT-.02],[0,1,1,0]);mix=(mix*fade[:,None]).astype('float32')
sp=act>.5;db=lambda a:10*np.log10((a**2).mean()+1e-12);print('voice/music in speech %.1f dB'%(db(v[sp]/2**.5)-db((M*dm[:,None])[sp].mean(1))),'voice/sfx %.1f'%(db(v[sp]/2**.5)-db((X_*ds[:,None])[sp].mean(1))),'gaps music rel voice %.1f'%(db(M[~sp].mean(1))-db(v[sp]/2**.5)))
sf.write('build/raw.wav',mix,SR,subtype='FLOAT')
a='loudnorm=I=-14:TP=-1.5:LRA=11';r=subprocess.run(['ffmpeg','-hide_banner','-i','build/raw.wav','-af',a+':print_format=json','-f','null','-'],capture_output=True,text=True).stderr;j=json.loads(r[r.rindex('{'):r.rindex('}')+1]);print({k:j[k] for k in('input_i','input_tp','input_lra')})
subprocess.check_call(['ffmpeg','-y','-loglevel','error','-i','build/raw.wav','-af',a+f":measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}",'-ar','48000','build/mix.wav'])
