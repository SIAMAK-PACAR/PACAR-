import os,json,re
from kokoro_onnx import Kokoro
import numpy as np, soundfile as sf
k=Kokoro(os.environ['KOKORO']+'/kokoro-v1.0.onnx',os.environ['KOKORO']+'/voices-v1.0.bin')
# (scene, spoken, caption, pause)
L=[
('hook', 'One morning, just before eleven, thousands of clocks in Paris stopped. All at once.', 'One morning, just before eleven, thousands of clocks in Paris stopped. All at once.', 0.35),
('pipe', "The clocks weren't the problem. In Paris, time came through a pipe.", "The clocks weren't the problem. In Paris, time came through a pipe.", 0.4),
('puff', 'Once a minute, a central station sent a long puff of air through the sewers.', 'Once a minute, a central station sent a long puff of air through the sewers.', 0.35),
('tick', 'Inside each clock, the puff filled a small bellows. The bellows pushed a wheel with sixty teeth. One puff. One tooth. One minute.', 'Inside each clock, the puff filled a small bellows. The bellows pushed a wheel with 60 teeth. One puff. One tooth. One minute.', 0.4),
('street', 'It opened in March, eighteen eighty, with clocks on lampposts along the grand boulevards.', 'It opened in March 1880, with clocks on lampposts along the grand boulevards.', 0.35),
('tap', 'Soon you could rent time at home, like water or gas. Five centimes a day for the first clock. Less for the next one.', 'Soon you could rent time at home, like water or gas. 5 centimes a day for the first clock. Less for the next one.', 0.35),
('hotel', 'One hotel took a hundred and forty-eight. And paid as much for time as it did for water.', 'One hotel took 148. And paid as much for time as it did for water.', 0.45),
('late', 'But air needs time to travel. So near the station, clocks ran two seconds early. Far away, two seconds late.', 'But air needs time to travel. So near the station, clocks ran 2 seconds early. Far away, 2 seconds late.', 0.4),
('grow', 'At its peak, the network had about seven thousand eight hundred clocks.', 'At its peak, the network had about 7,800 clocks.', 0.45),
('flood', 'Then came January, nineteen ten. The river Seine rose, and flooded the air plant. No air. No minutes.', 'Then came January 1910. The river Seine rose, and flooded the air plant. No air. No minutes.', 0.5),
('alone', 'They got it going again. But clocks were learning to keep good time alone. In nineteen twenty-seven, the service ended.', 'They got it going again. But clocks were learning to keep good time alone. In 1927, the service ended.', 0.45),
('beer', 'The air kept flowing, though. It had also pumped beer. And helped make ice cream. It only stopped in nineteen ninety-four.', 'The air kept flowing, though. It had also pumped beer. And helped make ice cream. It only stopped in 1994.', 0.5),
('end', "Tomorrow: a battery that is full when it's empty.", "Tomorrow: a battery that is full when it's empty.", 0.9)]
sr=24000;t=.10;out=[np.zeros(int(sr*t))];C=[]
for s,sp,c,p in L:
    a,_=k.create(sp,voice='af_heart',speed=1.06,lang='en-us');a=np.asarray(a).ravel()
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
