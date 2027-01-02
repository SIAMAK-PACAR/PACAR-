import lpage,base64
from playwright.sync_api import sync_playwright
J="""
window.thumb=()=>{g=main;const P_=(z,cx,cy)=>g.setTransform(z,0,0,z,960-cx*z,540-cy*z);P_(1,960,540);NEWTH()};
"""
js=r"""
window.NEWTH=()=>{const t=1;g.save();g.setTransform(1,0,0,1,0,0);const q=g.createLinearGradient(0,0,0,1080);q.addColorStop(0,'#5a1230');q.addColorStop(1,'#ff9a3c');g.fillStyle=q;g.fillRect(0.5,0,1919,1080);rays(640,560,'rgba(255,230,140,.34)',2,20);
 THROCK(600,610,1.22);P(RS({x:600,y:1390,s:1.85,t,angry:1,ey:'angry',h1:[70,-392],h2:[-74,-392]}));
 const T=(s,x,y,z,c)=>txt(s,x,y,z,c,{st:OUT,lw:z*.2});T('این سنگ',1440,300,250,C.cream);T('یک شاهه!',1440,570,232,'#ffd257');g.restore()};
window.shotT=()=>{NEWTH();return cv.toDataURL('image/jpeg',.94)};"""
with sync_playwright() as p:
  pg=p.chromium.launch().new_page();pg.on('pageerror',lambda x:print('ERR',x))
  f=open('film.js').read();open('film.tmp','w').write(f)
  o=lpage.r;lpage.r=lambda n:(o(n)+"\nwindow.THROCK=(x,y,s)=>ROCK(x,y,s,{eyes:1});"+js) if n=='film.js' else o(n)
  import shutil;shutil.copy('build/page.html','build/keep.html')
  u=lpage.build(open('build/timing.json').read());shutil.move('build/page.html','build/th.html');shutil.move('build/keep.html','build/page.html')
  pg.goto(u.replace('page.html','th.html'));pg.evaluate("document.fonts.load('40px Lal','سلام')")
  open('thumb.jpg','wb').write(base64.b64decode(pg.evaluate("shotT()").split(',')[1]))
import os;os.remove('film.tmp')
