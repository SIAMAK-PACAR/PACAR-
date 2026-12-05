import subprocess, wave, json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt
sys.path.insert(0, "/home/claude/media/templates/music")
import pacar_music as pm

D = "/home/claude/blender/straightpipe"
FPS, N, HOLD = 24, 312, 24
W, H = 1080, 1920
DUR = (N + HOLD) / FPS
OUT = f"{D}/2026-12-06-straight-pipe-backpressure.mp4"
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"; FX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
WHITE, RED, GREEN, ORANGE, GREY, PURPLE = (255, 255, 255), (255, 70, 70), (70, 225, 120), (255, 150, 50), (190, 195, 205), (190, 140, 255)
CAPS = [  # start, end, lines, color, size
    (0.0, 2.2, ["Does your engine", "NEED backpressure?"], WHITE, 72),
    (0.0, 2.2, ["Same engine. Two exhausts."], ORANGE, 48),
    (2.2, 5.0, ["TOP: stock-size pipe", "BOTTOM: oversized straight pipe"], WHITE, 54),
    (5.0, 6.8, ["Same gas, BIGGER pipe", "= SLOWER gas"], WHITE, 64),
    (6.8, 8.6, ["Fast gas helps pull the", "cylinder empty (scavenging)"], ORANGE, 56),
    (8.6, 10.1, ["MYTH: engines", "NEED backpressure"], RED, 68),
    (10.1, 11.7, ["TRUTH: backpressure adds", "no power. Gas SPEED does."], GREEN, 56),
    (11.7, 13.0, ["Too big a pipe can cost", "low-rpm torque. No cat =", "illegal on the road."], WHITE, 54),
    (13.0, 99, ["Straight pipe or stock?", "Tell us below"], WHITE, 64),
]
P = json.load(open(f"{D}/proj.json")); proj = P["proj"]; PULSE = P["pulse"]

