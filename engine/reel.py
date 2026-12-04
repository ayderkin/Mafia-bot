"""Reels: a spec (list of scenes) -> 1080x1920 30fps mp4 with generated soundtrack.
Premium-minimal style: ink-green, brass gold hairlines, serif headlines, calm motion.

Scene types and their fields (all text fields optional, sensible defaults):
  clock : top, time, l1, l2, notif_title, notif
  city  : number, label, l1, l2
  table : l1, l2, small
  flip  : l1, l2, roles (list, last one lands with a hit), small
  wake  : serif, l1, l2, small
  seat  : l1, l2, seat_label
  text  : l1, l2, small            (plain kinetic text)
  end   : cta                       (brand end card; always last)
Every scene has 'dur' in seconds (use multiples of 0.5; 2.5-4).
"""
import math, random, os, subprocess, wave, json
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw
from .core import *

# ---------------- city: gold line-art skyline ----------------
random.seed(3)
BUILD = []
_x = -20
while _x < W + 20:
    bw = random.randint(70, 150); BUILD.append([_x, bw, random.randint(200, 560), random.random()]); _x += bw + random.randint(-6, 10)
MID = min(range(len(BUILD)), key=lambda i: abs(BUILD[i][0] - 610)); BUILD[MID][2] = 700; BUILD[MID][1] = 120
WINS = [(bi, wx, wy, random.random()) for bi, (bx, bw, bh, _) in enumerate(BUILD) for wy in range(40, bh - 20, 56) for wx in range(18, bw - 22, 34)]
BASE = 1560

def draw_city(img, t, light_amt=1.0):
    lay = layer(); d = ImageDraw.Draw(lay)
    ps = []
    for i, (bx, bw, bh, r) in enumerate(BUILD):
        p = eo(prog(t, r * 0.35, r * 0.35 + 0.9)); ps.append(p); h = bh * p
        d.rectangle((bx, BASE - h, bx + bw, BASE), fill=INK + (255,), outline=GOLD_DIM + (255,), width=2)
        if i == MID and p > 0.95:
            d.line([(bx + 40, BASE - h), (bx + bw / 2, BASE - h - 150), (bx + bw - 40, BASE - h)], fill=GOLD_DIM + (255,), width=2)
            d.line((bx + bw / 2, BASE - h - 150, bx + bw / 2, BASE - h - 240), fill=GOLD + (255,), width=2)
    for (bi, wx, wy, r) in WINS:
        bx, bw, bh, _ = BUILD[bi]
        if wy > bh * ps[bi] - 20 or r >= light_amt * 0.4: continue
        d.rectangle((bx + wx, BASE - wy - 14, bx + wx + 8, BASE - wy), fill=GOLD + (170 if r > 0.05 else 70,))
    d.line((0, BASE, W, BASE), fill=GOLD + (255,), width=2)
    comp(img, lay)

# ---------------- table: top-down, felt + brass rim ----------------
TC, TR, SEATS = (540, 1180), 300, 10
def seat_pos(i, r=440):
    ang = math.pi / 2 + i * 2 * math.pi / SEATS
    return TC[0] + r * math.cos(ang), TC[1] + r * math.sin(ang) * 0.92, ang
CARD = Image.new("RGBA", (84, 120), (0, 0, 0, 0)); _cd = ImageDraw.Draw(CARD)
_cd.rounded_rectangle((0, 0, 83, 119), 8, fill=IVORY + (255,)); _cd.rounded_rectangle((6, 6, 77, 113), 5, outline=GOLD + (255,), width=2)
_cd.polygon([(42, 40), (54, 60), (42, 80), (30, 60)], outline=GOLD + (255,), width=2)
def tx(p, z, f): return f[0] + (p[0] - f[0]) * z, f[1] + (p[1] - f[1]) * z

