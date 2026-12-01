import subprocess, wave, json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt, fftconvolve

D = "/home/claude/blender/synchro"
FPS, N, HOLD = 24, 300, 36
W, H = 1080, 1920
DUR = (N + HOLD) / FPS
OUT = f"{D}/2026-12-02-synchro-shift.mp4"
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"; FX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
WHITE, RED, GREEN, ORANGE, BLUE, GREY, GOLD = (255, 255, 255), (255, 70, 70), (70, 225, 120), (255, 150, 50), (90, 170, 255), (190, 195, 205), (240, 190, 90)
CAPS = [
    (0.0, 2.2, ["What stops your gears", "from GRINDING?"], WHITE, 72),
    (0.0, 2.2, ["Shifting 2nd to 3rd, clutch down"], ORANGE, 46),
    (2.2, 4.0, ["Every gear is ALWAYS meshed.", "3rd spins FREE on the shaft,", "too fast right now"], WHITE, 58),
    (4.0, 6.3, ["The brass ring rubs on", "3rd gear's cone: friction", "slows it to shaft speed"], ORANGE, 58),
    (6.3, 7.6, ["Speeds match: the sleeve", "slides over the dog teeth.", "3rd gear is LOCKED"], GREEN, 58),
    (7.6, 9.7, ["MYTH: shifting slides", "the gears into mesh"], RED, 66),
    (9.7, 12.3, ["TRUTH: the gears never", "slide. A sleeve locks", "the chosen gear to the shaft"], GREEN, 58),
    (12.3, 99, ["Does your gearbox grind", "into any gear?"], WHITE, 66),
]
ev = json.load(open(f"{D}/events.json")); proj = json.load(open(f"{D}/proj.json"))
T_PUSH0, T_CONE, T_SYNC_END, T_LOCK, T_REL = 2.4, 3.1, 6.3, 7.0, 7.6

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def text_box(img, y, lines, color, size=66, font=FB, alpha=175):
    f = ImageFont.truetype(font, size); d = ImageDraw.Draw(img)
    ws = [d.textbbox((0, 0), s, font=f)[2] for s in lines]
    lh = int(size * 1.18); bw = max(ws) + 70; bh = lh * len(lines) + 40; x0 = (W - bw) // 2
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle([x0, y, x0 + bw, y + bh], 26, fill=(0, 0, 0, alpha))
    img.alpha_composite(lay); d = ImageDraw.Draw(img)
    for i, s in enumerate(lines): d.text(((W - ws[i]) // 2, y + 20 + i * lh), s, font=f, fill=color)
    return y + bh
def label(img, pt, text, dx, dy, a=1.0, col=WHITE, dot=(255, 150, 50)):
    if a <= 0: return
    x, y = pt[0] * W, pt[1] * H; f = ImageFont.truetype(FX, 36)
    tx, ty = x + dx, y + dy; tw = ImageDraw.Draw(img).textbbox((0, 0), text, font=f)[2]
    bx0 = tx if dx > 0 else tx - tw - 30
    bx0 = max(30, min(W - tw - 60, bx0))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.line([x, y, min(max(tx, bx0), bx0 + tw + 30), ty + 25], fill=(255, 255, 255, int(230 * a)), width=4)
    dl.ellipse([x - 10, y - 10, x + 10, y + 10], fill=(*dot, int(255 * a)), outline=(255, 255, 255, int(255 * a)), width=3)
    dl.rounded_rectangle([bx0, ty, bx0 + tw + 30, ty + 52], 12, fill=(0, 0, 0, int(195 * a)))
    dl.text((bx0 + 15, ty + 5), text, font=f, fill=(*col, int(255 * a)))
    img.alpha_composite(lay)
def chip(img, y, text, col, a=1):
    if a <= 0: return
    f = ImageFont.truetype(FB, 38); tw = ImageDraw.Draw(img).textbbox((0, 0), text, font=f)[2]
    x0 = (W - tw - 40) // 2
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.rounded_rectangle([x0, y, x0 + tw + 40, y + 62], 31, fill=(*col, int(235 * a)))
    dl.text((x0 + 20, y + 8), text, font=f, fill=(0, 0, 0, int(255 * a)))
    img.alpha_composite(lay)
def bars(img, rel, a):     # speed comparison: 3rd gear vs mainshaft
    if a <= 0: return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay); f = ImageFont.truetype(FX, 32)
    x0, y0, bw = 90, 1330, 900
    dl.rounded_rectangle([x0 - 30, y0 - 20, x0 + bw + 30, y0 + 160], 22, fill=(0, 0, 0, int(185 * a)))
    full = bw - 330
    for i, (name, v, col) in enumerate((("3rd gear", rel, GOLD), ("Shaft (road speed)", 1.0, BLUE))):
        y = y0 + i * 70
        dl.text((x0, y + 6), name, font=f, fill=(*col, int(255 * a)))
        bx = x0 + 330; L = full * v / 1.5
        dl.rounded_rectangle([bx, y + 8, bx + full, y + 44], 10, fill=(60, 60, 65, int(200 * a)))
        dl.rounded_rectangle([bx, y + 8, bx + L, y + 44], 10, fill=(*col, int(255 * a)))
    img.alpha_composite(lay)
def fade(t, a, b, k=0.25): return max(0.0, min(1.0, (t - a) / k, (b - t) / k))

def frame(i):
    t = i / FPS; src = min(i, N - 1); pr = proj[src]; e = ev[src]
    img = Image.open(f"{D}/frames/f{src + 1:04d}.jpg").resize((W, H), Image.LANCZOS).convert("RGBA")
    if i < 6: img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, (i + 1) / 6 * 0.6 + 0.4)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([50, 140, 230, 200], 12, fill=(0, 87, 168, 255))
    d.text((70, 145), "PACAR", font=ImageFont.truetype(FB, 44), fill=WHITE)
    if 3.2 <= t < 6.6:
        badge = "SLOW MOTION"; f = ImageFont.truetype(FX, 30); tw = d.textbbox((0, 0), badge, font=f)[2]
        d.rounded_rectangle([W - tw - 90, 140, W - 50, 200], 12, fill=(255, 150, 50, 235)); d.text((W - tw - 70, 150), badge, font=f, fill=(0, 0, 0))
    if t < T_CONE: chip(img, 1560, "CLUTCH DOWN · NEUTRAL", ORANGE)
    elif t < T_SYNC_END: chip(img, 1560, "CLUTCH DOWN · SYNCHRONISING", ORANGE)
    elif t < T_REL: chip(img, 1560, "3RD GEAR LOCKED", GREEN)
    else: chip(img, 1560, "CLUTCH UP · DRIVING IN 3RD", BLUE)
    bars(img, e["rel3"], fade(t, 3.2, 7.5, 0.3))
    LBL = LABELS
    for (a0, b0, key, text, dx, dy, col) in LBL:
        label(img, pr[key], text, dx, dy, fade(t, a0, b0), col)
    y = 250 if 2.2 <= t < 7.6 else 1020
    for (a0, b0, lines, col, size) in CAPS:
        if a0 <= t < b0: y = text_box(img, y, lines, col, size, font=FX if size < 50 else FB) + 16
    if 9.7 <= t < 12.3:
        text_box(img, y, ["Grinding = the sleeve hits the dog teeth", "before speeds match: rushed shift,", "worn synchro or clutch not fully down"], GREY, 34, font=FM)
    if t >= 12.3: text_box(img, 1400, ["Follow PACAR for more"], WHITE, 50, font=FX)
    f = ImageFont.truetype(FM, 24)
    note = "Engine sound: synthetic (inline-4, 1-3-4-2 firing order). Simplified 3D model"
    tw = d.textbbox((0, 0), note, font=f)[2]
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle([(W - tw) // 2 - 14, 1864, (W + tw) // 2 + 14, 1906], 10, fill=(0, 0, 0, 170))
    img.alpha_composite(lay); ImageDraw.Draw(img).text(((W - tw) // 2, 1870), note, font=f, fill=(190, 190, 195))
    return img.convert("RGB")
LABELS = [  # (t0, t1, key, text, dx, dy, colour)
    (2.3, 3.2, "counter", "Countershaft (engine side)", -60, -220, WHITE),
    (2.4, 4.0, "sleeve", "Sliding sleeve (fork moves it)", -60, -170, (170, 200, 255)),
    (3.4, 6.3, "blocker", "Brass blocker ring", -80, -260, GOLD),
    (3.4, 6.3, "dog", "3rd gear dog teeth", 60, -150, GOLD),
    (7.7, 9.7, "gear3", "3rd gear: now locked to the shaft", 40, 80, GREEN),
]

# ---------------- sound ----------------
SR = 48000
def speed(t):
    segs = [(0, 1), (2.9, 1), (3.2, 0.22), (6.6, 0.22), (7.0, 1), (99, 1)]
    for (a, wa), (b, wb) in zip(segs, segs[1:]):
        if a <= t < b: return wa + (wb - wa) * (t - a) / (b - a)
    return 1
def rel3(t):
    i = min(int(t * FPS), N - 1); return ev[i]["rel3"]
def rpm_at(t):     # clutch down: revs fall off throttle; clutch up in 3rd: engine pulled to road speed, then accelerates
    if t < T_REL: return 4500 - 1500 * ease(t / 7.0)
    return 3105 + 600 * ease((t - T_REL) / 4.5)
def audio():
    n = int(DUR * SR); t = np.arange(n) / SR; rng = np.random.default_rng(7)
    tt = t[::48]
    def up(fn): return np.repeat(np.array([fn(x) for x in tt]), 48)[:n]
    sp = up(speed); r3 = up(rel3); rpm = up(rpm_at)
    slow = sosfilt(butter(1, 4, "low", fs=SR, output="sos"), ((t >= 3.2) & (t < 6.6)).astype(float))
    load = up(lambda x: 0.35 if x < T_REL else 0.5 + 0.4 * ease((x - T_REL) / 0.6))
    ang = np.cumsum(rpm * sp / 60 * 360) / SR          # slow motion lowers the pitch too
    def ir(res, seed, ln=0.12):
        r = np.random.default_rng(seed); m = int(ln * SR); kt = np.arange(m) / SR; y = np.zeros(m)
        for k, f in enumerate(res): y += np.sin(2 * np.pi * f * kt + r.uniform(0, 6)) * np.exp(-kt * (30 + 22 * k)) * 0.88 ** k
        y += r.standard_normal(m) * np.exp(-kt * 260) * 0.3
        return y / np.abs(y).max()
    IR = ir([90, 180, 340, 700], 3)
    pulses = np.zeros(n)
    for k in range(int(ang[-1] // 180) + 1):          # inline-4, 1-3-4-2: a firing every 180 crank degrees
        i = np.searchsorted(ang, k * 180.0)
        if i >= n: break
        pulses[i] += load[i] * (1 + rng.normal(0, 0.07))
    eng = fftconvolve(pulses, IR)[:n] * 0.6 * (1 - 0.75 * slow)
    # gear whine: 3rd gear mesh frequency (32 teeth); shaft ~38 rev/s in 3rd at ~3100 rpm. Falls as the synchro slows the gear.
    f_mesh = 38 * r3 * 32 * sp
    whine = (np.sin(2 * np.pi * np.cumsum(f_mesh) / SR) * 0.05 + np.sin(2 * np.pi * np.cumsum(2 * f_mesh) / SR) * 0.015)
    whine *= 0.6 + 0.4 * up(lambda x: 1.0 if x >= T_REL else 0.6)
    # cone friction: band noise while slipping, proportional to the speed difference
    fr = up(lambda x: 0.0 if (x < T_CONE or x > T_SYNC_END) else min(1, (x - T_CONE) / 0.1) * (rel3(x) - 1) / 0.45)
    hiss = sosfilt(butter(2, [1800, 5200], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.5 * fr
    bed = sosfilt(butter(2, [40, 140], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.35 * slow
    clicks = np.zeros(n)
    def hit(tc, freqs, amp, decay):
        i0 = int(tc * SR); m = int(0.12 * SR); kt = np.arange(m) / SR
        y = sum(np.sin(2 * np.pi * f * kt) for f in freqs) / len(freqs) + sosfilt(butter(2, [800, 6000], "band", fs=SR, output="sos"), rng.standard_normal(m)) * 0.8
        clicks[i0:i0 + m] += y * np.exp(-kt * decay) * amp
    hit(T_PUSH0, [900, 1900], 0.25, 90)        # lever leaves neutral / fork starts moving
    hit(T_CONE, [2400, 3700], 0.35, 140)       # sleeve chamfers meet the blocker teeth
    hit(T_LOCK - 0.05, [1300, 2600, 4100], 0.9, 60)   # sleeve drops over the dog teeth: the "clunk" into gear
    clutch = sosfilt(butter(2, [60, 300], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.4 * up(lambda x: max(0, 1 - abs(x - T_REL - 0.15) / 0.25))
    out = eng + whine + hiss + bed + clicks + clutch
    out = np.tanh(out / (np.abs(out).max() + 1e-9) * 1.4)
    fi = int(0.01 * SR); out[:fi] *= np.linspace(0, 1, fi); fo = int(0.8 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    out = out / np.abs(out).max() * 0.85
    st = np.stack([out, out], 1)
    with wave.open(f"{D}/synchro.wav", "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    if "preview" in sys.argv:
        for s in [float(x) for x in sys.argv[2:]]: frame(int(s * FPS)).resize((540, 960)).save(f"{D}/prev_{s}.jpg")
        sys.exit()
    if "audio" in sys.argv: audio(); sys.exit()
    audio()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", f"{D}/synchro.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(N + HOLD): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
