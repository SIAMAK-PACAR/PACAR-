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
function txt(s,x,y,sz,col,o={}){if(sz<1)return;g.save();g.font=`${o.w||400} ${sz}px ${o.f||'Lal'}`;g.textAlign=o.al||'center';g.textBaseline='middle';g.direction='rtl';if(o.st){g.strokeStyle=o.st;g.lineWidth=o.lw||14;g.lineJoin='round';g.strokeText(s,x,y)}g.fillStyle=col;g.fillText(s,x,y);g.restore()}
function plate(s,x,y,k=1,col=C.gold){if(k<=0)return;at(x,y,back(k),0,()=>{g.font='400 50px Lal';const w=g.measureText(s).width+80;rr(-w/2,-40,w,80,14,C.cream,7);rr(-w/2+9,-31,w-18,62,9,col,3);txt(s,0,4,48,col==C.gold?OUT:C.cream)})}
function limb(p,w,col){line(p,OUT,w+11);line(p,col,w)}
const cache={};function cached(k,f){if(!cache[k]){const c=document.createElement('canvas');c.width=W;c.height=H;const o=g;g=c.getContext('2d');f();g=o;cache[k]=c}g.drawImage(cache[k],0,0)}
/* ---- characters: local units, feet at 0,0, facing right ---- */
function arm(sx,sy,h,col,bend,cuff,skin,item,band){const L=88;let dx=h[0]-sx,dy=h[1]-sy,d=Math.hypot(dx,dy);const m=L*2-2;if(d>m){dx*=m/d;dy*=m/d;d=m}const hx=sx+dx,hy=sy+dy,k=Math.sqrt(Math.max(0,L*L-d*d/4)),ex=sx+dx/2-dy/d*k*bend,ey=sy+dy/2+dx/d*k*bend;
 if(item)at(hx,hy,1,0,item);const fa=Math.atan2(hy-ey,hx-ex);at(hx,hy,1,fa,()=>{el(6,0,21,17,0,skin,5);if(!item)line([[14,-13],[22,-22]],OUT,14),line([[14,-13],[22,-22]],skin,6)});limb([[sx,sy],[ex,ey],[lerp(ex,hx,.62),lerp(ey,hy,.62)]],35,col);at(lerp(ex,hx,.78),lerp(ey,hy,.78),1,fa,()=>rr(-8,-22,15,44,4,cuff,5));if(band)at(lerp(sx,ex,.62),lerp(sy,ey,.62),1,Math.atan2(ey-sy,ex-sx),()=>{rr(-9,-25,18,50,5,'#8e1f3c',5);bead(0,2,.62*(band===true?1:band))})}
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
 if(o.pat=='tiger')for(let i=0;i<6;i++)for(const j of[-1,1])poly([[j*78,-192+i*29],[j*(8+(i%2)*13),-172+i*29],[j*78,-174+i*29]],pc,0);
 line([[-h-20,-28],[0,-6,h+30,-28]],o.trim||C.gold,15);g.restore();
 top(()=>{
  poly([[-50,-322],[-30,-342,0,-344],[34,-342,50,-318],[50,-250,43,-186],[-43,-186],[-52,-250,-50,-322]],o.robe2||o.robe,6);
  if(o.pat=='tiger')for(let i=0;i<4;i++)for(const j of[-1,1])poly([[j*46,-306+i*27],[j*(12+(i%2)*9),-294+i*27],[j*46,-294+i*27]],pc,0);
  if(o.belly)poly([[0,-290],[70,-296,92,-232],[92,-176,10,-180]],o.robe2||o.robe,6);
  if(o.pat&&o.pat!='stripe'&&o.pat!='tiger'&&!o.apron&&!o.belly)line([[8,-340],[16,-190]],o.trim||C.gold,12);
  if(o.apron){poly([[-20,-318],[44,-318],[52,-185],[66,-60],[-26,-60],[-34,-185]],'#a8692f',6);for(const q of[[-8,-300],[32,-300],[-14,-80],[52,-80]])ci(q[0],q[1],4,C.gold,0);line([[-20,-318],[-6,-345]],OUT,6)}
  rr(-47,-202,94,22,6,o.belt||C.gold,5);
  if(o.snakes)snake(-34,-325,-1,o.snakes,t,o.sf||-1,{cut:o.cut});
  poly([[-14,-352],[-16,-330],[20,-330],[20,-356]],sk,5);
  at(6,-345,o.hs||1,(o.nod||0),()=>{g.translate(-6,345);
   if(o.hair)poly([[10,-452],[-50,-450,-46,-400],[-50,-350,-62,-325+(o.lh||0)],[-30,-318+(o.lh||0),-6,-345],[-2,-390]],o.hair,6);
   poly([[28,-440],[40,-424,38,-410],[58,-390],[44,-384],[48,-374],[42,-368],[46,-352,30,-346],[0,-342,-10,-356],[-38,-370,-38,-410],[-34,-452,0,-452],[18,-452,28,-440]],sk,6);
   if(o.hair)poly([[30,-446],[0,-468,-30,-446],[-48,-420,-36,-380],[-18,-376],[-14,-410,4,-420],[24,-424,30,-446]],o.hair,5);
   el(-8,-396,8,11,0,sk,4);if(o.ear){ci(-9,-377,7,C.gold,4);el(16,-382,9,6,0,'#e8967a',0)}
   if(o.beard){const L=o.bl||0;poly([[-8,-392],[2,-376,22,-378],[34,-384,48,-376],[42,-366],[54,-340,34,-312+L],[6,-318+L*.6,-10,-352]],o.beard,5);for(let i=0;i<3;i++)line([[6+i*11,-360],[14+i*10,-346,10+i*10,-326+L*.5]],'rgba(255,255,255,.22)',3);line([[36,-371],[46,-371]],'#7c2b2b',4)}else if(o.mouth)0;else if(o.ear)line([[35,-369],[45,-370]],'#b3243c',7);else line([[33,-368],[44,-369]],OUT,4);
   if(o.mouth=='o')el(37,-367,7,10+2*sin(t*9),0,'#7c2b2b',4);if(o.mouth=='smile')line([[24,-371],[34,-360,46,-373]],o.ear?'#b3243c':OUT,o.ear?7:5);if(o.mouth=='laugh')poly([[20,-374],[48,-376],[46,-352-4*sin(t*22),32,-350-4*sin(t*22)],[22,-354,20,-374]],'#7c2b2b',4);
   const bl=o.sleep||(!o.blind&&(t+(o.x||0)*.013)%3.4<.13);if(bl)line([[14,-404],[24,-400,34,-405]],OUT,5);else{poly([[10,-404],[22,-418,36,-406],[22,-396,10,-404]],C.white,4);o.blind?ci(24,-406,5.5,'#a9b4c4',0):ci(26,-406,5.5,OUT,0);if(o.ear)line([[35,-407],[23,-415],[9,-405],[2,-409]],OUT,4)}
   if(o.hag){el(24,-406,13,10,0,'#ffd257',4);el(27,-406,3.5,8,0,OUT,0);poly([[40,-400],[70,-396,92,-366],[70,-362,42,-376]],sk,5);ci(66,-384,4.5,'#7be0a0',2);poly([[14,-352],[44,-356],[62,-326],[36,-332]],sk,5);poly([[30,-370],[40,-371],[35,-356]],C.white,3);for(const w of[[[-2,-374],[6,-364,4,-352]],[[8,-390],[16,-384,26,-386]]])line(w,OUT,3)}
   line(o.angry?[[8,-428],[36,-416]]:o.fear?[[8,-420],[24,-434,36,-430]]:[[8,-420],[22,-430,38,-420]],o.brow||o.hair||OUT,7);
   if(o.veil){const V=[[-44,-428],[-52,-380,-58,-316],[-20,-300,20,-306],[50,-322,56,-384],[30,-392,4,-384],[-4,-400,-6,-428]];poly(V,'#8fa0b8',6);g.save();poly(V,null,0);g.clip();for(let j=0;j<8;j++)for(let i=0;i<9;i++)ci(-56+i*14+(j%2)*7,-420+j*16,4.5,null,2.5,'#5a6a86');g.restore()}
   hat(o.hat,t,o.hc)});
  if(o.snakes)snake(34,-325,1,o.snakes,t+1,o.sf||1,{cut:o.cut});
  if(o.h1)arm(6,-306,o.h1,o.robe2||o.robe,o.b1||1,o.cuff||C.gold,sk,o.i1,o.band)})})}
