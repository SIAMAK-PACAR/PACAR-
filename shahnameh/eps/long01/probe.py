import lpage,sys,base64,io,json
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw
X="""window.probe=(e,k,t,vh,cy,cx)=>{EPK=e;g=main;g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.fillStyle='#000';g.fillRect(0,0,1920,1080);const z=1080/vh;g.save();g.setTransform(z,0,0,z,960-cx*z,540-cy*z);EPS[e][k](t,0);g.restore();return cv.toDataURL('image/jpeg',.85)}"""
e=sys.argv[1];T=json.load(open(f'../ep{e}/build/timing.json'))['lines']
with sync_playwright() as p:
  pg=p.chromium.launch().new_page();pg.on('pageerror',lambda x:print('ERR',x));pg.goto(lpage.build(extra=X));pg.evaluate("document.fonts.load('40px Lal','سلام')")
  ims=[]
  for l in T:
    d=l['end']-l['start']
    for u in(.3,.8):
      t=.3+d*u;im=Image.open(io.BytesIO(base64.b64decode(pg.evaluate(f"probe('{e}',{l['i']},{t},1240,760,540)").split(',')[1]))).resize((480,270));q=ImageDraw.Draw(im);q.text((6,4),f"{l['i']} {t:.1f}",fill='red');ims.append(im)
S=Image.new('RGB',(480*4,270*-(-len(ims)//4)))
for i,x in enumerate(ims):S.paste(x,(i%4*480,i//4*270))
S.save(f'/home/claude/long/w{e}.jpg')