def text_box(img, y, lines, color, size=66, font=FB, alpha=180):
    f = ImageFont.truetype(font, size); d = ImageDraw.Draw(img)
    ws = [d.textbbox((0, 0), s, font=f)[2] for s in lines]
    lh = int(size * 1.18); bw = max(ws) + 70; bh = lh * len(lines) + 40; x0 = (W - bw) // 2
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle([x0, y, x0 + bw, y + bh], 26, fill=(10, 4, 18, alpha))
    img.alpha_composite(lay); d = ImageDraw.Draw(img)
    for i, s in enumerate(lines): d.text(((W - ws[i]) // 2, y + 20 + i * lh), s, font=f, fill=color)
    return y + bh

def label(img, pt, text, dx, dy, a=1.0, col=WHITE, dot=(255, 150, 50)):
    x, y = pt[0] * W, pt[1] * H; d = ImageDraw.Draw(img); f = ImageFont.truetype(FX, 34)
    tx, ty = x + dx, y + dy; tw = d.textbbox((0, 0), text, font=f)[2]
    bx0 = min(max(tx if dx > 0 else tx - tw - 30, 20), W - tw - 50)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.line([x, y, tx, ty + 24], fill=(255, 255, 255, int(230 * a)), width=4)
    dl.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(*dot, int(255 * a)), outline=(255, 255, 255, int(255 * a)), width=3)
    dl.rounded_rectangle([bx0, ty, bx0 + tw + 30, ty + 50], 12, fill=(10, 4, 18, int(200 * a)))
    dl.text((bx0 + 15, ty + 5), text, font=f, fill=(*col, int(255 * a)))
    img.alpha_composite(lay)

def speed_tag(img, pt, text, col, a, dx, dy):
    x, y = pt[0] * W + dx, pt[1] * H + dy; f = ImageFont.truetype(FB, 44)
    d = ImageDraw.Draw(img); tw = d.textbbox((0, 0), text, font=f)[2]
    x = min(max(x, 30), W - tw - 110)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.rounded_rectangle([x, y, x + tw + 90, y + 66], 16, fill=(10, 4, 18, int(210 * a)), outline=(*col, int(255 * a)), width=4)
    dl.text((x + 18, y + 6), text, font=f, fill=(*col, int(255 * a)))
    ax = x + tw + 34; ay = y + 33                                     # arrow (flow direction)
    dl.polygon([(ax, ay - 14), (ax + 34, ay), (ax, ay + 14)], fill=(*col, int(255 * a)))
    dl.rectangle([ax - 16, ay - 5, ax, ay + 5], fill=(*col, int(255 * a)))
    img.alpha_composite(lay)

def frame(i):
    t = i / FPS; src = min(i, N - 1); pr = proj[src]
    img = Image.open(f"{D}/frames/f{src + 1:04d}.jpg").resize((W, H), Image.LANCZOS).convert("RGBA")
    if i < 5: img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, (i + 1) / 5 * 0.6 + 0.4)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([50, 140, 230, 200], 12, fill=(0, 87, 168, 255))
    d.text((70, 145), "PACAR", font=ImageFont.truetype(FB, 44), fill=WHITE)
    badge = "SLOW MOTION" if 5.0 <= t < 8.6 else ("#TUNING TRUTH" if t < 5.0 or t >= 8.6 else None)
    if badge:
        f = ImageFont.truetype(FX, 30); tw = d.textbbox((0, 0), badge, font=f)[2]
        col = (255, 150, 50, 235) if badge == "SLOW MOTION" else (150, 90, 255, 235)
        d.rounded_rectangle([W - tw - 90, 140, W - 50, 200], 12, fill=col); d.text((W - tw - 70, 150), badge, font=f, fill=(0, 0, 0) if badge == "SLOW MOTION" else WHITE)
    if 2.4 <= t < 5.0:
        a = min(1, (t - 2.4) / 0.3, (5.0 - t) / 0.25)
        label(img, pr["cat"], "Catalytic converter", -40, -200, a)
        label(img, pr["muffler"], "Muffler", 30, 240, a)
        label(img, pr["bigpipe"], "Oversized pipe", 60, 150, a, dot=(190, 140, 255))
    if 5.2 <= t < 8.6:
        a = min(1, (t - 5.2) / 0.3, (8.6 - t) / 0.25)
        speed_tag(img, pr["muffler"], "FAST GAS", GREEN, a, -560, 40)
        speed_tag(img, pr["mid_b"], "SLOW GAS", ORANGE, a, 40, 40)
    y = 250
    for (a_, b_, lines, col, size) in CAPS:
        if a_ <= t < b_: y = text_box(img, y, lines, col, size, font=FX if size < 50 else FB) + 16
    if 11.7 <= t < 13.0: text_box(img, y, ["Check your local road laws"], GREY, 38, font=FM)
    if t >= 13.0: text_box(img, 1420, ["Follow PACAR for more"], WHITE, 50, font=FX)
    f = ImageFont.truetype(FM, 25); d = ImageDraw.Draw(img)
    note = "Music: original PACAR track. Simplified 3D model"
    tw = d.textbbox((0, 0), note, font=f)[2]; d.text(((W - tw) // 2, 1870), note, font=f, fill=(165, 165, 170))
    if 5.0 <= t < 8.6: d.text((60, 1830), "slow motion for clarity", font=f, fill=(150, 150, 155))
    return img.convert("RGB")

# ---------------- sound: original music bed + pulse foley ----------------
SR = 48000
def lufs(y):
    import pyloudnorm as pyln
    return pyln.Meter(SR).integrated_loudness(y)
def gain_to(y, target):
    return y * 10 ** ((target - lufs(y)) / 20)
def audio():
    n = int(DUR * SR); t = np.arange(n) / SR; rng = np.random.default_rng(21)
    music = pm.make_track(DUR, bpm=108, key="F#", minor=True, seed=7, hits=[5.0, 10.1], build_end=1.0, sr=SR, style="pulse")[:n]
    music = gain_to(music, -20.0)
    # exhaust pulse 'whumps' when each pulse leaves the port (tau = k * PULSE), quieter + lower in slow motion
    taus = np.array([r["tau"] for r in proj]); tf = np.arange(len(taus)) / FPS
    fol = np.zeros(n)
    for k in range(1, int(taus[-1] / PULSE) + 1):
        tk = float(np.interp(k * PULSE, taus, tf)); i = int(tk * SR)
        slow = 5.0 <= tk < 8.6
        m = int(0.35 * SR); tt = np.arange(m) / SR
        f0 = 55 if slow else 80
        y = np.sin(2 * np.pi * (f0 + 50 * np.exp(-tt * 30)) * tt) * np.exp(-tt * (9 if slow else 16))
        y += sosfilt(butter(2, [150, 1200], "band", fs=SR, output="sos"), rng.standard_normal(m)) * np.exp(-tt * (14 if slow else 30)) * 0.5
        if i + m < n: fol[i:i + m] += y * (0.8 if slow else 0.55)
    # flow hiss: airy band noise, a bit stronger in the top (fast) pipe feel
    hiss = sosfilt(butter(2, [800, 5000], "band", fs=SR, output="sos"), rng.standard_normal(n)) * 0.08
    fol = gain_to(fol + hiss, -24.0)
    mix = music + fol
    fi = int(0.01 * SR); mix[:fi] *= np.linspace(0, 1, fi); fo = int(0.7 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
    pk = np.abs(mix).max()
    if pk > 0.95: mix = mix / pk * 0.95
    print("music LUFS", round(lufs(music), 1), "foley LUFS", round(lufs(fol), 1), "mix LUFS", round(lufs(mix), 1))
    pm.write_wav(f"{D}/mix.wav", mix, SR)

if __name__ == "__main__":
    if "preview" in sys.argv:
        for s in [float(x) for x in sys.argv[2:]]: frame(int(s * FPS)).resize((540, 960)).save(f"{D}/prev_{s}.jpg")
        sys.exit()
    audio()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", f"{D}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(N + HOLD): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
