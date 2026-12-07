"""PACAR original music bed generator (pure numpy synthesis, no samples, no downloaded or copyrighted music).
Modern, driving, slightly industrial workshop bed: punchy kick, muted bass, light percussion, simple synth chord stabs.

    from pacar_music import make_track
    y = make_track(dur=14.0, bpm=104, key="E", minor=True, seed=3, hits=[6.0], build_end=1.0, sr=48000)
    # y: mono float array, peak-normalised to 0.9; mix it around -20 LUFS under the foley.

Vary per video: key, bpm (90-120), seed (changes hat/perc pattern + chord progression choice), style ("pulse" | "halftime" | "stomp").
hits = times (s) of the key moment(s): a sub drop + metallic impact lands there.
build_end = end of the hook build (filtered intro opens up, riser lands there).
CLI: python3 pacar_music.py out.wav dur bpm key minor(0/1) seed [style]
"""
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt

NOTES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
PROGS_MIN = [[0, 5, 3, 4], [0, 3, 5, 4], [0, 5, 6, 4], [0, 0, 3, 5], [0, 6, 5, 4]]   # scale degrees (0-based)
PROGS_MAJ = [[0, 4, 5, 3], [0, 3, 4, 4], [0, 5, 3, 4]]
SCALE_MIN = [0, 2, 3, 5, 7, 8, 10]; SCALE_MAJ = [0, 2, 4, 5, 7, 9, 11]

def _hz(midi): return 440.0 * 2 ** ((midi - 69) / 12)
def _lp(x, f, sr, o=2): return sosfilt(butter(o, min(f, sr / 2 * 0.95), "low", fs=sr, output="sos"), x)
def _hp(x, f, sr, o=2): return sosfilt(butter(o, f, "high", fs=sr, output="sos"), x)
def _bp(x, lo, hi, sr, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=sr, output="sos"), x)

def _add(buf, i, y, g=1.0):
    if i >= len(buf) or i + len(y) <= 0: return
    if i < 0: y = y[-i:]; i = 0
    m = min(len(y), len(buf) - i); buf[i:i + m] += y[:m] * g

def kick(sr, rng, punch=1.0):
    n = int(0.42 * sr); t = np.arange(n) / sr
    f = 45 + 110 * np.exp(-t * 32) * punch
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 7.5)
    click = _hp(rng.standard_normal(n), 2500, sr) * np.exp(-t * 400) * 0.25
    return np.tanh((y + click) * 1.8) * 0.9

def snare(sr, rng, clap=False):
    n = int(0.3 * sr); t = np.arange(n) / sr
    nz = _bp(rng.standard_normal(n), 900, 7000, sr)
    if clap:
        env = sum(np.exp(-np.maximum(t - d, 0) * 60) * (t >= d) for d in (0, 0.011, 0.023)) * 0.6 + np.exp(-t * 18) * 0.5 * (t > 0.023)
    else:
        env = np.exp(-t * 22)
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30) * 0.5
    return (nz * env + body) * 0.55

def hat(sr, rng, open_=False):
    n = int((0.22 if open_ else 0.06) * sr); t = np.arange(n) / sr
    nz = _hp(rng.standard_normal(n), 7000, sr)
    # metallic tone: sum of inharmonic square-ish partials
    met = sum(np.sign(np.sin(2 * np.pi * f * t)) for f in (3140, 4410, 5270, 6910)) * 0.08
    return (nz + met) * np.exp(-t * (14 if open_ else 70)) * 0.22

def metal_hit(sr, rng):          # anvil/workshop impact (inharmonic partials, no samples)
    n = int(1.6 * sr); t = np.arange(n) / sr
    y = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * d) * a
            for f, d, a in ((523, 3.0, 0.5), (1187, 4.5, 0.35), (1931, 6, 0.3), (2804, 8, 0.2), (3990, 11, 0.12)))
    sub = np.sin(2 * np.pi * (38 + 40 * np.exp(-t * 9)) * t) * np.exp(-t * 2.4)
    nz = _bp(rng.standard_normal(n), 200, 3000, sr) * np.exp(-t * 25) * 0.6
    return np.tanh((y * 0.6 + sub * 1.1 + nz) * 1.3) * 0.8

