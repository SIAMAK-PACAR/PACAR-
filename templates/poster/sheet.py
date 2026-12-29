import sys,glob
from PIL import Image
d=sys.argv[1]; fs=sorted(glob.glob(d+'/*.png'))[:int(sys.argv[2]) if len(sys.argv)>2 else 8]; n=len(fs); c=min(4,n)
im0=Image.open(fs[0]); w,h=im0.size; k=432/w; w,h=432,int(h*k); W=Image.new('RGB',(w*c,h*((n+c-1)//c)),'#F3E0B5')
for i,f in enumerate(fs): im=Image.open(f).convert('RGBA').resize((w,h)); W.paste(im,(i%c*w,i//c*h),im)
W.save('sheet.png')
