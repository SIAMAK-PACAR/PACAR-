import subprocess, wave, json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt, fftconvolve

D = "/home/claude/blender/fan"
FPS, N, HOLD = 24, 300, 36
W, H = 1080, 1920
DUR = (N + HOLD) / FPS
OUT = f"{D}/2026-11-30-radiator-fan.mp4"
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"; FX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
WHITE, RED, GREEN, ORANGE, BLUE, GREY = (255, 255, 255), (255, 70, 70), (70, 225, 120), (255, 150, 50), (90, 170, 255), (190, 195, 205)
CAPS = [
    (0.0, 2.2, ["Why does your radiator", "fan roar in traffic?"], WHITE, 70),
    (0.0, 2.2, ["Watch the air"], ORANGE, 48),
    (2.2, 4.5, ["Stopped = no air flowing", "through the radiator.", "The fan PULLS it through"], WHITE, 60),
    (4.5, 6.6, ["Cool air in, hot air out:", "the air carries the heat", "away from the coolant"], ORANGE, 58),
    (6.6, 8.3, ["Driving: ram air does the job,", "so the fan often switches off"], BLUE, 54),
    (8.3, 9.9, ["MYTH: fan running after", "you park = broken"], RED, 66),
    (9.9, 12.3, ["TRUTH: on many cars it's", "normal after-run, cooling", "the hot engine"], GREEN, 58),
    (12.3, 99, ["Does your fan run", "after you park?"], WHITE, 68),
]
proj = json.load(open(f"{D}/proj.json"))

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def fan_cmd(t):
    if t < 0.6: return 0
    if t < 1.4: return ease((t - 0.6) / 0.8)
    if t < 6.8: return 1
    if t < 7.8: return 1 - ease((t - 6.8) / 1.0)
    if t < 8.5: return 0
    if t < 9.3: return ease((t - 8.5) / 0.8)
    return 1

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

def chip(img, y, text, col, a):
    if a <= 0: return
    f = ImageFont.truetype(FB, 38); tw = ImageDraw.Draw(img).textbbox((0, 0), text, font=f)[2]
    x0 = (W - tw - 40) // 2
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.rounded_rectangle([x0, y, x0 + tw + 40, y + 62], 31, fill=(*col, int(235 * a)))
    dl.text((x0 + 20, y + 8), text, font=f, fill=(0, 0, 0, int(255 * a)))
    img.alpha_composite(lay)

def fade(t, a, b, k=0.25): return max(0.0, min(1.0, (t - a) / k, (b - t) / k))

