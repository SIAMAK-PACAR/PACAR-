"""ep02 compositor: real animation frames (fin/<scene>/) + parallax stills, falling snow, hopping headlines.
comp.py s t1,t2  |  comp.py v FROM TO out.mp4"""
import cv2,numpy as np,json,sys,subprocess,os,math,random,glob
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
KIT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../kit/')
W,H=1080,1920;WH=(255,255,255);YEL=(255,205,40);NAVY=(10,26,66);RED=(196,18,26)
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
            ImageDraw.Draw(im).text((40,20+sz),s,font=f,fill=(*sh,170),anchor='ls');a=np.array(im);a[...,:3]=sh;a[...,3]=cv2.GaussianBlur(a[...,3],(0,0),11);im=Image.fromarray(a)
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
def hop(fr,s,x,y,sz,col,t,al='l',mx=900,amp=.16,per=.525,sh=NAVY):
    """letters step up and down in turn, like the robots"""
    sz=fit(s,sz,'D',mx);f=font('D',sz);X=x-(f.getlength(s)/2 if al=='c' else 0)
    for i,c in enumerate(s):
        dy=amp*sz*max(0,math.sin((t/per+(i%2))*math.pi))
        if c!=' ':paste(fr,text(c,sz,col,'D',sh if col!=NAVY else None)[0],X-40,y-20-sz-dy)
        X+=f.getlength(c)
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
def grade(n,a):
    if n not in('army','map','turn','legs'):return a
    v=a/255;v=np.clip(v*1.10,0,1.1);v=v+.10*v*(1-np.minimum(v,1))*(2*v-1)*2;return np.clip(v*255,0,250)   # snow-only shots: whiter snow
