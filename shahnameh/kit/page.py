import base64,json,os,sys,re
K=os.path.dirname(os.path.abspath(__file__))+'/';r=lambda p:open(p,encoding='utf-8').read()
def build():
    n=int(re.search(r'ep(\d+)',os.getcwd().split('/')[-1])[1]);fa=''.join('۰۱۲۳۴۵۶۷۸۹'[int(c)] for c in str(n));f=base64.b64encode(open(K+'lal.woff2','rb').read()).decode()
    open('build/page.html','w').write(f"""<!DOCTYPE html><meta charset=utf-8><style>@font-face{{font-family:Lal;src:url(data:font/woff2;base64,{f})}}body{{margin:0;font-family:Lal}}</style><canvas id=c width=1080 height=1920></canvas><script>window.EPNO='{fa}';window.CAPS={r('captions.json')};window.TIMING={r('build/timing.json')};window.CUES={r('build/cues.json')};</script><script>{r(K+'kit.js')}</script><script>{r(K+'cast.js')}</script><script>{r('scenes.js')}</script><script>{r(K+'frame.js')}</script>""")
    return 'file://'+os.path.abspath('build/page.html')
