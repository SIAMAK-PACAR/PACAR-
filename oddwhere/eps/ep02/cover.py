import cv2,numpy as np
import comp as c
a=cv2.imread('fin/cov/032.png')[...,::-1].astype(np.float32);c.snow(a,3.3,.9)
c.T(a,'These houses',540,300,104,al='c');c.hop(a,'walked.',540,500,200,c.YEL,.2,'c')
cv2.imwrite('../../videos/ep02-cover.png',np.clip(a,0,255).astype(np.uint8)[...,::-1])
