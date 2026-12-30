"""2D poster layer for the anti-roll bar Short (mint / mustard / tomato world, coast at the end). Uses comp.py helpers."""
import sys, os, math, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
import comp as C
from comp import W,H,FPS,F,ss,outb,poly,tw,fit,longshadow
import arb_tl as TL
DUR=27.0; CAR0=19.0; TD=os.environ.get('TD','T'); CD=os.environ.get('CD','CAR')
BG='#CDEBD9'; INK='#0D2B24'; FOREST='#0E5E4B'; MUST='#F2B134'; TOM='#E5503A'; WHITE='#FFF6E0'; DARK='#0B1C2C'; DSTR='#1F4E5F'
C.NAVY=INK; C.CORAL=TOM; C.YEL=MUST; C.WHITE=WHITE
CB=[(150,None),(300,MUST),(46,None),(120,TOM),(46,None),(40,FOREST)]
CF=[(150,None),(300,DSTR),(46,None),(120,TOM),(46,None),(40,'#050E17')]
ANG=.36
KN=TL.knocks()
def bands(t,c0,cols,shift): return C.bands(t,c0,cols,ang=ANG,cx=540,cy=980,shift=shift)
def wipe(a,b,u):
    if u<=0: return a
    if u>=1: return b
    ux,uy=math.cos(-.5),math.sin(-.5)*-1   # mirrored direction vs the turbo video
    ux,uy=-math.cos(.5),-math.sin(.5)
    L=1900; c=-L+u*(2*L+420); nx,ny=-uy,ux
    def half(off): return [(540+ux*s+nx*q,960+uy*s+ny*q) for s,q in((-4000,-3000),(c-off,-3000),(c-off,3000),(-4000,3000))]
    out=a.copy()
    for off,col in((0,INK),(110,TOM),(230,MUST)): poly(out,half(off),col)
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon(half(340),fill=255); out.paste(b,(0,0),m); return out
def tlayer(t):
    f=max(0,min(int(round(t*FPS)),int(18.95*FPS))); im=Image.open(f'{TD}/{f:04d}.png').convert('RGBA'); return im if im.size==(W,H) else im.resize((W,H),Image.BICUBIC)
def pts(t):
    f=max(0,min(int(round(t*FPS)),int(18.95*FPS))); d=json.load(open(f'{TD}/{f:04d}.json'))
    if not (C.W==W): pass
    return d
def title(im,t,t0,t1,num,l1,sub,col=INK,subc=INK,box=None,y=250): C.title(im,t,t0,t1,num,l1,sub,col,subc,box,y)
def tag(im,p,s,dx,dy,k,fillc=INK,tc=WHITE): C.tag(im,p,s,dx,dy,k,fillc,tc)
def arrow(d,x,y,up,s,col):
    """flat block arrow, up or down, centred at x,y"""
    k=-1 if up else 1; w=26*s; h=70*s
    d.polygon([(x-w*.55,y-k*h*.1),(x+w*.55,y-k*h*.1),(x+w*.55,y-k*h*.5),(x-w*.55,y-k*h*.5)],fill=col)
    d.polygon([(x-w*1.3,y-k*h*.1),(x+w*1.3,y-k*h*.1),(x,y+k*h*.55)],fill=col)
def burst(d,x,y,r,col,rot=0):
    P=[]
    for i in range(16):
        a=rot+i*math.pi/8; q=r if i%2==0 else r*.48; P.append((x+q*math.cos(a),y+q*math.sin(a)))
    d.polygon(P,fill=col)
