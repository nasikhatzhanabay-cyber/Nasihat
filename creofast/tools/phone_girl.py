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
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, GW, GH); c = cairo.Context(s)
    br = 1 + 0.008 * math.sin(t * 2.2)                         # тыныс
    # дене (қара футболка)
    c.save(); c.translate(300, 980); c.scale(1, br); c.translate(-300, -980)
    c.move_to(40, 980); c.curve_to(40, 790, 120, 700, 230, 690); c.line_to(370, 690); c.curve_to(480, 700, 560, 790, 560, 980); c.close_path()
    g = cairo.LinearGradient(0, 690, 0, 980); g.add_color_stop_rgb(0, .14, .13, .16); g.add_color_stop_rgb(1, .07, .07, .08); c.set_source(g); c.fill()
    c.move_to(150, 880); c.curve_to(160, 820, 170, 790, 175, 760); c.set_source_rgba(1, 1, 1, .06); c.set_line_width(3); c.stroke()
    # мойын
    c.move_to(255, 500); c.line_to(345, 500); c.line_to(355, 700); c.curve_to(330, 740, 270, 740, 245, 700); c.close_path(); c.set_source_rgb(*SKIN_D); c.fill()
    c.move_to(245, 698); c.curve_to(270, 735, 330, 735, 355, 698); c.line_to(355, 712); c.curve_to(330, 752, 270, 752, 245, 712); c.close_path()
    c.set_source_rgb(.14, .13, .16); c.fill()   # жаға
    c.restore()
    # бас (айналу нүктесі — мойын)
    ang = math.radians(2.2 * math.sin(t * 1.3) + 3.5 * nod * math.sin(t * 7.5))
    c.save(); c.translate(300, 620); c.rotate(ang); c.translate(0, -6 * nod * (0.5 + 0.5 * math.sin(t * 7.5))); c.translate(-300, -620)
    # артқы шаш
    c.move_to(132, 400); c.curve_to(112, 230, 195, 128, 300, 128); c.curve_to(405, 128, 488, 230, 468, 400)
    c.curve_to(462, 450, 440, 470, 420, 470); c.line_to(180, 470); c.curve_to(160, 470, 138, 450, 132, 400); c.close_path()
    c.set_source_rgb(*HAIR); c.fill()
    # шаш түйіні
    c.arc(300, 112, 62, 0, 2 * math.pi); c.set_source_rgb(*HAIR); c.fill()
    c.arc(285, 98, 26, 3.4, 4.6); c.set_source_rgba(*HAIR_L, .9); c.set_line_width(7); c.stroke()
    # құлақ
    for ex, sg in [(152, -1), (448, 1)]:
        c.save(); c.translate(ex, 390); c.scale(.55, 1); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore(); c.set_source_rgb(*SKIN_D); c.fill()
    # бет
    c.move_to(300, 190); c.curve_to(410, 190, 455, 270, 452, 380); c.curve_to(450, 480, 390, 575, 300, 585)
    c.curve_to(210, 575, 150, 480, 148, 380); c.curve_to(145, 270, 190, 190, 300, 190); c.close_path()
    g = cairo.RadialGradient(290, 360, 40, 300, 390, 260); g.add_color_stop_rgb(0, *SKIN); g.add_color_stop_rgb(1, *SKIN_D); c.set_source(g); c.fill()
    # шаш алды (ортадан айрылған, артқа таралған)
    c.move_to(300, 160); c.curve_to(220, 160, 160, 210, 150, 330); c.curve_to(170, 260, 230, 215, 300, 205); c.close_path()
    c.move_to(300, 160); c.curve_to(380, 160, 440, 210, 450, 330); c.curve_to(430, 260, 370, 215, 300, 205); c.close_path()
    c.set_source_rgb(*HAIR); c.fill()
    c.move_to(300, 150); c.curve_to(240, 140, 175, 175, 150, 330); c.curve_to(180, 230, 240, 190, 300, 205); c.close_path(); c.set_source_rgb(*HAIR); c.fill()
    c.move_to(300, 150); c.curve_to(360, 140, 425, 175, 450, 330); c.curve_to(420, 230, 360, 190, 300, 205); c.close_path(); c.set_source_rgb(*HAIR); c.fill()
    for xo in (-60, 60):
        c.move_to(300 + xo * .2, 175); c.curve_to(300 + xo * .8, 178, 300 + xo * 1.6, 200, 300 + xo * 2.2, 250)
        c.set_source_rgba(*HAIR_L, .8); c.set_line_width(4); c.stroke()
    # қас
    for ex, sg in [(232, -1), (368, 1)]:
        c.move_to(ex - 42 * sg, 318); c.curve_to(ex - 15 * sg, 300 - 4 * m, ex + 20 * sg, 300 - 4 * m, ex + 44 * sg, 312)
        c.set_source_rgb(*HAIR); c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    # көз
    for ex, sg in [(232, -1), (368, 1)]:
        op = max(0.06, 1 - blink)
        c.save(); c.translate(ex, 372); c.scale(1, op)
        c.move_to(-40, 0); c.curve_to(-22, -30, 22, -32, 42, -2); c.curve_to(22, 22, -22, 22, -40, 0); c.close_path()
        c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.save(); c.clip()
        lx = 3 * math.sin(t * .7)
        c.arc(lx, 0, 21, 0, 2 * math.pi); c.set_source_rgb(.30, .18, .10); c.fill()
        c.arc(lx, 0, 11, 0, 2 * math.pi); c.set_source_rgb(.05, .03, .02); c.fill()
        c.arc(lx + 7, -8, 6, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
        c.restore()
        c.move_to(-44, 2); c.curve_to(-24, -32, 22, -34, 46, -4); c.set_source_rgb(.06, .04, .04); c.set_line_width(6); c.stroke()
        for k in range(3):   # кірпік
            bx = (14 + k * 11) * sg; c.move_to(bx, -24 + k * 6); c.line_to(bx + 9 * sg, -34 + k * 7); c.set_line_width(4); c.stroke()
        c.restore()
        if blink > .85:
            c.move_to(ex - 42, 374); c.curve_to(ex - 20, 386, ex + 20, 386, ex + 42, 374); c.set_source_rgb(.06, .04, .04); c.set_line_width(5); c.stroke()
    # ұялшақ қызару
    for ex in (205, 395):
        g = cairo.RadialGradient(ex, 448, 4, ex, 448, 44); g.add_color_stop_rgba(0, 1, .45, .5, .45); g.add_color_stop_rgba(1, 1, .45, .5, 0)
        c.set_source(g); c.arc(ex, 448, 44, 0, 2 * math.pi); c.fill()
    # мұрын
    c.move_to(302, 400); c.curve_to(306, 430, 312, 442, 296, 450); c.set_source_rgba(.75, .5, .4, .9); c.set_line_width(4); c.stroke()
    # ерін
    mw, mh = 64 - 10 * m, 6 + 40 * m
    c.save(); c.translate(300, 505)
    if m < 0.08:
        c.move_to(-34, -4); c.curve_to(-12, 12, 12, 12, 34, -4); c.set_source_rgb(.78, .30, .36); c.set_line_width(7); c.stroke()
    else:
        c.move_to(-mw / 2, 0); c.curve_to(-mw / 3, -mh * .55, mw / 3, -mh * .55, mw / 2, 0)
        c.curve_to(mw / 3, mh, -mw / 3, mh, -mw / 2, 0); c.close_path()
        c.set_source_rgb(.45, .09, .14); c.fill_preserve(); c.save(); c.clip()
        c.rectangle(-mw / 2, -mh * .5, mw, 9); c.set_source_rgb(1, 1, 1); c.fill()                       # тіс
        c.arc(0, mh * .62, mw * .32, 0, 2 * math.pi); c.set_source_rgb(.92, .45, .5); c.fill()           # тіл
        c.restore(); c.set_source_rgb(.85, .38, .44); c.set_line_width(6); c.stroke()
    c.restore()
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
