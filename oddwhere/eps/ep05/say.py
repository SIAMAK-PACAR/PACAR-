import os,json,re
from kokoro_onnx import Kokoro
import numpy as np, soundfile as sf
k=Kokoro(os.environ['KOKORO']+'/kokoro-v1.0.onnx',os.environ['KOKORO']+'/voices-v1.0.bin')
# (scene, spoken, caption, pause)
L=[
('hook', 'When this computer leaked, pink water ran down the stairs.', 'When this computer leaked, pink water ran down the stairs.', 0.4),
('what', 'It was a wall of clear tanks, pipes and valves, about two metres tall.', 'It was a wall of clear tanks, pipes and valves, about 2 metres tall.', 0.3),
('money', 'And every drop of water stood for money.', 'And every drop of water stood for money.', 0.4),
('flow', 'It fell from the top. Some drained off as taxes. Some as savings. Then a pump sent it back up.', 'It fell from the top. Some drained off as taxes. Some as savings. Then a pump sent it back up.', 0.35),
('valve', 'Want to raise taxes? Turn a valve, and watch a whole country change.', 'Want to raise taxes? Turn a valve, and watch a whole country change.', 0.4),
('garage', 'Bill Phillips, from New Zealand, built the first one in a London garage. In nineteen forty-nine. He had studied sociology.', 'Bill Phillips, from New Zealand, built the first one in a London garage. In 1949. He had studied sociology.', 0.35),
('plane', 'The pump came out of an old bomber.', 'The pump came out of an old bomber.', 0.4),
('clog', 'He was used to making do. As a prisoner of war, he had built a tiny radio and hidden it in a wooden shoe.', 'He was used to making do. As a prisoner of war, he had built a tiny radio and hidden it in a wooden shoe.', 0.4),
('laugh', 'When he showed his machine to the professors, some came mainly to laugh. Nobody laughed.', 'When he showed his machine to the professors, some came mainly to laugh. Nobody laughed.', 0.45),
('many', 'About fourteen were built. Harvard got one.', 'About 14 were built. Harvard got one.', 0.4),
('game', 'In class, it became a game. One student ran the taxes. One ran the bank. Same goal, but no planning together. One account says it always ended in disaster.', 'In class, it became a game. One student ran the taxes. One ran the bank. Same goal, but no planning together. One account says it always ended in disaster.', 0.5),
('cam', 'A machine in Cambridge has been restored. And the pump that lifts its water? It came from a bomber too.', 'A machine in Cambridge has been restored. And the pump that lifts its water? It came from a bomber too.', 0.4),
('end', 'Tomorrow: a city that sent time through pipes.', 'Tomorrow: a city that sent time through pipes.', 0.9)]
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
