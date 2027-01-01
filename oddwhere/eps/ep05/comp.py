"""ep05 compositor: animation frames (fin/<scene>/), headlines whose letters are tanks that fill with pink water, pink wave between some scenes.
comp.py s t1,t2  |  comp.py v FROM TO out.mp4"""
import cv2,numpy as np,json,sys,subprocess,os,math,random,glob
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
KIT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../kit/')
FIN=os.environ.get('FIN','fin');W,H=1080,1920;WH=(255,255,255);YEL=(255,205,40);NAVY=(30,18,92);RED=(206,20,26);COB=(8,28,140);CREAM=(255,246,230);PLUM=(30,18,92);SUNY=(255,206,58);MAG=(232,16,116)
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
def liquid(fr,s,x,y,sz,t,t0=0,mx=900,full=None,dur=.9,sc=None):
    """cream letters with an ink edge; pink water rises inside them from t0 and keeps sloshing"""
    k=back((t-t0+.12)/.26) if sc is None else sc
    if k<=.03:return
    sz=fit(s,sz,'D',mx);key=('lq',s,sz);full=full or (.62 if sz>135 else .46)
    if key not in TC:
        f=font('D',sz);w=int(f.getlength(s));S=(w+100,int(sz*1.45)+70);p=(50,35+sz)
        o=Image.new('L',S,0);ImageDraw.Draw(o).text(p,s,font=f,fill=255,anchor='ls',stroke_width=max(6,int(sz*.075)),stroke_fill=255);o=np.array(o).astype(np.float32)
        q=np.roll(o,int(sz*.05),0);q[:int(sz*.05)]=0;o=np.maximum(o,q);i=Image.new('L',S,0);ImageDraw.Draw(i).text(p,s,font=f,fill=255,anchor='ls');TC[key]=(o,np.array(i).astype(np.float32)/255)
    o,i=TC[key];h,w=o.shape;u=out((t-t0)/dur);lv=(35+sz)-sz*.78*full*u;X=np.arange(w);am=sz*.028*(1+2.2*(1-u))
    ed=lv+am*np.sin(X*.030+t*6.5)+am*.6*np.sin(X*.071-t*9);Y=np.arange(h)[:,None];m=np.clip(Y-ed[None]+.5,0,1)*(u>0);hi=np.clip(1-abs(Y-ed[None]-sz*.03)/(sz*.028),0,1)*(u>0)
    c=np.float32(CREAM)*(1-m[...,None])+np.float32((240,22,122))*m[...,None];c=c*(1-hi[...,None]*.75)+np.float32((255,170,205))*hi[...,None]*.75
    im=np.dstack([np.float32(PLUM)*(1-i[...,None])+c*i[...,None],o])
    if abs(k-1)>.004:im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_LINEAR)
    paste(fr,im,x-im.shape[1]/2,y-(35+sz)*k-sz*.36*(1-k))
def wave(fr,t,tb,d=.30):
    """a pink wave crosses the screen upwards around time tb"""
    u=(t-tb)/d
    if not -1<u<1.15:return
    X=np.arange(W);w=46*np.sin(X*.0075+t*9)+22*np.sin(X*.019-t*13);hi=H+80-(H+240)*out((u+1)/1.0)+w;lo=H+80-(H+240)*(cl(u/1.1)**1.6)+w*1.2
    Y=np.arange(H)[:,None];m=(np.clip(Y-hi[None]+.5,0,1)*np.clip(lo[None]-Y+.5,0,1))[...,None];e=(np.clip(1-abs(Y-hi[None]-16)/12,0,1)*(Y<lo[None]))[...,None]
    c=np.float32((236,20,118))*(1-.18*(Y/H)[...,None]);fr[:]=fr*(1-m)+c*m;fr[:]=fr*(1-e*.8)+np.float32((255,175,210))*e*.8
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);IM={}
def still(n):
    if n not in IM:
        im=cv2.imread(FIN+f'/{n}.png')[...,::-1].astype(np.float32);d=cv2.imread(FIN+f'/{n}_d.png',-1).astype(np.float32);d=d[...,0] if d.ndim==3 else d
        d=cv2.resize(d/65535,(W,H));d=np.minimum(cv2.GaussianBlur(cv2.dilate(d,np.ones((13,13))),(0,0),16),.42);IM[n]=(im,d)
        if len(IM)>12:IM.pop(next(iter(IM)))
    return IM[n]
