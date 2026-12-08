import numpy as np
MS, MU, K, KT, G = 350.0, 45.0, 24000.0, 220000.0, 9.81
V, HB, LB = 30/3.6, 0.06, 0.5
def road(tau):
    d = V*tau  # distance travelled since bump front edge reached wheel
    if 0 <= d <= LB: return HB*np.sin(np.pi*d/LB)**2
    return 0.0
def sim(cb, cr, t0=-0.05, t1=4.0, dt=2e-5):
    zs=zu=vs=vu=0.0; out=[]
    n=int((t1-t0)/dt)
    for i in range(n):
        tau=t0+i*dt; r=road(tau)
        vrel=vu-vs; c = cb if vrel>0 else cr   # vrel>0 : compression
        fsp = K*(zu-zs) + c*vrel                # force pushing body up
        ft = max(0.0, (MS+MU)*G + KT*(r-zu)) - (MS+MU)*G  # deviation (contact can lose)
        as_ = fsp/MS; au=(ft - fsp)/MU
        vs+=as_*dt; vu+=au*dt; zs+=vs*dt; zu+=vu*dt
        if i%50==0: out.append((tau,zs,zu,r,vrel, ft+(MS+MU)*G))
    return np.array(out)
if __name__=="__main__":
    for name,(cb,cr) in {"spring":(60,60),"shock":(1400,2800)}.items():
        a=sim(cb,cr)
        print(name,"max zs %.3f min zs %.3f max zu %.3f maxcomp %.3f minext %.3f mintyre %.0f"%(a[:,1].max(),a[:,1].min(),a[:,2].max(),(a[:,2]-a[:,1]).max(),(a[:,2]-a[:,1]).min(),a[:,5].min()))
        for T in (0.017,0.042,0.092,0.15,0.2,0.292,0.5,0.792,1.2,1.6,2,3,3.8):
            j=np.argmin(abs(a[:,0]-T)); print("  t=%.3f zs=%.4f zu=%.4f vrel=%.3f"%(T,a[j,1],a[j,2],a[j,4]))
