import cv2,numpy as np
import comp as c
a=cv2.imread('fin/cov.png')[...,::-1].astype(np.float32);z=1.16;M=np.float32([[z,0,540*(1-z)],[0,z,1250*(1-z)+70]]);a=cv2.warpAffine(a,M,(1080,1920),borderMode=cv2.BORDER_REFLECT_101)
c.T(a,'It runs on',540,300,130,c.CREAM,al='c',sh=c.PLUM);c.liquid(a,'water',540,500,230,3,0,full=.6)
cv2.imwrite('../../videos/ep05-cover.png',np.clip(a,0,255).astype(np.uint8)[...,::-1])
