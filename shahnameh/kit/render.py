"""python3 ../../kit/render.py -> ../../videos/epNN.mp4 (1080x1920, 30 fps, under 4.6 MB: Make's free plan refuses files over 5 MB)."""
import sys,base64,subprocess,os,json
from playwright.sync_api import sync_playwright
import page
X=['ffmpeg','-y','-loglevel','error']
if len(sys.argv)>1:
  a,b,o=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
  with sync_playwright() as p:
    pg=p.chromium.launch().new_page();pg.goto('file://'+os.path.abspath('build/page.html'));pg.evaluate("document.fonts.load('40px Lal','سلام')")
    f=subprocess.Popen(X+['-f','image2pipe','-c:v','mjpeg','-framerate','30','-i','-','-vf','scale=in_range=full:out_range=tv,format=yuv420p','-c:v','libx264','-crf','15','-preset','veryfast','-threads','1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',o],stdin=subprocess.PIPE)
    for i in range(a,b):f.stdin.write(base64.b64decode(pg.evaluate(f"shot({i/30})").split(',')[1]))
    f.stdin.close();sys.exit(f.wait())
page.build();T=json.load(open('build/timing.json'))['total'];n=round(T*30);m=n//2
ps=[subprocess.Popen([sys.executable,__file__,str(x),str(y),f'build/p{i}.mp4']) for i,(x,y) in enumerate([(0,m),(m,n)])]
assert all(p.wait()==0 for p in ps)
open('build/l.txt','w').write("file p0.mp4\nfile p1.mp4\n");subprocess.check_call(X+['-f','concat','-i','build/l.txt','-c','copy','build/v.mp4'])
ep=os.path.basename(os.getcwd());out=f'../../videos/{ep}.mp4';br=int(4.45e6*8/T-66000)
c=['-c:v','libx264','-preset','slow','-tune','animation','-b:v',str(br),'-passlogfile','build/pass','-pix_fmt','yuv420p']
subprocess.check_call(X+['-i','build/v.mp4']+c+['-pass','1','-an','-f','mp4','/dev/null'])
subprocess.check_call(X+['-i','build/v.mp4','-i','build/mix.wav','-map','0:v','-map','1:a']+c+['-pass','2','-c:a','aac','-b:a','64k','-movflags','+faststart',out])
z=os.path.getsize(out);print(out,z);assert z<4.7e6
