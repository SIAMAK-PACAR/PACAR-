"""Sound for the poster turbo Short: original music + synthetic turbo and engine (no recordings)."""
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
try: mus=M.make_track(DUR,bpm=112,key='E',seed=29,hits=(.95,12.5,18.95),sr=SR)
except TypeError: mus=M.make_track(DUR,112,'E')
mus=np.asarray(mus,float); mus=mus if mus.ndim==2 else np.stack([mus,mus],1); mus=mus[:n]/np.abs(mus).max()
g=ip([0,12.3,12.7,17.5,18,19.3,20.0,25.1,25.6,27],[.42,.42,.22,.22,.42,.36,.13,.13,.42,.42]); mix[:len(mus)]+=mus*g[:len(mus),None]
# slice: metallic swish; whooshes on wipes
def whoosh(d,lo,hi):
    m=int(d*SR); x=rng.standard_normal(m); u=np.arange(m)/m; return bp(x,lo,hi)*np.sin(np.pi*u)**2
def ring(d,fs,k): 
    m=int(d*SR); u=np.arange(m)/SR; return sum(np.sin(2*np.pi*f*u+i)/(i+1) for i,f in enumerate(fs))*np.exp(-u*k)
add(whoosh(.55,3000,9000),.35,.9); add(ring(1.0,(2310,3470,5190),5),.93,.12); add(ring(.5,(180,410,730),14),1.0,.35)
for T in(12.2,17.5,18.9,25.0): add(whoosh(.75,250,2200),T,.8)
add(ring(.6,(150,330,610),12),18.65,.45); add(ring(.25,(900,1350),20),19.85,.25)
# turbo spool: whistle follows the on-screen rpm, plus air
v=(ss(2.2,10.5,t)**1.4)*(1-.93*ss(12.3,16.5,t)); on=ss(2.2,2.8,t)*(1-ss(17.4,17.8,t))
f=500+5200*v; ph=2*np.pi*np.cumsum(f)/SR; wh=np.sin(ph)+.25*np.sin(2.01*ph); add(wh*on*(.2+v),0,.045); air=bp(rng.standard_normal(n),700,5200); add(air*on*v,0,.22)
# failure: siren whine + scraping, both wobble with the shaft
bad=ss(12.6,13.4,t)*(1-ss(17.2,17.6,t)); wob=.5+.5*np.sin(2*np.pi*np.cumsum(7-3*ss(13,17,t))/SR)
f2=1500-650*ss(14,17,t)+170*wob; w2=np.tanh(2*np.sin(2*np.pi*np.cumsum(f2)/SR)); add(w2*bad*(.5+.5*wob),0,.075); add(bp(rng.standard_normal(n),1800,6500)*bad*wob**4,0,.45)
# car (starts at 19.0): inline-6 with turbo: crank, idle, two revs, launch, away
C=19.0; m=int(7.0*SR); lt=np.arange(m)/SR
def prof(kind,eng,dur):
    r=np.interp(lt,[0,1.15,1.16,1.45,1.6,1.9,2.08,2.32,2.75,2.95,3.3,3.6,4.35,4.45,5.1,5.2,6.2,7],[0,0,260,260,1700,900,900,5200,1500,1400,6600,3000,6800,4600,6900,4900,6600,6900])
    l=np.interp(lt,[0,1.5,1.7,2.05,2.1,2.3,2.35,2.92,2.97,3.28,3.32,3.5,3.6,7],[.3,.5,.15,.15,1,1,.05,.05,1,1,.05,.3,1,1]); return lt,np.maximum(r,150),l
E.rpm_profile=prof; eng,_=E.synth('INLINE_6','x',7.0,3)
lvl=np.interp(lt,[0,1.14,1.16,1.5,2.05,3.5,4.6,5.35,6.0,6.6],[0,0,.35,.55,.6,.95,1.05,.9,.35,0]); pan=np.interp(lt,[0,4.4,5.4,7],[0,0,.0,0])
eng=eng*lvl[:,None]
i=int(C*SR); L=min(m,n-i); mix[i:i+L]+=eng[:L]*1.0
st=np.zeros(m); k=(lt>1.15)&(lt<1.47); st[k]=np.sign(np.sin(2*np.pi*95*lt[k]))*(.6+.4*np.sin(2*np.pi*13*lt[k])); add(bp(st,200,2500),C,.22)
sp=np.interp(lt,[0,2.1,2.4,2.6,2.97,3.35,3.5,3.7,4.6,6.2],[0,0,.7,.1,.2,1,.3,.4,1,1]); add(np.sin(2*np.pi*np.cumsum(1800+4300*sp)/SR)*sp*lvl,C,.03)
def bov(): 
    q=int(.32*SR); u=np.arange(q)/SR; return bp(rng.standard_normal(q),1500,7000)*np.exp(-u*9)*(1+.6*np.sin(2*np.pi*24*u))
add(bov(),C+2.36,.55); add(bov(),C+3.32,.7)
sq=int(1.1*SR); u=np.arange(sq)/SR; add(np.tanh(2*np.sin(2*np.pi*np.cumsum(980+60*np.sin(2*np.pi*9*u)+rng.standard_normal(sq)*60)/SR))*np.sin(np.pi*u/1.1)**.6,C+3.5,.05)
# seamless loop + master
fi=int(.02*SR); mix[-fi:]*=np.linspace(1,0,fi)[:,None]; mix=np.tanh(mix*1.05); mix*=.84/np.abs(mix).max()
with wave.open('a.wav','wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())
for a in range(0,27,3): s=mix[a*SR:(a+3)*SR]; print(a,round(20*np.log10(np.sqrt((s**2).mean())+1e-9),1))
