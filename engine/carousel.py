"""Feed carousel (1080x1350 slides): an interesting mafia story told slide by slide.

spec = {"id": "...", "caption": "...", "slides": [
    {"kicker": "ИСТОРИЯ МАФИИ", "title": "...", "sub": "..."},   # cover (first slide)
    {"title": "...", "text": "..."},                               # story slides
    ...]}
A brand CTA slide is appended automatically as the last slide.
"""
import os
from PIL import ImageDraw
from .core import *
from .stills import _save

CW, CH = 1080, 1350

def _frame(img, d):
    frame_lines(d, CW, CH)

def _pager(d, i, n):
    tracked(d, CW / 2, CH - 118, f"{i:02d} / {n:02d}", F("sans", 24), MUTED + (255,), 0.4)

def _lines(d, text, font, maxw):
    out = []
    for para in text.split("\n"):
        out += wrap(para, font, maxw) if para.strip() else [""]
    return out

def cover(path, s, n):
    img = bg(w=CW, h=CH); d = ImageDraw.Draw(img); _frame(img, d)
    monogram(d, CW / 2, 230, 54)
    label(d, CW / 2, 350, s.get("kicker", "ИСТОРИЯ МАФИИ"), 28, GOLD, 0.6)
    f = F("serif", 104); lines = _lines(d, s["title"], f, CW - 240)
    while len(lines) > 4 and f.size > 64:
        f = F("serif", f.size - 8); lines = _lines(d, s["title"], f, CW - 240)
    lh = f.size * 1.12; y0 = 650 - lh * (len(lines) - 1) / 2
    for k, ln in enumerate(lines):
        last = k == len(lines) - 1 and len(lines) > 1
        fnt = F("serif_i", f.size) if last else f
        d.text((CW / 2, y0 + k * lh), ln, font=fnt, fill=(GOLD if last else IVORY) + (255,), anchor="mm")
    ornament(d, CW / 2, y0 + (len(lines) - 1) * lh + 110, 90)
    if s.get("sub"):
        fs = F("serif_i", 42); sl = _lines(d, s["sub"], fs, CW - 300)
        yy = y0 + (len(lines) - 1) * lh + 190
        for k, ln in enumerate(sl[:3]):
            d.text((CW / 2, yy + k * 58), ln, font=fs, fill=MUTED + (255,), anchor="mm")
    label(d, CW / 2, 1140, "ЛИСТАЙ  →", 26, GOLD, 0.5)
    _pager(d, 1, n); _save(img, path)

def story(path, s, i, n):
    img = bg(w=CW, h=CH); d = ImageDraw.Draw(img); _frame(img, d)
    x0 = 150
    d.text((x0, 250), f"{i - 1:02d}", font=F("serif_i", 110), fill=GOLD + (255,), anchor="ls")
    d.line((x0 + 150, 222, CW - 150, 222), fill=GOLD_DIM + (255,), width=1)
    ft = F("serif", 70); tl = _lines(d, s["title"], ft, CW - 300)
    while len(tl) > 2 and ft.size > 50:
        ft = F("serif", ft.size - 6); tl = _lines(d, s["title"], ft, CW - 300)
    y = 370
    for ln in tl:
        d.text((x0, y), ln, font=ft, fill=IVORY + (255,), anchor="lm"); y += ft.size * 1.15
    d.line((x0, y + 6, x0 + 90, y + 6), fill=GOLD + (255,), width=2); y += 70
    fb = F("sans_l", 48); bl = _lines(d, s["text"], fb, CW - 300)
    while y + len(bl) * fb.size * 1.6 > CH - 200 and fb.size > 30:
        fb = F("sans_l", fb.size - 2); bl = _lines(d, s["text"], fb, CW - 300)
    for ln in bl:
        d.text((x0, y + fb.size), ln, font=fb, fill=IVORY + (235,), anchor="ls"); y += fb.size * 1.6
    _pager(d, i, n); _save(img, path)

def cta(path, i, n, line):
    img = bg(w=CW, h=CH); d = ImageDraw.Draw(img); _frame(img, d)
    eye(d, 410, 300, 95, 46, 1.0, GOLD); eye(d, 670, 300, 95, 46, 1.0, GOLD)
    f = F("serif", 76); ll = _lines(d, line, f, CW - 260)
    y = 520 - (len(ll) - 1) * 48
    for k, ln in enumerate(ll):
        last = k == len(ll) - 1 and len(ll) > 1
        d.text((CW / 2, y), ln, font=F("serif_i", 76) if last else f, fill=(GOLD if last else IVORY) + (255,), anchor="mm"); y += 96
    ornament(d, CW / 2, y + 20, 100)
    label(d, CW / 2, y + 110, f'{BRAND["day"]} · {BRAND["time"]}', 36, IVORY, 0.4)
    label(d, CW / 2, y + 175, BRAND["place"], 32, GOLD, 0.65)
    outline_button(d, CW / 2, 1050, "Запись: " + BRAND["signup"], 680, 100, GOLD, 30)
    tracked(d, CW / 2, 1150, BRAND["handle"], F("sans", 30), MUTED + (255,), 0.12)
    _pager(d, i, n); _save(img, path)

def make_carousel(spec, out_dir, prefix):
    slides = spec["slides"]; n = len(slides) + 1; paths = []
    for i, s in enumerate(slides, 1):
        p = os.path.join(out_dir, f"{prefix}_carousel_{i:02d}.jpg")
        (cover(p, s, n) if i == 1 else story(p, s, i, n)); paths.append(p)
    p = os.path.join(out_dir, f"{prefix}_carousel_{n:02d}.jpg")
    cta(p, n, n, spec.get("cta_line", "А у нас мафию вычисляют за один вечер")); paths.append(p)
    return paths
