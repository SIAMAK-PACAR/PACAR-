"""python3 lrender.py : renders the picture in chunks (resumes finished ones), two at a time."""
import sys,base64,subprocess,os,json
from playwright.sync_api import sync_playwright
X=['ffmpeg','-y','-loglevel','error'];C=1200
n=round(json.load(open('build/timing.json'))['total']*30)
if len(sys.argv)>1:
  with sync_playwright() as p:
    for a in range(int(sys.argv[1])*C,n,2*C):
      o=f'build/c{a//C:02}.mp4'
      if os.path.exists(o): continue
      pg=p.chromium.launch().new_page();pg.goto('file://'+os.path.abspath('build/page.html'));pg.evaluate("document.fonts.load('40px Lal','سلام')")
      t=o[:-4]+'.t.mp4';f=subprocess.Popen(X+['-f','image2pipe','-c:v','mjpeg','-framerate','30','-i','-','-vf','scale=in_range=full:out_range=tv,format=yuv420p','-c:v','libx264','-crf','19','-preset','veryfast','-tune','animation','-threads','1','-g','60','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',t],stdin=subprocess.PIPE)
      for i in range(a,min(n,a+C)):f.stdin.write(base64.b64decode(pg.evaluate(f"shot({i/30},.9)").split(',')[1]))
      f.stdin.close();assert f.wait()==0;os.rename(t,o);pg.context.browser.close();print(o,flush=True)
  sys.exit()
import lpage;lpage.build(open('build/timing.json').read())
ps=[subprocess.Popen([sys.executable,__file__,str(i)]) for i in(0,1)];assert all(p.wait()==0 for p in ps)
cs=[f'c{a//C:02}.mp4' for a in range(0,n,C)];open('build/l.txt','w').write(''.join(f'file {c}\n' for c in cs))
subprocess.check_call(X+['-f','concat','-i','build/l.txt','-c','copy','build/v.mp4']);print('DONE',n)
