"""python3 ../../kit/still.py t1 t2 ... -> build/sheet.jpg (6 per row). Look at it."""
import sys,base64,io
from playwright.sync_api import sync_playwright
from PIL import Image
import page
ts=[float(x) for x in sys.argv[1:]]
with sync_playwright() as p:
  b=p.chromium.launch();pg=b.new_page();pg.on('pageerror',lambda e:print('ERR',e));pg.goto(page.build());pg.evaluate("document.fonts.load('40px Lal','سلام')")
  im=[Image.open(io.BytesIO(base64.b64decode(pg.evaluate(f"shot({t})").split(',')[1]))).resize((432,768)) for t in ts]
n=min(6,len(im));s=Image.new('RGB',(432*n,768*-(-len(im)//n)))
for i,x in enumerate(im):s.paste(x,(i%n*432,i//n*768))
s.save('build/sheet.jpg')