function hat(k,t,c){if(k=='crown'){poly([[-38,-436],[-46,-496],[-22,-468],[-6,-508],[10,-470],[34,-498],[34,-434],[0,-424,-38,-436]],C.gold,6);ci(-6,-508,8,C.red,4);ci(-46,-496,6,C.turq,4);ci(34,-498,6,C.turq,4);ci(-2,-446,8,C.turq,4)}
 if(k=='cook'){poly([[-38,-432],[-44,-470,-60,-490],[-40,-530,-6,-514],[30,-530,40,-494],[34,-470,34,-434],[0,-424,-38,-432]],C.white,6);line([[-36,-446],[0,-438,32,-448]],c||C.red,9)}
 if(k=='turban'){poly([[-44,-430],[-62,-470,-20,-492],[30,-500,42,-458],[44,-436,30,-430],[0,-420,-44,-430]],c||C.white,6);line([[-44,-446],[0,-480,40,-462]],OUT,4);line([[-34,-432],[6,-456,40,-446]],OUT,4)}
 if(k=='helmet'){poly([[-40,-424],[-46,-480,0,-494],[40,-484,38,-424],[0,-414,-40,-424]],c||C.gold,6);poly([[-6,-492],[0,-530],[8,-492]],C.red,5);line([[-38,-436],[0,-426,36,-436]],C.red,8);poly([[-40,-424],[-46,-380,-40,-350],[-16,-350],[-14,-418]],c||C.gold,5)}
 if(k=='cap'){poly([[-38,-432],[-36,-482,4,-486],[36,-476,34,-432],[0,-424,-38,-432]],c||C.turq,6)}
 if(k=='khud'){poly([[-41,-424],[-46,-476,0,-492],[42,-480,39,-424],[0,-414,-41,-424]],c||'#b9c4d6',6);poly([[-4,-488],[-10,-540,-52,-548],[-34,-520,-14,-484]],C.white,5);poly([[2,-490],[-2,-560,-30,-584],[18,-566,14,-488]],C.red,5);line([[-39,-434],[0,-424,37,-434]],OUT,17);line([[-39,-434],[0,-424,37,-434]],C.gold,9);ci(2,-456,8,C.turq,4);poly([[-41,-424],[-48,-384,-42,-352],[-16,-352],[-14,-418]],c||'#b9c4d6',5)}
 if(k=='scarf'){poly([[34,-440],[10,-478,-30,-456],[-62,-420,-58,-350],[-76,-300,-84,-262],[-40,-290,-14,-326],[-22,-380,-16,-408],[6,-426,36,-424]],c||C.red,6);line([[-16,-406],[6,-424,35,-428]],C.gold,7)}
 if(k=='leo'){for(const d of[-1,1])ci(d*27-2,-492,14,'#e3a63a',6),ci(d*27-2,-492,6,'#8a4a22',0);poly([[-41,-422],[-48,-478,0,-496],[44,-484,40,-424],[0,-414,-41,-422]],c||'#e3a63a',6);for(const q of[[-24,-462],[-4,-478],[16,-464],[-8,-452],[28,-448]])ci(q[0],q[1],5,'#6b3a18',0);line([[-39,-434],[0,-424,37,-434]],OUT,17);line([[-39,-434],[0,-424,37,-434]],C.gold,9);poly([[-41,-424],[-50,-384,-44,-350],[-16,-352],[-14,-418]],c||'#e3a63a',5);for(const q of[[-32,-402],[-26,-376]])ci(q[0],q[1],5,'#6b3a18',0)}
 if(k=='fur'){poly([[-38,-436],[-44,-500,-10,-556],[2,-566,12,-552],[40,-500,36,-436]],c||RED,6);line([[0,-552],[4,-500,2,-444]],C.gold,6);if(c=='#7d1f2a')star8(4,-486,17,C.gold,4);poly([[-48,-420],[-56,-452,-40,-456],[-20,-466,0,-456],[24,-466,40,-454],[54,-446,46,-420],[20,-410,0,-418],[-26,-408,-48,-420]],C.brown2,6);for(let i=0;i<5;i++)line([[-36+i*18,-446],[-32+i*18,-428]],'#7d5a3a',4)}
 if(k=='horn'){for(const d of[-1,1])poly([[d*24-4,-446],[d*70,-470,d*58,-540],[d*40,-500,d*6-4,-470]],'#d9cfe6',5);poly([[-38,-432],[-42,-476],[-20,-456],[-3,-492],[14,-456],[36,-476],[34,-432],[0,-422,-38,-432]],c||'#8f97b3',6);ci(-3,-448,8,'#7be0a0',4)}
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
function simurgh(x,y,s,t,o={}){const fo=o.fold||0;at(x,y,s,o.rot||0,()=>{const fl=sin(t*4);for(let i=0;i<5;i++){const a=.15*i;poly([[-60,10],[-260,60+i*42+fl*14,-420-i*14,20+i*62+sin(t*3+i)*24],[-250,90+i*42,-40,34]],[C.red,C.gold,C.turq,C.green,C.purple][i],6)}
 for(const d of[1,-1]){g.save();g.translate(0,-10);g.scale(1,d<0?.8:1);for(let r=0;r<3;r++)for(let i=0;i<7;i++){const a=lerp(-PI/2-.95+i*.27+(d<0?.35:0)-fl*.33,-PI+.02+i*.085+(d<0?.12:0)-fl*.03,fo),L=(300-r*78)*(1-.05*Math.abs(i-3))*(1-.12*fo);at(d<0?40:0,0,1,a,()=>poly([[0,-14],[L*.6,-34,L,0],[L*.6,34,0,14]],[C.gold,'#e2702c',C.red][r],5))}g.restore()}
 if(o.rider)o.rider();
 poly([[-90,16],[-40,-50,60,-40],[110,-60,130,-110],[170,-120,176,-84],[160,-10,80,34],[0,60,-90,16]],'#e2702c',7);
 poly([[168,-112],[214,-96],[168,-80]],C.gold,5);ci(152,-102,8,C.white,4);ci(154,-102,3.5,OUT,0);for(let i=0;i<3;i++)poly([[134,-120],[110-i*16,-160-i*4,86-i*20,-150+i*18],[110,-130,130,-104]],[C.red,C.gold,C.turq][i],4)})}

/* ---- added for episode 2 ---- */
function drop(x,y,s,col='#7fc3ea'){at(x,y,s,0,()=>poly([[0,-16],[13,4,0,12],[-13,4,0,-16]],col,4))}
/* swaddled baby, about 230 wide, lying on y; o: cry, smile, hood, hair, blanket */
function baby(x,y,s,t,o={}){const w=sin(t*(o.cry?11:2))*(o.cry?.05:.02);at(x,y,s,(o.rot||0)+w,()=>{
 poly([[-40,-86],[60,-104,130,-52],[158,-14,120,0],[20,8,-50,-2],[-74,-44,-40,-86]],o.blanket||C.red,7);
 g.save();g.beginPath();g.moveTo(-40,-86);g.quadraticCurveTo(60,-104,130,-52);g.quadraticCurveTo(158,-14,120,0);g.quadraticCurveTo(20,8,-50,-2);g.clip();for(let i=0;i<4;i++)line([[-10+i*42,-120],[18+i*42,-50,-10+i*42,20]],C.gold,9);g.restore();
 if(o.hood!==1){for(const q of[[-96,-104,-.7],[-66,-120,-.2],[-118,-76,-1.2],[-40,-112,.3]])at(q[0],q[1],1,q[2],()=>poly([[-22,18],[-30,-14,-6,-24],[14,-30,16,-14],[4,-14,4,-6],[26,-2,22,18]],o.hair||C.white,5))}
 ci(-62,-58,52,C.skin,6);
 if(o.hood!==1){poly([[-112,-66],[-108,-112,-60,-114],[-14,-112,-12,-66],[-26,-90,-44,-92],[-56,-80,-68,-92],[-92,-92,-112,-66]],o.hair||C.white,5)}else poly([[-114,-40],[-124,-116,-62,-118],[0,-116,-10,-40],[-14,-92,-62,-92],[-110,-92,-114,-40]],o.blanket||C.red,6);
 const c=o.cry;for(const d of[-1,1]){if(c||t%3.1<.14||o.smile)line([[-62+d*22-9,-58],[-62+d*22,o.smile?-68:c?-52:-54,-62+d*22+9,-58]],OUT,5);else{ci(-62+d*22,-58,7.5,OUT,0);ci(-60+d*22,-61,2.6,C.white,0)}line([[-62+d*22-9,-74-(c?d*3:0)],[-62+d*22+9,-74+(c?d*3:0)]],o.hair||'#d9d3c8',6);ci(-62+d*36,-38,8,'#e8967a',0)}
 if(c){el(-62,-30,13,10+sin(t*11)*3,0,'#7c2b2b',4);for(const d of[-1,1])for(let k=0;k<2;k++){const u=(t*.9+k*.5+(d>0?.25:0))%1;drop(-62+d*(34+u*34),-50+u*u*70-u*20,.9*(1-u*.5))}}else line([[-74,-34],[-62,o.smile?-20:-28,-50,-34]],'#7c2b2b',5);
 if(o.arms)for(const d of[-1,1])at(30+d*26,-66,1,d*.4+sin(t*7+d)*.22,()=>{line([[0,0],[0,-46]],OUT,27);line([[0,0],[0,-46]],C.skin,16);ci(0,-52,13,C.skin,5)})})}
function heart(x,y,s,col=C.red){at(x,y,s,0,()=>poly([[0,34],[-60,-10,-34,-36],[-12,-50,0,-22],[12,-50,34,-36],[60,-10,0,34]],col,6))}
/* simurgh feather, base at 0,0 pointing up, about 300 tall */
function feather(x,y,s,r,o={}){at(x,y,s,r,()=>{if(o.glow){g.save();for(let i=3;i>0;i--){g.globalAlpha=.16*o.glow;el(0,-160,50+i*38,130+i*36,0,'#ffe58a',0)}g.restore()}
 poly([[0,20],[-70,-110,-30,-250],[-10,-300,22,-312],[66,-220,44,-120],[30,-50,0,20]],C.gold,7);poly([[0,-30],[-44,-130,-14,-232],[2,-262,18,-270],[46,-200,30,-120],[20,-70,0,-30]],'#e2702c',4);
 el(10,-196,20,34,.08,C.turq,5);el(11,-196,9,17,.08,C.lapis2,0);line([[0,70],[-4,-60,16,-290]],OUT,7);line([[0,66],[-4,-60,14,-270]],C.cream,3);for(const d of[-1,1])for(let i=0;i<3;i++)line([[0,-40-i*34],[d*22,-62-i*36]],OUT,3)})}
/* horse, feet at 0, facing right, back about -262.
 since ep05: bare:1 no saddle/bridle; spots 0..1 (Rakhsh, use cast RX()); rear 0..1 stands on hind legs; press 0..1 legs slide out, belly on the ground;
 ey 'wide'|'angry'|'calm'|'shut'; rope:1 lasso round the neck; dk far-leg colour; rider = P() options without x,y (drawn seated, with a leg) */
function horse(x,y,s,t,o={}){const c=o.col||'#8a5230',c2=o.mane||'#2a1c17',r=o.run||0,R=o.rear||0,pz=o.press||0;at(x,y+(r?-Math.abs(sin(t*r))*16*s:0),[s*(o.f||1),s],r?sin(t*r)*.035:0,()=>{
 if(R){g.translate(-130,0);g.rotate(-R*.62);g.translate(130,0)}if(pz)g.translate(0,128*pz);
 poly([[-186,-236],[-262,-250-sin(t*5)*14,-300-sin(t*4)*10,-130],[-268,-150,-236,-110],[-236,-190,-176,-196]],c2,6);
 const leg=(hx,hy,ph,dk)=>{let a=r?sin(t*r+ph)*.62:0,b=r?Math.max(0,cos(t*r+ph))*1.05:0;if(R&&hx>0){a=lerp(a,(dk?1.15:1.5)+sin(t*9+ph)*.18,R);b=lerp(b,1.9+sin(t*9+ph)*.2,R)}if(pz){a=lerp(a,(hx>0?1:-1)*(dk?1.32:1.2),pz);b*=1-pz}const kx=hx+sin(a)*100,ky=hy+cos(a)*100,fx=kx+sin(a-b)*92,fy=ky+cos(a-b)*92;line([[hx,hy],[kx,ky],[fx,fy]],OUT,41);line([[hx,hy],[kx,ky],[fx,fy]],dk?(o.dk||'#5f3820'):c,29);at(fx,fy,1,-(a-b),()=>poly([[-18,-6],[16,-6],[24,16],[-20,16]],OUT,4))};
 if(o.dark!==0){leg(-120,-200,2.6,1);leg(112,-200,.6,1)}
 const B=[[-190,-190],[-200,-258,-130,-264],[-40,-240,70,-262],[120,-300,150,-384],[172,-400,196,-396],[196,-432],[216,-404],[262,-366,284,-318],[290,-292,262,-286],[226,-292,206,-318],[194,-240,160,-190],[120,-140,20,-150],[-100,-140,-190,-190]];poly(B,c,7);
 if(o.spots){g.save();poly(B,null,0);g.clip();const S=[[-160,-222],[-118,-240],[-140,-186],[-92,-200],[-62,-232],[-40,-184],[-14,-216],[16,-178],[34,-236],[62,-200],[92,-246],[106,-196],[134,-226],[126,-290],[164,-266],[150,-330],[186,-306],[178,-354],[214,-352],[238,-326],[-104,-162],[-6,-160],[80,-164],[-178,-200],[146,-184]];S.forEach((q,i)=>{const k=back(cl(o.spots*S.length-i));if(k>0)at(q[0],q[1],k*(i>16&&i<20?.62:.95),i*1.7,()=>{for(let j=0;j<4;j++)el(cos(j*PI/2)*8,sin(j*PI/2)*8,9,7.5,j*PI/2,'#cf3350',0);ci(0,0,4.5,'#8e1f3c',0)})});g.restore();poly(B,null,7)}
 poly([[188,-424],[136,-420,112,-342],[90,-290,58,-262],[104,-262,126,-296],[150,-350,170,-388],[186,-396,200,-392]],c2,6);
 leg(-140,-196,0);leg(130,-196,3.4);if(o.spots>=1)for(const q of[[-140,-176],[126,-176]])at(q[0],q[1],.8,q[0],()=>{if(!r&&!R&&!pz){for(let j=0;j<4;j++)el(cos(j*PI/2)*8,sin(j*PI/2)*8,9,7.5,j*PI/2,'#cf3350',0);ci(0,0,4.5,'#8e1f3c',0)}});
 if(o.ey&&o.ey!='shut'&&(o.ey!='calm'||t%3.1>.14)){el(224,-362,14,13,0,C.white,4);ci(o.ey=='wide'?226:228,-361,o.ey=='wide'?5:7,OUT,0);if(o.ey=='angry')line([[206,-380],[240,-370]],OUT,8);if(o.ey=='wide')line([[208,-388],[224,-394,240,-384]],OUT,5)}else if(o.ey)line([[212,-362],[226,-354,238,-362]],OUT,6);else ci(226,-362,7,OUT,0);
 ci(272,-308,4,OUT,0);if(o.smile)line([[266,-292],[244,-288,234,-306]],OUT,5);else line([[262,-292],[246,-300]],OUT,4);if(o.neigh)poly([[270,-290],[262,-262-o.neigh*8],[238,-272],[242,-298]],'#7c2b2b',5);
 if(!o.bare){line([[212,-396],[236,-330],[268,-326]],C.gold,7);line([[238,-330],[150,-290,60,-300]],C.red2,6);
 poly([[-90,-256],[0,-240,72,-262],[84,-180],[0,-160,-96,-180]],o.cloth||C.red,6);line([[-92,-194],[0,-174,80,-194]],C.gold,8)}
 if(o.rope){line([[108,-326],[160,-250,206,-300]],OUT,19);line([[108,-326],[160,-250,206,-300]],C.sand,10);ci(196,-282,11,C.sand,5)}
 if(o.rider){const q=o.rider,z=q.s||1;g.save();g.beginPath();g.rect(-900,-1500,1800,1500-228);g.clip();P(Object.assign({x:-8,y:-252+192*z},q));g.restore();const w=54*z,L=[[-14,-236],[74,-222,60,-160],[54,-120,30,-92]];line(L,OUT,w+11);line(L,q.robe,w);g.save();g.lineCap='butt';for(const e of[[46,-206],[58,-164],[44,-122]])line([[e[0]-16*z,e[1]-3],[e[0]+16*z,e[1]+3]],q.pc||C.gold,7);g.restore();poly([[8,-100],[48,-94],[84,-74],[80,-60],[4,-60]],q.shoe||C.gold2,6)}})}
/* big nest: draw nestB, then who sits inside, then nestF. rim centre at 0,0; about 620 wide */
function nestB(x,y,s){at(x,y,s,0,()=>{el(0,0,300,62,0,'#4a2c1c',8)})}
function nestF(x,y,s){at(x,y,s,0,()=>{poly([[-310,-6],[-160,62,0,62],[160,62,310,-6],[290,120,150,164],[0,184,-150,164],[-290,120,-310,-6]],C.brown,8);for(let i=0;i<34;i++){const a=(rnd(i)-.5)*560,b=rnd(i+40),yy=60+b*78-Math.abs(a)*.14;line([[a-54,yy+(rnd(i+9)-.5)*46],[a,yy-8,a+54,yy+(rnd(i+3)-.5)*46]],['#a8692f','#54301f','#c98b4a'][i%3],8)}for(const d of[-1,1])for(let i=0;i<3;i++)line([[d*(270-i*50),30+i*24],[d*(345-i*26),-26+i*46]],i%2?'#a8692f':'#54301f',10)})}
function chick(x,y,s,t,o={}){const op=o.open?Math.abs(sin(t*9+x)):0;at(x,y+(o.open?-Math.abs(sin(t*6+x))*10*s:0),[s*(o.f||1),s],0,()=>{
 for(let i=0;i<3;i++)poly([[-6,-122],[-22-i*14,-158+i*6,-34-i*14,-146+i*14],[-20,-130,-16,-112]],[C.red,C.gold,C.turq][i],4);
 poly([[-50,-10],[-74,-70,-36,-100],[-30,-134,10,-134],[48,-128,44,-90],[64,-40,46,-6],[0,14,-50,-10]],'#e2702c',6);poly([[-40,-62],[-84,-50,-70,-10],[-40,-20,-22,-44]],C.gold,5);el(14,-40,24,30,0,'#f3a75e',0);
 ci(16,-100,11,C.white,4);ci(19,-100,5,OUT,0);poly([[42,-104],[78,-104-op*24],[46,-90]],C.gold,5);poly([[44,-92],[74,-88+op*16],[42,-80]],C.gold2,5)})}
/* rocky crag, top (flat, w wide) at x,y going down to the bottom */
function crag(x,y,w,col='#5a5a86',col2='#474670'){at(x,y,1,0,()=>{poly([[-w/2,0],[-w*.2,-16],[w*.25,-10],[w/2,0],[w*.62,170],[w*.58,300],[w*.85,560],[w*1.1,1100],[-w*1.1,1100],[-w*.8,540],[-w*.6,330],[-w*.66,150]],col,8);poly([[w*.12,30],[w*.4,60],[w*.42,260],[w*.7,700],[w*.3,700],[w*.2,320]],col2,0);for(const q of[[-.35,60,-.42,200],[-.1,90,-.2,330],[-.5,380,-.62,560],[.1,420,.05,640],[.48,320,.6,520]])line([[q[0]*w,q[1]],[q[2]*w,q[3]]],OUT,6)})}
/* sleeper with a red quilt (same bed as in episode 1); o = person options */
function bed(t,o,shake=0){poly([[110,1170],[100,1110,200,1104],[310,1100,320,1170]],C.cream,7);at(230+sin(t*14)*3*shake,1128,1.02,-PI/2+.12,()=>{g.translate(0,395);P(Object.assign({},o,{x:0,y:0,s:1,t,sleep:1,robe:'rgba(0,0,0,0)',robe2:null,pat:null,skin:C.skin,cape:null,halo:null,h1:null,h2:null}))});
 rr(60,1165,960,110,18,C.brown,8);at(640,1160,1,0,()=>{poly([[-330,10],[-330,-90,-200,-100-sin(t*2)*6],[40,-150,330,-60],[340,10]],RED,8);for(let i=0;i<6;i++)star8(-230+i*95,-36,24,C.gold,4)})}

/* ---- added for episode 3 ---- */
/* brick tower with battlements, top edge at y */
function tower(k,x,y,w,o={}){cached('tw'+k,()=>{rr(x-w/2,y,w,1500-y,0,o.c||'#b07b52',9);g.save();g.beginPath();g.rect(x-w/2+5,y,w-10,1500);g.clip();for(let j=0;j<(1500-y)/60;j++)for(let i=-1;i<w/74+1;i++)if(rnd(i*7+j*13)>.45)rr(x-w/2+i*74-(j%2)*30+5,y+34+j*60,64,50,5,rnd(i+j*5)>.5?'#a06c46':'#bd8a62',0);g.fillStyle='rgba(30,15,50,.22)';g.fillRect(x+w*.28,y,w,1500);g.restore();
 rr(x-w/2-22,y,w+44,38,6,'#c08a5f',8);for(let i=0;i<Math.round(w/50);i++)if(i%2)star4(x-w/2+i*50,y+19,12,C.gold);const n=Math.max(3,Math.round((w+44)/92)),q=(w+44)/n;for(let i=0;i<n;i++)poly([[x-w/2-22+i*q+8,y],[x-w/2-22+i*q+8,y-40],[x-w/2-22+i*q+q/2,y-66],[x-w/2-22+i*q+q-8,y-40],[x-w/2-22+i*q+q-8,y]],'#c08a5f',7);
 for(const v of o.win||[]){archPath(v[0],v[1],v[2],v[2]*1.5);fs(v[3]||'#ffd98a',8);line([[v[0],v[1]-v[2]*1.45],[v[0],v[1]]],OUT,6);line([[v[0]-v[2]/2,v[1]-v[2]*.6],[v[0]+v[2]/2,v[1]-v[2]*.6]],OUT,6)}})}
/* Rudabeh's braid along control points, k = how much is let down */
function braid(P0,k,t,w=40){if(k<=0.01)return;const L=[];let D=0;for(let i=1;i<P0.length;i++){const a=P0[i-1],b=P0[i],n=Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/14);for(let j=i>1?1:0;j<=n;j++)L.push([lerp(a[0],b[0],j/n),lerp(a[1],b[1],j/n)])}
 const m=Math.max(2,Math.floor((L.length-1)*k)),y0=P0[P0.length-2][1];const q=L.slice(0,m+1).map((p,i)=>[p[0]+Math.max(0,p[1]-y0)*.05*sin(t*2+p[1]*.008),p[1]]);
 const pa=()=>{g.beginPath();q.forEach((p,i)=>i?g.lineTo(...p):g.moveTo(...p))};g.lineCap='round';g.lineJoin='round';pa();g.strokeStyle='#0c0814';g.lineWidth=w+12;g.stroke();pa();g.strokeStyle='#2b2038';g.lineWidth=w;g.stroke();
 for(let i=2;i<q.length-1;i+=2){const a=Math.atan2(q[i][1]-q[i-1][1],q[i][0]-q[i-1][0]);at(q[i][0],q[i][1],1,a,()=>{const d=i%4?1:-1;line([[-10,d*w*.4],[6,d*w*.2,10,-d*w*.12]],i%8==2?'#8f7ab8':'#5d4a7c',4)})}
 for(let i=14;i<q.length-4;i+=16)star4(q[i][0],q[i][1],13,C.gold);const e=q[q.length-1],b=q[Math.max(0,q.length-3)],a=Math.atan2(e[1]-b[1],e[0]-b[0]);at(e[0],e[1],w/40,a-PI/2,()=>{poly([[-14,0],[-30,40,-6,72],[4,52,8,72],[30,36,14,0]],'#2b2038',6);rr(-22,-12,44,20,6,C.gold,6)})}
