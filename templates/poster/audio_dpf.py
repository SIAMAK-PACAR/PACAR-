"""Sound for the poster DPF Short: original music + synced effects + synthetic inline-4 diesel (no recordings)."""
import sys, os, math, numpy as np, wave
R=os.environ.get('REPO') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))
sys.path[:0]=[R+'/templates/music',R+'/ENGINE_DNA/09_Scripts']
import pacar_music as M, synth_engine as E
from scipy.signal import butter, sosfilt
SR=48000; DUR=27.0; n=int(DUR*SR); t=np.arange(n)/SR; rng=np.random.default_rng(5)
ip=lambda xs,ys: np.interp(t,xs,ys)
bp=lambda x,a,b: sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def ss(a,b,x): u=np.clip((x-a)/(b-a),0,1); return u*u*(3-2*u)
mix=np.zeros((n,2))
def add(y,t0,g,pan=0):
    i=int(t0*SR); y=y[:n-i]; mix[i:i+len(y),0]+=y*g*(1-max(0,pan)); mix[i:i+len(y),1]+=y*g*(1+min(0,pan))
# music, quieter at the end so the engine is heard
try: mus=M.make_track(DUR,bpm=104,key='D',seed=53,hits=(.95,12.5,18.95),sr=SR)
except TypeError: mus=M.make_track(DUR,112,'E')
mus=np.asarray(mus,float); mus=mus if mus.ndim==2 else np.stack([mus,mus],1); mus=mus[:n]/np.abs(mus).max()
g=ip([0,12.3,12.7,17.5,18,19.3,20.0,25.1,25.6,27],[.42,.42,.22,.22,.42,.36,.13,.13,.42,.42]); mix[:len(mus)]+=mus*g[:len(mus),None]
# slice: metallic swish; whooshes on wipes
def whoosh(d,lo,hi):
    m=int(d*SR); x=rng.standard_normal(m); u=np.arange(m)/m; return bp(x,lo,hi)*np.sin(np.pi*u)**2
def ring(d,fs,k):
    m=int(d*SR); u=np.arange(m)/SR; return sum(np.sin(2*np.pi*f*u+i)/(i+1) for i,f in enumerate(fs))*np.exp(-u*k)
def thud(d=.35,f0=70):
    m=int(d*SR); u=np.arange(m)/SR; return np.sin(2*np.pi*(f0*u+18*(1-np.exp(-u*12))))*np.exp(-u*11)
def clunk():
    m=int(.3*SR); u=np.arange(m)/SR; return bp(rng.standard_normal(m),350,2400)*np.exp(-u*38)*1.6+ring(.3,(410,730,1220),26)*.5+thud(.3,95)*.8
add(whoosh(.55,3000,9000),.35,.9); add(thud(.4,60),.98,.8); add(ring(.6,(260,520,880),12),1.0,.25)
for T in(12.2,17.5,18.9,25.0): add(whoosh(.75,250,2200),T,.8)
add(ring(.6,(150,330,610),12),18.65,.45); add(ring(.25,(900,1350),20),19.85,.25)
import dpf_tl as TL
tt_=t[::480]
fl=np.interp(t,tt_,[TL.flowspeed(x) for x in tt_])/1.7; gl=np.interp(t,tt_,[TL.soot(x)[1] for x in tt_]); th=np.interp(t,tt_,[TL.soot(x)[0] for x in tt_])/.095
# exhaust gas hiss, follows the gas speed; muffled when clogged
gon=ss(2.0,2.8,t)*(1-ss(17.0,17.6,t)); hiss=bp(rng.standard_normal(n),400,3800); dull=bp(rng.standard_normal(n),120,700)
add(hiss*gon*fl*(1-.6*th),0,.20); add(dull*gon*(.3+th),0,.25)
pulse=.6+.4*np.sin(2*np.pi*np.cumsum(9*fl)/SR); add(bp(rng.standard_normal(n),200,1200)*gon*pulse,0,.08)
# soot sticking: tiny ticks
for k in range(60):
    T0=5.9+k*.045+rng.uniform(0,.04)
    if T0<8.6: add(ring(.05,(2600+rng.uniform(-400,400),),70),T0,.10)