def cam(n,e,sx=(0,0),z=(1.04,1.10),c=(540,1050),flat=0,dep=None):
    im,d=still(n);d=still(dep)[1] if dep else d;X=(sx[0]+(sx[1]-sx[0])*e)/.3;Z=z[0]+(z[1]-z[0])*e;q=1/(Z+(Z-1)*(0 if flat else .7)*(d-.12))
    return cv2.remap(im,c[0]+(xx-c[0])*q-X*d,c[1]+(yy-c[1])*q,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
NF={}
def anim(n,i,z=1.0,c=(540,1050),loop=0,dy=0):
    if n not in NF:NF[n]=len(glob.glob(FIN+f'/{n}/[0-9]*.png'))
    N=NF[n];i=int(i)
    if loop==1:i%=N
    elif loop==2:i%=2*N-2;i=min(i,2*N-2-i)     # there and back
    i=max(0,min(N-1,i));k=(n,i)
    if k not in IM:
        a=cv2.resize(cv2.imread(FIN+f'/{n}/{i:03d}.png')[...,::-1],(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32);IM[k]=np.clip(a+.5*(a-cv2.GaussianBlur(a,(0,0),2.2)),0,255)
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
WIPE=('what','garage','cam')
def frame(t):
    s=[k for k in ORD if t>=ST[k]][-1];i=ORD.index(s);t0=ST[s];t1=ST[ORD[i+1]] if i+1<len(ORD) else DUR;k=cl((t-t0)/(t1-t0));u=t-t0;m=Q[s].get('m',[])
    pop=lambda a:back((t-a)/.28);S='';pu=1+.05*(1-out(u/.22)) if i and s not in WIPE else 1;C0=(540,1250)
    def Tn(x,y,sz,col=CREAM,sc=1):
        if sc>.02:T(fr,x,540,y,sz,col,al='c',sh=PLUM,sc=sc)
    B=lambda dy=80,z=1.02,**q:seq(s,u*12,z=pu*(z+.035*k),c=C0,dy=dy,**q)
    L=lambda x,y,sz,a,**q:liquid(fr,x,540,y,sz,t,a,**q)
    if s=='hook':
        fr=B(95,1.03,loop=1);Tn('This computer',310,104);L('leaked',500,200,-.45,full=.66);S='Cabinet magazine, issue 47'
    elif s=='what':
        fr=B(95,1.0)
        if t<t0+2.35:L('A wall of water',400,120,t0+.3)
        else:Tn('about',290,84);L('2 metres tall',430,130,t0+2.45)
        S='Wikipedia, Cabinet issue 47'
    elif s=='money':
        fr=B(165,1.0);Tn('Every drop',285,92);L('= money',425,150,t0+.9);S='Cabinet, issue 47'
    elif s=='flow':
        fr=B(95,1.0)
        if t<m[0]-.05:Tn('It falls',400,120)
        elif t<m[1]-.05:L('Taxes out',420,140,m[0]+.1)
        elif t<m[2]-.05:L('Savings out',420,130,m[1]+.1,dur=.7)
        else:L('Pumped back up',410,120,m[2]+.1,full=.72,dur=1.1)
        S='Cabinet, issue 47'
    elif s=='valve':
        fr=B(95,1.0)
        if t<m[0]-.05:Tn('Raise taxes?',400,120)
        else:Tn('Turn a valve,',300,96);L('change a country',430,110,m[0]+.9)
        S='Cabinet, issue 47'
    elif s=='garage':
        fr=B(125,1.0)
        if t<t0+2.0:Tn('Bill Phillips,',320,110);Tn('New Zealand',440,96,SUNY,sc=pop(t0+.95))
        elif t<m[0]-.05:Tn('built the first one in',300,80);L('a London garage',430,110,t0+2.2)
        elif t<m[1]-.05:L('1949',450,220,m[0]+.1,dur=.8)
        else:Tn('He had studied',300,92);L('sociology',450,160,m[1]+.5,dur=.6)
        S='Tim Harford, LSE history blog'
    elif s=='plane':
        fr=B(110,1.02);Tn('The pump:',300,96);L('from a bomber',440,120,t0+.75,dur=.6);S='University of Cambridge, T. Harford'
    elif s=='clog':
        fr=B(60,1.0)
        if t<m[0]-.05:Tn('He could build',330,100);Tn('from anything',445,100,SUNY,sc=pop(t0+.5)) if 0 else None
        elif t<m[0]+1.15:Tn('Prisoner of war',400,110)
        else:Tn('he built a tiny',300,88);L('hidden radio',440,140,m[0]+1.9)
        if t<m[0]-.05:Tn('with what he had',445,92,SUNY,sc=pop(t0+.5))
        S='Reserve Bank of New Zealand'
    elif s=='laugh':
        fr=B(120,1.0)
        if t<m[0]-.05:
            (Tn('He showed it to',300,92),Tn('the professors',420,110,SUNY,sc=pop(t0+1.3))) if t<t0+2.3 else (Tn('Some came',290,92),Tn('to laugh',440,150,SUNY,sc=pop(t0+2.5)))
        else:L('Nobody laughed',400,120,m[0]+.05,dur=.6)
        S='Cabinet, issue 47'
    elif s=='many':
        fr=B(110,1.0)
        if t<m[0]-.05:L('About 14',400,170,t0+.25,dur=.7);Tn('were built',500,84,sc=pop(t0+.8))
        else:L('Harvard got one',420,120,m[0]+.1,dur=.6)
        S='Reserve Bank of NZ, Cabinet'
    elif s=='game':
        fr=B(110,1.0)
        if t<m[0]-.05:Tn('A classroom',320,100);L('game',480,180,t0+.9,dur=.7)
        elif t<m[1]-.05:Tn('Student 1:',310,92);L('taxes',470,180,m[0]+.4,dur=.7)
        elif t<m[2]-.05:Tn('Student 2:',310,92);L('the bank',470,160,m[1]+.3,dur=.6)
        elif t<m[3]-.05:Tn('Same goal,',330,110);Tn('no planning together',455,90,SUNY,sc=pop(m[2]+1.0))
        elif t<m[3]+1.0:Tn('How did it end?',400,104)
        else:L('Disaster',450,180,m[3]+1.35,full=.8,dur=1.0)
        S='Cabinet, issue 47'
    elif s=='cam':
        fr=B(100,1.0)
        if t<m[0]-.05:Tn('Cambridge, UK',310,104);Tn('restored',440,120,SUNY,sc=pop(t0+1.6))
        elif t<m[1]-.05:Tn('And the pump?',400,110)
        else:L('From a bomber',410,120,m[1]+.1,dur=.7)
        S='University of Cambridge'
    else:
        fr=B(130,1.0);Tn('Tomorrow: a city that',285,80);Tn('sent time through',380,80,sc=pop(t0+.9));L('pipes',545,170,t0+1.4,dur=.7)
        if u>1.9:plate(fr,'Follow Oddwhere',540,1330,62,bg=MAG,sc=pop(t0+1.9))
    src='3D illustration.'+(' Source: '+S if S else '')
    plate(fr,src,60+(font('F',28).getlength(src)+25)/2,178,28,bg=PLUM,k='F')
    for x in WIPE:wave(fr,t,ST[x])
    q=next((c for c in CAP if c['a']<=t<c['b']),None)
    if q:plate(fr,q['s'],510,1470,60,bg=PLUM,col=CREAM,k='F',mx=860)
    return np.clip(fr,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='s':
        for i,t in enumerate(map(float,sys.argv[2].split(','))):cv2.imwrite(f'c{i:02d}.jpg',frame(t)[...,::-1])
    else:
        a,e,o=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        f=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-crf','18','-preset','medium','-profile:v','high','-level','4.0','-g','60','-maxrate','12M','-bufsize','16M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','t_'+o],stdin=subprocess.PIPE)
        for n in range(a,e):f.stdin.write(frame(n/30).tobytes())
        f.stdin.close();assert f.wait()==0;os.rename('t_'+o,o)
