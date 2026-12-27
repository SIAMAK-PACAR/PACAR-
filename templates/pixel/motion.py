"""Timing curves for PACAR Shorts (24 fps): cards, counters, labels and the camera.
Never use these on the mechanism itself: real parts follow their exact kinematics.
All curves take progress 0..1 and return 0..1 (settle and wind_up go slightly outside it)."""
import math

def _c(k): return max(0.0, min(1.0, k))
def prog(t, t0, dur): return _c((t - t0) / dur)

def land(k):
    """Arriving: most of the way in the first third, then a long soft tail."""
    return 1 - (1 - _c(k)) ** 4

def leave(k):
    """Leaving: slow start, fast exit."""
    return _c(k) ** 3

def glide(k):
    """Camera moves between two rests."""
    k = _c(k); return k * k * k * (k * (k * 6 - 15) + 10)

def settle(k, over=0.06):
    """One small overshoot, for the climax card only."""
    k = _c(k); return 1 - (1 - k) ** 3 * math.cos(k * math.pi * 1.5) + over * math.sin(math.pi * k) * k * (1 - k) * 4

def wind_up(k, back=0.08, share=0.2):
    """Anticipation: a short move the other way before a big push-in."""
    k = _c(k)
    if k < share: return -back * math.sin(k / share * math.pi / 2)
    return -back + (1 + back) * land((k - share) / (1 - share))

def stagger(t, t0, i, gap=2 / 24, dur=10 / 24, curve=land):
    """Item i of a group, each starting two frames after the one before."""
    return curve(prog(t, t0 + i * gap, dur))

def arc(a, b, k, lift=0.12):
    """2D point from a to b on a shallow curve instead of a straight line."""
    dx, dy = b[0] - a[0], b[1] - a[1]; h = lift * 4 * k * (1 - k)
    return a[0] + dx * k + dy * h, a[1] + dy * k - dx * h

if __name__ == "__main__":
    for f in (land, leave, glide, settle, wind_up):
        assert abs(f(0)) < 1e-9 and abs(f(1) - 1) < 1e-9, f.__name__
        assert -0.1 <= min(f(i / 99) for i in range(100)) and max(f(i / 99) for i in range(100)) < 1.25, f.__name__
    assert land(.33) > .75 and leave(.33) < .1 and arc((0, 0), (10, 0), 1) == (10, 0)
    print("ok")
