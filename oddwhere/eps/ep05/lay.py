# layout test: renders only the frames needed for the times given, in low quality, and composes them. lay.py t1,t2,...
import os,sys,subprocess,collections
os.environ['FIN']='pv'
import comp as c,cv2
N=dict(hook=36,laugh=61,game=125,what=47,money=29,many=34,end=41,clog=75,garage=89,flow=70,cam=73,valve=49,plane=24)
T=[float(x) for x in sys.argv[1].split(',')];need=collections.defaultdict(set)
for t in T:
    s=[k for k in c.ORD if t>=c.ST[k]][-1];i=int((t-c.ST[s])*12+1e-6);need[s].add(i%36 if s=='hook' else min(N[s]-1,i))
for s,f in need.items():
    f=[x for x in f if not os.path.exists(f'pv/{s}/{x:03d}.png')]
    if f:subprocess.run(['python3','film.py','26','4','pv/'+s,s,str(N[s])],env=dict(os.environ,TH='2',ONLY=','.join(map(str,f))),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
c.NF.update(N)
for i,t in enumerate(T):cv2.imwrite(f'c{i:02d}.jpg',c.frame(t)[...,::-1])
