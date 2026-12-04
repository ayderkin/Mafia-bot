"""Static stories (1080x1920) and posters (1080x1350 / 1080x1920). Premium-minimal style."""
from PIL import Image, ImageDraw
from .core import *

MONTHS = ["ЯНВАРЯ", "ФЕВРАЛЯ", "МАРТА", "АПРЕЛЯ", "МАЯ", "ИЮНЯ", "ИЮЛЯ", "АВГУСТА", "СЕНТЯБРЯ", "ОКТЯБРЯ", "НОЯБРЯ", "ДЕКАБРЯ"]

def plural_days(n):
    if n % 10 == 1 and n % 100 != 11: return "ДЕНЬ"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14: return "ДНЯ"
    return "ДНЕЙ"

def _save(img, path, fi=0):
    Image.fromarray(post(img, fi)).save(path, quality=94)

def _header(img, w):
    d = ImageDraw.Draw(img)
    tracked(d, w / 2, 150, BRAND["name"], F("sans_m", 28), IVORY + (210,), 0.7)
    ornament(d, w / 2, 198, 60, GOLD)

def _footer(img, w, h, cta=None):
    d = ImageDraw.Draw(img)
    if cta: outline_button(d, w / 2, h - 290, cta, 640, 104)
    tracked(d, w / 2, h - 150, BRAND["handle"], F("sans", 30), MUTED + (255,), 0.12)

def _when(d, w, y):
    label(d, w / 2, y, f'{BRAND["day"]} · {BRAND["time"]}', 34, IVORY, 0.35)
    label(d, w / 2, y + 62, BRAND["place"], 30, GOLD, 0.6)

def _para(d, text, font, cx, y, maxw, fill, lh=1.45, max_lines=8):
    lines = wrap(text, font, maxw)[:max_lines]
    for ln in lines:
        d.text((cx, y), ln, font=font, fill=fill, anchor="mm"); y += font.size * lh
    return y

def story_countdown(path, days):
    if days <= 0:
        return story_gameday(path)
    img = bg(); _header(img, W); d = ImageDraw.Draw(img)
    label(d, 540, 420, "ДО ИГРЫ ОСТАЛОСЬ", 30, GOLD, 0.55)
    d.text((540, 790), str(days), font=F("serif", 520), fill=IVORY + (255,), anchor="mm")
    d.text((540, 1130), plural_days(days).capitalize(), font=F("serif_i", 110), fill=GOLD + (255,), anchor="mm")
    ornament(d, 540, 1250, 120)
    _when(d, W, 1340)
    _footer(img, W, H, "Занять место")
    _save(img, path)

def story_gameday(path, line="ЕЩЁ ЕСТЬ СВОБОДНЫЕ МЕСТА"):
    img = bg(); _header(img, W); d = ImageDraw.Draw(img)
    eye(d, 410, 470, 95, 46, 1.0, GOLD); eye(d, 670, 470, 95, 46, 1.0, GOLD)
    d.text((540, 720), "Сегодня", font=F("serif_i", 190), fill=GOLD + (255,), anchor="mm")
    d.text((540, 960), BRAND["time"], font=fit_font(BRAND["time"], "serif", 230, 880), fill=IVORY + (255,), anchor="mm")
    ornament(d, 540, 1120, 120)
    label(d, 540, 1200, BRAND["place"], 34, IVORY, 0.6)
    label(d, 540, 1290, line, 26, MUTED, 0.3, 860)
    _footer(img, W, H, "Пиши — запишем")
    _save(img, path)