# burning: roar + crackle
roar=bp(rng.standard_normal(n),80,900)*gl; add(roar,0,.55)
cr=np.zeros(n); idx=rng.integers(0,n,900); cr[idx]=rng.uniform(-1,1,900); cr=bp(cr,1500,7000)*gl; add(cr,0,2.6)
for T in(9.1,17.55): add(whoosh(.9,200,3000),T,.7)
# dashboard warning chime
for k,T in enumerate((15.35,15.75,16.15)): add(ring(.35,(880 if k%2==0 else 660,1760),9),T,.30)
# car (starts at 19.0): our own diesel estate, inline-4 diesel (firing 1-3-4-2), synthetic: crank, idle, two revs, launch, away
C=19.0; m=int(7.0*SR); lt=np.arange(m)/SR
def prof(kind,eng,dur):
    r=np.interp(lt,[0,1.15,1.16,1.45,1.6,1.9,2.08,2.32,2.75,2.95,3.3,3.6,4.35,4.45,5.1,5.2,6.2,7],[0,0,240,240,1500,820,820,3600,1200,1100,4200,2400,4300,3100,4400,3300,4200,4400])
    l=np.interp(lt,[0,1.5,1.7,2.05,2.1,2.3,2.35,2.92,2.97,3.28,3.32,3.5,3.6,7],[.3,.5,.15,.15,1,1,.05,.05,1,1,.05,.3,1,1]); return lt,np.maximum(r,150),l
E.rpm_profile=prof; E.ENGINES['DIESEL_4']=dict(order=[1,3,4,2],banks={c:'L' for c in range(1,5)},res=[70,140,260,520],bright=.45,idle=800,red=4500)
eng,_=E.synth('DIESEL_4','x',7.0,11)
lvl=np.interp(lt,[0,1.14,1.16,1.5,2.05,3.5,4.6,5.35,6.0,6.6],[0,0,.35,.55,.6,.95,1.05,.9,.35,0]); pan=np.interp(lt,[0,4.4,5.4,7],[0,0,.0,0])
eng=eng*lvl[:,None]
i=int(C*SR); L=min(m,n-i); mix[i:i+L]+=eng[:L]*1.0
# diesel clatter: short bright ticks at every firing
_,rp,_l=prof(0,0,7.0); ph=np.cumsum(rp/60*2)/SR; tick=np.exp(-((ph%1))*40); clat=bp(rng.standard_normal(m),2200,6500)*tick*lvl*(1-.5*np.clip((rp-1500)/3000,0,1)); add(clat,C,.35)
st=np.zeros(m); k=(lt>1.15)&(lt<1.47); st[k]=np.sign(np.sin(2*np.pi*95*lt[k]))*(.6+.4*np.sin(2*np.pi*13*lt[k])); add(bp(st,200,2500),C,.22)
sp=np.interp(lt,[0,2.1,2.4,2.6,2.97,3.35,3.5,3.7,4.6,6.2],[0,0,.7,.1,.2,1,.3,.4,1,1]); 
def bov(): 
    q=int(.32*SR); u=np.arange(q)/SR; return bp(rng.standard_normal(q),1500,7000)*np.exp(-u*9)*(1+.6*np.sin(2*np.pi*24*u))

sq=int(1.1*SR); u=np.arange(sq)/SR; add(np.tanh(2*np.sin(2*np.pi*np.cumsum(980+60*np.sin(2*np.pi*9*u)+rng.standard_normal(sq)*60)/SR))*np.sin(np.pi*u/1.1)**.6,C+3.5,.05)
# seamless loop + master
fi=int(.02*SR); mix[-fi:]*=np.linspace(1,0,fi)[:,None]; mix=np.tanh(mix*1.05); mix*=.84/np.abs(mix).max()
with wave.open(os.environ.get('OUTWAV','a.wav'),'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())
for a in range(0,27,3): s=mix[a*SR:(a+3)*SR]; print(a,round(20*np.log10(np.sqrt((s**2).mean())+1e-9),1))
