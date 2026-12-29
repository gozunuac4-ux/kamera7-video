# comp.py episode.json frames_root out_dir   -> writes final frames out_dir/f%05d.jpg (24 fps, 1080x1920)
import sys, json, os, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
ep = json.load(open(sys.argv[1])); root = sys.argv[2]; outd = sys.argv[3]; os.makedirs(outd, exist_ok=True)
FPS = 24; W, H = 1080, 1920; F = '/tmp/r/fonts/'
_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(F + name, size)
    return _fc[k]
MONO, BOLD, SEMI, HAND = 'ShareTechMono-Regular.ttf', 'BarlowCondensed-Bold.ttf', 'BarlowCondensed-SemiBold.ttf', 'Caveat%5Bwght%5D.ttf'
RED = (226, 45, 40); WHITE = (245, 245, 240)

def mono_text(d, xy, s, size, fill):
    """Share Tech Mono has no İ: draw I and add a dot."""
    f = font(MONO, size); x, y = xy
    for ch in s:
        if ch == 'İ':
            d.text((x, y), 'I', font=f, fill=fill)
            w = d.textlength('I', font=f); r = max(2, size // 14)
            cx = x + w / 2; top = y + d.textbbox((0, 0), 'I', font=f)[1]
            d.ellipse((cx - r, top - 3 * r, cx + r, top - r), fill=fill)
        elif ch == 'Ş':
            d.text((x, y), 'S', font=f, fill=fill)
            w = d.textlength('S', font=f); bb = d.textbbox((x, y), 'S', font=f); r = max(2, size // 12)
            cx = x + w / 2; d.line((cx, bb[3], cx - r * 0.6, bb[3] + 2 * r), fill=fill, width=max(2, size // 16))
        else:
            d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength({'İ': 'I', 'Ş': 'S'}.get(ch, ch), font=f)

yy, xx = np.mgrid[0:H, 0:W]
VIG = np.clip(1 - 0.55 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2, 0.35, 1).astype(np.float32)
rng = np.random.default_rng(1)
NOISE = [np.asarray(Image.fromarray(rng.normal(0, 9, (H // 2, W // 2)).astype(np.float32)).resize((W, H), Image.BILINEAR)) for _ in range(8)]

def grade(im, i, size=(W, H)):
    im = im.convert('L').resize(size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    a = np.asarray(im, np.float32)
    vig = VIG if size == (W, H) else np.asarray(Image.fromarray(VIG).resize(size))
    n = NOISE[i % 8][:size[1], :size[0]]
    a = np.clip((a + n) * vig, 0, 255)
    return Image.fromarray(np.stack([a * 0.86, a, a * 0.9], -1).astype(np.uint8))

def clock(base, t):
    day, hms = base.rsplit(' ', 1); h, m, s = map(int, hms.split(':')); tot = h * 3600 + m * 60 + s + int(t)
    return f"{day} {tot // 3600 % 24:02d}:{tot // 60 % 60:02d}:{tot % 60:02d}"

def cam_overlay(d, o, t, x0=64, y0=215, sc=1.0):
    mono_text(d, (x0, y0), o['cam'], int(62 * sc), (235, 240, 235))
    mono_text(d, (x0, y0 + int(74 * sc)), o.get('place', ''), int(36 * sc), (215, 220, 215))
    mono_text(d, (x0, y0 + int(124 * sc)), clock(o['time'], t), int(52 * sc), (235, 240, 235))
    if o.get('hl') and o['hl'][0] <= t <= o['hl'][1] and int(t * 3) % 2 == 0: d.rectangle((x0 - 16, y0 + int(118 * sc), x0 + 600, y0 + int(190 * sc)), outline=RED, width=6)
    if (t * 2) % 2 < 1.2: d.ellipse((W - 190, y0 + 14, W - 166, y0 + 38), fill=(230, 40, 40))
    mono_text(d, (W - 154, y0 + 6), 'REC', 38, (225, 225, 225))

def caption(img, c, t, y=1190):
    if t < c['t'] or t > c.get('end', 1e9): return
    d = ImageDraw.Draw(img); lt = t - c['t']
    f1 = font(BOLD, 96); a1 = min(1, lt / 0.15)
    w1 = d.textlength(c['l1'], font=f1)
    col = tuple(int(v * a1) for v in WHITE)
    # soft shadow
    d.text(((W - w1) / 2 + 3, y + 3), c['l1'], font=f1, fill=(0, 0, 0))
    d.text(((W - w1) / 2, y), c['l1'], font=f1, fill=col)
    if c.get('l2') and lt >= c.get('d2', 0.45):
        f2 = font(BOLD, 100); w2 = d.textlength(c['l2'], font=f2)
        x = (W - w2) / 2; yb = y + 112
        d.rectangle((x - 18, yb + 8, x + w2 + 18, yb + 118), fill=RED)
        d.text((x, yb), c['l2'], font=f2, fill=WHITE)

def rapor(img, r, t):
    if t < r['t'] or t > r.get('end', 1e9): return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    x0, y0, x1 = 60, 1300, W - 60; y1 = y0 + 90 + 72 * len(r['lines'])
    d.rounded_rectangle((x0, y0, x1, y1), 14, fill=(8, 10, 9, 205), outline=(200, 205, 200, 200), width=2)
    mono_text(d, (x0 + 28, y0 + 22), 'VARDİYA RAPORU – DENİZ A.', 30, (190, 195, 190, 255))
    d.line((x0 + 20, y0 + 70, x1 - 20, y0 + 70), fill=(120, 125, 120, 255), width=2)
    chars = int((t - r['t']) * 22); y = y0 + 92
    for k, line in enumerate(r['lines']):
        s = line[:max(0, chars)]; chars -= len(line) + 6
        fill = RED + (255,) if k == r.get('red', -1) else (235, 238, 235, 255)
        mono_text(d, (x0 + 30, y), s, 42, fill)
        if 0 < len(s) < len(line) or (len(s) == len(line) and k == len(r['lines']) - 1 and int(t * 2) % 2):
            cx = x0 + 30 + d.textlength(s.replace('İ', 'I'), font=font(MONO, 42)); d.rectangle((cx + 4, y + 40, cx + 26, y + 44), fill=fill)
        y += 72
    img.paste(ov, (0, 0), ov)

def defter(t, sh):
    img = Image.new('RGB', (W, H), (12, 12, 10)); d = ImageDraw.Draw(img)
    # paper lit by torch
    paper = Image.new('L', (W, H), 0); pd = ImageDraw.Draw(paper); pd.rectangle((70, 260, W - 70, 1500), fill=255)
    light = Image.new('L', (W, H), 0); ld = ImageDraw.Draw(light)
    cx, cy = W / 2 + 40 * np.sin(t * 0.7), 760 + 30 * np.cos(t * 0.5)
    for r in range(620, 0, -20): v = int(255 * (1 - r / 620) ** 0.6); ld.ellipse((cx - r * 1.1, cy - r, cx + r * 1.1, cy + r), fill=v)
    light = light.filter(ImageFilter.GaussianBlur(30))
    pa = np.asarray(paper, np.float32) / 255 * (np.asarray(light, np.float32) / 255)
    base = np.stack([pa * 236, pa * 222, pa * 182], -1) + 12
    # ruled lines + margin, modulated by light
    lines = Image.new('L', (W, H), 0); ldr = ImageDraw.Draw(lines)
    for yl in range(470, 1480, 96): ldr.line((70, yl, W - 70, yl), fill=110, width=2)
    ldr.line((190, 260, 190, 1500), fill=160, width=3)
    lm = np.asarray(lines, np.float32) / 255 * pa
    base[..., 0] -= lm * 90; base[..., 1] -= lm * 80; base[..., 2] -= lm * 40
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    hf = font(HAND, sh.get('handSize', 120)); ink = (40, 34, 30)
    lv = lambda c: tuple(int(v * (0.35 + 0.65 * float(np.asarray(light)[int(cy), int(cx)]) / 255)) for v in c)
    mono_text(d, (220, 330), sh.get('header','VARDİYA DEFTERİ – ARKA SAYFA'), 34, (120, 110, 92))
    for k, pl in enumerate(sh.get('pre', ['21.12  Devir teslime kimse gelmedi.'])): d.text((220, 500 + k*96), pl, font=font(HAND, 64), fill=(120, 112, 100))
    line = sh['text']; lt = t - sh['textAt']
    if lt > 0:
        n = int(len(line) * min(1, lt / 2.2))
        parts = sh.get('wrap', [line]); y = sh.get('textY', 700); used = 0
        for p in parts:
            seg = p[:max(0, n - used)]; used += len(p) + 1
            d.text((220, y), seg, font=hf, fill=(150, 25, 20) if (sh.get('redLast') and p is parts[-1]) else ink); y += int(sh.get('handSize', 120) * 1.25)
        if lt > 2.4:
            w = d.textlength(parts[-1], font=hf); d.line((220, y - 10, 220 + w, y - 10), fill=(160, 28, 22), width=7)
    return img


def radio(t, sh):
    img = Image.new('RGB', (W, H), (6, 8, 7)); d = ImageDraw.Draw(img)
    # device body
    d.rounded_rectangle((170, 420, W - 170, 1380), 40, fill=(28, 30, 28), outline=(70, 74, 70), width=4)
    d.rectangle((520, 250, 560, 420), fill=(30, 32, 30))  # antenna
    # grille
    for yy in range(980, 1330, 26):
        for xx in range(230, W - 230, 26): d.ellipse((xx, yy, xx + 10, yy + 10), fill=(12, 13, 12))
    # display
    d.rounded_rectangle((240, 500, W - 240, 900), 16, fill=(18, 34, 22), outline=(60, 90, 66), width=3)
    talking = any(a <= t <= b for a, b in sh.get('talk', []))
    on = t >= sh.get('onAt', 0)
    gc = (120, 235, 150) if on else (40, 60, 45)
    mono_text(d, (275, 525), 'KANAL 07', 54, gc)
    mono_text(d, (W - 410, 525), 'RX' if talking and int(t * 4) % 2 else '  ', 54, (235, 80, 70))
    # waveform bars
    rs = np.random.default_rng(int(t * 24))
    for k in range(22):
        x = 275 + k * 24; amp = (rs.random() * 120 + 10) if talking else (rs.random() * 8 + 2 if on else 0)
        d.rectangle((x, 760 - amp / 2, x + 14, 760 + amp / 2), fill=gc)
    mono_text(d, (275, 840), sh.get('freq', '446.0875 MHz'), 34, gc)
    # glow when talking
    if talking:
        glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).rounded_rectangle((220, 480, W - 220, 920), 30, fill=60)
        glow = glow.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(10)).resize((W, H))
        img = Image.composite(Image.new('RGB', (W, H), (80, 200, 110)), img, glow)
    return grade_soft(img, t)

def grade_soft(img, t):
    a = np.asarray(img, np.int16)
    n = (NOISE[int(t * 24) % 8] * 0.6).astype(np.int16)[..., None]
    return Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8))

def endcard(t, sh):
    img = Image.new('RGB', (W, H), (22, 22, 22)); d = ImageDraw.Draw(img)
    f1 = font(BOLD, 110); y = 640
    s1 = sh['q1']; w = d.textlength(s1, font=f1); d.text(((W - w) / 2, y), s1, font=f1, fill=WHITE if t > 0.3 else (90, 90, 90))
    if t > 0.7:
        s2 = sh['q2']; f2 = font(BOLD, 104); w = d.textlength(s2, font=f2); x = (W - w) / 2
        d.rectangle((x - 20, y + 140, x + w + 20, y + 262), fill=RED); d.text((x, y + 128), s2, font=f2, fill=WHITE)
    if t > 1.4:
        for k, (lab, txt) in enumerate(sh.get('opts', [])):
            yy = y + 330 + k * 120
            d.rounded_rectangle((210, yy, W - 210, yy + 96), 10, outline=(220, 220, 220), width=3)
            d.rectangle((210, yy, 290, yy + 96), fill=RED); d.text((236, yy + 8), lab, font=font(BOLD, 70), fill=WHITE)
            d.text((320, yy + 10), txt, font=font(BOLD, 68), fill=WHITE)
        fs = font(SEMI, 44); s = sh.get('cta', 'Yorumlara yaz'); w = d.textlength(s, font=fs); d.text(((W - w) / 2, y + 590), s, font=fs, fill=(200, 200, 200))
    if t > 2.2:
        a = min(1, (t - 2.2) / 0.6)
        mono_text(d, (W / 2 - 165, y + 700), 'KAMERA 7', 66, tuple(int(235 * a) for _ in range(3)))
        fs = font(BOLD, 46); s = sh['next']; w = d.textlength(s, font=fs); d.text(((W - w) / 2, y + 790), s, font=fs, fill=tuple(int(v * a) for v in RED))
    return img

gi = 0
for sh in ep:
    n = round(sh['dur'] * FPS)
    for i in range(n):
        t = i / FPS
        if sh['kind'] == 'cam':
            fr = sorted(glob.glob(f"{root}/{sh['name']}/*.jpg"))
            img = grade(Image.open(fr[min(i, len(fr) - 1)]), gi)
            d = ImageDraw.Draw(img); cam_overlay(d, sh['ov'], t)
        elif sh['kind'] == 'split':
            img = Image.new('RGB', (W, H), (0, 0, 0))
            for k, (nm, ov, lab) in enumerate(sh['parts']):
                fr = sorted(glob.glob(f"{root}/{nm}/*.jpg")); src = Image.open(fr[min(i, len(fr) - 1)])
                src = src.crop((0, 220, 720, 1060))  # 720x840 -> fit 1080x950
                g = grade(src, gi + k, (1080, 950)); img.paste(g, (0, k * 970))
                d = ImageDraw.Draw(img); mono_text(d, (40, k * 970 + 30), ov['cam'] + '  ' + clock(ov['time'], t), 40, (235, 240, 235))
                if t > 0.4 + k * 0.6:
                    fb = font(BOLD, 84); w = d.textlength(lab, font=fb); yb = k * 970 + 820
                    d.rectangle((W - w - 80, yb + 6, W - 40, yb + 100), fill=RED if k else (30, 30, 30)); d.text((W - w - 60, yb - 4), lab, font=fb, fill=WHITE)
            ImageDraw.Draw(img).rectangle((0, 950, W, 970), fill=(0, 0, 0))
        elif sh['kind'] == 'defter':
            img = defter(t, sh)
        elif sh['kind'] == 'radio':
            img = radio(t, sh)
        else:
            img = endcard(t, sh)
        for c in sh.get('caps', []): caption(img, c, t, sh.get('capY', 1190))
        if sh.get('rapor'): rapor(img, sh['rapor'], t)
        fi = sh.get('fadeIn', 0)
        if fi and t < fi: img = Image.blend(Image.new('RGB', (W, H)), img, t / fi)
        img.save(f"{outd}/f{gi:05d}.jpg", quality=90); gi += 1
print('frames', gi)
