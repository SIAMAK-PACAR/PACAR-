"""2D poster layer for the blow-off valve Short (apricot / purple / turquoise / magenta / butter world, dusk racetrack at the end).
Tuning Truth: MYTH (red) vs TRUTH (green). Uses comp.py helpers."""
import sys, os, math, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
import comp as C
from comp import W,H,FPS,F,ss,outb,poly,tw,fit,longshadow
import bov_tl as TL
DUR=27.0; CAR0=19.0; TD=os.environ.get('TD','T'); CD=os.environ.get('CD','CAR')
BG='#FFA766'; INK='#2A1846'; WHITE='#FFF7EA'; MAG='#F0457E'; TURQ='#19B3A6'; BUT='#FFE27A'; DARK='#150C24'; MYTH='#E8383D'; TRUTH='#2BB673'
C.NAVY=INK; C.CORAL=MAG; C.YEL=BUT; C.WHITE=WHITE
CB=[(150,None),(300,BUT),(46,None),(110,MAG),(46,None),(40,INK)]
CF=[(150,None),(300,'#2A1846'),(46,None),(110,'#5A0F2E'),(46,None),(40,'#000000')]
ANG=-.42
def bands(t,c0,cols,shift): return C.bands(t,c0,cols,ang=ANG,cx=540,cy=1020,shift=shift)
def wipe(a,b,u):
    if u<=0: return a
    if u>=1: return b
    ux,uy=math.cos(-.9),math.sin(-.9)
    L=1900; c=-L+u*(2*L+420); nx,ny=-uy,ux
    def half(off): return [(540+ux*s+nx*q,960+uy*s+ny*q) for s,q in((-4000,-3000),(c-off,-3000),(c-off,3000),(-4000,3000))]
    out=a.copy()
    for off,col in((0,INK),(110,MAG),(230,BUT)): poly(out,half(off),col)
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon(half(340),fill=255); out.paste(b,(0,0),m); return out
def fr(t): return max(0,min(int(round(t*FPS)),int(18.95*FPS)))
def tlayer(t):
    im=Image.open(f'{TD}/{fr(t):04d}.png').convert('RGBA'); return im if im.size==(W,H) else im.resize((W,H),Image.BICUBIC)
def pts(t): return json.load(open(f'{TD}/{fr(t):04d}.json'))
def title(im,t,t0,t1,num,l1,sub,col=INK,subc=INK,box=None,y=250): C.title(im,t,t0,t1,num,l1,sub,col,subc,box,y)
def tagabs(im,p,s,X,Y,k,fillc=INK,tc=WHITE):
    if k<=0: return
    d=ImageDraw.Draw(im); x,y=p; f=F('H',36); w=tw(f,s)+44; X=min(max(X,40+w/2),W-140-w/2)
    d.line((x,y,x+(X-x)*k,y+(Y-y)*k),fill=fillc,width=7); d.ellipse((x-12,y-12,x+12,y+12),fill=fillc,outline=WHITE,width=3)
    if k>.8: d.rounded_rectangle((X-w/2,Y-33,X+w/2,Y+33),12,fill=fillc,outline=WHITE,width=4); d.text((X,Y),s,font=f,fill=tc,anchor='mm')
def arrow(d,p,dy,col,s=1.0,lbl=None):
    """fat vertical arrow at p pointing up (dy<0) or down (dy>0); s = size 0..1"""
    if s<=.03: return
    x,y=p; L=95*s; w=20*s; hd=44*s; sg=1 if dy>0 else -1
    y0=y-sg*L/2; y1=y+sg*L/2
    for c,e in((INK,7),(col,0)):
        d.rectangle((x-w-e,min(y0,y1-sg*hd)-e,x+w+e,max(y0,y1-sg*hd)+e),fill=c)
        d.polygon([(x-hd-e*1.4,y1-sg*hd-sg*e*.5),(x+hd+e*1.4,y1-sg*hd-sg*e*.5),(x,y1+sg*e*1.4)],fill=c)
def pill(d,x,y,s,fillc,tc=WHITE,size=44):
    f=F('H',size); w=tw(f,s)+50; d.rounded_rectangle((x,y-size*.75,x+w,y+size*.75),18,fill=fillc,outline=WHITE,width=4); d.text((x+w/2,y),s,font=f,fill=tc,anchor='mm'); return w