def frame(i):
    t = i / FPS; src = min(i, N - 1); pr = proj[src]
    img = Image.open(f"{D}/frames/f{src + 1:04d}.jpg").resize((W, H), Image.LANCZOS).convert("RGBA")
    if i < 6: img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, (i + 1) / 6 * 0.6 + 0.4)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([50, 140, 230, 200], 12, fill=(0, 87, 168, 255))
    d.text((70, 145), "PACAR", font=ImageFont.truetype(FB, 44), fill=WHITE)
    badge = "SLOW MOTION" if 4.5 <= t < 6.6 else None
    if badge:
        f = ImageFont.truetype(FX, 30); tw = d.textbbox((0, 0), badge, font=f)[2]
        d.rounded_rectangle([W - tw - 90, 140, W - 50, 200], 12, fill=(255, 150, 50, 235)); d.text((W - tw - 70, 150), badge, font=f, fill=(0, 0, 0))
    # state chip (bottom area)
    if t < 6.6: chip(img, 1560, "STOPPED IN TRAFFIC · FAN " + ("ON" if fan_cmd(t) > 0.05 else "OFF"), ORANGE, 1)
    elif t < 8.3: chip(img, 1560, "DRIVING · FAN " + ("ON" if fan_cmd(t) > 0.05 else "OFF"), BLUE, 1)
    elif t < 12.3: chip(img, 1560, "ENGINE OFF · FAN " + ("ON" if fan_cmd(t) > 0.05 else "OFF"), GREEN, 1)
    a = fade(t, 2.3, 4.5)
    label(img, pr["fan"], "Electric fan (puller)", -40, 300, a)
    label(img, pr["radiator"], "Radiator behind the shroud", 30, 220, a)
    label(img, pr["hot"], "Hot coolant in", 60, 40, a, ORANGE)
    a = fade(t, 4.7, 6.6)
    label(img, pr["cold"], "Cooled coolant out", 40, 200, a, BLUE, (90, 170, 255))
    label(img, pr["grille"], "Ram air in", -30, 260, fade(t, 6.9, 8.3), BLUE, (90, 170, 255))
    y = 250
    for (a0, b0, lines, col, size) in CAPS:
        if a0 <= t < b0: y = text_box(img, y, lines, col, size, font=FX if size < 50 else FB) + 16
    if 9.9 <= t < 12.3: text_box(img, y, ["Fan never comes on and the gauge climbs?", "Check fuse, relay and temp sensor"], GREY, 34, font=FM)
    if t >= 12.3: text_box(img, 1400, ["Follow PACAR for more"], WHITE, 50, font=FX)
    f = ImageFont.truetype(FM, 25)
    note = "Engine sound: synthetic (inline-4, 1-3-4-2 firing order). Simplified 3D model"
    tw = d.textbbox((0, 0), note, font=f)[2]; ImageDraw.Draw(img).text(((W - tw) // 2, 1870), note, font=f, fill=(165, 165, 170))
    return img.convert("RGB")

# ---------------- sound: synthetic I4 idle/drive + shutdown, relay clicks, electric fan, wind ----------------
SR = 48000
def rpm_at(t):
    if t < 6.6: return 820
    if t < 7.2: return 820 + 1700 * ease((t - 6.6) / 0.6)
    if t < 7.9: return 2520
    if t < 8.3: return 2520 - 1700 * ease((t - 7.9) / 0.4)
    if t < 8.6: return 820 * (1 - (t - 8.3) / 0.3)    # key off: engine runs down
    return 0
def audio():
    n = int(DUR * SR); t = np.arange(n) / SR; rng = np.random.default_rng(5)
    tt = t[::48]
    rpm = np.repeat(np.array([rpm_at(x) for x in tt]), 48)[:n]
    fc = np.repeat(np.array([fan_cmd(x) for x in tt]), 48)[:n]
    drv = np.repeat(np.array([ease((x - 6.6) / 0.6) * (1 - ease((x - 7.9) / 0.5)) for x in tt]), 48)[:n]
    slow = sosfilt(butter(1, 4, "low", fs=SR, output="sos"), ((t >= 4.5) & (t < 6.6)).astype(float))
    ang = np.cumsum(rpm / 60 * 360) / SR
    def ir(res, seed, ln=0.12):
        r = np.random.default_rng(seed); m = int(ln * SR); kt = np.arange(m) / SR; y = np.zeros(m)
        for k, f in enumerate(res): y += np.sin(2 * np.pi * f * kt + r.uniform(0, 6)) * np.exp(-kt * (30 + 22 * k)) * 0.88 ** k
        y += r.standard_normal(m) * np.exp(-kt * 260) * 0.3
        return y / np.abs(y).max()
    IR = ir([80, 165, 310, 650], 3)
    pulses = np.zeros(n)
    for k in range(int(ang[-1] // 180) + 1):     # inline-4 (1-3-4-2): one firing every 180 crank degrees
        i = np.searchsorted(ang, k * 180.0)
        if i >= n: break
        if t[i] > 8.35: break
        pulses[i] += (0.45 + 0.4 * drv[i]) * (1 + rng.normal(0, 0.07))
    eng = fftconvolve(pulses, IR)[:n] * 0.55 * (1 - 0.8 * slow)
    # electric fan: broadband air rush + blade-pass tone (7 blades at ~2000 rpm ~ 233 Hz) + motor whine; follows motor speed
    fs = sosfilt(butter(1, 1.5, "low", fs=SR, output="sos"), fc)
    rush = sosfilt(butter(2, [300, 2500], "band", fs=SR, output="sos"), rng.standard_normal(n))
    bpf = np.sin(2 * np.pi * np.cumsum(233 * fs) / SR) * 0.12 + np.sin(2 * np.pi * np.cumsum(466 * fs) / SR) * 0.04
    whine = np.sin(2 * np.pi * np.cumsum(1400 * fs) / SR) * 0.012
    fan = (rush * 0.6 + bpf + whine) * fs ** 1.5 * (1 - 0.55 * slow)
    wind = sosfilt(butter(2, [80, 900], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.9 * drv \
        + sosfilt(butter(2, [30, 120], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 1.4 * drv
    bed = sosfilt(butter(2, [40, 160], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.35 * slow
    clicks = np.zeros(n)
    for tc in (0.6, 8.5):          # fan relay clicks
        i0 = int(tc * SR); m = int(0.04 * SR); kt = np.arange(m) / SR
        clicks[i0:i0 + m] += (sosfilt(butter(2, [1500, 6000], "band", fs=SR, output="sos"), rng.standard_normal(m)) * 1.5 +
                              np.sin(2 * np.pi * 2300 * kt)) * np.exp(-kt * 180)
    tick = np.zeros(n)              # hot metal ticking after shutdown
    for tc in (9.4, 10.6, 11.5):
        i0 = int(tc * SR); m = int(0.03 * SR); kt = np.arange(m) / SR
        tick[i0:i0 + m] += np.sin(2 * np.pi * 3100 * kt) * np.exp(-kt * 250) * 0.25
    out = eng + fan + wind * 0.35 + bed + clicks * 0.5 + tick
    out = np.tanh(out / (np.abs(out).max() + 1e-9) * 1.4)
    fi = int(0.01 * SR); out[:fi] *= np.linspace(0, 1, fi); fo = int(0.8 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    out = out / np.abs(out).max() * 0.85
    st = np.stack([out, out], 1)
    with wave.open(f"{D}/fan.wav", "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    if "preview" in sys.argv:
        for s in [float(x) for x in sys.argv[2:]]: frame(int(s * FPS)).resize((540, 960)).save(f"{D}/prev_{s}.jpg")
        sys.exit()
    if "audio" in sys.argv: audio(); sys.exit()
    audio()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", f"{D}/fan.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(N + HOLD): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