def draw_table(img, t, mode, z=1.0, focus=TC, pulse=0.0, seat_label="ТЫ?"):
    lay = layer(); d = ImageDraw.Draw(lay); cx, cy = tx(TC, z, focus)
    for i in range(SEATS):
        if mode == "players" and i == 0: continue
        sx, sy, _ = seat_pos(i); sx, sy = tx((sx, sy), z, focus); r = 70 * z
        d.ellipse((sx - r, sy - r, sx + r, sy + r), outline=GOLD_DIM + (255,), width=2)
    R = TR * z
    d.ellipse((cx - R - 20 * z, cy - R * 0.92 - 20 * z, cx + R + 20 * z, cy + R * 0.92 + 20 * z), outline=GOLD + (255,), width=2)
    d.ellipse((cx - R, cy - R * 0.92, cx + R, cy + R * 0.92), fill=FELT + (255,), outline=GOLD_DIM + (255,), width=2)
    d.ellipse((cx - R * 0.72, cy - R * 0.66, cx + R * 0.72, cy + R * 0.66), outline=GOLD + (60,), width=1)
    comp(img, lay)
    if mode == "cards":
        for i in range(SEATS):
            p = eo(prog(t, 0.5 + i * 0.1, 1.05 + i * 0.1))
            if p <= 0: continue
            sx, sy, ang = seat_pos(i, 225)
            x = TC[0] + (sx - TC[0]) * p; y = TC[1] + (sy - TC[1]) * p
            c = CARD.rotate(-math.degrees(ang) + 90 + (1 - p) * 120, expand=True, resample=Image.BICUBIC)
            img.alpha_composite(c, (int(x - c.width / 2), int(y - c.height / 2)))
    if mode == "players":
        lay = layer(); d = ImageDraw.Draw(lay)
        for i in range(1, SEATS):
            p = eo(prog(t, 0.05 + i * 0.07, 0.5 + i * 0.07))
            if p <= 0.05: continue
            sx, sy, _ = seat_pos(i); sx, sy = tx((sx, sy), z, focus)
            a = int(230 * p); hr = 22 * z
            d.ellipse((sx - hr, sy - hr - 14 * z, sx + hr, sy + hr - 14 * z), outline=IVORY + (a,), width=2)
            d.arc((sx - 40 * z, sy + 12 * z, sx + 40 * z, sy + 92 * z), 200, 340, fill=IVORY + (a,), width=2)
        comp(img, lay)
        sx, sy, _ = seat_pos(0); sx, sy = tx((sx, sy), z, focus)
        lay = layer(); d = ImageDraw.Draw(lay); r = 74 * z
        d.ellipse((sx - r, sy - r, sx + r, sy + r), outline=GOLD + (255,), width=3)
        rr = r * (1 + 0.4 * pulse)
        d.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), outline=GOLD + (int(160 * (1 - pulse)),), width=2)
        d.text((sx, sy), seat_label, font=fit_font(seat_label, "serif_i", 50 * z, 2 * r - 20), fill=GOLD + (255,), anchor="mm")
        comp(img, lay)

def _headline(img, t, s, d1=0.1, d2=0.4, size1=96, size2=104, y1=290, y2=410):
    if s.get("l1"): kin(img, s["l1"], fit_font(s["l1"], "serif", size1, 940), 540, y1, t, d1, IVORY)
    if s.get("l2"): kin(img, s["l2"], fit_font(s["l2"], "serif_i", size2, 960), 540, y2, t, d2, GOLD)

def _small(img, t, text, y, t0):
    if not text: return
    lay = layer(); d = ImageDraw.Draw(lay)
    label(d, 540, y, text, 30, IVORY, 0.4, 940)
    comp(img, lay, prog(t, t0, t0 + 0.5))

def _orn(img, t, y, t0, half=110):
    p = eo(prog(t, t0, t0 + 0.6))
    if p <= 0: return
    lay = layer(); d = ImageDraw.Draw(lay); ornament(d, 540, y, int(16 + (half - 16) * p)); comp(img, lay, p)

