import os,json,re
from kokoro_onnx import Kokoro
import numpy as np, soundfile as sf
k=Kokoro(os.environ['KOKORO']+'/kokoro-v1.0.onnx',os.environ['KOKORO']+'/voices-v1.0.bin')
# (scene, spoken, caption, pause)
L=[
('hook',"The next change in this song is on October fifth, twenty twenty-seven.","The next change in this song is on October 5, 2027.",.35),
('church',"An organ is playing it, in a church in Halberstadt, Germany. It started in two thousand one. It should end in twenty-six forty.","An organ is playing it, in a church in Halberstadt, Germany. It started in 2001. It should end in 2640.",.35),
('pig',"And yes, the church used to be a pigsty.","And yes, the church used to be a pigsty.",.35),
('slow',"The composer, John Cage, left one instruction. As slow as possible.","The composer, John Cage, left one instruction. As slow as possible.",.4),
('years',"But how slow is that? They looked back. In thirteen sixty-one, this town finished a great cathedral organ. Six hundred and thirty-nine years before the year two thousand. So the song got the same. Six hundred and thirty-nine years.","But how slow is that? They looked back. In 1361, this town finished a great cathedral organ. 639 years before the year 2000. So the song got the same. 639 years.",.35),
('keys',"Nobody sits there playing. Small sandbags hold the keys down.","Nobody sits there playing. Small sandbags hold the keys down.",.35),
('crowd',"And when one note changes, hundreds of people come to listen. It happened in August twenty twenty-six.","And when one note changes, hundreds of people come to listen. It happened in August 2026.",.4),
('air',"But the strangest part is the beginning. The song opens with a rest. So for seventeen months, all you could hear was air.","But the strangest part is the beginning. The song opens with a rest. So for 17 months, all you could hear was air.",1.1),
('wrong',"And they got it wrong. The silence should have lasted twenty-eight.","And they got it wrong. The silence should have lasted 28.",.45),
('ticket',"You can already get a ticket for the ending. It's a steel plate, it costs two thousand six hundred and forty euros, and you can leave it to your family.","You can already get a ticket for the ending. It's a steel plate, it costs 2,640 euros, and you can leave it to your family.",.4),
('wait',"So if you don't like this part, just wait for October.","So if you don't like this part, just wait for October.",.4),
('end',"Tomorrow: a clock nobody has wound since eighteen sixty-four.","Tomorrow: a clock nobody has wound since 1864.",.9)]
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
