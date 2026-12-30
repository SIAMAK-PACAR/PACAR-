"""Sound for the poster anti-roll bar Short: original music + synced effects + synthetic inline-4 (no recordings)."""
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
try: mus=M.make_track(DUR,bpm=96,key='A',seed=41,hits=(.95,12.5,18.95),sr=SR)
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
import arb_tl as TL
# bumps: both wheels hit together
for k in range(3): add(thud(.45,55),2.45+k*1.45,.9); add(whoosh(.5,120,900),2.45+k*1.45+.05,.35)
# twist: steel groan that follows the bar twist
tw=np.array([TL.twist_deg(x) for x in t[::480]]); tw=np.interp(t,t[::480],tw)/21
on=ss(5.4,5.8,t)*(1-ss(12.0,12.3,t)); dtw=np.abs(np.gradient(tw))*SR; dtw=np.clip(dtw/1.2,0,1)
fg=90+70*tw; g=np.sin(2*np.pi*np.cumsum(fg)/SR); groan=bp(np.tanh(3*g)+.3*rng.standard_normal(n),120,1400)
add(groan*on*(.25+.75*dtw),0,.11)
for T in(5.55,8.95,9.83,10.7,11.58): add(whoosh(.6,300,2600),T,.45)
sq=bp(rng.standard_normal(n),1800,3400)*np.sin(2*np.pi*np.cumsum(1300+80*np.sin(2*np.pi*7*t))/SR)**2; add(sq*ss(5.7,6.3,t)*(1-ss(7.6,8.4,t)),0,.035)
# failure: clunks of the worn link + rattle, then a long creak in the lean
for kt in TL.knocks(): add(clunk(),kt,.75)
add(groan*ss(15.4,15.9,t)*(1-ss(16.9,17.4,t)),0,.07)
# car (starts at 19.0): our own hot hatch, inline-4 (firing 1-3-4-2), synthetic: crank, idle, two revs, launch, away
C=19.0; m=int(7.0*SR); lt=np.arange(m)/SR
def prof(kind,eng,dur):
    r=np.interp(lt,[0,1.15,1.16,1.45,1.6,1.9,2.08,2.32,2.75,2.95,3.3,3.6,4.35,4.45,5.1,5.2,6.2,7],[0,0,260,260,1900,950,950,5600,1600,1500,6900,3300,6700,4800,6800,5000,6600,6800])
    l=np.interp(lt,[0,1.5,1.7,2.05,2.1,2.3,2.35,2.92,2.97,3.28,3.32,3.5,3.6,7],[.3,.5,.15,.15,1,1,.05,.05,1,1,.05,.3,1,1]); return lt,np.maximum(r,150),l
E.rpm_profile=prof; eng,_=E.synth('INLINE_4','x',7.0,7)
lvl=np.interp(lt,[0,1.14,1.16,1.5,2.05,3.5,4.6,5.35,6.0,6.6],[0,0,.35,.55,.6,.95,1.05,.9,.35,0]); pan=np.interp(lt,[0,4.4,5.4,7],[0,0,.0,0])
eng=eng*lvl[:,None]
i=int(C*SR); L=min(m,n-i); mix[i:i+L]+=eng[:L]*1.0
st=np.zeros(m); k=(lt>1.15)&(lt<1.47); st[k]=np.sign(np.sin(2*np.pi*95*lt[k]))*(.6+.4*np.sin(2*np.pi*13*lt[k])); add(bp(st,200,2500),C,.22)
sp=np.interp(lt,[0,2.1,2.4,2.6,2.97,3.35,3.5,3.7,4.6,6.2],[0,0,.7,.1,.2,1,.3,.4,1,1]); 
def bov(): 
    q=int(.32*SR); u=np.arange(q)/SR; return bp(rng.standard_normal(q),1500,7000)*np.exp(-u*9)*(1+.6*np.sin(2*np.pi*24*u))

sq=int(1.1*SR); u=np.arange(sq)/SR; add(np.tanh(2*np.sin(2*np.pi*np.cumsum(980+60*np.sin(2*np.pi*9*u)+rng.standard_normal(sq)*60)/SR))*np.sin(np.pi*u/1.1)**.6,C+3.5,.05)
# seamless loop + master
fi=int(.02*SR); mix[-fi:]*=np.linspace(1,0,fi)[:,None]; mix=np.tanh(mix*1.05); mix*=.84/np.abs(mix).max()
with wave.open('a.wav','wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())
for a in range(0,27,3): s=mix[a*SR:(a+3)*SR]; print(a,round(20*np.log10(np.sqrt((s**2).mean())+1e-9),1))
