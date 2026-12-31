import cv2,sys,numpy as np
n=int(sys.argv[2]);h=int(sys.argv[3]);I=[cv2.resize(cv2.imread(f),(int(h*.5625),h),interpolation=cv2.INTER_AREA) for f in sys.argv[4:]]
while len(I)%n:I.append(I[0]*0)
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(I[i:i+n]) for i in range(0,len(I),n)]))