/* bow, held at 0,0; pull 0..1, arrow on string if ar */
function bow(pull=0,ar=1){const p=-28-pull*70;line([[-20,-120],[p,0],[-20,120]],C.cream,4);const b=[[-20,-124],[44,-70,24,0],[44,70,-20,124]];line(b,OUT,20);line(b,C.brown,10);if(ar)arrow(p+130,0,1)}
function arrow(x,y,s,r=0){at(x,y,s,r,()=>{line([[-130,0],[40,0]],OUT,13);line([[-130,0],[40,0]],C.sand,6);poly([[36,-13],[72,0],[36,13]],C.grey,5);for(const d of[-1,1])poly([[-132,0],[-158,d*18],[-124,d*18],[-100,0]],C.red,4)})}
/* cypress, base at x,y, about 330 tall */
function cypress(x,y,s,o={}){at(x,y,s,o.rot||0,()=>{rr(-13,-60,26,62,4,C.brown,6);poly([[0,-340],[-80,-190,-58,-60],[0,-30,58,-60],[80,-190,0,-340]],o.col||'#2f7a55',7);for(let i=0;i<6;i++)line([[(i%2?14:-24),-90-i*36],[(i%2?26:-10),-112-i*36]],o.col2||'#5fae7c',6)})}
/* elephant, feet at 0, facing right, back about -390 */
function elephant(x,y,s,t,o={}){const c=o.col||'#8f97b3',dk2=o.dk||'#6b7390',w=o.walk||0;at(x,y,[s*(o.f||1),s],w?sin(t*w)*.012:0,()=>{
 line([[-236,-300],[-280,-220,-262+sin(t*3)*16,-150]],OUT,20);line([[-236,-300],[-280,-220,-262+sin(t*3)*16,-150]],c,9);
 const leg=(hx,ph,dk)=>{const a=w?sin(t*w+ph)*.24:0,l=w?Math.max(0,cos(t*w+ph))*18:0;at(hx,-210,1,a,()=>{rr(-40,-20,80,230-l,20,dk?dk2:c,8);for(let i=-1;i<2;i++)ci(i*22,200-l,8,C.cream,3);line([[-36,150-l],[36,150-l]],C.gold,9)})};
 leg(-120,2.4,1);leg(120,.8,1);poly([[-240,-200],[-270,-360,-130,-388],[20,-410,150,-370],[220,-300,190,-180],[60,-130,-100,-140],[-200,-140,-240,-200]],c,8);leg(-172,0);leg(80,3.3);
 poly([[-130,-392],[-20,-412,80,-392],[104,-280,96,-190],[-20,-160,-140,-190],[-150,-300,-130,-392]],o.cloth||C.red,7);for(let i=0;i<4;i++)star8(-98+i*56,-236,20,C.gold,4);line([[-140,-196],[-20,-166,96,-196]],C.gold,10);
 const tr=[[262,-330],[330,-250,300,-150+sin(t*2)*12],[290,-90,340+sin(t*2)*10,-96+sin(t*2)*16]];line(tr,OUT,58);line(tr,c,44);for(let i=0;i<4;i++)line([[290-i*2,-250+i*32],[322-i*3,-254+i*32]],dk2,4);
 poly([[130,-400],[160,-470,240,-456],[310,-430,304,-340],[296,-270,220,-262],[140,-270,130,-400]],c,8);poly([[250,-290],[300,-240,360,-268],[310,-290,272,-318]],C.white,6);if(o.dizzy){for(const d of[-1,1])line([[246,-376-d*10],[268,-376+d*10]],OUT,6)}else ci(256,-376,7,o.rage?C.red:OUT,o.rage?4:0);line(o.rage?[[236,-402],[272,-386]]:[[240,-396],[258,-402,270,-392]],OUT,o.rage?9:5);
 at(166,-390,1,sin(t*2.6)*.1,()=>poly([[10,-40],[-90,-70,-100,20],[-90,110,-20,120],[40,60,10,-40]],o.ear||'#a3abc6',8));poly([[176,-454],[240,-480,290,-440],[262,-412,240,-420],[210,-430,176,-454]],o.cloth||C.red,6);ci(240,-440,11,C.gold,5);if(o.top)at(-20,-398,1,0,o.top)})}