def riser(sr, rng, length):
    n = int(length * sr); t = np.arange(n) / sr; k = t / length
    nz = rng.standard_normal(n); out = np.zeros(n); seg = 2048
    for s in range(0, n, seg):           # sweeping band-pass noise
        f = 400 + 6000 * k[s] ** 2
        out[s:s + seg] = _bp(nz[s:s + seg], f * 0.7, min(f * 1.4, sr / 2 * 0.9), sr)[:len(out[s:s + seg])]
    tone = np.sin(2 * np.pi * np.cumsum(110 + 330 * k ** 2) / sr) * 0.3
    return (out * 0.5 + tone) * k ** 2

def saw(freq, n, sr, detune=0.0, phase=0.0):
    t = np.arange(n) / sr; f = freq * (1 + detune)
    return 2 * ((t * f + phase) % 1.0) - 1

def make_track(dur, bpm=104, key="E", minor=True, seed=1, hits=(), build_end=1.0, sr=48000, style=None):
    rng = np.random.default_rng(seed)
    styles = ["pulse", "halftime", "stomp"]
    style = style or styles[seed % 3]
    n = int(dur * sr); beat = 60.0 / bpm; s16 = beat / 4
    root = 40 + NOTES[key] if NOTES[key] <= 7 else 28 + NOTES[key]       # bass root around E1-G2
    scale = SCALE_MIN if minor else SCALE_MAJ
    prog = (PROGS_MIN if minor else PROGS_MAJ)[rng.integers(0, len(PROGS_MIN if minor else PROGS_MAJ))]
    drums = np.zeros(n); bass = np.zeros(n); chords = np.zeros(n); fx = np.zeros(n)
    K = kick(sr, rng); SN = snare(sr, rng, clap=(style != "stomp")); H = hat(sr, rng); HO = hat(sr, rng, True)
    hat_mask = rng.random(16) < (0.55 if style == "halftime" else 0.75)
    ghost = rng.random(16) < 0.18
    steps = int(dur / s16) + 1
    for st in range(steps):
        tt = st * s16; i = int(tt * sr); b16 = st % 16; bar = st // 16
        intro = tt < build_end
        # kick
        if style == "pulse": kpat = b16 in (0, 4, 8, 12) or (b16 == 14 and bar % 2 == 1)
        elif style == "halftime": kpat = b16 in (0, 7, 10)
        else: kpat = b16 in (0, 3, 8, 11) or (b16 == 14 and bar % 2 == 0)
        if kpat and not (intro and b16 not in (0, 8)): _add(drums, i, K, 0.9)
        # snare / clap
        snpat = b16 == 8 if style == "halftime" else b16 in (4, 12)
        if snpat and not intro: _add(drums, i, SN, 0.7)
        if ghost[b16] and not intro and not snpat: _add(drums, i, SN, 0.12)
        # hats
        if hat_mask[b16] and b16 % 2 == 0: _add(drums, i, H, 0.8 if b16 % 4 == 2 else 0.45)
        elif hat_mask[b16] and not intro: _add(drums, i, H, 0.25)
        if b16 == 14 and bar % 2 == 1 and not intro: _add(drums, i, HO, 0.5)
        # muted bass: 8ths (pulse/stomp) or syncopated (halftime) on the chord root
        deg = prog[(bar) % len(prog)]
        note = root + scale[deg] if scale[deg] < 8 else root + scale[deg] - 12
        bpat = (b16 % 2 == 0) if style != "halftime" else b16 in (0, 3, 6, 10, 11, 14)
        if bpat:
            ln = int(s16 * 1.6 * sr); t2 = np.arange(ln) / sr
            sq = np.sign(np.sin(2 * np.pi * _hz(note) * t2)) * 0.5 + np.sin(2 * np.pi * _hz(note) * t2)
            y = _lp(sq, 260 + 500 * np.exp(-0.0), sr, 2) * np.exp(-t2 * 9) * np.minimum(1, t2 / 0.004)
            _add(bass, i, y, 0.55 if not intro else 0.25)
        # chord stabs: on the "and" of beats 2 and 4 (+ variations)
        if b16 in ((6, 14) if style != "stomp" else (2, 10)) or (b16 == 0 and bar % 4 == 0):
            ln = int(beat * 0.9 * sr); t2 = np.arange(ln) / sr
            tri = [scale[(deg + k) % 7] + 12 * ((deg + k) // 7) for k in (0, 2, 4)]
            y = np.zeros(ln)
            for semi in tri:
                f = _hz(root + 24 + semi)
                y += saw(f, ln, sr, 0.004, rng.random()) + saw(f, ln, sr, -0.005, rng.random())
            y = _lp(y, 1400 + 1200 * rng.random(), sr, 2) * np.exp(-t2 * 6) * np.minimum(1, t2 / 0.006)
            _add(chords, i, y, 0.09)
    # intro filter: opens up at build_end
    t = np.arange(n) / sr
    open_ = np.clip((t - (build_end - 0.6)) / 0.6, 0, 1)
    mix_c = _lp(chords, 500, sr) * (1 - open_) + chords * open_
    mix_b = bass
    r = riser(sr, rng, max(0.4, build_end)); _add(fx, int((build_end - len(r) / sr) * sr), r, 0.35)
    _add(fx, int(build_end * sr), metal_hit(sr, rng), 0.35)
    for h in hits:
        _add(fx, int(h * sr), metal_hit(sr, rng), 0.6)
        _add(fx, int(h * sr), K, 0.8)
    # gentle sidechain pump from the kick grid
    pump = np.ones(n)
    for st in range(steps):
        if st % 4 == 0:
            i = int(st * s16 * sr); ln = int(beat * 0.5 * sr); tt = np.arange(ln) / sr
            seg = 1 - 0.45 * np.exp(-tt * 14); m = min(ln, n - i)
            if m > 0: pump[i:i + m] = np.minimum(pump[i:i + m], seg[:m])
    y = drums * 0.9 + mix_b * pump + mix_c * pump + fx
    y = np.tanh(y * 1.2)
    fo = int(0.8 * sr); y[-fo:] *= np.linspace(1, 0, fo)
    return y / (np.abs(y).max() + 1e-9) * 0.9

def write_wav(path, y, sr=48000):
    st = np.stack([y, y], 1) if y.ndim == 1 else y
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    out, dur, bpm, key, minor, seed = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5] == "1", int(sys.argv[6])
    style = sys.argv[7] if len(sys.argv) > 7 else None
    write_wav(out, make_track(dur, bpm, key, minor, seed, style=style))

# =====================================================================================================
# CHIPTUNE mode (PACAR PIXEL videos): square/pulse lead, square arpeggio, triangle bass, noise drums.
# Tempo and energy follow the slow-mo ramp: sections = [(t0, t1, bpm, level), ...], level 0..5
#   0 = soft arpeggio only (hook + loop end, identical so the Short loops), 1 = + triangle bass + kick,
#   2 = + noise snare, 3 = + hats + pulse lead, 4 = + 16th hats + octave arp, 5 = everything, harder.
# hits = times of the "x2" steps: noise crash + down-sweep land there.
#     y = make_chiptune(22.5, sections, key="D", minor=True, seed=4, hits=[6.3, 8.3])
# Vary key, seed (motif + progression), and section bpms per video. Original, generated here, no samples.
# =====================================================================================================
def _pulse(f, n, sr, duty=0.5, ph=0.0):
    t = np.arange(n) / sr; return np.where(((t * f + ph) % 1.0) < duty, 1.0, -1.0)
def _tri(f, n, sr):
    t = np.arange(n) / sr; x = (t * f) % 1.0; q = np.round((4 * np.abs(x - 0.5) - 1) * 7) / 7   # 4-bit stepped triangle
    return q
def _env(n, sr, a=0.002, d=0.08, s=0.5, r=0.03):
    t = np.arange(n) / sr; e = np.minimum(1, t / a) * (s + (1 - s) * np.exp(-t / d))
    rn = int(r * sr)
    if rn and n > rn: e[-rn:] *= np.linspace(1, 0, rn)
    return e
def _noise8(n, rng, period=1):
    v = rng.choice([-1.0, 1.0], size=n // period + 1); return np.repeat(v, period)[:n]

def make_chiptune(dur, sections, key="D", minor=True, seed=1, hits=(), sr=48000):
    rng = np.random.default_rng(seed); n = int(dur * sr)
    scale = SCALE_MIN if minor else SCALE_MAJ
    prog = (PROGS_MIN if minor else PROGS_MAJ)[seed % len(PROGS_MIN if minor else PROGS_MAJ)]
    root = 38 + NOTES[key] if NOTES[key] <= 5 else 26 + NOTES[key]          # bass root D2-ish
    motif = [int(v) for v in rng.choice([0, 2, 4, 4, 7, 9, 7, 2, -3, 0, 4, 2], 8)]
    rhythm = rng.random(16) < 0.45; rhythm[0] = True
    pent = [0, 3, 5, 7, 10] if minor else [0, 2, 4, 7, 9]
    out = {k: np.zeros(n) for k in ("arp", "bass", "lead", "drum", "fx")}
    def sec(t):
        for a, b, bpm, lv in sections:
            if a <= t < b: return bpm, lv
        return sections[-1][2], sections[-1][3]
    t = 0.0; st = 0
    while t < dur:
        bpm, lv = sec(t); s16 = 15.0 / bpm; i = int(t * sr); b16 = st % 16; bar = st // 16
        deg = prog[bar % len(prog)]
        chord = [scale[(deg + k) % 7] + 12 * ((deg + k) // 7) for k in (0, 2, 4)]
        # arpeggio (always): 16ths, 12.5 % pulse, soft at level 0
        ln = int(s16 * 0.9 * sr); note = root + 24 + chord[st % 3] + (12 if lv >= 4 and (st // 3) % 2 else 0)
        y = _pulse(_hz(note), ln, sr, 0.125) * _env(ln, sr, d=0.05, s=0.25)
        out["arp"][i:i + ln] += y[:max(0, min(ln, n - i))] * (0.24 if lv == 0 else 0.13)
        if (lv >= 1 and b16 % 2 == 0) or (lv == 0 and b16 % 4 == 0):            # triangle bass 8ths (quarters at level 0)
            ln = int(s16 * 1.8 * sr); bn = root + chord[0] + (12 if b16 in (6, 14) else 0)
            y = _tri(_hz(bn), ln, sr) * _env(ln, sr, d=0.2, s=0.7)
            out["bass"][i:i + ln] += y[:max(0, min(ln, n - i))] * (0.45 if lv else 0.3)
        if lv >= 1 and (b16 in (0, 8) or (lv >= 3 and b16 in (4, 12)) or (lv >= 5 and b16 == 14)):   # kick
            ln = int(0.12 * sr); tt = np.arange(ln) / sr
            y = _pulse(1, ln, sr) * 0 + np.sign(np.sin(2 * np.pi * np.cumsum(160 * np.exp(-tt * 30) + 45) / sr)) * np.exp(-tt * 28)
            out["drum"][i:i + ln] += y[:max(0, min(ln, n - i))] * 0.5
        if lv >= 2 and b16 in (4, 12):                                          # noise snare
            ln = int(0.12 * sr); y = _noise8(ln, rng, 3) * np.exp(-np.arange(ln) / sr * 24)
            out["drum"][i:i + ln] += y[:max(0, min(ln, n - i))] * 0.30
        if (lv >= 3 and b16 % 2 == 1) or (lv >= 4 and b16 % 2 == 0 and b16 not in (4, 12)):   # hats
            ln = int(0.035 * sr); y = _noise8(ln, rng, 1) * np.exp(-np.arange(ln) / sr * 90)
            out["drum"][i:i + ln] += y[:max(0, min(ln, n - i))] * (0.12 if b16 % 2 else 0.07)
        if lv >= 3 and rhythm[b16]:                                             # pulse lead motif over the chord
            m = motif[(st // 2) % 8]; pn = root + 36 + chord[0] % 12 + pent[m % 5] + 12 * (m // 5)
            ln = int(s16 * 1.7 * sr); y = _pulse(_hz(pn), ln, sr, 0.25) * _env(ln, sr, d=0.12, s=0.5)
            vib = 1.0
            out["lead"][i:i + ln] += y[:max(0, min(ln, n - i))] * (0.10 if lv < 5 else 0.13)
        t += s16; st += 1
    for h in hits:                                                              # x2 hit: crash + down-sweep
        i = int(h * sr); ln = int(0.5 * sr); tt = np.arange(ln) / sr
        y = _noise8(ln, rng, 2) * np.exp(-tt * 7) * 0.35 + _pulse(1, ln, sr) * 0
        sw = np.sign(np.sin(2 * np.pi * np.cumsum(900 * np.exp(-tt * 9) + 80) / sr)) * np.exp(-tt * 10) * 0.25
        m = max(0, min(ln, n - i)); out["fx"][i:i + m] += (y + sw)[:m]
    y = out["arp"] + out["bass"] + out["lead"] + out["drum"] * 0.9 + out["fx"]
    y = _lp(y, 9000, sr, 2)                                                     # tame aliasing
    return y / (np.abs(y).max() + 1e-9) * 0.9
