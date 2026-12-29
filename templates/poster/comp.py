import sys, os, math, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
W,H,FPS=1080,1920,30; DUR=27.0; N=int(DUR*FPS); CAR0=19.0; TD=os.environ.get('TD','T'); CD=os.environ.get('CD','C')
CREAM='#F3E0B5'; NAVY='#12264A'; CORAL='#F2553D'; YEL='#FFBE45'; TEAL='#1C6F86'; WHITE='#FFF6E0'; PLUM='#3A1030'; HOT='#C4233A'
def F(p,s): return ImageFont.truetype(f'fonts/{p}.ttf',s)
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
def outb(u,c=1.6): u=min(1,max(0,u)); return 1+(c+1)*(u-1)**3+c*(u-1)**2
SS=2
def poly(im,pts,col): 
    d=ImageDraw.Draw(im); d.polygon([tuple(p) for p in pts],fill=col)
def bands(t,c0,cols,ang=-.34,cx=540,cy=930,shift=0):
    """flat poster background with a diagonal set of stripes"""
    im=Image.new('RGB',(W*SS//2,H*SS//2),c0); k=SS/2; ux,uy=math.cos(ang),math.sin(ang); nx,ny=-uy,ux
    o=-560+shift
    for w,col in cols:
        if col: 
            a,b=o,o+w; L=2600
            poly(im,[((cx+nx*q+ux*s)*k,(cy+ny*q+uy*s)*k) for q,s in((a,-L),(a,L),(b,L),(b,-L))],col)
        o+=w
    return im if SS==2 else im.resize((W,H),Image.LANCZOS)
def longshadow(im,layer,col,L=300,dx=1,dy=.62):
    a=layer.getchannel('A').resize((W//2,H//2)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9)); d=2
    while d<L/2: a=ImageChops.lighter(a,ImageChops.offset(a,int(d*dx),int(d*dy)) if False else a.transform(a.size,Image.AFFINE,(1,0,-d*dx,0,1,-d*dy))); d*=2
    im.paste(Image.new('RGB',(W,H),col),(0,0),a.resize((W,H),Image.BICUBIC))
def tlayer(t):
    f=max(0,min(int(round(t*FPS)),int(18.95*FPS))); p=f'{TD}/{f:04d}.png'
    im=Image.open(p).convert('RGBA'); return im if im.size==(W,H) else im.resize((W,H),Image.BICUBIC)
def pts(t):
    f=max(0,min(int(round(t*FPS)),int(18.95*FPS))); return json.load(open(f'{TD}/{f:04d}.json'))
def tw(f,s): b=f.getbbox(s); return b[2]-b[0]
def fit(p,s,size,maxw):
    while tw(F(p,size),s)>maxw: size-=2
    return F(p,size)
def title(im,t,t0,t1,num,l1,sub,col=NAVY,subc=NAVY,box=None,y=250):
    if not t0<=t<t1: return
    e=outb((t-t0)/.35); x=int(-60*(1-e)) ; q=ss(t1-.18,t1,t); x-=int(q*1200); d=ImageDraw.Draw(im); X=70+x
    if num:
        d.rounded_rectangle((X,y,X+104,y+104),14,fill=box or CORAL); f=F('H',74); d.text((X+52,y+50),num,font=f,fill=WHITE,anchor='mm'); X+=130
    f=fit('H',l1,104,W-150-X+x); d.text((X-3,y+52),l1,font=f,fill=col,anchor='lm')
    if sub: d.text((70+x,y+128),sub,font=fit('B',sub,58,W-190),fill=subc,anchor='lt')
def tag(im,p,s,dx,dy,k,fillc=NAVY,tc=WHITE):
    if k<=0: return
    d=ImageDraw.Draw(im); x,y=p; f=F('H',36); w=tw(f,s)+44; X,Y=x+dx,y+dy; X=min(max(X,40+w/2),W-140-w/2)
    d.line((x,y,x+(X-x)*k,y+(Y-y)*k),fill=fillc,width=7); d.ellipse((x-11,y-11,x+11,y+11),fill=fillc)
    if k>.8: d.rounded_rectangle((X-w/2,Y-33,X+w/2,Y+33),12,fill=fillc,outline=WHITE,width=4); d.text((X,Y),s,font=f,fill=tc,anchor='mm')
def wipe(a,b,u,ang=-.34):
    """diagonal wipe from a to b with three stripes at the front"""
    if u<=0: return a
    if u>=1: return b
    ux,uy=math.cos(ang+math.pi/2),math.sin(ang+math.pi/2)  # direction
    ux,uy=1*math.cos(.5),math.sin(.5)*-1
    L=1900; c=-L+u*(2*L+420); nx,ny=-uy,ux
    def half(off): return [(540+ux*s+nx*q,960+uy*s+ny*q) for s,q in((-4000,-3000),(c-off,-3000),(c-off,3000),(-4000,3000))]
    out=a.copy()
    for off,col in((0,NAVY),(110,CORAL),(230,YEL)): poly(out,half(off),col)
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon(half(340),fill=255); out.paste(b,(0,0),m); return out
MOU=[(0,.62),(.10,.40),(.17,.50),(.30,.16),(.40,.34),(.47,.28),(.62,.56),(.72,.36),(.86,.06),(.95,.24),(1.05,.12),(1.2,.6)]
def carbg(t):
    im=Image.new('RGB',(W,H),'#F7A58B'); d=ImageDraw.Draw(im)
    for i,(y,c) in enumerate(((0,'#1C6F86'),(230,'#2F8C98'),(420,'#7DB8A8'),(600,'#F3E0B5'),(760,'#FFC98A'),(900,'#FF9A66'))): d.rectangle((0,y,W,H),fill=c)
    lt=t-CAR0; d.ellipse((610-6*lt,560,1010-6*lt,960),fill='#FFF1C9'); 
    sp=max(0,lt-3.5)
    def ridge(y0,h,c,snow,off,sc): 
        P=[((x*1500*sc-off),y0-h*(1-y)) for x,y in MOU]; d.polygon([(P[0][0],y0+900)]+P+[(P[-1][0],y0+900)],fill=c)
        for i in(3,8):
            x,y=P[i]; l,r=P[i-1],P[i+1]; k=.34; d.polygon([(x,y),(x+(l[0]-x)*k,y+(l[1]-y)*k),(x+(l[0]-x)*k*.3,y+(l[1]-y)*k*.8),(x+(r[0]-x)*k*.35,y+(r[1]-y)*k*1.0),(x+(r[0]-x)*k,y+(r[1]-y)*k)],fill=snow)
    ridge(1010,430,'#3C7F96','#E7F2EC',160+14*lt+110*sp,1.0); ridge(1040,300,NAVY,'#8CC6DC',250+24*lt+190*sp,1.15)
    return im
def carframe(t):
    im=carbg(t); f=int(round((t-CAR0)*FPS)); f=max(0,min(f,int(7.0*FPS)-1)); l=Image.open(f'{CD}/{f:04d}.png').convert('RGBA'); l=l if l.size==(W,H) else l.resize((W,H),Image.BICUBIC); im.paste(l,(0,0),l); return im
CB=[(150,None),(330,YEL),(46,None),(120,CORAL),(46,None),(40,NAVY)]
CF=[(150,None),(330,'#8E1735'),(46,None),(120,CORAL),(46,None),(40,'#1A0716')]
def rpmv(t): return 100000*(ss(2.2,10.5,t)**1.4)*(1-.93*ss(12.3,16.5,t))
def turboframe(t,loop=False):
    tt=0 if loop else t; bad=ss(12.2,12.75,t)*(1-ss(17.5,18.0,t)) if not loop else 0
    sh=22*math.sin(tt*.8)
    a=bands(tt,CREAM,CB,shift=sh+110)
    if bad>0: a=wipe(a,bands(tt,PLUM,CF,shift=sh+110),bad) if t<15 else wipe(bands(tt,PLUM,CF,shift=sh+110),a,1-bad)
    l=tlayer(tt)
    if tt<=18.9: longshadow(a,l,'#1B0A1C' if bad>.5 else NAVY)
    # blue smoke in the failure
    if 13.2<t<17.8 and not loop:
        d=ImageDraw.Draw(a); p=pts(tt)['out']; rs=np.random.RandomState(3)
        for i in range(34):
            t0=13.2+i*.115; u=(t-t0)/1.7
            if 0<u<1: r=(26+105*u**.6*rs.uniform(.6,1))*(1-max(0,u-.72)/.28); x=max(70,p[0])+(20+330*u)*rs.uniform(-.3,1); y=p[1]-640*u**1.2*rs.uniform(.6,1)+40*math.sin(i*2.1); d.ellipse((x-r,y-r,x+r,y+r),fill=['#7F93B8','#A9B9D3','#5E7199'][i%3])
            else: rs.uniform(size=3)
    a.paste(l,(0,0),l); d=ImageDraw.Draw(a)
    # slice line
    if .30<tt<1.15:
        u=ss(.30,.95,tt); x0,y0,x1,y1=-120,1290,1200,560; X,Y=x0+(x1-x0)*u,y0+(y1-y0)*u; w=int(16*(1-ss(.95,1.15,tt)))
        if w>0: d.line((x0,y0,X,Y),fill='#FFFFFF',width=w); d.line((x0,y0,X,Y),fill=CORAL,width=max(1,w//3)); r=34*(1-ss(.9,1.0,tt)); d.regular_polygon((X,Y,max(1,r)),4,rotation=int(tt*600),fill='#FFFFFF')
    if not loop:
        P=pts(tt); k=lambda a_,b_: outb((t-a_)/.3)*(1-ss(b_-.15,b_,t)) if a_<t<b_ else 0
        tag(a,P['turb'],'TURBINE',60,250,k(3.0,5.1)); tag(a,P['comp'],'COMPRESSOR',-40,400,k(8.2,11.8)); tag(a,P['shaft'],'ONE SHAFT',60,300,k(5.5,7.2)); tag(a,P['oil'],'OIL FILM',-150,-150,k(5.8,7.2),'#B06A00')
    c,sc=(WHITE,'#FFD9A8') if bad>.5 else (NAVY,NAVY)
    if tt<2.05:
        e=1 if loop or tt<1.85 else 1-ss(1.85,2.05,tt); x=70-int((1-e)*1200)
        d.text((x-4,205),"WHAT'S INSIDE",font=fit('H',"WHAT'S INSIDE",112,W-190),fill=NAVY); d.text((x-6,318),"A TURBO?",font=F('H',150),fill=CORAL); d.text((x,500),"It spins 100,000+ times a minute.",font=fit('B',"It spins 100,000+ times a minute.",54,W-190),fill=NAVY)
    if not loop:
        title(a,t,2.15,5.2,'1','HOT EXHAUST','blows this wheel around'); title(a,t,5.3,7.4,'2','ONE SHAFT','so the cold wheel spins too',box='#D98300'); title(a,t,7.5,12.1,'3','PACKS AIR IN','more air + more fuel = more power',box=TEAL)
        title(a,t,12.55,15.0,None,'NO CLEAN OIL?','the shaft starts to wobble',c,sc); title(a,t,15.1,17.5,None,'HEAR A WHINE?','plus blue smoke and less power',c,sc); title(a,t,17.85,19.3,None,'CHANGE OIL ON TIME','and a turbo can last for years')
        # rpm counter
        if 2.3<t<17.6:
            q=outb((t-2.3)/.35)*(1-ss(17.35,17.6,t)); y=1600+int((1-q)*300); v=rpmv(t)*(1+.004*math.sin(t*40)); s=f'{int(v/100)*100:,}'; d.rounded_rectangle((70,y,650,y+150),20,fill='#1B0A1C' if bad>.5 else NAVY,outline=WHITE,width=6); d.text((100,y+75),s,font=F('H',84),fill=YEL if bad<.5 else '#FF6A55',anchor='lm'); d.text((625,y+94),'RPM',font=F('H',36),fill=WHITE,anchor='rm')
    return a,l
def brand(im,col=NAVY):
    d=ImageDraw.Draw(im); d.text((70,1790),'PACAR',font=F('H',44),fill=col,anchor='lm')
def frame(t):
    if t<18.9: im,_=turboframe(t); brand(im,WHITE if 12.5<t<17.75 else NAVY); return im
    if t<25.15:
        car=carframe(t); u=ss(18.9,19.65,t)
        if u<1: base,_=turboframe(18.9); im=wipe(base,car,u)
        else: im=car
        # turbo shrinks into the engine bay
        s=1-.80*ss(18.95,20.0,t); al=1-ss(20.75,20.95,t)
        if al>0:
            l=tlayer(18.9); bb=l.getbbox(); l=l.crop(bb); cx,cy=(bb[0]+bb[2])/2,(bb[1]+bb[3])/2; v=ss(18.95,20.0,t); X,Y=cx+(300-cx)*v,cy+(1108-cy)*v
            d=ImageDraw.Draw(im); r=150*outb((t-19.75)/.35)*al
            if t>19.75: d.ellipse((X-r-12,Y-r-12,X+r+12,Y+r+12),fill=WHITE); d.ellipse((X-r,Y-r,X+r,Y+r),fill=YEL)
            z=(s*1.12)*al; l=l.resize((max(1,int(l.width*z)),max(1,int(l.height*z))),Image.LANCZOS); im.paste(l,(int(X-l.width/2),int(Y-l.height/2)),l)
        title(im,t,19.75,21.6,None,'IT LIVES IN HERE','next to the engine',WHITE,WHITE); title(im,t,22.75,25.1,None,'WHICH PART NEXT?','tell us in the comments',WHITE,WHITE); brand(im,NAVY); ImageDraw.Draw(im).rounded_rectangle((50,1755,440,1870),16,fill=NAVY); brand(im,WHITE); ImageDraw.Draw(im).text((70,1838),'Engine sound: synthetic',font=F('B',30),fill=WHITE,anchor='lm')
        if t>24.95:
            pass
        return im
    base=carframe(t); im=wipe(base,turboframe(0,True)[0],ss(25.0,25.95,t)); brand(im) ; return im
if __name__=='__main__':
    if sys.argv[1]=='s':
        ts=[float(x) for x in sys.argv[2].split(',')]; n=len(ts); c=min(6,n); S=Image.new('RGB',(360*c,640*((n+c-1)//c)))
        for i,t in enumerate(ts): S.paste(frame(t).resize((360,640),Image.LANCZOS),(i%c*360,i//c*640))
        S.save(sys.argv[3])
    else:
        a,b,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for f in range(a,b): p.stdin.write(frame(f/FPS).tobytes())
        p.stdin.close(); p.wait()
