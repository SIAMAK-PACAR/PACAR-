"""Audio for the door-latch Short (2026-12-13): original chiptune (pacar_music.make_chiptune, key G major, tempo ramps with the
slow-mo steps, hits on each x2) + 8-bit mechanical effects synced to latch_scene.story(): striker tick, ratchet scrape while the
pawl rides the rotor, CLICK 1 / CLICK 2, seal thump, lock-motor whir, handle-rod clacks (miss while locked), pawl snap +
rotor spring 'boing' on release, door whoosh + CLUNK at real speed, road wind in the car scene.
python3 audio_latch.py out.wav
"""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "music"))
OUT = sys.argv[1]
import pacar_music as pm
from latch_scene import story, T_CLICK1, T_CLICK2, T_REP_CLUNK
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 22.5; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(13)

SECTIONS = [(0, 1.5, 100, 0), (1.5, 5.5, 100, 1), (5.5, 7.5, 104, 2), (7.5, 9.5, 108, 3), (9.5, 11.5, 112, 3),
            (11.5, 13.5, 116, 4), (13.5, 16.5, 122, 5), (16.5, 20.5, 118, 4), (20.5, 30, 100, 0)]
HITS = [5.5, 7.5, 9.5, 11.5, 13.5]
music = pm.make_chiptune(DUR, SECTIONS, key="G", minor=False, seed=13, hits=HITS, sr=SR)

fx = np.zeros(N)
def put(at, y, g=1.0):
    i = int(at * SR); n = min(len(y), N - i)
    if n > 0: fx[i:i + n] += y[:n] * g
def lp(x, f): return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
def sq(f, n): ph = np.cumsum(np.broadcast_to(f, (n,))) / SR; return np.where(ph % 1 < 0.5, 1.0, -1.0)
def click(L=0.05, f=2200, dec=110):
    x = np.arange(int(L * SR)) / SR; return sq(f * np.exp(-x * 20), len(x)) * np.exp(-x * dec)
def thump(L=0.25, f0=120):
    x = np.arange(int(L * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(f0 * np.exp(-x * 12) + 40) / SR) * np.exp(-x * 14)
def noise(L, a, b, dec):
    x = np.arange(int(L * SR)) / SR; return bp(rng.standard_normal(len(x)), a, b) * np.exp(-x * dec)

# striker touches the rotor
put(3.13, click(0.04, 1500, 140), 0.35)
# ratchet scrape while the rotor turns under the pawl (closing 3.13..6.9)
ts = np.arange(0, DUR, 1 / 200)
th = np.array([story(x)["th"] if x < 16.5 else 155 for x in ts])
dth = np.abs(np.gradient(th, ts)); dth = np.interp(t, ts, dth)
scr = bp(rng.standard_normal(N), 2500, 7000) * np.clip(dth / 25, 0, 1) * ((t > 3.1) & (t < 7.4))
fx += scr * 0.10
# clicks
put(T_CLICK1, click(0.06, 2600, 90), 0.55); put(T_CLICK1, thump(0.15, 180), 0.25)
put(T_CLICK2, click(0.07, 2000, 80), 0.65); put(T_CLICK2 + 0.03, click(0.05, 3000, 120), 0.3); put(T_CLICK2, thump(0.3, 110), 0.55)
# lock motor whir (locking 9.6-10.1, unlocking 11.5-11.85)
for a, b in ((9.6, 10.1), (11.5, 11.85)):
    n = int((b - a) * SR); x = np.arange(n) / SR
    f = 260 + 260 * np.sin(np.pi * x / (b - a)); env = np.minimum(1, np.minimum(x, (b - a) - x) / 0.04)
    put(a, lp(sq(f, n) * 0.5 + sq(f * 2.01, n) * 0.2, 3000) * env, 0.22); put(b, click(0.04, 1800, 130), 0.35)
# handle rod: locked pull = rod clacks at the bottom, nothing else (miss)
put(10.75, click(0.05, 1200, 100), 0.4); put(11.3, click(0.04, 1600, 140), 0.25)
# unlocked pull: rod hits the tab, pawl snaps out, rotor springs open
put(12.1, click(0.05, 1300, 100), 0.45); put(12.35, click(0.06, 2400, 70), 0.55)
n = int(0.5 * SR); x = np.arange(n) / SR
boing = sq(420 + 160 * np.sin(2 * np.pi * 14 * x) * np.exp(-x * 5), n) * np.exp(-x * 6)
put(12.35, lp(boing, 3500), 0.22); put(12.8, thump(0.2, 140), 0.25)
put(13.3, click(0.04, 1600, 140), 0.2)
# real speed: whoosh as the door swings in, then CLUNK (both clicks within ~20 ms) + seal thump
n = int(0.8 * SR); x = np.arange(n) / SR
put(13.52, bp(rng.standard_normal(n), 300, 2500) * (x / 0.8) ** 2, 0.35)
put(T_REP_CLUNK, thump(0.45, 90), 0.9); put(T_REP_CLUNK, click(0.06, 1800, 70), 0.6); put(T_REP_CLUNK + 0.012, click(0.06, 2200, 70), 0.5)
put(T_REP_CLUNK, noise(0.3, 150, 900, 14), 0.5)
# car scene: road wind
car = (t >= 16.5) & (t < 20.5)
fx += lp(rng.standard_normal(N), 300) * 0.25 * car

mix = music * 0.55 + fx
mix = np.tanh(mix * 1.1) * 0.85
pm.write_wav(OUT, mix, SR)
print("wrote", OUT)
