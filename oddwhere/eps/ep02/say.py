import os,json,re
from kokoro_onnx import Kokoro
import numpy as np, soundfile as sf
k=Kokoro(os.environ['KOKORO']+'/kokoro-v1.0.onnx',os.environ['KOKORO']+'/voices-v1.0.bin')
# (scene, spoken, caption, pause)
L=[
('walk',"This block of old houses got up and walked.","This block of old houses got up and walked.",.35),
('gate',"It's in Shanghai. Three brick and timber buildings, from the nineteen twenties and thirties. Seven thousand five hundred tonnes.","It's in Shanghai. Three brick and timber buildings, from the 1920s and 30s. 7,500 tonnes.",.25),
('fork',"But where was it going? That's the good part.","But where was it going? That's the good part.",.35),
('army',"Look underneath. Four hundred and thirty-two small robots.","Look underneath. 432 small robots.",.25),
('legs',"They work in pairs, like a left foot and a right foot. One holds the weight. The other lifts, and steps forward.","They work in pairs, like a left foot and a right foot. One holds the weight. The other lifts, and steps forward.",.3),
('turn',"And each robot can turn all the way around. So a row of houses can take a corner.","And each robot can turn all the way around. So a row of houses can take a corner.",.35),
('snail',"It was not a sprint. About ten metres a day. A snail would win.","It was not a sprint. About 10 metres a day. A snail would win.",.4),
('dig',"So why move it at all? Because of what was planned below. Three floors underground, with parking, and a link between three metro lines.","So why move it at all? Because of what was planned below. Three floors underground, with parking, and a link between three metro lines.",.25),
('out',"So in late twenty twenty-three, the houses walked about ninety-four metres, out of the way.","So in late 2023, the houses walked about 94 metres, out of the way.",.4),
('back',"And the walk in twenty twenty-five? That was the way back. The robots were taking the houses home.","And the walk in 2025? That was the way back. The robots were taking the houses home.",.3),
('home',"Nineteen days later, on June seventh, they stood on their original spot again.","19 days later, on June 7, they stood on their original spot again.",.45),
('street',"So next time you walk past an old house, check it for feet.","So next time you walk past an old house, check it for feet.",.35),
('end',"Tomorrow: a song that ends in the year twenty-six forty.","Tomorrow: a song that ends in the year 2640.",1.0)]
sr=24000;t=.10;out=[np.zeros(int(sr*t))];C=[]
for s,sp,c,p in L:
    a,_=k.create(sp,voice='af_heart',speed=1.02,lang='en-us');a=np.asarray(a).ravel()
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
