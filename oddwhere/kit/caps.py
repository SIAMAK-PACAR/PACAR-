"""cues.json -> cap.json (on-screen caption chunks). Run inside eps/epNN after say.py."""
import json,re,math
CAP=[]
for q in json.load(open('cues.json'))['cues']:
    SE=re.split(r'(?<=[.?]) ',q['c']);M=q.get('m') or []
    # sentence starts measured in say.py keep the caption with the voice; otherwise spread over the cue
    T=[q['a']]+[x-.04 for x in M]+[q['b']] if len(M)==len(SE)-1 else None
    if not T:
        tot=sum(len(z)+2 for z in SE);T=[q['a']]
        for z in SE:T.append(T[-1]+(q['b']-q['a'])*(len(z)+2)/tot)
    for se,t,e in zip(SE,T,T[1:]):
        ch=[];n=math.ceil(len(se)/29);l='';done=0;seN=0
        for z in se.split(' '):
            L=(l+' '+z).strip()
            if l and seN<n-1 and len(L)>(len(se)-done)/(n-seN)+3:ch.append(l);done+=len(l)+1;seN+=1;l=z
            else:l=L
        ch.append(l);tot=sum(len(z)+2 for z in ch);D=e-t
        for z in ch:d=D*(len(z)+2)/tot;CAP.append(dict(a=t,b=t+d,s=z));t+=d
    CAP[-1]['b']+=.12
json.dump(CAP,open('cap.json','w'));f=lambda t:'%02d:%02d:%06.3f'%(t//3600,t%3600//60,t%60)
open('captions.srt','w').write('\n'.join(f"{i+1}\n{f(c['a']).replace('.',',')} --> {f(c['b']).replace('.',',')}\n{c['s']}\n" for i,c in enumerate(CAP)))
