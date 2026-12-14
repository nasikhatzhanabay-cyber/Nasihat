"""Экран жазбасы телефон ішінде + жанында сөйлеп тұрған мультфильм қыз.
python3 phone_girl.py SRC_VIDEO OUT.mp4 [--frames 0,90,300]  (frames — тек сол кадрлардың суреті)"""
import sys, math, subprocess, json
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
ONLY = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 and sys.argv[3] == '--frames' else None
W, H, FPS = 1080, 1920, 30
FD = '/root/creofast-kit/fonts/'
HOOK = 'ПЛАТНЫЙ ШРИФТТІ СТОРИСКЕ 20 СЕКУНДТА ҚОЙ'
LINES = [(0.0, 'шрифты программасына кіріп,'), (1.9, 'өзімізге ұнаған шрифтті избранныйға саламыз'),
         (4.1, 'стористі дайындап алып, керекті текстті жазамыз'), (6.8, 'сосын өзімізге ұнаған платный шрифтті таңдаймыз'),
         (10.1, 'копировать етеміз'), (11.5, 'сторисқа вставить етеміз'), (13.9, None)]
KEYS = {'шрифтті', 'избранныйға', 'платный', 'копировать', 'вставить', 'стористі'}

dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC],
                           capture_output=True, text=True).stdout)
N = int(dur * FPS)

# ── аудио қаттылығы → ерін ──
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout
a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
hop = 16000 // FPS
rms = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(N)])
db = 20 * np.log10(rms + 1e-6)
lo, hi = np.percentile(db, 20), np.percentile(db, 97)
mouth = np.clip((db - lo - 6) / (hi - lo - 6), 0, 1)
for i in range(1, N): mouth[i] = max(mouth[i], mouth[i - 1] * 0.55)          # жұмсақ жабылу
talk = np.convolve(mouth, np.ones(9) / 9, 'same')                             # бас изеу үшін

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3

# ── фон ──
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
t_ = yy / H
top, bot = np.array([250, 228, 246], np.float32), np.array([233, 214, 255], np.float32)   # BGR: қызғылт → күлгін
bg = (top * (1 - t_[..., None]) + bot * t_[..., None])
for cx, cy, r, col in [(160, 420, 260, (230, 190, 255)), (980, 300, 220, (255, 220, 200)), (900, 1750, 300, (240, 200, 255))]:
    d = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))[..., None]
    bg = bg * (1 - 0.45 * d) + np.array(col, np.float32) * 0.45 * d
bg = bg.astype(np.uint8)

def surf_to_np(s):
    w, h = s.get_width(), s.get_height()
    arr = np.ndarray((h, w, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1)).copy()
    return arr   # BGRA, premultiplied