def partframe(t,loop=False):
    tt=0 if loop else t; bad=ss(12.2,12.75,t)*(1-ss(17.5,18.0,t)) if not loop else 0
    sh=22*math.sin(tt*.8)+60
    a=bands(tt,BG,CB,sh)
    if bad>0: a=wipe(a,bands(tt,DARK,CF,sh),bad) if t<15 else wipe(bands(tt,DARK,CF,sh),a,1-bad)
    l=tlayer(tt)
    if tt<=18.9: longshadow(a,l,'#050E17' if bad>.5 else FOREST,L=260)
    a.paste(l,(0,0),l); d=ImageDraw.Draw(a)
    # slice line along the bar
    if .30<tt<1.15:
        u=ss(.30,.95,tt); x0,y0,x1,y1=-120,700,1200,1290; X,Y=x0+(x1-x0)*u,y0+(y1-y0)*u; w=int(16*(1-ss(.95,1.15,tt)))
        if w>0: d.line((x0,y0,X,Y),fill='#FFFFFF',width=w); d.line((x0,y0,X,Y),fill=TOM,width=max(1,w//3)); r=34*(1-ss(.9,1.0,tt)); d.regular_polygon((X,Y,max(1,r)),4,rotation=int(tt*600),fill='#FFFFFF')
    if not loop:
        P=pts(tt); k=lambda a_,b_: outb((t-a_)/.3)*(1-ss(b_-.15,b_,t)) if a_<t<b_ else 0
        tag(a,P['bushR'],'RUBBER BUSHING',-230,150,k(2.9,4.15)); tag(a,P['linkR'],'DROP LINK',-330,60,k(4.0,5.1),'#B8501C')
        tag(a,P['barmid'],'IT TWISTS',0,200,k(6.5,8.5),TOM); tag(a,P['linkR'],'WORN LINK',-300,90,k(13.0,15.0),TOM); tag(a,P['linkR'],'LINK LET GO',-300,90,k(15.7,17.3),TOM)
        # up/down arrows at the bar ends while it twists
        _,_,eA,eB=TL.wheels(t); liftR,liftL=eA,eB
        av=ss(5.6,6.1,t)*(1-ss(11.7,12.1,t))
        if av>0:
            for key,lf,dx in(('eyeR',liftR,-95),('eyeL',liftL,95)):
                if abs(lf)>.06:
                    x,y=P[key]; arrow(d,x+dx,y-10,lf>0,av,MUST if lf>0 else TOM)
        # knocks of the worn link
        for kt in KN:
            u=(t-kt)/.22
            if 0<=u<1:
                x,y=P['linkR']; burst(d,x+10,y,70*(.5+.5*u)*(1-u*.4),'#FFFFFF',kt); burst(d,x+10,y,44*(.5+.5*u),MUST,kt+.2)
        if 13.0<t<15.0:
            q=outb((t-13.05)/.25)*(1-ss(14.8,15.0,t)); f=F('H',int(64*q)+1); d.text((300,1110),'CLUNK!',font=f,fill=MUST,anchor='mm')
    c,sc=(WHITE,'#FFD9A8') if bad>.5 else (INK,INK)
    if tt<2.05:
        e=1 if loop or tt<1.85 else 1-ss(1.85,2.05,tt); x=70-int((1-e)*1200)
        d.text((x-4,205),"WHAT DOES THIS",font=fit('H',"WHAT DOES THIS",112,W-190),fill=INK); d.text((x-6,322),"STEEL BAR DO?",font=fit('H',"STEEL BAR DO?",150,W-190),fill=TOM)
        d.text((x,480),"1 bar ties the left + right wheel.",font=fit('B',"1 bar ties the left + right wheel.",54,W-190),fill=INK)
    if not loop:
        title(a,t,2.15,5.2,'1','BUMP: BOTH UP','the bar just turns in its bushings')
        title(a,t,5.3,8.6,'2','CORNER: ONE UP','outside up, inside down: it twists',box='#C26A00')
        title(a,t,8.7,12.1,'3','IT TWISTS BACK','fighting the lean, so the car stays flatter',box=FOREST)
        title(a,t,12.55,15.0,None,'WORN DROP LINK?','it clunks and rattles over bumps',c,sc)
        title(a,t,15.1,17.5,None,'MORE BODY LEAN','a loose bar cannot twist, so it cannot help',c,sc)
        title(a,t,17.85,19.3,None,'CHECK THE LINKS','have links + bushings checked at service')
        if 2.3<t<17.6:
            q=outb((t-2.3)/.35)*(1-ss(17.35,17.6,t)); y=1325+int((1-q)*500); v=TL.twist_deg(t); s=f'{v:4.1f}°'
            d.rounded_rectangle((70,y,600,y+135),20,fill='#050E17' if bad>.5 else INK,outline=WHITE,width=6); d.text((100,y+68),s,font=F('H',80),fill=MUST if bad<.5 else '#FF7A5C',anchor='lm'); d.text((578,y+86),'BAR TWIST',font=F('H',30),fill=WHITE,anchor='rm')
    return a
def brand(im,col=INK): ImageDraw.Draw(im).text((70,1500),'PACAR',font=F('H',40),fill=col,anchor='lm')
HL=[(0,.55),(.08,.30),(.2,.18),(.34,.32),(.42,.62),(.5,.70),(.62,.40),(.72,.22),(.86,.34),(.95,.66),(1.05,.60),(1.2,.3),(1.4,.62)]
def carbg(t):
    im=Image.new('RGB',(W,H),'#1F6F78'); d=ImageDraw.Draw(im)
    for y,c in((0,'#1F6F78'),(210,'#2E8A8C'),(390,'#6FB9AE'),(540,'#BFE0C6'),(650,'#F6E7C1'),(720,'#FFD49A')): d.rectangle((0,y,W,H),fill=c)
    lt=t-CAR0; sp=max(0,lt-3.5); off=14*lt+130*sp**1.3
    d.ellipse((540-4*lt,450,900-4*lt,810),fill='#FFF1C9')
    d.rectangle((0,700,W,H),fill='#1E5F74')
    for i,y in enumerate((712,728,750,778,812,852,898)):
        for j in range(-1,8):
            x=(j*230+(i*97)-(off*(.25+.18*i)))%1610-260; d.rounded_rectangle((x,y,x+90+34*i,y+6+i),4,fill='#5FA3AE' if i%2 else '#E9F1DE')
    # low islands on the horizon, slow parallax
    for k_,(x0,w0,h0) in enumerate(((80,330,62),(620,260,44),(1100,420,70),(1700,300,50))):
        x=(x0-off*.35)%2200-400; d.polygon([(x,704),(x+w0*.25,704-h0*.8),(x+w0*.45,704-h0),(x+w0*.7,704-h0*.6),(x+w0,704)],fill='#2F7A68')
    # cliff on the left, closer
    x=(-off*.9)%2600-700
    d.polygon([(x,930),(x+60,760),(x+180,690),(x+330,700),(x+470,800),(x+560,930)],fill=FOREST); d.polygon([(x+180,690),(x+330,700),(x+300,740),(x+200,735)],fill='#E9C27E')
    return im
def carframe(t):
    im=carbg(t); f=int(round((t-CAR0)*FPS)); f=max(0,min(f,int(7.0*FPS)-1)); l=Image.open(f'{CD}/{f:04d}.png').convert('RGBA'); l=l if l.size==(W,H) else l.resize((W,H),Image.BICUBIC); im.paste(l,(0,0),l); return im
BX,BY=341,1196
def frame(t):
    if t<18.9:
        im=partframe(t); brand(im,WHITE if 12.5<t<17.75 else INK); return im
    if t<25.15:
        car=carframe(t); u=ss(18.9,19.65,t)
        im=wipe(partframe(18.9),car,u) if u<1 else car
        al=1-ss(20.75,20.95,t)
        if al>0:
            l=tlayer(18.9); bb=l.getbbox(); l=l.crop(bb); cx,cy=(bb[0]+bb[2])/2,(bb[1]+bb[3])/2; v=ss(18.95,20.0,t); X,Y=cx+(BX-cx)*v,cy+(BY-cy)*v
            d=ImageDraw.Draw(im); r=150*outb((t-19.75)/.35)*al
            if t>19.75: d.ellipse((X-r-12,Y-r-12,X+r+12,Y+r+12),fill=WHITE); d.ellipse((X-r,Y-r,X+r,Y+r),fill=MUST)
            z=(1-.80*v)*.78*al; l=l.resize((max(1,int(l.width*z)),max(1,int(l.height*z))),Image.LANCZOS); im.paste(l,(int(X-l.width/2),int(Y-l.height/2)),l)
        title(im,t,19.75,21.6,None,'IT LIVES DOWN HERE','across the front axle, under the engine',WHITE,WHITE)
        title(im,t,22.75,25.1,None,'DOES YOUR CAR LEAN?','tell us in the comments',WHITE,WHITE)
        d=ImageDraw.Draw(im); d.rounded_rectangle((50,1440,470,1540),16,fill=INK); d.text((70,1470),'PACAR',font=F('H',36),fill=WHITE,anchor='lm'); d.text((70,1514),'Engine sound: synthetic',font=F('B',28),fill=WHITE,anchor='lm')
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
