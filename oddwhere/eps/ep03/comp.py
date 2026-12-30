"""ep03 compositor: 12 fps animation frames (fin/<scene>/) + parallax still, headlines whose letters grow like organ pipes.
comp.py s t1,t2  |  comp.py v FROM TO out.mp4"""
import cv2,numpy as np,json,sys,subprocess,os,math,random,glob
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
KIT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../kit/')
W,H=1080,1920;WH=(255,255,255);YEL=(255,205,40);NAVY=(10,26,66);RED=(206,20,26);COB=(8,28,140);CREAM=(255,246,228)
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
def pipes(fr,s,x,y,sz,col,t,t0=0,al='c',mx=900,slow=1,sh=None,breathe=.05):
    """letters stand on the line and grow upwards one after the other, then breathe like organ pipes"""
    sz=fit(s,sz,'D',mx);f=font('D',sz);X=x-(f.getlength(s)/2 if al=='c' else 0);n=len(s)
    for i,c in enumerate(s):
        g=out((t-t0-.045*i*slow)/(.38*slow))
        if c!=' ' and g>.02:
            g*=1+breathe*math.sin(t*3.1+i*.9);im=text(c,sz,col,'D',sh)[0];h=im.shape[0];base=20+sz;nh=max(2,int(h*g))
            paste(fr,cv2.resize(im,(im.shape[1],nh),interpolation=cv2.INTER_LINEAR),X-40,y-base*g)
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
def air(fr,t,a=1):
    """soft streaks of wind rising from the two bellows"""
    l=np.zeros((H,W,4),np.float32);l[...,:3]=255;m=np.zeros((H,W),np.float32)
    for j in range(14):
        p=(t*.42+j*.0714*3)%1;x0=(300 if j%2 else 780)+(j-7)*22;pts=[]
        for q in range(26):
            v=p-.012*q
            if v<0:break
            pts.append((x0+(90+18*j%50)*math.sin(v*7+j)*v,1010-720*v))
        if len(pts)>2:cv2.polylines(m,[np.int32(np.array(pts)*8)],False,float(math.sin(math.pi*p)),9,cv2.LINE_AA,3)
    l[...,3]=cv2.GaussianBlur(m,(0,0),2)*235*a;paste(fr,l,0,0)