# ---------------- scene renderers: fn(t, s) -> RGBA ----------------
def sc_clock(t, s):
    img = bg()
    lay = layer(); dl = ImageDraw.Draw(lay)
    dl.rounded_rectangle((150, 250, 930, 1700), 70, outline=GOLD_DIM + (255,), width=2)
    dl.rounded_rectangle((470, 290, 610, 312), 11, outline=GOLD_DIM + (255,), width=2)
    comp(img, lay, eo(prog(t, 0, 0.6)))
    lay = layer(); dl = ImageDraw.Draw(lay)
    label(dl, 540, 500, s.get("top", BRAND["day"]), 34, GOLD, 0.7)
    comp(img, lay, prog(t, 0.05, 0.45))
    parts = s.get("time", BRAND["time"]).split()
    hh, mm = parts[0].split(":"); ampm = parts[1] if len(parts) > 1 else ""
    big = F("serif", 250); sm = F("sans_m", 56); a = prog(t, 0, 0.5)
    lay = layer(); dl = ImageDraw.Draw(lay)
    wh, wm, wc = dl.textlength(hh, font=big), dl.textlength(mm, font=big), dl.textlength(":", font=big)
    wa = dl.textlength(ampm, font=sm) + 24 if ampm else 0
    x0 = 540 - (wh + wc + wm + wa) / 2; yc = 700 + (1 - eo(a)) * 20
    dl.text((x0, yc), hh, font=big, fill=IVORY + (255,), anchor="lm")
    if int(t * 2) % 2 == 0: dl.text((x0 + wh, yc - 8), ":", font=big, fill=GOLD + (255,), anchor="lm")
    dl.text((x0 + wh + wc, yc), mm, font=big, fill=IVORY + (255,), anchor="lm")
    if ampm: dl.text((x0 + wh + wc + wm + 24, yc + 72), ampm, font=sm, fill=GOLD + (255,), anchor="ls")
    comp(img, lay, a)
    _orn(img, t, 880, 0.4, 100)
    if s.get("l1"): kin(img, s["l1"], fit_font(s["l1"], "serif", 84, 720), 540, 1010, t, 0.55, IVORY)
    if s.get("l2"): kin(img, s["l2"], fit_font(s["l2"], "serif_i", 120, 720), 540, 1140, t, 0.9, GOLD)
    p = prog(t, 1.6, 2.1)
    if p > 0 and s.get("notif"):
        lay = layer(); dl = ImageDraw.Draw(lay); y = 1360 + (1 - eo(p)) * 60
        dl.rounded_rectangle((200, y, 880, y + 160), 24, fill=INK2 + (245,), outline=GOLD_DIM + (255,), width=2)
        dl.ellipse((232, y + 45, 302, y + 115), outline=GOLD + (255,), width=2)
        dl.text((267, y + 81), "M", font=F("serif_i", 40), fill=GOLD + (255,), anchor="mm")
        dl.text((330, y + 58), s.get("notif_title", "Сообщения"), font=F("sans_m", 32), fill=IVORY + (255,), anchor="lm")
        dl.text((330, y + 106), s["notif"], font=fit_font(s["notif"], "sans_l", 32, 520), fill=MUTED + (255,), anchor="lm")
        dl.text((850, y + 58), "сейчас", font=F("sans_l", 26), fill=MUTED + (255,), anchor="rm")
        comp(img, lay, p)
    return img

def sc_city(t, s):
    img = bg()
    draw_city(img, t, 0.3 + 0.7 * prog(t, 0.3, 1.6))
    lay = layer(); d = ImageDraw.Draw(lay)
    if "number" in s:
        n = int(int(s["number"]) * eo(prog(t, 0.1, 1.3)))
        d.text((540, 330), f"{n:,}".replace(",", " "), font=F("serif", 160), fill=IVORY + (255,), anchor="mm")
    if s.get("label"): label(d, 540, 470, s["label"], 32, GOLD, 0.55)
    comp(img, lay, prog(t, 0, 0.4))
    if s.get("l1"): kin(img, s["l1"], fit_font(s["l1"], "serif", 88, 940), 540, 640, t, 1.4, IVORY)
    if s.get("l2"): kin(img, s["l2"], fit_font(s["l2"], "serif_i", 112, 960), 540, 760, t, 1.75, GOLD)
    return img

def sc_table(t, s):
    img = bg(); draw_table(img, t, "cards")
    _headline(img, t, s, 0.15, 0.5)
    _small(img, t, s.get("small"), 1760, 1.7)
    return img

def _flip_times(n, dur):
    span = min(dur - 0.9, 0.5 * n + 0.1)
    return [0.35 + i * (span - 0.35) / max(1, n - 1) for i in range(n)] if n > 1 else [0.6]

