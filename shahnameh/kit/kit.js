const W=1080,H=1920,OUT='#1d1830',C={lapis:'#23509e',lapis2:'#1b3c80',night:'#141d4a',turq:'#2f9c98',turq2:'#1f7478',cream:'#f8ebc8',gold:'#eeb33c',gold2:'#c98522',red:'#c23a2b',red2:'#7d1f2a',skin:'#eebf93',skin2:'#d99f70',brown:'#7a4a2b',brown2:'#54301f',green:'#3f8a4c',purple:'#6b3f86',white:'#fbf6e6',sand:'#e7b777',grey:'#8893ac'};
const cv=document.getElementById('c');let g=cv.getContext('2d');const main=g;
const PI=Math.PI,sin=Math.sin,cos=Math.cos;
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lerp=(a,b,t)=>a+(b-a)*t;
const pr=(t,a,b)=>cl((t-a)/(b-a));const eo=x=>1-Math.pow(1-cl(x),3),eio=x=>{x=cl(x);return x*x*(3-2*x)},back=x=>{x=cl(x);const c=1.7;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const rnd=n=>{const s=sin(n*127.1+3.7)*43758.5453;return s-Math.floor(s)};
function at(x,y,s,r,f){g.save();g.translate(x,y);if(r)g.rotate(r);if(Array.isArray(s))g.scale(s[0],s[1]);else g.scale(s,s);f();g.restore()}
function fs(fill,lw=6,st=OUT){if(fill){g.fillStyle=fill;g.fill()}if(lw){g.strokeStyle=st;g.lineWidth=lw;g.lineJoin='round';g.lineCap='round';g.stroke()}}
function poly(p,fill,lw,close=true){g.beginPath();p.forEach((q,i)=>i?(q.length>4?g.bezierCurveTo(...q):q.length>2?g.quadraticCurveTo(...q):g.lineTo(...q)):g.moveTo(...q));if(close)g.closePath();fs(fill,lw)}
function rr(x,y,w,h,r,fill,lw,st){g.beginPath();g.roundRect(x,y,w,h,r);fs(fill,lw,st)}
function ci(x,y,r,fill,lw,st){g.beginPath();g.arc(x,y,Math.max(0,r),0,7);fs(fill,lw,st)}
function el(x,y,a,b,rot,fill,lw){g.beginPath();g.ellipse(x,y,a,b,rot,0,7);fs(fill,lw)}
function line(p,col,lw){g.beginPath();p.forEach((q,i)=>i?(q.length>2?g.quadraticCurveTo(...q):g.lineTo(...q)):g.moveTo(...q));g.strokeStyle=col;g.lineWidth=lw;g.lineCap='round';g.lineJoin='round';g.stroke()}
function star4(x,y,r,col){g.beginPath();for(let i=0;i<8;i++){const a=i*PI/4,q=i%2?r*.28:r;g[i?'lineTo':'moveTo'](x+cos(a)*q,y+sin(a)*q)}g.closePath();g.fillStyle=col;g.fill()}
function star8(x,y,r,fill,lw,st){g.beginPath();for(let i=0;i<16;i++){const a=i*PI/8,q=i%2?r*.76:r;g[i?'lineTo':'moveTo'](x+cos(a)*q,y+sin(a)*q)}g.closePath();fs(fill,lw,st)}
function archPath(x,y,w,h){const t=y-h;g.beginPath();g.moveTo(x-w/2,y);g.lineTo(x-w/2,t+w*.5);g.bezierCurveTo(x-w/2,t+w*.2,x-w*.2,t+w*.12,x,t);g.bezierCurveTo(x+w*.2,t+w*.12,x+w/2,t+w*.2,x+w/2,t+w*.5);g.lineTo(x+w/2,y);g.closePath()}
function txt(s,x,y,sz,col,o={}){g.save();g.font=`${o.w||400} ${sz}px ${o.f||'Lal'}`;g.textAlign=o.al||'center';g.textBaseline='middle';g.direction='rtl';if(o.st){g.strokeStyle=o.st;g.lineWidth=o.lw||14;g.lineJoin='round';g.strokeText(s,x,y)}g.fillStyle=col;g.fillText(s,x,y);g.restore()}
function plate(s,x,y,k=1,col=C.gold){if(k<=0)return;at(x,y,back(k),0,()=>{g.font='400 50px Lal';const w=g.measureText(s).width+80;rr(-w/2,-40,w,80,14,C.cream,7);rr(-w/2+9,-31,w-18,62,9,col,3);txt(s,0,4,48,col==C.gold?OUT:C.cream)})}
function limb(p,w,col){line(p,OUT,w+11);line(p,col,w)}
const cache={};function cached(k,f){if(!cache[k]){const c=document.createElement('canvas');c.width=W;c.height=H;const o=g;g=c.getContext('2d');f();g=o;cache[k]=c}g.drawImage(cache[k],0,0)}
/* ---- characters: local units, feet at 0,0, facing right ---- */
function arm(sx,sy,h,col,bend,cuff,skin,item){const L=88;let dx=h[0]-sx,dy=h[1]-sy,d=Math.hypot(dx,dy);const m=L*2-2;if(d>m){dx*=m/d;dy*=m/d;d=m}const hx=sx+dx,hy=sy+dy,k=Math.sqrt(Math.max(0,L*L-d*d/4)),ex=sx+dx/2-dy/d*k*bend,ey=sy+dy/2+dx/d*k*bend;
 if(item)at(hx,hy,1,0,item);const fa=Math.atan2(hy-ey,hx-ex);at(hx,hy,1,fa,()=>{el(6,0,21,17,0,skin,5);if(!item)line([[14,-13],[22,-22]],OUT,14),line([[14,-13],[22,-22]],skin,6)});limb([[sx,sy],[ex,ey],[lerp(ex,hx,.62),lerp(ey,hy,.62)]],35,col);at(lerp(ex,hx,.78),lerp(ey,hy,.78),1,fa,()=>rr(-8,-22,15,44,4,cuff,5));}
function snake(sx,sy,dir,gr,t,face,o={}){if(gr<=0.02)return;const n=26,pts=[];for(let i=0;i<=n;i++){const u=i/n;pts.push([sx+dir*(105*u*gr)+gr*46*u*sin(u*6.5+t*2.4+dir),sy-gr*(250*u-55*Math.pow(u,4))+gr*10*sin(t*3+u*4)])}
 const path=()=>{g.beginPath();pts.forEach((p,i)=>i?g.lineTo(...p):g.moveTo(...p))};g.lineCap='round';g.lineJoin='round';
 path();g.strokeStyle=OUT;g.lineWidth=43;g.stroke();path();g.strokeStyle='#2f6b4c';g.lineWidth=31;g.stroke();path();g.strokeStyle='#8fc06a';g.lineWidth=11;g.setLineDash([3,25]);g.stroke();g.setLineDash([]);
 if(o.cut)return ci(...pts[n],15,'#c96a5a',5);
 const e=pts[n],op=.5+.5*sin(t*5+dir);at(e[0],e[1],[face*1.1,1.1],sin(t*2+dir)*.12,()=>{
  line([[34,4],[56+op*12,2+op*4]],C.red,5);line([[56+op*12,2+op*4],[68+op*12,-6]],C.red,4);line([[56+op*12,2+op*4],[68+op*12,12]],C.red,4);
  poly([[-20,-16],[0,-34,26,-20],[52,-10,48,4],[30,24,4,20],[-20,20,-20,-16]],'#2f6b4c',6);ci(14,-9,8,C.gold,3);el(15,-9,2.5,6,0,OUT,0);line([[24,10],[44,5]],OUT,4)})}
function P(o){const s=o.s||1,sk=o.skin||C.skin,t=o.t||0,w=o.walk;at(o.x,o.y,[s*(o.f||1),s],o.rot||0,()=>{
 const br=sin(t*2.2+(o.x||0))*2.5,st=w!=null?sin(w):0,bob=w!=null?-Math.abs(cos(w))*8:0;
 const shoe=(x,l)=>at(x,-4-l,1,0,()=>poly([[-22,2],[-20,-20],[10,-18],[24,-8,44,-14],[50,-6,40,4],[10,8,-22,2]],o.shoe||C.gold2,5));
 shoe(-16-st*34,Math.max(0,cos(w||PI/2))*14);shoe(20+st*34,Math.max(0,-cos(w||PI/2))*14);
 g.translate(0,bob);
 const sw=st*16,h=o.hem||66;
 const top=f=>{g.save();g.translate(0,-180);g.rotate(o.lean||0);g.translate(0,180+br);f();g.restore()};
 top(()=>{if(o.halo)at(8,-402,1,0,()=>{for(let i=0;i<20;i++)at(0,0,1,i*PI/10+t*.15,()=>poly([[-9,-84],[0,-112],[9,-84]],C.gold,4));ci(0,0,86,o.halo,6);ci(0,0,72,null,3,C.gold2)});
  if(o.cape)poly([[-30,-335],[-110-st*10,-200,-120-sin(t*3)*12-st*20,-40],[-40,-30],[-20,-200]],o.cape,6);
  if(o.h2)arm(-14,-308,o.h2,o.robe2||o.robe,o.b2||1,o.cuff||C.gold,sk,o.i2)});
 // skirt
 poly([[-42,-195],[42,-195],[56,-110,h+sw,-18],[0,4,-h+sw*.4,-18],[-56,-110,-42,-195]],o.robe,6);
 g.save();g.clip();const pc=o.pc||C.gold;if(o.pat=='dot')for(let i=0;i<6;i++)for(let j=-2;j<3;j++)ci(j*28+(i%2)*14,-180+i*30,5,pc,0);
 if(o.pat=='stripe')for(let j=-3;j<4;j++)line([[j*13,-200],[j*25+sw*.5,0]],pc,5);
 if(o.pat=='star')for(let i=0;i<5;i++)for(let j=-2;j<3;j++)star4(j*36+(i%2)*18,-172+i*36,11,pc);
 line([[-h-20,-28],[0,-6,h+30,-28]],o.trim||C.gold,15);g.restore();
 top(()=>{
  poly([[-50,-322],[-30,-342,0,-344],[34,-342,50,-318],[50,-250,43,-186],[-43,-186],[-52,-250,-50,-322]],o.robe2||o.robe,6);
  if(o.pat&&o.pat!='stripe'&&!o.apron)line([[8,-340],[16,-190]],o.trim||C.gold,12);
  if(o.apron){poly([[-20,-318],[44,-318],[52,-185],[66,-60],[-26,-60],[-34,-185]],'#a8692f',6);for(const q of[[-8,-300],[32,-300],[-14,-80],[52,-80]])ci(q[0],q[1],4,C.gold,0);line([[-20,-318],[-6,-345]],OUT,6)}
  rr(-47,-202,94,22,6,o.belt||C.gold,5);
  if(o.snakes)snake(-34,-325,-1,o.snakes,t,o.sf||-1,{cut:o.cut});
  poly([[-14,-352],[-16,-330],[20,-330],[20,-356]],sk,5);
  at(6,-345,1,(o.nod||0),()=>{g.translate(-6,345);
   if(o.hair)poly([[10,-452],[-50,-450,-46,-400],[-50,-350,-62,-325+(o.lh||0)],[-30,-318+(o.lh||0),-6,-345],[-2,-390]],o.hair,6);
   poly([[28,-440],[40,-424,38,-410],[58,-390],[44,-384],[48,-374],[42,-368],[46,-352,30,-346],[0,-342,-10,-356],[-38,-370,-38,-410],[-34,-452,0,-452],[18,-452,28,-440]],sk,6);
   if(o.hair)poly([[30,-446],[0,-468,-30,-446],[-48,-420,-36,-380],[-18,-376],[-14,-410,4,-420],[24,-424,30,-446]],o.hair,5);
   el(-8,-396,8,11,0,sk,4);
   if(o.beard){const L=o.bl||0;poly([[-8,-392],[2,-376,22,-378],[34,-384,48,-376],[42,-366],[54,-340,34,-312+L],[6,-318+L*.6,-10,-352]],o.beard,5);for(let i=0;i<3;i++)line([[6+i*11,-360],[14+i*10,-346,10+i*10,-326+L*.5]],'rgba(255,255,255,.22)',3);line([[36,-371],[46,-371]],'#7c2b2b',4)}else line([[33,-368],[44,-369]],OUT,4);
   const bl=o.sleep||((t+(o.x||0)*.013)%3.4<.13);if(bl)line([[14,-404],[24,-400,34,-405]],OUT,5);else{poly([[10,-404],[22,-418,36,-406],[22,-396,10,-404]],C.white,4);ci(26,-406,5.5,OUT,0)}
   line(o.angry?[[8,-428],[36,-416]]:o.fear?[[8,-420],[24,-434,36,-430]]:[[8,-420],[22,-430,38,-420]],o.brow||o.hair||OUT,7);
   hat(o.hat,t,o.hc)});
  if(o.snakes)snake(34,-325,1,o.snakes,t+1,o.sf||1,{cut:o.cut});
  if(o.h1)arm(6,-306,o.h1,o.robe2||o.robe,o.b1||1,o.cuff||C.gold,sk,o.i1)})})}
function hat(k,t,c){if(k=='crown'){poly([[-38,-436],[-46,-496],[-22,-468],[-6,-508],[10,-470],[34,-498],[34,-434],[0,-424,-38,-436]],C.gold,6);ci(-6,-508,8,C.red,4);ci(-46,-496,6,C.turq,4);ci(34,-498,6,C.turq,4);ci(-2,-446,8,C.turq,4)}
 if(k=='cook'){poly([[-38,-432],[-44,-470,-60,-490],[-40,-530,-6,-514],[30,-530,40,-494],[34,-470,34,-434],[0,-424,-38,-432]],C.white,6);line([[-36,-446],[0,-438,32,-448]],c||C.red,9)}
 if(k=='turban'){poly([[-44,-430],[-62,-470,-20,-492],[30,-500,42,-458],[44,-436,30,-430],[0,-420,-44,-430]],c||C.white,6);line([[-44,-446],[0,-480,40,-462]],OUT,4);line([[-34,-432],[6,-456,40,-446]],OUT,4)}
 if(k=='helmet'){poly([[-40,-424],[-46,-480,0,-494],[40,-484,38,-424],[0,-414,-40,-424]],c||C.gold,6);poly([[-6,-492],[0,-530],[8,-492]],C.red,5);line([[-38,-436],[0,-426,36,-436]],C.red,8);poly([[-40,-424],[-46,-380,-40,-350],[-16,-350],[-14,-418]],c||C.gold,5)}
 if(k=='cap'){poly([[-38,-432],[-36,-482,4,-486],[36,-476,34,-432],[0,-424,-38,-432]],c||C.turq,6)}
 if(k=='band'){line([[-37,-430],[0,-440,31,-436]],OUT,17);line([[-37,-430],[0,-440,31,-436]],c||C.red,9)}}
/* props */
function mace(){line([[0,60],[0,-150]],OUT,24);line([[0,60],[0,-150]],C.brown,13);at(0,-190,1,0,()=>{poly([[-34,-20],[-80,-36,-74,-84],[-58,-52,-22,-46]],C.cream,6);poly([[34,-20],[80,-36,74,-84],[58,-52,22,-46]],C.cream,6);poly([[-40,-36],[0,-58,40,-36],[44,10,24,46],[0,60,-24,46],[-44,10,-40,-36]],C.grey,6);ci(-18,-8,6,C.red,4);ci(18,-8,6,C.red,4);el(0,36,20,13,0,'#b9c1d2',4);ci(-7,36,3,OUT,0);ci(7,36,3,OUT,0);star4(0,-24,14,C.gold)})}
function banner(t,k=1){line([[0,190],[0,-330]],OUT,20);line([[0,190],[0,-330]],C.brown,10);poly([[-16,-326],[0,-392],[16,-326]],C.grey,6);if(k<=0)return;
 const w=230*k,wv=u=>sin(u*4-t*6)*16*u;g.beginPath();g.moveTo(0,-310);for(let i=0;i<=12;i++)g.lineTo(-w*i/12,-310+wv(i/12));for(let i=12;i>=0;i--)g.lineTo(-w*i/12,-120+wv(i/12)+(i%2?8:0));g.closePath();fs('#a8692f',7);
 const y=-215+wv(.5);if(k>.7){star8(-w/2,y,58,C.gold,5);star8(-w/2,y,36,C.red,4);ci(-w/2,y,13,C.turq,4);for(let i=0;i<3;i++)line([[-w,-290+i*75+wv(1)],[-w-45,-285+i*75+wv(1.15)],[-w-80,-275+i*75+wv(1.4)+10]],[C.red,C.gold,C.purple][i],15)}}
function scroll(w,h,k=1,lines=6){rr(-w/2,0,w,h*k,4,C.cream,6);g.save();g.beginPath();g.rect(-w/2,0,w,h*k);g.clip();for(let i=0;i<lines;i++){let x=-w/2+22;while(x<w/2-30){const q=14+rnd(i*9+x)*34;line([[x,34+i*34],[x+q/2,34+i*34+7,x+q,34+i*34]],'#6b5a58',5);x+=q+14}}g.restore();rr(-w/2-14,-14,w+28,24,12,C.red,5);rr(-w/2-14,h*k-10,w+28,24,12,C.red,5)}
function throne(x,y,s=1){at(x,y,s,0,()=>{archPath(0,-60,230,480);fs(C.red2,8);archPath(0,-70,190,430);fs(C.red,4);for(let i=0;i<5;i++)star4((i%2?40:-40),-150-i*60,14,C.gold);ci(0,-560,18,C.gold,6);rr(-140,-150,280,60,10,C.gold,7);rr(-125,-90,250,90,6,C.lapis2,7);for(let i=-2;i<3;i++)star8(i*48,-45,18,C.turq,3);rr(-160,-14,320,30,8,C.gold,7)})}
function smoke(x,y,k,col,n=11,R=150){if(k<=0||k>=1)return;for(let i=0;i<n;i++){const a=i/n*2*PI+rnd(i),d=eo(k)*R*(.6+rnd(i+5)*.6);ci(x+cos(a)*d,y+sin(a)*d,(1-k)*(50+rnd(i+2)*36),col,6)}}
function rays(x,y,c1,t,n=16){g.fillStyle=c1;for(let i=0;i<n;i++){const a=i*2*PI/n+t*.08;g.beginPath();g.moveTo(x,y);g.lineTo(x+cos(a)*1500,y+sin(a)*1500);g.lineTo(x+cos(a+PI/n)*1500,y+sin(a+PI/n)*1500);g.fill()}}
/* backgrounds: panel is x60..1020,y130..1350 floor 1215 */
function hall(k,wall,wall2,win){cached('hall'+k,()=>{g.fillStyle=wall;g.fillRect(0,0,W,H);for(let j=0;j<16;j++)for(let i=0;i<14;i++)star4(i*86+(j%2)*43,130+j*70,11,wall2);
 for(const x of[195,540,885]){archPath(x,1010,280,700);fs(wall2,8);archPath(x,1010,236,640);fs(win,5);}
 for(const x of[368,712]){rr(x-24,320,48,790,0,C.cream,7);rr(x-40,290,80,44,8,C.gold,7);rr(x-40,1090,80,40,8,C.gold,7);for(let y=370;y<1080;y+=70)line([[x-18,y+20],[x+18,y-14]],C.sand,9)}
 g.fillStyle=C.turq;g.fillRect(0,130,W,72);line([[0,202],[W,202]],OUT,7);for(let i=0;i<14;i++)star8(i*82+20,166,26,i%2?C.gold:C.cream,4);
 g.fillStyle=C.turq2;g.fillRect(0,1110,W,60);line([[0,1110],[W,1110]],OUT,7);for(let i=0;i<20;i++)poly([[i*60,1168],[i*60+30,1122],[i*60+60,1168]],i%2?C.gold:C.cream,4);
 g.fillStyle='#a5543c';g.fillRect(0,1170,W,400);line([[0,1170],[W,1170]],OUT,7);for(let i=0;i<3;i++)line([[0,1225+i*55],[W,1225+i*55]],'#8a4230',5);for(let i=-3;i<12;i++)line([[540+(i-4)*110,1170],[540+(i-4)*190,1400]],'#8a4230',5)})}
function sky(k,a,b,stars){cached('sky'+k,()=>{const q=g.createLinearGradient(0,130,0,1200);q.addColorStop(0,a);q.addColorStop(1,b);g.fillStyle=q;g.fillRect(0,0,W,H);if(stars)for(let i=0;i<60;i++)star4(70+rnd(i)*940,150+rnd(i+99)*560,6+rnd(i+7)*12,C.cream)})}
function hill(y,amp,col,sd,o=0){g.beginPath();g.moveTo(-200,1500);for(let i=0;i<=14;i++){const x=-200+i*110+o,h=y-amp*(i%2?.5+rnd(i+sd)*.5:rnd(i+sd+3)*.35);g.quadraticCurveTo(x-60,h-(i%2?20:-26),x,h)}g.lineTo(1500,1500);g.closePath();fs(col,7)}
function cloud(x,y,s,col=C.cream){at(x,y,s,0,()=>{poly([[-120,20],[-150,-20,-96,-34],[-90,-84,-34,-66],[0,-110,46,-66],[100,-76,96,-28],[150,-20,120,20],[0,34,-120,20]],col,6/s);line([[-60,-10],[-30,-46,0,-14],[-8,4,-24,-8]],OUT,5);line([[30,-6],[60,-40,82,-8]],OUT,5)})}
function damavand(x,y,s,cave){at(x,y,s,0,()=>{poly([[-520,0],[-300,-250,-170,-470],[-110,-600,-60,-640],[0,-665,60,-640],[120,-590,180,-460],[320,-230,540,0]],'#5a6aa6',9/s);poly([[-170,-470],[-110,-600,-60,-640],[0,-665,60,-640],[120,-590,180,-460],[130,-500],[96,-420],[50,-500],[0,-390],[-52,-500],[-96,-410],[-126,-490]],C.white,8/s);for(const l of[[-230,-300,-300,-120],[-330,-160,-380,-50],[260,-250,330,-90],[190,-360,230,-270],[370,-110,410,-40]])line([[l[0],l[1]],[l[2],l[3]]],OUT,7);if(cave){archPath(0,0,300,350);fs('#120c22',9/s)}})}
function door(k){const x0=210,x1=870,yb=1215,yt=240;/* k open */ for(const d of[-1,1]){g.save();g.translate(d<0?x0:x1,0);const sc=cos(k*1.36);g.scale(sc,1);g.translate(d<0?-x0:-x1,0);g.save();g.beginPath();g.rect(d<0?x0:540,0,330,H);g.clip();archPath(540,yb,660,975);fs(C.brown,14);g.clip();for(let i=1;i<6;i++){const x=(d<0?x0:540)+i*55;line([[x,200],[x,yb]],C.brown2,5)}for(let y=520;y<1200;y+=190){g.fillStyle=C.turq;g.fillRect(x0,y,660,46);line([[x0,y],[x1,y]],OUT,6);line([[x0,y+46],[x1,y+46]],OUT,6);for(let i=0;i<12;i++)ci(x0+28+i*55,y+23,9,C.gold,4)}g.restore();archPath(540,yb,660,975);g.save();g.beginPath();g.rect(d<0?x0-20:540,0,350,H);g.clip();archPath(540,yb,660,975);fs(null,9);g.restore();line([[540,250],[540,yb]],OUT,7);ci(540-d*-46,800,24,null,14,OUT);ci(540+d*46,800,24,null,7,C.gold);g.restore()}}
function simurgh(x,y,s,t){at(x,y,s,0,()=>{const fl=sin(t*4);for(let i=0;i<5;i++){const a=.15*i;poly([[-60,10],[-260,60+i*42+fl*14,-420-i*14,20+i*62+sin(t*3+i)*24],[-250,90+i*42,-40,34]],[C.red,C.gold,C.turq,C.green,C.purple][i],6)}
 for(const d of[1,-1]){g.save();g.translate(0,-10);g.scale(1,d<0?.8:1);for(let r=0;r<3;r++)for(let i=0;i<7;i++){const a=-PI/2-.95+i*.27+(d<0?.35:0)-fl*.33,L=(300-r*78)*(1-.05*Math.abs(i-3));at(d<0?40:0,0,1,a,()=>poly([[0,-14],[L*.6,-34,L,0],[L*.6,34,0,14]],[C.gold,'#e2702c',C.red][r],5))}g.restore()}
 poly([[-90,16],[-40,-50,60,-40],[110,-60,130,-110],[170,-120,176,-84],[160,-10,80,34],[0,60,-90,16]],'#e2702c',7);
 poly([[168,-112],[214,-96],[168,-80]],C.gold,5);ci(152,-102,8,C.white,4);ci(154,-102,3.5,OUT,0);for(let i=0;i<3;i++)poly([[134,-120],[110-i*16,-160-i*4,86-i*20,-150+i*18],[110,-130,130,-104]],[C.red,C.gold,C.turq][i],4)})}