def blend(dst, rgba_pm, x, y):
    """premultiplied BGRA қабатын dst-ке (BGR) қою."""
    h, w = rgba_pm.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0: return
    src = rgba_pm[y0 - y:y1 - y, x0 - x:x1 - x]
    al = src[..., 3:4].astype(np.uint16)
    reg = dst[y0:y1, x0:x1].astype(np.uint16)
    dst[y0:y1, x0:x1] = ((reg * (255 - al)) // 255 + src[..., :3]).astype(np.uint8)

def rrect(c, x, y, w, h, r):
    c.new_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

# ── телефон ──
SW, SH = 512, int(512 * 1280 / 590)          # экран
PB = 22                                       # жиек
PW, PH = SW + 2 * PB, SH + 2 * PB
PX, PY = 1080 - PW - 34, 400
pad = 60
ps = cairo.ImageSurface(cairo.FORMAT_ARGB32, PW + 2 * pad, PH + 2 * pad); c = cairo.Context(ps)
for k in range(14, 0, -1):                    # көлеңке
    rrect(c, pad + 10 - k, pad + 26 - k, PW + 2 * k, PH + 2 * k, 78 + k); c.set_source_rgba(0.35, 0.15, 0.4, 0.018); c.fill()
rrect(c, pad, pad, PW, PH, 78)
g = cairo.LinearGradient(pad, pad, pad + PW, pad + PH); g.add_color_stop_rgb(0, .23, .22, .26); g.add_color_stop_rgb(.5, .08, .08, .1); g.add_color_stop_rgb(1, .2, .19, .23)
c.set_source(g); c.fill()
rrect(c, pad + 3, pad + 3, PW - 6, PH - 6, 75); c.set_source_rgb(.02, .02, .03); c.fill()
for (bx, by, bh) in [(-5, 230, 70), (-5, 320, 110), (PW, 280, 150)]:   # бүйір батырмалар
    rrect(c, pad + bx, pad + by, 5, bh, 2); c.set_source_rgb(.18, .17, .2); c.fill()
phone = surf_to_np(ps)
smask = np.zeros((SH, SW), np.uint8)
ms = cairo.ImageSurface(cairo.FORMAT_A8, SW, SH); mc = cairo.Context(ms); rrect(mc, 0, 0, SW, SH, 58); mc.fill()
smask = np.ndarray((SH, SW), np.uint8, ms.get_data(), strides=(ms.get_stride(), 1)).copy()[..., None].astype(np.uint16)
isl = cairo.ImageSurface(cairo.FORMAT_ARGB32, 150, 44); ic = cairo.Context(isl); rrect(ic, 0, 0, 150, 44, 22); ic.set_source_rgb(0, 0, 0); ic.fill()
island = surf_to_np(isl)

# ── мәтін (PIL) ──
def pil_rgba_pm(img):
    a = np.array(img).astype(np.uint16)   # RGBA
    pm = a[..., :3] * a[..., 3:4] // 255
    return np.dstack([pm[..., 2], pm[..., 1], pm[..., 0], a[..., 3]]).astype(np.uint8)

def wrap(words, font, maxw, d):
    lines, cur = [], []
    for w in words:
        if cur and d.textlength(' '.join(cur + [w]), font=font) > maxw: lines.append(cur); cur = [w]
        else: cur.append(w)
    return lines + [cur]

def hook_img():
    f = ImageFont.truetype(FD + 'Montserrat-ExtraBold.ttf', 58)
    d = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    ls = wrap(('“' + HOOK + '”').split(), f, 900, d)
    lh = 70; w = int(max(d.textlength(' '.join(l), font=f) for l in ls)) + 70; h = lh * len(ls) + 46
    im = Image.new('RGBA', (w, h + 10), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((0, 8, w, h + 8), 26, fill=(120, 0, 10, 110))
    dr.rounded_rectangle((0, 0, w, h), 26, fill=(228, 20, 35, 255))
    for i, l in enumerate(ls): dr.text((w / 2, 24 + i * lh), ' '.join(l), font=f, fill='white', anchor='ma')
    return pil_rgba_pm(im)

def bubble_img(text):
    fr = ImageFont.truetype(FD + 'Montserrat-SemiBold.ttf', 40); fb = ImageFont.truetype(FD + 'Montserrat-ExtraBold.ttf', 40)
    d = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    ls = wrap(text.split(), fb, 380, d)
    lh = 50; w = int(max(d.textlength(' '.join(l), font=fb) for l in ls)) + 64; h = lh * len(ls) + 40
    im = Image.new('RGBA', (w + 10, h + 46), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((4, 8, w + 4, h + 8), 30, fill=(90, 40, 110, 60))
    dr.rounded_rectangle((0, 0, w, h), 30, fill='white')
    dr.polygon([(w * 0.30, h - 2), (w * 0.30 + 46, h - 2), (w * 0.24, h + 40)], fill='white')   # құйрығы (төмен-солға)
    for i, l in enumerate(ls):
        x = (w - d.textlength(' '.join(l), font=fb)) / 2
        for wd in l:
            k = wd.strip(',.?!') in KEYS
            dr.text((x, 20 + i * lh), wd, font=fb if k else fr, fill=(226, 20, 60) if k else (30, 24, 40))
            x += d.textlength(wd + ' ', font=fb)
    return pil_rgba_pm(im)

HOOKI = hook_img()
BUB = [(LINES[i][0], LINES[i + 1][0], bubble_img(LINES[i][1])) for i in range(len(LINES) - 1)]

def scaled(img, s):
    if abs(s - 1) < 1e-3: return img
    h, w = img.shape[:2]
    return cv2.resize(img, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_LINEAR)

# ── қыз (cairo, бастапқы 600x980) ──
GW, GH = 600, 980
SKIN, SKIN_D = (0.98, 0.83, 0.71), (0.91, 0.69, 0.57)
HAIR, HAIR_L = (0.16, 0.10, 0.08), (0.30, 0.20, 0.16)

def girl(t, m, nod, blink):
    """Өзіміз ойлап тапқан сәнді қыз: ұзын толқынды шаш, макияж, алтын сырға."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, GW, GH); c = cairo.Context(s)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    SK, SKD, SKL = (0.99, 0.86, 0.76), (0.90, 0.68, 0.58), (1.0, 0.93, 0.86)
    HR, HRD, HRL = (0.30, 0.17, 0.10), (0.17, 0.09, 0.05), (0.55, 0.34, 0.19)
    TOP, TOPD = (0.96, 0.55, 0.72), (0.82, 0.36, 0.56)
    GOLD = (0.95, 0.76, 0.33)
    ang = math.radians(2.0 * math.sin(t * 1.3) + 3.0 * nod * math.sin(t * 7.5))
    dy = -5 * nod * (0.5 + 0.5 * math.sin(t * 7.5))
    def head_tf():
        c.translate(300, 640); c.rotate(ang); c.translate(0, dy); c.translate(-300, -640)
    br = 1 + 0.008 * math.sin(t * 2.2)
    # 1) артқы ұзын шаш
    c.save(); head_tf()
    c.move_to(300, 120)
    c.curve_to(430, 115, 520, 220, 515, 380); c.curve_to(512, 470, 545, 540, 535, 620)
    c.curve_to(528, 690, 565, 760, 540, 840); c.line_to(60, 840)
    c.curve_to(35, 760, 72, 690, 65, 620); c.curve_to(55, 540, 88, 470, 85, 380)
    c.curve_to(80, 220, 170, 115, 300, 120); c.close_path()
    g = cairo.LinearGradient(0, 120, 0, 840); g.add_color_stop_rgb(0, *HR); g.add_color_stop_rgb(1, *HRD); c.set_source(g); c.fill()
    c.restore()
    # 2) дене: кеуде, мойын, топ, алқа
    c.save(); c.translate(300, 980); c.scale(1, br); c.translate(-300, -980)
    c.move_to(30, 980); c.curve_to(35, 800, 110, 720, 220, 700); c.line_to(380, 700); c.curve_to(490, 720, 565, 800, 570, 980); c.close_path()
    c.set_source_rgb(*SK); c.fill()
    c.move_to(258, 480); c.line_to(342, 480); c.curve_to(345, 600, 352, 680, 372, 712); c.line_to(228, 712); c.curve_to(248, 680, 255, 600, 258, 480); c.close_path()
    g = cairo.LinearGradient(0, 480, 0, 712); g.add_color_stop_rgb(0, *SKD); g.add_color_stop_rgb(.35, *SK); g.add_color_stop_rgb(1, *SK); c.set_source(g); c.fill()
    # топ (сопақ мойынды)
    c.move_to(26, 980); c.curve_to(30, 800, 105, 718, 190, 704); c.curve_to(215, 790, 385, 790, 410, 704)
    c.curve_to(495, 718, 570, 800, 574, 980); c.close_path()
    g = cairo.LinearGradient(0, 745, 0, 980); g.add_color_stop_rgb(0, *TOP); g.add_color_stop_rgb(1, *TOPD); c.set_source(g); c.fill()
    c.move_to(190, 704); c.curve_to(215, 790, 385, 790, 410, 704); c.set_source_rgba(1, 1, 1, .35); c.set_line_width(4); c.stroke()
    # алқа
    c.move_to(240, 712); c.curve_to(260, 760, 340, 760, 360, 712); c.set_source_rgb(*GOLD); c.set_line_width(3); c.stroke()
    c.arc(300, 757, 9, 0, 2 * math.pi); c.set_source_rgb(*GOLD); c.fill()
    c.arc(297, 754, 3, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .8); c.fill()
    c.restore()
    # 3) бас
    c.save(); head_tf()
    # құлақ + сырға
    for ex, sg in [(150, -1), (450, 1)]:
        c.save(); c.translate(ex, 385); c.scale(.5, 1); c.arc(0, 0, 32, 0, 2 * math.pi); c.restore(); c.set_source_rgb(*SKD); c.fill()
    sw = 0.08 * math.sin(t * 3)
    for ex in (147, 453):
        c.save(); c.translate(ex, 418); c.rotate(sw)
        c.arc(0, 30, 28, 0, 2 * math.pi); c.set_source_rgb(*GOLD); c.set_line_width(6); c.stroke()
        c.arc(-8, 6, 5, 3.6, 5.2); c.set_source_rgba(1, 1, 1, .7); c.set_line_width(2.5); c.stroke()
        c.restore()
    # бет (иегі сүйір)
    c.move_to(300, 195); c.curve_to(400, 195, 450, 265, 450, 360); c.curve_to(450, 440, 425, 500, 385, 545)
    c.curve_to(355, 575, 330, 590, 300, 592); c.curve_to(270, 590, 245, 575, 215, 545)
    c.curve_to(175, 500, 150, 440, 150, 360); c.curve_to(150, 265, 200, 195, 300, 195); c.close_path()
    g = cairo.RadialGradient(300, 350, 30, 300, 400, 250); g.add_color_stop_rgb(0, *SKL); g.add_color_stop_rgb(.55, *SK); g.add_color_stop_rgb(1, *SKD)
    c.set_source(g); c.fill()
    # қас (иілген)
    for ex, sg in [(235, -1), (365, 1)]:
        lift = 5 * m
        c.move_to(ex + 46 * sg * -1, 322); c.curve_to(ex - 20 * sg, 296 - lift, ex + 18 * sg, 290 - lift, ex + 50 * sg, 308)
        c.set_source_rgb(*HRD); c.set_line_width(7); c.stroke()
    # көз (қабақ бояуы, қара сызық, кірпік)
    for ex, sg in [(235, -1), (365, 1)]:
        g = cairo.RadialGradient(ex + 6 * sg, 352, 4, ex + 6 * sg, 352, 60); g.add_color_stop_rgba(0, .85, .45, .62, .55); g.add_color_stop_rgba(1, .85, .45, .62, 0)
        c.set_source(g); c.arc(ex + 6 * sg, 352, 60, 0, 2 * math.pi); c.fill()
        op = max(0.06, 1 - blink)
        c.save(); c.translate(ex, 372); c.scale(sg * -1, 1)    # сыртқы бұрыш сыртқа
        c.save(); c.scale(1, op)
        c.move_to(40, 2); c.curve_to(22, -28, -20, -30, -40, -2); c.curve_to(-20, 20, 20, 20, 40, 2); c.close_path()
        c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.save(); c.clip()
        lx = 2.5 * math.sin(t * .7) * sg * -1
        g = cairo.RadialGradient(lx, -2, 3, lx, -2, 22); g.add_color_stop_rgb(0, .55, .34, .18); g.add_color_stop_rgb(1, .22, .12, .06)
        c.set_source(g); c.arc(lx, -2, 21, 0, 2 * math.pi); c.fill()
        c.arc(lx, -2, 10, 0, 2 * math.pi); c.set_source_rgb(.04, .02, .02); c.fill()
        c.arc(lx - 7, -10, 6, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
        c.arc(lx + 8, 6, 2.5, 0, 2 * math.pi); c.fill()
        c.restore(); c.restore()
        # қара сызық + қанат
        yo = 26 * (1 - op)
        c.move_to(44, -4 + yo * .3); c.curve_to(24, -30 + yo, -20, -32 + yo, -42, -2)
        c.set_source_rgb(.05, .03, .04); c.set_line_width(6); c.stroke()
        c.move_to(-40, -4); c.line_to(-60, -16); c.set_line_width(5); c.stroke()
        for k in range(5):
            bx = -38 + k * 9; by = -24 + abs(k - 1) * 2 + yo
            c.move_to(bx * .9, by * .95 - 2); c.line_to(bx * 1.25 - 8, by - 16); c.set_line_width(3.5); c.stroke()
        if op > .3:
            c.move_to(-36, 10); c.curve_to(-15, 22, 15, 22, 38, 8); c.set_source_rgba(.4, .25, .25, .5); c.set_line_width(2.5); c.stroke()
        c.restore()
    # қызару
    for ex in (200, 400):
        g = cairo.RadialGradient(ex, 450, 4, ex, 450, 50); g.add_color_stop_rgba(0, 1, .5, .55, .40); g.add_color_stop_rgba(1, 1, .5, .55, 0)
        c.set_source(g); c.arc(ex, 450, 50, 0, 2 * math.pi); c.fill()
    # мұрын
    c.move_to(292, 455); c.curve_to(300, 463, 308, 463, 316, 455); c.set_source_rgba(.72, .48, .40, .9); c.set_line_width(3.5); c.stroke()
    c.move_to(300, 400); c.line_to(302, 440); c.set_source_rgba(1, 1, 1, .45); c.set_line_width(5); c.stroke()
    # ерін
    LIP, LIPD = (0.86, 0.33, 0.45), (0.62, 0.16, 0.28)
    c.save(); c.translate(300, 515)
    if m < 0.08:
        c.move_to(-40, 0); c.curve_to(-22, -16, -8, -14, 0, -8); c.curve_to(8, -14, 22, -16, 40, 0)
        c.curve_to(20, 22, -20, 22, -40, 0); c.close_path(); c.set_source_rgb(*LIP); c.fill()
        c.move_to(-38, 0); c.curve_to(-12, 6, 12, 6, 38, 0); c.set_source_rgb(*LIPD); c.set_line_width(3); c.stroke()
        c.save(); c.translate(-8, 10); c.scale(1.8, .7); c.arc(0, 0, 6, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, .55); c.fill()
    else:
        mw, mh = 74 - 12 * m, 8 + 36 * m
        c.move_to(-mw / 2, 0); c.curve_to(-mw / 3, -mh * .5, mw / 3, -mh * .5, mw / 2, 0)
        c.curve_to(mw / 3, mh, -mw / 3, mh, -mw / 2, 0); c.close_path()
        c.set_source_rgb(.36, .07, .12); c.fill_preserve(); c.save(); c.clip()
        c.rectangle(-mw / 2, -mh * .45, mw, 8); c.set_source_rgb(1, 1, 1); c.fill()
        c.arc(0, mh * .7, mw * .3, 0, 2 * math.pi); c.set_source_rgb(.9, .42, .48); c.fill()
        c.restore()
        c.set_source_rgb(*LIP); c.set_line_width(9); c.stroke()
        c.save(); c.translate(-6, mh * .78); c.scale(1.6, .6); c.arc(0, 0, 5, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, .5); c.fill()
    c.restore()
    # алдыңғы шаш: бүйірден айрылған, бір жағы иыққа түседі
    c.move_to(330, 150); c.curve_to(230, 140, 150, 200, 138, 330)
    c.curve_to(128, 420, 150, 480, 128, 560); c.curve_to(108, 640, 150, 700, 120, 790)
    c.curve_to(165, 730, 150, 660, 175, 600); c.curve_to(195, 540, 168, 460, 178, 380)
    c.curve_to(190, 290, 240, 240, 330, 222); c.close_path()
    g = cairo.LinearGradient(130, 150, 220, 790); g.add_color_stop_rgb(0, *HR); g.add_color_stop_rgb(.6, *HR); g.add_color_stop_rgb(1, *HRD); c.set_source(g); c.fill()
    c.move_to(330, 150); c.curve_to(410, 150, 462, 220, 462, 330); c.curve_to(460, 300, 420, 238, 330, 222); c.close_path()
    c.set_source_rgb(*HR); c.fill()
    for k, (x0, y0) in enumerate([(300, 160), (270, 166)]):   # жылтыр жолақтар (тек шаш үстінде)
        c.move_to(x0, y0); c.curve_to(x0 - 60, y0 + 8, x0 - 110, y0 + 40, x0 - 135, y0 + 110)
        c.set_source_rgba(*HRL, .6); c.set_line_width(4 - k); c.stroke()
    c.move_to(150, 470); c.curve_to(140, 540, 160, 600, 140, 680); c.set_source_rgba(*HRL, .55); c.set_line_width(4); c.stroke()
    c.restore()
    s.flush()
    return surf_to_np(s)

GX, GY, GS = -45, 1920 - int(GH * 0.95), 0.95   # қыздың орны мен өлшемі
blinks = [1.2, 4.0, 6.9, 9.4, 12.6, 15.1, 18.0]

def bl(t):
    for b in blinks:
        x = (t - b) / 0.16
        if 0 <= x <= 1: return math.sin(math.pi * x)
    return 0.0

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', f'fps={FPS},scale={SW}:{SH}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
if ONLY is None:
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for i in range(N):
    buf = dec.stdout.read(SW * SH * 3)
    if len(buf) < SW * SH * 3: break
    if ONLY is not None and i not in ONLY: continue
    t = i / FPS
    fr = np.frombuffer(buf, np.uint8).reshape(SH, SW, 3)
    can = bg.copy()
    # хук: жоғарыдан түседі
    e = ease(t / 0.45); hk = scaled(HOOKI, 0.6 + 0.4 * e)
    blend(can, (hk.astype(np.float32) * e).astype(np.uint8), (W - hk.shape[1]) // 2, int(70 - 60 * (1 - e)))
    # телефон: астынан шығады + қалқиды
    e = ease((t - 0.15) / 0.7)
    oy = int(PY + (1 - e) * 1300 + 10 * math.sin(t * 1.6))
    blend(can, phone, PX - pad, oy - pad)
    sx, sy = PX + PB, oy + PB
    y0, y1 = max(sy, 0), min(sy + SH, H)
    if y1 > y0:
        reg = can[y0:y1, sx:sx + SW].astype(np.uint16); mk = smask[y0 - sy:y1 - sy]
        can[y0:y1, sx:sx + SW] = ((reg * (255 - mk) + fr[y0 - sy:y1 - sy].astype(np.uint16) * mk) // 255).astype(np.uint8)
        blend(can, island, sx + (SW - 150) // 2, sy + 14)
    # қыз: сол жақтан кіреді
    e = ease((t - 0.3) / 0.6)
    gimg = scaled(girl(t, float(mouth[i]), float(min(1, talk[i] * 1.6)), bl(t)), GS)
    blend(can, gimg, int(GX - (1 - e) * 600), GY)
    # сөз бұлты
    for a0, a1, im in BUB:
        if a0 <= t < a1:
            k = ease((t - a0) / 0.22); sc = 0.7 + 0.3 * k + 0.06 * math.sin(math.pi * min(1, (t - a0) / 0.3))
            b = scaled(im, sc)
            bx = 40 + int((im.shape[1] - b.shape[1]) * 0.25); by = GY + 40 - b.shape[0]
            blend(can, (b.astype(np.float32) * min(1, k * 1.5)).astype(np.uint8), bx, by)
    if ONLY is not None:
        cv2.imwrite(OUT.replace('.mp4', f'_{i:04d}.jpg'), can, [cv2.IMWRITE_JPEG_QUALITY, 88]); continue
    enc.stdin.write(can.tobytes())
dec.stdout.close(); dec.wait()
if ONLY is None:
    enc.stdin.close(); enc.wait(); print('OK', OUT)