d=json.load(open('cues.json'));DUR=d['dur'];CAP=json.load(open('cap.json'));Q={c['s']:c for c in d['cues']};ORD=[c['s'] for c in d['cues']]
ST={s:(0 if i==0 else Q[s]['a']-.13) for i,s in enumerate(ORD)}
def frame(t):
    s=[k for k in ORD if t>=ST[k]][-1];i=ORD.index(s);t0=ST[s];t1=ST[ORD[i+1]] if i+1<len(ORD) else DUR;k=cl((t-t0)/(t1-t0));u=t-t0;m=Q[s].get('m',[])
    lin=lambda a,b:cl((t-a)/(b-a));pop=lambda a:back((t-a)/.28);dark=0;S='';punch=1+.05*(1-out(u/.22)) if i else 1
    Tn=lambda x,y,sz,**k:T(fr,x,540,y,sz,COB,al='c',sh=None,**k)
    if s=='hook':
        fr=anim('hook',u*12,1.0+.03*k,dy=150);Tn('This song changes on',300,84);pipes(fr,'Oct 5, 2027',540,455,150,COB,t,-.45,mx=880);S='epd, 2026'
    elif s=='church':
        if t<m[0]-.1:
            fr=cam('church',cl(u/(m[0]-t0)),(-16,16),(1.02,1.09),(540,1150));Tn('Halberstadt,',310,104,sc=pop(t0+.9));T(fr,'Germany',700,415,84,COB,al='c',sh=None,sc=pop(t0+1.1))
        else:
            fr=anim('hook',(t-m[0])*12,1.0+.03*k,(540,1300),loop=2,dy=215)
            if t<m[1]:Tn('started in',300,80);pipes(fr,'2001',540,475,180,COB,t,m[0]+.3)
            else:Tn('should end in',300,80);pipes(fr,'2640',540,475,180,RED,t,m[1]+.35)
        S='Smithsonian Magazine, 2024'
    elif s=='pig':
        fr=anim('pig',u*12,1,dy=-150);plate(fr,'once a pigsty',540,690,96,sc=pop(t0+1.1));S='epd, 2026'
    elif s=='slow':
        fr=anim('slow',u*12,1+.03*k)
        if t<m[0]-.05:Tn('John Cage said:',400,96)
        else:pipes(fr,'As slow as',540,330,120,COB,t,m[0]-.05,slow=2);pipes(fr,'possible',540,480,140,COB,t,m[0]+.55,slow=2.2)
        S='epd, 2026'
    elif s=='years':
        lp=lambda a,b:cl((t-a)/(b-a))
        g=lp(m[1]-.1,m[1]+1.7)+.5*lp(m[2]+1.9,m[2]+2.9)+lp(m[3]+.35,m[3]+2.2);fr=anim('years',g/2.5*53+.01)
        fw=t>=m[3];z=1;px=lambda v:540+(v-540)*z;py=lambda v:1250+(v-1250)*z
        plate(fr,'2001' if fw else '2000',px(530),py(1345),50,bg=COB)
        if t>m[1]+.3:plate(fr,'1361',px(150),py(1345),50,bg=COB,sc=pop(m[1]+.3))
        if t>m[3]+1.6:plate(fr,'2640',px(890),py(1345),50,sc=pop(m[3]+1.6))
        if t<m[0]:Tn('How slow?',400,150)
        elif t<m[2]-.05:Tn('They looked back',400,100)
        elif t<m[3]:pipes(fr,'639 years',540,360,150,COB,t,m[2]);Tn('before 2000',470,80)
        else:pipes(fr,'639 years',540,360,150,RED,t,m[3]+.3);Tn('for the song',470,80)
        S='NPR, 2024'
    elif s=='keys':
        fr=anim('keys',u*12,punch)
        plate(fr,'No player.' if t<m[0]-.05 else 'Sandbags.',540,330,120,bg=COB if t<m[0]-.05 else RED,sc=pop(t0 if t<m[0]-.05 else m[0]-.05));S='NPR, 2024'
    elif s=='crowd':
        fr=anim('crowd',(u-.3)*12 if u<4.9 else 55-abs((u-4.9)*12%44-22),1+.03*k,dy=135)
        if t<m[0]-.05:Tn('1 note changes',300,96);Tn('hundreds listen',410,96,sc=pop(t0+2.0))
        else:Tn('last time:',300,80);pipes(fr,'August 2026',540,430,130,COB,t,m[0]+.5)
        S='epd, 2026'
    elif s=='air':
        fr=anim('air',u*8,1+.05*k,loop=1);air(fr,t,cl((t-m[1])/.8) if t<t1-.2 else 1)
        if t<m[0]-.05:Tn('The beginning?',420,110)
        elif t<m[1]+.2:Tn('starts with a rest',420,96)
        else:pipes(fr,'17 months',540,370,160,COB,t,m[1]+.3);Tn('of air',500,100,sc=pop(m[1]+2.0))
        S='NPR, 2024'
    elif s=='wrong':
        fr=anim('wrong',(t-m[0]+.15)*12 if t>m[0]-.15 else 0,punch)
        if t<m[0]-.05:Tn('17 months?',330,110);plate(fr,'Wrong.',540,470,110,sc=pop(t0+.5))
        else:Tn('should have been',300,84);pipes(fr,'28 months',540,465,150,RED,t,m[0]+.6)
        S='NPR, 2024'
    elif s=='ticket':
        fr=anim('ticket',u*10,punch,loop=2)
        if t<m[0]:Tn('A ticket for the end',400,96)
        else:pipes(fr,'2,640 euros',540,370,140,COB,t,m[0]+1.0);Tn('and you can pass it on',480,62,sc=pop(m[0]+3.6))
        S='epd, 2026'
    elif s=='wait':
        fr=anim('wait',u*12,punch,dy=130);pipes(fr,'Just wait.',540,400,160,COB,t,t0+1.2,slow=1.6);S='epd, 2026'
    else:
        fr=anim('clock',u*12,1+.04*k,loop=0);Tn('Tomorrow: not wound since',300,58);pipes(fr,'1864',540,470,190,RED,t,t0+2.0)
        if u>.5:plate(fr,'Follow Oddwhere',540,1290,60,bg=COB,sc=pop(t0+.5))
    src='3D illustration.'+(' Source: '+S if S else '')
    plate(fr,src,60+(font('F',28).getlength(src)+25)/2,178,28,bg=COB,k='F')
    q=next((c for c in CAP if c['a']<=t<c['b']),None)
    if q:plate(fr,q['s'],520,1444,60,bg=WH,col=NAVY,k='F',mx=880)
    return np.clip(fr,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='s':
        for i,t in enumerate(map(float,sys.argv[2].split(','))):cv2.imwrite(f'c{i:02d}.jpg',frame(t)[...,::-1])
    else:
        a,e,o=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        f=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-crf','18','-preset','medium','-profile:v','high','-level','4.0','-g','60','-maxrate','12M','-bufsize','16M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','t_'+o],stdin=subprocess.PIPE)
        for n in range(a,e):f.stdin.write(frame(n/30).tobytes())
        f.stdin.close();assert f.wait()==0;os.rename('t_'+o,o)
