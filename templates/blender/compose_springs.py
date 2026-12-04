import subprocess, wave, json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt

D = "/home/claude/blender/springs"
FPS, N, HOLD = 24, 300, 36
W, H = 1080, 1920
DUR = (N + HOLD) / FPS
OUT = f"{D}/2026-12-05-cut-vs-lowering-vs-coilovers.mp4"
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"; FX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
WHITE, RED, GREEN, ORANGE, BLUE, GREY = (255, 255, 255), (255, 70, 70), (70, 225, 120), (255, 150, 50), (90, 170, 255), (190, 195, 205)
CAPS = [
    (0.0, 2.2, ["Cut springs, lowering", "springs or coilovers?"], WHITE, 70),
    (0.0, 2.2, ["Which one lowers a car the RIGHT way?"], ORANGE, 42),
    (2.2, 3.6, ["CUT 1 of 6 coils:", "fewer active coils =", "~20% STIFFER spring"], WHITE, 60),
    (3.6, 4.7, ["MYTH: cutting springs is", "a free lowering kit"], RED, 62),
    (4.7, 6.7, ["Lower car, same stock damper:", "less travel = it slams", "the BUMP STOP"], ORANGE, 56),
    (6.7, 7.8, ["At full droop the cut spring", "can come LOOSE in its seat"], RED, 56),
    (7.8, 9.6, ["LOWERING SPRINGS: made short,", "with proper ends. But stock", "dampers can wear faster"], WHITE, 54),
    (9.6, 11.6, ["TRUTH: COILOVERS match", "spring + damper.", "Height set on the thread"], GREEN, 60),
    (11.6, 13.0, ["HIDDEN COST: any drop", "changes your alignment.", "Get it checked"], WHITE, 58),
    (13.0, 99, ["Which would you fit?", "Tell us below"], WHITE, 68),
]
ev = json.load(open(f"{D}/events.json")); proj = json.load(open(f"{D}/proj.json"))
NAMES = [("CUT SPRING", RED), ("LOWERING SPRING", BLUE), ("COILOVER", GREEN)]

