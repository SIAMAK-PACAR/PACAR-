"""Sound for the poster planetary-gear Short: original music + effects synced to the gears + synthetic inline-6 (no recordings)."""
import sys, os, math, numpy as np, wave
R=os.environ.get('REPO') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))
sys.path[:0]=[R+'/templates/music',R+'/ENGINE_DNA/09_Scripts',os.path.dirname(os.path.abspath(__file__))]
import pacar_music as M, synth_engine as E
import planet_tl as TL
from scipy.signal import butter, sosfilt
SR=48000; DUR=27.0; n=int(DUR*SR); t=np.arange(n)/SR; rng=np.random.default_rng(9)
ip=lambda xs,ys: np.interp(t,xs,ys)
bp=lambda x,a,b: sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def ss(a,b,x): u=np.clip((x-a)/(b-a),0,1); return u*u*(3-2*u)
mix=np.zeros((n,2))
def add(y,t0,g,pan=0):
    i=int(t0*SR); y=y[:n-i]; mix[i:i+len(y),0]+=y*g*(1-max(0,pan)); mix[i:i+len(y),1]+=y*g*(1+min(0,pan))
mus=M.make_track(DUR,bpm=96,key='A',seed=70,hits=(.95,12.5,18.95),sr=SR)
mus=np.asarray(mus,float); mus=mus if mus.ndim==2 else np.stack([mus,mus],1); mus=mus[:n]/np.abs(mus).max()
g=ip([0,12.3,12.7,17.5,18,19.3,20.0,25.1,25.6,27],[.42,.42,.24,.24,.42,.36,.12,.12,.42,.42]); mix[:len(mus)]+=mus*g[:len(mus),None]
def whoosh(d,lo,hi):
    m=int(d*SR); x=rng.standard_normal(m); u=np.arange(m)/m; return bp(x,lo,hi)*np.sin(np.pi*u)**2
def ring(d,fs,k):
    m=int(d*SR); u=np.arange(m)/SR; return sum(np.sin(2*np.pi*f*u+i)/(i+1) for i,f in enumerate(fs))*np.exp(-u*k)
def thud(d=.35,f0=70):
    m=int(d*SR); u=np.arange(m)/SR; return np.sin(2*np.pi*(f0*u+18*(1-np.exp(-u*12))))*np.exp(-u*11)
def clunk():
    m=int(.3*SR); u=np.arange(m)/SR; return bp(rng.standard_normal(m),300,2600)*np.exp(-u*40)*1.5+ring(.3,(380,690,1180),24)*.5+thud(.3,85)*.9
# slice ring of light + cover pops off; cover back on at the end
add(whoosh(.7,2500,9000),.28,.8); add(ring(.7,(1200,1800,2600),6),.3,.10); add(thud(.4,60),.98,.8); add(ring(.6,(240,500,860),10),1.0,.25)
add(whoosh(.6,400,3000),17.6,.6); add(clunk(),18.5,.8)
for T in(12.2,17.5,18.9,25.0): add(whoosh(.75,250,2200),T,.75)
add(ring(.25,(900,1350),20),19.85,.25)
# shift elements engaging: a clunk when a member gets held / locked
for T in(2.2,5.75,8.95): add(clunk(),T,.7); add(ring(.4,(520,1040),14),T,.15)
# gears: tone + a tick at every tooth that passes (sun relative to carrier), all from the real timeline
tt_=np.arange(0,DUR,1/200.)
spd=np.array([TL.speeds(x+1/400.) for x in tt_]); ang=np.zeros((len(tt_),3)); ang[1:,:2]=np.cumsum(spd[:-1,:2],0)/200.; ang[:,2]=(TL.ZS*ang[:,0]+TL.ZR*ang[:,1])/(TL.ZS+TL.ZR)
s=np.interp(t,tt_,ang[:,0]); c=np.interp(t,tt_,ang[:,2]); ws=np.interp(t,tt_,spd[:,0])/TL.W1
run=np.interp(t,tt_,[TL.modes(x)[3] for x in tt_]); sl=np.interp(t,tt_,[TL.slip(x) for x in tt_])
mesh_ph=(s-c)*TL.ZS                      # teeth passed
tick=np.exp(-(mesh_ph%1)*14)
whir_f=140+170*ws; ph=2*np.pi*np.cumsum(whir_f)/SR
whir=(np.sin(ph)+.5*np.sin(2*ph+1)+.25*np.sin(3*ph+2))*(.55+.45*tick)
add(whir*run*.11,0,1); add(bp(rng.standard_normal(n),1800,6000)*tick*run,0,.10)
# slipping: grinding, judder and a whine that rises with the flaring revs
grind=bp(rng.standard_normal(n),250,1600)*(.6+.4*np.sin(2*np.pi*7.3*t)); add(grind*sl,0,.40)
wh=np.sin(2*np.pi*np.cumsum(900+700*sl)/SR); add(wh*sl,0,.07)
# car (starts at 19.0): our own saloon, inline-6 petrol (firing 1-5-3-6-2-4), synthetic; automatic upshifts on the way out
C0=19.0; m=int(7.0*SR); lt=np.arange(m)/SR
def prof(kind,eng,dur):
    r=np.interp(lt,[0,1.15,1.16,1.45,1.6,1.9,2.08,2.32,2.75,2.95,3.3,3.6,3.6,4.35,4.5,5.2,5.35,6.3,7],
                   [0,0,240,240,1500,780,760,3800,1100,1000,4600,1600,1700,5200,3500,5500,3900,5600,5800])
    l=np.interp(lt,[0,1.5,1.7,2.05,2.1,2.3,2.35,2.92,2.97,3.28,3.32,3.5,3.6,4.33,4.40,4.5,5.18,5.25,5.35,7],[.3,.5,.15,.15,1,1,.05,.05,1,1,.05,.3,1,1,.3,1,1,.3,1,1])
    return lt,np.maximum(r,150),l
E.rpm_profile=prof
eng,_=E.synth('INLINE_6','x',7.0,13)
lvl=np.interp(lt,[0,1.14,1.16,1.5,2.05,3.5,4.6,5.35,6.0,6.7],[0,0,.35,.55,.6,.95,1.05,.9,.4,0]); eng=eng*lvl[:,None]
i=int(C0*SR); L=min(m,n-i); mix[i:i+L]+=eng[:L]*1.0
st=np.zeros(m); k=(lt>1.15)&(lt<1.47); st[k]=np.sign(np.sin(2*np.pi*90*lt[k]))*(.6+.4*np.sin(2*np.pi*12*lt[k])); add(bp(st,200,2500),C0,.22)
sq=int(1.0*SR); u=np.arange(sq)/SR; add(np.tanh(2*np.sin(2*np.pi*np.cumsum(1020+60*np.sin(2*np.pi*9*u)+rng.standard_normal(sq)*60)/SR))*np.sin(np.pi*u/1.0)**.6,C0+3.5,.05)
fi=int(.02*SR); mix[-fi:]*=np.linspace(1,0,fi)[:,None]; mix=np.tanh(mix*1.05); mix*=.84/np.abs(mix).max()
with wave.open(os.environ.get('OUTWAV','a.wav'),'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())
for a in range(0,27,3): s_=mix[a*SR:(a+3)*SR]; print(a,round(20*np.log10(np.sqrt((s_**2).mean())+1e-9),1))
