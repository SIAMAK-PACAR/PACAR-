"""python3 lstill.py out.jpg cols t1 t2 ... or  i:sec (line index : seconds in scene)"""
import lpage,sys,base64,io,json
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw
L=json.load(open('build/timing.json'))['lines'];tm=open('build/timing.json').read();ts=[]
for a in sys.argv[3:]:
    if ':' in a: i,s=a.split(':');ts+=[(a,(L[int(i)]['start']-.28 if int(i) else 0)+float(x)) for x in s.split(',')]
    else: ts.append((a,float(a)))
c=int(sys.argv[2]);w=1920//c;h=w*9//16
with sync_playwright() as p:
  pg=p.chromium.launch().new_page();pg.on('pageerror',lambda x:print('ERR',x));pg.goto(lpage.build(tm));pg.evaluate("document.fonts.load('40px Lal','سلام')")
  S=Image.new('RGB',(w*c,h*-(-len(ts)//c)))
  for n,(a,t) in enumerate(ts):
    try: im=Image.open(io.BytesIO(base64.b64decode(pg.evaluate(f"shot({t})").split(',')[1]))).resize((w,h))
    except Exception as e: print(a,str(e)[:300]);continue
    ImageDraw.Draw(im).text((6,4),a+f' {t:.1f}',fill='red');S.paste(im,(n%c*w,n//c*h))
S.save(sys.argv[1])
