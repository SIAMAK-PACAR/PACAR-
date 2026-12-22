const SC=[
/*0 hook*/(t,d)=>{cached('hk',()=>{g.fillStyle='#8f1f2d';g.fillRect(0,0,W,H)});rays(540,760,'#b03038',t);ci(540,640,330,C.gold,9);ci(540,640,296,'#d8852c',5);
 g.fillStyle='#43204f';g.fillRect(0,1190,W,400);line([[0,1190],[W,1190]],OUT,7);
 const gr=eo(pr(t,1.7,3.1));P(ZK({x:540,y:1235,s:1.72,t,snakes:gr,sf:1,h1:[96,-250+sin(t*2)*6],h2:[-100,-240],fear:gr<.2,angry:gr>.2}));
 door(eio(pr(t,.15,1.5)));plate('ضحاک',540,1262,pr(t,1.5,2))},
/*1 palace, disguised Iblis*/(t,d)=>{hall('gold',C.turq2,'#2f8a8c',C.lapis2);at(810,1230,1.02,0,()=>throne(0,0,1));P(ZK({x:800,y:1175,s:1.12,f:-1,t,h1:[80,-250],h2:[-54,-210]}));
 const k=eio(pr(t,1.6,5.4)),x=lerp(-160,360,k),w=k>0&&k<1?t*7:null;
 // horned shadow
 const sh=pr(t,3.4,5);if(sh>0){g.save();g.globalAlpha=.62*sh;at(x-95,1165,1.7,0,()=>{g.fillStyle='#160f2a';g.beginPath();g.moveTo(-80,0);g.bezierCurveTo(-90,-200,-70,-300,-50,-330);g.lineTo(-24,-350);g.bezierCurveTo(-56,-400,-40,-430,-36,-440);g.quadraticCurveTo(-80,-480,-62,-540);g.quadraticCurveTo(-46,-480,-12,-456);g.lineTo(14,-456);g.quadraticCurveTo(50,-480,64,-540);g.quadraticCurveTo(84,-480,38,-440);g.bezierCurveTo(48,-400,50,-370,28,-350);g.lineTo(52,-330);g.bezierCurveTo(80,-260,84,-150,90,0);g.fill()});ci(x-116,470,11,C.gold,0);ci(x-70,470,11,C.gold,0);g.restore()}
 P(EB({x,y:1262,s:1.25,t,walk:w,h1:[88,-262],h2:[70,-250],b2:1,i1:()=>at(18,-14,.55,0,()=>{poly([[-110,-10],[-100,-110,0,-116],[100,-110,110,-10]],C.grey,8);ci(0,-122,12,C.gold,6);poly([[-130,-8],[130,-8],[100,26,0,28],[-100,26,-130,-8]],C.gold,8)})}));
 plate('ضحاک',800,1262,pr(t,.4,.9));plate('ابلیس',330,1262,pr(t,5.2,5.7),RED)},
/*2 dishes then the request*/(t,d)=>{if(t<3.4){cached('tb',()=>{g.fillStyle='#d9803a';g.fillRect(0,0,W,H);for(let j=0;j<11;j++)for(let i=0;i<10;i++)star8(i*120+(j%2)*60,170+j*84,30,j%2?'#e39548':'#cf7330',0)});rays(540,700,'rgba(255,225,140,.33)',t);
  poly([[0,960],[W,960],[W,1400],[0,1400]],RED,8);for(let i=0;i<10;i++)star8(60+i*110,1050,30,C.gold,4);for(let i=0;i<19;i++)line([[i*60,1118],[i*60+30,1160,i*60+60,1118]],C.cream,8);
  for(let k=0;k<3;k++){const a=k*1.05,q=pr(t,a,a+.35),out=k<2?pr(t,a+.95,a+1.15):0;if(q>0&&out<1){at(540-out*900,900,2.5*back(q),0,()=>{dish(k);const l=eo(pr(t,a+.25,a+.6));at(0,-l*170,1,-l*.35,()=>{if(l<1){poly([[-116,-8],[-110,-130,0,-134],[110,-130,116,-8]],C.grey,7);line([[-70,-40],[-60,-100,-10,-108]],C.white,7);ci(0,-142,13,C.gold,6)}})});
   if(out==0)for(let i=0;i<3;i++){const y=600-((t*120+i*70)%190);g.save();g.globalAlpha=.7*(1-((t*120+i*70)%190)/190);line([[440+i*100,y],[465+i*100,y-35,440+i*100,y-70],[415+i*100,y-105,440+i*100,y-140]],C.cream,13);g.restore()}}}
  }else{hall('gold',C.turq2,'#2f8a8c',C.lapis2);const q=t-3.4;P(ZK({x:660,y:1262,s:1.42,f:1,t,h1:[70,-230],h2:[-60,-200]}));const b=eio(pr(q,.2,.9));P(EB({x:lerp(100,330,eio(pr(q,0,.8))),y:1262,s:1.36,t,walk:q<.8?t*8:null,lean:b*.24,h1:[34,-262],h2:[-66,-220],nod:b*.12}));
   const p=pr(q,1.1,1.5);if(p>0)for(const s of[592,728])at(s,798,back(p)*(1+.18*sin(t*7)),t,()=>star8(0,0,34,C.gold,6))}},
/*3 kiss, vanish, snakes*/(t,d)=>{const e=eo(pr(t,2.6,3.6));hall('gold',C.turq2,'#2f8a8c',C.lapis2);if(e>0){g.save();g.globalAlpha=e*.88;g.fillStyle='#6d1424';g.fillRect(0,0,W,H);g.globalAlpha=e*.6;rays(600,760,'#a32a35',t);g.restore()}
 const van=pr(t,1,1.7);if(t<1.1)P(EB({x:430,y:1262,s:1.42,t,lean:.12+.12*eio(pr(t,0,.5)),h1:[84,-300],h2:[60,-280],nod:.15,sleep:t>.4}));
 P(ZK({x:600,y:1262,s:1.6,t,snakes:e,sf:1,h1:e>.1?[92,-400+sin(t*9)*8]:[70,-230],h2:e>.1?[-100,-390+sin(t*8)*8]:[-60,-200],fear:t>1.2,lean:e?sin(t*20)*.03*(1-pr(t,3.4,4.4)):0}));
 smoke(430,820,van,'#5c4a7d',13,260);if(van>0&&van<1)for(let i=0;i<9;i++)star4(430+cos(i*.7)*300*van,800+sin(i*.7)*300*van,34*(1-van),C.gold)},
/*4 cut, regrow, physician*/(t,d)=>{hall('red','#7d2a35','#94384a','#2a1537');const cut=t>1.25&&t<2.2,re=t<1.25?1:t<2.2?.34:lerp(.34,1,back(pr(t,2.2,3)));const zx=lerp(540,745,eio(pr(t,3.3,4)));
 P(ZK({x:zx,y:1262,s:1.45,f:-1,t,snakes:re,cut,sf:1,fear:1,h1:t<3.4?[90,-330]:[72,-240],h2:t<3.4?[-90,-330]:[-60,-210]}));
 const sw=pr(t,.85,1.3);if(sw>0&&t<1.9){const a=lerp(-.7,.55,eo(sw));at(540,1500-20,1,a,()=>{for(let i=1;i<5;i++){g.save();g.globalAlpha=(1-pr(t,1.2,1.6))*.18;at(0,0,1,-i*.09,()=>poly([[-14,-820],[0,-1010],[16,-820]],C.white,0));g.restore()}poly([[-26,-700],[-24,-920,30,-1060],[34,-900,26,-700]],'#dfe5f2',7);rr(-70,-712,140,28,10,C.gold,7);rr(-14,-684,28,110,8,C.brown,7)});
  if(t>1.2)for(const s of[-1,1])smoke(540+s*150,600,pr(t,1.2,1.85),'#2f6b4c',7,110)}
 if(t>3.4){const x=lerp(-160,300,eio(pr(t,3.4,4.7)));P(EB({x,y:1262,s:1.32,t,walk:t<4.7?t*7:null,robe:'#2c4a6e',robe2:'#35587f',pc:'#4b719b',hat:'turban',bl:70,beard:'#cfcadb',hair:'#cfcadb',brow:'#5b5570',h1:[92,-300+(t>6?sin(t*5)*10:0)],h2:[-30,-190],i1:()=>line([[0,90],[0,-10]],OUT,2)}));plate('ابلیس پزشک',300,1262,pr(t,4.7,5.2),RED)}
 const b=back(pr(t,6.6,7.1));if(t>6.6)at(420,440,b,0,()=>{poly([[-30,120],[-60,210],[50,130]],C.cream,8);el(0,0,240,150,0,C.cream,8);line([[-24,122],[36,122]],C.cream,16);brain(0,-6,1.45)})},
/*5 the cooks save one*/(t,d)=>{const m=eio(pr(t,2.6,3.2));g.save();g.translate(m*-1080,0);
  sky('n1',C.night,'#4a3a7c',1);ci(800,330,86,C.cream,7);ci(836,310,72,'#1b2355',0);rr(-20,560,700,700,0,'#3a2450',8);for(let i=0;i<7;i++)rr(-20+i*104,510,62,60,0,'#3a2450',8);archPath(330,1215,360,520);fs('#0e0918',9);for(const s of[-1,1]){const y=880;ci(330+s*60,y,14,C.gold,0);el(330+s*60,y,4,12,0,OUT,0)}line([[262,985],[285,962],[308,985],[330,962],[352,985],[375,962],[398,985]],C.gold,9);g.fillStyle='#5b3a58';g.fillRect(-60,1212,1200,300);line([[-60,1212],[1200,1212]],OUT,7);
  for(let i=0;i<2;i++)P({x:lerp(1010,690,eo(pr(t,0,2.4)))+i*190,y:1268,s:1.12,f:-1,t:t+i,walk:t*4+i*2,robe:i?C.green:C.gold2,robe2:i?'#4c9c5a':'#d9973a',hair:'#2a1c17',hat:'cap',hc:i?C.cream:C.red,fear:1,nod:.18,h1:[30,-205],h2:[14,-200]});
  const q=pr(t,.7,1.1);if(q>0)at(740,640,back(q),0,()=>{rr(-190,-56,380,112,20,C.cream,8);txt('هر شب ۲ نفر',0,5,62,RED)});
  g.restore();g.save();g.translate((1-m)*1080,0);
  sky('n2','#1d2b6b','#d9834f',1);hill(840,330,'#4a5a98',3);hill(1000,230,'#3f7d80',9,40);hill(1130,120,C.green,15);g.fillStyle='#5b7d3a';g.fillRect(-20,1190,1130,300);line([[-20,1190],[1130,1190]],OUT,7);
  line([[620,1200],[760,1110,700,1010],[640,930,790,850]],C.sand,20);
  const k=pr(t,3.6,6.9),rx=lerp(430,770,k),ry=lerp(1262,1090,eio(k));P({x:rx,y:ry,s:lerp(1.1,.66,k),t,walk:t*10,lean:.14,robe:C.gold2,robe2:'#d9973a',hair:'#2a1c17',hat:'cap',hc:C.red,h1:[60+sin(t*10)*30,-240],h2:[-50-sin(t*10)*30,-240]});
  for(let i=0;i<2;i++)P({x:185+i*165,y:1268,s:1.2,t:t+i,robe:i?C.cream:'#d8dfe8',robe2:i?C.cream:'#d8dfe8',pat:'stripe',pc:i?C.turq:C.lapis,hair:'#4a2e20',beard:'#4a2e20',hat:'cook',hc:i?C.turq:C.lapis,belt:i?C.turq2:C.lapis,trim:C.turq,h1:i?[92,-300+sin(t*6)*18]:[62,-260],h2:[-40,-200],i1:i?null:()=>{const f=sin(t*9)*3;ci(0,66,64+f,'rgba(255,214,110,.35)',0);line([[0,0],[0,30]],OUT,6);rr(-22,30,44,62,10,C.gold,6);ci(0,62,11,C.white,0)}});plate('دو آشپز دلیر',265,1262,pr(t,3.4,3.9));g.restore()},
/*6 dream*/(t,d)=>{sky('dr','#1a1440','#3d2a6d',1);const on=eo(pr(t,1.2,2));
 if(on>0){g.save();const cx=560,cy=600,blob=()=>{g.beginPath();for(let i=0;i<=60;i++){const a=i/60*2*PI,r=1+.045*sin(a*9+t);g[i?'lineTo':'moveTo'](cx+cos(a)*430*r*on,cy+sin(a)*430*r*on)}g.closePath()};blob();fs('#f0a94a',10);g.save();g.clip();rays(cx,cy,'#f7c765',t);
  const st=pr(t,2,3.2),hit=Math.max(0,sin(t*2.4))*.2;P(FR({x:lerp(200,480,eo(st)),y:1005,s:1.28,t,walk:st<1?t*7:null,h1:[92,-330],h2:[-60,-210],i1:()=>at(0,0,1,.3+hit,mace)}));
  const z=pr(t,3.9,4.7);if(z>0){P(ZK({x:lerp(980,800,eo(z)),y:1010,s:.95,f:-1,t,snakes:.8,sf:1,fear:1,lean:-.12,h1:[70,-250],h2:[66,-235]}));for(let i=0;i<7;i++)el(lerp(600,752,i/6),770+sin(i/6*PI)*46,17,10,i%2?.7:-.3,null,7)}
  g.restore();blob();fs(null,10);g.restore();for(let i=0;i<3;i++)ci(330-i*30,1010+i*42,(26-i*7)*on,'#f0a94a',7)}
 // bed
at(300,1160,1,0,()=>{poly([[-190,10],[-200,-50,-100,-56],[10,-60,20,10]],C.cream,7);g.save();g.translate(330,-20);g.rotate(-PI/2);g.translate(0,0);g.restore()});
 at(230+sin(t*14)*3*pr(t,4,5),1128,1.02,-PI/2+.12,()=>{g.translate(0,395);const o=ZK({});P({x:0,y:0,s:1,t,sleep:1,hair:o.hair,beard:o.beard,robe:'rgba(0,0,0,0)',only:1,skin:C.skin})});
 rr(60,1165,960,110,18,C.brown,8);
 at(640,1160,1,0,()=>{poly([[-330,10],[-330,-90,-200,-100-sin(t*2)*6],[40,-150,330,-60],[340,10]],RED,8);for(let i=0;i<6;i++)star8(-230+i*95,-36,24,C.gold,4)});
 plate('فریدون',560,1090,pr(t,7.2,7.7))},
/*7 testimony*/(t,d)=>{hall('gold',C.turq2,'#2f8a8c',C.lapis2);throne(800,1250,1.06);P(ZK({x:800,y:1190,s:1.18,f:-1,t,snakes:1,sf:1,angry:1,h1:[96,-290],h2:[-54,-210]}));
 for(let i=0;i<3;i++)P({x:120+i*140,y:1262-(i%2)*14,s:1.08,t:t+i*1.3,robe:[C.lapis,C.green,C.gold2][i],robe2:[C.lapis,C.green,C.gold2][i],pat:['dot','star','stripe'][i],pc:C.cream,hair:'#d8d2de',beard:'#d8d2de',bl:40,hat:'turban',hc:[C.white,C.cream,'#e9c9b0'][i],fear:1,nod:.08+.1*Math.max(0,sin(t*4+i)),h1:[46+sin(t*13+i)*2,-240],h2:[30,-235]});
 at(560,560,1.05,sin(t*1.5)*.015,()=>{scroll(300,430,eio(pr(t,.9,2)),11);const q=back(pr(t,3.1,3.5));if(t>3.1)at(70,350,q,-.12,()=>{ci(0,0,52,RED,6);ci(0,0,40,null,4,C.cream);txt('دادگر',0,3,34,C.cream)})})},
/*8 Kaveh*/(t,d)=>{const sh=t<.8?sin(t*70)*10*(1-t/.8):0;g.translate(sh,0);cached('k8',()=>{g.fillStyle='#3d2348';g.fillRect(0,0,W,H);for(let j=0;j<14;j++)for(let i=0;i<10;i++)rr(i*130-(j%2)*65,140+j*80,124,74,6,(i+j)%3?'#44284f':'#4b2d57',0)});
 archPath(540,1215,700,1010);fs('#ffcf6b',12);g.save();archPath(540,1215,700,1010);g.clip();rays(540,800,'#ffe19a',t);g.restore();archPath(540,1215,700,1010);fs(null,12);g.fillStyle='#a5543c';g.fillRect(0,1212,W,300);line([[0,1212],[W,1212]],OUT,7);
 const k=eo(pr(t,.2,1.5)),up=eo(pr(t,1.3,1.8));P(KV({x:lerp(540,430,k),y:1265,s:lerp(.7,1.62,k),t,walk:t<1.5?t*8:null,h1:[lerp(60,66,up),lerp(-220,-472,up)+sin(t*12)*5*up],h2:[-70,-215],i2:()=>at(0,0,1,.25,()=>{line([[0,-70],[0,60]],OUT,20);line([[0,-70],[0,60]],C.brown,10);rr(-44,-112,88,46,6,C.grey,7)})}));
 if(t>4.3){const z=back(pr(t,4.3,4.7));ci(871,815,150*z,'#fff3c4',7);for(let i=0;i<12;i++)at(871,815,z,i*PI/6+t*.4,()=>line([[0,-166],[0,-190]],C.red,9))}
 for(let i=0;i<6;i++){const q=pr(t,2.1+i*.1,2.4+i*.1);if(q>0){const last=i==5,dead=!last&&t>3.05+i*.13;boy(655+(i%3)*108,(i<3?600:950),.58*back(q)*(last&&t>4.3?1+.1*sin(t*5):1),!dead,t,i)}}
 plate('کاوه‌ی آهنگر',400,1262,pr(t,1.3,1.8))},
/*9 banner*/(t,d)=>{if(t<2.1){hall('gold',C.turq2,'#2f8a8c',C.lapis2);const k=eo(pr(t,.45,1));P(KV({x:540,y:1290,s:1.8,t,h1:[lerp(66,100,k),-300-k*30],h2:[lerp(50,-100,k),-300-k*20],lean:-.04}));
  for(const s of[-1,1])at(560+s*(70+k*200),610-k*20,1.15,s*k*.35,()=>{g.beginPath();const p=[[0,0]];g.moveTo(s*70,0);g.lineTo(s*70,300);for(let i=0;i<=8;i++)g.lineTo(-s*(68+(i%2?14:-6)),300-i*37.5);g.closePath();fs(C.cream,7);for(let i=0;i<6;i++)line([[-40,40+i*42],[0,48+i*42,40,40+i*42]],'#6b5a58',6);rr(-82,-14,164,24,12,C.red,6);rr(-82,292,164,24,12,C.red,6)});
  for(let i=0;i<12;i++){const q=pr(t,.6+rnd(i)*.2,2.1);if(q>0)at(540+(rnd(i)-.5)*760*eo(q),800+q*q*420-rnd(i+4)*150,1,q*9*(rnd(i+2)-.5),()=>poly([[-16,-10],[14,-16],[18,12],[-10,14]],C.cream,5))}
 }else{const q=t-2.1;sky('dawn','#e2702c','#ffd98a',0);ci(540,700,250+sin(t)*4,'#ffedb0',0);rays(540,700,'rgba(255,240,180,.4)',t);cloud(180-t*6,330,.8);cloud(900-t*9,480,.65);hill(900,160,'#b0593b',5);hill(1010,110,'#8a4a3f',11);g.fillStyle='#c98a4a';g.fillRect(0,1120,W,400);line([[0,1120],[W,1120]],OUT,7);
  const cols=[C.lapis,C.green,C.purple,C.turq,RED,C.gold2,'#4b6d8f'];const sc=t*60;for(let r=0;r<2;r++)for(let i=0;i<6;i++){const q2=pr(t,3.4+r*.3+i*.18,4.6+r*.3+i*.18);if(q2<=0)continue;const x=lerp(-200,40+i*82+r*38+(i>3?330:0),eo(q2)),n=r*6+i;P({x,y:1170+r*46,s:.86+r*.1,t:t+n,walk:t*5+n,robe:cols[n%7],robe2:cols[n%7],hair:['#2a1c17','#4a2e20','#777'][n%3],beard:n%3?['#2a1c17','#4a2e20','#888'][n%3]:null,hat:['cap','turban','band'][n%3],hc:[C.cream,C.white,C.red][n%3],angry:1,h1:n%2?[44,-425+sin(t*8+n)*12]:[70,-240],h2:[-50,-220],i1:n%2?null:()=>{line([[0,150],[0,-240]],OUT,14);line([[0,150],[0,-240]],C.brown,7);poly([[-12,-236],[0,-280],[12,-236]],C.grey,5)}})}
  const r=back(pr(q,.1,1));P(KV({x:560,y:1290,s:1.55,t,walk:t*5,h1:[74,lerp(-250,-330,r)],h2:[-60,-215],i1:()=>at(0,0,lerp(.6,1.02,r),0,()=>banner(t,eo(pr(q,.4,1.2))))}));plate('درفش کاویانی',540,1262,pr(t,6.1,6.6))}},
/*10 battle, Damavand*/(t,d)=>{if(t<3.1){cached('bt',()=>{g.fillStyle='#c8452f';g.fillRect(0,0,W,H)});rays(540,760,'#e0653a',t*2);g.fillStyle='#5a2333';g.fillRect(0,1190,W,400);line([[0,1190],[W,1190]],OUT,7);
  const hit=t>.8?1:0,sh=hit*Math.max(0,1-(t-.8)*2.4);g.translate(sin(t*80)*16*sh,cos(t*70)*12*sh);const a=t<.55?lerp(0,-.7,eio(t/.55)):lerp(-.7,1.25,eo(pr(t,.62,.82)));const f=eo(pr(t,.82,1.6));
  P(ZK({x:760+f*60,y:1262,s:1.42,f:-1,t,rot:f*.5,hat:hit?null:'crown',snakes:1-f*.45,sf:1,fear:1,h1:[90,-330],h2:[-90,-320]}));if(hit)at(760+f*150,560-sin(f*PI)*190+f*330,1.42,f*5,()=>{g.translate(0,470);hat('crown',t)});
  P(FR({x:330,y:1262,s:1.6,t,lean:a*.12,h1:[t<.62?30:92,t<.62?-440:-330],h2:[-70,-230],i1:()=>at(0,0,1.15,a,mace)}));
  const b=pr(t,.8,1.25);if(b>0&&b<1)at(650,640,lerp(.6,1.9,eo(b)),.2,()=>{g.globalAlpha=1-b*b;star8(0,0,150,C.gold,9);star8(0,0,90,C.white,0)});plate('فریدون',330,1262,pr(t,1.3,1.8))
 }else{const q=t-3.1;const z=1+q*.02;sky('dm','#2b3f8f','#f0a267',1);at(540,1200,z,0,()=>{g.translate(-540,-1200);cloud(170+q*9,470,.8);cloud(930-q*7,560,.7);damavand(540,1215,1.12,1);
   P(ZK({x:540,y:1216,s:.66,t,hat:null,snakes:.75,sf:1,fear:1,h1:[108,-330],h2:[-108,-330],nod:.12}));const c=eo(pr(q,.6,1.2));for(const s of[-1,1])for(let i=0;i<6;i++)el(540+s*lerp(170,78,i/5*c),990+i*2*c+sin(i+t*3)*2,15,9,s*(i%2?.5:-.2),null,7),el(540+s*lerp(170,78,i/5*c),990+i*2*c+sin(i+t*3)*2,15,9,s*(i%2?.5:-.2),null,0),(g.strokeStyle=C.gold,g.lineWidth=6,g.stroke());for(const s of[-1,1])ci(540+s*168,985,16,C.grey,6);});
  hill(1240,60,'#2f5d55',21);plate('دماوند',540,1262,pr(q,.8,1.3))}},
/*11 ending*/(t,d)=>{sky('en','#0f1540','#5a4a92',1);const k=eio(pr(t,0,3.2));ci(820,340,80,C.cream,7);at(540,1230,lerp(1.25,.8,k),0,()=>{damavand(0,0,1.12,1);const b=(t%2.6)<.15;if(!b)for(const s of[-1,1]){const y=-160+sin(t*1.3)*4;poly([[s*18,y],[s*44,y-24,s*70,y-8],[s*46,y+14,s*18,y]],C.gold,0);el(s*44,y-4,5,11,0,OUT,0)}});
 for(let i=0;i<6;i++){const u=((t*.18+i/6)%1);g.save();g.globalAlpha=.5*(1-u);ci(540+sin(u*5+i)*40+u*110,1222-745*lerp(1.25,.8,k)-u*170,20+u*60,'#cfc8e6',0);g.restore()}hill(1250,70,'#1d3b4d',21);
 const e=pr(t,2.7,5);if(e>0)simurgh(lerp(-460,560,eo(e)),lerp(420,520,e)+sin(t*2)*16,1.3,t);
 const b=pr(t,2.9,3.4);if(b>0)at(540,1010,back(b),0,()=>{rr(-370,-120,740,240,30,C.cream,10);rr(-352,-102,704,204,20,null,5,C.gold2);txt('قسمت بعد',0,-46,56,RED);txt('زال و سیمرغ',0,38,104,C.lapis2)})}
];
