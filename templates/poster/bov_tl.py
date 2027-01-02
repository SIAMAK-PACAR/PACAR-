"""Shared timeline of the blow-off valve Short (no bpy). Piston BOV on the charge pipe between turbo and throttle.
Facts (Wikipedia 'Blowoff valve', GFB tech article): a reference hose links the top of the valve to the intake manifold AFTER
the throttle. On the gas both sides see the same boost, so the spring keeps it shut (it adds no power). Throttle snaps shut ->
manifold vacuum on top + boost below lift the piston, trapped boost vents instead of surging back through the still-spinning
compressor. Vented to air on a car with an airflow meter (MAF) upstream, the ECU already counted that air -> can run rich / hesitate."""
import math
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
SHUT=[(6.3,9.2),(11.0,12.45),(15.3,17.9)]          # throttle closed windows
def thr(t):
    """throttle opening 0..1 (snaps shut in .12 s, opens in .2 s)"""
    v=1.0
    for a,b in SHUT: v=min(v,1-ss(a,a+.12,t)*(1-ss(b,b+.2,t)))
    return v
def run(t): return ss(2.0,2.4,t)*(1-ss(17.6,18.0,t))
_B={}
def _integrate():
    dt=1/240.; b=0.; tt=0.; out=[]
    while tt<30:
        th=thr(tt); tgt=1.0*run(tt)*(th>.5)
        if th>.5: tau=.75 if tt<5 else .28          # first spool slow, later the turbo is still spinning -> fast
        else: tau=.34                               # vented through the open valve
        b+= (tgt-b)*dt/tau; out.append(b); tt+=dt
    return out
_BB=_integrate()
def boost(t): i=min(len(_BB)-1,max(0,int(t*240))); return _BB[i]
def lift(t):
    """piston lift 0..1: opens when the throttle shuts (manifold vacuum), small overshoot, closes when it opens"""
    v=0.
    for a,b in SHUT:
        u=(t-a-.05)/.12
        if u>0:
            o=1+.12*math.exp(-max(0,u-1)*4)*math.sin(max(0,u-1)*9) if u>1 else ss(0,1,u)
            v=max(v,o*(1-ss(b,b+.12,t)))
    return v
def vent(t):
    """how much air rushes out of the outlet (follows the boost that is left)"""
    return lift(t)*min(1,boost(t)/.25)
def vac(t): return (1-thr(t))*run(t)
def counter(t):
    """boost in bar shown on screen (pipe pressure); manifold vacuum shown when shut"""
    return boost(t)
