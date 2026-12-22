/* timing + shared cast (robes/hats stay the same in every episode) */
const TM=window.TIMING,L=TM.lines,S0=L.map((l,i)=>i?l.start-.28:0),TOT=TM.total;
const RED='#9e2430';
const ZK=o=>Object.assign({robe:'#6b2f7a',robe2:'#7c3a8c',pat:'star',hair:'#1b1626',beard:'#1b1626',hat:'crown',belt:C.gold,trim:C.gold},o);
const EB=o=>Object.assign({robe:C.cream,robe2:C.cream,pat:'stripe',pc:'#d9b98a',skin:'#c9a07c',hair:'#2a2030',beard:'#2a2030',bl:26,hat:'cook',belt:RED,trim:RED,cuff:RED,angry:1},o);
const KV=o=>Object.assign({robe:'#3b5f8a',robe2:'#456fa1',apron:1,skin:C.skin2,hair:'#2a1c17',beard:'#2a1c17',hat:'band',belt:C.brown2,trim:C.cream,cuff:C.brown,angry:1,s:1.12},o);
const FR=o=>Object.assign({robe:C.turq2,robe2:C.turq,pat:'dot',hair:'#2a1c17',beard:'#2a1c17',hat:'helmet',halo:'#ffd96b',cape:C.red,belt:C.gold,hem:60},o);
function brain(x,y,s){at(x,y,s,0,()=>{poly([[-52,14],[-76,-20,-44,-38],[-34,-66,0,-54],[34,-66,46,-38],[76,-20,52,14],[0,34,-52,14]],'#e8a3a0',6);line([[0,-54],[-8,-20,0,22]],OUT,5);line([[-46,-12],[-26,-30,-14,-10]],OUT,4);line([[48,-12],[28,-30,16,-10]],OUT,4);line([[-36,12],[-22,-2,-12,10]],OUT,4);line([[36,12],[22,-2,12,10]],OUT,4);poly([[-84,16],[84,16],[70,66,0,68],[-70,66,-84,16]],C.gold,7);line([[-60,34],[60,34]],RED,7)})}
function dish(k){if(k==0){el(-26,-34,28,38,-.1,C.white,5);el(26,-34,28,38,.1,C.white,5);el(0,-24,28,38,0,C.white,5);ci(0,-18,13,C.gold,0)}
 if(k==1){poly([[-70,-8],[-80,-70,-10,-78],[70,-84,78,-10]],'#c5702c',6);for(const d of[-1,1])poly([[d*44,-30],[d*88,-74],[d*98,-62],[d*62,-14]],'#d98a3c',5);line([[-30,-50],[0,-62,30,-50]],'#f0b468',7)}
 if(k==2){poly([[-90,-6],[-96,-70,-30,-74],[0,-100,40,-76],[96,-70,90,-6]],'#a8482f',6);poly([[60,-70],[110,-120],[124,-106],[84,-52]],C.white,5);for(let i=0;i<4;i++)ci(-54+i*34,-26,10,i%2?C.green:C.red,4)}
 poly([[-130,-8],[130,-8],[100,26,0,28],[-100,26,-130,-8]],C.gold,7);line([[-96,8],[96,8]],C.gold2,5)}
function boy(x,y,s,on,t,i){g.save();g.globalAlpha=1;P({x,y,s,f:1,t:t+i,robe:on?[C.red,C.green,C.turq,C.gold2][i%4]:'#59506e',robe2:on?null:'#59506e',skin:on?C.skin:'#8c83a3',hair:on?'#2a1c17':'#3b3352',cuff:on?C.gold:'#7a7094',belt:on?C.gold:'#7a7094',trim:on?C.gold:'#7a7094',shoe:on?C.gold2:'#4a4262',hat:'cap',hc:on?C.cream:'#6b618a',sleep:!on,h1:[34,-200],h2:[-36,-200]});g.restore()}
