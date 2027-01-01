"""Sound for the poster headlight Short: original music + effects synced to the light sources + synthetic boxer-4 (no recordings)."""
import sys, os, math, numpy as np, wave
R=os.environ.get('REPO') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))
sys.path[:0]=[R+'/templates/music',R+'/ENGINE_DNA/09_Scripts',os.path.dirname(os.path.abspath(__file__))]
import pacar_music as M, synth_engine as E
import head_tl as TL
from scipy.signal import butter, sosfilt
SR=48000; DUR=27.0; n=int(DUR*SR); t=np.arange(n)/SR; rng=np.random.default_rng(12)
ip=lambda xs,ys: np.interp(t,xs,ys)
bp=lambda x,a,b: sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
mix=np.zeros((n,2))
def add(y,t0,g,pan=0):
    i=int(t0*SR); y=y[:n-i]; mix[i:i+len(y),0]+=y*g*(1-max(0,pan)); mix[i:i+len(y),1]+=y*g*(1+min(0,pan))
mus=M.make_track(DUR,bpm=112,key='D',seed=83,hits=(.95,12.5,18.95),sr=SR)
mus=np.asarray(mus,float); mus=mus if mus.ndim==2 else np.stack([mus,mus],1); mus=mus[:n]/np.abs(mus).max()
g=ip([0,12.3,12.7,17.5,18,19.3,20.0,25.1,25.6,27],[.42,.42,.24,.24,.42,.36,.12,.12,.42,.42]); mix[:len(mus)]+=mus*g[:len(mus),None]
def whoosh(d,lo,hi):
    m=int(d*SR); x=rng.standard_normal(m); u=np.arange(m)/m; return bp(x,lo,hi)*np.sin(np.pi*u)**2
def ring(d,fs,k):
    m=int(d*SR); u=np.arange(m)/SR; return sum(np.sin(2*np.pi*f*u+i)/(i+1) for i,f in enumerate(fs))*np.exp(-u*k)
def thud(d=.35,f0=70):
    m=int(d*SR); u=np.arange(m)/SR; return np.sin(2*np.pi*(f0*u+18*(1-np.exp(-u*12))))*np.exp(-u*11)
def click():
    m=int(.08*SR); u=np.arange(m)/SR; return bp(rng.standard_normal(m),1500,7000)*np.exp(-u*90)+ring(.08,(2200,3300),60)*.4
# slice + front falls away; front back on at the end
add(whoosh(.7,2500,9000),.28,.8); add(ring(.7,(1200,1800,2600),6),.3,.10); add(thud(.4,60),.98,.8)
add(whoosh(.6,400,3000),17.9,.6); add(thud(.3,85),18.7,.8); add(click(),18.72,.6)
for T in(12.2,17.5,18.9,25.0): add(whoosh(.75,250,2200),T,.75)
add(ring(.25,(900,1350),20),19.85,.25)
# bulbs sliding in and out
for nme,a,b in TL.SW:
    if a>0: add(whoosh(.35,600,4000),a-.32,.35); add(click(),a,.5)
# halogen: switch click, a soft warm hum while it glows
add(click(),2.15,.7); gl=np.array([TL.glow(x)['hal'] for x in np.arange(0,DUR,.01)]); gh=np.interp(t,np.arange(0,DUR,.01),gl)
add((np.sin(2*np.pi*100*t)*.6+np.sin(2*np.pi*200*t)*.3)*gh,0,.05)
# xenon: the 20,000+ V ignition crack, then the ballast whine rising as it warms up
m=int(.25*SR); u=np.arange(m)/SR; crack=rng.standard_normal(m)*np.exp(-u*30)+bp(rng.standard_normal(m),3000,12000)*np.exp(-u*12)
add(crack,6.2,.9); add(thud(.3,55),6.2,.6)
gx=np.interp(t,np.arange(0,DUR,.01),[TL.glow(x)['xen'] for x in np.arange(0,DUR,.01)]); wx=np.interp(t,np.arange(0,DUR,.01),[TL.xenwarm(x) for x in np.arange(0,DUR,.01)])
add(np.sin(2*np.pi*np.cumsum(4000+3000*wx)/SR)*gx,0,.025); add(bp(rng.standard_normal(n),200,900)*gx*(1-wx),0,.08)
# LED: instant on (click), a clean high tick
add(click(),9.33,.8); add(ring(.5,(1760,2640,3520),9),9.33,.18)
# retrofit: tiny fan whirr + a buzzy driver; a warning sting when the glare shows
gr=np.interp(t,np.arange(0,DUR,.01),[TL.glow(x)['ret'] for x in np.arange(0,DUR,.01)])
fan=bp(rng.standard_normal(n),600,2400)*(.7+.3*np.sin(2*np.pi*190*t)); add(fan*gr,0,.12); add(np.sign(np.sin(2*np.pi*120*t))*gr,0,.015)
add(click(),12.9,.7)
for T in(13.3,15.1): add(ring(.9,(660,990,1320),4),T,.18)
# car (starts at 19.0): our own SUV, boxer-4 petrol (firing 1-3-2-4), synthetic
C0=19.0; m=int(7.0*SR); lt=np.arange(m)/SR
def prof(kind,eng,dur):
    r=np.interp(lt,[0,1.15,1.16,1.45,1.6,1.9,2.08,2.32,2.75,2.95,3.3,3.6,3.6,4.35,4.5,5.2,5.35,6.3,7],
                   [0,0,260,260,1500,800,780,3900,1100,1000,4800,1700,1800,5600,3600,5800,4000,6000,6200])
    l=np.interp(lt,[0,1.5,1.7,2.05,2.1,2.3,2.35,2.92,2.97,3.28,3.32,3.5,3.6,4.33,4.40,4.5,5.18,5.25,5.35,7],[.3,.5,.15,.15,1,1,.05,.05,1,1,.05,.3,1,1,.3,1,1,.3,1,1])
    return lt,np.maximum(r,150),l
E.rpm_profile=prof
eng,_=E.synth('BOXER_4','x',7.0,21)
lvl=np.interp(lt,[0,1.14,1.16,1.5,2.05,3.5,4.6,5.35,6.0,6.7],[0,0,.35,.55,.6,.95,1.05,.9,.4,0]); eng=eng*lvl[:,None]
i=int(C0*SR); L=min(m,n-i); mix[i:i+L]+=eng[:L]*1.0
st=np.zeros(m); k=(lt>1.15)&(lt<1.47); st[k]=np.sign(np.sin(2*np.pi*90*lt[k]))*(.6+.4*np.sin(2*np.pi*12*lt[k])); add(bp(st,200,2500),C0,.22)
add(click(),C0+1.15,.5)
sq=int(1.0*SR); u=np.arange(sq)/SR; add(bp(rng.standard_normal(sq),800,5000)*np.sin(np.pi*u)**.6,C0+3.5,.10)   # snow spray from the tyres
fi=int(.02*SR); mix[-fi:]*=np.linspace(1,0,fi)[:,None]; mix=np.tanh(mix*1.05); mix*=.84/np.abs(mix).max()
with wave.open(os.environ.get('OUTWAV','a.wav'),'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())
for a in range(0,27,3): s_=mix[a*SR:(a+3)*SR]; print(a,round(20*np.log10(np.sqrt((s_**2).mean())+1e-9),1))