def sc_flip(t, s):
    roles = s.get("roles", ["МИРНЫЙ", "ДОКТОР", "ШЕРИФ", "МАФИЯ"])
    ft = _flip_times(len(roles), s["dur"])
    last = roles[-1]
    img = bg()
    _headline(img, t, s, 0.05, 0.3, 100, 96)
    face = "back"; sx = 1.0
    for i, f in enumerate(ft):
        if t >= f: face = roles[i]
    for i, f in enumerate(ft):
        if f - 0.12 <= t < f + 0.12:
            sx = abs((t - f) / 0.12); face = (roles[i - 1] if i > 0 else "back") if t < f else roles[i]
    sx = max(sx, 0.02); enter = eo(prog(t, 0, 0.45)); scale = 0.92 + 0.08 * enter
    landed = face == last and t >= ft[-1]
    if landed: scale *= 1 + 0.025 * math.sin(prog(t, ft[-1] + 0.12, ft[-1] + 0.4) * math.pi)
    c = card_face(face); cw, ch = max(2, int(CW * sx * scale)), int(CH * scale)
    c2 = c.resize((cw, ch), Image.BICUBIC); y = 1080 + (1 - enter) * 120
    if landed:
        lay = layer(); d = ImageDraw.Draw(lay); p = eo(prog(t, ft[-1], ft[-1] + 0.6))
        m = 26 + 14 * p
        d.rounded_rectangle((540 - cw / 2 - m, y - ch / 2 - m, 540 + cw / 2 + m, y + ch / 2 + m), 36, outline=GOLD + (int(200 * p),), width=2)
        comp(img, lay)
    img.alpha_composite(c2, (int(540 - cw / 2), int(y - ch / 2)))
    _small(img, t, s.get("small"), 1600, ft[-1] + 0.4)
    return img

def sc_wake(t, s):
    img = bg()
    if s.get("serif"):
        lay = layer(); d = ImageDraw.Draw(lay)
        d.text((540, 820), s["serif"], font=fit_font(s["serif"], "serif_i", 92, 940), fill=IVORY + (255,), anchor="mm")
        comp(img, lay, prog(t, 0.1, 0.6) * (1 - prog(t, 1.0, 1.3)))
    o = eo(prog(t, 1.25, 1.75))
    if t >= 1.2:
        lay = layer(); d = ImageDraw.Draw(lay)
        eye(d, 400, 780, 110, 52, o, GOLD); eye(d, 680, 780, 110, 52, o, GOLD)
        comp(img, lay)
    if s.get("l1"): kin(img, s["l1"], fit_font(s["l1"], "serif", 100, 940), 540, 1040, t, 1.4, IVORY, per=0.0)
    if s.get("l2"): kin(img, s["l2"], fit_font(s["l2"], "serif_i", 200, 960), 540, 1220, t, 1.6, GOLD, per=0.0, rise=30)
    _orn(img, t, 1380, 1.9, 110)
    _small(img, t, s.get("small"), 1480, 2.1)
    return img

def sc_seat(t, s):
    img = bg()
    draw_table(img, t, "players", 1.0 + 0.08 * eio(prog(t, 0.2, s["dur"])), focus=(540, 1500), pulse=(t * 1.2) % 1.0, seat_label=s.get("seat_label", "ТЫ?"))
    _headline(img, t, s)
    return img

def sc_text(t, s):
    img = bg()
    lay = layer(); d = ImageDraw.Draw(lay); frame_lines(d, W, H, 60); comp(img, lay, prog(t, 0, 0.6))
    if s.get("l1"): kin(img, s["l1"], fit_font(s["l1"], "serif", 110, 920), 540, 820, t, 0.1, IVORY)
    if s.get("l2"): kin(img, s["l2"], fit_font(s["l2"], "serif_i", 150, 940), 540, 980, t, 0.45, GOLD)
    _orn(img, t, 1120, 0.8, 110)
    _small(img, t, s.get("small"), 1210, 1.1)
    return img

