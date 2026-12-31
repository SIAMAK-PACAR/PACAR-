"""ep04 compositor: animation frames (fin/<scene>/), headlines whose letters fill with air and breathe.
comp.py s t1,t2  |  comp.py v FROM TO out.mp4"""
import cv2,numpy as np,json,sys,subprocess,os,math,random,glob
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
KIT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../kit/')
W,H=1080,1920;WH=(255,255,255);YEL=(255,205,40);NAVY=(74,8,52);RED=(206,20,26);COB=(8,28,140);CREAM=(255,244,220);PLUM=(74,8,52);SUNY=(255,214,66);MAG=(226,18,104)
cl=lambda v:max(0,min(1,v));out=lambda v:1-(1-cl(v))**3
def back(v):v=cl(v);return 0 if v<=0 else 1+2.2*(v-1)**3+1.2*(v-1)**2
FC={};TC={}
def font(k,s):
    if (k,s) not in FC:
        f=ImageFont.truetype(KIT+k+'.ttf',s)
        if k=='F':f.set_variation_by_axes([700])
        FC[k,s]=f
    return FC[k,s]
def fit(s,sz,k,mx):
    w=font(k,sz).getlength(s);return int(sz*mx/w) if w>mx else sz
def text(s,sz,col,k='D',sh=None):
    key=(s,sz,col,k,sh)
    if key not in TC:
        f=font(k,sz);w=f.getlength(s);im=Image.new('RGBA',(int(w)+80,int(sz*1.5)+40),(*(sh or col),0))
        if sh:
            ImageDraw.Draw(im).text((40,20+sz),s,font=f,fill=(*sh,170),anchor='ls');a=np.array(im);a[...,:3]=sh;a[...,3]=cv2.GaussianBlur(a[...,3],(0,0),11);im=Image.fromarray(a);ImageDraw.Draw(im).text((40,20+sz),s,font=f,fill=(*sh,255),anchor='ls',stroke_width=max(3,int(sz*.05)),stroke_fill=(*sh,255))
        l=Image.new('RGBA',im.size,(*col,0));ImageDraw.Draw(l).text((40,20+sz),s,font=f,fill=(*col,255),anchor='ls');im.alpha_composite(l);TC[key]=(np.array(im).astype(np.float32),w)
    return TC[key]
def paste(fr,a,x,y,al=1):
    x,y=int(round(x)),int(round(y));h,w=a.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h)
    if x1<=x0 or y1<=y0:return
    s=a[y0-y:y1-y,x0-x:x1-x];A=s[...,3:]/255*al;fr[y0:y1,x0:x1]=fr[y0:y1,x0:x1]*(1-A)+s[...,:3]*A
def T(fr,s,x,y,sz,col=WH,k='D',al='l',mx=900,sc=1,sh=NAVY,a=1):
    if sc<=.02:return
    sz=fit(s,sz,k,mx);im,w=text(s,sz,col,k,sh if col!=NAVY else None)
    if sc!=1:im=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_LINEAR)
    paste(fr,im,x-40*sc-(w*sc/2 if al=='c' else 0),y-(20+sz)*sc,a)
def outl(c,sz):
    k=('ol',c,sz)
    if k not in TC:
        f=font('D',sz);w=f.getlength(c);im=Image.new('RGBA',(int(w)+80,int(sz*1.5)+40),(*PLUM,0));ImageDraw.Draw(im).text((40,20+sz),c,font=f,fill=(*PLUM,255),anchor='ls',stroke_width=max(3,int(sz*.035)),stroke_fill=(*PLUM,255));TC[k]=(np.array(im).astype(np.float32),w)
    return TC[k]