/* open treasure chest, base at 0,0, about 200 wide */
function chest(x,y,s,t){at(x,y,s,0,()=>{poly([[-100,-86],[-90,-170,0,-176],[90,-170,100,-86]],C.brown2,7);for(let i=0;i<9;i++)ci(-76+i*19,-92-rnd(i)*24,17,[C.gold,C.gold,C.red,C.gold,C.turq][i%5],5);rr(-104,-86,208,86,8,C.brown,7);line([[-100,-46],[100,-46]],C.gold,9);rr(-18,-66,36,42,6,C.gold,6);for(let i=0;i<3;i++)star4(-60+i*60,-120-i%2*30,20*Math.abs(sin(t*3+i*2)),C.white)})}
/* walled city with domes, base line at y, about 700 wide */
function city(x,y,s,o={}){const a=o.a||'#c99a6b',b=o.b||C.turq,l=o.l||'#ffd98a';at(x,y,s,0,()=>{for(const q of[[-210,-190,120,150],[0,-250,170,200],[205,-180,120,140]]){rr(q[0]-q[2]/2,q[1],q[2],-q[1],0,a,7);poly([[q[0]-q[2]*.52,q[1]],[q[0]-q[2]*.66,q[1]-q[2]*.6,q[0],q[1]-q[2]*.95],[q[0]+q[2]*.66,q[1]-q[2]*.6,q[0]+q[2]*.52,q[1]]],b,7);line([[q[0],q[1]-q[2]*.93],[q[0],q[1]-q[2]*.93-34]],C.gold,8);archPath(q[0],q[1]+90,q[2]*.34,70);fs(l,5)}
 for(const d of[-1,1]){rr(d*318-36,-260,72,260,0,a,7);poly([[d*318-46,-260],[d*318,-340],[d*318+46,-260]],o.r||C.red,7)}rr(-330,-110,660,110,0,a,7);for(let i=0;i<12;i++)rr(-326+i*56,-136,34,28,3,a,6);archPath(0,0,110,120);fs(C.brown2,7)})}
/* round tent, base y, about 420 wide */
function tent(x,y,s,c1=C.red,c2=C.cream,t=0){at(x,y,s,0,()=>{line([[0,-400],[0,-480]],OUT,12);poly([[0,-476],[50+sin(t*5)*8,-462,84,-468+sin(t*6)*8],[50,-440,0,-436]],C.gold,5);poly([[-200,0],[-190,-200],[190,-200],[200,0]],c1,8);for(let i=0;i<3;i++)poly([[-140+i*110,0],[-134+i*106,-200],[-84+i*106,-200],[-88+i*112,0]],c2,0);poly([[-230,-190],[-90,-260,0,-404],[90,-260,230,-190]],c1,8);poly([[-80,-190],[-40,-280,0,-404],[40,-280,80,-190]],c2,5);for(let i=0;i<8;i++)poly([[-230+i*57.5,-192],[-201+i*57.5,-148],[-172.5+i*57.5,-192]],i%2?C.gold:C.turq,5);poly([[-56,0],[-40,-130,0,-160],[40,-130,56,0]],OUT,0)})}
/* speech bubble centred x,y; tail tip at tx,ty relative to the centre */
function bub(x,y,w,s,sz,k,tx,ty,col=RED){if(k<=0)return;at(x,y,back(k),0,()=>{const h=sz*.95,cx=cl(tx*.6,-w/2+50,w/2-50),cy=cl(ty*.6,-h+30,h-30),a=Math.atan2(ty-cy,tx-cx),px=-sin(a)*28,py=cos(a)*28;rr(-w/2,-h,w,h*2,34,C.cream,8);poly([[cx+px,cy+py],[tx,ty],[cx-px,cy-py]],C.cream,8);rr(-w/2+4,-h+4,w-8,h*2-8,30,C.cream,0);txt(s,0,6,sz,col)})}

/* ---- added for episode 4 ---- */
/* Sam's mace, later Rostam's: hand at 0,0 */
function gorz(k=1){at(0,0,k,0,()=>{line([[0,60],[0,-150]],OUT,24);line([[0,60],[0,-150]],C.brown,13);for(let i=0;i<8;i++)at(0,-185,1,i*PI/4,()=>poly([[-12,-40],[0,-72],[12,-40]],C.gold,5));ci(0,-185,46,C.grey,6);star8(0,-185,26,C.gold,4)})}
/* flames, base at x,y, about 330 tall */
function fire(x,y,s,t,h=1){at(x,y,s,0,()=>{const fl=(k,w,H,c)=>poly([[-w,0],[-w*1.25,-H*.45,-w*.35+sin(t*9+k)*16,-H*.7],[-w*.1,-H*.8,sin(t*7+k)*26,-H],[w*.3,-H*.72,w*.5,-H*.62],[w*1.25,-H*.4,w,0],[0,26,-w,0]],c,7);fl(0,130,330*h,'#c23a2b');fl(1,92,240*h,'#e9792c');fl(2,52,140*h,'#ffd257')})}
/* bronze brazier, feet at x,y, rim about -170 */
function brazier(x,y,s,t,h=1){at(x,y,s,0,()=>{for(const d of[-1,1])line([[d*60,-90],[d*104,-6]],OUT,28),line([[d*60,-90],[d*104,-6]],C.gold2,15);fire(0,-160,.95,t,h);poly([[-160,-176],[160,-176],[130,-60,0,-56],[-130,-60,-160,-176]],C.gold2,8);line([[-138,-150],[138,-150]],C.gold,9);for(let i=-2;i<3;i++)star4(i*46,-112,15,C.cream)})}
/* lion, feet at x,y, facing right; bow 0..1 lowers the head to the ground; cub:1 = no mane */
function lion(x,y,s,t,o={}){const b=o.bow||0,c='#dfa04a',c2='#8a4a22',w=o.walk||0,sy=lerp(-196,-120,b),hx=lerp(150,206,b),hy=lerp(-236,-72,b);at(x,y,[s*(o.f||1),s],0,()=>{
 const tp=[[-150,-170],[-250,-190,-240,-270+sin(t*3)*16],[-236,-310,-206+sin(t*3)*14,-316]];line(tp,OUT,25);line(tp,c,13);ci(-204+sin(t*3)*14,-318,20,c2,6);
 const leg=(ax,ay,bx,d,k)=>{const q=w?sin(t*w+k)*34:0;line([[ax,ay],[bx+q,-16]],OUT,51);line([[ax,ay],[bx+q,-16]],d?'#b97a30':c,39);el(bx+q+10,-12,34,17,0,d?'#b97a30':c,6)};
 leg(-96,-120,-92,1,2.4);leg(96,sy+60,lerp(100,150,b),1,.7);
 poly([[-160,-110],[-176,-190,-90,-200],[10,-206,90,sy-14],[150,sy,140,sy+70],[60,sy+110,-30,-84],[-130,-64,-160,-110]],c,7);
 leg(-128,-120,-134,0,0);leg(116,sy+66,lerp(130,196,b),0,3.4);
 at(hx,hy,o.cub?1.25:1,.18*b,()=>{if(!o.cub)for(let i=0;i<15;i++)at(-10,4,1,i*2*PI/15+sin(t*2+i)*.04,()=>poly([[-22,-52],[0,-104],[22,-52]],i%2?c2:'#a85f2a',6));if(!o.cub)ci(-10,4,68,c2,0);
  for(const d of[-1,1]){ci(-6+d*38,-44,17,c,6);ci(-6+d*38,-44,7,'#a8623a',0)}ci(0,0,52,c,7);el(16,20,32,24,0,'#f3d79a',5);poly([[8,4],[32,4],[20,18]],'#5a2b1c',4);line([[20,18],[20,28],[8,36]],OUT,4);line([[20,28],[32,36]],OUT,4);
  if(o.sleep||b>.5||t%3.3<.14)for(const d of[-1,1])line([[6+d*22-8,-14],[6+d*22,-8,6+d*22+8,-14]],OUT,5);else for(const d of[-1,1])ci(6+d*22,-14,7,OUT,0),ci(8+d*22,-17,2.4,C.white,0)})})}
/* Rostam's silk doll on a wheeled horse, wheels stand on y */
function doll(x,y,s,t,o={}){at(x,y,s,o.rot||0,()=>{horse(0,-40,1,0,{col:'#e9c79a',mane:'#c2453a',cloth:C.turq});for(let i=0;i<9;i++)line([[-150+i*28,-206+(i%2)*5],[-138+i*28,-206+(i%2)*5]],C.red,5);rr(-200,-46,400,26,8,C.brown,7);for(const d of[-1,1])ci(d*140,-12,28,C.gold,7),star4(d*140,-12,18,RED);
 P(RS({x:-12,y:-118,s:.95,t:.5,cape:null,h1:[96,-372],h2:[60,-235],i1:()=>at(0,0,1,.3,()=>gorz(.8))}));line([[4,-420],[4,-388]],'rgba(120,40,30,0)',0);for(let i=0;i<4;i++)line([[-36+i*16,-318],[-30+i*16,-308]],C.cream,5)})}
/* balance: beam centre x,y; a = tilt (>0 = right pan down); L and R draw on the pans at 0,0 */
function balance(x,y,a,L,R){line([[x,y],[x,y+560]],OUT,38);line([[x,y],[x,y+560]],C.gold2,24);poly([[x-150,y+590],[x-60,y+530],[x+60,y+530],[x+150,y+590]],C.gold2,8);const w=275;for(const d of[-1,1]){const px=x+d*cos(a)*w,py=y+d*sin(a)*w;for(const e of[-1,1])line([[px,py],[px+e*140,py+250]],OUT,6);at(px,py+250,1,0,()=>{(d<0?L:R)();poly([[-165,-6],[165,-6],[120,62,0,66],[-120,62,-165,-6]],C.gold,8)})}at(x,y,1,a,()=>{rr(-w-14,-15,w*2+28,30,12,C.gold,7)});ci(x,y,32,C.red,7);star4(x,y,20,C.gold)}
/* clay milk jug, base at 0,0 */
function jug(c=C.turq){poly([[-24,0],[-46,-40,-16,-66],[-20,-88],[20,-88],[16,-66],[46,-40,24,0]],c,5);el(0,-88,20,7,0,C.white,4);line([[-30,-34],[30,-34]],C.cream,5)}
/* a nurse/doctor bowl etc: small stack of n plates, base at x,y */
function plates(x,y,n,s=1){at(x,y,s,0,()=>{for(let i=0;i<n;i++)el((rnd(i+3)-.5)*9,-i*13,62,14,0,i%2?C.cream:C.turq,5)})}

