"""PACAR compose: why brakes squeal (2026-12-03). Upscale, captions, labels, sound design, mux."""
import subprocess, wave, json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt

D = "/home/claude/blender/squeal"
FPS, N, HOLD = 24, 300, 36
W, H = 1080, 1920
DUR = (N + HOLD) / FPS
OUT = f"{D}/2026-12-03-brakes-squealing.mp4"
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"; FX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
WHITE, RED, GREEN, ORANGE, BLUE, GREY, GOLD = (255, 255, 255), (255, 70, 70), (70, 225, 120), (255, 150, 50), (90, 170, 255), (190, 195, 205), (240, 190, 90)
T_CLAMP, T_REL, T_WEAR0, T_WEAR1 = 1.8, 5.3, 5.6, 7.6
CAPS = [
    (0.0, 1.9, ["Why do brakes", "SQUEAL?"], WHITE, 88),
    (0.0, 1.9, ["Disc spins, caliper stays fixed"], ORANGE, 44),
    (1.9, 3.7, ["Pads clamp the disc.", "Friction makes them grip", "and slip, again and again"], WHITE, 56),
    (3.7, 5.5, ["Pad and disc start to", "vibrate and RING like a bell"], ORANGE, 56),
    (5.5, 7.6, ["Thousands of km later...", "the pad wears thin"], WHITE, 58),
    (7.6, 9.8, ["At about 2 mm left, a steel", "tab SCRAPES the disc", "on purpose"], ORANGE, 56),
    (9.8, 11.1, ["MYTH: squealing brakes", "are always failing"], RED, 64),
    (11.1, 12.6, ["TRUTH: often it's just", "vibration or morning damp.", "Wear-tab squeal = new pads"], GREEN, 56),
    (12.6, 99, ["Do your brakes squeal", "in the morning?"], WHITE, 66),
]
SMALL = [(3.7, 5.5, ["Squeal = brake noise above 1,000 Hz"]),
         (7.6, 9.8, ["That warning squeal means: replace the pads"]),
         (11.1, 12.6, ["Shims + grease on the pad backs help stop it"])]
LABELS = [  # (t0, t1, key, text, dx, dy, colour)
    (2.9, 3.8, "cal", "Caliper: FIXED, never turns", -40, -150, WHITE),
    (2.9, 5.3, "pad", "Brake pad (friction material)", -60, 170, GOLD),
    (3.8, 5.4, "shim", "Anti-squeal shim", -60, -120, (200, 215, 235)),
    (7.5, 9.8, "tab", "Wear indicator tab", 40, 170, ORANGE),
]
ev = json.load(open(f"{D}/events.json")); proj = json.load(open(f"{D}/proj.json"))

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def fade(t, a, b, k=0.25): return max(0.0, min(1.0, (t - a) / k, (b - t) / k))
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
def rings(img, pt, t, strength, col, period=0.32):
    """sound-wave rings (graphic) spreading from the noise source."""
    if strength <= 0.02: return
    x, y = pt[0] * W, pt[1] * H
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    for k in range(4):
        ph = ((t / period) + k / 4) % 1.0
        r = 30 + 330 * ph; a = int(200 * strength * (1 - ph))
        dl.ellipse([x - r, y - r, x + r, y + r], outline=(*col, a), width=6)
    img.alpha_composite(lay)
def gauge(img, mm, a):
    if a <= 0: return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay); f = ImageFont.truetype(FX, 34)
    x0, y0, bw = 120, 1380, 840
    dl.rounded_rectangle([x0 - 30, y0 - 20, x0 + bw + 30, y0 + 110], 22, fill=(0, 0, 0, int(190 * a)))
    dl.text((x0, y0 - 4), f"Pad left: {mm:4.1f} mm", font=f, fill=(*GOLD, int(255 * a)))
    bx = x0; by = y0 + 50; full = bw
    col = GREEN if mm > 6 else (ORANGE if mm > 3 else RED)
    dl.rounded_rectangle([bx, by, bx + full, by + 34], 10, fill=(60, 60, 65, int(200 * a)))
    dl.rounded_rectangle([bx, by, bx + max(20, full * mm / 11.0), by + 34], 10, fill=(*col, int(255 * a)))
    img.alpha_composite(lay)

