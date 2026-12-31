import cv2,numpy as np
import comp as c
a=cv2.imread('fin/cov.png')[...,::-1].astype(np.float32);M=np.float32([[1.04,0,-22],[0,1.04,95]]);a=cv2.warpAffine(a,M,(1080,1920),borderMode=cv2.BORDER_REFLECT_101)
c.puffs(a,'Nobody',540,330,170,c.CREAM,9,0,br=0);c.puffs(a,'winds this clock',540,470,120,c.SUNY,9,0,br=0)
cv2.imwrite('../../videos/ep04-cover.png',np.clip(a,0,255).astype(np.uint8)[...,::-1])