/* ---- added for episode 5 ---- */
/* rope along points (quadratic) */
function rope(p,w=10){line(p,OUT,w+9);line(p,C.sand,w)}
/* lasso loop, centre x,y */
function loop(x,y,a,b,r=0,w=10){for(const q of[[OUT,w+9],[C.sand,w]]){g.beginPath();g.ellipse(x,y,a,b,r,0,7);g.strokeStyle=q[0];g.lineWidth=q[1];g.stroke()}}
/* shepherd's crook, hand at 0,0 */
function crook(){const p=[[0,215],[0,-190],[0,-262,46,-252],[74,-236,56,-204]];line(p,OUT,23);line(p,C.brown,12)}
/* lute (barbat), sound hole at 0,0, neck to upper left; r = rotation */
function lute(r=0){at(0,0,1,r,()=>{rr(-150,-13,110,26,5,C.brown2,6);poly([[-160,-16],[-196,-46],[-180,-58],[-140,-18]],C.brown2,5);poly([[-60,-12],[-10,-74,58,-56],[104,-30,104,0],[104,30,58,56],[-10,74,-60,12]],'#c98544',7);ci(18,0,20,C.brown2,5);star4(18,0,12,C.gold);for(const y of[-6,0,6])line([[-150,y],[74,y]],C.cream,2.5);line([[74,-18],[74,18]],C.brown2,8)})}
/* musical note */
function note(x,y,s,col=C.gold,r=0){at(x,y,s,r,()=>{line([[14,-4],[14,-70]],OUT,15);line([[14,-70],[44,-58,40,-28]],OUT,15);el(0,0,20,15,-.35,col,6);line([[14,-6],[14,-70]],col,6);line([[14,-70],[42,-58,40,-30]],col,6)})}
/* a rose, about 90 wide */
function rose(x,y,s,r=0){at(x,y,s,r,()=>{for(let i=0;i<6;i++)at(0,0,1,i*PI/3,()=>el(0,-26,24,22,0,'#cf3350',5));ci(0,0,24,'#e0506a',5);line([[-10,4],[0,-16,12,0],[2,14,-4,2]],'#8e1f3c',5)})}

/* ---- added for episode 6 ---- */
/* mix two #rrggbb colours */
const mix=(a,b,k)=>'#'+[1,3,5].map(i=>Math.round(lerp(parseInt(a.slice(i,i+2),16),parseInt(b.slice(i,i+2),16),cl(k))).toString(16).padStart(2,'0')).join('');
/* thick demon arm with claws, same idea as arm(), reach about 205 */
function darm(sx,sy,h,col,bend=1,cuff=C.gold,item,claw=C.cream){const L=105;let dx=h[0]-sx,dy=h[1]-sy,d=Math.hypot(dx,dy)||1;const m=L*2-3;if(d>m){dx*=m/d;dy*=m/d;d=m}const hx=sx+dx,hy=sy+dy,k=Math.sqrt(Math.max(0,L*L-d*d/4)),ex=sx+dx/2-dy/d*k*bend,ey=sy+dy/2+dx/d*k*bend,fa=Math.atan2(hy-ey,hx-ex);
 if(item)at(hx,hy,1,0,item);if(claw===col){line([[sx,sy],[ex,ey],[hx,hy]],col,54);at(hx,hy,1,fa,()=>{for(const q of[-19,0,19])poly([[10,q-8],[45,q*1.15],[10,q+8]],col,0);el(4,0,30,28,0,col,0)});return}at(hx,hy,1,fa,()=>{for(const q of[-19,0,19])poly([[14,q-8],[45,q*1.15],[14,q+8]],claw,4);el(6,0,27,25,0,col,6)});limb([[sx,sy],[ex,ey],[lerp(ex,hx,.72),lerp(ey,hy,.72)]],48,col);at(lerp(ex,hx,.72),lerp(ey,hy,.72),1,fa,()=>rr(-9,-30,18,60,5,cuff,5))}
/* demon head, neck at 0,0, looks right. o: face,mane,horn,eye, roar 0..1, grin, sleep, dark (all one colour) */
function devH(t,o={}){const D=o.dark,F=D||o.face,M=D||o.mane,N=D||o.horn||C.cream,r=o.roar||0,lw=D?0:6;
 for(let i=0;i<15;i++)at(0,-52,1,i*2*PI/15+sin(t*2+i)*.04,()=>poly([[-20,-54],[sin(i*3)*8,-104-(i%3)*9],[20,-54]],M,lw&&5));ci(0,-52,64,M,0);
 for(const d of[-1,1]){poly([[d*28-6,-98],[d*92,-112,d*82,-196],[d*52,-140,d*4+4,-112]],N,lw);if(!D)for(let i=0;i<2;i++)line([[d*(48+i*17),-108-i*22],[d*(38+i*20),-122-i*20]],OUT,4)}
 for(const d of[-1,1])poly([[d*50,-70],[d*104,-92],[d*62,-34]],F,lw&&5);
 el(4,-50+r*5,62,60+r*9,0,F,lw);if(D){if(!o.sleep)for(const d of[-1,1])el(14+d*25,-66,14,8,d*.35,o.eye||'#ffd257',0);return}
 for(const d of[-1,1]){const x=14+d*25;if(o.sleep||t%3.7<.12)line([[x-14,-64],[x,-57,x+14,-64]],o.brow||M,6);else{el(x,-64,15,12,d*.2,o.eye||'#ffd257',4);el(x+3,-64,4,9,0,OUT,0)}line([[14+d*8,-76],[14+d*46,-94]],o.brow||M,11)}
 poly([[4,-54],[26,-54],[36,-34],[16,-26],[-4,-34]],o.nose||F,5);
 if(r>.05){poly([[-26,-18],[16,-28,56,-18],[54,24*r,16,16+28*r],[-22,24*r,-26,-18]],'#7c2b2b',5);for(let i=0;i<4;i++)poly([[-16+i*17,-21],[-8+i*17,-6],[0+i*17,-22]],C.white,3)}
 else if(o.grin){poly([[-28,-22],[16,-6,58,-24],[46,14,14,14],[-18,12,-28,-22]],C.white,5);for(let i=0;i<5;i++)line([[-14+i*14,-14],[-14+i*14,8]],OUT,3)}else line([[-24,-10],[16,-22,52,-12]],o.lip||OUT,6);
 for(const d of[-1,1])poly([[14+d*30-8,-8+r*12],[14+d*36,-38+r*8],[14+d*30+9,-8+r*12]],C.white,4)}
/* demon, feet at 0,0, facing right, about 500 tall with horns. o: col,belly,face,mane,horn,kilt,h1,h2,i1,i2,walk,lean,nod + devH options */
function dev(o){const s=o.s||1,t=o.t||0,D=o.dark,c=D||o.col,w=o.walk,st=w!=null?sin(w):0,br=sin(t*2.4+(o.x||0))*3,lw=D?0:6;at(o.x,o.y,[s*(o.f||1),s],o.rot||0,()=>{
 if(o.tail!==0){const tl=[[-50,-170],[-150,-130,-150+sin(t*3)*14,-240]];if(!D)line(tl,OUT,27);line(tl,c,15);poly([[-170+sin(t*3)*14,-236],[-150+sin(t*3)*16,-300],[-128+sin(t*3)*14,-236]],D||o.mane,lw&&5);}
 for(const d of[-1,1]){const fx=d*40+st*d*34,l=w!=null?Math.max(0,cos(w)*d)*16:0;if(D)line([[d*34,-150],[fx,-20-l]],c,56);else limb([[d*34,-150],[fx,-22-l]],52,c);at(fx,-l,1,0,()=>{poly([[-32,2],[-34,-34],[24,-36],[52,-8],[46,4]],c,lw);if(!D)for(let i=0;i<3;i++)poly([[14+i*15,4],[24+i*16,-14],[32+i*15,6]],C.cream,3)})}
 if(w!=null)g.translate(0,-Math.abs(cos(w))*7);
 g.save();g.translate(0,-160);g.rotate(o.lean||0);g.translate(0,160+br);
 if(o.h2)darm(-52,-300,o.h2,c,o.b2||1,D||o.cuff||C.gold,o.i2,D||C.cream);
 poly([[-66,-140],[-112,-290,-62,-346],[0,-374,62,-346],[112,-290,66,-140]],c,lw);
 if(!D){el(12,-232,46,72,0,o.belly||c,0);for(let i=0;i<6;i++){const y=-320+i*30,e=i%2?1:-1;line([[e*(70-Math.abs(i-2)*3),y],[e*56,y+17]],o.fur||OUT,4)}line([[-30,-306],[12,-290,54,-306]],OUT,4)}
 at(4,-338,1,o.nod||0,()=>devH(t,o));
 g.restore();
 poly([[-70,-178],[0,-160,70,-178],[84,-84],[56,-100],[36,-70],[10,-96],[-16,-68],[-40,-98],[-62,-74],[-84,-92]],D||o.kilt||'#c98544',lw);if(!D){for(let i=0;i<7;i++)ci(-56+i*19,-138+(i%3)*18,6,'#5a2b1c',0);line([[-70,-176],[0,-158,70,-176]],OUT,17);line([[-70,-176],[0,-158,70,-176]],o.cuff||C.gold,8)}
 if(o.h1){g.save();g.translate(0,-160);g.rotate(o.lean||0);g.translate(0,160+br);darm(48,-300,o.h1,c,o.b1||1,D||o.cuff||C.gold,o.i1,D||C.cream);g.restore()}})}
/* chain through points */
function chain(p,z=1){const L=[];for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],n=Math.max(1,Math.round(Math.hypot(b[0]-a[0],b[1]-a[1])/6));for(let j=i>1?1:0;j<=n;j++)L.push([lerp(a[0],b[0],j/n),lerp(a[1],b[1],j/n)])}let q=0,d=0;for(let i=1;i<L.length;i++){d+=Math.hypot(L[i][0]-L[i-1][0],L[i][1]-L[i-1][1]);if(d<20*z)continue;d=0;const a=Math.atan2(L[i][1]-L[Math.max(0,i-3)][1],L[i][0]-L[Math.max(0,i-3)][0]);at(L[i][0],L[i][1],z,a,()=>{if(q++%2){line([[-11,0],[11,0]],OUT,15);line([[-11,0],[11,0]],'#b9c1d2',7)}else for(const c of[[OUT,13],['#8893ac',6]]){g.beginPath();g.ellipse(0,0,14,10,0,0,7);g.strokeStyle=c[0];g.lineWidth=c[1];g.stroke()}})}}
/* gazelle, feet at 0,0, facing right, about 230 tall */
function deer(x,y,s,t,o={}){const r=o.run||0;at(x,y,[s*(o.f||1),s],r?-cos(t*r)*.13:0,()=>{const c='#d2914e';const leg=(hx,ph,dk)=>{const a=r?sin(t*r+ph)*.8:0;const kx=hx+sin(a)*52,ky=-96+cos(a)*52,fx=kx+sin(a*.3)*46,fy=ky+cos(a*.3)*46;line([[hx,-96],[kx,ky],[fx,fy]],OUT,20);line([[hx,-96],[kx,ky],[fx,fy]],dk?'#a96c34':c,10)};leg(-56,2.8,1);leg(50,.4,1);
 poly([[-78,-120],[-108,-138],[-84,-96]],C.white,5);poly([[-82,-100],[-80,-150,-20,-142],[30,-140,46,-160],[66,-196,72,-216],[92,-222,100,-204],[124,-192],[118,-178],[92,-180],[88,-140,66,-100],[0,-76,-82,-100]],c,6);el(-6,-96,48,11,0,'#f6e0b4',0);leg(-66,0);leg(58,3.4);
 for(const d of[0,14]){line([[76+d,-216],[58+d,-250,70+d,-282]],OUT,11);line([[76+d,-216],[58+d,-250,70+d,-282]],C.brown,4)}poly([[72,-206],[46,-226],[62,-196]],c,4);ci(96,-200,4.5,OUT,0);ci(122,-188,4,OUT,0)})}
