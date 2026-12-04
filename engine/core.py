"""Brand core for MAFIA NYC content: palette, fonts, drawing helpers.

Style: premium minimalism — deep bottle-green ink, brass gold, ivory, thin hairlines,
Lora (serif antiqua) for headlines, Montserrat (wide-tracked caps) for labels. Lots of air.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 30
INK = (13, 19, 17)          # background: deep green-black
INK2 = (24, 36, 31)         # lifted background tone
IVORY = (236, 229, 214)     # main text
GOLD = (197, 165, 106)      # accent: brass
GOLD_DIM = (112, 96, 66)    # hairlines, frames
MUTED = (128, 134, 124)     # secondary text
FELT = (20, 48, 38)         # table felt

# legacy names (older code / specs)
BLACK, CREAM, RED, DIM = INK, IVORY, GOLD, MUTED

BRAND = {
    "name": "MAFIA NYC",
    "handle": "@thedonstablemafia",
    "day": "ПЯТНИЦА",
    "time": "7:00 PM",
    "place": "МАНХЭТТЕН",
    "signup": "директ или Telegram",
}

# Fonts are bundled in ./fonts (OFL). Override dir with env MAFIA_FONT_DIR.
_FD = os.environ.get("MAFIA_FONT_DIR", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts"))
_FILES = {
    # name: (file, variation weight)
    "serif": ("Lora-Variable.ttf", b"Regular"), "serif_m": ("Lora-Variable.ttf", b"Medium"),
    "serif_sb": ("Lora-Variable.ttf", b"SemiBold"),
    "serif_i": ("Lora-Italic-Variable.ttf", b"Regular"), "serif_im": ("Lora-Italic-Variable.ttf", b"Medium"),
    "sans_l": ("Montserrat-Variable.ttf", b"Light"), "sans": ("Montserrat-Variable.ttf", b"Regular"),
    "sans_m": ("Montserrat-Variable.ttf", b"Medium"), "sans_sb": ("Montserrat-Variable.ttf", b"SemiBold"),
}
_ALIAS = {"black": "serif", "bold": "sans_sb", "semi": "sans_m", "med": "sans", "light": "sans_l"}
_fc = {}
def F(name, size):
    name = _ALIAS.get(name, name)
    k = (name, int(size))
    if k not in _fc:
        fn, var = _FILES[name]
        f = ImageFont.truetype(os.path.join(_FD, fn), int(size))
        try: f.set_variation_by_name(var)
        except Exception: pass
        _fc[k] = f
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def eo(p): return 1 - (1 - p) ** 3
def eio(p): return 3 * p * p - 2 * p * p * p
def eback(p):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2

def layer(w=W, h=H): return Image.new("RGBA", (w, h), (0, 0, 0, 0))
def bg(color=INK, w=W, h=H):
    img = Image.new("RGBA", (w, h), color + (255,))
    img.alpha_composite(radial(w // 2, int(h * 0.42), int(max(w, h) * 0.75), INK2, 0.9, w, h))
    return img

def comp(img, lay, alpha=1.0):
    if alpha <= 0: return
    if alpha < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(lay)

def glow(img, lay, strength=1.0, radius=18):
    """Soft halo (kept very subtle in this style)."""
    w, h = img.size
    small = lay.reduce(4).filter(ImageFilter.GaussianBlur(radius / 4))
    big = small.resize((w, h), Image.BILINEAR)
    rgb = Image.new("RGB", (w, h)); rgb.paste(big, mask=big.getchannel("A"))
    rgb = rgb.point(lambda v: int(min(255, v * 0.35 * strength)))
    img.paste(ImageChops.add(img.convert("RGB"), rgb).convert("RGBA"))

def tw(text, font, track):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    return sum(d.textlength(c, font=font) for c in text) + track * font.size * (len(text) - 1)

def tracked(d, cx, y, text, font, fill, track=0.25, anchor_y="m"):
    widths = [d.textlength(c, font=font) for c in text]
    total = sum(widths) + track * font.size * (len(text) - 1)
    x = cx - total / 2
    for c, w in zip(text, widths):
        d.text((x, y), c, font=font, fill=fill, anchor="l" + anchor_y)
        x += w + track * font.size

def label(d, cx, y, text, size=30, fill=GOLD, track=0.45, maxw=900, name="sans_m"):
    """Small wide-tracked caps label, auto-shrinks to maxw."""
    text = text.upper()
    while size > 18 and tw(text, F(name, size), track) > maxw: size -= 2
    tracked(d, cx, y, text, F(name, size), fill + (255,) if len(fill) == 3 else fill, track)

def fit_font(text, name, size, maxw):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    while size > 20 and d.textlength(text, font=F(name, size)) > maxw: size -= 4
    return F(name, size)

def wrap(text, font, maxw):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    text = text.replace(" — ", "\u00a0— ").replace(" – ", "\u00a0– ")   # never start a line with a dash
    lines, cur = [], ""
    for w in [x for x in text.split(" ") if x]:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=font) <= maxw: cur = trial
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def kin(img, text, font, cx, y, t, t0, color, per=0.08, dur=0.5, rise=22, glow_it=False):
    """Word-by-word soft rise-in text, centred on cx."""
    words = text.split(" ")
    d0 = ImageDraw.Draw(img)
    sp = d0.textlength(" ", font=font)
    ws = [d0.textlength(w, font=font) for w in words]
    x = cx - (sum(ws) + sp * (len(words) - 1)) / 2
    lay = layer(*img.size); d = ImageDraw.Draw(lay); any_ = False
    for i, (w, wl) in enumerate(zip(words, ws)):
        p = prog(t, t0 + i * per, t0 + i * per + dur)
        if p > 0:
            any_ = True
            d.text((x, y + (1 - eo(p)) * rise), w, font=font, fill=color + (int(255 * clamp(p * 1.3)),), anchor="lm")
        x += wl + sp
    if any_: comp(img, lay)

_rad_cache = {}
def radial(cx, cy, r, color, alpha=1.0, w=W, h=H):
    key = (cx, cy, r, color, round(alpha, 3), w, h)
    if key in _rad_cache: return _rad_cache[key]
    yy, xx = np.ogrid[0:h, 0:w]
    a = np.clip(1 - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r, 0, 1) ** 2 * alpha
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = (a * 255).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    if len(_rad_cache) < 64: _rad_cache[key] = im
    return im

_post = {}
def _post_assets(w, h):
    if (w, h) not in _post:
        yy, xx = np.ogrid[0:h, 0:w]
        dd = np.sqrt(((xx - w / 2) / (w * 0.62)) ** 2 + ((yy - h / 2) / (h * 0.62)) ** 2)
        vig = np.clip(1.05 - dd ** 2 * 0.35, 0.55, 1.0)[..., None].astype(np.float32)
        rng = np.random.default_rng(7)
        grain = [rng.normal(0, 3.2, (h // 2 + 1, w // 2 + 1)).astype(np.float32) for _ in range(6)]
        _post[(w, h)] = (vig, grain)
    return _post[(w, h)]

def post(img, fi=0, flash=0.0, shake=(0, 0)):
    """Soft vignette + fine grain + optional fade from ink. Returns uint8 RGB array."""
    w, h = img.size
    vig, grain = _post_assets(w, h)
    a = np.asarray(img.convert("RGB")).astype(np.float32) * vig
    a += grain[fi % 6].repeat(2, 0).repeat(2, 1)[:h, :w, None]
    if flash > 0: a = a * (1 - flash) + np.array(INK, np.float32) * flash
    return np.clip(a, 0, 255).astype(np.uint8)

# ---------- shared motifs ----------
def frame_lines(d, w, h, m=56, col=GOLD_DIM, inner=True):
    d.rectangle((m, m, w - m, h - m), outline=col + (255,), width=2)
    if inner:
        d.rectangle((m + 12, m + 12, w - m - 12, h - m - 12), outline=col + (110,), width=1)

def ornament(d, cx, y, half=90, col=GOLD):
    """thin line — diamond — thin line"""
    d.line((cx - half, y, cx - 16, y), fill=col + (255,), width=2)
    d.line((cx + 16, y, cx + half, y), fill=col + (255,), width=2)
    d.polygon([(cx, y - 8), (cx + 8, y), (cx, y + 8), (cx - 8, y)], outline=col + (255,), width=2)

def monogram(d, cx, cy, r=60, col=GOLD, letter="M"):
    """Thin double ring with an italic serif letter."""
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col + (255,), width=2)
    d.ellipse((cx - r + 9, cy - r + 9, cx + r - 9, cy + r - 9), outline=col + (130,), width=1)
    d.text((cx, cy + r * 0.04), letter, font=F("serif_i", int(r * 1.05)), fill=col + (255,), anchor="mm")

def wordmark(d, cx, y, size=150, col=IVORY, sub_col=GOLD):
    """MAFIA (tracked serif caps) + ornament + N Y C (tracked sans)."""
    tracked(d, cx, y, "MAFIA", F("serif", size), col + (255,), 0.14)
    ornament(d, cx, y + size * 0.72, int(size * 0.9), sub_col)
    tracked(d, cx, y + size * 1.12, "NEW YORK CITY", F("sans_m", int(size * 0.2)), sub_col + (255,), 0.75)

def outline_button(d, cx, cy, text, w=640, h=104, col=GOLD, size=34):
    text = text.upper()
    d.rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), outline=col + (255,), width=2)
    while size > 20 and tw(text, F("sans_sb", size), 0.3) > w - 70: size -= 2
    tracked(d, cx, cy, text, F("sans_sb", size), col + (255,), 0.3)

# kept for compatibility: the hat is now a small monogram
def hat(d, cx, cy, s, col, band=None):
    monogram(d, cx, cy - 40 * s, int(80 * s), col[:3] if len(col) == 4 else col)

def eye(d, cx, cy, w, h, open_, col):
    """Thin line-art eye (gold hairline)."""
    col = col if len(col) == 4 else col + (255,)
    if open_ <= 0.02:
        d.line((cx - w, cy, cx + w, cy), fill=col, width=3); return
    top, bot = [], []
    for k in range(41):
        x = -w + 2 * w * k / 40
        yv = h * open_ * (1 - (x / w) ** 2)
        top.append((cx + x, cy - yv)); bot.append((cx + x, cy + yv))
    d.line(top, fill=col, width=3); d.line(bot, fill=col, width=3)
    pr = min(h * open_ * 0.62, 34)
    d.ellipse((cx - pr, cy - pr, cx + pr, cy + pr), outline=col, width=3)
    d.ellipse((cx - pr * 0.35, cy - pr * 0.35, cx + pr * 0.35, cy + pr * 0.35), fill=col)

ROLES = {
    "МИРНЫЙ": ("МИРНЫЙ", "ЖИТЕЛЬ"), "ДОКТОР": ("ДОКТОР", ""), "ШЕРИФ": ("ШЕРИФ", ""),
    "МАФИЯ": ("МАФИЯ", ""), "ДОН": ("ДОН", "МАФИИ"), "МАНЬЯК": ("МАНЬЯК", ""), "ЛЮБОВНИЦА": ("ЛЮБОВНИЦА", ""),
}
DARK_ROLES = ("МАФИЯ", "ДОН", "МАНЬЯК")
CW, CH = 520, 760
_faces = {}
def card_face(kind, s=1.0):
    """Premium playing card. kind: 'back' or a role key from ROLES."""
    key = (kind, s)
    if key in _faces: return _faces[key]
    c = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    if kind == "back":
        d.rounded_rectangle((0, 0, CW - 1, CH - 1), 28, fill=FELT + (255,))
        lat = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); dl = ImageDraw.Draw(lat)
        for k in range(-14, 16):
            dl.line((k * 44, 0, k * 44 + 760, 760), fill=GOLD + (40,), width=1)
            dl.line((CW - k * 44, 0, CW - k * 44 - 760, 760), fill=GOLD + (40,), width=1)
        mask = Image.new("L", (CW, CH), 0); ImageDraw.Draw(mask).rounded_rectangle((34, 34, CW - 35, CH - 35), 16, fill=255)
        c.alpha_composite(Image.composite(lat, Image.new("RGBA", (CW, CH), (0, 0, 0, 0)), mask))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((20, 20, CW - 21, CH - 21), 18, outline=GOLD + (255,), width=2)
        d.rounded_rectangle((34, 34, CW - 35, CH - 35), 14, outline=GOLD + (120,), width=1)
        d.ellipse((CW / 2 - 96, CH / 2 - 96, CW / 2 + 96, CH / 2 + 96), fill=FELT + (255,))
        monogram(d, CW / 2, CH / 2, 84, GOLD)
    else:
        name, sub = ROLES.get(kind, (kind, ""))
        dark = kind in DARK_ROLES
        bgc, fg, acc = (INK, IVORY, GOLD) if dark else (IVORY, INK, (150, 118, 62))
        d.rounded_rectangle((0, 0, CW - 1, CH - 1), 28, fill=bgc + (255,))
        d.rounded_rectangle((20, 20, CW - 21, CH - 21), 18, outline=acc + (255,), width=2)
        d.rounded_rectangle((34, 34, CW - 35, CH - 35), 14, outline=acc + (110,), width=1)
        d.text((62, 92), name[0], font=F("serif_i", 64), fill=acc + (255,), anchor="mm")
        d.text((CW - 62, CH - 92), name[0], font=F("serif_i", 64), fill=acc + (255,), anchor="mm")
        cy = 300
        d.ellipse((CW / 2 - 120, cy - 120, CW / 2 + 120, cy + 120), outline=acc + (255,), width=2)
        d.ellipse((CW / 2 - 106, cy - 106, CW / 2 + 106, cy + 106), outline=acc + (110,), width=1)
        d.text((CW / 2, cy + 6), name[0], font=F("serif_i", 150), fill=acc + (255,), anchor="mm")
        f = fit_font(name, "serif", 78, CW - 120)
        tracked(d, CW / 2, 545, name, f, fg + (255,), 0.08)
        ornament(d, CW / 2, 610, 70, acc)
        if sub: tracked(d, CW / 2, 660, sub, F("sans_m", 28), acc + (255,), 0.5)
    _faces[key] = c
    return c
