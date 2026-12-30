import cv2,numpy as np
import comp as c
a=cv2.imread('fin/cov/000.png')[...,::-1].astype(np.float32);M=np.float32([[1,0,0],[0,1,150]]);a=cv2.warpAffine(a,M,(1080,1920),borderMode=cv2.BORDER_REFLECT_101)
c.T(a,'This song ends in',540,290,92,c.COB,al='c',sh=None);c.pipes(a,'2640',540,480,200,c.RED,9,0)
cv2.imwrite('../../videos/ep03-cover.png',np.clip(a,0,255).astype(np.uint8)[...,::-1])
