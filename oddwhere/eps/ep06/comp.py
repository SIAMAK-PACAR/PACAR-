"""ep06 compositor: animation frames (fin/<scene>/), headlines that click round like clock hands and let a lime puff run through, clock-hand wipes.
comp.py s t1,t2  |  comp.py v FROM TO out.mp4"""
import cv2,numpy as np,json,sys,subprocess,os,math,random,glob
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
KIT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../kit/')
FIN=os.environ.get('FIN','fin');W,H=1080,1920;WH=(255,255,255);YEL=(255,205,40);NAVY=(30,18,92);RED=(206,20,26);COB=(8,28,140);CREAM=(255,246,230);PLUM=(34,18,104);LIME=(212,250,40);SUNY=(255,214,90);CORAL=(238,62,34)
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
def puls(fr,s,x,y,sz,t,t0=0,col=None,mx=900,run=1,per=1.15):
    """every letter clicks round into place like a clock hand, then a lime puff runs through the word and swells the letters"""
    col=col or CREAM;sz=fit(s,sz,'D',mx);f=font('D',sz);X=x-f.getlength(s)/2;L=[];n=max(1,len(s)-1);step=min(.045,.42/n)
    for i,ch in enumerate(s):
        w=f.getlength(ch)
        if ch!=' ':
            v=(t-t0-step*i)/.20
            if v>0:
                k=back(v);u=(t-t0-.55)/per;h=math.exp(-((u%1*1.5-.2-i/n)/.13)**2) if run and u>0 and u<2 else 0;L.append((ch,X+w/2,-75*(1-k),min(1,.35+.65*k)*(1+.20*h*min(1,150/sz)),h))
        X+=w
    for k in(1,0):
        for ch,cx,an,g,h in L:
            im,w=outl(ch,sz) if k else text(ch,sz,col)
            if not k and h>.03:im=im.copy();im[...,:3]=np.float32(col)*(1-h)+np.float32(LIME)*h
            H_,W_=im.shape[:2];R=int(math.hypot(H_,W_)/2*1.25)+2;px,py=40+w/2,20+sz-sz*.36;M=cv2.getRotationMatrix2D((px,py),-an,g);M[:,2]+=(R-px,R-py);r=cv2.warpAffine(im,M,(2*R,2*R),flags=cv2.INTER_LINEAR,borderValue=((*PLUM,0) if k else (*col,0)))
            if k:
                for q in range(0,int(sz*.075)+2,2):paste(fr,r,cx-R+q*.7,y-sz*.36-R+q)
            else:paste(fr,r,cx-R,y-sz*.36-R)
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
def sweep(new,old,u):
    """clock hand wipe: the new picture is uncovered clockwise, a lime hand leads"""
    a=(np.arctan2(xx-540,-(yy-1000))%(2*math.pi));q=u*2*math.pi;r=np.hypot(xx-540,yy-1000);m=np.clip((q-a)*r/2+.5,0,1)[...,None];fr=old*(1-m)+new*m
    d=(a-q);e=(np.clip(15-np.abs(d*r),0,1)*(r>0)*(np.abs(d)<1))[...,None];e2=(np.clip(23-np.abs(d*r),0,1)*(np.abs(d)<1))[...,None];fr=fr*(1-e2)+np.float32(PLUM)*e2;fr=fr*(1-e)+np.float32(LIME)*e
    k=np.clip(44-r,0,1)[...,None];return fr*(1-k)+np.float32(PLUM)*k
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
    M=np.float32([[z,0,c[0]*(1-z)],[0,z,c[1]*(1-z)+dy]]);o=cv2.warpAffine(IM[k],M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);h=int(max(0,dy))
    if h:q=np.clip((h+24-np.arange(h+24))/24,0,1)[:,None,None];o[:h+24]=o[:h+24]*(1-q)+o[:h+24].mean(1,keepdims=True)*q     # the added strip of sky: no vertical streaks
    return o
d=json.load(open('cues.json'));DUR=d['dur'];CAP=json.load(open('cap.json'));Q={c['s']:c for c in d['cues']};ORD=[c['s'] for c in d['cues']]
ST={s:(0 if i==0 else Q[s]['a']-.13) for i,s in enumerate(ORD)}
def seq(n,x,**k):
    """fractional frame number -> nearest frame"""
    return anim(n,int(x+1e-6),**k)
def interp(u,P):
    for (a,x),(b,y) in zip(P,P[1:]):
        if u<b:return x+(y-x)*cl((u-a)/(b-a))
    return P[-1][1]
