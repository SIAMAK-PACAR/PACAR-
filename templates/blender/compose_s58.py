import subprocess, wave, json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from scipy.signal import butter, sosfilt, fftconvolve

FPS, N, HOLD = 24, 300, 36
W, H = 1080, 1920
DUR = (N + HOLD) / FPS
OUT = "/home/claude/blender/2026-12-04-bmw-m3-s58.mp4"
sys.path.insert(0, "/home/claude/media/ENGINE_DNA/09_Scripts")
from synth_engine import ENGINES, exhaust_ir
ENG = ENGINES["INLINE_6"]
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"; FX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
WHITE, RED, GREEN, ORANGE, GREY = (255, 255, 255), (255, 70, 70), (70, 225, 120), (255, 150, 50), (190, 195, 205)
CAPS = [  # start, end, lines, color, size
    (0.0, 2.5, ["Why is BMW's straight-six", "so smooth?"], WHITE, 72),
    (0.0, 2.5, ["M3 Competition · S58 · 510 PS"], ORANGE, 52),
    (2.5, 4.4, ["S58: inline-6, 2,993 cc", "84 mm bore, 90 mm stroke"], WHITE, 60),
    (4.4, 6.5, ["Firing order 1-5-3-6-2-4:", "a power stroke every 120°"], WHITE, 60),
    (6.5, 9.2, ["Pistons move in mirror pairs", "1+6, 2+5, 3+4: their forces", "cancel out = smooth"], WHITE, 56),
    (9.2, 10.9, ["MYTH: twin-turbo means", "one small + one big turbo"], RED, 58),
    (10.9, 12.7, ["TRUTH: on the S58, two", "equal turbos: cylinders 1-3", "feed one, 4-6 the other"], GREEN, 56),
    (12.7, 14.1, ["Straight-six or V8?", "Tell us below"], WHITE, 66),
]
proj = json.load(open("/home/claude/blender/s58_flash2d.json"))

