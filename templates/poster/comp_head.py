"""2D poster layer for the headlight Short (halogen vs xenon vs LED): forest green / hot pink / lemon / cream world,
snowy pine forest at dusk for the car. Uses comp.py helpers; rays come from head_tl optics (real reflection on the paraboloid)."""
import sys, os, math, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
import comp as C
from comp import W,H,FPS,F,ss,outb,poly,tw,fit,longshadow
import head_tl as TL
DUR=27.0; CAR0=19.0; TD=os.environ.get('TD','T'); CD=os.environ.get('CD','CAR')
BG='#2E6B4F'; INK='#FFF1D6'; PINK='#FF4F8B'; YEL='#FFE14D'; NAVY='#0E2A22'; DARK='#140F1E'; MINT='#8FE3C0'
C.NAVY=NAVY; C.CORAL=PINK; C.YEL=YEL; C.WHITE=INK
CB=[(150,None),(330,'#27603F'),(46,None),(120,YEL),(46,None),(40,PINK)]
CF=[(150,None),(330,'#1E1730'),(46,None),(120,'#4A1233'),(46,None),(40,'#000000')]
HALC='#FFC24A'; XENC='#DCE8FF'; LEDC='#FFFFFF'
ANG=-.42
def bands(t,c0,cols,shift): return C.bands(t,c0,cols,ang=ANG,cx=540,cy=1000,shift=shift)
def wipe(a,b,u):
    if u<=0: return a
    if u>=1: return b
    ux,uy=math.cos(.7),math.sin(.7)
    L=1900; c=-L+u*(2*L+420); nx,ny=-uy,ux
    def half(off): return [(540+ux*s+nx*q,960+uy*s+ny*q) for s,q in((-4000,-3000),(c-off,-3000),(c-off,3000),(-4000,3000))]
    out=a.copy()
    for off,col in((0,NAVY),(110,PINK),(230,YEL)): poly(out,half(off),col)
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon(half(340),fill=255); out.paste(b,(0,0),m); return out
def fr(t): return max(0,min(int(round(t*FPS)),int(18.95*FPS)))
def tlayer(t):
    im=Image.open(f'{TD}/{fr(t):04d}.png').convert('RGBA'); im=im if im.size==(W,H) else im.resize((W,H),Image.BICUBIC)
    # glass (lens, bulb capsules) mixes with transparency and is grainy at 8 samples: find dense speckle (not single edges) and smooth only there
    g=np.asarray(im.convert('L'),np.float32); b=np.asarray(Image.fromarray(g.astype(np.uint8)).filter(ImageFilter.BoxBlur(1)),np.float32)
    hf=(np.abs(g-b)>5).astype(np.uint8)*255; dens=np.asarray(Image.fromarray(hf).filter(ImageFilter.BoxBlur(5)),np.float32)
    m=Image.fromarray(((dens>95)*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
    sm=im.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(4.5)); im.paste(sm,(0,0),m); return im
def pts(t): return json.load(open(f'{TD}/{fr(t):04d}.json'))
def title(im,t,t0,t1,num,l1,sub,col=INK,subc=INK,box=None,y=250): C.title(im,t,t0,t1,num,l1,sub,col,subc,box,y)
def tagabs(im,p,s,X,Y,k,fillc=NAVY,tc=INK):
    if k<=0: return
    d=ImageDraw.Draw(im); x,y=p; f=F('H',36); w=tw(f,s)+44; X=min(max(X,40+w/2),W-140-w/2)
    d.line((x,y,x+(X-x)*k,y+(Y-y)*k),fill=fillc,width=7); d.ellipse((x-12,y-12,x+12,y+12),fill=fillc,outline=INK,width=3)
    if k>.8:
        d.rounded_rectangle((X-w/2,Y-33,X+w/2,Y+33),12,fill=fillc,outline=INK,width=4); d.text((X,Y),s,font=f,fill=tc,anchor='mm')
def plane(P,x,z):
    c=P['c']; return (c[0]+x*P['ux'][0]+z*P['uz'][0], c[1]+x*P['ux'][1]+z*P['uz'][1])
def lensring(P,th,x=1.70,r=2.2):
    c=P['c']; return (c[0]+x*P['ux'][0]+r*(math.cos(th)*P['uy'][0]+math.sin(th)*P['uz'][0]), c[1]+x*P['ux'][1]+r*(math.cos(th)*P['uy'][1]+math.sin(th)*P['uz'][1]))
_g={}
def glowsprite(r,col):
    k=(r,col)
    if k not in _g:
        s=int(r*2); a=Image.new('L',(s,s),0); ImageDraw.Draw(a).ellipse((s*.3,s*.3,s*.7,s*.7),fill=255); a=a.filter(ImageFilter.GaussianBlur(s*.14))
        im=Image.new('RGBA',(s,s),col); im.putalpha(a); _g[k]=im
    return _g[k]
def glow(im,p,r,col,amt):
    if amt<=.02: return
    g=glowsprite(int(r),col)
    if amt<.99: g=g.copy(); g.putalpha(g.getchannel('A').point(lambda v:int(v*amt)))
    im.alpha_composite(g,(int(p[0]-g.width/2),int(p[1]-g.height/2)))
YCLIP=500
def dashline(d,pts_,col,w,phase,vis=1,period=70,on=.62,outline=NAVY):
    """polyline with dashes that march along it (light travelling); clipped above YCLIP with the length"""
    segs=[]; acc=0
    for a,b in zip(pts_,pts_[1:]):
        L=math.hypot(b[0]-a[0],b[1]-a[1]); n=max(1,int(L/8))
        for i in range(n):
            p=(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n); q=(a[0]+(b[0]-a[0])*(i+1)/n,a[1]+(b[1]-a[1])*(i+1)/n)
            s=acc+L*i/n; acc2=s
            if q[1]<YCLIP or q[0]>W-20: continue
            if ((s-phase)/period)%1.0<on: segs.append((p,q))
        acc+=L
    ww=max(1,int(w*vis))
    if outline:
        for p,q in segs: d.line((p,q),fill=outline,width=ww+8)
    for p,q in segs: d.line((p,q),fill=col,width=ww)
def ray2(d,P,R_,col,w,ph,vis):
    Q=[plane(P,*q) for q in R_]; L0=math.hypot(Q[1][0]-Q[0][0],Q[1][1]-Q[0][1])
    dashline(d,Q[:2],col,w*.55,ph,vis,period=40,on=.5,outline=None); dashline(d,Q[1:],col,w,ph-L0,vis)
def beamcone(im,P,col,amt):
    """soft light cone leaving the reflector along the axis"""
    if amt<=.02: return
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
    Q=[plane(P,TL.XR,TL.RR),plane(P,6.5,TL.RR*1.0),plane(P,6.5,-TL.RR),plane(P,TL.XR,-TL.RR)]
    d.polygon(Q,fill=int(70*amt)); m=m.filter(ImageFilter.GaussianBlur(30))
    y=np.arange(H)[:,None]; fade=np.clip((y-YCLIP+40)/120,0,1); m=Image.fromarray((np.array(m)*fade).astype(np.uint8))
    im.paste(Image.new('RGB',(W,H),col),(0,0),m)
def partframe(t,loop=False):
    tt=0 if loop else t; bad=ss(12.2,12.75,t)*(1-ss(17.5,18.0,t)) if not loop else 0
    sh=22*math.sin(tt*.8)+40
    a=bands(tt,BG,CB,sh)
    if bad>0: a=wipe(a,bands(tt,DARK,CF,sh),bad) if t<15 else wipe(bands(tt,DARK,CF,sh),a,1-bad)
    l=tlayer(tt)
    if tt<=18.9: longshadow(a,l,'#07050B' if bad>.5 else NAVY,L=240)
    P=pts(tt); g=TL.glow(tt) if not loop else dict(hal=0,xen=0,led=0,ret=0)
    w=TL.xenwarm(tt); xc='#%02X%02X%02X'%tuple(int(p+(q-p)*w) for p,q in zip((150,175,255),(220,232,255)))
    if not loop:
        beamcone(a,P,HALC,g['hal']); beamcone(a,P,xc,g['xen']*(.45+.55*w)); beamcone(a,P,LEDC,g['led']); beamcone(a,P,'#FFD6E6',g['ret']*.6)
    a.paste(l,(0,0),l); a=a.convert('RGBA'); d=ImageDraw.Draw(a)
    # slice: a line of light runs round the cut outline, then the front half and the lens fall away
    if .28<tt<1.15:
        u=ss(.28,.92,tt); ww=int(15*(1-ss(.92,1.15,tt)))
        if ww>0:
            box=[(-.95,2.2),(2.16,2.2),(2.16,-2.2),(-.95,-2.2),(-.95,2.2)]
            per=[];
            for p,q in zip(box,box[1:]):
                for i in range(20): per.append((p[0]+(q[0]-p[0])*i/20,p[1]+(q[1]-p[1])*i/20))
            n=max(2,int(len(per)*u)); Q=[plane(P,x,z) for x,z in per[:n]]
            d.line(Q,fill='#FFFFFF',width=ww,joint='curve'); d.line(Q,fill=YEL,width=max(1,ww//3))
            X,Y=Q[-1]; r=34*(1-ss(.85,.95,tt)); d.regular_polygon((X,Y,max(1,r)),4,rotation=int(tt*600),fill='#FFFFFF')
    if not loop:
        k=lambda a_,b_: outb((t-a_)/.3)*(1-ss(b_-.15,b_,t)) if a_<t<b_ else 0
        foc=TL.world((TL.F,0)); fp=plane(P,*foc); ph=t*340
        angs=[math.radians(x) for x in range(38,330,29)]
        if g['hal']>.02:
            for R_ in TL.rays(foc,angs,4.2): ray2(d,P,R_,HALC,12,ph,g['hal'])
            glow(a,fp,260,HALC,g['hal']); glow(a,fp,90,'#FFFFFF',g['hal'])
        if g['xen']>.02:
            for R_ in TL.rays(foc,angs,4.2): ray2(d,P,R_,xc,12,ph,g['xen']*(.5+.5*w))
            glow(a,fp,200+120*w,xc,g['xen']); glow(a,fp,80,'#FFFFFF',g['xen'])
        sp=TL.spark(t)
        if sp>.05:
            e1=plane(P,*TL.world((TL.F-.045,0))); e2=plane(P,*TL.world((TL.F+.045,0))); rs=np.random.RandomState(int(t*60))
            Q=[(e1[0]+(e2[0]-e1[0])*i/6+rs.uniform(-9,9)*(0<i<6),e1[1]+(e2[1]-e1[1])*i/6+rs.uniform(-9,9)*(0<i<6)) for i in range(7)]
            glow(a,fp,420*sp,'#BFD4FF',sp); d.line(Q,fill='#FFFFFF',width=6)
            for i in range(8):
                an=rs.uniform(0,2*math.pi); L_=rs.uniform(40,120)*sp; d.line((fp[0],fp[1],fp[0]+L_*math.cos(an),fp[1]+L_*math.sin(an)),fill=[YEL,'#FFFFFF','#BFD4FF'][i%3],width=4)
        if g['led']>.02:
            up=[x for x in angs if 0<x<math.pi]
            for R_ in TL.rays(foc,up,4.2): ray2(d,P,R_,LEDC,12,ph,g['led'])
            glow(a,fp,220,'#E8F0FF',g['led']); glow(a,fp,70,'#FFFFFF',g['led'])
            # heat leaves the chip backwards through the board to the heatsink fins
            hv=g['led']*ss(9.6,10.0,t)
            if hv>.05:
                path=[plane(P,*TL.world(p)) for p in ((TL.F,-.05),(-.2,-.05),(-.95,-.05),(-1.2,.25))]
                dashline(d,path,'#FF7A3C',11,t*160,hv,period=46,on=.45)
        if g['ret']>.02:
            for cx,cz in TL.RET_CHIPS:
                c=TL.world((cx,cz)); sgn=1 if cz>0 else -1
                A=[math.radians(x) for x in range(25,160,16)] if sgn>0 else [math.radians(x) for x in range(200,340,16)]
                for R_ in TL.rays(c,A,4.0):
                    (x0,z0),(x1,z1)=R_[1],R_[2]; slope=math.degrees(math.atan2(z1-z0,x1-x0))
                    gl=slope>1.5
                    ray2(d,P,R_,PINK if gl else '#FFE9F0',14 if gl else 9,ph,g['ret']*(1 if gl else .8))
            rc=plane(P,*TL.world((TL.F,.07))); glow(a,rc,240,'#FFD6E6',g['ret']); glow(a,rc,80,'#FFFFFF',g['ret'])
        tagabs(a,fp,'FILAMENT',215,1350,k(2.7,3.9),'#A8661A')
        tagabs(a,P['refl'],'REFLECTOR',380,560,k(3.9,5.5),NAVY)
        tagabs(a,fp,'SPARK 20,000+ V',250,1350,k(6.15,7.1),'#3A4A8C')
        tagabs(a,fp,'ARC IN XENON GAS',250,1350,k(7.1,8.7),'#3A4A8C')
        tagabs(a,P['chip'],'LED CHIP',215,1350,k(9.5,10.6),'#1D5FA8')
        fin=plane(P,*TL.world((-1.2,.2)))
        tagabs(a,fin,'HEATSINK',215,1350,k(10.6,12.1),'#B8401E')
        tagabs(a,plane(P,*TL.world((TL.F,.07))),'NOT AT THE FOCUS',260,1350,k(13.3,15.0),'#7A0F3A',YEL)
        gp=plane(P,3.6,1.6); tagabs(a,gp,'GLARE',860,560,k(15.1,17.0),PINK,'#140F1E')
    c_,sc=(INK,'#FFC2D6') if bad>.5 else (INK,INK)
    if tt<2.05:
        e=1 if loop or tt<1.85 else 1-ss(1.85,2.05,tt); x=70-int((1-e)*1200)
        d.text((x-4,205),"HALOGEN vs",font=F('H',112),fill=INK); d.text((x-6,320),"XENON vs LED",font=fit('H',"XENON vs LED",140,W-220),fill=YEL)
        d.text((x,480),"One of them fires 20,000+ volts.",font=fit('B',"One of them fires 20,000+ volts.",56,W-220),fill=INK)
    if not loop:
        title(a,t,2.15,5.6,'1','HALOGEN','a thin wire glows white-hot in gas',box='#C9821E')
        title(a,t,5.7,8.8,'2','XENON','a 20,000+ volt spark lights an arc',box='#3A4A8C')
        title(a,t,8.9,12.1,'3','LED','a chip: instant light, heat out the back',box='#1D5FA8')
        title(a,t,12.55,15.0,None,'LED BULB, OLD LAMP?','the reflector was built for a filament',c_,sc)
        title(a,t,15.1,17.5,None,'CARS FLASH YOU?','stray light goes up into their eyes',c_,sc)
        if 15.1<t<17.5: ImageDraw.Draw(a).text((70,1494),'Check your local road laws',font=F('B',30),fill=sc,anchor='lm')
        title(a,t,17.85,19.3,None,"DON'T TOUCH THE GLASS",'skin oil can make a halogen bulb fail early')
        if 2.3<t<12.2:
            q=outb((t-2.3)/.35)*(1-ss(11.95,12.2,t)); y=1385+int((1-q)*500); K=TL.kelvin(t)
            X0,X1=430,940; d=ImageDraw.Draw(a); d.rounded_rectangle((X0,y,X1,y+100),20,fill=NAVY,outline=INK,width=6)
            col=HALC if K<3700 else (XENC if K<5000 else LEDC)
            d.ellipse((X0+22,y+24,X0+74,y+76),fill=col,outline=INK,width=3)
            d.text((X0+92,y+52),f'≈{int(round(K/100))*100:,} K',font=F('H',56),fill=YEL,anchor='lm')
            d.text((X1-22,y+52),'LIGHT\nCOLOUR',font=F('H',24),fill=INK,anchor='rm',align='right')
    return a.convert('RGB')
def brand(im,col=INK): ImageDraw.Draw(im).text((70,1460),'PACAR',font=F('H',40),fill=col,anchor='lm')
def carbg(t):
    im=Image.new('RGB',(W,H),'#1B2A55'); d=ImageDraw.Draw(im)
    for y,c in((0,'#1B2A55'),(160,'#2B3C74'),(300,'#4A4C8C'),(430,'#8A5A9C'),(540,'#E07A9C'),(640,'#FFB38A'),(720,'#FFD9A0')): d.rectangle((0,y,W,H),fill=c)
    lt=t-CAR0; sp=max(0,lt-3.5); off=14*lt+160*sp**1.3
    d.ellipse((200+3*lt,150,250+3*lt,200),fill='#FFF6E0')
    rs=np.random.RandomState(2)
    for i in range(40):
        x,y=rs.uniform(0,W),rs.uniform(20,420); r=rs.uniform(2,4); d.ellipse((x-r,y-r,x+r,y+r),fill='#FFF1D6')
    def hills(base,col,o,seed,hmin,hmax,snow=None):
        r=np.random.RandomState(seed); x=-(o%2400)-600; pts_=[(x,base+600)]
        while x<W+700:
            w=r.uniform(260,520); h=r.uniform(hmin,hmax); pts_+=[(x+w*.5,base-h),(x+w,base-h*.25)];
            if snow: d.polygon([(x+w*.5,base-h),(x+w*.5-w*.16,base-h*.62),(x+w*.44,base-h*.70),(x+w*.56,base-h*.60),(x+w*.5+w*.16,base-h*.62)],fill=snow)
            x+=w
        pts_+=[(x,base+600)]; return pts_
    P=hills(880,'#5A4A8A',off*.25,5,160,330,None); d.polygon(P,fill='#5A4A8A')
    for x,y in P[1:-1:2]: d.polygon([(x,y),(x-70,y+95),(x-20,y+80),(x+10,y+105),(x+70,y+95)],fill='#F4EEFF')
    def pines(base,col,o,seed,s0,s1,n,spacing,snow):
        r=np.random.RandomState(seed)
        for i in range(n):
            x=(i*spacing+r.uniform(0,spacing*.6)-o)%(n*spacing)-150; s=r.uniform(s0,s1); b=base+r.uniform(-10,10)
            for k in range(4):
                yy=b-s*(40+k*55); ww=s*(95-k*20)
                d.polygon([(x,yy-s*70),(x-ww,yy+s*25),(x+ww,yy+s*25)],fill=col)
                d.polygon([(x,yy-s*70),(x-ww*.45,yy-s*20),(x+ww*.2,yy-s*30)],fill=snow)
            d.rectangle((x-s*10,b-s*40,x+s*10,b),fill='#2A1A2E')
    pines(925,'#1E4A46',off*.6,7,.7,1.0,12,190,'#DDE8F4')
    pines(955,'#0F2E2C',off*1.1,11,1.0,1.35,10,260,'#F4F8FF')
    d.rectangle((0,950,W,H),fill='#E8F0F8')
    return im
def carframe(t):
    im=carbg(t); f=int(round((t-CAR0)*FPS)); f=max(0,min(f,int(7.0*FPS)-1)); l=Image.open(f'{CD}/{f:04d}.png').convert('RGBA'); l=l if l.size==(W,H) else l.resize((W,H),Image.BICUBIC)
    lt=t-CAR0; on=lt>1.15 and not 1.25<lt<1.32
    if on:   # soft beams on the road, under the car (lamp points projected from cars/suv.py, see head_lamps.json)
        m=Image.new('L',(W,H),0); dm=ImageDraw.Draw(m)
        for a_,g_ in(('l1','g1'),('l2','g2')):
            p=LAMPS[a_][f]; q=LAMPS[g_][f]; dx,dy=q[0]-p[0],q[1]-p[1]; L=math.hypot(dx,dy)+1e-6; nx,ny=-dy/L,dx/L
            dm.polygon([(p[0]+nx*8,p[1]+ny*8),(q[0]+nx*420,q[1]+ny*420),(q[0]-nx*420,q[1]-ny*420),(p[0]-nx*8,p[1]-ny*8)],fill=165)
        m=m.filter(ImageFilter.GaussianBlur(22)); im.paste(Image.new('RGB',(W,H),'#FFF6DC'),(0,0),m)
    im.paste(l,(0,0),l)
    if on:
        im=im.convert('RGBA')
        for a_ in('l1','l2'): p=LAMPS[a_][f]; glow(im,p,170,'#FFF1C8',1); glow(im,p,60,'#FFFFFF',1)
        im=im.convert('RGB')
    # falling snow
    d=ImageDraw.Draw(im); rs=np.random.RandomState(3); lt=t-CAR0
    for i in range(70):
        x=(rs.uniform(0,W)-lt*rs.uniform(40,120))%W; y=(rs.uniform(0,H)+lt*rs.uniform(80,160))%H; r=rs.uniform(3,7); d.ellipse((x-r,y-r,x+r,y+r),fill='#FFFFFF')
    return im
LAMPS=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'head_lamps.json')))
BX,BY=int(os.environ.get('BX','190')),int(os.environ.get('BY','1120'))
def frame(t):
    if t<18.9:
        im=partframe(t); brand(im); return im
    if t<25.15:
        car=carframe(t); u=ss(18.9,19.65,t)
        im=wipe(partframe(18.9),car,u) if u<1 else car
        al=1-ss(20.75,20.95,t)
        if al>0:
            l=tlayer(18.9); bb=l.getbbox(); l=l.crop(bb); cx,cy=(bb[0]+bb[2])/2,(bb[1]+bb[3])/2; v=ss(18.95,20.0,t); X,Y=cx+(BX-cx)*v,cy+(BY-cy)*v
            d=ImageDraw.Draw(im); r=140*outb((t-19.75)/.35)*al
            if t>19.75: d.ellipse((X-r-12,Y-r-12,X+r+12,Y+r+12),fill=INK); d.ellipse((X-r,Y-r,X+r,Y+r),fill=NAVY)
            z=(1-.80*v)*.82*al; l=l.resize((max(1,int(l.width*z)),max(1,int(l.height*z))),Image.LANCZOS); im.paste(l,(int(X-l.width/2),int(Y-l.height/2)),l)
        title(im,t,19.75,21.6,None,'IT LIVES IN HERE','behind the headlight lens',INK,INK)
        title(im,t,21.7,23.4,None,'WHICH ONE IS YOURS?','halogen, xenon or LED? comment',INK,INK)
        title(im,t,23.45,25.1,None,'TOMORROW:','what a Stage 1 remap really does',YEL,INK)
        d=ImageDraw.Draw(im); d.rounded_rectangle((50,1400,470,1500),16,fill=NAVY); d.text((70,1430),'PACAR',font=F('H',36),fill=INK,anchor='lm'); d.text((70,1474),'Engine sound: synthetic',font=F('B',28),fill=INK,anchor='lm')
        return im
    base=carframe(t); im=wipe(base,partframe(0,True),ss(25.0,25.95,t)); brand(im); return im
if __name__=='__main__':
    if sys.argv[1]=='s':
        ts=[float(x) for x in sys.argv[2].split(',')]; n=len(ts); c=min(6,n); S=Image.new('RGB',(360*c,640*((n+c-1)//c)))
        for i,t in enumerate(ts): S.paste(frame(t).resize((360,640),Image.LANCZOS),(i%c*360,i//c*640))
        S.save(sys.argv[3])
    elif sys.argv[1]=='f':
        frame(float(sys.argv[2])).save(sys.argv[3])
    else:
        a,b,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for f in range(a,b): p.stdin.write(frame(f/FPS).tobytes())
        p.stdin.close(); p.wait()