def puffs(fr,s,x,y,sz,col,t,t0=0,mx=900,slow=1,br=.035):
    """letters fill up with air one after the other, a little too much, then breathe together; plum side makes them solid"""
    sz=fit(s,sz,'D',mx);f=font('D',sz);X=x-f.getlength(s)/2;br*=min(1,130/sz)
    L=[]
    for i,c in enumerate(s):
        w=f.getlength(c)
        if c!=' ':
            g=back((t-t0-.05*i*slow)/(.34*slow))
            if g>.03:L.append((c,X+w/2,g*(1+br*math.sin(t*4.2+i*.35))))
        X+=w
    for k in(1,0):
        for c,cx,g in L:
            im,w=(outl(c,sz) if k else text(c,sz,col));h=max(2,int(im.shape[0]*g));ww=max(2,int(im.shape[1]*g));r=cv2.resize(im,(ww,h),interpolation=cv2.INTER_AREA if g<1 else cv2.INTER_LINEAR);px=cx-(40+w/2)*g;py=y-sz*.36-(20+sz-sz*.36)*g
            if k:
                for q in range(0,int(sz*.075)+2,2):paste(fr,r,px+q*.7,py+q)
            else:paste(fr,r,px,py)
def plate(fr,s,cx,y,sz,bg=RED,col=WH,sc=1,rot=0,k='D',mx=860):
    if sc<=.02:return
    sz=fit(s,sz,k,mx);key=('pl',s,sz,bg,col,k,rot)
    if key not in TC:
        f=font(k,sz);w=int(f.getlength(s))+int(sz*.9);h=int(sz*1.55);im=Image.new('RGBA',(w+80,h+80),(*NAVY,0));ImageDraw.Draw(im).rounded_rectangle((40,48,40+w,48+h),sz*.28,fill=(*NAVY,120));im=Image.fromarray(np.dstack([np.array(im)[...,:3],cv2.GaussianBlur(np.array(im)[...,3],(0,0),10)]))
        l=Image.new('RGBA',im.size,(*bg,0));d=ImageDraw.Draw(l);d.rounded_rectangle((40,40,40+w,40+h),sz*.28,fill=(*bg,255));d.text((40+w/2,40+h/2),s,font=f,fill=(*col,255),anchor='mm');im.alpha_composite(l)
        if rot:im=im.rotate(rot,Image.BICUBIC,expand=True)
        TC[key]=np.array(im).astype(np.float32)
    im=TC[key]
    if sc!=1:im=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_LINEAR)
    paste(fr,im,cx-im.shape[1]/2,y-im.shape[0]/2)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);IM={}
def still(n):
    if n not in IM:
        im=cv2.imread(f'fin/{n}.png')[...,::-1].astype(np.float32);d=cv2.imread(f'fin/{n}_d.png',-1).astype(np.float32);d=d[...,0] if d.ndim==3 else d
        d=cv2.resize(d/65535,(W,H));d=np.minimum(cv2.GaussianBlur(cv2.dilate(d,np.ones((13,13))),(0,0),16),.42);IM[n]=(im,d)
        if len(IM)>12:IM.pop(next(iter(IM)))
    return IM[n]