def frame(i):
    t = i / FPS; src = min(i, N - 1); pr = proj[src]; e = ev[src]
    img = Image.open(f"{D}/frames/f{src + 1:04d}.jpg").resize((W, H), Image.LANCZOS).convert("RGBA")
    if i < 6: img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, (i + 1) / 6 * 0.6 + 0.4)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([50, 140, 230, 200], 12, fill=(0, 87, 168, 255))
    d.text((70, 145), "PACAR", font=ImageFont.truetype(FB, 44), fill=WHITE)
    badge = "SLOW MOTION" if 2.3 <= t < 5.4 else ("TIME-LAPSE" if T_WEAR0 <= t < T_WEAR1 else None)
    if badge:
        f = ImageFont.truetype(FX, 30); tw = d.textbbox((0, 0), badge, font=f)[2]
        d.rounded_rectangle([W - tw - 90, 140, W - 50, 200], 12, fill=(255, 150, 50, 235)); d.text((W - tw - 70, 150), badge, font=f, fill=(0, 0, 0))
    sq = squeal_env(t)
    rings(img, pr["contact"], t, sq, ORANGE, 0.3)
    rings(img, pr["tab"], t, e["scrape"] * (1 - ease((t - 12.4) / 0.6)), RED, 0.22)
    if t < T_CLAMP: chip(img, 1560, "DRIVING", BLUE)
    elif t < T_REL: chip(img, 1560, "BRAKING", ORANGE)
    elif t < T_WEAR0: chip(img, 1560, "BRAKES OFF", BLUE)
    elif t < T_WEAR1: chip(img, 1560, "TIME-LAPSE: PAD WEAR", GOLD)
    else: chip(img, 1560, "TAB TOUCHING THE DISC", RED)
    gauge(img, e["th_mm"], fade(t, 5.5, 9.8, 0.3))
    for (a0, b0, key, text, dx, dy, col) in LABELS:
        pt = pr[key] if key != "pad" else [pr[key][0] + 0.04, pr[key][1] + 0.06]
        label(img, pt, text, dx, dy, fade(t, a0, b0), col)
    y = 250 if 1.9 <= t < 12.6 else 900
    for (a0, b0, lines, col, size) in CAPS:
        if a0 <= t < b0: y = text_box(img, y, lines, col, size, font=FX if size < 50 else FB) + 16
    for (a0, b0, lines) in SMALL:
        if a0 <= t < b0: y = text_box(img, y, lines, GREY, 34, font=FM) + 16
    if t >= 12.6: text_box(img, y + 20, ["Follow PACAR for more"], WHITE, 50, font=FX)
    f = ImageFont.truetype(FM, 24)
    note = "Sound: sound design, not a recording. Simplified 3D model"
    tw = d.textbbox((0, 0), note, font=f)[2]
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle([(W - tw) // 2 - 14, 1864, (W + tw) // 2 + 14, 1906], 10, fill=(0, 0, 0, 170))
    img.alpha_composite(lay); ImageDraw.Draw(img).text(((W - tw) // 2, 1870), note, font=f, fill=(190, 190, 195))
    return img.convert("RGB")

def squeal_env(t):      # friction-induced squeal: builds after the clamp, stops on release
    return ease((t - 2.2) / 0.8) * (1 - ease((t - T_REL) / 0.15))

# ---------------- sound ----------------
SR = 48000
def audio():
    n = int(DUR * SR); t = np.arange(n) / SR; rng = np.random.default_rng(11)
    tt = t[::48]
    def up(fn): return np.repeat(np.array([fn(x) for x in tt]), 48)[:n]
    def ev_at(key):
        return lambda x: ev[min(int(x * FPS), N - 1)][key]
    noise = rng.standard_normal(n)
    # rolling: tyre/road rumble, louder while moving at speed
    roll_lvl = up(lambda x: 0.55 if x < T_CLAMP else (0.55 - 0.3 * ease((x - T_CLAMP) / 3.4) if x < T_REL else 0.4))
    roll = sosfilt(butter(2, [45, 380], "band", fs=SR, output="sos"), noise) * 0.9 * roll_lvl
    wind = sosfilt(butter(2, [300, 1400], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.12 * roll_lvl
    # pad contact: soft thunk + friction hiss while braking
    clamp = up(lambda x: ease((x - T_CLAMP) / 0.3) * (1 - ease((x - T_REL) / 0.2)))
    hiss = sosfilt(butter(2, [700, 3200], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.22 * clamp
    thunk = np.zeros(n); m = int(0.15 * SR); kt = np.arange(m) / SR; i0 = int(T_CLAMP * SR)
    thunk[i0:i0 + m] = (np.sin(2 * np.pi * 140 * kt) + 0.5 * np.sin(2 * np.pi * 420 * kt)) * np.exp(-kt * 38) * 0.5
    # squeal: friction-excited ring at ~3.2 kHz (+ harmonics), slight wander and beating
    env = up(squeal_env)
    f0 = 3200 * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) + 0.003 * np.sin(2 * np.pi * 1.3 * t))
    ph = 2 * np.pi * np.cumsum(f0) / SR
    am = 0.75 + 0.25 * np.sin(2 * np.pi * 7.0 * t + 0.6 * np.sin(2 * np.pi * 0.9 * t))
    squeal = (np.sin(ph) + 0.35 * np.sin(2 * ph + 0.4) + 0.12 * np.sin(3 * ph)) * am * env * 0.32
    # time-lapse riser (whoosh) during pad wear
    rise = up(lambda x: max(0.0, math.sin(math.pi * (x - T_WEAR0) / (T_WEAR1 - T_WEAR0))) if T_WEAR0 <= x < T_WEAR1 else 0.0)
    whoosh = sosfilt(butter(2, [500, 5000], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.25 * rise
    # wear-tab scrape: thin steel on the rotating disc -> high metallic squeal, pulsing once per wheel turn
    scr = up(ev_at("scrape")) * up(lambda x: 1 - 0.6 * ease((x - 12.4) / 1.2))
    wheel = 0.6 + 0.4 * np.clip(np.sin(2 * np.pi * 6.0 * t), 0, 1)
    f1 = 6100 * (1 + 0.006 * np.sin(2 * np.pi * 6.0 * t))
    p1 = 2 * np.pi * np.cumsum(f1) / SR
    grit = sosfilt(butter(2, [3500, 9000], "band", fs=SR, output="sos"), rng.standard_normal(n))
    scrape = (np.sin(p1) * 0.22 + 0.06 * np.sin(1.5 * p1) + grit * 0.18) * wheel * scr
    out = roll + wind + hiss + thunk + squeal + whoosh + scrape
    out = np.tanh(out / (np.abs(out).max() + 1e-9) * 1.3)
    fi = int(0.01 * SR); out[:fi] *= np.linspace(0, 1, fi); fo = int(0.8 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    out = out / np.abs(out).max() * 0.8
    st = np.stack([out, out], 1)
    with wave.open(f"{D}/squeal.wav", "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    if "preview" in sys.argv:
        for s in [float(x) for x in sys.argv[2:]]: frame(int(s * FPS)).resize((540, 960)).save(f"{D}/prev_{s}.jpg")
        sys.exit()
    audio()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", f"{D}/squeal.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(N + HOLD): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
