"""Shared timeline of the anti-roll bar Short (no bpy): wheel heights, bar end heights, knocks."""
import math
ARM=1.45   # bar arm length (bar axis -> link eye)
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
def rattle(t): return math.tanh(6*math.sin(2*math.pi*2.6*(t-12.9)))
def fail(t): return ss(12.7,13.2,t)*(1-ss(14.9,15.2,t))
def leanf(t): return .25*ss(15.3,16.0,t)*(1-ss(17.0,17.6,t))
def wheels(t):
    """returns hL,hR (wheel lift vs body), eL,eR (bar end lift)"""
    both=.22*math.sin(2*math.pi*(t-2.45)/1.45)*ss(2.45,2.8,t)*(1-ss(4.8,5.2,t))
    c=.26*ss(5.6,6.4,t)*(1-ss(8.2,8.85,t))
    sl=.25*math.sin(2*math.pi*(t-8.9)/1.75)*ss(8.9,9.15,t)*(1-ss(11.6,12.15,t))
    bump=(.10*math.sin(2*math.pi*(t-12.7)/.9)+.04*math.sin(2*math.pi*(t-12.7)/.37))*fail(t)
    lean=leanf(t)
    hL=both+c+sl+bump+lean; hR=both-c-sl+bump*.7-lean
    # worn left link: bar end rattles on it, then barely follows in the lean
    eL=hL-.075*(rattle(t)+1)*.5*fail(t)-2*lean; eR=hR
    return hL,hR,eL,eR
def phi(e): return math.asin(max(-.95,min(.95,-e/ARM)))
def twist_deg(t):
    hL,hR,eL,eR=wheels(t); return abs(math.degrees(phi(eL)-phi(eR)))
def knocks():
    """times when the worn link knocks (rattle flips up->down)"""
    out=[]; prev=rattle(12.0)
    for i in range(int(12.0*600),int(15.3*600)):
        t=i/600; r=rattle(t)
        if prev>0>=r and fail(t)>.4: out.append(t)
        prev=r
    return out