def cam(n,e,sx=(0,0),z=(1.04,1.10),c=(540,1050),flat=0,dep=None):
    im,d=still(n);d=still(dep)[1] if dep else d;X=(sx[0]+(sx[1]-sx[0])*e)/.3;Z=z[0]+(z[1]-z[0])*e;q=1/(Z+(Z-1)*(0 if flat else .7)*(d-.12))
    return cv2.remap(im,c[0]+(xx-c[0])*q-X*d,c[1]+(yy-c[1])*q,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
NF={}
def anim(n,i,z=1.0,c=(540,1050),loop=0,dy=0):
    if n not in NF:NF[n]=len(glob.glob(f'fin/{n}/[0-9]*.png'))
    N=NF[n];i=int(i)
    if loop==1:i%=N
    elif loop==2:i%=2*N-2;i=min(i,2*N-2-i)     # there and back
    i=max(0,min(N-1,i));k=(n,i)
    if k not in IM:
        a=cv2.resize(cv2.imread(f'fin/{n}/{i:03d}.png')[...,::-1],(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32);IM[k]=np.clip(a+.5*(a-cv2.GaussianBlur(a,(0,0),2.2)),0,255)
        if len(IM)>12:IM.pop(next(iter(IM)))
    if z==1 and not dy:return IM[k].copy()
    M=np.float32([[z,0,c[0]*(1-z)],[0,z,c[1]*(1-z)+dy]]);return cv2.warpAffine(IM[k],M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
d=json.load(open('cues.json'));DUR=d['dur'];CAP=json.load(open('cap.json'));Q={c['s']:c for c in d['cues']};ORD=[c['s'] for c in d['cues']]
ST={s:(0 if i==0 else Q[s]['a']-.13) for i,s in enumerate(ORD)}
def seq(n,x,**k):
    """fractional frame number -> nearest frame"""
    return anim(n,int(x+1e-6),**k)
def interp(u,P):
    for (a,x),(b,y) in zip(P,P[1:]):
        if u<b:return x+(y-x)*cl((u-a)/(b-a))
    return P[-1][1]
def frame(t):
    s=[k for k in ORD if t>=ST[k]][-1];i=ORD.index(s);t0=ST[s];t1=ST[ORD[i+1]] if i+1<len(ORD) else DUR;k=cl((t-t0)/(t1-t0));u=t-t0;m=Q[s].get('m',[])
    pop=lambda a:back((t-a)/.28);S='';pu=1+.05*(1-out(u/.22)) if i else 1;C0=(540,1250)
    def Tn(x,y,sz,col=CREAM,t0=0,sc=1):
        if sc>.02:T(fr,x,540,y,sz,col,al='c',sh=PLUM,sc=sc)
    if s=='hook':
        fr=seq('hook',u*12,z=1.04+.05*k,c=C0,loop=1,dy=70)
        if t<m[0]-.1:Tn('Nobody winds it',285,92);puffs(fr,'since 1864',540,455,160,SUNY,t,-1)
        else:Tn('still going in',290,88);puffs(fr,'2023',540,478,210,CREAM,t,m[0]+.1)
        S='1News, 2023'
    elif s=='where':
        fr=seq('where',u*11,z=pu*(1+.05*k),c=C0,dy=60);puffs(fr,'New Zealand',540,320,120,CREAM,t,t0+.9)
        if t>t0+2.3:plate(fr,'3rd floor',780,590,64,bg=MAG,sc=pop(t0+2.3),rot=-4)
        S='University of Otago, physics news'
    elif s=='no':
        fr=seq('no',u*12,z=pu*1.03,c=C0,dy=70)
        a='No battery' if t<m[0]-.05 else 'No plug' if t<m[1]-.05 else 'No one winding';puffs(fr,a,540,400,150,CREAM,t,(t0-.1 if t<m[0]-.05 else m[0]-.1 if t<m[1]-.05 else m[1]-.1),slow=.6);S='1News, 2023'
    elif s=='push':
        fr=seq('push',u*12,z=pu*(1.0+.03*k),c=C0,dy=110)
        if t<m[0]-.05:Tn('What pushes the hands?',330,84)
        else:puffs(fr,'The weather',540,360,140,SUNY,t,m[0]-.05,slow=.7)
        S='1News, 2023'
    elif s=='warm':
        w=ST['warm'];fr=seq('warm',interp(u,[(0,3),(m[0]-w,12),(m[0]-w+1.9,27),(m[1]-w,34),(m[1]-w+1.9,68),(t1-w,76)]),z=pu*1.04,c=C0,dy=70)
        if t<m[0]-.05:Tn('A sealed box of air',330,96)
        elif t<m[1]-.05:Tn('Warm day:',300,84);puffs(fr,'it swells',540,470,155,SUNY,t,m[0]+.9)
        else:Tn('Cool night:',300,84);puffs(fr,'it shrinks',540,430,110,CREAM,t,m[1]+.9)
        S='Atlas Obscura'
    elif s=='lift':
        w=ST['lift'];fr=seq('lift',interp(u,[(0,0),(m[0]-w-.05,19),(m[0]-w+.35,21),(t1-w,49)]),z=pu*1.03,c=C0,dy=80)
        if t<m[0]-.05:puffs(fr,'Air lifts',540,360,160,CREAM,t,t0+.1)
        else:puffs(fr,'Weight sinks',540,360,130,CREAM,t,m[0]-.05,slow=.8)
        S='Atlas Obscura'
    elif s=='four':
        w=ST['four'];fr=seq('four',interp(u,[(0,2),(m[0]-w,16),(m[0]-w+2.6,43),(t1-w,55)]),z=pu*1.02,c=C0,dy=95)
        if t<m[0]-.05:Tn('How much change?',330,104)
        else:puffs(fr,'About 4 °C',540,330,150,SUNY,t,m[0]+1.9);Tn('of change a day',455,84,sc=pop(m[0]+2.9))
        S='Prof. Craig Rodger, 1News, 2023'
    elif s=='loaf':
        fr=seq('loaf',u*11,z=pu*1.03,c=C0,dy=70);Tn('= 1 loaf of bread,',330,92,sc=pop(t0+1.0));puffs(fr,'1 inch up',540,475,150,CREAM,t,t0+2.5);S='Atlas Obscura (1 lb, 1 inch)'
    elif s=='man':
        fr=seq('man',u*12 if u<6.9 else 83,z=pu*(1.03+.05*k),c=C0,dy=70)
        if t<t0+3.6:Tn('built by',285,80);puffs(fr,'Arthur Beverly',540,410,112,CREAM,t,t0+1.0,slow=.6)
        elif t<m[0]-.05:Tn('shown to the public',285,80);puffs(fr,'1865',540,450,180,SUNY,t,t0+4.3)
        else:Tn('left to the university',360,84)
        S='University of Otago'
    elif s=='wheel':
        fr=seq('wheel',u*11,z=pu*1.03,c=C0,dy=70)
        if t<m[0]-.05:Tn('Perpetual motion?',370,104)
        else:puffs(fr,'No.',540,440,230,SUNY,t,m[0]-.05)
        S='Atlas Obscura'
    elif s=='move':
        fr=seq('move',u*11.4,z=1.03,c=C0,dy=70);w=m[0]
        if t<w-.05:puffs(fr,'It has stopped',540,380,120,CREAM,t,t0+.1,slow=.6)
        else:
            Tn('cleaning',300,92,sc=pop(w));Tn('repairs',405,92,sc=pop(w+.75));Tn('moving day',510,92,SUNY,sc=pop(w+1.7))
        S='Atlas Obscura, Wikipedia'
    elif s=='calm':
        fr=seq('calm',u*11,z=1.03+.05*k,c=C0,dy=80)
        if t<t0+1.9:Tn('The strangest one:',360,96)
        elif t<m[0]-.05:puffs(fr,'Calm weather',540,340,130,CREAM,t,t0+2.0);Tn('stops it too',460,84,sc=pop(t0+2.6))
        else:Tn('No change,',290,92);puffs(fr,'no push',540,440,150,SUNY,t,m[0]+1.9,br=0)
        S='Atlas Obscura, Wikipedia'
    elif s=='wake':
        fr=seq('wake',u*12.3,z=1.08,c=C0,dy=80);puffs(fr,'It starts again',540,390,120,SUNY,t,t0+1.0,slow=.7);S='Wikipedia'
    else:
        fr=seq('end',u*12,z=pu*1.03,c=C0,dy=70);Tn('Tomorrow: a computer',285,80);puffs(fr,'run by water',540,430,125,SUNY,t,t0+1.0,slow=.7)
        if u>1.4:plate(fr,'Follow Oddwhere',540,585,62,bg=MAG,sc=pop(t0+1.4))
    src='3D illustration.'+(' Source: '+S if S else '')
    plate(fr,src,60+(font('F',28).getlength(src)+25)/2,178,28,bg=PLUM,k='F')
    q=next((c for c in CAP if c['a']<=t<c['b']),None)
    if q:plate(fr,q['s'],510,1470,60,bg=CREAM,col=PLUM,k='F',mx=860)
    return np.clip(fr,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='s':
        for i,t in enumerate(map(float,sys.argv[2].split(','))):cv2.imwrite(f'c{i:02d}.jpg',frame(t)[...,::-1])
    else:
        a,e,o=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        f=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-crf','18','-preset','medium','-profile:v','high','-level','4.0','-g','60','-maxrate','12M','-bufsize','16M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','t_'+o],stdin=subprocess.PIPE)
        for n in range(a,e):f.stdin.write(frame(n/30).tobytes())
        f.stdin.close();assert f.wait()==0;os.rename('t_'+o,o)
