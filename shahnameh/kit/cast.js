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

/* Sam: green robe, steel helmet with red+white plume. young: dark beard; old:1 = white hair and beard */
const SM=(o={})=>Object.assign({robe:'#2c6a48',robe2:'#37805a',pat:'star',hair:o.old?'#e9e4dc':'#3a2a22',beard:o.old?'#e9e4dc':'#3a2a22',brow:o.old?'#a9a29a':'#3a2a22',bl:o.old?46:14,hat:'khud',belt:C.red,trim:C.gold,cape:'#8d2531'},o);
/* Zal: always long white hair and white brows. wild:1 = orange feather coat from the nest, otherwise lapis hero robe */
const ZL=(o={})=>Object.assign({robe:o.wild?'#b8602a':C.lapis,robe2:o.wild?'#c9732f':'#2d62bd',pat:o.wild?'star':'dot',pc:C.gold,hair:'#f6f3ec',brow:'#cfc9bf',lh:46,hat:null,belt:o.wild?C.turq2:C.red,trim:C.gold,cuff:o.wild?C.red:C.gold,shoe:o.wild?'#8a4a2a':C.gold2,cape:o.wild?null:C.red},o);
/* the nurse in Sam's house */
const DY=o=>Object.assign({robe:'#a8456b',robe2:'#bd5a80',pat:'dot',pc:C.cream,hair:'#4a2e20',hat:'scarf',hc:'#3d8fb8',belt:C.turq2,hem:74},o);
/* Rudabeh: dark pink robe, gold band, very long black hair */
const RU=(o={})=>Object.assign({robe:'#a02c5a',robe2:'#b83a6c',pat:'dot',pc:C.cream,hair:'#1b1420',hat:'band',hc:C.gold,belt:C.turq2,hem:74,lh:130,ear:1},o);
/* Sindokht, her mother, queen of Kabul: violet robe, gold scarf */
const SD=(o={})=>Object.assign({robe:'#59408c',robe2:'#6d50a6',pat:'star',pc:C.cream,hair:'#4a2e20',hat:'scarf',hc:'#e0a63a',belt:C.red,hem:76},o);
/* Mehrab, king of Kabul: orange robe, green turban with jewel */
const MH=(o={})=>Object.assign({robe:'#c0632c',robe2:'#d3763a',pat:'dot',pc:C.cream,hair:'#241a20',beard:'#241a20',bl:10,hat:'turban',hc:'#3b8f74',belt:C.gold,cape:'#6d2f3a'},o);
/* Manuchehr, king of Iran: turquoise robe, crown, brown beard */
const MN=(o={})=>Object.assign({robe:C.turq2,robe2:C.turq,pat:'star',hair:'#5a3a22',beard:'#5a3a22',bl:30,hat:'crown',belt:C.gold,trim:C.gold,cape:C.lapis},o);
/* Rostam: amber tiger-striped coat, turquoise belt. kid:1 = no beard, turquoise headband, before he gets the leopard helmet */
const RS=(o={})=>Object.assign({robe:'#d98a2b',robe2:'#e59a3a',pat:'tiger',pc:'#5a2c12',hair:'#3a1f14',beard:o.kid?null:'#3a1f14',bl:18,hat:o.kid?'band':'leo',hc:o.kid?C.turq2:null,belt:C.turq2,trim:C.turq2,cuff:C.gold,cape:o.kid?null:C.turq2},o);
/* baby Rostam: dark hair, amber blanket */
const RB4=(o={})=>Object.assign({hair:'#3a1f14',blanket:'#d98a2b'},o);
/* Rakhsh, Rostam's horse, for horse(): saffron coat with rose-red flowers, dark rose mane. bare:0 = saddled (turquoise cloth) */
const RX=(o={})=>Object.assign({col:'#f4c04f',dk:'#c98f2c',mane:'#8e1f3c',spots:1,bare:1,ey:'calm',cloth:C.turq2},o);
/* his mother, a pale grey mare */
const MD=(o={})=>Object.assign({col:'#c3c6d6',dk:'#8589a3',mane:'#3f3f5e',bare:1,ey:'angry'},o);
/* the old herdsman: brown felt coat, cream cap, grey beard */
const CH=(o={})=>Object.assign({robe:'#7d5a3a',robe2:'#93703f',pat:'stripe',pc:'#c9a468',skin:C.skin2,hair:'#b9b3ab',beard:'#b9b3ab',brow:'#8f8980',bl:22,hat:'cap',hc:C.cream,belt:RED,trim:C.cream,cuff:C.cream,shoe:C.brown2},o);
/* Kay Kavus, king of Iran after Kay Qobad: wine robe, gold cape, crown, short black beard */
const KK=(o={})=>Object.assign({robe:'#7d2340',robe2:'#97304f',pat:'star',hair:'#1b1626',beard:'#1b1626',bl:4,hat:'crown',belt:C.turq,trim:C.gold,cape:'#c98522'},o);
