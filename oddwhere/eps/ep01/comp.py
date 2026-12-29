import cv2,numpy as np,json,sys,subprocess,os,math,random
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
KIT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../kit/')
W,H=1080,1920;CRM=(255,241,220);GLD=(255,188,20);INK=(8,48,58)
cl=lambda v:max(0,min(1,v));out=lambda v:1-(1-cl(v))**3;io=lambda v:4*cl(v)**3 if v<.5 else 1-(-2*cl(v)+2)**3/2
def back(v):v=cl(v);return 0 if v<=0 else 1+2.2*(v-1)**3+1.2*(v-1)**2
FC={}
def font(k,s):
    if (k,s) not in FC:
        f=ImageFont.truetype(KIT+k+'.ttf',s)
        if k=='F':f.set_variation_by_axes([700])
        FC[k,s]=f
    return FC[k,s]
TC={}
def text(s,sz,col=CRM,k='D',mx=940,shadow=True):
    key=(s,sz,col,k,mx,shadow)
    if key in TC:return TC[key]
    f=font(k,sz);w=f.getlength(s)
    if w>mx:sz=int(sz*mx/w);f=font(k,sz);w=f.getlength(s)
    im=Image.new('RGBA',(int(w)+80,int(sz*1.5)+40),(0,0,0,0));d=ImageDraw.Draw(im)
    if shadow:
        d.text((40,20+sz),s,font=f,fill=(4,40,50,120),anchor='ls');a=np.array(im);a[...,:3]=(4,40,50);a[...,3]=cv2.GaussianBlur(a[...,3],(0,0),12);im=Image.fromarray(a);d=ImageDraw.Draw(im)
    l=Image.new('RGBA',im.size,(*col,0));ImageDraw.Draw(l).text((40,20+sz),s,font=f,fill=(*col,255),anchor='ls');im.alpha_composite(l)
    TC[key]=(np.array(im).astype(np.float32),w,sz);return TC[key]
def paste(fr,a,x,y,al=1):
    x,y=int(round(x)),int(round(y));h,w=a.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h)
    if x1<=x0 or y1<=y0:return
    s=a[y0-y:y1-y,x0-x:x1-x];A=s[...,3:]/255*al;fr[y0:y1,x0:x1]=fr[y0:y1,x0:x1]*(1-A)+s[...,:3]*A
def T(fr,s,x,y,sz,col=CRM,k='D',al='l',a=1,mx=940,sc=1,shadow=True):
    im,w,z=text(s,sz,col,k,mx,shadow)
    if sc<=0.02:return
    if sc!=1:
        im=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_LINEAR)
    X=x-40*sc-(w*sc/2 if al=='c' else 0);paste(fr,im,X,y-(20+z)*sc,a)
def slip(fr,s,x,y,sz,col,k):
    im,w,z=text(s,sz,col);cut=int(20+z-z*.38);A=im.copy();A[cut-3:]=0;B=im.copy();B[:cut+3]=0
    if k<=0:A=im;paste(fr,A,x-40,y-20-z);return
    paste(fr,A,x-40,y-20-z);paste(fr,B,x-40+30*k,y-20-z)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
IM={}
def scene(n):
    if n not in IM:
        fl=n.endswith('~');b=n.rstrip('~');im=cv2.imread(f'fin/{b}.png')[...,::-1].astype(np.float32)
        R_,G_,B_=im[...,0]+1,im[...,1],im[...,2];mk=np.clip((G_/R_-.62)/.12,0,1)*np.clip((.62-B_/R_)/.15,0,1);im[...,1]=G_*(1-.13*mk);im[...,0]=np.minimum(255,im[...,0]*(1+.12*mk))
        d=cv2.imread(f'fin/{b}_d.png',-1).astype(np.float32);d=d[...,0] if d.ndim==3 else d
        d=cv2.resize(d/65535,(W,H));d=cv2.GaussianBlur(cv2.dilate(d,np.ones((13,13))),(0,0),16);d=np.minimum(d,.42)
        if fl:im=im[:,::-1].copy();d=d[:,::-1].copy()
        IM[n]=(im,d)
        if len(IM)>5:IM.pop(next(iter(IM)))
    return IM[n]