def text_box(img, y, lines, color, size=66, font=FB, alpha=175):
    f = ImageFont.truetype(font, size); d = ImageDraw.Draw(img)
    ws = [d.textbbox((0, 0), s, font=f)[2] for s in lines]
    lh = int(size * 1.18); bw = max(ws) + 70; bh = lh * len(lines) + 40; x0 = (W - bw) // 2
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle([x0, y, x0 + bw, y + bh], 26, fill=(0, 0, 0, alpha))
    img.alpha_composite(lay); d = ImageDraw.Draw(img)
    for i, s in enumerate(lines): d.text(((W - ws[i]) // 2, y + 20 + i * lh), s, font=f, fill=color)
    return y + bh

def label(img, pt, text, dx, dy, a=1.0, col=WHITE, dot=(255, 150, 50)):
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

def chip(img, cx, y, text, col, a=1.0, size=30):
    f = ImageFont.truetype(FB, size); tw = ImageDraw.Draw(img).textbbox((0, 0), text, font=f)[2]
    x0 = max(20, min(W - tw - 50, cx - tw / 2 - 15))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.rounded_rectangle([x0, y, x0 + tw + 30, y + size + 22], 14, fill=(*col, int(235 * a)))
    dl.text((x0 + 15, y + 7), text, font=f, fill=(0, 0, 0, int(255 * a)))
    img.alpha_composite(lay)

def dashed(img, p0, p1, col, a, text):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = p0[0] * W, p0[1] * H, p1[0] * W, p1[1] * H
    n = 28
    for i in range(0, n, 2):
        u0, u1 = i / n, (i + 1) / n
        dl.line([x0 + (x1 - x0) * u0, y0 + (y1 - y0) * u0, x0 + (x1 - x0) * u1, y0 + (y1 - y0) * u1], fill=(*col, int(220 * a)), width=4)
    f = ImageFont.truetype(FX, 26); dl.text((max(20, x0) + 6, y0 - 34), text, font=f, fill=(*col, int(235 * a)))
    img.alpha_composite(lay)

def frame(i):
    t = i / FPS; src = min(i, N - 1); pr = proj[src]; e = ev[src]
    img = Image.open(f"{D}/frames/f{src + 1:04d}.jpg").resize((W, H), Image.LANCZOS).convert("RGBA")
    if i < 6: img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, (i + 1) / 6 * 0.6 + 0.4)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([50, 140, 230, 200], 12, fill=(0, 87, 168, 255))
    d.text((70, 145), "PACAR", font=ImageFont.truetype(FB, 44), fill=WHITE)
    badge = "SLOW MOTION" if 4.9 <= t < 7.4 else ("#TUNING TRUTH" if t < 4.9 else None)
    if badge:
        f = ImageFont.truetype(FX, 30); tw = d.textbbox((0, 0), badge, font=f)[2]
        d.rounded_rectangle([W - tw - 90, 140, W - 50, 200], 12, fill=(255, 150, 50, 235)); d.text((W - tw - 70, 150), badge, font=f, fill=(0, 0, 0))
    if 1.0 <= t < 4.9:
        a = min(1, (t - 1.0) / 0.3, (4.9 - t) / 0.2)
        dashed(img, pr["stock"][0], pr["stock"][1], (230, 230, 235), a, "STOCK HEIGHT")
    # strut name chips under each hub
    if t >= 1.2 and t < 13.0:
        a = min(1, (t - 1.2) / 0.3, (13.0 - t) / 0.2)
        for k, (nm, col) in enumerate(NAMES):
            hx, hy = pr[f"hub{k}"][0] * W, pr[f"hub{k}"][1] * H
            chip(img, hx, min(1780, hy + 70), nm, col, a, 26)
    if 4.9 <= t < 7.4:
        for k in (0, 1):
            if e[f"sq{k}"] > 0.02:
                label(img, pr[f"bs{k}"], "BUMP STOP", 120 if k else -120, -260 if k else -200, min(1, e[f"sq{k}"] / 0.05), RED, (255, 70, 70))
        if e["gap_cut"] > 0.08:
            label(img, pr["bs0"], "Loose!", -110, -120, min(1, e["gap_cut"] / 0.15), RED, (255, 70, 70))
    if 3.4 <= t < 4.6:
        label(img, pr["perch2"], "Body screws down", 60, 140, min(1, (t - 3.4) / 0.25, (4.6 - t) / 0.2), GREEN, (70, 225, 120))
    if 10.0 <= t < 11.5:
        label(img, pr["knob"], "Damping adjuster", -60, -170, min(1, (t - 10.0) / 0.25, (11.5 - t) / 0.2), GREEN, (70, 225, 120))
    y = 250
    for (a, b, lines, col, size) in CAPS:
        if a <= t < b: y = text_box(img, y, lines, col, size, font=FX if size < 50 else FB) + 16
    if 11.6 <= t < 13.0: text_box(img, y, ["Check your local road laws"], GREY, 36, font=FM)
    if t >= 13.0: text_box(img, 1400, ["Follow PACAR for more"], WHITE, 50, font=FX)
    f = ImageFont.truetype(FM, 25)
    note = "Simplified 3D model. Sound: designed effects, not a recording"
    tw = d.textbbox((0, 0), note, font=f)[2]
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle([(W - tw) // 2 - 16, 1862, (W + tw) // 2 + 16, 1904], 10, fill=(0, 0, 0, 190)); img.alpha_composite(lay)
    ImageDraw.Draw(img).text(((W - tw) // 2, 1868), note, font=f, fill=(175, 175, 180))
    return img.convert("RGB")

# ---------------- sound design ----------------
SR = 48000
def audio():
    n = int(DUR * SR); t = np.arange(n) / SR; rng = np.random.default_rng(9)
    out = np.zeros(n)
    def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
    def lp(x, fc, o=2): return sosfilt(butter(o, fc, "low", fs=SR, output="sos"), x)
    def add(sig, at):
        i = int(at * SR); m = min(len(sig), n - i)
        if m > 0 and i >= 0: out[i:i + m] += sig[:m]
    def thud(amp, f0=55, dec=9, slow=1.0, harsh=0.0):
        m = int(0.9 * slow * SR); k = np.arange(m) / SR / slow
        s = np.sin(2 * np.pi * f0 / slow * k * slow) * np.exp(-k * dec)
        s = np.sin(2 * np.pi * (f0 / slow) * (np.arange(m) / SR)) * np.exp(-k * dec)
        nz = bp(rng.standard_normal(m), 80 / slow, 900 / slow) * np.exp(-k * (dec * 2.2)) * (0.6 + harsh)
        return amp * (s + nz)
    def clank(amp, slow=1.0):
        m = int(0.7 * slow * SR); k = np.arange(m) / SR / slow; s = np.zeros(m)
        for fr, dc in ((640, 9), (1210, 12), (2310, 16), (3470, 22)): s += np.sin(2 * np.pi * fr / slow * np.arange(m) / SR) * np.exp(-k * dc)
        s += bp(rng.standard_normal(m), 1500 / slow, 6000 / slow) * np.exp(-k * 60)
        return amp * s / 3
    def click(amp, f=3200):
        m = int(0.04 * SR); k = np.arange(m) / SR
        return amp * (bp(rng.standard_normal(m), f * 0.6, min(f * 2, 20000)) * np.exp(-k * 220) + np.sin(2 * np.pi * f * 0.5 * k) * np.exp(-k * 300) * 0.5)
    slow = np.array([1.0 if 4.9 <= x < 7.4 else 0.0 for x in t[::480]]).repeat(480)[:n]; slow = lp(slow, 3, 1)
    # room tone + low bed (louder in slow motion)
    out += bp(rng.standard_normal(n), 35, 140) * (0.05 + 0.16 * slow)
    out += bp(rng.standard_normal(n), 400, 2500) * 0.012
    # light sweeps whoosh
    for c in (0.35, 9.8, 12.4):
        env = np.clip(1 - np.abs(t - c) / 0.45, 0, 1) ** 2; out += bp(rng.standard_normal(n), 500, 5000) * env * 0.18
    # hook bump: tyre/suspension thump at real speed + rebound
    add(thud(0.9, 60, 10), 0.30); add(thud(0.4, 75, 14), 0.95)
    # angle grinder cut: motor whine + cutting hiss + spark crackle
    g = ((t >= 2.55) & (t < 3.15)).astype(float); g = lp(g, 30, 1)
    whine = sum(np.sin(2 * np.pi * 185 * h * t + h) / h for h in range(1, 7))
    hiss = bp(rng.standard_normal(n), 2500, 9000)
    crack = (rng.random(n) < 0.0016) * rng.standard_normal(n); crack = bp(crack, 2000, 12000) * 6
    out += g * (0.09 * whine + 0.35 * hiss + 0.4 * crack)
    # car settles on the cut spring: creak + soft thud
    cr = ((t >= 3.25) & (t < 3.85)).astype(float) * np.sin(np.pi * np.clip((t - 3.25) / 0.6, 0, 1))
    out += bp(rng.standard_normal(n) * (1 + 0.8 * np.sin(2 * np.pi * 23 * t)), 300, 1400) * cr * 0.12
    add(thud(0.35, 70, 14), 3.85)
    # coilover body screwing down: ratchet clicks
    for k in range(11): add(click(0.35, 2600), 3.32 + k * 0.1)
    # events from the simulation
    prev = ev[0]
    for e in ev[1:]:
        tt = (e["f"] - 1) / FPS; sl = 4.0 if 4.9 <= tt < 7.4 else 1.0
        for k in (0, 1):
            if prev[f"sq{k}"] == 0 and e[f"sq{k}"] > 0:        # bump stop contact (both struts hit at once)
                if k == 0: add(thud(1.4, 48, 7, slow=1.0 if sl == 1 else 2.2, harsh=0.8), tt)
                else: add(clank(0.25, 2.0 if sl > 1 else 1.0), tt + 0.02)
        if prev["gap_cut"] > 0.05 and e["gap_cut"] <= 0.001 and tt > 6: add(clank(0.8, 1.6 if sl > 1 else 1.0), tt)   # loose spring slaps back
        if e["clicks"] != prev["clicks"]: add(click(0.6, 3800), tt)
        prev = e
    # slow-mo big bump: soft rubber compression groan, light bump at 8.4
    add(thud(0.6, 40, 4, slow=2.0), 5.05); add(thud(0.5, 62, 12), 8.42); add(thud(0.7, 58, 10), 11.58)
    out = np.tanh(out / (np.abs(out).max() + 1e-9) * 1.6)
    fi = int(0.01 * SR); out[:fi] *= np.linspace(0, 1, fi); fo = int(0.8 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    out = out / np.abs(out).max() * 0.85
    st = np.stack([out, out], 1)
    with wave.open(f"{D}/springs.wav", "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    if "preview" in sys.argv:
        for s in [float(x) for x in sys.argv[2:]]: frame(int(s * FPS)).resize((540, 960)).save(f"{D}/prev_{s}.jpg")
        sys.exit()
    audio()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", f"{D}/springs.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(N + HOLD): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