/* blossom tree, base x,y, about 380 tall */
function tree(x,y,s,o={}){at(x,y,s,0,()=>{limb([[0,0],[-6,-90,4,-190]],30,C.brown);limb([[0,-110],[40,-140,64,-190]],14,C.brown);const c=o.col||'#f0a3b8',c2=o.col2||'#f8d0da';for(const q of[[-78,-210,62],[74,-216,60],[-40,-290,66],[44,-296,64],[0,-226,70]])ci(q[0],q[1],q[2],c,6);for(const q of[[-78,-210,56],[74,-216,54],[-40,-290,60],[44,-296,58],[0,-226,66]])ci(q[0],q[1],q[2],c,0);for(let i=0;i<13;i++)star4(-104+rnd(i)*210,-330+rnd(i+9)*160,15,c2)})}
function butterfly(x,y,s,t,col=C.gold){at(x,y,s,sin(t*2)*.3,()=>{const k=.35+.65*Math.abs(sin(t*11));for(const d of[-1,1])g.save(),g.scale(d*k,1),poly([[0,0],[14,-42,42,-30],[44,-4,0,2]],col,5),poly([[0,2],[34,8,26,30],[8,34,0,2]],col,5),g.restore();line([[0,-14],[0,18]],OUT,8)})}
/* spear, hand at 0,0 */
function spear(h=260){line([[0,150],[0,-h]],OUT,17);line([[0,150],[0,-h]],C.brown,8);poly([[-15,-h+4],[0,-h-54],[15,-h+4]],C.grey,5)}
/* round shield, about 150 wide */
function shield(x,y,s,col=C.turq){at(x,y,s,0,()=>{ci(0,0,74,C.gold,7);ci(0,0,58,col,5);star8(0,0,36,C.gold,4);ci(0,0,10,RED,3)})}
/* boulder */
function rock(x,y,s,r=0,col='#6f6a8a'){at(x,y,s,r,()=>{poly([[-50,20],[-56,-22],[-18,-50],[30,-44],[56,-6],[40,38],[-10,48]],col,7);line([[-18,-30],[2,-8],[-8,16]],OUT,4);line([[24,-22],[34,0]],OUT,4)})}

/* ---- added for episode 7 ---- (person option hag:1 = witch face) */
/* sword, hand at 0,0, blade up, about 250 long */
function sword(k=1){at(0,0,k,0,()=>{poly([[-13,-26],[-15,-190],[0,-236],[15,-190],[13,-26]],'#dfe5f0',6);line([[0,-34],[0,-196]],'#8893ac',4);line([[-36,-22],[0,-30,36,-22]],OUT,22);line([[-36,-22],[0,-30,36,-22]],C.gold,11);line([[0,-14],[0,34]],OUT,20);line([[0,-14],[0,34]],C.red2,10);ci(0,42,11,C.gold,5)})}
/* bulrush, base x,y */
function reed(x,y,h,t,c='#4f7d4a',c2='#3a5f3c'){const w=sin(t*1.6+x*.02)*h*.05,q=[[x,y],[x+w*.3,y-h*.5,x+w,y-h]];line(q,OUT,15);line(q,c,7);const l=[[x,y],[x-h*.14,y-h*.4,x-h*.2+w,y-h*.66]];line(l,OUT,17);line(l,c2,9);line([[x+w,y-h],[x+w,y-h+62]],OUT,31);line([[x+w,y-h],[x+w,y-h+62]],'#8a5230',20)}
/* wild ewe, feet at 0,0, facing right, about 235 tall */
function sheep(x,y,s,t,o={}){const r=o.run||0;at(x,y,[s*(o.f||1),s],r?-cos(t*r)*.1:0,()=>{const c='#c98f55',c2='#f6e6c4';const leg=(hx,ph,dk)=>{const a=r?sin(t*r+ph)*.75:0,kx=hx+sin(a)*46,ky=-84+cos(a)*44,fx=kx+sin(a*.3)*40,fy=ky+cos(a*.3)*40;line([[hx,-90],[kx,ky],[fx,fy]],OUT,25);line([[hx,-90],[kx,ky],[fx,fy]],dk?'#9c6a3a':c2,14)};leg(-58,2.8,1);leg(48,.4,1);
 poly([[-96,-112],[-116,-160,-66,-172],[-40,-196,-6,-178],[26,-192,50,-170],[86,-160,78,-110],[60,-70,20,-80],[-10,-64,-40,-78],[-84,-70,-96,-112]],c,7);poly([[-74,-92],[0,-108,62,-92],[40,-72,18,-80],[-10,-64,-40,-78],[-62,-74,-74,-92]],c2,0);leg(-70,0);leg(58,3.4);
 poly([[48,-150],[60,-210,92,-222],[122,-224,150,-184],[146,-168,118,-172],[96,-150,82,-120]],c,6);el(140,-182,13,10,.4,c2,4);poly([[78,-204],[46,-204],[66,-184]],c,4);const h=[[92,-222],[62,-268,30,-236],[16,-208,40,-196]];line(h,OUT,25);line(h,C.cream,13);ci(108,-202,5,OUT,0);ci(146,-184,3.5,OUT,0)})}
/* person sitting on the ground; same options as P(); x,y = ground; front() drawn last in P() coordinates */
function sit(o){const s=o.s||1;at(o.x,o.y,[s*(o.f||1),s],0,()=>{g.save();g.beginPath();g.rect(-600,-900,1200,872);g.clip();P(Object.assign({},o,{x:0,y:150,s:1,f:1,walk:null}));g.restore();
 const L=[[-80,2],[-104,-46,-48,-46],[0,-30,52,-46],[136,-72,184,-30],[196,2,164,4],[40,10,-80,2]];poly(L,o.robe,6);g.save();poly(L,null,0);g.clip();if(o.pat=='tiger')for(let i=0;i<7;i++)poly([[-66+i*36,-60],[-54+i*36,-14],[-42+i*36,-60]],o.pc,0);else for(let i=0;i<7;i++)ci(-60+i*36,-18-(i%2)*14,5,o.pc||C.gold,0);g.restore();poly(L,null,6);poly([[128,4],[120,-24],[168,-26],[206,-14],[204,6]],o.shoe||C.gold2,5);if(o.front)at(0,150,1,0,o.front)})}
/* Rostam (or anyone) asleep on his back: feet at x,y, head to the left; lies about 62*s above the ground */
function lie(x,y,s,t,o){at(x,y,s,0,()=>{poly([[-470,64],[-480,20],[-420,34],[-60,40],[-10,64]],o.mat||C.turq2,6);poly([[-520,66],[-530,-6,-450,0],[-380,2,-380,66]],o.pillow||'#8e1f3c',6)});P(Object.assign({},o,{x,y,s,t,rot:-PI/2,cape:null,sleep:1,h1:[48,-236+sin(t*2)*3],h2:[44,-216]}));at(x,y,s,0,()=>{for(const d of[14,0])poly([[-14+d,34-d],[-16+d,-46],[-6+d,-78],[10+d,-84],[14+d,-60],[12+d,34-d]],o.shoe||C.gold2,5)})}
/* dragon head, neck at 0,0, looks right, about 230 long. o: open 0..1, dead */
function dragH(t,o={}){const c='#3f8a4c',c2='#a9cf74',op=o.open||0;
 for(let i=0;i<6;i++){const a=-.9+i*.34,w=sin(t*5+i)*14;poly([[-6,-60+i*17],[-70,-96+i*30+w,-150-(i%2)*26,-110+i*42+w],[-80,-50+i*26,-8,-34+i*15]],i%2?'#e9792c':C.red,5)}
 for(const d of[0,30]){const h=[[12+d,-70],[-10+d,-140,-76+d,-156]];line(h,OUT,27);line(h,C.gold,15);const h2=[[-16+d,-124],[-20+d,-156,2+d,-176]];line(h2,OUT,21);line(h2,C.gold,10)}
 if(op>.05)poly([[20,8],[190,-6],[176,30+op*50],[30,40]],'#7c2b2b',5);
 at(24,22,1,op*.42,()=>{poly([[-40,0],[40,2,160,-4],[186,4,168,26],[90,50,0,44],[-50,40,-40,0]],c,7);poly([[-20,24],[60,34,160,18],[90,48,0,42]],c2,0);if(op>.05){for(let i=0;i<4;i++)poly([[60+i*28,2],[72+i*28,-22],[82+i*28,0]],C.white,3);const u=[[40,-2],[100,-18,150,-30+sin(t*9)*10]];line(u,OUT,17);line(u,'#e2702c',9)}});
 poly([[-46,34],[-70,-62,6,-86],[60,-100,92,-62],[130,-40,176,-58],[226,-56,222,-12],[200,12,30,18],[0,30,-46,34]],c,7);poly([[96,-22],[160,-30,214,-20],[200,6,60,14]],c2,0);for(let i=0;i<5;i++)poly([[92+i*26,4],[102+i*26,28],[114+i*26,1]],C.white,3);line([[30,18],[120,8,206,4]],OUT,6);
 const n=[[196,-52],[214,-76,190,-84],[172,-80,182,-68]];line(n,OUT,9);ci(200,-34,7,OUT,0);
 if(o.dead)for(const d of[-1,1])line([[42,-46-d*13],[70,-46+d*13]],OUT,8);else{el(56,-46,22,17,-.15,'#ffd257',5);el(60,-46,5,14,0,OUT,0);line([[26,-74],[56,-78,86,-56]],OUT,12)}
 for(const d of[0,1]){const q=[[206,-24],[250,-20+d*50+sin(t*4+d)*16,276,30+d*50],[290,60+d*30,260,86+d*26+sin(t*4+d)*12]];line(q,OUT,12);line(q,C.gold,5)}}