def anim(n,i,z=1.0,c=(540,1050),loop=False):
    if n not in NF:NF[n]=len(glob.glob(f'fin/{n}/[0-9]*.png'))
    i=int(i)%NF[n] if loop else max(0,min(NF[n]-1,int(i)));k=(n,i)
    if k not in IM:
        a=cv2.resize(cv2.imread(f'fin/{n}/{i:03d}.png')[...,::-1],(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32);IM[k]=grade(n,np.clip(a+.55*(a-cv2.GaussianBlur(a,(0,0),2.2)),0,255))
        if len(IM)>12:IM.pop(next(iter(IM)))
    if z==1:return IM[k].copy()
    M=np.float32([[z,0,c[0]*(1-z)],[0,z,c[1]*(1-z)]]);return cv2.warpAffine(IM[k],M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
FL=[(random.Random(i).random(),random.Random(i+500).random(),random.Random(i+900).random()) for i in range(70)];FS={}
def snow(fr,t,a=1):
    for i,(u,v,w) in enumerate(FL):
        r=2.2+6.5*w**3;q=int(r*2)
        if q not in FS:
            n=q*3+6;m=np.zeros((n,n),np.float32);cv2.circle(m,(n//2,n//2),max(1,q//2),1,-1);m=cv2.GaussianBlur(m,(0,0),.9+q*.13);FS[q]=np.dstack([np.full((n,n,3),255,np.float32),m*255])
        y=((v+t*(.045+.10*w))%1.05)*H-20;x=(u*W+45*math.sin(t*.9+i)+t*18*(w-.3))%W;paste(fr,FS[q],x-FS[q].shape[1]/2,y,a*(.55+.35*w))
# projection for the labels in 'legs' (same camera as film.py)
def proj(P,C=(.35,-10.8,1.9),G=(0,.6,1.42),lens=44):
    C=np.array(C);f=np.array(G)-C;f/=np.linalg.norm(f);r=np.cross(f,(0,0,1));r/=np.linalg.norm(r);u=np.cross(r,f);v=np.array(P)-C;k=lens/36*H/v.dot(f);return 540+v.dot(r)*k,960-v.dot(u)*k
d=json.load(open('cues.json'));DUR=d['dur'];CAP=json.load(open('cap.json'));Q={c['s']:c for c in d['cues']};ORD=[c['s'] for c in d['cues']]
ST={s:(0 if i==0 else Q[s]['a']-.13) for i,s in enumerate(ORD)}
def frame(t):
    s=[k for k in ORD if t>=ST[k]][-1];i=ORD.index(s);t0=ST[s];t1=ST[ORD[i+1]] if i+1<len(ORD) else DUR;k=cl((t-t0)/(t1-t0));u=t-t0;m=Q[s].get('m',[])
    lin=lambda a,b:cl((t-a)/(b-a));pop=lambda a:back((t-a)/.28);dark=0;S='';punch=1+.05*(1-out(u/.22)) if i else 1
    if s=='walk':
        fr=anim('walk',u*15,punch);T(fr,'These houses',540,300,96,al='c');hop(fr,'walked.',540,500,190,YEL,t,'c');S='China Daily, 2025'
    elif s=='gate':
        fr=cam('gate',k,(-18,18),(1.03,1.12),(560,1200))
        if t<m[0]:T(fr,'Shanghai',540,400,170,al='c',sc=pop(t0+.05))
        elif t<m[1]:T(fr,'about 100',540,340,150,YEL,al='c',sc=pop(m[0]));T(fr,'years old',540,470,96,al='c')
        else:T(fr,'7,500',540,390,230,YEL,al='c',sc=pop(m[1]));T(fr,'tonnes',540,510,100,al='c')
        S='China Daily, 2025'
    elif s=='fork':
        fr=cam('fork',k,(22,-22),(1.03,1.13),(540,900));hop(fr,'Where to?',540,430,150,WH,t,'c',per=.4)
    elif s=='army':
        fr=anim('army',u*12,punch,(540,1100));dark=1;n=int(round(432*out((t-m[0]+.1)/1.3)))
        if t<m[0]-.1:T(fr,'Look under',540,370,130,NAVY,al='c')
        else:T(fr,f'{n}',540,390,230,RED,al='c',sh=None);plate(fr,'small robots',540,480,70,bg=NAVY)
        S='China Daily, 2025'
    elif s=='legs':
        cy=22/12;p=(u/cy)%1;fr=anim('legs',p*22,punch,loop=True)
        plate(fr,'Left. Right.' if t<m[0] else 'One holds. One steps.',540,330,96 if t<m[0] else 76,sc=pop(t0 if t<m[0] else m[0]))
        if t>=m[0]-.05:
            for g,y0,x0 in((0,-.45,-.62),(.5,.95,.62)):
                q=(p+g)%1;hold=q<.5;v=(q-.5)*2;e=v*v*(3-2*v);ox=1.6*(.25-q) if hold else 1.6*(-.25+.5*e);l=0 if hold else math.sin(math.pi*v);X,Y=proj((x0+ox,y0,.03+.55*l+1.02))
                plate(fr,'holds' if hold else 'steps',max(190,min(850,X+(-150 if g==0 else 150))),Y-20,44,bg=NAVY if hold else YEL,col=WH if hold else NAVY,k='F')
        S='CCTV via Yangzi Evening News, 2025'
    elif s=='turn':
        fr=anim('turn',u*56/(t1-t0),punch);dark=1
        if t<m[0]:
            T(fr,'360°',560,420,220,RED,al='c',sh=None,sc=pop(t0+.1))
        else:hop(fr,'Corners? Easy.',540,370,110,NAVY,t,'c',per=.45)
        S='Yangzi Evening News, 2025'
    elif s=='snail':
        fr=anim('snail',u*10,punch)
        if t<m[1]:
            T(fr,'Speed:',540,300,80,al='c');
            if t>m[0]:T(fr,'10 m a day',540,450,140,YEL,al='c',sc=pop(m[0]))
        else:hop(fr,'Snail wins.',540,430,140,YEL,t,'c',per=.35)
        S='China Daily, 2025'
    elif s=='dig':
        kw=dict(sx=(-7,7),z=(1.0,1.02),c=(540,1000),dep='digB');A=cam('digA',k,**kw);fr=A;tb=m[1]+.05
        if t>=tb:
            v=(t-tb)/.42;n=min(2,int(v));e=n+out(min(1,(v-n)/.75)) if v<3 else 3;B=cam('digB',k,**kw);y=int(676+(1410-676)*e/3);fr=A.copy();fr[:y]=B[:y] if e<3 else B[:y]
            if e>=3:fr=B
        if t<m[0]:plate(fr,'Why move it?',540,980,110,sc=pop(t0+.05))
        elif t<tb:plate(fr,'Look down.',540,980,110,bg=NAVY,sc=pop(m[0]))
        else:
            plate(fr,'3 floors underground',540,330,76,sc=pop(tb))
            if t>tb+1.9:plate(fr,'parking',540,800,58,bg=NAVY,k='F',sc=pop(tb+1.9))
            if t>tb+2.95:plate(fr,'3 metro lines linked',540,1172,54,bg=NAVY,k='F',sc=pop(tb+2.95))
        S='China Daily and Yangzi Evening News'
    elif s=='out':
        fr=anim('map',55*cl((u-.25)/(t1-t0-.6)));dark=1;T(fr,'Late 2023',540,300,110,NAVY,al='c');T(fr,'about 94 m away',540,400,70,RED,al='c',sh=None);S='Yangzi Evening News, 2025'
    elif s=='back':
        fr=anim('map',55*(1-cl((u-.4)/(t1-t0-1.0))));dark=1;T(fr,'2025',540,300,120,NAVY,al='c')
        if t<m[1]:T(fr,'the way back',540,400,76,RED,al='c',sh=None)
        else:hop(fr,'going home',540,405,90,RED,t,'c',per=.4,sh=None)
        S='CGTN, 2025'
    elif s=='home':
        fr=anim('home',u*12,1.0+.05*k,(540,1150));T(fr,'June 7, 2025',540,300,84,al='c')
        if u>2.2:T(fr,'Home.',540,480,190,YEL,al='c',sc=pop(t0+2.2))
        S='CGTN, 2025'
    elif s=='street':
        fr=anim('street',(u-.35)*12,punch);T(fr,'Check for',540,300,96,al='c')
        if t>t0+1.0:hop(fr,'feet',540,480,190,YEL,t,'c',per=.35)
    else:
        fr=cam('organ',k,(-16,16),(1.02,1.10),(540,1250));T(fr,'Tomorrow: a song that ends in',540,262,54,k='F',al='c')
        if u>1.5:T(fr,'2640',540,440,190,YEL,al='c',sc=pop(t0+1.5))
        if u>2.5:plate(fr,'Follow Oddwhere',540,1322,60,bg=YEL,col=NAVY,sc=pop(t0+2.5))
    snow(fr,t,.55 if dark else .9)
    src='3D illustration.'+(' Source: '+S if S else '')
    if s in('legs','dig'):plate(fr,src,70+(font('F',30).getlength(src)+27)/2,160,30,bg=NAVY,k='F')
    else:T(fr,src,70,168,30,NAVY if dark else WH,k='F')
    q=next((c for c in CAP if c['a']<=t<c['b']),None)
    if q and s!='walk':   # there the headline says it, and the feet must stay visible
        plate(fr,q['s'],520,1444,60,bg=WH,col=NAVY,k='F',mx=880)
    return np.clip(fr,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='s':
        for i,t in enumerate(map(float,sys.argv[2].split(','))):cv2.imwrite(f'c{i:02d}.jpg',frame(t)[...,::-1])
    else:
        a,e,o=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        f=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-crf','19','-preset','veryfast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','t_'+o],stdin=subprocess.PIPE)
        for n in range(a,e):f.stdin.write(frame(n/30).tobytes())
        f.stdin.close();assert f.wait()==0;os.rename('t_'+o,o)
