"""PACAR PIXEL - compositing helpers (PIL + numpy). Low-res layers are 270x480 (the pixel grid);
UI is drawn after a 4x NEAREST upscale to 1080x1920 with Press Start 2P (templates/fonts, OFL).

Typical frame:
    lo = background(...)                      # 270x480 RGB, drawn here in Python
    lo.alpha_composite(blender_rgba)          # Workbench layer
    particles(...)                            # pixel dots on the low-res grid
    lo = quantise(lo, PAL)                    # fixed 32-48 colour palette (build_palette once per video)
    hi = up(lo)                               # 1080x1920 NEAREST
    ui = UI(hi); ui.card(...); ui.counter(...); ui.gauge(...); ui.chips(...); ui.logo()

Safe area: text between y 250 and 1500, nothing in the right 140 px (YouTube buttons).
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, S = 270, 480, 4
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "fonts", "PressStart2P.ttf")
_fc = {}
def font(px):
    if px not in _fc: _fc[px] = ImageFont.truetype(FONT, px)
    return _fc[px]

# PACAR palettes per system: (bg dark, bg mid, accent, accent 2, text, glow)
PALETTES = {
    "engine":     dict(bg0=(8, 12, 32), bg1=(22, 32, 70), acc=(255, 140, 20), acc2=(255, 200, 60), txt=(255, 236, 200), glow=(255, 110, 20)),
    "parts":      dict(bg0=(10, 22, 26), bg1=(24, 56, 60), acc=(214, 120, 60), acc2=(60, 210, 200), txt=(235, 250, 245), glow=(214, 120, 60)),
    "suspension": dict(bg0=(10, 18, 34), bg1=(40, 70, 110), acc=(150, 220, 255), acc2=(255, 255, 255), txt=(240, 250, 255), glow=(120, 200, 255)),
    "exhaust":    dict(bg0=(22, 8, 10), bg1=(70, 20, 18), acc=(255, 70, 40), acc2=(255, 170, 60), txt=(255, 230, 210), glow=(255, 80, 30)),
    "gearbox":    dict(bg0=(14, 16, 20), bg1=(50, 56, 66), acc=(240, 190, 60), acc2=(200, 210, 220), txt=(250, 245, 230), glow=(240, 190, 60)),
    "electrical": dict(bg0=(10, 6, 24), bg1=(40, 16, 70), acc=(40, 240, 255), acc2=(255, 60, 200), txt=(240, 250, 255), glow=(40, 240, 255)),
    "body":       dict(bg0=(10, 24, 22), bg1=(30, 70, 62), acc=(120, 255, 200), acc2=(255, 255, 255), txt=(240, 255, 250), glow=(120, 255, 200)),
    "tuning":     dict(bg0=(18, 8, 30), bg1=(60, 24, 90), acc=(255, 140, 30), acc2=(190, 110, 255), txt=(250, 240, 255), glow=(255, 140, 30)),
}

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
def dither_grad(w, h, c0, c1, steps=6, vertical=True):
    """banded, ordered-dithered gradient (retro sky/wall)."""
    y = np.linspace(0, 1, h)[:, None] * np.ones((1, w)) if vertical else np.linspace(0, 1, w)[None, :] * np.ones((h, 1))
    q = y * (steps - 1); base = np.floor(q); frac = q - base
    th = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    lvl = (base + (frac > th)) / (steps - 1)
    c0, c1 = np.array(c0, float), np.array(c1, float)
    img = c0[None, None] + (c1 - c0)[None, None] * lvl[..., None]
    return Image.fromarray(img.astype(np.uint8), "RGB")

def lerp(a, b, k): return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

# ---------------- backgrounds (270x480) ----------------
def bg_garage(t, P, seed=3):
    """garage at night: dithered wall, roller door with slats, hanging lamp glow, tool board, tiled floor."""
    im = dither_grad(W, H, P["bg0"], P["bg1"], 7)
    d = ImageDraw.Draw(im)
    # roller door
    for y in range(60, 300, 6):
        d.line([(30, y), (240, y)], fill=lerp(P["bg1"], (0, 0, 0), 0.35))
    d.rectangle([28, 56, 242, 300], outline=lerp(P["bg1"], (0, 0, 0), 0.5))
    # tool board dots
    rnd = random.Random(seed)
    for x in range(6, 26, 4):
        for y in range(90, 260, 4): d.point((x, y), fill=lerp(P["bg1"], P["bg0"], 0.5))
    for x in range(246, 266, 4):
        for y in range(90, 260, 4): d.point((x, y), fill=lerp(P["bg1"], P["bg0"], 0.5))
    # lamp glow (flicker-free soft pulse)
    cx, cy = 135, 34
    g = 0.85 + 0.15 * math.sin(t * 2.1)
    for r, k in ((70, 0.10), (48, 0.18), (30, 0.30), (16, 0.55)):
        _disc_dither(im, cx, cy, r, lerp(P["bg1"], P["glow"], k * g))
    d.rectangle([cx - 10, cy - 4, cx + 10, cy], fill=(20, 20, 24)); d.line([(cx, 0), (cx, cy - 4)], fill=(20, 20, 24))
    d.rectangle([cx - 6, cy + 1, cx + 6, cy + 2], fill=P["acc2"])
    # floor
    fy = 380
    d.rectangle([0, fy, W, H], fill=lerp(P["bg0"], (0, 0, 0), 0.2))
    for i in range(-12, 13):
        d.line([(135 + i * 8, fy), (135 + i * 40, H)], fill=lerp(P["bg0"], P["bg1"], 0.45))
    for k, y in enumerate((384, 392, 404, 420, 442, 470)):
        d.line([(0, y), (W, y)], fill=lerp(P["bg0"], P["bg1"], 0.45))
    _disc_dither(im, 135, 470, 60, lerp(P["bg0"], P["glow"], 0.18), squash=0.25)
    return im

def _disc_dither(im, cx, cy, r, col, squash=1.0):
    a = np.asarray(im).copy(); h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt(((xx - cx) / r) ** 2 + ((yy - cy) / (r * squash)) ** 2)
    th = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    m = (dist < 1) & ((1 - dist) * 2.2 > th)
    a[m] = col
    im.paste(Image.fromarray(a))

def bg_dusk_road(t, P, speed=60.0, seed=5, hz=250):
    """Scandinavian road at dusk: navy -> orange sky, low sun, pine silhouettes (parallax), snow, road with dashes. hz = horizon y."""
    im = Image.new("RGB", (W, H)); im.paste(dither_grad(W, hz, (14, 18, 52), (255, 120, 40), 9), (0, 0))
    d = ImageDraw.Draw(im)
    _disc_dither(im, 200, hz - 8, 24, (255, 200, 90))
    for layer, (col, dy, hmin, hmax, sp, gap) in enumerate([((44, 36, 70), 0, 26, 50, 0.15, 16), ((22, 18, 40), 6, 40, 78, 0.4, 24)]):
        k0 = int((t * speed * sp) // gap); x0 = -((t * speed * sp) % gap)
        for i in range(-1, W // gap + 2):
            hgt = random.Random(seed * 100 + layer * 1000 + k0 + i).randint(hmin, hmax)
            tx = int(x0 + i * gap); base = hz + dy
            for j in range(hgt):
                tier = (j % 9) / 9.0
                wdt = int((hgt - j) * 0.30 * (0.75 + 0.25 * (1 - tier))) + 1
                d.line([(tx - wdt, base - j), (tx + wdt, base - j)], fill=col)
            d.line([(tx, base), (tx, base + 3)], fill=(16, 12, 20))
    d.rectangle([0, hz + 6, W, H], fill=(196, 206, 230))
    for y in range(hz + 6, hz + 40, 3): d.line([(0, y), (W, y)], fill=(176, 186, 214) if y % 6 else (210, 218, 238))
    d.rectangle([0, hz + 40, W, hz + 100], fill=(34, 34, 44))
    off = int(t * speed * 3) % 40
    for x in range(-40, W + 40, 40): d.rectangle([x - off, hz + 76, x - off + 20, hz + 78], fill=(240, 230, 200))
    d.rectangle([0, hz + 100, W, H], fill=(186, 196, 222))
    for y in range(hz + 104, H, 5): d.line([(0, y), (W, y)], fill=(170, 182, 210))
    return im

# ---------------- particles ----------------
def dots(d, pts, cols, size=1):
    for i, (x, y) in enumerate(pts):
        c = cols[i % len(cols)]; x, y = int(round(x)), int(round(y))
        if size == 1: d.point((x, y), fill=c)
        else: d.rectangle([x, y, x + size - 1, y + size - 1], fill=c)

def along(path, u):
    """point at fraction u (0..1) along polyline path [(x,y),...]"""
    seg = [math.dist(a, b) for a, b in zip(path, path[1:])]; tot = sum(seg) or 1; s = u * tot
    for (a, b), L in zip(zip(path, path[1:]), seg):
        if s <= L: k = s / L if L else 0; return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        s -= L
    return path[-1]

def flow(d, path, t, n, speed, cols, jitter=1.5, seed=0, size=1):
    rnd = random.Random(seed); pts = []
    for i in range(n):
        u = (rnd.random() + t * speed) % 1.0
        x, y = along(path, u); pts.append((x + rnd.uniform(-jitter, jitter), y + rnd.uniform(-jitter, jitter)))
    dots(d, pts, cols, size)

def sparkle(d, x, y, r, col, col2):
    x, y = int(x), int(y)
    d.line([(x - r, y), (x + r, y)], fill=col); d.line([(x, y - r), (x, y + r)], fill=col)
    d.line([(x - r // 2, y - r // 2), (x + r // 2, y + r // 2)], fill=col2); d.line([(x - r // 2, y + r // 2), (x + r // 2, y - r // 2)], fill=col2)
    d.point((x, y), fill=(255, 255, 255))

# ---------------- palette / scaling ----------------
def build_palette(images, n=44):
    strip = Image.new("RGB", (W * len(images), H))
    for i, im in enumerate(images): strip.paste(im.convert("RGB"), (i * W, 0))
    return strip.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)

def quantise(im, pal, dither=True):
    q = im.convert("RGB").quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)
    return q.convert("RGB")

def up(im): return im.resize((W * S, H * S), Image.NEAREST)

# ---------------- UI (1080x1920) ----------------
class UI:
    def __init__(self, hi, P): self.im = hi; self.d = ImageDraw.Draw(hi); self.P = P
    def text(self, xy, s, px, col, anchor="la", shadow=True):
        x, y = xy
        if shadow: self.d.text((x + px // 8 + 2, y + px // 8 + 2), s, font=font(px), fill=(0, 0, 0), anchor=anchor)
        self.d.text((x, y), s, font=font(px), fill=col, anchor=anchor)
    def card(self, lines, sub=None, y=340, px=52, border=None, scale=1.0, sub_px=24, x0=60, x1=940, bg=(6, 6, 14)):
        """big title card in a dark box with a 6 px bright border. scale<1 for pop-in."""
        P = self.P; border = border or P["acc"]
        lh = int(px * 1.35); h = len(lines) * lh + (int(sub_px * 2.2) if sub else 0) + 56
        if scale < 0.15: return y + h
        cx = (x0 + x1) / 2; w = (x1 - x0) * scale; hh = h * scale
        bx0, bx1, by0, by1 = cx - w / 2, cx + w / 2, y + h / 2 - hh / 2, y + h / 2 + hh / 2
        self.d.rectangle([bx0, by0, bx1, by1], fill=bg)
        self.d.rectangle([bx0, by0, bx1, by1], outline=border, width=6)
        self.d.rectangle([bx0 + 10, by0 + 10, bx1 - 10, by1 - 10], outline=lerp(border, (0, 0, 0), 0.6), width=2)
        if scale < 0.98: return y + h
        for i, s in enumerate(lines):
            f = px
            while font(f).getlength(s) > (x1 - x0) - 70 and f > 20: f -= 2
            self.text((cx, y + 30 + i * lh), s, f, P["acc2"] if i == 0 else P["txt"], anchor="ma")
        if sub:
            f = sub_px
            while font(f).getlength(sub) > (x1 - x0) - 60 and f > 12: f -= 2
            self.text((cx, y + 30 + len(lines) * lh + 10), sub, f, P["txt"], anchor="ma")
        return y + h
    def counter(self, s, x, y, px=30, col=None, anchor="la", box=True):
        col = col or self.P["acc2"]
        f = font(px); l, tp, r, b = self.d.textbbox((x, y), s, font=f, anchor=anchor)
        if box: self.d.rectangle([l - 14, tp - 14, r + 14, b + 14], fill=(6, 6, 14), outline=self.P["acc"], width=4)
        self.text((x, y), s, px, col, anchor=anchor, shadow=False)
    def chips(self, names, active, y=1250, x0=60, x1=930, px=18):
        n = len(names); gap = 10; w = (x1 - x0 - gap * (n - 1)) / n
        for i, s in enumerate(names):
            a = x0 + i * (w + gap); on = (i == active); done = active is not None and i < active
            fill = self.P["acc"] if on else ((30, 30, 44) if not done else lerp(self.P["acc"], (0, 0, 0), 0.6))
            self.d.rectangle([a, y, a + w, y + 50], fill=fill, outline=(0, 0, 0), width=4)
            f = px
            while font(f).getlength(s) > w - 12 and f > 10: f -= 2
            self.text((a + w / 2, y + 25), s, f, (10, 10, 16) if on else self.P["txt"], anchor="mm", shadow=False)
    def label(self, part_xy, text_xy, s, px=20, col=None):
        """leader-line label: part_xy in hi-res coords."""
        col = col or self.P["txt"]; P = self.P
        x0, y0 = part_xy; x1, y1 = text_xy
        self.d.line([(x0, y0), (x1, y1)], fill=(0, 0, 0), width=10); self.d.line([(x0, y0), (x1, y1)], fill=P["acc2"], width=4)
        self.d.rectangle([x0 - 8, y0 - 8, x0 + 8, y0 + 8], fill=P["acc2"], outline=(0, 0, 0), width=3)
        f = font(px); anchor = "lm" if x1 >= x0 else "rm"
        l, tp, r, b = self.d.textbbox((x1 + (12 if anchor == "lm" else -12), y1), s, font=f, anchor=anchor)
        self.d.rectangle([l - 10, tp - 10, r + 10, b + 10], fill=(6, 6, 14), outline=P["acc2"], width=3)
        self.text((x1 + (12 if anchor == "lm" else -12), y1), s, px, col, anchor=anchor, shadow=False)
    def logo(self, x=60, y=1420):
        P = self.P; s = "PACAR"
        self.d.rectangle([x - 12, y - 12, x + font(30).getlength(s) + 12, y + 42], fill=(6, 6, 14), outline=P["acc"], width=4)
        self.text((x, y), s, 30, P["acc"], shadow=False)
    def small(self, s, y=1488, x=60, px=14, col=None):
        f = px
        while font(f).getlength(s) > 860 and f > 8: f -= 1
        self.text((x, y), s, f, col or self.P["txt"], shadow=True)

def gauge_lo(im, cx, cy, r, frac, P, label_ticks=8):
    """small round gauge drawn on the LOW-RES layer (gets pixelated by the upscale). frac 0..1."""
    d = ImageDraw.Draw(im)
    d.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=(0, 0, 0))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 10, 20), outline=P["acc"])
    a0, a1 = 135, 405
    for i in range(label_ticks + 1):
        a = math.radians(a0 + (a1 - a0) * i / label_ticks)
        c = (230, 40, 40) if i >= label_ticks - 1 else P["txt"]
        d.line([(cx + (r - 2) * math.cos(a), cy + (r - 2) * math.sin(a)), (cx + (r - 6) * math.cos(a), cy + (r - 6) * math.sin(a))], fill=c)
    a = math.radians(a0 + (a1 - a0) * max(0, min(1, frac)))
    d.line([(cx, cy), (cx + (r - 4) * math.cos(a), cy + (r - 4) * math.sin(a))], fill=P["acc2"], width=2)
    d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=P["acc"])

def pop_scale(t, t0, dur=0.18):
    """0->1.08->1 pop-in for cards"""
    k = (t - t0) / dur
    if k <= 0: return 0.0
    if k >= 1.6: return 1.0
    return min(1.08, k * 1.08) if k < 1 else 1.08 - 0.08 * (k - 1) / 0.6

def bg_rainy_city(t, P, speed=60.0, seed=11, hz=300):
    """rainy city at night: dithered sky, two parallax rows of buildings with lit windows (palette accents),
    wet road with smeared reflections, diagonal rain streaks. hz = road top y."""
    im = dither_grad(W, hz, (6, 8, 18), lerp(P["bg1"], (30, 30, 60), 0.5), 7)
    full = Image.new("RGB", (W, H), (0, 0, 0)); full.paste(im, (0, 0)); im = full; d = ImageDraw.Draw(im)
    wins = [P["acc"], P["acc2"], (255, 220, 140), (90, 110, 140)]
    for layer, (col, hmin, hmax, sp, gap, base) in enumerate([((22, 26, 44), 90, 170, 0.15, 34, hz), ((12, 14, 26), 50, 120, 0.45, 46, hz)]):
        k0 = int((t * speed * sp) // gap); x0 = -((t * speed * sp) % gap)
        for i in range(-1, W // gap + 2):
            r = random.Random(seed * 100 + layer * 1000 + k0 + i)
            hgt = r.randint(hmin, hmax); bw = gap - r.randint(2, 8); bx = int(x0 + i * gap)
            d.rectangle([bx, base - hgt, bx + bw, base], fill=col)
            for wy in range(base - hgt + 6, base - 8, 7):
                for wx in range(bx + 4, bx + bw - 3, 6):
                    if r.random() < 0.35: d.rectangle([wx, wy, wx + 2, wy + 3], fill=wins[r.randint(0, 3)] if layer == 0 else lerp(wins[r.randint(0, 3)], col, 0.4))
    d.rectangle([0, hz, W, H], fill=(14, 16, 24))
    off = int(t * speed * 3) % 40
    for x in range(-40, W + 40, 40): d.rectangle([x - off, hz + 70, x - off + 20, hz + 72], fill=(150, 150, 140))
    rr = random.Random(int(t * 12))                                           # wet reflections (shimmer)
    for _ in range(140):
        x = rr.randint(0, W - 1); y = rr.randint(hz + 2, H - 1)
        d.line([(x, y), (x, y + rr.randint(1, 4))], fill=lerp((14, 16, 24), wins[rr.randint(0, 3)], 0.35))
    rr = random.Random(7)                                                     # rain
    for i in range(170):
        x0 = rr.uniform(0, W + 60); y0 = rr.uniform(0, H); v = rr.uniform(380, 520)
        y = (y0 + t * v) % (H + 20) - 10; x = (x0 - t * v * 0.25) % (W + 60) - 30
        d.line([(x, y), (x - 2, y + 7)], fill=(120, 140, 180) if i % 3 else (180, 200, 230))
    return im

def draw_pacar_car(d, by, t, body=(50, 54, 66), stripe=(255, 140, 20)):
    """PACAR pixel sedan (original design), facing right; by = wheel-centre y."""
    pts = [(14, by - 6), (20, by - 22), (70, by - 26), (98, by - 46), (160, by - 48), (196, by - 30), (250, by - 24), (258, by - 12), (256, by - 2), (14, by - 2)]
    d.polygon([(x, y + 3) for x, y in pts], fill=(0, 0, 0)); d.polygon(pts, fill=body, outline=(8, 8, 12))
    d.polygon([(104, by - 43), (158, by - 45), (184, by - 30), (96, by - 30)], fill=(30, 50, 80), outline=(8, 8, 12))
    d.line([(140, by - 44), (138, by - 30)], fill=(8, 8, 12), width=2); d.line([(22, by - 16), (250, by - 16)], fill=stripe)
    d.rectangle([248, by - 22, 256, by - 18], fill=(255, 240, 200)); d.rectangle([14, by - 22, 18, by - 16], fill=(255, 40, 40))
    for i in range(3): d.line([(258, by - 21), (270, by - 22 - i)], fill=(255, 230, 160))
    for wx in (60, 214):
        d.ellipse([wx - 18, by - 18, wx + 18, by + 18], fill=(12, 12, 16)); d.ellipse([wx - 10, by - 10, wx + 10, by + 10], fill=(120, 124, 136))
        a = t * 30
        for k in range(5): d.line([(wx, by), (wx + 9 * math.cos(a + k * 1.256), by + 9 * math.sin(a + k * 1.256))], fill=(60, 62, 70))

def xray_panel(lo, xr, px0, py_bottom, XW=92, tint=(0.25, 0.9, 0.85), frame=(80, 230, 220)):
    """paste a tinted x-ray render (RGBA, cropped to content) into a gridded panel; returns panel centre."""
    bb = xr.getbbox() or (0, 0, W, H); xr = xr.crop(bb)
    sc = XW / xr.width; xr = xr.resize((XW, max(1, int(xr.height * sc))), Image.BOX)
    a = np.asarray(xr).astype(np.float32); lum = a[..., :3].mean(-1, keepdims=True) / 255
    tt = np.concatenate([np.clip(0.55 * a[..., :3] + 0.45 * (lum * np.array(tint) * 255 + 30), 0, 255), a[..., 3:4]], -1).astype(np.uint8)
    xr = Image.fromarray(tt, "RGBA"); py0 = py_bottom - xr.height
    panel = Image.new("RGBA", lo.size, (0, 0, 0, 0)); pd = ImageDraw.Draw(panel)
    pd.rectangle([px0 - 4, py0 - 4, px0 + XW + 4, py0 + xr.height + 2], fill=(8, 24, 30, 225), outline=(*frame, 255))
    for gx in range(px0, px0 + XW + 2, 6): pd.line([(gx, py0 - 3), (gx, py0 + xr.height + 1)], fill=(30, 90, 90, 150))
    lo.alpha_composite(panel); lo.alpha_composite(xr, (px0, py0))
    return (px0 + XW // 2, py0 + xr.height // 2)

def bg_test_track(t, P, seed=21, hz=330):
    """test track at night: dithered sky, grandstand silhouette with seat rows, floodlight masts with glow,
    red/white kerb along the horizon, asphalt with skid marks. hz = kerb (horizon) y."""
    im = dither_grad(W, hz, P["bg0"], P["bg1"], 8)
    full = Image.new("RGB", (W, H), (0, 0, 0)); full.paste(im, (0, 0)); im = full; d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    for i in range(40):                                                       # stars
        d.point((rnd.randint(0, W - 1), rnd.randint(0, hz // 2)), fill=lerp(P["bg1"], (255, 255, 255), rnd.uniform(0.3, 0.8)))
    gs = lerp(P["bg0"], (0, 0, 0), 0.35)                                      # grandstand
    d.polygon([(0, hz - 40), (150, hz - 70), (150, hz), (0, hz)], fill=gs)
    for k in range(1, 7):
        y0 = hz - 40 + k * 6; y1 = hz - 70 + k * 6 + int(k * 1.0)
        d.line([(0, y0), (150, y1 - 4)], fill=lerp(gs, P["acc"], 0.25))
    d.rectangle([0, hz - 52, 150, hz - 48], fill=lerp(gs, P["bg1"], 0.3))
    for mx, h in ((40, 150), (200, 170), (255, 120)):                         # floodlight masts
        top = hz - h
        g = 0.9 + 0.1 * math.sin(t * 1.7 + mx)
        for r, k in ((44, 0.10), (28, 0.20), (14, 0.42)):
            _disc_dither(im, mx, top, r, lerp(P["bg1"], P["glow"], k * g))
        d.line([(mx, top), (mx, hz)], fill=(14, 16, 24), width=2)
        d.rectangle([mx - 7, top - 3, mx + 7, top + 2], fill=(20, 22, 30)); d.rectangle([mx - 5, top - 1, mx + 5, top], fill=P["acc2"])
    for x in range(0, W, 8):                                                  # kerb
        d.rectangle([x, hz, x + 3, hz + 4], fill=(220, 50, 50)); d.rectangle([x + 4, hz, x + 7, hz + 4], fill=(235, 235, 240))
    d.rectangle([0, hz + 5, W, H], fill=(30, 32, 40))
    for y in range(hz + 8, H, 5): d.line([(0, y), (W, y)], fill=(36, 38, 48) if y % 10 else (26, 28, 36))
    for i in range(4):                                                        # skid marks
        y = hz + 30 + i * 28; x0 = rnd.randint(-40, 120)
        d.line([(x0, y), (x0 + 140, y + 10)], fill=(18, 18, 22), width=2)
    _disc_dither(im, 135, H - 10, 90, lerp((30, 32, 40), P["glow"], 0.12), squash=0.3)
    return im