/* dragon: p = body points from tail to neck, w = half width. o: f,hr,hs head flip/rotation/scale, side = which side has spikes, open, dead */
function dragon(p,w,t,o={}){const L=[],m=p.length-1,G=i=>p[cl(i,0,m)];for(let i=0;i<m;i++){const a=G(i-1),b=G(i),c=G(i+1),d=G(i+2),n=Math.max(4,Math.round(Math.hypot(c[0]-b[0],c[1]-b[1])/9));for(let j=0;j<n;j++){const u=j/n,f=k=>.5*(2*b[k]+(c[k]-a[k])*u+(2*a[k]-5*b[k]+4*c[k]-d[k])*u*u+(3*b[k]-a[k]-3*c[k]+d[k])*u*u*u);L.push([f(0),f(1)])}}
 const N=L.length,sd=o.side||1,R=i=>{const u=i/N;return w*(u<.45?.1+.9*sin(u/.45*PI/2):u>.8?1-(u-.8)*1.5:1)},nv=i=>{const a=L[Math.max(0,i-1)],b=L[Math.min(N-1,i+1)],d=Math.hypot(b[0]-a[0],b[1]-a[1])||1;return[-(b[1]-a[1])/d*sd,(b[0]-a[0])/d*sd]},c='#3f8a4c',c2='#a9cf74';
 const deco=i=>{if(i<2)return;const q=nv(i),r=R(i),z=L[i],y=L[i-1],q2=nv(i-1);line([[y[0]+q2[0]*r*.62,y[1]+q2[1]*r*.62],[z[0]+q[0]*r*.62,z[1]+q[1]*r*.62]],c2,r*.56);if(i%5==0&&r>14)line([[z[0]+q[0]*r*.36,z[1]+q[1]*r*.36],[z[0]+q[0]*r*.9,z[1]+q[1]*r*.9]],'#2f6b4c',5);if(i%6==0&&r>20)for(const e of[-.05,-.5])star4(z[0]+q[0]*r*e,z[1]+q[1]*r*e,r*.2,'#2f6b4c')};
 for(let i=0;i<N;i++){const z=L[i],r=R(i),q=nv(i);if(i%7==3&&r>9){const b=L[Math.max(0,i-4)],e=L[Math.min(N-1,i+4)];poly([[b[0]-q[0]*r*.8,b[1]-q[1]*r*.8],[z[0]-q[0]*r*1.62,z[1]-q[1]*r*1.62],[e[0]-q[0]*r*.8,e[1]-q[1]*r*.8]],C.gold,5)}ci(z[0],z[1],r+7,OUT,0);if(i)ci(L[i-1][0],L[i-1][1],R(i-1),c,0);ci(z[0],z[1],r,c,0);const l=Math.ceil((r+9)/8);if(i-l>1)deco(i-l)}
 const l=Math.ceil((R(N-1)+9)/8);for(let i=N-l;i<N;i++)deco(i);const e=L[N-1];if(o.head!==0)at(e[0],e[1],[(o.hs||1)*(o.f||1),o.hs||1],o.hr||0,()=>dragH(t,o));return L}
/* fire breath from x,y along angle a */
function blaze(x,y,a,len,t,s=1){if(len<=0)return;at(x,y,s,a,()=>{for(const z of[['#c23a2b',1,6],['#e9792c',.7,0],['#ffd257',.4,0]])for(let i=0;i<9;i++){const u=((t*2.2+i/9)%1);ci(u*len,sin(i*2.4+t*8)*u*46,(16+u*74)*z[1]*(1-u*.35),z[0],z[2])}})}
/* goblet, hand at 0,0 */
function cup(){poly([[-26,-70],[26,-70],[20,-26,5,-20],[5,8],[22,16],[-22,16],[-5,8],[-5,-20],[-20,-26,-26,-70]],C.gold,5);el(0,-70,26,8,0,C.red2,4);ci(0,-46,6,C.turq,3)}
/* leather water bag, neck up, about 130 tall */
function wskin(){poly([[-10,-60],[-16,-30,-46,0],[-60,50,0,60],[60,50,46,0],[16,-30,10,-60]],'#a8692f',6);rr(-16,-78,32,22,6,C.brown2,5);line([[-28,18],[0,30,28,18]],C.brown2,5)}
/* numbered medal of a labour, radius 92; IC7[i] = its picture */
const IC7=[t=>at(4,40,.52,0,()=>lion(-160,120,1,t)),t=>{ci(0,0,34,C.gold,6);for(let i=0;i<8;i++)at(0,0,1,i*PI/4+t*.3,()=>poly([[-10,-44],[0,-66],[10,-44]],'#e2702c',4))},t=>at(-22,14,.42,0,()=>dragH(t,{open:.5})),t=>{poly([[-52,-10],[52,-10],[46,48,0,54],[-46,48,-52,-10]],'#3f3a52',6);el(0,-10,54,14,0,'#7be0a0',5);for(let i=0;i<3;i++)ci(-20+i*20,-34-((t*40+i*17)%36),7,'#7be0a0',3)},
 t=>{loop(0,4,46,34,.2,9);rope([[40,-14],[60,-44,44,-66]],9)},t=>at(-4,48,.56,0,()=>devH(t,AZ())),t=>at(-4,48,.56,0,()=>devH(t,WD({roar:.5})))];
function medal(i,x,y,k,t){if(k<=0)return;at(x,y,k,0,()=>{ci(0,0,92,C.gold,8);ci(0,0,76,['#8f4a36','#4aa8c8','#5a2f4d','#59408c','#c98a5a','#d9c08a','#7d1f2a'][i],5);g.save();g.beginPath();g.arc(0,0,74,0,7);g.clip();IC7[i](t);g.restore();ci(0,0,76,null,5);ci(68,-68,31,RED,6);txt('۱۲۳۴۵۶۷'[i],68,-64,44,C.cream)})}