def cam(n,t,sx=(0,0),sy=(0,0),z=(1.04,1.10),c=(540,1050),dep=None,up=0,flat=0):
    """parallax move: shift in px at depth .3 , zoom stronger for near things"""
    im,d=scene(n);d=d if dep is None else scene(dep)[1];e=t
    X=(sx[0]+(sx[1]-sx[0])*e)/.3;Y=(sy[0]+(sy[1]-sy[0])*e)/.3;Z=z[0]+(z[1]-z[0])*e;q=1/(Z+(Z-1)*(0 if flat else .7)*(d-.12))
    return cv2.remap(im,c[0]+(xx-c[0])*q-X*d,c[1]+(yy+up-c[1])*q-Y*d,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
SPR=[cv2.imread(f'spr/{i}.png',-1)[...,[2,1,0,3]]*np.array([1,.93,.6,1],np.float32) for i in range(8)] if os.path.exists('spr/7.png') else None
SS={}
def spr(fr,i,x,y,s):
    if not SPR:return
    q=max(20,int(s/6)*6)
    if (i,q) not in SS:SS[i,q]=cv2.resize(SPR[i],(q,q),interpolation=cv2.INTER_AREA)
    paste(fr,SS[i,q],x-q/2,y-q/2)
def rain(fr,t,x0,sp,yend,n,s0=74,dur=.75,st=0,per=None):
    per=per or n*.09
    for i in range(n):
        q=((t-st-i*per/n)%per)/dur
        if t-st-i*per/n<0 or q>1:continue
        R=random.Random(i+int((t-st-i*per/n)//per)*31);x=x0+R.uniform(-sp,sp);spr(fr,int(q*9+i)%8,x+R.uniform(-15,15)*q,-90+(yend+90)*q**1.7,s0*R.uniform(.75,1.2))
def rise(A,B,top,base,x0,x1,k):
    y=int(base-(base-top)*k);M=np.zeros((H,W,1),np.float32);M[y:min(H,int(base+(base-y)*1.05)),x0:x1]=1;return A*(1-M)+B*M
d=json.load(open('cues.json'));DUR=d['dur'];CAP=json.load(open('cap.json'))
P=json.load(open('pos.json'))
def frame(t):
    S='';hd=1
    def lin(a,b):return cl((t-a)/(b-a))
    if t<2.931:
        k=t/2.931;fr=cam('toilet',k,(-14,16),(0,-6),(1.06,1.16),(490,1250));rain(fr,t+.8,490,70,1195,10)
        T(fr,'Paying to',300,275,88);T(fr,'throw away',300,380,88,mx=700);slip(fr,'GOLD',300,560,186,GLD,back((t-1.95)/.3));S='3D illustration'
    elif t<4.45:
        fr=cam('plant',lin(2.931,4.45),(24,-20),(0,0),(1.05,1.10));T(fr,'Suwa,',70,330,130,sc=.8+.2*back(lin(2.93,3.2)));T(fr,'Japan',70,470,130);S='Sankei Shimbun, 2009'
    elif t<9.773:
        fr=cam('kiln',lin(4.45,9.773),(-16,18),(0,0),(1.03,1.09),(520,1300),up=150);g=.10+.06*math.sin(t*13)+.05*math.sin(t*23);D_=np.exp(-(((xx-P['fire'][0])/330)**2+((yy-P['fire'][1])/300)**2))[...,None];fr=fr+D_*np.array([255,96,20],np.float32)*g*1.6
        if t<7.0:T(fr,'Sludge',70,300,110);T(fr,'to ash.',70,420,110)
        else:
            v=int(round(1600*out(lin(7.0,8.8))/10)*10);T(fr,f'{v:,}°C',540,370,160,GLD,al='c')
        S='Sankei Shimbun, 2009'
    elif t<15.958:
        fr=cam('waste',lin(9.773,15.958),(22,-22),(0,0),(1.05,1.15))
        if t<12.8:T(fr,'Industrial',330,310,100,mx=680);T(fr,'waste',330,425,100)
        else:
            n=int(round(7e6*out(lin(12.8,14))/1e5)*1e5);T(fr,'about',330,265,50,k='F');T(fr,f'¥{n:,}',330,390,118,GLD,mx=690,sc=1);T(fr,'a year to throw out',330,470,50,k='F')
        S='Sankei Shimbun, 2009'
    elif t<19.339:
        k=lin(15.958,19.339);a=cam('lensA',k,(-18,18),(0,0),(1.02,1.10),(540,900),'lensB',50);r=lin(18.05,18.65)
        if r>0:
            b=cam('lensB',k,(-18,18),(0,0),(1.02,1.10),(540,900),None,50);R=out(r)*1500;M=np.clip((R-np.hypot(xx-P['lens'][0],yy-P['lens'][1]))/6,0,1)[...,None];a=a*(1-M)+b*M
        fr=a;T(fr,'2007',540,390,220,al='c');S='Sankei Shimbun, 2009'
    elif t<26.986:
        k=lin(19.339,26.986);kw=dict(sx=(-14,14),z=(1.01,1.03),c=(540,1300),up=110,dep='cmpB');a=cam('cmpA',k,**kw);g=out(lin(24.29,25.35))
        if g>0:a=rise(a,cam('cmpB',k,**kw),P['bar'][1],P['bar'][2],560,1080,g)
        fr=a;T(fr,'Gold per tonne',70,262,82,mx=900)
        if t>21.2:T(fr,'20–40 g',P['small'][0],P['small'][1],76,GLD,al='c',sc=back(lin(21.2,21.5)));T(fr,'gold mine',P['small'][0],P['small'][1]+62,44,k='F',al='c')
        if g>.1:T(fr,f'{int(1890*g):,} g',P['bar'][0],P['bar'][1]-(-1)*(P['bar'][2]-P['bar'][1])*(1-g)-66,76,GLD,al='c');T(fr,'sewage ash',P['bar'][0],P['bar'][1]+(P['bar'][2]-P['bar'][1])*(1-g)-18,42,k='F',al='c')
        S='Reuters, 2009'
    elif t<30.45:
        fr=cam('where',lin(26.986,30.45),(-22,22),(0,0),(1.05,1.12));T(fr,'From where?',70,330,120,mx=900);S='Sankei Shimbun, 2009'
    elif t<36.05:
        fr=cam('fact',lin(30.45,36.05),(20,-20),(0,8),(1.04,1.14),(540,1000));n=int(1000*out(lin(30.5,32)));T(fr,f'{n:,}',70,350,170);T(fr,'factories, roughly',74,430,58,k='F');S='Sankei Shimbun, 2009'
    elif t<38.185:
        fr=cam('spring',lin(36.05,38.185),(-14,14),(0,0),(1.05,1.12));T(fr,'Hot springs?',70,330,120,mx=900);S='Sankei Shimbun, 2009'
    elif t<41.7:
        fr=cam('waste~',lin(38.185,41.7),(-26,26),(0,0),(1.05,1.14));T(fr,'2008',70,350,190);T(fr,'Paying' if t<39.9 else 'Selling',70,490,120,CRM if t<39.9 else GLD,sc=1 if t<39.9 else .85+.15*back(lin(39.9,40.15)));S='Reuters, 2009'
    elif t<46.432:
        k=lin(41.7,46.432);kw=dict(sx=(14,-14),z=(1.01,1.03),c=(540,1300),up=110,dep='coinB');a=cam('coinA',k,**kw);g=out(lin(44.7,45.6))
        if g>0:a=rise(a,cam('coinB',k,**kw),P['coin'][1],P['coin'][2],560,1080,g)
        fr=a;T(fr,'Gold income, 2008–09',70,255,72,mx=880)
        if t>42.6:T(fr,'¥15 million',P['c15'][0],P['c15'][1],62,GLD,al='c',mx=400);T(fr,'expected',P['c15'][0],P['c15'][1]-76,44,k='F',al='c')
        if g>.3:T(fr,'¥40 million',P['coin'][0],P['coin'][1]-24,60,GLD,al='c',mx=400);T(fr,'later report',P['coin'][0],P['coin'][1]-92,42,k='F',al='c')
        S='Reuters, 2009. J-GLOBAL abstract'
    elif t<50.35:
        k=lin(46.432,50.35);n='kiln' if t<49.05 else 'kilnB';fr=cam(n,k,(16,-16),(0,0),(1.09,1.03),(520,1300),up=150);T(fr,'2019',540,335,190,al='c')
        if t>=49.05:T(fr,'Plan: shut it down',540,412,58,k='F',al='c',sc=back(lin(49.05,49.3)))
        S='Nagano Prefecture plan, 2019'
    elif t<53.282:
        fr=cam('cement',lin(50.35,53.282),(-18,18),(0,0),(1.05,1.13));T(fr,'Ash into',70,310,115);T(fr,'cement',70,435,115);S='Nagano Prefecture plan, 2019'
    elif t<56.3:
        fr=cam('plant',lin(53.282,56.3),(-6,6),(0,0),(1.46,1.54),P['pipe'],flat=1);T(fr,'Old news.',540,330,150,al='c');S='Sankei Shimbun, 2009'
    elif t<62.425:
        k=lin(56.3,62.425);n='scaleA' if t<60.55 else 'scaleB';sh=math.sin((t-60.55)*38)*10*math.exp(-(t-60.55)*7) if t>=60.55 else 0;fr=cam(n,k,(-14+sh,14+sh),(0,0),(1.02,1.06));T(fr,'1987',540,370,220,al='c')
        q=P['A' if n=='scaleA' else 'B'];T(fr,'the trip',q[0],q[1],50,k='F',al='c');T(fr,'the gold',q[2],q[3],50,k='F',al='c');S='Sankei Shimbun, 2009'
    else:
        k=lin(62.425,65.4);fr=cam('bin',k,(-16,16),(0,0),(1.05,1.20),(500,1100));rain(fr,t-62.425,P['bin'][0],110,P['bin'][1],8,st=.9);T(fr,'Check',330,310,120);T(fr,'your bin.',330,440,120,mx=700);S='3D illustration'
        e=out(lin(65.15,65.5))
        if e>0:
            fr[int(H-H*e):]=(255,184,0);hd=0 if e>.3 else 1
            if e>.9:
                im,w,z=text('Oddwhere',150,INK,shadow=False);slip2=back(lin(65.5,65.75));A=im.copy();c_=int(20+z*.62);A[c_-3:]=0;B=im.copy();B[:c_+3]=0
                paste(fr,im if slip2<=0 else A,90-40,900-20-z);paste(fr,B,90-40+20*slip2,900-20-z) if slip2>0 else 0
                T(fr,'Real things from odd places.',92,1000,54,INK,k='F',shadow=False)
    if hd and S:T(fr,S if S.startswith('3D') else '3D illustration. Source: '+S,70,168,30,k='F')
    q=next((c for c in CAP if c['a']<=t<c['b']),None)
    if q and hd:
        im,w,z=text(q['s'],60,INK,'F',900,False);x0,y0=int(520-w/2-30),1392;fr[y0:y0+104,max(0,x0):int(x0+w+60)]=CRM;paste(fr,im,520-w/2-40,y0+72-20-z)
    return np.clip(fr,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='s':
        for i,t in enumerate(map(float,sys.argv[2].split(','))):cv2.imwrite(f'c{i:02d}.jpg',frame(t)[...,::-1])
    else:
        a,e,o=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        f=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-crf','19','-preset','veryfast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','t_'+o],stdin=subprocess.PIPE)
        for n in range(a,e):f.stdin.write(frame(n/30).tobytes())
        f.stdin.close();assert f.wait()==0;os.rename('t_'+o,o)