def text_box(img, y, lines, color, size=66, font=FB, alpha=170):
    f = ImageFont.truetype(font, size); d = ImageDraw.Draw(img)
    ws = [d.textbbox((0, 0), s, font=f)[2] for s in lines]
    lh = int(size * 1.18); bw = max(ws) + 70; bh = lh * len(lines) + 40; x0 = (W - bw) // 2
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle([x0, y, x0 + bw, y + bh], 26, fill=(0, 0, 0, alpha))
    img.alpha_composite(lay); d = ImageDraw.Draw(img)
    for i, s in enumerate(lines): d.text(((W - ws[i]) // 2, y + 20 + i * lh), s, font=f, fill=color)
    return y + bh

# ---------------- stylised coupe silhouette (generic, no logos) ----------------
def coupe(w=520, h=180):
    S = 4; im = Image.new("L", (w * S, h * S), 0); d = ImageDraw.Draw(im)
    pts = [(0.0, 0.58), (0.01, 0.44), (0.05, 0.38), (0.27, 0.33), (0.38, 0.14), (0.48, 0.07), (0.70, 0.07), (0.82, 0.16),
           (0.92, 0.27), (0.99, 0.30), (1.0, 0.44), (0.99, 0.62), (0.01, 0.62)]   # generic 4-door sedan
    d.polygon([(x * w * S, y * h * S) for x, y in pts], fill=255)
    WX, WR, WY = (0.18, 0.81), 0.08 * w, 0.62 * h
    for cx in WX:
        rr = WR + 7; d.ellipse([(cx * w - rr) * S, (WY - rr) * S, (cx * w + rr) * S, (WY + rr) * S], fill=0)
    m = im.resize((w, h), Image.LANCZOS)
    col = Image.new("RGBA", (w, h), (215, 220, 230, 255)); col.putalpha(m)
    glass = Image.new("L", (w * S, h * S), 0); dg = ImageDraw.Draw(glass)
    dg.polygon([(x * w * S, y * h * S) for x, y in [(0.40, 0.30), (0.49, 0.115), (0.69, 0.11), (0.80, 0.17), (0.86, 0.30)]], fill=255)
    gl = Image.new("RGBA", (w, h), (40, 70, 110, 255)); gl.putalpha(glass.resize((w, h), Image.LANCZOS))
    col.alpha_composite(gl)
    for cx in WX:
        wl = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dw = ImageDraw.Draw(wl); r = WR
        dw.ellipse([cx * w - r, WY - r, cx * w + r, WY + r], fill=(25, 25, 28, 255), outline=(160, 165, 175, 255), width=4)
        dw.ellipse([cx * w - r * 0.55, WY - r * 0.55, cx * w + r * 0.55, WY + r * 0.55], outline=(160, 165, 175, 255), width=3)
        col.alpha_composite(wl)
    return col
CAR = coupe()

def panel(img):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([40, 1545, W - 40, 1870], 28, fill=(8, 10, 14, 215), outline=(255, 150, 50, 160), width=3)
    img.alpha_composite(lay)
    img.alpha_composite(CAR, ((W - CAR.width) // 2, 1552))
    d = ImageDraw.Draw(img)
    for txt, y, f, col in (("BMW M3 COMPETITION G80  ·  S58", 1742, ImageFont.truetype(FB, 44), WHITE),
                           ("twin-turbo inline-6 · 2,993 cc · 510 PS · 650 Nm", 1797, ImageFont.truetype(FM, 32), GREY)):
        tw = d.textbbox((0, 0), txt, font=f)[2]; d.text(((W - tw) // 2, y), txt, font=f, fill=col)
    f = ImageFont.truetype(FM, 24); txt = "Engine sound: synthetic (inline-6, 1-5-3-6-2-4 firing order)"
    tw = d.textbbox((0, 0), txt, font=f)[2]; d.text(((W - tw) // 2, 1880), txt, font=f, fill=(170, 170, 175))

# ---------------- rpm curve for sound + tachometer ----------------
def rpm_at(t):
    if t < 1.0: return 250.0
    if t < 1.3: return 250 + (1600 - 250) * (t - 1.0) / 0.3
    if t < 6.5: return 700 + (1600 - 700) * math.exp(-(t - 1.3) * 2.2)
    if t < 8.3: return 750 + (7000 - 750) * ((t - 6.5) / 1.8) ** 1.25
    if t < 8.6: return 7000
    if t < 9.6: return 1500 + 5500 * math.exp(-(t - 8.6) * 3.5)
    if t < 12.7: return 2500
    return 2500 + (800 - 2500) * min(1, (t - 12.7) / 0.6)

def tach(img, t):
    if not (6.3 <= t < 9.8): return
    a = min(1, (t - 6.3) / 0.2, (9.8 - t) / 0.2)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx, cy, r = W // 2, 1290, 170
    d.ellipse([cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18], fill=(5, 6, 9, int(200 * a)))
    def ang(rpm): return math.radians(135 + 270 * rpm / 8000)
    d.arc([cx - r, cy - r, cx + r, cy + r], 135, 135 + 270 * 7200 / 8000, fill=(200, 205, 215, int(255 * a)), width=8)
    d.arc([cx - r, cy - r, cx + r, cy + r], 135 + 270 * 7200 / 8000, 405, fill=(255, 60, 60, int(255 * a)), width=8)
    fs = ImageFont.truetype(FX, 26)
    for k in range(0, 9):
        th = ang(k * 1000); x1, y1 = cx + (r - 14) * math.cos(th), cy + (r - 14) * math.sin(th)
        x2, y2 = cx + (r - 34) * math.cos(th), cy + (r - 34) * math.sin(th)
        d.line([x1, y1, x2, y2], fill=(230, 230, 235, int(255 * a)), width=4)
        lx, ly = cx + (r - 58) * math.cos(th), cy + (r - 58) * math.sin(th)
        if 0 < k < 8: d.text((lx - 8, ly - 14), str(k), font=fs, fill=(230, 230, 235, int(255 * a)))
    rpm = rpm_at(t); th = ang(rpm)
    d.line([cx, cy, cx + (r - 20) * math.cos(th), cy + (r - 20) * math.sin(th)], fill=(255, 120, 40, int(255 * a)), width=7)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(255, 120, 40, int(255 * a)))
    f = ImageFont.truetype(FB, 40); s = f"{int(round(rpm, -1)):,} rpm"; tw = d.textbbox((0, 0), s, font=f)[2]
    d.text((cx - tw // 2, cy + 62), s, font=f, fill=(255, 255, 255, int(255 * a)))
    f2 = ImageFont.truetype(FM, 22); s2 = "x1000"; d.text((cx - 28, cy - 70), s2, font=f2, fill=(180, 180, 185, int(255 * a)))
    img.alpha_composite(lay)

def glow(img, i):
    src = min(i, N - 1); row = proj[src]
    lay = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); any_ = False
    for c, (u, v, lv) in row.items():
        if c == 'turbo' or lv < 0.03: continue
        any_ = True; x, y = u * W / 4, v * H / 4; rr = 18 + 10 * lv
        for k in range(6, 0, -1):
            rk = rr * k / 6; al = int(255 * lv * (1 - k / 7) ** 1.4)
            d.ellipse([x - rk, y - rk, x + rk, y + rk], fill=(255, 140 + 15 * (6 - k), 60 + 25 * (6 - k), al))
    if not any_: return
    lay = lay.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
    base = img.convert("RGB"); add = Image.new("RGB", (W, H)); add.paste(lay.convert("RGB"), mask=lay.split()[3])
    img.paste(ImageChops.add(base, add).convert("RGBA"))

def cyl_labels(img, t, i):
    if not (2.6 <= t < 6.5): return
    row = proj[min(i, N - 1)]; d = ImageDraw.Draw(img); f = ImageFont.truetype(FB, 40)
    for c, (u, v, lv) in row.items():
        if c == 'turbo' or lv < 0.25: continue
        x, y = u * W, v * H - 75
        d.ellipse([x - 34, y - 34, x + 34, y + 34], fill=(255, 120, 30, 235), outline=WHITE, width=3)
        tw = d.textbbox((0, 0), c, font=f)[2]; d.text((x - tw / 2, y - 25), c, font=f, fill=WHITE)

def badge(img, t):
    d = ImageDraw.Draw(img); f = ImageFont.truetype(FX, 30)
    s = None
    if 2.6 <= t < 6.5: s = "SLOW MOTION"
    elif 6.6 <= t < 8.6: s = "FULL THROTTLE · BOOST"
    if s:
        tw = d.textbbox((0, 0), s, font=f)[2]
        d.rounded_rectangle([W - tw - 90, 140, W - 50, 200], 12, fill=(255, 150, 50, 230)); d.text((W - tw - 70, 150), s, font=f, fill=(0, 0, 0))

def frame(i):
    t = i / FPS; src = min(i, N - 1) + 1
    img = Image.open(f"/home/claude/blender/frames/f{src:04d}.jpg").resize((W, H), Image.LANCZOS).convert("RGBA")
    if i < 8: img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, (i + 1) / 8 * 0.6 + 0.4)
    glow(img, i)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([50, 140, 230, 200], 12, fill=(0, 87, 168, 255))
    d.text((70, 145), "PACAR", font=ImageFont.truetype(FB, 44), fill=WHITE)
    badge(img, t)
    y = 260
    for (a, b, lines, col, size) in CAPS:
        if a <= t < b: y = text_box(img, y, lines, col, size) + 18
    if t >= 12.7: text_box(img, 1380, ["Follow PACAR for more"], WHITE, 50, font=FX)
    cyl_labels(img, t, i); tach(img, t); panel(img)
    if 6.5 <= t < 9.6:
        f = ImageFont.truetype(FM, 24); ImageDraw.Draw(img).text((60, 1500), "animation slowed for clarity", font=f, fill=(170, 170, 175))
    return img.convert("RGB")

# ---------------- sound ----------------
SR = 48000
def boostv(t):
    if t < 1.0: return 0.0
    if t < 6.5: return 0.1
    if t < 8.4: return 0.1 + 0.9 * ((t - 6.5) / 1.9) ** 1.5
    if t < 8.6: return 1.0
    return 0.2 + 0.8 * math.exp(-(t - 8.6) * 2.5)
def audio():
    n = int(DUR * SR); t = np.arange(n) / SR; rng = np.random.default_rng(7)
    rpm = np.array([rpm_at(x) for x in t[::48]]); rpm = np.repeat(rpm, 48)[:n]
    ang = np.cumsum(rpm / 60 * 360) / SR
    load = np.where((t > 6.5) & (t < 8.6), 1.0, np.where(t < 1.3, 0.6, 0.25))
    bst = np.repeat(np.array([boostv(x) for x in t[::48]]), 48)[:n]
    def ir(res, seed, bright=0.6, decay=1.0):
        r = np.random.default_rng(seed); m = int(0.12 * SR); tt = np.arange(m) / SR; y = np.zeros(m)
        for k, f in enumerate(res): y += np.sin(2 * np.pi * f * tt + r.uniform(0, 6)) * np.exp(-tt * (30 + 22 * k) / decay) * 0.88 ** k
        y += r.standard_normal(m) * np.exp(-tt * 260) * 0.25 * bright
        return y / np.abs(y).max()
    IR = exhaust_ir(ENG, np.random.default_rng(3), "L")   # synth_engine.py INLINE_6 exhaust response
    pulses = np.zeros(n)
    for k in range(0, int(ang[-1] // 120) + 1):   # 6 cylinders: a firing pulse every 120 crank degrees
        i = np.searchsorted(ang, k * 120.0)
        if i >= n: break
        tt = t[i]
        if tt < 1.0 or (2.5 <= tt < 6.5): continue
        pulses[i] += (0.35 + 0.65 * load[i]) * (1 + rng.normal(0, 0.06))
    eng = fftconvolve(pulses, IR)[:n]
    # a turbo muffles the exhaust a little: gentle low-pass on the engine pulses
    eng = sosfilt(butter(2, 3200, "low", fs=SR, output="sos"), eng)
    crank = (t < 1.05)
    whine = (np.sin(2 * np.pi * 420 * t) * 0.5 + np.sin(2 * np.pi * 840 * t) * 0.25) * 0.08 * crank
    chug = np.zeros(n)
    for tc in np.arange(0.05, 1.0, 1 / 8.3): chug[int(tc * SR)] += 0.5
    chug = fftconvolve(chug, ir([60, 120, 240], 5, 0.2, 1.4))[:n] * 0.5
    bed = sosfilt(butter(2, [40, 160], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.25
    bed *= np.clip(np.minimum((t - 2.4) / 0.3, (6.6 - t) / 0.2), 0, 1)
    thumps = np.zeros(n)
    for kk in range(6): thumps[int((3.0 + kk * 2 / 3) * SR)] += 1.6   # slow-mo firing 1-5-3-6-2-4 every 120 deg (0.667 s)
    thumps = fftconvolve(thumps, ir([50, 100, 200, 400], 9, 0.6, 3.0))[:n]
    intake = sosfilt(butter(2, [300, 2400], "band", fs=SR, output="sos"), rng.standard_normal(n)) * (0.02 + 0.08 * load) * (rpm / 6500)
    # turbo whistle: compressor tone rises with shaft speed (sound design)
    wf = 2500 + 5500 * bst; wph = np.cumsum(wf) / SR * 2 * np.pi
    whistle = np.sin(wph) * 0.035 * bst ** 1.5
    # recirculation (diverter) valve whoosh when the throttle closes at 8.6 s
    wh = sosfilt(butter(2, [900, 5000], "band", fs=SR, output="sos"), rng.standard_normal(n))
    env = np.where(t >= 8.6, np.exp(-(t - 8.6) * 6.0), 0) * np.clip((t - 8.6) / 0.03, 0, 1)
    whoosh = wh * env * 0.22
    slow = (t >= 2.5) & (t < 6.5)
    duck = np.ones(n); duck[(t >= 2.45) & (t < 6.55)] = 0.0
    out = eng * 0.8 * duck + whine + chug + bed + thumps * 0.9 + intake * ~slow + whistle * ~slow + whoosh
    out = np.tanh(out / (np.abs(out).max() + 1e-9) * 1.7)
    fi = int(0.02 * SR); out[:fi] *= np.linspace(0, 1, fi); fo = int(0.7 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    out = out / np.abs(out).max() * 0.8
    st = np.stack([out, out], 1)
    with wave.open("/home/claude/blender/s58.wav", "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    if "preview" in sys.argv:
        for s in [float(x) for x in sys.argv[2:]]:
            frame(int(s * FPS)).resize((540, 960)).save(f"/home/claude/blender/prev_{s}.jpg")
        sys.exit()
    audio()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", "/home/claude/blender/s58.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(N + HOLD): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