/* ---- added for episode 8 ---- */
/* soft light */
function glow(x,y,r,a=.6,c='255,196,90'){if(a<=0||r<=0)return;const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${c},${a})`);q.addColorStop(1,`rgba(${c},0)`);g.fillStyle=q;g.fillRect(x-r,y-r,r*2,r*2)}
/* healing drop: golden light, never red */
function gdrop(x,y,s,a=.7){glow(x,y,70*s,a);drop(x,y,s*1.5,'#ffcf5a')}
/* flying eagle, body centre 0,0, facing right, about 420 wide; o: f, grip = feet stretched down, col */
function eagle(x,y,s,t,o={}){const td=o.tired||0,w=lerp(sin(t*(o.sp||7)+(o.ph||0)),-2.05+sin(t*3+(o.ph||0))*.12,td),c=o.col||'#7a4a2b',c2='#a86c3a';at(x,y,[s*(o.f||1),s],o.rot||0,()=>{
 const wing=(d)=>{const u=-150-w*90*d;poly([[-30,-20],[-90,u*.8,-210,u-20],[-190,u+20],[-230,u+30],[-190,u+62],[-214,u+84],[-160,u+100],[-120,-10,20,24],[50,0,40,-24]],d>0?c:'#5a351f',7);for(let i=0;i<3;i++)line([[-40-i*36,-20+u*.18*(i+1)],[-90-i*34,u*.62+i*8]],OUT,4)};
 g.save();g.translate(44,0);g.scale(-.8,.92);wing(.8);g.restore();
 poly([[-70,0],[-160,-6],[-176,22],[-150,30],[-164,50],[-66,34]],c2,6);poly([[-84,-4],[-30,-50,50,-40],[104,-20,96,14],[40,60,-40,44],[-80,30,-84,-4]],c,7);for(let i=0;i<4;i++)line([[-30+i*24,4],[-20+i*24,16,-8+i*24,6]],'#e0b070',5);
 if(o.grip!==0)for(const d of[0,34])line([[-6+d,40],[0+d,70]],OUT,17),line([[-6+d,40],[0+d,70]],C.gold,8);
 wing(1);poly([[70,-34],[92,-76,136,-66],[166,-52,158,-22],[130,10,84,12],[70,-6,70,-34]],C.cream,6);poly([[152,-54],[196,-46,188,-6],[172,-22,150,-20]],C.gold,5);if(td>.6){line([[126,-42],[136,-36,146,-42]],OUT,6);poly([[156,-24],[180,-12],[158,2]],C.red,4)}else{ci(136,-42,6,OUT,0);line([[120,-58],[148,-52]],OUT,6)}})}

/* ---- added for episode 9 ---- (eagle(): tired 0..1 = wings hang, eyes shut; sp = flap speed) */
/* roast leg of lamb, hangs from 0,0 (bone up), about 120 tall */
function ham(x,y,s,r=0){at(x,y,s,r,()=>{line([[0,0],[0,44]],OUT,22);line([[0,0],[0,44]],C.cream,12);for(const d of[-1,1])ci(d*8,0,10,C.cream,5);poly([[-13,36],[-54,62,-44,102],[-26,134,6,130],[48,122,46,86],[40,54,13,36]],'#b8652f',6);line([[-26,82],[-24,104,-8,114]],'#e39a58',8)})}
/* big eagle head, neck at 0,0, looks right, about 300 wide. o: open 0..1, tired, look [x,y] pupil offset, drool */
function eagleH(t,o={}){const op=o.open||0,td=o.tired,L=o.look||[6,0];poly([[-150,150],[-170,10,-120,-90],[-70,-190,40,-190],[150,-184,170,-90],[172,-20,120,20],[90,60,110,150]],C.cream,8);
 for(let i=0;i<6;i++)poly([[-150+i*44,150],[-140+i*44,84+(i%2)*14],[-104+i*44,150]],i%2?'#7a4a2b':'#a86c3a',6);for(let i=0;i<4;i++)poly([[-128+i*20,-70-i*32],[-176+i*18,-92-i*36],[-116+i*22,-104-i*28]],C.cream,6);
 if(op>.05)poly([[120,-34],[190,-10+op*20],[176,30+op*50],[128,30+op*24]],'#7c2b2b',6);if(o.tongue)poly([[136,6],[180,24,176,74+sin(t*9)*8],[150,84,136,40]],'#e0506a',5);
 poly([[112,10+op*20],[150,20+op*36,186,16+op*56],[160,52+op*56,112,44+op*24]],C.gold2,6);
 poly([[112,-104],[200,-128,262,-60],[292,-14,268,34],[244,2,206,-6],[150,-4,112,12]],C.gold,7);el(168,-70,11,6,-.3,OUT,0);
 if(td){line([[20,-78],[54,-58,92,-78]],OUT,10);line([[22,-116],[60,-128,96,-106]],'#7a4a2b',13)}else{ci(58,-82,37,C.white,7);ci(58+L[0],-82+L[1],o.pin?9:19,OUT,0);if(!o.pin)ci(64+L[0],-90+L[1],6,C.white,0);line(o.fear?[[14,-128],[56,-152,98,-138]]:[[10,-140],[104,-104]],OUT,17)}
 if(o.drool)for(let i=0;i<2;i++){const u=(t*.8+i*.5)%1;drop(196,50+op*60+u*150,2*(1-u*.4))}}
/* eagle sitting with folded wings, feet at 0,0, looks right, about 400 tall; wing 0..1 opens the wings like a strong man */
function eagleP(x,y,s,t,o={}){const c='#7a4a2b',c2='#a86c3a',k=o.wing||0;at(x,y,[s*(o.f||1),s],0,()=>{poly([[-50,-60],[-96,40],[-50,30],[-30,48],[-10,-40]],c2,7);
 const wing=d=>at(d*74,-240,[d,1],d*lerp(0,-2.15+sin(t*8)*.06,k),()=>poly([[-20,-20],[50,-10,48,70],[44,150,-4,216],[-14,180],[-34,190],[-34,150],[-56,150],[-50,50,-20,-20]],c,7));
 if(k>.02){wing(-1);wing(1)}for(const d of[-28,34]){line([[d,-40],[d,-6]],OUT,28);line([[d,-40],[d,-6]],C.gold,16);for(let i=-1;i<2;i++)poly([[d+i*14-7,-10],[d+i*20,16],[d+i*14+8,-10]],C.gold,4)}
 poly([[-70,-250],[-110,-120,-40,-30],[0,-14,48,-30],[112,-120,78,-250]],c2,8);for(let j=0;j<4;j++)for(let i=0;i<3+(j%2);i++)line([[-48+i*34-(j%2)*12,-210+j*42],[-34+i*34-(j%2)*12,-192+j*42,-20+i*34-(j%2)*12,-210+j*42]],'#e0b070',6);
 if(k<=.02){wing(-1);wing(1)}at(0,-300,.56,o.nod||0,()=>eagleH(t,o))})}
/* fluffy eaglet, feet at 0,0, looks right, about 190 tall */
function eaglet(x,y,s,t,o={}){const op=o.open?Math.abs(sin(t*9+x)):0;at(x,y-(o.open?Math.abs(sin(t*6+x))*10*s:0),[s*(o.f||1),s],0,()=>{for(const d of[-16,18])line([[d,-10],[d,4],[d+16,4]],OUT,13),line([[d,-10],[d,4],[d+16,4]],C.gold,6);
 poly([[-60,-20],[-78,-86,-40,-104],[0,-120,48,-100],[78,-70,54,-14],[0,8,-60,-20]],'#b98a5c',6);poly([[-50,-78],[-104,-60+sin(t*9)*16*(o.open?1:.2),-84,-26],[-48,-26,-34,-54]],'#7a4a2b',5);el(16,-48,26,34,0,'#e6c79c',0);
 ci(8,-132,48,'#f1e4cc',6);for(let i=0;i<3;i++)line([[0+i*9,-178],[-8+i*12,-200]],OUT,6);for(const e of[-4,34]){ci(e,-140,11,C.white,4);ci(e+3,-139,5.5,OUT,0)}poly([[40,-134],[72,-136-op*16,82,-108-op*6],[60,-112,42,-114]],C.gold,5);if(op>.1)poly([[42,-114],[66,-104+op*10],[44,-98]],C.gold2,4)})}
/* the flying throne of Kavus: middle at x,y; about 870 wide, 700 tall at s=1. o: r tilt, tired 0..1 (or list of 4), king = person options (null = empty), n = number of eagles tied, ham:0 = no meat, spear:0 */
function flyer(x,y,s,t,o={}){at(x,y,s,o.r||0,()=>{const E=[[-268,-300,1],[268,-300,-1],[-292,60,1],[292,60,-1]],n=o.n==null?4:o.n,H=[[-112,-474],[112,-474],[-208,-128],[208,-128]];
 if(o.spear!==0)for(let i=0;i<4;i++){const d=i%2?1:-1,b=i<2?[d*92,-20]:[d*96,120];line([b,H[i]],OUT,17);line([b,H[i]],C.brown,8);at(H[i][0],H[i][1],1,Math.atan2(H[i][1]-b[1],H[i][0]-b[0])+PI/2,()=>poly([[-13,6],[0,-42],[13,6]],C.grey,5));if(o.ham!==0&&(o.hams==null||i<o.hams))ham(H[i][0]-d*0,H[i][1]+10,i<2?.66:.6,sin(t*4+i)*.14)}
 for(let i=0;i<n;i++){const e=E[i];rope([[e[2]*-105,e[1]<0?-40:110],[e[0]*.7,e[1]*.6+40],[e[0]+e[2]*10,e[1]+48]],8)}
 at(0,190,.86,0,()=>{throne(0,0,1);if(o.king!==null)P(KK(Object.assign({x:0,y:-16,s:1.06,t,h1:[60,-240],h2:[-56,-214]},o.king)))});
 for(let i=0;i<n;i++){const td=Array.isArray(o.tired)?o.tired[i]:o.tired||0;eagle(E[i][0],E[i][1]+td*26,.62,t,{f:E[i][2],ph:i*1.3,tired:td,sp:o.sp||9})}})}
/* round bush, base y, about 300 wide */
function bush(x,y,s,c='#3f8a4c',c2='#6fb35c'){at(x,y,s,0,()=>{poly([[-150,10],[-190,-60,-120,-86],[-110,-160,-40,-140],[0,-190,50,-144],[120,-160,124,-86],[190,-56,150,10]],c,7);for(let i=0;i<9;i++)line([[-120+i*29,-40-(i%3)*26],[-108+i*29,-54-(i%3)*26,-96+i*29,-40-(i%3)*26]],c2,6)})}
/* bunch of flowers, hand at 0,0 */
function bouquet(k=1){at(0,0,k,0,()=>{for(let i=-2;i<3;i++)line([[0,20],[i*16,-60]],OUT,13),line([[0,20],[i*16,-60]],C.green,6);for(let i=0;i<4;i++)el(-42+i*28,-46,18,9,i%2?.6:-.6,'#5fae7c',4);const Q=[[-46,-84,0],[46,-84,1],[0,-122,2],[-24,-62,1],[26,-62,0],[0,-90,0]];for(const q of Q)if(q[2]==0)rose(q[0],q[1],.62);else{for(let i=0;i<6;i++)at(q[0],q[1],1,i*PI/3,()=>el(0,-17,10,14,0,q[2]==1?'#f8ebc8':'#8fb6ee',4));ci(q[0],q[1],9,C.gold,4)}poly([[-26,6],[26,6],[16,44],[-16,44]],C.gold,5)})}
/* astrolabe, centre x,y, radius about 90 */
function astrolabe(x,y,s,t){at(x,y,s,0,()=>{ci(0,-104,14,null,8,C.gold2);ci(0,0,90,C.gold,8);ci(0,0,70,C.lapis2,5);for(let i=0;i<12;i++)at(0,0,1,i*PI/6,()=>line([[0,-74],[0,-86]],OUT,4));at(0,0,1,t*.7,()=>{ci(0,-22,38,null,7,C.gold);star8(0,-22,16,C.turq,3)});at(0,0,1,-t*1.1,()=>{line([[0,-76],[0,76]],OUT,14);line([[0,-76],[0,76]],C.cream,6)});ci(0,0,10,C.red,4)})}
/* ladder from x,y straight up, h tall */
function ladder(x,y,h,w=80){for(const d of[-1,1])line([[x+d*w/2,y],[x+d*w/2,y-h]],OUT,19),line([[x+d*w/2,y],[x+d*w/2,y-h]],C.brown,9);for(let q=30;q<h;q+=46)line([[x-w/2,y-q],[x+w/2,y-q]],OUT,17),line([[x-w/2,y-q],[x+w/2,y-q]],C.sand,8)}
/* candle in a holder, hand at 0,0 */
function candle(t){glow(0,-96,190,.55);rr(-11,-74,22,70,4,C.cream,5);poly([[0,-122-sin(t*9)*5],[18,-92,0,-78],[-18,-92,0,-122-sin(t*9)*5]],'#ffcf5a',5);poly([[-34,-8],[34,-8],[22,14],[-22,14]],C.gold,5)}

/* ---- added for episode 10 ---- */
/* Rostam's bead (the token for his child): red carnelian in a gold star, on a dark red strap; person option band:1 wears it on the front arm (needs h1); hs = head size for children; hat 'fur' = Turanian */
function bead(x,y,s,t=0){at(x,y,s,0,()=>{star8(0,0,44,C.gold,6);ci(0,0,27,'#d8452f',5);line([[-20,8],[0,18,20,8]],'#f8c9a0',5);ci(-9,-9,6,C.cream,0)})}
/* roast on a tree trunk over a fire */
function spit(x,y,s,t){at(x,y,s,0,()=>{for(const d of[-1,1]){line([[d*190,0],[d*190,-190]],OUT,24);line([[d*190,0],[d*190,-190]],C.brown,13);line([[d*190-26,-226],[d*190,-186],[d*190+26,-226]],OUT,20);line([[d*190-26,-226],[d*190,-186],[d*190+26,-226]],C.brown,10)}line([[-250,-200],[250,-200]],OUT,30);line([[-250,-200],[250,-200]],C.brown2,18);at(0,-200,[1,1+.08*sin(t*3)],0,()=>{poly([[-130,-10],[-120,-70,-20,-66],[80,-76,130,-20],[140,40,60,62],[-60,70,-110,44],[-140,20,-130,-10]],'#b0602c',7);for(let i=0;i<4;i++)line([[-80+i*48,-44],[-66+i*48,0,-80+i*48,40]],'#7a3a1c',7);line([[-90,-34],[-20,-56,40,-50]],'#e09a5a',8)})})}
/* one hoof print */
function hoofp(x,y,s,r=0,col='#6b4a1f'){at(x,y,s,r,()=>line([[-22,22],[-34,-24,0,-34],[34,-24,22,22]],col,15))}
/* tied drum */
function dohol(){rr(-62,-52,124,104,30,'#b0522c',7);for(const d of[-1,1])el(d*62,0,20,52,0,C.cream,6);for(let i=0;i<4;i++)line([[-44+i*24,-50],[-32+i*24,50]],C.gold,5)}

/* ---- added for episode 11 ---- person options: mouth 'o' | 'smile' | 'laugh' (no beard), veil:1 = chain mail over the lower face (with hat 'khud', hair null, brow set) */
/* the White Fortress, ground line at y, about 980 wide and 800 tall at s=1. o: k gate open 0..1, top() people on the wall (feet at y -330, upper body shows), in() inside the gate arch (feet at 0,0), c wall, c2 shade, roof, lit = colour inside the gate, t */
function fort(x,y,s,o={}){const c=o.c||'#f3ecda',c2=o.c2||'#d5ccb8',rf=o.roof||C.lapis,t=o.t||0,k=o.k||0;at(x,y,s,0,()=>{
 const cren=(x0,x1,yy,n)=>{const w=(x1-x0)/(2*n-1);for(let i=0;i<n;i++)rr(x0+i*2*w,yy-34,w,40,3,c,6)};
 const bricks=(x0,y0,w,h,sd)=>{for(let j=0;j<h/48;j++)for(let i=0;i<w/70;i++)if(rnd(i*5+j*11+sd)>.62)rr(x0+10+i*70+(j%2)*18,y0+12+j*48,46,26,4,c2,0)};
 const tw=(cx,w,h,sd)=>{rr(cx-w/2,-h,w,h+40,0,c,8);g.save();g.beginPath();g.rect(cx-w/2+4,-h,w-8,h);g.clip();bricks(cx-w/2,-h+20,w,h,sd);g.fillStyle='rgba(60,40,90,.16)';g.fillRect(cx+w*.2,-h,w,h+40);g.restore();rr(cx-w/2-14,-h-20,w+28,34,4,c2,7);cren(cx-w/2-14,cx+w/2+14,-h-16,4);archPath(cx,-h+170,40,92);fs(OUT,0)};
 const flag=(cx,h)=>{line([[cx,-h],[cx,-h-120]],OUT,12);const v=u=>sin(u*4-t*6)*9*u;poly([[cx,-h-118],[cx+50,-h-118+v(.5),cx+100,-h-112+v(1)],[cx+80,-h-90+v(1)],[cx+100,-h-66+v(1)],[cx+50,-h-62+v(.5),cx,-h-62]],rf,5)};
 if(o.top)o.top();
 rr(-380,-330,760,370,0,c,8);bricks(-380,-320,760,330,3);cren(-372,372,-326,11);
 flag(-400,520);flag(400,520);tw(-400,150,500,1);tw(400,150,500,2);
 rr(-165,-420,330,460,0,c,8);bricks(-165,-410,330,130,7);rr(-182,-440,364,34,4,c2,7);cren(-182,182,-436,6);
 archPath(0,20,216,330);fs(o.lit||'#2b2040',8);g.save();archPath(0,20,216,330);g.clip();if(o.in)o.in();
 for(const d of[-1,1]){const w=108*(1-.88*k);g.save();g.translate(d*108,0);rr(d<0?0:-w,-330,w,360,0,C.brown,7);for(let i=0;i<3;i++)rr(d<0?0:-w,-250+i*90,w,20,0,C.gold2,4);ci(d<0?w-16*(1-k):-w+16*(1-k),-120,9,C.gold,4);g.restore()}g.restore();
 archPath(0,20,216,330);fs(null,10);archPath(0,26,250,366);fs(null,5,C.gold2);star8(0,-376,22,C.gold,4)})}
/* iron key, about 200 wide, ring at 0,0 */
function key(x,y,s,r=0){at(x,y,s,r,()=>{const d=(c,w)=>{ci(0,0,34,null,w,c);line([[34,0],[170,0]],c,w);line([[138,0],[138,40]],c,w);line([[166,0],[166,50]],c,w)};d(OUT,28);d(C.gold,14)})}
