"""Wide (16:9) page for the long film: re-uses scenes of finished episodes with a world that is widened to x -560..1640."""
import base64,json,os,re
K='../../kit/';r=lambda p:open(p,encoding='utf-8').read()
def widen(s):
    s=s.replace("g.fillRect(-300,y,1700,900);line([[-300,y],[1400,y]],OUT,7)","g.fillRect(-900,y,2900,900);line([[-900,y],[2000,y]],OUT,7)")
    s=s.replace("g.fillRect(-300,0,1700,1920)","g.fillRect(-900,-200,2900,2300)")
    s=s.replace("GC.width=W;GC.height=H","GC.width=cv.width;GC.height=cv.height").replace("g.clearRect(0,0,W,H)","g.clearRect(0,0,cv.width,cv.height)")
    for a,b in [("g.rect(0,0,W,H);g.moveTo(540+Math","g.rect(-900,-100,2900,1800);g.moveTo(540+Math"),("Math.max(0,r*m[0]),0,7,true)","Math.max(0,r*m[0]),0,-7,true)"),("const r=lerp(900,0,k)","const r=lerp(1500,0,k)"),
      ("rr(86,160,908,1160,16,'#f0dcae',10);rr(108,182,864,1116,10,null,5,C.gold2)","rr(-450,160,1980,1160,16,'#f0dcae',10);rr(-428,182,1936,1116,10,null,5,C.gold2)"),
      ("for(let i=0;i<4;i++)at([170,250,165,300][i],[520,800,1010,420][i],.13+.03*(i%2),0,()=>damavand(0,0,1));","for(let i=0;i<13;i++)at([170,250,165,300,-90,-260,-60,-280,1130,1300,1160,1330,-170][i],[520,800,1010,420,420,620,780,980,470,690,900,1080,1180][i],[.13,.16,.13,.16,.2,.24,.22,.19,.2,.24,.21,.18,.17][i],0,()=>damavand(0,0,1));for(let i=0;i<8;i++)cypress([20,-340,-10,-170,1040,1240,1400,1080][i],[620,470,1060,900,760,560,930,1190][i],.24);"),
      ("g.moveTo(0,0);g.lineTo(600,0);g.lineTo(480,1500);g.lineTo(0,1500)","g.moveTo(-900,0);g.lineTo(600,0);g.lineTo(480,1500);g.lineTo(-900,1500)"),("g.lineTo(1100,0);g.lineTo(1100,1500)","g.lineTo(2000,0);g.lineTo(2000,1500)"),
      ("o*1250","o*1950"),("g.fillRect(58,130,964,1000)","g.fillRect(-900,-100,2900,1230)"),("p.push([1500,1500],[1500,100])","p.push([2300,1700],[2300,-50])"),("[[230,330],[1300,520],[1300,1400]","[[230,330],[2200,680],[2200,1400]"),
      ("for(let i=0;i<n;i++){const x=((rnd(i+sd)*1200-o)%1200+1200)%1200-60","for(let i=0;i<n*2;i++){const x=((rnd(i+sd)*2500-o)%2500+2500)%2500-700"),
      ("[[1150-u*1400,190+rnd(i+7)*1000],[1290-u*1400,190+rnd(i+7)*1000]]","[[1750-u*2500,190+rnd(i+7)*1000],[1890-u*2500,190+rnd(i+7)*1000]]"),
      ("for(let i=0;i<n;i++){const w=(t*(.16+rnd(i)*.12)+rnd(i+4))%1;at(70+rnd(i+14)*940","for(let i=0;i<n*2;i++){const w=(t*(.16+rnd(i)*.12)+rnd(i+4))%1;at(-560+rnd(i+14)*2200"),
      ("for(let j=0;j<7;j++)for(let i=0;i<7;i++)poly([[i*170","for(let j=0;j<7;j++)for(let i=-4;i<11;i++)poly([[i*170"),("for(let i=0;i<10;i++){const x=40+i*112,h=110","for(let i=-6;i<16;i++){const x=40+i*112,h=110"),("g.fillRect(0,1170,W,700);line([[0,1170],[W,1170]]","g.fillRect(0,1170,W,700);line([[-900,1170],[2000,1170]]"),
      ("line([[0,1190],[W,1190]]","line([[-900,1190],[2000,1190]]"),("for(let j=0;j<16;j++)for(let i=0;i<14;i++)star4(i*86","for(let j=0;j<16;j++)for(let i=-8;i<22;i++)star4(i*86"),("line([[-100,1080],[1200,1080]]","line([[-900,1080],[2000,1080]]"),("g.fillRect(-100,1080,1300,500)","g.fillRect(-900,1080,2900,900)")]: s=s.replace(a,b)
    return s
