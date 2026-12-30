"""2D poster layer for the DPF Short (lilac / plum / amber / teal world, night city at the end). Uses comp.py helpers."""
import sys, os, math, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
import comp as C
from comp import W,H,FPS,F,ss,outb,poly,tw,fit,longshadow
import dpf_tl as TL
DUR=27.0; CAR0=19.0; TD=os.environ.get('TD','T'); CD=os.environ.get('CD','CAR')
BG='#E2D6F3'; INK='#22123F'; FOREST='#1FA79A'; MUST='#FFAE3C'; TOM='#7A4FC4'; WHITE='#FFF8EC'; DARK='#141218'; DSTR='#34303F'
C.NAVY=INK; C.CORAL=TOM; C.YEL=MUST; C.WHITE=WHITE
CB=[(170,None),(300,'#C2ACE8'),(46,None),(120,MUST),(46,None),(40,FOREST)]
CF=[(170,None),(300,DSTR),(46,None),(120,'#8A5A1C'),(46,None),(40,'#000000')]
ANG=-.12
def bands(t,c0,cols,shift): return C.bands(t,c0,cols,ang=ANG,cx=540,cy=980,shift=shift)
def wipe(a,b,u):
    if u<=0: return a
    if u>=1: return b
    ux,uy=math.cos(-.5),math.sin(-.5)*-1   # mirrored direction vs the turbo video
    ux,uy=math.cos(1.25),math.sin(1.25)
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
    # slice line along the filter's axis
    if .30<tt<1.15:
        u=ss(.30,.95,tt); x0,y0,x1,y1=-120,1480,1200,560; X,Y=x0+(x1-x0)*u,y0+(y1-y0)*u; w=int(16*(1-ss(.95,1.15,tt)))
        if w>0: d.line((x0,y0,X,Y),fill='#FFFFFF',width=w); d.line((x0,y0,X,Y),fill=MUST,width=max(1,w//3)); r=34*(1-ss(.9,1.0,tt)); d.regular_polygon((X,Y,max(1,r)),4,rotation=int(tt*600),fill='#FFFFFF')
    if not loop:
        P=pts(tt); k=lambda a_,b_: outb((t-a_)/.3)*(1-ss(b_-.15,b_,t)) if a_<t<b_ else 0
        tag(a,P['plug'],'BLOCKED END',-80,-330,k(3.0,5.4),'#B85A0A'); tag(a,P['wall'],'POROUS WALL',120,-420,k(6.0,8.5),TOM)
        tag(a,P['soot'],'SOOT',-120,330,k(6.9,8.6),'#141218'); tag(a,P['soot'],'CLOGGED',-120,330,k(13.2,15.0),'#141218',MUST)
    c,sc=(WHITE,'#FFD9A8') if bad>.5 else (INK,INK)
    if tt<2.05:
        e=1 if loop or tt<1.85 else 1-ss(1.85,2.05,tt); x=70-int((1-e)*1200)
        d.text((x-4,205),"WHAT'S INSIDE",font=fit('H',"WHAT'S INSIDE",112,W-190),fill=INK); d.text((x-6,318),"A DPF?",font=F('H',150),fill=TOM)
        d.text((x,500),"Soot burns off in it at about 600 °C.",font=fit('B',"Soot burns off in it at about 600 °C.",54,W-190),fill=INK)
    if not loop:
        title(a,t,2.15,5.6,'1','SOOTY GAS IN','every other channel is blocked at the end')
        title(a,t,5.7,8.8,'2','THROUGH THE WALL','gas squeezes through, soot stays behind',box='#C26A00')
        title(a,t,8.9,12.1,'3','BURN IT OFF','hot exhaust burns the soot away',box=FOREST)
        title(a,t,12.55,15.0,None,'ONLY SHORT TRIPS?','it never gets hot enough to clean itself',c,sc)
        title(a,t,15.1,17.5,None,'DPF LIGHT ON?','less power, maybe limp-home mode',c,sc)
        if 15.25<t<17.45:
            q=outb((t-15.25)/.3)*(1-ss(17.3,17.45,t)); bl=1 if int(t*2.5)%2==0 else .55; x0,y0=800,470; s_=q*1.15
            d.rounded_rectangle((x0,y0,x0+110*s_,y0+80*s_),16,fill=MUST if bl>.8 else '#B87A20')
            for i_ in range(3):
                for j_ in range(2): cx_,cy_=x0+(24+31*i_)*s_,y0+(26+28*j_)*s_; d.ellipse((cx_-7*s_,cy_-7*s_,cx_+7*s_,cy_+7*s_),fill=DARK)
        title(a,t,17.85,19.3,None,'DRIVE IT LONGER','15+ min at a steady speed helps it clean')
        if 2.3<t<17.6:
            q=outb((t-2.3)/.35)*(1-ss(17.35,17.6,t)); y=1345+int((1-q)*500); v=TL.hot(t); s_=f'{int(v/5)*5}°C'
            X0=480; d.rounded_rectangle((X0,y,940,y+130),20,fill='#000000' if bad>.5 else INK,outline=WHITE,width=6); d.text((X0+28,y+65),s_,font=F('H',78),fill=(MUST if v<500 else '#FF6A3C') if bad<.5 else '#8FB8FF',anchor='lm'); d.text((920,y+84),'EXHAUST',font=F('H',28),fill=WHITE,anchor='rm')
    return a
def brand(im,col=INK): ImageDraw.Draw(im).text((70,1500),'PACAR',font=F('H',40),fill=col,anchor='lm')
def carbg(t):
    im=Image.new('RGB',(W,H),'#120A28'); d=ImageDraw.Draw(im)
    for y,c in((0,'#120A28'),(260,'#1C1240'),(470,'#2A1A58'),(640,'#3E2774'),(760,'#5A3A8E')): d.rectangle((0,y,W,H),fill=c)
    lt=t-CAR0; sp=max(0,lt-3.5); off=12*lt+150*sp**1.3
    rs=np.random.RandomState(11)
    for i in range(40):
        x,y=rs.uniform(0,W),rs.uniform(150,620); r=rs.uniform(1.5,3.5); d.ellipse((x-r,y-r,x+r,y+r),fill='#E8DFFF')
    d.ellipse((790-3*lt,470,920-3*lt,600),fill='#FFF3D6'); d.ellipse((822-3*lt,456,952-3*lt,586),fill='#2A1A58')
    def city(base,hmin,hmax,wmin,wmax,col,win,o,seed):
        r=np.random.RandomState(seed); x=-(o%1800)-300
        while x<W+300:
            w=r.uniform(wmin,wmax); h=r.uniform(hmin,hmax); d.rectangle((x,base-h,x+w,base+300),fill=col)
            for yy in np.arange(base-h+22,base-14,34):
                for xx in np.arange(x+14,x+w-20,30):
                    if r.rand()<.33: d.rectangle((xx,yy,xx+12,yy+16),fill=win[int(r.rand()*len(win))])
            x+=w+r.uniform(6,30)
            if x>W+300 and False: break
    city(900,180,420,90,170,'#2B1E52',['#6E58A8','#8D78C8'],off*.4,3)
    city(940,120,300,110,200,'#1A1236',['#FFAE3C','#FFD27A','#6FE0D2'],off,5)
    return im
def carframe(t):
    im=carbg(t); f=int(round((t-CAR0)*FPS)); f=max(0,min(f,int(7.0*FPS)-1)); l=Image.open(f'{CD}/{f:04d}.png').convert('RGBA'); l=l if l.size==(W,H) else l.resize((W,H),Image.BICUBIC); im.paste(l,(0,0),l); return im
BX,BY=483,1195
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
        title(im,t,19.75,21.6,None,'IT LIVES DOWN HERE','in the exhaust, under the car',WHITE,WHITE)
        title(im,t,22.75,25.1,None,'DIESEL OR PETROL?','tell us in the comments',WHITE,WHITE)
        d=ImageDraw.Draw(im); d.rounded_rectangle((50,1440,470,1540),16,fill=TOM); d.text((70,1470),'PACAR',font=F('H',36),fill=WHITE,anchor='lm'); d.text((70,1514),'Engine sound: synthetic',font=F('B',28),fill=WHITE,anchor='lm')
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