WIPE=('puff','tap','grow','beer')
def scene(s,t):
    i=ORD.index(s);t0=ST[s];t1=ST[ORD[i+1]] if i+1<len(ORD) else DUR;k=cl((t-t0)/(t1-t0));u=t-t0;m=Q[s].get('m',[])
    pu=1+.05*(1-out(u/.22)) if i and s not in WIPE else 1
    B=lambda dy=80,z=1.0,c=(540,1250):seq(s,u*12,z=pu*(z+.035*k),c=c,dy=dy)
    fr=None;P=lambda x,y,sz,a,**q:puls(fr,x,540,y,sz,t,a,**q)
    if s=='hook':
        fr=B(100,1.0);S='Parisian Fields, 2018'
        if t<m[0]-.12:P('Thousands of clocks',330,100,-.9,per=.8);P('stop at once',470,130,-.6,per=.8)
        else:P('All at once.',420,150,m[0]-.05,run=0)
    elif s=='pipe':
        fr=B(115);S='Cambridge Univ. Press, Parisian Fields'
        if t<m[0]-.05:P('Broken clocks?',320,110,t0+.15,run=0);P('No.',450,120,t0+.95,run=0,col=SUNY)
        else:P('Time came',310,96,m[0]+.35);P('through a pipe',435,120,m[0]+.95)
    elif s=='puff':
        fr=B(105,1.0);S='Engineering 1881, via D. Self'
        if t<t0+2.0:P('1 puff a minute',400,120,t0+.35)
        else:P('from under the city',400,104,t0+2.1)
    elif s=='tick':
        fr=B(80,1.0);S='Popular Science Monthly, via D. Self'
        if t<m[0]-.05:P('Air fills a bellows',400,104,t0+1.2)
        elif t<m[1]-.05:P('60 teeth',430,170,m[0]+1.0)
        else:P('1 puff',325,110,m[1],run=0);P('= 1 tooth',445,110,m[2],run=0);P('= 1 minute',560,110,m[3],run=0,col=LIME)
    elif s=='street':
        fr=B(60,1.0);S='Parisian Fields, Popular Science Monthly'
        if t<t0+2.0:P('March 1880',420,140,t0+.5)
        else:P('the grand boulevards',410,100,t0+3.0,per=1)
    elif s=='tap':
        fr=B(30,1.0);S='Popular Science Monthly, via D. Self'
        if t<m[0]-.05:P('Time for rent',420,130,t0+.6)
        elif t<m[1]-.05:P('5 centimes a day',420,110,m[0]+.1)
        else:P('2nd clock: 4',420,120,m[1]+.1)
    elif s=='hotel':
        fr=B(150,1.0);S='Parisian Fields (Hotel Meurice, 1880)'
        if t<m[0]-.05:P('148 clocks',400,140,t0+1.0)
        else:P('Time = water',400,130,m[0]+.9)
    elif s=='late':
        fr=B(120,1.0);S='Cambridge University Press'
        if t<m[0]-.05:P('Air takes time',340,120,t0+.3)
        elif t<m[1]-.05:P('Near: 2 s early',340,120,m[0]+.9)
        else:P('Far: 2 s late',340,120,m[1]+.15)
    elif s=='grow':
        fr=B(110,1.0);S='Douglas Self'
        P('about 7,800',345,150,t0+1.55);P('clocks',475,110,t0+2.3)
    elif s=='flood':
        fr=B(110,1.0);S='Parisian Fields, Douglas Self'
        if t<m[0]-.05:P('January 1910',400,130,t0+.7)
        elif t<m[1]-.05:P('The Seine rose',400,120,m[0]+.15)
        elif t<m[2]-.05:P('No air.',400,160,m[1],run=0)
        else:P('No minutes.',400,140,m[2],run=0)
    elif s=='alone':
        fr=B(50,1.0);S='Parisian Fields, Douglas Self'
        if t<m[0]-.05:P('It ran again',400,130,t0+.2)
        elif t<m[1]-.05:P('Clocks learned',310,104,m[0]+.1,run=0);P('to do it alone',430,110,m[0]+1.3)
        else:P('1927: the end',400,130,m[1]+.2,run=0)
    elif s=='beer':
        fr=B(40,1.0);S='Douglas Self, Wikipedia'
        if t<m[0]-.05:P('But the air',320,110,t0+.1);P('kept flowing',450,120,t0+.45)
        elif t<m[1]-.05:P('It pumped beer',410,120,m[0]+.35)
        elif t<m[2]-.05:P('and ice cream',410,120,m[1]+.3)
        else:P('until 1994',420,150,m[2]+.5)
    else:
        fr=B(30,1.0);S='';P('Tomorrow: a battery',310,80,t0,run=0);P("that is full",415,90,t0+.9,run=0);P("when it's empty",530,110,t0+1.45)
        if u>1.95:plate(fr,'Follow Oddwhere',540,1330,62,bg=CORAL,sc=back((u-1.95)/.28))
    src='3D illustration.'+(' Source: '+S if S else '');plate(fr,src,60+(font('F',28).getlength(src)+25)/2,178,28,bg=PLUM,k='F');return fr
def frame(t):
    s=[k for k in ORD if t>=ST[k]][-1];fr=scene(s,t);u=(t-ST[s])/.42
    if s in WIPE and u<1:fr=sweep(fr,scene(ORD[ORD.index(s)-1],ST[s]-.001),u*u*(3-2*u))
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
