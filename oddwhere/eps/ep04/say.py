import os,json,re
from kokoro_onnx import Kokoro
import numpy as np, soundfile as sf
k=Kokoro(os.environ['KOKORO']+'/kokoro-v1.0.onnx',os.environ['KOKORO']+'/voices-v1.0.bin')
# (scene, spoken, caption, pause)
L=[
('hook',"Nobody has wound this clock since eighteen sixty-four. And in twenty twenty-three, it was still going.","Nobody has wound this clock since 1864. And in 2023, it was still going.",.35),
('where',"It lives in Dunedin, New Zealand, on the third floor of a university physics department.","It lives in Dunedin, New Zealand, on the 3rd floor of a university physics department.",.3),
('no',"No battery. No plug. Nobody winding it.","No battery. No plug. Nobody winding it.",.35),
('push',"So what is pushing the hands? The weather.","So what is pushing the hands? The weather.",.45),
('warm',"Inside is a sealed box of air. When the day warms up, the air swells. When it cools down, the air shrinks.","Inside is a sealed box of air. When the day warms up, the air swells. When it cools down, the air shrinks.",.35),
('lift',"That push lifts a weight. Then the weight sinks, slowly, and drives the clock.","That push lifts a weight. Then the weight sinks, slowly, and drives the clock.",.35),
('four',"How much does it need? A physics professor there says a change of about four degrees Celsius a day.","How much does it need? A physics professor there says a change of about 4 degrees Celsius a day.",.35),
('loaf',"That is roughly enough energy to lift a loaf of bread by one inch.","That is roughly enough energy to lift a loaf of bread by 1 inch.",.4),
('man',"A watchmaker, Arthur Beverly, built it and showed it at an exhibition in eighteen sixty-five. He left it to the university.","A watchmaker, Arthur Beverly, built it and showed it at an exhibition in 1865. He left it to the university.",.35),
('wheel',"So is it perpetual motion? No. Take away the weather, and it stops.","So is it perpetual motion? No. Take away the weather, and it stops.",.35),
('move',"And it has stopped. For cleaning, for repairs, and when the whole department moved.","And it has stopped. For cleaning, for repairs, and when the whole department moved.",.4),
('calm',"But the strangest thing that stops it is calm weather. If the temperature hardly changes, the clock runs out of push.","But the strangest thing that stops it is calm weather. If the temperature hardly changes, the clock runs out of push.",.6),
('wake',"Then the weather turns, and it starts again.","Then the weather turns, and it starts again.",.45),
('end',"Tomorrow: a computer that ran on water.","Tomorrow: a computer that ran on water.",.9)]
sr=24000;t=.10;out=[np.zeros(int(sr*t))];C=[]
for s,sp,c,p in L:
    a,_=k.create(sp,voice='af_heart',speed=1.04,lang='en-us');a=np.asarray(a).ravel()
    i=np.where(abs(a)>.008)[0];a=a[max(0,i[0]-300):i[-1]+1200]
    C.append(dict(s=s,c=c,a=round(t,3),b=round(t+len(a)/sr,3)))
    # sentence starts inside the cue, from the longest silences
    n=len(re.split(r'(?<=[.?]) ',c))-1
    if n:
        q=np.convolve(abs(a),np.ones(600)/600,'same')<.006;r=[];j=0
        while j<len(q):
            if q[j]:
                e=j
                while e<len(q) and q[e]:e+=1
                if j>2000 and e<len(q)-2000:r.append((e-j,e))
                j=e
            j+=1
        C[-1]['m']=sorted(round(t+e/sr,2) for _,e in sorted(r)[-n:])
    out+= [a,np.zeros(int(sr*p))];t+=len(a)/sr+int(sr*p)/sr
w=np.concatenate(out);sf.write('vo.wav',w,sr);json.dump(dict(cues=C,dur=len(w)/sr),open('cues.json','w'),indent=0)
for c in C:print(c['s'],c['a'],c['b'],c.get('m'))
print(len(w)/sr,sum(len(l[1].split()) for l in L))
