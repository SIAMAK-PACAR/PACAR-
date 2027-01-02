import cv2,numpy as np
import comp as c
a=cv2.imread('fin/cov.png')[...,::-1].astype(np.float32);z=1.0;M=np.float32([[z,0,0],[0,z,90]]);a=cv2.warpAffine(a,M,(1080,1920),borderMode=cv2.BORDER_REPLICATE)
q=np.clip((114-np.arange(114))/24,0,1)[:,None,None];a[:114]=a[:114]*(1-q)+a[:114].mean(1,keepdims=True)*q
c.puls(a,'1 puff',540,370,190,9,0,run=0,mx=940);c.puls(a,'= 1 minute',540,560,170,9,0,run=0,col=c.LIME,mx=940)
cv2.imwrite('../../videos/ep06-cover.png',np.clip(a,0,255).astype(np.uint8)[...,::-1])
