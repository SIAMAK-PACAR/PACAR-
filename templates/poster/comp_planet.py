"""2D poster layer for the planetary gear set Short (cobalt / red / yellow / ivory world, desert at the end). Uses comp.py helpers."""
import sys, os, math, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
import comp as C
from comp import W,H,FPS,F,ss,outb,poly,tw,fit,longshadow
import planet_tl as TL
DUR=27.0; CAR0=19.0; TD=os.environ.get('TD','T'); CD=os.environ.get('CD','CAR')
BG='#3D6EDB'; INK='#FFF5E1'; RED='#F0453A'; YEL='#FFD23F'; MINT='#4FCFB8'; NAVY='#14215A'; DARK='#130A14'
C.NAVY=NAVY; C.CORAL=RED; C.YEL=YEL; C.WHITE=INK
CB=[(150,None),(330,'#2F5CC6'),(46,None),(120,YEL),(46,None),(40,RED)]
CF=[(150,None),(330,'#2A1626'),(46,None),(120,'#6A1A22'),(46,None),(40,'#000000')]
ANG=.30
def bands(t,c0,cols,shift): return C.bands(t,c0,cols,ang=ANG,cx=540,cy=1000,shift=shift)
def wipe(a,b,u):
    if u<=0: return a
    if u>=1: return b
    ux,uy=math.cos(2.1),math.sin(2.1)
    L=1900; c=-L+u*(2*L+420); nx,ny=-uy,ux
    def half(off): return [(540+ux*s+nx*q,960+uy*s+ny*q) for s,q in((-4000,-3000),(c-off,-3000),(c-off,3000),(-4000,3000))]
    out=a.copy()
    for off,col in((0,NAVY),(110,RED),(230,YEL)): poly(out,half(off),col)
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon(half(340),fill=255); out.paste(b,(0,0),m); return out
def fr(t): return max(0,min(int(round(t*FPS)),int(18.95*FPS)))
def tlayer(t):
    im=Image.open(f'{TD}/{fr(t):04d}.png').convert('RGBA'); return im if im.size==(W,H) else im.resize((W,H),Image.BICUBIC)
def pts(t): return json.load(open(f'{TD}/{fr(t):04d}.json'))
def title(im,t,t0,t1,num,l1,sub,col=INK,subc=INK,box=None,y=250): C.title(im,t,t0,t1,num,l1,sub,col,subc,box,y)
def tagabs(im,p,s,X,Y,k,fillc=NAVY,tc=INK,icon=False):
    if k<=0: return
    d=ImageDraw.Draw(im); x,y=p; f=F('H',36); w=tw(f,s)+44+(46 if icon else 0); X=min(max(X,40+w/2),W-140-w/2)
    d.line((x,y,x+(X-x)*k,y+(Y-y)*k),fill=fillc,width=7); d.ellipse((x-12,y-12,x+12,y+12),fill=fillc,outline=INK,width=3)
    if k>.8:
        d.rounded_rectangle((X-w/2,Y-33,X+w/2,Y+33),12,fill=fillc,outline=INK,width=4)
        if icon:
            lx=X-w/2+30; d.rounded_rectangle((lx-14,Y-4,lx+14,Y+20),4,fill=tc); d.arc((lx-10,Y-22,lx+10,Y+6),180,360,fill=tc,width=5); d.text((X+23,Y),s,font=f,fill=tc,anchor='mm')
        else: d.text((X,Y),s,font=f,fill=tc,anchor='mm')
def ell(P,key,r,th):
    c=P[key]; ux=P[key+'x']; uz=P[key+'z']
    return (c[0]+r*(math.cos(th)*(ux[0]-c[0])+math.sin(th)*(uz[0]-c[0])), c[1]+r*(math.cos(th)*(ux[1]-c[1])+math.sin(th)*(uz[1]-c[1])))
def plane(P,r,th):
    c=P['c']; return (c[0]+r*(math.cos(th)*P['ux'][0]+math.sin(th)*P['uz'][0]), c[1]+r*(math.cos(th)*P['ux'][1]+math.sin(th)*P['uz'][1]))
def flowarc(d,P,r,a0,span,sgn,phase,col,vis,w=15):
    """bright curved arrow on the gear plane; dashes march in the turning direction; sgn=+1 counter-clockwise (math)"""
    if vis<=.02: return
    n=40; span*=vis; A=[a0+sgn*span*i/n for i in range(n+1)]
    pts_=[plane(P,r,a) for a in A]
    for i in range(n):
        on=((i/n*span*r*3 - phase)%1.0)<.62
        if on: d.line((pts_[i],pts_[i+1]),fill=NAVY,width=w+8)
    for i in range(n):
        on=((i/n*span*r*3 - phase)%1.0)<.62
        if on: d.line((pts_[i],pts_[i+1]),fill=col,width=w)
    # head
    a=A[-1]; p=plane(P,r,a); q=plane(P,r,a-sgn*.12); tx,ty=p[0]-q[0],p[1]-q[1]; L=math.hypot(tx,ty)+1e-6; tx,ty=tx/L,ty/L; nx,ny=-ty,tx; s=30*vis
    H=[(p[0]+tx*s*1.3,p[1]+ty*s*1.3),(p[0]+nx*s,p[1]+ny*s),(p[0]-nx*s,p[1]-ny*s)]
    d.polygon([(x+(x-p[0])*.35,y+(y-p[1])*.35) for x,y in H],fill=NAVY); d.polygon(H,fill=col)
