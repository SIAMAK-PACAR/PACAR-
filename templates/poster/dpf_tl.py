"""Shared timeline of the DPF Short (no bpy): soot layer, glow, exhaust temperature, gas speed."""
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
def soot(t):
    """thickness of the soot layer on each inlet-channel wall, glow 0..1 (burning)"""
    build=.05*ss(5.9,8.6,t)*(1-ss(10.0,11.6,t))
    clog=.095*ss(12.4,14.8,t)**.8*(1-ss(17.9,18.75,t))
    glow=ss(9.1,9.8,t)*(1-ss(11.4,12.0,t))+ss(17.55,17.95,t)*(1-ss(18.6,18.85,t))
    return max(build,clog),min(1,glow)
def hot(t):
    """exhaust temperature in degC shown on the counter"""
    base=230+40*ss(2.3,5,t)
    regen=350*ss(8.95,9.9,t)*(1-ss(11.5,12.2,t))
    cold=-110*ss(12.3,13.0,t)*(1-ss(17.3,17.7,t))
    tip=330*ss(17.4,17.9,t)
    return base+regen+cold+tip
def flowspeed(t):
    return 1.7*(1-.68*ss(13.0,14.4,t)*(1-ss(16.9,17.5,t)))
