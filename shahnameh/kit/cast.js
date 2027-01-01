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
/* the disguised minstrel: green robe, gold turban, lute; draws himself at x,y. o.play:0 = not playing */
const MSo=(o={})=>Object.assign({robe:'#2f7a55',robe2:'#3b8f66',pat:'dot',hair:'#1b1626',hat:'turban',hc:'#e0a63a',belt:RED},o);
function minstrel(x,y,s,t,o={}){const hy=-246+(o.play===0?0:sin(t*14)*10),f=o.f||1;P(MSo(Object.assign({x,y,s,t,h1:[70,hy],h2:[-64,-262]},o)));at(x,y,[s*f,s],0,()=>{const q=o.walk!=null?-Math.abs(cos(o.walk))*8:0;at(20,-257+q,.76,-.12,()=>lute(0));arm(6,-306+q,[70,hy+q],'#3b8f66',1,C.gold,C.skin)})}
/* demons: DV(i) = ordinary demons in 5 colours (0 = the minstrel without disguise); WD = the White Div: white fur, night-dark face, white mane */
const DVC=[['#5f8a4a','#86ad66','#5f8a4a','#2b3a26','#a8456b'],['#7a5aa0','#9d80c0','#7a5aa0','#2f1f48','#c98544'],['#a8543a','#cb7a5a','#a8543a','#3f1c1a','#3b5f8a'],['#4a7a94','#74a3b8','#4a7a94','#1b2f44','#b8602a'],['#8a7a3a','#b3a35c','#8a7a3a','#3a3018','#6b2f7a']];
const DV=(i,o={})=>{const q=DVC[i%5];return Object.assign({col:q[0],belly:q[1],face:q[2],mane:q[3],kilt:q[4]},o)};
const WD=(o={})=>Object.assign({col:'#ece9f2',belly:'#ffffff',face:'#2c2546',mane:'#f8f6fb',horn:'#e0a63a',kilt:'#8e1f3c',eye:'#ff9a3c',nose:'#463a68',lip:'#f8f6fb',brow:'#ffffff',fur:'#a7a0bd',cuff:C.gold},o);
/* king of Mazandaran: dark green robe, horned silver crown, pale violet skin */
const SMZ=(o={})=>Object.assign({robe:'#25524d',robe2:'#31695f',pat:'star',pc:'#8fd0b0',skin:'#c3b2d6',hair:'#2a1f3a',beard:'#2a1f3a',bl:24,hat:'horn',belt:'#8f97b3',trim:'#8fd0b0',cuff:'#8f97b3',cape:'#3a2a55'},o);
/* Iranian heroes: Tus (gold helmet, blue), Gudarz (old, white beard, brown-red), Giv (steel helmet, turquoise) */
const TOS=(o={})=>Object.assign({robe:'#2f4f9a',robe2:'#3d62b5',pat:'star',hair:'#3a2a22',beard:'#3a2a22',bl:6,hat:'helmet',belt:C.red,trim:C.gold,cape:'#c98522'},o);
const GDZ=(o={})=>Object.assign({robe:'#8a3f2c',robe2:'#a24e38',pat:'dot',hair:'#e9e4dc',beard:'#e9e4dc',brow:'#a9a29a',bl:40,hat:'turban',hc:C.cream,belt:C.gold,trim:C.gold,cape:'#3b3b5e'},o);
const GIV=(o={})=>Object.assign({robe:C.turq2,robe2:C.turq,pat:'stripe',pc:C.cream,hair:'#241a20',beard:'#241a20',hat:'helmet',hc:'#b9c4d6',belt:C.gold2,trim:C.cream,cape:C.red2},o);
/* Jamshid (a statue in ep06): cream robe, sun halo, crown */
const JM=(o={})=>Object.assign({robe:'#e6d3a0',robe2:'#f0dfb0',pat:'star',hair:'#6b4a2a',beard:'#6b4a2a',bl:20,hat:'crown',halo:'#ffd96b',belt:C.turq,cape:'#d98a2b'},o);
/* Iranian soldiers */
const IR=(i,o={})=>Object.assign({robe:['#3b5f8a','#9e3a2f','#2f7a72'][i%3],robe2:['#4870a0','#b54a3c','#3a908a'][i%3],pat:'stripe',pc:C.cream,hair:'#2a1c17',beard:i%2?'#2a1c17':null,hat:'helmet',hc:i%2?'#b9c4d6':C.gold,belt:C.gold2,trim:C.gold},o);
/* the witch of the fourth labour: young = emerald robe, dark red hair, gold band; old:1 = hag */
const JD=(o={})=>Object.assign(o.old?{robe:'#2b4a44',robe2:'#35584f',pat:'dot',pc:'#7be0a0',skin:'#6a6480',hair:'#cfd0da',brow:'#cfd0da',lh:60,hag:1,angry:1,belt:'#3f3a52',trim:'#7be0a0',cuff:'#3f3a52',shoe:'#3f3a52',hem:74}:{robe:'#1f8a6a',robe2:'#2aa07c',pat:'dot',pc:C.gold,hair:'#5c1a28',hat:'band',hc:C.gold,belt:C.red,hem:74,lh:110,ear:1},o);
/* Olad, marcher lord of Mazandaran: slate-blue robe with gold stripes, dark red helmet, red beard, green cape (king of Mazandaran from the end of ep08: hat 'crown') */
const OL=(o={})=>Object.assign({robe:'#37506b',robe2:'#456384',pat:'stripe',pc:'#e0a63a',hair:'#8a3d1c',beard:'#8a3d1c',bl:14,hat:'helmet',hc:'#8e2a3c',belt:C.gold,trim:C.gold,cape:'#5b7a3a'},o);
/* field guard: straw-coloured tunic, green cap, moustache-free young man */
const DB=(o={})=>Object.assign({robe:'#a58a4a',robe2:'#b89c58',pat:'stripe',pc:'#7d6530',skin:C.skin2,hair:'#2a1c17',hat:'cap',hc:'#4f8a4a',belt:RED,trim:'#4f8a4a',cuff:'#7d6530',shoe:C.brown},o);
/* old physician: pale lilac robe, big white turban, white beard */
const PZ=(o={})=>Object.assign({robe:'#7b7fb5',robe2:'#8d92c8',pat:'dot',pc:C.cream,hair:'#e9e4dc',beard:'#e9e4dc',brow:'#a9a29a',bl:54,hat:'turban',hc:C.white,belt:C.turq2,trim:C.cream,cuff:C.cream},o);
/* Arzhang: burgundy demon, black mane, pale horns, green eyes, blue kilt */
const AZ=(o={})=>Object.assign({col:'#8f2f4a',belly:'#bd5a72',face:'#8f2f4a',mane:'#1f1430',horn:'#e6dcc0',kilt:'#2f5a8a',eye:'#9be06a',brow:'#1f1430'},o);
/* the demon DV(1) dressed as a servant (ep09): violet robe, cream cap, no beard */
const GL=(o={})=>Object.assign({robe:'#7a5aa0',robe2:'#8f6fb8',pat:'stripe',pc:'#c9b2e4',hair:'#2f1f48',hat:'cap',hc:C.cream,belt:C.gold2,trim:C.cream,cuff:C.cream},o);
/* court astronomer: midnight blue star robe, pale blue turban, grey beard */
const AN=(o={})=>Object.assign({robe:'#1f2d6b',robe2:'#2b3c88',pat:'star',pc:C.cream,hair:'#b9b3ab',beard:'#b9b3ab',brow:'#8f8980',bl:44,hat:'turban',hc:'#9cc0ea',belt:C.gold,trim:C.gold},o);
/* Tahmineh, princess of Samangan: sea-blue star robe, cream scarf, dark hair */
const TH=(o={})=>Object.assign({robe:'#23698f',robe2:'#2f7fa8',pat:'star',pc:C.cream,hair:'#2a1720',hat:'scarf',hc:'#f3e3c4',belt:C.red,hem:76,lh:90,ear:1},o);
/* king of Samangan, Tahmineh's father: olive robe, sea-blue cape, crown, grey-brown beard */
const SG=(o={})=>Object.assign({robe:'#6f7a34',robe2:'#838f40',pat:'dot',pc:C.cream,hair:'#8a7a6a',beard:'#8a7a6a',bl:22,hat:'crown',belt:C.red,trim:C.gold,cape:'#23698f'},o);
/* Turanian riders: pointed felt hat with fur rim */
const TR=(i,o={})=>Object.assign({robe:['#6a4a8a','#2f6f6a','#a8542a','#4a5a8a'][i%4],robe2:['#7d5ba0','#3d857f','#bd673a','#5d6ea2'][i%4],pat:'stripe',pc:'#d9c08a',skin:C.skin2,hair:'#1f1820',beard:i%2?'#1f1820':null,hat:'fur',hc:['#c98522','#8e1f3c','#2f6f6a','#6a4a8a'][i%4],belt:C.brown2,trim:'#d9c08a',cuff:C.brown,shoe:C.brown},o);
/* Sohrab, son of Rostam and Tahmineh: his mother's sea-blue with amber tiger stripes, no beard, wine-red headband; from ep11 on hat 'khud' in battle; band:1 = his father's bead on the arm */
const SO=(o={})=>Object.assign({robe:'#23698f',robe2:'#2f7fa8',pat:'tiger',pc:'#e59a3a',hair:'#33191a',hat:'band',hc:'#c23a2b',belt:C.gold,trim:'#e59a3a',cuff:C.gold,cape:null},o);
/* Sohrab's horse: dark bay with a white-gold mane (a foal of Rakhsh in later tellings, not said in the story) */
const SOH=(o={})=>Object.assign({col:'#8a3f2c',dk:'#5f2a1f',mane:'#f0dcae',bare:0,cloth:'#23698f',ey:'calm'},o);
/* Afrasiab, king of Turan: black-violet robe, blood-orange stars, tall dark red fur hat with gold star, long black beard */
const AF=(o={})=>Object.assign({robe:'#2b2440',robe2:'#3b3158',pat:'star',pc:'#e2702c',skin:'#d3a27c',hair:'#120d1c',beard:'#120d1c',bl:40,hat:'fur',hc:'#7d1f2a',belt:'#e2702c',trim:'#e2702c',cuff:'#e2702c',cape:'#7d1f2a',angry:1},o);
/* Gordafarid, warrior of the White Fortress: steel-blue mail, red cape; long dark hair under the helmet (hat 'khud' + face hidden at first, hat null = revealed) */
const GF=(o={})=>Object.assign({robe:'#4f6b86',robe2:'#8fa3ba',pat:'dot',pc:C.cream,hair:'#2a1720',hat:null,belt:C.gold,trim:C.gold,cuff:C.gold,cape:'#c23a2b',hem:70,lh:110,ear:1},o);
/* Gordafarid in disguise: helmet and mail over the face, no hair visible; her horse: cream, grey mane, red cloth */
const GFK=(o={})=>GF(Object.assign({hat:'khud',hair:null,brow:'#2a1720',veil:1,ear:0,lh:0},o));
const GFH=(o={})=>Object.assign({col:'#e9e2d6',dk:'#b9b0a2',mane:'#8a8f9c',cloth:'#c23a2b',bare:0,ey:'angry'},o);
/* Hojir, guard of the White Fortress: rust-orange robe, gold helmet, short black beard, green cape; brown horse */
const HJ=(o={})=>Object.assign({robe:'#b5523a',robe2:'#c8654a',pat:'star',hair:'#1f1820',beard:'#1f1820',bl:-4,hat:'helmet',hc:C.gold,belt:C.turq2,trim:C.gold,cape:'#3f7a4c'},o);
const HJH=(o={})=>Object.assign({col:'#8a5230',dk:'#5f3820',mane:'#2a1c17',cloth:'#3f7a4c',bare:0,ey:'angry'},o);
/* Gozhdaham, old commander of the fortress, father of Gordafarid: slate robe, steel helmet, long white beard */
const GZ=(o={})=>Object.assign({robe:'#566b7d',robe2:'#697f92',pat:'stripe',pc:C.cream,hair:'#e9e4dc',beard:'#e9e4dc',brow:'#a9a29a',bl:48,hat:'helmet',hc:'#b9c4d6',belt:C.red,trim:C.gold,cape:'#7a3040'},o);
