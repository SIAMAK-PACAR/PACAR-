"""Run in eps/epNN after voice.py. captions.json (one list of short chunks per line) -> build/cues.json, snapped to pauses."""
import json,numpy as np,soundfile as sf
x,sr=sf.read('build/voice.wav');L=json.load(open('build/timing.json'))['lines'];CP=json.load(open('captions.json'));assert len(L)==len(CP)
h=int(.01*sr);e=np.array([np.sqrt((x[i:i+3*h]**2).mean()) for i in range(0,len(x)-3*h,h)]);e=np.convolve(e,np.ones(5)/5,'same');out=[]
for l,c in zip(L,CP):
    w=[len(q)+3+(6 if q and q[-1] in '،:!؟…' else 0) for q in c];a=l['start'];row=[]
    for q,n in zip(c,w):
        t=a
        if row:
            p=np.arange(int((a-.4)*100),int((a+.4)*100));t=(p[np.argmin(e[p]+.02*abs(p/100-a))]+2)/100
        row.append([round(float(t),2),q]);a+=n/sum(w)*(l['end']-l['start'])
    out.append(row)
# optional cues_fix.json {"line":{"chunk":seconds since that line starts}} for places where the snap is wrong
import os
if os.path.exists('cues_fix.json'):
    for i,m in json.load(open('cues_fix.json')).items():
        for j,v in m.items(): out[int(i)][int(j)][0]=round(L[int(i)]['start']+v,2)
json.dump(out,open('build/cues.json','w'),ensure_ascii=False)