def kit():
    s=r(K+'kit.js')
    a=s.index("const cache={}");b=s.index("\n",a)
    s=s[:a]+"""const XL=600;let cache={};function cached(k,f){k=EPK+k;if(!cache[k]){const c=document.createElement('canvas'),Z=1.5;c.width=(W+2*XL)*Z;c.height=1500*Z;const o=g;g=c.getContext('2d');g.scale(Z,Z);g.translate(XL,0);f();g=o;cache[k]=c}g.drawImage(cache[k],-XL,0,W+2*XL,1500)}"""+s[b:]
    a=s.index("function hall(");b=s.index("function sky(")
    h=s[a:b]
    h=h.replace("for(let i=0;i<14;i++)star4(i*86","for(let i=-8;i<22;i++)star4(i*86").replace("for(const x of[195,540,885])","for(const x of[-495,-150,195,540,885,1230,1575])").replace("for(const x of[368,712])","for(const x of[-322,23,368,712,1057,1402])")
    h=h.replace("line([[0,202],[W,202]]","line([[-XL,202],[W+XL,202]]").replace("for(let i=0;i<14;i++)star8(i*82","for(let i=-8;i<22;i++)star8(i*82").replace("line([[0,1110],[W,1110]]","line([[-XL,1110],[W+XL,1110]]").replace("for(let i=0;i<20;i++)poly([[i*60","for(let i=-10;i<29;i++)poly([[i*60").replace("line([[0,1170],[W,1170]]","line([[-XL,1170],[W+XL,1170]]").replace("line([[0,1225+i*55],[W,1225+i*55]]","line([[-XL,1225+i*55],[W+XL,1225+i*55]]").replace("for(let i=-3;i<12;i++)","for(let i=-10;i<19;i++)").replace("i%2?","(i&1)?")
    s=s[:a]+h+s[b:]
    a=s.index("function sky(");b=s.index("function hill(")
    s=s[:a]+"function sky(k,a,b,stars){cached('sky'+k,()=>{const q=g.createLinearGradient(0,130,0,1200);q.addColorStop(0,a);q.addColorStop(1,b);g.fillStyle=q;g.fillRect(0,0,W,H);if(stars)for(let i=0;i<150;i++)star4(-XL+20+rnd(i)*(W+2*XL-40),60+rnd(i+99)*640,6+rnd(i+7)*12,C.cream)})}\n"+s[b:]
    a=s.index("function hill(");b=s.index("function cloud(")
    s=s[:a]+"function hill(y,amp,col,sd,o=0){g.beginPath();g.moveTo(-1000,1700);for(let i=-7;i<=22;i++){const x=-200+i*110+o,h=y-amp*((i&1)?.5+rnd(i+sd)*.5:rnd(i+sd+3)*.35);g.quadraticCurveTo(x-60,h-((i&1)?20:-26),x,h)}g.lineTo(2200,1700);g.closePath();fs(col,7)}\n"+s[b:]
    return "const _fr=CanvasRenderingContext2D.prototype.fillRect;CanvasRenderingContext2D.prototype.fillRect=function(x,y,w,h){return x===0&&w===1080?_fr.call(this,-900,y-100,2900,h+100):_fr.call(this,x,y,w,h)};let EPK='';"+s.replace("Math.cos(a)*1500","Math.cos(a)*2600").replace("x+cos(a)*1500","x+cos(a)*2600").replace("sin(a)*1500","sin(a)*2600")
def build(tm=None,eps=('04','05','06','07','08','10'),extra=''):
    f=base64.b64encode(open(K+'lal.woff2','rb').read()).decode()
    tm=tm or '{"total":1,"lines":[{"i":0,"start":0,"end":1}]}'
    parts=''.join(f"<script>EPS['{e}']=(()=>{{{widen(r(f'../ep{e}/scenes.js'))};return SC}})();</script>" for e in eps)
    fl=r('film.js') if os.path.exists('film.js') else ''
    hd=widen(r('../ep11/scenes.js'));hd=hd[:hd.index('const SC=[')]
    h8=widen(r('../ep08/scenes.js'));cv=''.join(re.search(r'^const '+n+r'=.*$',h8,re.M)[0]+'\n' for n in('cave','murk'))
    fl='(()=>{'+hd+cv+fl+'})();' if fl else ''
    open('build/page.html','w').write(f"""<!DOCTYPE html><meta charset=utf-8><style>@font-face{{font-family:Lal;src:url(data:font/woff2;base64,{f})}}body{{margin:0;font-family:Lal}}</style><canvas id=c width=1920 height=1080></canvas><script>window.TIMING={tm};window.EPNO='';window.FILM={r('build/film.json')};window.CUES={r('build/cues.json') if os.path.exists('build/cues.json') else '[]'};</script><script>{kit()}</script><script>{r(K+'cast.js')}</script><script>const EPS={{}};</script>{parts}<script>{fl}</script><script>{extra}</script>""")
    return 'file://'+os.path.abspath('build/page.html')