def story_role(path, role, text):
    img = bg(); _header(img, W); d = ImageDraw.Draw(img)
    label(d, 540, 290, "РОЛЬ ДНЯ", 30, GOLD, 0.6)
    c = card_face(role).resize((int(CW * 0.78), int(CH * 0.78)), Image.LANCZOS)
    img.alpha_composite(c, (540 - c.width // 2, 360))
    d = ImageDraw.Draw(img)
    _para(d, text, F("sans_l", 42), 540, 1040, 840, IVORY + (235,), 1.55, 6)
    _footer(img, W, H, "А ты сыграешь её?")
    _save(img, path)

def story_fact(path, title, text):
    img = bg(); _header(img, W); d = ImageDraw.Draw(img)
    monogram(d, 540, 430, 56)
    label(d, 540, 560, title, 30, GOLD, 0.55)
    f = F("serif", 70); lines = wrap(text, f, 860)
    if len(lines) > 7: f = F("serif", 58); lines = wrap(text, f, 880)
    y = 960 - (len(lines) - 1) * f.size * 0.65
    for ln in lines:
        d.text((540, y), ln, font=f, fill=IVORY + (255,), anchor="mm"); y += f.size * 1.3
    ornament(d, 540, max(y + 30, 1320), 90)
    label(d, 540, 1420, "ПРОВЕРИШЬ ЗА СТОЛОМ?", 26, MUTED, 0.4)
    _footer(img, W, H, None)
    _save(img, path)

def story_question(path, question, hint="ОТВЕТЬ В ОПРОСЕ НИЖЕ"):
    img = bg(); _header(img, W); d = ImageDraw.Draw(img)
    d.text((540, 400), "?", font=F("serif_i", 230), fill=GOLD + (255,), anchor="mm")
    f = F("serif", 84); lines = wrap(question, f, 880)
    y = 640
    for ln in lines[:5]:
        d.text((540, y), ln, font=f, fill=IVORY + (255,), anchor="mm"); y += 108
    label(d, 540, y + 40, hint, 26, MUTED, 0.45)
    # reserved zone for Instagram poll sticker: thin gold corner marks
    top, bot, l, r = y + 130, y + 490, 170, 910
    for (x, yy, dx, dy) in [(l, top, 1, 1), (r, top, -1, 1), (l, bot, 1, -1), (r, bot, -1, -1)]:
        d.line((x, yy, x + 50 * dx, yy), fill=GOLD_DIM + (255,), width=2)
        d.line((x, yy, x, yy + 50 * dy), fill=GOLD_DIM + (255,), width=2)
    tracked(d, 540, H - 150, BRAND["handle"], F("sans", 30), MUTED + (255,), 0.12)
    _save(img, path)

def story_quote(path, quote, author=""):
    img = bg(); _header(img, W); d = ImageDraw.Draw(img)
    d.text((540, 560), "«", font=F("serif_i", 260), fill=GOLD + (255,), anchor="mm")
    f = F("serif_i", 78); lines = wrap(quote, f, 860)
    y = 780
    for ln in lines[:7]:
        d.text((540, y), ln, font=f, fill=IVORY + (255,), anchor="mm"); y += 104
    if author:
        ornament(d, 540, y + 30, 60)
        label(d, 540, y + 100, author, 26, MUTED, 0.45)
    _footer(img, W, H, f"Каждую пятницу · {BRAND['time']}")
    _save(img, path)

def story_thanks(path, text="Спасибо всем, кто был за столом! Кто сегодня блефовал лучше всех? Отмечай в комментариях."):
    img = bg(); _header(img, W); d = ImageDraw.Draw(img)
    monogram(d, 540, 440, 64)
    d.text((540, 660), "Спасибо", font=F("serif_i", 190), fill=GOLD + (255,), anchor="mm")
    tracked(d, 540, 850, "ЗА ИГРУ", F("serif", 110), IVORY + (255,), 0.12)
    ornament(d, 540, 970, 100)
    _para(d, text, F("sans_l", 42), 540, 1090, 840, IVORY + (235,), 1.55, 5)
    _footer(img, W, H, "Следующая игра — пятница")
    _save(img, path)

def poster(path, date, size="4x5", extra=""):
    """Game poster. date: datetime.date of the game."""
    w, h = (1080, 1350) if size == "4x5" else (1080, 1920)
    img = bg(w=w, h=h); d = ImageDraw.Draw(img)
    frame_lines(d, w, h)
    s = h / 1350
    monogram(d, w / 2, 215 * s, 52)
    wordmark(d, w / 2, 400 * s, 170)
    d.text((w / 2, 735 * s), f"{date.day} {MONTHS[date.month - 1].lower()}", font=F("serif_i", 120), fill=IVORY + (255,), anchor="mm")
    label(d, w / 2, 850 * s, f'{BRAND["day"]} · {BRAND["time"]}', 36, IVORY, 0.4)
    label(d, w / 2, 912 * s, BRAND["place"], 32, GOLD, 0.65)
    if extra: d.text((w / 2, 985 * s), extra, font=fit_font(extra, "serif_i", 40, w - 260), fill=MUTED + (255,), anchor="mm")
    outline_button(d, w / 2, 1100 * s, "Запись: " + BRAND["signup"], 680, 100, GOLD, 30)
    tracked(d, w / 2, h - 110 * s, BRAND["handle"], F("sans", 30), MUTED + (255,), 0.12)
    _save(img, path)