def slide(t,t0,t1):
    if not t0<=t<t1: return None
    e=outb((t-t0)/.35); q=ss(t1-.18,t1,t); return int(-60*(1-e))-int(q*1200)
def partframe(t,loop=False):
    tt=0 if loop else t; bad=ss(12.2,12.75,t)*(1-ss(17.5,18.0,t)) if not loop else 0
    sh=22*math.sin(tt*.8)+30
    a=bands(tt,BG,CB,sh)
    if bad>0: a=wipe(a,bands(tt,DARK,CF,sh),bad) if t<15 else wipe(bands(tt,DARK,CF,sh),a,1-bad)
    l=tlayer(tt)
    if tt<=18.9: longshadow(a,l,'#07040C' if bad>.5 else INK,L=130)
    a.paste(l,(0,0),l); d=ImageDraw.Draw(a); P=pts(tt)
    # slice: a vertical blade of light runs down the valve axis, then the front half tips over and falls
    if .28<tt<1.15:
        u=ss(.28,.92,tt); w=int(16*(1-ss(.92,1.15,tt))); x0,y0=P['top'][0],P['top'][1]-160; x1,y1=P['bot'][0],P['bot'][1]+120
        X,Y=x0+(x1-x0)*u,y0+(y1-y0)*u
        if w>0:
            d.line((x0,y0,X,Y),fill='#FFFFFF',width=w); d.line((x0,y0,X,Y),fill=BUT,width=max(1,w//3))
            r=34*(1-ss(.85,.95,tt)); d.regular_polygon((X,Y,max(1,r)),4,rotation=int(tt*600),fill='#FFFFFF')
    if not loop:
        k=lambda a_,b_: outb((t-a_)/.3)*(1-ss(b_-.15,b_,t)) if a_<t<b_ else 0
        th=TL.thr(t); li=TL.lift(t); b=TL.boost(t)
        # pressure arrows on the piston: boost pushes up from below; on the gas the same boost pushes down on top (+ spring)
        v=ss(2.4,2.9,t)*(1-ss(17.2,17.6,t))
        up=min(1,b*1.3)*v
        pu=(P['under'][0],P['under'][1]+10); arrow(d,pu,-1,'#7FE3F5',up*.75)
        top=(P['ptop'][0],P['ptop'][1]-55)
        if th>.5: arrow(d,top,+1,'#7FE3F5',up*th*.75)
        else: arrow(d,top,-1,MAG,.75*v*(1-th)*min(1,TL.vac(t)*1.5))
        tagabs(a,P['spring'],'SPRING',230,490,k(3.5,4.4),'#B87800')
        tagabs(a,P['piston'],'PISTON',210,490,k(4.4,5.25),MAG)
        tagabs(a,P['hose'],'HOSE TO ENGINE SIDE',560,490,k(5.25,6.15),INK)
        tagabs(a,P['plate'],'THROTTLE SHUT',800,490,k(6.35,7.6),'#11756C')
        tagabs(a,P['hose'],'VACUUM PULLS',760,490,k(7.6,9.1),MAG)
        # 3: the air does not go back into the turbo: reverse arrows at the left, crossed out
        if 9.25<t<12.1:
            q=outb((t-9.25)/.3)*(1-ss(11.95,12.1,t)); x,y=max(40,P['pipeL'][0]+70),P['pipeL'][1]
            for i in range(3):
                xx=x+i*70*q; d.polygon([(xx,y),(xx+46,y-30),(xx+46,y+30)],fill=MYTH,outline=INK)
            d.line((x-14,y-44,x+190*q,y+44),fill=INK,width=12); d.line((x-14,y+44,x+190*q,y-44),fill=INK,width=12)
            tagabs(a,(x+90,y-40),'NOT BACK INTO THE TURBO',420,490,q,MYTH)
        # fault: metered air thrown away -> too much fuel
        tagabs(a,P['mouth'],'MEASURED AIR LOST',330,490,k(15.45,17.4),MYTH,WHITE)
        # where the pipe comes from and goes to
        pl=(max(70,P['pipeL'][0]+40),P['pipeL'][1]); prr=(min(W-160,P['pipeR'][0]-40),P['pipeR'][1])
        tagabs(a,pl,'FROM TURBO',230,490,k(2.3,3.5),INK); tagabs(a,prr,'TO ENGINE',800,490,k(2.3,3.5),INK)
    c_,sc=(WHITE,'#FFD9A8') if bad>.5 else (INK,INK)
    if tt<2.05:
        e=1 if loop or tt<1.85 else 1-ss(1.85,2.05,tt); x=70-int((1-e)*1200)
        d.text((x-4,205),"DOES THAT PSSSH",font=fit('H',"DOES THAT PSSSH",104,W-220),fill=INK); d.text((x-6,318),"ADD POWER?",font=fit('H',"ADD POWER?",150,W-220),fill=WHITE)
        d.text((x,498),"Lift off at 1 bar of boost. Where does it go?",font=fit('B',"Lift off at 1 bar of boost. Where does it go?",52,W-220),fill=INK)
    if not loop:
        title(a,t,2.15,6.1,'1','ON THE GAS: SHUT','same boost on both sides, the spring wins',box=MAG)
        title(a,t,6.2,9.1,'2','LIFT OFF: IT OPENS','vacuum above pulls the piston up',box='#11756C')
        title(a,t,9.2,12.1,'3','TRAPPED AIR ESCAPES','that is the psssh you hear',box='#B87800')
        x=slide(t,12.55,15.0)
        if x is not None:
            X=70+x; pw=pill(d,X,280,'MYTH',MYTH); d.text((X+pw+22,280),'A LOUD BOV',font=F('H',68),fill=WHITE,anchor='lm'); d.text((X,362),'ADDS POWER',font=F('H',68),fill='#FFB3B3',anchor='lm')
            if t>13.5:
                y=452; pw=pill(d,X,y,'TRUTH',TRUTH); d.text((X+pw+22,y),"IT'S SHUT",font=F('H',68),fill=WHITE,anchor='lm')
                d.text((X,y+72),'whenever you are on the gas',font=fit('B','whenever you are on the gas',50,W-200),fill='#CFF5DF',anchor='lm')
        title(a,t,15.1,17.5,None,'HICCUP WHEN YOU LIFT?','with an airflow meter it can run rich',c_,sc)
        if 12.6<t<17.5: d.text((70,1418),'Check your local',font=F('B',26),fill='#CBBFE6'); d.text((70,1448),'road laws',font=F('B',26),fill='#CBBFE6')
        title(a,t,17.85,19.3,None,'CHECK THE HOSE','a split hose stops it working right')
        if 2.3<t<17.6:
            q=outb((t-2.3)/.35)*(1-ss(17.35,17.6,t)); y=1400+int((1-q)*500); v=TL.counter(t); th=TL.thr(t)
            X0,X1=330,940; d.rounded_rectangle((X0,y,X1,y+100),20,fill='#000000' if bad>.5 else INK,outline=WHITE,width=6)
            d.text((X0+26,y+52),f'{v:.1f}',font=F('H',70),fill=BUT if bad<.5 else '#FFB14A',anchor='lm')
            d.text((X0+150,y+55),'BAR',font=F('H',34),fill=WHITE,anchor='lm')
            d.text((X1-24,y+34),'BOOST',font=F('H',28),fill=WHITE,anchor='rm')
            d.text((X1-24,y+72),'THROTTLE '+('OPEN' if th>.5 else 'SHUT'),font=F('H',28),fill=('#7FE3F5' if th>.5 else '#FF6FA8'),anchor='rm')
    return a
def brand(im,col=INK): ImageDraw.Draw(im).text((70,1500),'PACAR',font=F('H',40),fill=col,anchor='lm')
def carbg(t):
    im=Image.new('RGB',(W,H),'#2A1846'); d=ImageDraw.Draw(im)
    for y,c in((0,'#3B2370'),(150,'#5E2F8C'),(260,'#A23C8E'),(400,'#E0577A'),(520,'#FF8A5E'),(640,'#FFB36B')): d.rectangle((0,y,W,H),fill=c)
    lt=t-CAR0; sp=max(0,lt-3.5); off=14*lt+170*sp**1.3
    d.ellipse((150+3*lt,520,450+3*lt,820),fill='#FFE2A0')
    for i,yy in enumerate((660,705,745)): d.rectangle((100,yy,520,yy+10+i*4),fill='#FFB36B')
    # far hills
    r=np.random.RandomState(2); o=off*.25; x=-(o%1800)-400
    pts=[]
    while x<W+600: pts.append((x,880-r.uniform(40,120))); x+=r.uniform(160,300)
    d.polygon([(pts[0][0],1000)]+pts+[(pts[-1][0],1000)],fill='#7A3A86')
    # grandstand + pit buildings + floodlight towers (mid layer)
    o=off*.7; seg=1500
    for k in range(-1,3):
        x0=k*seg-(o%seg)
        d.polygon([(x0+80,960),(x0+80,800),(x0+620,740),(x0+620,960)],fill='#3B1E5C')
        for j in range(7): d.line((x0+80,800+j*22,x0+620,740+j*22+ (0)),fill='#552C7E',width=6)
        d.rectangle((x0+60,730,x0+650,746),fill='#22113A'); d.polygon([(x0+60,730),(x0+650,730),(x0+600,700),(x0+110,700)],fill='#22113A')
        d.rectangle((x0+760,860,x0+1180,960),fill='#2F1850')
        for j in range(8): d.rectangle((x0+780+j*50,885,x0+810+j*50,920),fill='#FFD27A')
        for tx in(x0+700,x0+1300):
            d.rectangle((tx-7,620,tx+7,960),fill='#22113A'); d.rectangle((tx-46,600,tx+46,640),fill='#22113A')
            for j in range(4): d.ellipse((tx-40+j*21,606,tx-24+j*21,622),fill='#FFF3C4')
    # fence / tyre wall in front
    o=off*1.1; d.rectangle((0,950,W,975),fill='#1B0F2E')
    for i in range(30):
        x=(i*90-o)%2700-100; d.rectangle((x,950,x+44,975),fill=['#E8383D','#FFF1D0'][i%2])
    return im
def carframe(t):
    im=carbg(t); f=int(round((t-CAR0)*FPS)); f=max(0,min(f,int(7.0*FPS)-1)); l=Image.open(f'{CD}/{f:04d}.png').convert('RGBA'); l=l if l.size==(W,H) else l.resize((W,H),Image.BICUBIC); im.paste(l,(0,0),l); return im
BX,BY=int(os.environ.get('BX','316')),int(os.environ.get('BY','1118'))
def frame(t):
    if t<18.9:
        im=partframe(t); brand(im,WHITE if 12.5<t<17.75 else INK); return im
    if t<25.15:
        car=carframe(t); u=ss(18.9,19.65,t)
        im=wipe(partframe(18.9),car,u) if u<1 else car
        al=1-ss(20.75,20.95,t)
        if al>0:
            l=tlayer(18.9); bb=l.getbbox(); l=l.crop(bb); cx,cy=(bb[0]+bb[2])/2,(bb[1]+bb[3])/2; v=ss(18.95,20.0,t); X,Y=cx+(BX-cx)*v,cy+(BY-cy)*v
            d=ImageDraw.Draw(im); r=140*outb((t-19.75)/.35)*al
            if t>19.75: d.ellipse((X-r-12,Y-r-12,X+r+12,Y+r+12),fill=WHITE); d.ellipse((X-r,Y-r,X+r,Y+r),fill=INK)
            z=(1-.80*v)*.85*al; l=l.resize((max(1,int(l.width*z)),max(1,int(l.height*z))),Image.LANCZOS); im.paste(l,(int(X-l.width/2),int(Y-l.height/2)),l)
        title(im,t,19.75,21.6,None,'IT LIVES IN HERE','between the turbo and the throttle',WHITE,WHITE)
        title(im,t,22.75,25.1,None,'PSSSH OR FLUTTER?','tell us in the comments',WHITE,WHITE)
        d=ImageDraw.Draw(im)
        if 22.9<t<25.1: pill(d,70+(slide(t,22.9,25.1) or 0),560,'TOMORROW: THE ROTARY ENGINE',BUT,INK,36)
        d.rounded_rectangle((50,1440,470,1540),16,fill=INK); d.text((70,1470),'PACAR',font=F('H',36),fill=WHITE,anchor='lm'); d.text((70,1514),'Engine sound: synthetic',font=F('B',28),fill=WHITE,anchor='lm')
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