def sparks(d,P,t,amt):
    if amt<=.05: return
    rs=np.random.RandomState(int(t*30))
    for i in range(int(10*amt)):
        a=rs.uniform(-.6,1.6); p=plane(P,2.95,a); L=rs.uniform(20,70)
        ang=rs.uniform(0,2*math.pi); d.line((p[0],p[1],p[0]+L*math.cos(ang),p[1]+L*math.sin(ang)),fill=[YEL,'#FF8A3C','#FFFFFF'][i%3],width=5)
def partframe(t,loop=False):
    tt=0 if loop else t; bad=ss(12.2,12.75,t)*(1-ss(17.5,18.0,t)) if not loop else 0
    sh=22*math.sin(tt*.8)+40
    a=bands(tt,BG,CB,sh)
    if bad>0: a=wipe(a,bands(tt,DARK,CF,sh),bad) if t<15 else wipe(bands(tt,DARK,CF,sh),a,1-bad)
    l=tlayer(tt)
    if tt<=18.9: longshadow(a,l,'#050307' if bad>.5 else NAVY,L=240)
    a.paste(l,(0,0),l); d=ImageDraw.Draw(a); P=pts(tt)
    # slice: a ring of light runs round the cover rim, then the cover pops off
    if .28<tt<1.15:
        u=ss(.28,.92,tt); w=int(15*(1-ss(.92,1.15,tt))); a0=2.3
        if w>0:
            A=[a0-2*math.pi*u*i/60 for i in range(61)]; Q=[ell(P,'cv',3.03,x) for x in A]
            d.line(Q,fill='#FFFFFF',width=w,joint='curve'); d.line(Q,fill=YEL,width=max(1,w//3))
            X,Y=Q[-1]; r=34*(1-ss(.85,.95,tt)); d.regular_polygon((X,Y,max(1,r)),4,rotation=int(tt*600),fill='#FFFFFF')
    if not loop:
        k=lambda a_,b_: outb((t-a_)/.3)*(1-ss(b_-.15,b_,t)) if a_<t<b_ else 0
        m2,m3,fa,run=TL.modes(t); s,r,c=TL.angles(t); ws,wr,wc=TL.speeds(t)
        # flows: input on the sun (yellow), output on the carrier (mint) or ring (red)
        if 2.3<t<17.4:
            v=ss(2.3,2.8,t)*(1-ss(17.0,17.4,t))
            flowarc(d,P,.80,1.2,2.2,1,s*6,INK,v,13)
            flowarc(d,P,2.18,.15,1.5,1,c*6,MINT,v*(1-m2)*ss(2.6,3.1,t))
            flowarc(d,P,3.32,3.6,1.3,-1 if m2>.5 else 1,-r*6 if m2>.5 else r*6,RED,v*max(m2,m3))
        sparks(d,P,t,TL.slip(t)*1.0)
        tagabs(a,P['sun'],'SUN GEAR',300,520,k(2.6,3.7),'#B87800')
        tagabs(a,P['planet'],'PLANETS',800,520,k(3.7,4.7),RED)
        tagabs(a,P['ring'],'RING HELD',330,525,k(4.7,5.55),NAVY,icon=True)
        tagabs(a,P['pin'],'CARRIER HELD',560,525,k(6.0,8.65),'#11756C',icon=True)
        tagabs(a,P['sun'],'2 PARTS LOCKED',560,525,k(9.3,11.95),NAVY,icon=True)
        tagabs(a,P['ring'],'RING SLIPS BACK',330,525,k(13.4,16.9),'#7A0F18',YEL)
        flowarc(d,P,3.32,1.4,1.1,-1,-r*6,RED,ss(13.2,13.8,t)*(1-ss(16.8,17.3,t)))
    c_,sc=(INK,'#FFD9A8') if bad>.5 else (INK,INK)
    if tt<2.05:
        e=1 if loop or tt<1.85 else 1-ss(1.85,2.05,tt); x=70-int((1-e)*1200)
        d.text((x-4,205),"HOW DOES A",font=F('H',100),fill=INK); d.text((x-6,305),"PLANETARY GEAR",font=fit('H',"PLANETARY GEAR",140,W-200),fill=YEL)
        d.text((x,462),"An 8-speed automatic can use just 4 of these.",font=fit('B',"An 8-speed automatic can use just 4 of these.",54,W-200),fill=INK)
    if not loop:
        title(a,t,2.15,5.6,'1','HOLD THE RING','the sun turns the carrier 3.5x slower',box=RED)
        title(a,t,5.7,8.8,'2','HOLD THE CARRIER','now the ring turns backwards: reverse',box='#11756C')
        title(a,t,8.9,12.1,'3','LOCK TWO TOGETHER','it all turns as one block: 1 to 1',box='#B87800')
        title(a,t,12.55,15.0,None,'OLD OR LOW FLUID?','the clutch that holds the ring can slip',c_,sc)
        title(a,t,15.1,17.5,None,'REVS FLARE?','engine revs, the car barely pulls',c_,sc)
        title(a,t,17.85,19.3,None,'SERVICE THE FLUID','gearbox oil as the schedule says')
        if 2.3<t<17.6:
            q=outb((t-2.3)/.35)*(1-ss(17.35,17.6,t)); y=1400+int((1-q)*500); vin,vout=TL.counter(t)
            X0,X1=380,940; d.rounded_rectangle((X0,y,X1,y+100),20,fill='#000000' if bad>.5 else NAVY,outline=INK,width=6)
            so=f'{int(round(vout/10))*10:,}'.replace('-','–')
            d.text((X0+26,y+52),so,font=F('H',66),fill=YEL if bad<.5 else '#FFB14A',anchor='lm')
            d.text((X1-24,y+34),'OUT RPM',font=F('H',28),fill=INK,anchor='rm')
            d.text((X1-24,y+72),f'IN {int(round(vin/10))*10:,}',font=F('H',28),fill=(MINT if vin<3600 else '#FF6A55'),anchor='rm')
    return a
def brand(im,col=INK): ImageDraw.Draw(im).text((70,1500),'PACAR',font=F('H',40),fill=col,anchor='lm')
def carbg(t):
    im=Image.new('RGB',(W,H),'#2B59C9'); d=ImageDraw.Draw(im)
    for y,c in((0,'#3D6EDB'),(140,'#7E9FE8'),(220,'#A9C0F2'),(480,'#F7D9A0'),(590,'#F2B46C'),(700,'#F7CF8E')): d.rectangle((0,y,W,H),fill=c)
    lt=t-CAR0; sp=max(0,lt-3.5); off=14*lt+160*sp**1.3
    d.ellipse((650-4*lt,560,930-4*lt,840),fill='#FFE7A6')
    for i,yy in enumerate((650,700,742)): d.rectangle((600,yy,980,yy+12+i*4),fill='#F7CF8E')
    def mesas(base,col,top,o,seed,hmin,hmax):
        r=np.random.RandomState(seed); x=-(o%2200)-500
        while x<W+500:
            w=r.uniform(220,460); h=r.uniform(hmin,hmax); sl=r.uniform(40,90)
            d.polygon([(x,base+400),(x+sl,base-h),(x+w-sl,base-h),(x+w,base+400)],fill=col)
            d.polygon([(x+sl,base-h),(x+w-sl,base-h),(x+w-sl*.92,base-h+22),(x+sl*.92,base-h+22)],fill=top)
            d.polygon([(x+sl*1.5,base-h+70),(x+w-sl*1.5,base-h+70),(x+w-sl*1.4,base-h+84),(x+sl*1.4,base-h+84)],fill=top)
            x+=w+r.uniform(60,260)
    mesas(905,'#D98A5A','#F2B27E',off*.35,3,140,260)
    mesas(935,'#A8463A','#D9714E',off*.8,8,70,170)
    def cactus(x,base,s,col):
        d.rounded_rectangle((x-9*s,base-120*s,x+9*s,base),9*s,fill=col)
        d.rounded_rectangle((x-34*s,base-82*s,x-22*s,base-40*s),6*s,fill=col); d.rectangle((x-34*s,base-48*s,x,base-38*s),fill=col)
        d.rounded_rectangle((x+20*s,base-96*s,x+32*s,base-56*s),6*s,fill=col); d.rectangle((x,base-64*s,x+32*s,base-54*s),fill=col)
    r=np.random.RandomState(4); o=off*1.2
    for i in range(14):
        x=(i*260+r.uniform(0,120)-o)%(14*260)-200
        cactus(x,950+r.uniform(-8,8),r.uniform(.5,.85),'#6A2A2A')
    return im
def carframe(t):
    im=carbg(t); f=int(round((t-CAR0)*FPS)); f=max(0,min(f,int(7.0*FPS)-1)); l=Image.open(f'{CD}/{f:04d}.png').convert('RGBA'); l=l if l.size==(W,H) else l.resize((W,H),Image.BICUBIC); im.paste(l,(0,0),l); return im
BX,BY=int(os.environ.get('BX','448')),int(os.environ.get('BY','1166'))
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
        title(im,t,19.75,21.6,None,'IT LIVES IN HERE','inside the automatic gearbox',NAVY,NAVY)
        title(im,t,22.75,25.1,None,'AUTO OR MANUAL?','tell us in the comments',NAVY,NAVY)
        d=ImageDraw.Draw(im); d.rounded_rectangle((50,1440,470,1540),16,fill=NAVY); d.text((70,1470),'PACAR',font=F('H',36),fill=INK,anchor='lm'); d.text((70,1514),'Engine sound: synthetic',font=F('B',28),fill=INK,anchor='lm')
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
