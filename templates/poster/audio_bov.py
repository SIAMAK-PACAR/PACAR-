"""Sound for the poster blow-off valve Short: original music + effects synced to the valve timeline + synthetic turbo inline-4 (no recordings).
The car only vents ('psssh') on its two upshifts while driving away, where there is boost; not on the free revs standing still."""
import sys, os, math, numpy as np, wave
R=os.environ.get('REPO') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))
sys.path[:0]=[R+'/templates/music',R+'/ENGINE_DNA/09_Scripts',os.path.dirname(os.path.abspath(__file__))]
import pacar_music as M, synth_engine as E
import bov_tl as TL
from scipy.signal import butter, sosfilt
SR=48000; DUR=27.0; n=int(DUR*SR); t=np.arange(n)/SR; rng=np.random.default_rng(31)
ip=lambda xs,ys: np.interp(t,xs,ys)
bp=lambda x,a,b: sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
mix=np.zeros((n,2))
def add(y,t0,g,pan=0):
    i=int(t0*SR); y=y[:n-i]; mix[i:i+len(y),0]+=y*g*(1-max(0,pan)); mix[i:i+len(y),1]+=y*g*(1+min(0,pan))
mus=M.make_track(DUR,bpm=118,key='F#',seed=83,hits=(.95,12.5,18.95),sr=SR)
mus=np.asarray(mus,float); mus=mus if mus.ndim==2 else np.stack([mus,mus],1); mus=mus[:n]/np.abs(mus).max()
g=ip([0,12.3,12.7,17.5,18,19.3,20.0,25.1,25.6,27],[.40,.40,.22,.22,.40,.34,.11,.11,.40,.40]); mix[:len(mus)]+=mus*g[:len(mus),None]
def whoosh(d,lo,hi):
    m=int(d*SR); x=rng.standard_normal(m); u=np.arange(m)/m; return bp(x,lo,hi)*np.sin(np.pi*u)**2
def ring(d,fs,k):
    m=int(d*SR); u=np.arange(m)/SR; return sum(np.sin(2*np.pi*f*u+i)/(i+1) for i,f in enumerate(fs))*np.exp(-u*k)
def thud(d=.35,f0=70):
    m=int(d*SR); u=np.arange(m)/SR; return np.sin(2*np.pi*(f0*u+18*(1-np.exp(-u*12))))*np.exp(-u*11)
def clack(f=1):
    m=int(.18*SR); u=np.arange(m)/SR; return bp(rng.standard_normal(m),900,5000)*np.exp(-u*70)*1.2+ring(.18,(1400*f,2350*f,3900*f),40)*.5
# slice blade + front half tips and falls; closes at the end
add(whoosh(.7,2500,9000),.28,.8); add(ring(.7,(1300,1900,2700),6),.3,.10); add(whoosh(.9,300,2500),.95,.7); add(thud(.5,55),1.75,.6)
add(whoosh(.6,400,3000),17.6,.6); add(thud(.3,90),18.55,.6); add(clack(.8),18.58,.5)
for T in(12.2,17.5,18.9,25.0): add(whoosh(.75,250,2200),T,.75)
add(ring(.25,(900,1350),20),19.85,.25)
# the valve: throttle snap, piston clack open/close, all from the timeline
for a,b in TL.SHUT:
    add(clack(1.3),a,.45); add(clack(1.0),a+.1,.6); add(thud(.2,140),a+.1,.3)
    add(clack(.9),b+.05,.45)
# air: turbo whistle + rush in the pipe follow boost and throttle; psssh follows the vented air
tt_=np.arange(0,DUR,1/200.)
B=np.interp(t,tt_,[TL.boost(x) for x in tt_]); TH=np.interp(t,tt_,[TL.thr(x) for x in tt_]); V=np.interp(t,tt_,[TL.vent(x) for x in tt_]); RU=np.interp(t,tt_,[TL.run(x) for x in tt_])
wf=2200+2600*B; ph=2*np.pi*np.cumsum(wf)/SR; add(np.sin(ph)*B*RU,0,.05)
add(bp(rng.standard_normal(n),500,3500)*TH*(.2+B)*RU,0,.07)
ps=bp(rng.standard_normal(n),1500,9000)+.5*bp(rng.standard_normal(n),5000,12000); add(ps*V**1.2,0,.55,pan=-.3)
# rich hiccup in the fault: a dull stumble right after the vent
for T in(15.55,15.75): add(thud(.25,48),T,.55)
# car (starts at 19.0): our own roadster, turbo inline-4 (firing 1-3-4-2), synthetic; psssh only on the upshifts while driving
C0=19.0; m=int(7.0*SR); lt=np.arange(m)/SR
def prof(kind,eng,dur):
    r=np.interp(lt,[0,1.15,1.16,1.45,1.6,1.9,2.08,2.32,2.75,2.95,3.3,3.6,3.6,4.35,4.5,5.2,5.35,6.3,7],
                   [0,0,260,260,1700,850,820,4200,1200,1100,5000,1800,2000,6200,4000,6500,4500,6800,7000])
    l=np.interp(lt,[0,1.5,1.7,2.05,2.1,2.3,2.35,2.92,2.97,3.28,3.32,3.5,3.6,4.33,4.40,4.5,5.18,5.25,5.35,7],[.3,.5,.15,.15,1,1,.05,.05,1,1,.05,.3,1,1,.3,1,1,.3,1,1])
    return lt,np.maximum(r,150),l
E.rpm_profile=prof
eng,_=E.synth('INLINE_4','x',7.0,17)
lvl=np.interp(lt,[0,1.14,1.16,1.5,2.05,3.5,4.6,5.35,6.0,6.7],[0,0,.35,.55,.6,.95,1.05,.9,.4,0]); eng=eng*lvl[:,None]
i=int(C0*SR); L=min(m,n-i); mix[i:i+L]+=eng[:L]*1.0
st=np.zeros(m); k=(lt>1.15)&(lt<1.47); st[k]=np.sign(np.sin(2*np.pi*95*lt[k]))*(.6+.4*np.sin(2*np.pi*13*lt[k])); add(bp(st,200,2500),C0,.22)
cb=np.interp(lt,[0,3.6,4.3,4.36,4.5,5.15,5.2,5.35,6.3,7],[0,0,.9,.9,.2,1,1,.3,1,1]); add(np.sin(2*np.pi*np.cumsum(2400+2400*cb)/SR)*cb*lvl,C0,.04)
for T in(4.36,5.21):
    q=int(.45*SR); u=np.arange(q)/SR; add((bp(rng.standard_normal(q),1500,9000))*np.exp(-u*7)*np.minimum(1,u/.02),C0+T,.32,pan=-.2)
sq=int(1.0*SR); u=np.arange(sq)/SR; add(np.tanh(2*np.sin(2*np.pi*np.cumsum(1020+60*np.sin(2*np.pi*9*u)+rng.standard_normal(sq)*60)/SR))*np.sin(np.pi*u/1.0)**.6,C0+3.5,.05)
fi=int(.02*SR); mix[-fi:]*=np.linspace(1,0,fi)[:,None]; mix=np.tanh(mix*1.05); mix*=.84/np.abs(mix).max()
with wave.open(os.environ.get('OUTWAV','a.wav'),'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())
for a in range(0,27,3): s_=mix[a*SR:(a+3)*SR]; print(a,round(20*np.log10(np.sqrt((s_**2).mean())+1e-9),1))
