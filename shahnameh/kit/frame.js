/* captions: display text chunks */
const CP=window.CAPS;
const CT=window.CUES||CP.map((c,i)=>{const n=c.map(x=>x.length+3),s=n.reduce((a,b)=>a+b);let a=L[i].start;return c.map((x,j)=>{const r=[a,x];a+=n[j]/s*(L[i].end-L[i].start);return r})});
function bg(){cached('bg',()=>{g.fillStyle='#17306e';g.fillRect(0,0,W,H);for(let j=0;j<20;j++)for(let i=0;i<11;i++){star8(i*108,j*108,40,'#1f3f8a',4,'#122658');star4(i*108+54,j*108+54,24,'#2b5aa8')}
 const q=g.createRadialGradient(540,760,500,540,900,1250);q.addColorStop(0,'rgba(8,12,40,0)');q.addColorStop(1,'rgba(8,12,40,.75)');g.fillStyle=q;g.fillRect(0,0,W,H);
 rr(26,96,1028,1288,22,C.turq2,9);rr(40,110,1000,1260,14,C.gold,6);for(let i=0;i<30;i++){for(const y of[118,1362])ci(56+i*33.4,y,4,RED,0)}});}
function draw(t){g=main;g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;bg();let i=0;while(i<SC.length-1&&t>=S0[i+1])i++;const lt=t-S0[i],T=.36;
 const pan=(k,tt)=>{g.save();SC[k](tt,0);g.restore()};
 g.save();g.beginPath();g.rect(58,130,964,1222);g.clip();
 if(i&&lt<T){pan(i-1,t-S0[i-1]);const x=lerp(1022,58,eio(lt/T));g.save();g.beginPath();g.rect(x,100,1000,1300);g.clip();pan(i,lt);g.restore();rr(x-15,100,30,1300,0,C.gold,7);for(let y=150;y<1350;y+=60)star4(x,y,12,RED)}else pan(i,lt);
 g.restore();g.beginPath();g.rect(58,130,964,1222);fs(null,9);
 rr(300,66,480,84,18,RED,8);rr(310,76,460,64,12,null,3,C.gold);txt('شاهنامه · قسمت '+window.EPNO,540,112,46,C.cream);
 let c=null;for(const x of CT[i])if(t>=x[0]-.04)c=x;if(c&&c[1]){const k=pr(t,c[0]-.04,c[0]+.18);g.font='400 96px Lal';const w=g.measureText(c[1]).width,sz=Math.min(1.12,940/w);at(540,1478,(.86+.14*back(k))*sz,0,()=>txt(c[1],0,0,96,C.cream,{st:OUT,lw:24}))}
}
window.draw=draw;window.shot=(t,q)=>{draw(t);return cv.toDataURL('image/jpeg',q||.92)};