def sc_end(t, s):
    img = bg()
    lay = layer(); d = ImageDraw.Draw(lay)
    m = 60; L = (2 * (W - 2 * m) + 2 * (H - 2 * m)) * eio(prog(t, 0, 1.0))
    for (a, b) in [((m, m), (W - m, m)), ((W - m, m), (W - m, H - m)), ((W - m, H - m), (m, H - m)), ((m, H - m), (m, m))]:
        if L <= 0: break
        sl = math.dist(a, b); f = min(1, L / sl)
        d.line((a[0], a[1], a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), fill=GOLD_DIM + (255,), width=2); L -= sl
    comp(img, lay)
    lay = layer(); d = ImageDraw.Draw(lay); monogram(d, 540, 400, 62); comp(img, lay, prog(t, 0.05, 0.45))
    lay = layer(); d = ImageDraw.Draw(lay); wordmark(d, 540, 640, 190); comp(img, lay, eo(prog(t, 0.2, 0.7)))
    lay = layer(); d = ImageDraw.Draw(lay)
    label(d, 540, 1060, f'КАЖДУЮ ПЯТНИЦУ · {BRAND["time"]}', 38, IVORY, 0.4)
    label(d, 540, 1130, BRAND["place"], 34, GOLD, 0.65)
    comp(img, lay, prog(t, 0.6, 1.0))
    cta = s.get("cta", "ЗАПИШИСЬ НА ИГРУ")
    lay = layer(); d = ImageDraw.Draw(lay)
    outline_button(d, 540, 1380, cta, 720, 120, GOLD, 40)
    comp(img, lay, prog(t, 0.9, 1.3))
    lay = layer(); d = ImageDraw.Draw(lay)
    d.text((540, 1520), BRAND["signup"], font=F("serif_i", 44), fill=IVORY + (230,), anchor="mm")
    tracked(d, 540, 1620, BRAND["handle"], F("sans", 34), MUTED + (255,), 0.12)
    comp(img, lay, prog(t, 1.1, 1.5))
    return img

RENDER = {"clock": sc_clock, "city": sc_city, "table": sc_table, "flip": sc_flip, "wake": sc_wake, "seat": sc_seat, "text": sc_text, "end": sc_end}

def frame(spec, si, fi):
    s = spec["scenes"][si]; t = fi / FPS
    img = RENDER[s["type"]](t, s)
    fade = (1 - eio(prog(t, 0, 0.25))) if si > 0 else 0   # soft dip from ink between scenes
    return post(img, si * 1000 + fi, fade)

