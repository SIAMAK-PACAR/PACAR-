import os
from kokoro_onnx import Kokoro
import numpy as np, soundfile as sf, json
k=Kokoro(os.environ['KOKORO']+'/kokoro-v1.0.onnx',os.environ['KOKORO']+'/voices-v1.0.bin')
# (scene, text spoken, caption, pause after)
L=[
(0,"This sewage plant was paying to throw away gold.","This sewage plant was paying to throw away gold.",.35),
(1,"It's in Suwa, Japan.","It's in Suwa, Japan.",.15),
(1,"The plant burned its sludge down to ash, then melted the ash at around sixteen hundred degrees.","The plant burned its sludge down to ash, then melted the ash at around 1,600 degrees.",.2),
(2,"The dust left over went out as industrial waste.","The dust left over went out as industrial waste.",.15),
(2,"Getting rid of it all cost about seven million yen a year.","Getting rid of it all cost about 7 million yen a year.",.35),
(3,"Then, in two thousand seven, they had the dust tested.","Then, in 2007, they had the dust tested.",.4),
(4,"One of Japan's best gold mines gets twenty to forty grams from a tonne of ore.","One of Japan's best gold mines gets 20 to 40 grams from a tonne of ore.",.25),
(4,"The sewage dust? Almost two kilos.","The sewage dust? Almost 2 kilos.",.6),
(5,"So where was the gold coming from? Nobody could say for sure.","So where was the gold coming from? Nobody could say for sure.",.2),
(5,"Around a thousand precision factories sit near the lake, and some of them plate parts with gold.","Around 1,000 precision factories sit near the lake, and some of them plate parts with gold.",.2),
(5,"Others suspected the hot springs.","Others suspected the hot springs.",.35),
(6,"In two thousand eight, the plant stopped paying, and started selling.","In 2008, the plant stopped paying and started selling.",.2),
(6,"It expected about fifteen million yen that year. A later report said forty.","It expected about 15 million yen that year. A later report said 40.",.35),
(9,"It wasn't forever. By twenty nineteen, the plan was to retire that furnace, and send the ash to make cement.","It wasn't forever. By 2019, the plan was to retire that furnace and send the ash to make cement.",.45),
(7,"But here's the part I love. The gold wasn't news.","But here's the part I love. The gold wasn't news.",.2),
(7,"It had already been spotted in nineteen eighty-seven. Back then, gold was too cheap to be worth the trip.","It had already been spotted in 1987. Back then, gold was too cheap to be worth the trip.",.4),
(8,"So take another look at whatever you're paying to throw away.","So take another look at whatever you're paying to throw away.",.9)]
sr=24000;t=.12;out=[np.zeros(int(sr*t))];C=[]
for s,sp,c,p in L:
    a,_=k.create(sp,voice='af_heart',speed=1.02,lang='en-us');a=np.asarray(a).ravel()
    i=np.where(abs(a)>.008)[0];a=a[max(0,i[0]-300):i[-1]+1200]
    C.append(dict(s=s,c=c,a=round(t,3),b=round(t+len(a)/sr,3)))
    out+= [a,np.zeros(int(sr*p))];t+=len(a)/sr+int(sr*p)/sr
w=np.concatenate(out);sf.write('vo.wav',w,sr);json.dump(dict(cues=C,dur=len(w)/sr),open('cues.json','w'))
for c in C:print(c['s'],c['a'],c['b'],c['c'][:40])
print(len(w)/sr)
for x in("Suwa","sludge"):print(x,k.tokenizer.phonemize(x,'en-us'))