def _render_scene(args):
    spec, si, outdir = args
    n = int(round(spec["scenes"][si]["dur"] * FPS))
    tmp = os.path.join(outdir, f"_scene{si}.tmp.mp4"); final = os.path.join(outdir, f"_scene{si}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for fi in range(n): p.stdin.write(frame(spec, si, fi).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise RuntimeError(f"ffmpeg failed on scene {si}")
    os.replace(tmp, final); return final

# ---------------- audio ----------------
SR = 44100
def build_audio(spec, path, seed=1):
    from scipy.signal import butter, sosfilt, fftconvolve
    rng = np.random.default_rng(seed)
    starts, t0 = [], 0.0
    for s in spec["scenes"]: starts.append(t0); t0 += s["dur"]
    DUR = t0; N = int(SR * DUR); dry = np.zeros(N); send = np.zeros(N)
    tt = lambda d: np.arange(int(SR * d)) / SR
    def add(buf, st, sig, g=1.0):
        i = int(st * SR); j = min(N, i + len(sig))
        if 0 <= i < N: buf[i:j] += sig[: j - i] * g
    lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
    hp = lambda x, f: sosfilt(butter(2, f, "high", fs=SR, output="sos"), x)
    bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
    note = lambda n: 440 * 2 ** ((n - 69) / 12)
    def kick(g=1.0):
        t = tt(0.45); f = 45 + 95 * np.exp(-t * 28)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) * g + hp(rng.normal(0, 1, len(t)), 3000) * np.exp(-t * 180) * 0.15
    def clap():
        t = tt(0.25); env = np.exp(-t * 22); env[: int(0.012 * SR)] *= 1.6
        return bp(rng.normal(0, 1, len(t)), 900, 3500) * env * 0.5
    def hat(o=False):
        t = tt(0.2 if o else 0.05); return hp(rng.normal(0, 1, len(t)), 7000) * np.exp(-t * (18 if o else 90)) * 0.22
    def tick():
        t = tt(0.03); return (hp(rng.normal(0, 1, len(t)), 2500) * 0.5 + np.sin(2 * np.pi * 1800 * t)) * np.exp(-t * 300) * 0.5
    _pc = {}
    def pluck(f, d=0.9, g=0.35):
        k = (round(f, 2), d)
        if k not in _pc:
            n = int(SR * d); p = int(SR / f); b = rng.uniform(-1, 1, p); out = np.zeros(n)
            for i in range(n):
                out[i] = b[i % p]; b[i % p] = 0.996 * 0.5 * (b[i % p] + b[(i + 1) % p])
            _pc[k] = lp(out, 3500)
        return _pc[k] * g
    def bass(f, d=0.45, g=0.5):
        t = tt(d); s = np.sign(np.sin(2 * np.pi * f * t)) * 0.4 + np.sin(2 * np.pi * f * t)
        return lp(s, 400) * np.minimum(1, t / 0.005) * np.exp(-t * 3) * g
    def boom(g=1.0, d=2.5):
        t = tt(d); f = 32 + 40 * np.exp(-t * 5)
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6) + lp(rng.normal(0, 1, len(t)), 600) * np.exp(-t * 4) * 0.6) * g
    def whoosh(d=0.45, g=0.35):
        t = tt(d); n = rng.normal(0, 1, len(t)); x = t / d
        return (lp(n, 900) * (1 - x) + bp(n, 1500, 6000) * x) * x ** 2.2 * g
    def riser(d, g=0.3):
        t = tt(d); x = t / d
        return (bp(rng.normal(0, 1, len(t)), 2000, 9000) * x ** 2 + np.sin(2 * np.pi * np.cumsum(150 + 650 * x ** 2) / SR) * 0.3 * x ** 2) * g
    def bell(f, g=0.25, d=2.5):
        t = tt(d); return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t)) * np.exp(-t * 2.2) * g
    def pad(freqs, d, g=0.12):
        t = tt(d); s = np.zeros(len(t))
        for f in freqs:
            for det in (-0.6, 0.6):
                ph = (f + det) * t; s += 2 * (ph - np.floor(ph + 0.5))
        return lp(s, 1400) * np.minimum(1, t / 0.3) * np.minimum(1, np.maximum(0, d - t) / 1.2) * g

    PROG = [([57, 60, 64, 69], 33), ([57, 60, 64, 72], 33), ([53, 57, 60, 65], 29), ([52, 56, 59, 64], 28)]
    tA = tt(DUR)
    drone = lp(np.sin(2 * np.pi * 55 * tA) + 0.5 * np.sin(2 * np.pi * 82.41 * tA) + 0.3 * np.sin(2 * np.pi * 110.3 * tA) + 0.15 * rng.normal(0, 1, N), 300)
    denv = np.full(N, 0.25); denv[: int(1.5 * SR)] = np.linspace(0, 0.25, int(1.5 * SR))[: min(N, int(1.5 * SR))]

    def groove(a, b, full=False):
        bar = 0
        for sec in np.arange(a, b - 0.01, 1.0):
            notes, bn = PROG[bar % 4]; bar += 1
            for k in range(4):
                tb = sec + k * 0.25
                if tb < b: add(dry, tb, pluck(note(notes[k]), 0.6, 0.22)); add(send, tb, pluck(note(notes[k]), 0.6, 0.12))
            for k in range(2):
                tb = sec + 0.5 + k * 0.25
                if tb < b: add(dry, tb, pluck(note(notes[3 - k] + 12), 0.5, 0.12))
            add(dry, sec, bass(note(bn), 0.45))
            if sec + 0.5 < b: add(dry, sec + 0.5, bass(note(bn), 0.4, 0.4))
        for bt in np.arange(a, b - 0.01, 0.5): add(dry, bt, kick(0.85 if full or (bt - a) % 1 == 0 else 0.55))
        for bt in np.arange(a + 0.25, b - 0.01, 0.5): add(dry, bt, hat(full and (bt - a) % 1 > 0.6))
        if full:
            for bt in np.arange(a + 0.5, b - 0.01, 1.0): add(dry, bt, clap()); add(send, bt, clap(), 0.5)

    for i, (s, st) in enumerate(zip(spec["scenes"], starts)):
        d = s["dur"]; ty = s["type"]
        if i > 0 and ty != "end": add(dry, st - 0.45, whoosh())
        if ty == "clock":
            for k in range(int(d * 2)): add(dry, st + k * 0.5, tick(), 0.6 if k % 2 == 0 else 0.4)
            if s.get("notif"):
                for o, n in ((1.65, 88), (1.78, 93)): add(send, st + o, bell(note(n), 0.18, 1.2)); add(dry, st + o, bell(note(n), 0.12, 1.2))
        elif ty == "city":
            for b in np.arange(0, d - 0.1, 1.0): add(dry, st + b, kick(0.7)); add(dry, st + b + 0.18, kick(0.45))
            if "number" in s:
                tc = 0.1
                while tc < 1.2: add(dry, st + tc, tick(), 0.25); tc += 0.03 + 0.08 * ((tc - 0.1) / 1.1) ** 2
            add(send, st + 1.8, pluck(note(45), 1.5, 0.4))
            for n in (57, 60, 64): add(dry, st + 1.8, pluck(note(n), 1.2, 0.27))
        elif ty in ("table", "flip"):
            groove(st, st + d)
            if ty == "table":
                for k in range(10): add(dry, st + 0.55 + k * 0.09, whoosh(0.12, 0.12))
            else:
                ft = _flip_times(len(s.get("roles", [0, 0, 0, 0])), d)
                for f in ft: add(dry, st + f, tick(), 0.9); add(dry, st + f, whoosh(0.1, 0.15))
                add(dry, st + ft[-1] + 0.1, boom(0.9, 1.4)); add(send, st + ft[-1] + 0.1, clap(), 0.8)
        elif ty == "text":
            groove(st, st + d)
            add(dry, st + 0.45, boom(0.6, 1.2))
        elif ty == "wake":
            denv[int(st * SR): int((st + d) * SR)] = 0.05
            if s.get("serif"): add(send, st + 0.1, bell(note(81), 0.22, 3.0)); add(dry, st + 0.1, bell(note(81), 0.1, 3.0))
            add(dry, st + 1.25, boom(0.7, 1.5)); add(dry, st + 1.5, boom(1.0, 2.0)); add(send, st + 1.5, pluck(note(45), 1.5, 0.5))
            add(dry, st + 1.5, pad([note(45), note(48), note(52)], 1.4, 0.1)); add(dry, st + 1.8, riser(max(0.5, d - 1.8), 0.35))
        elif ty == "seat":
            groove(st, st + d, full=True)
        elif ty == "end":
            add(dry, st - 0.45, whoosh(0.45, 0.4))
            add(dry, st, boom(1.0, 3.0)); add(dry, st, kick(1.0)); add(send, st, clap(), 1.0)
            add(dry, st + 0.18, kick(0.8)); add(send, st + 0.18, clap(), 0.6)
            add(dry, st, pad([note(45), note(57), note(60), note(64)], d, 0.14))
            for n in (57, 64, 69): add(send, st, pluck(note(n), 2.0, 0.32))
            for k, n in enumerate([69, 72, 76, 81]): add(send, st + 1.0 + k * 0.25, pluck(note(n), 1.2, 0.18))
    dry += drone * lp(denv, 5)
    ir_t = tt(2.2); ir = lp(rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t / 0.45), 5000); ir /= np.sqrt(np.sum(ir ** 2))
    wet = fftconvolve(send, ir)[:N]
    mix = np.tanh((dry + send * 0.7 + wet * 0.55) * 1.1)
    mix *= np.interp(tA, [0, max(0, DUR - 1.5), DUR], [1, 1, 0]); mix /= np.max(np.abs(mix)) / 0.89
    R = np.concatenate([np.zeros(300), wet[:-300]]) * 0.05 + mix
    R /= max(1, np.max(np.abs(R)) / 0.89)
    st2 = np.stack([mix, R], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st2 * 32767).astype(np.int16).tobytes())

def make_reel(spec, out_path, workdir, procs=2):
    os.makedirs(workdir, exist_ok=True)
    if spec["scenes"][-1]["type"] != "end": spec["scenes"].append({"type": "end", "dur": 4.0})
    with Pool(procs) as pool:
        files = pool.map(_render_scene, [(spec, i, workdir) for i in range(len(spec["scenes"]))])
    lst = os.path.join(workdir, "_list.txt")
    with open(lst, "w") as f:
        for p in files: f.write(f"file '{os.path.abspath(p)}'\n")
    vid = os.path.join(workdir, "_video.mp4"); wav = os.path.join(workdir, "_music.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True)
    build_audio(spec, wav)
    tmp = out_path + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out_path)
    for p in files + [lst, vid, wav]:
        try: os.remove(p)
        except OSError: pass
    return out_path
