#!/usr/bin/env python3
# 官网宣传图（玩法区三张 + 横版分享图）：直接用游戏仓库里的新版美术合成，不用截图
#   media/promo/heroes.webp  新版英雄小人列队（art/gemini/英雄/GPT小人，有 art/新版/英雄小人 的优先）
#   media/promo/cards.webp   三张卡牌扇形摆开，画成官网图廊同款竖版卡（小卡图 media/cards/art/，tools/card_art.py 裁的）
#   media/promo/towers.webp  新版建筑一排（media/towers/*.webp，tools/export_towers.py 导的）
#   media/share.jpg          横版分享图 1200 × 630（首屏主视觉 + 标题字），给 og:image
# 玩法区的图是 16:9，手机上居中裁成正方形，所以要紧的内容都放在中间
# 用法：python3 tools/make_promo.py [游戏仓库路径]（先跑 export_towers.py、export_cards.py；改了建筑图、卡面后重跑）
import glob, io, math, os, random, re, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SITE, '..', 'siguo-kaituozhe'))
OUT = os.path.join(SITE, 'media', 'promo')
W, H = 1024, 576


def bg(w=W, h=H, glow=(214, 160, 70), seed=1):   # 深色底 + 中间一团暖光 + 一层像素颗粒
    im = Image.new('RGB', (w, h), (16, 12, 18)); px = im.load(); cx, cy = w / 2, h * 0.58; R = math.hypot(w / 2, h / 2)
    rnd = random.Random(seed)
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = math.hypot((x - cx) / 1.25, y - cy) / R; k = max(0.0, 1 - d * 1.6) ** 2 * 0.42; n = rnd.random() * 6
            c = tuple(int(16 + (g - 16) * k + n) for g in glow)
            for dy in (0, 1):
                for dx in (0, 1):
                    if x + dx < w and y + dy < h: px[x + dx, y + dy] = c
    return im


def ground(im, y, col=(40, 30, 26)):   # 一条地面：深色带 + 上沿一道亮线
    d = ImageDraw.Draw(im); w, h = im.size
    d.rectangle((0, y, w, h), fill=col); d.rectangle((0, y, w, y + 1), fill=(96, 74, 50))
    return im


def shadow(im, cx, y, rw):   # 脚下一块椭圆影子
    sh = Image.new('L', im.size, 0); ImageDraw.Draw(sh).ellipse((cx - rw, y - rw // 4, cx + rw, y + rw // 4), fill=110)
    im.paste((8, 6, 10), (0, 0), sh.filter(ImageFilter.GaussianBlur(3)))


def vignette(im, a=0.55):
    w, h = im.size; m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m)
    for i in range(40):
        d.rectangle((i * w / 80, i * h / 80, w - i * w / 80, h - i * h / 80), outline=int(255 * a * (1 - i / 40)))
    return Image.composite(Image.new('RGB', (w, h), (6, 4, 8)), im, m.filter(ImageFilter.GaussianBlur(24)))


# —— 英雄小人列队 ——
HEROES = [['merlin', 'priest', 'xuanzang', 'plagueDoctor', 'tamamo', 'robin', 'kate', 'sniper', 'lola'],
          ['napoleon', 'gunslinger', 'engineer', 'arthur', 'saintKnight', 'paladin', 'dragonSlayer', 'merchant', 'theo'],
          ['judgeKnight', 'camelKnight', 'mammothKnight', 'dracula', 'sunPrince', 'xina', 'redGeneral', 'taoMaster', 'nightPrincess']]


def hero_img(k):
    for d in ('art/新版/英雄小人', 'art/gemini/英雄/GPT小人'):
        f = os.path.join(GAME, d, k + '.png')
        if os.path.exists(f): return Image.open(f).convert('RGBA')
    return None


def heroes():
    im = bg(seed=2); rows = len(HEROES); S = 3; base = [262, 398, 540]   # 三排脚底的 y（后排小一点、靠上）
    for r, row in enumerate(HEROES):
        s = S if r else S - 0.5; sp = W / (len(row) + 0.6); y0 = base[r]
        for i, k in enumerate(row):
            h = hero_img(k)
            if not h: continue
            h = h.crop(h.getbbox()); tw, th = int(h.size[0] * s), int(h.size[1] * s); h = h.resize((tw, th), Image.NEAREST)
            cx = int(sp * (i + 0.8) + (sp / 2 if r == 1 else 0) - sp / 4)
            shadow(im, cx, y0, tw // 2)
            im.paste(h, (cx - tw // 2, y0 - th), h)
    return vignette(im)


# —— 三张卡牌扇形（画成官网图廊同款的竖版卡：小卡牌图 + 品质、种类、卡名、说明）——
CARDS = ['gunpowder', 'heroCall', 'beidou']
BODY = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'


def card_info():   # 从 index.html 的卡牌图廊取每张卡的品质行、种类、配色（build_gallery.js 写的）
    s = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read(); D = {}
    for m in re.finditer(r'<figure class="cf"[^>]*data-c="(\w+)"[^>]*style="--qc:([^;]+);--bg:([^"]+)"><div class="cf-top"><span class="cf-q">([^<]*)</span><span class="cf-k">([^<]*)</span>.*?<b class="cf-n">([^<]*)</b><p class="cf-d">([^<]*)</p>', s):
        D[m.group(1)] = dict(qc=m.group(2), bg=m.group(3), q=m.group(4), k=m.group(5), n=m.group(6), d=m.group(7).replace('&amp;', '&'))
    return D


def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def wrap(d, text, font, w):   # 按宽度换行；标点不放行首，数字和百分号不拆开
    P = '，,。.；;：:、）)%~'; A = lambda c: (c.isascii() and (c.isalnum() or c in '+-%~.')) or c in '～％'
    lines = []
    while text:
        k = 1
        while k < len(text) and d.textlength(text[:k + 1], font=font) <= w: k += 1
        if k < len(text):
            j = k
            while j > 1 and (text[j] in P or (A(text[j]) and A(text[j - 1]))): j -= 1
            if j > k // 2: k = j
        lines.append(text[:k].rstrip()); text = text[k:].lstrip()
    return lines


def draw_card(c, nf, W0=240):
    H0 = W0 * 7 // 5; qc = hexrgb(c['qc']); bgc = hexrgb(c['bg'])
    im = Image.new('RGBA', (W0, H0), (20, 15, 23, 255)); px = im.load()
    for y in range(H0):   # 卡底：卡图那块的底色往外渐暗
        for x in range(W0):
            t = min(1.0, math.hypot((x - W0 / 2) / W0, (y - H0 * 0.32) / H0) * 2.2)
            px[x, y] = tuple(int(bgc[i] * (1 - t) + (20, 15, 23)[i] * t) for i in range(3)) + (255,)
    d = ImageDraw.Draw(im); sf = ImageFont.truetype(BODY, 13); df = ImageFont.truetype(BODY, 14)
    d.rectangle((0, 0, W0 - 1, H0 - 1), outline=(7, 5, 10), width=2); d.rectangle((2, 2, W0 - 3, H0 - 3), outline=qc, width=3)
    d.text((14, 12), c['q'], font=sf, fill=qc); d.text((W0 - 14 - d.textlength(c['k'], font=sf), 12), c['k'], font=sf, fill=(170, 160, 150))
    a = Image.open(os.path.join(SITE, 'media', 'cards', 'art', c['id'] + '.webp')).convert('RGBA'); a = a.resize((112, 163), Image.LANCZOS)
    im.alpha_composite(a, ((W0 - 112) // 2, 34))
    n = c['n']; d.text(((W0 - d.textlength(n, font=nf)) / 2, 204), n, font=nf, fill=qc)
    ls = wrap(d, c['d'], df, W0 - 30)[:4]
    for i, l in enumerate(ls): d.text(((W0 - d.textlength(l, font=df)) / 2, 244 + i * 21), l, font=df, fill=(232, 222, 200))
    return im


def cards():
    im = bg(glow=(150, 80, 200), seed=3); D = card_info(); nf = title_font(''.join(D[k]['n'] for k in CARDS if k in D), 26)
    ang = [10, 0, -10]; xs = [W / 2 - 272, W / 2, W / 2 + 272]
    for i in (0, 2, 1):   # 中间那张最后贴，压在上面
        c = dict(D[CARDS[i]], id=CARDS[i]); cd = draw_card(c, nf, 260 if i == 1 else 240)
        sh = Image.new('RGBA', (cd.size[0] + 40, cd.size[1] + 40), (0, 0, 0, 0)); sh.paste((0, 0, 0, 170), (20, 28, 20 + cd.size[0], 28 + cd.size[1]))
        sh = sh.filter(ImageFilter.GaussianBlur(10)); sh.alpha_composite(cd, (20, 20)); r = sh.rotate(ang[i], resample=Image.BICUBIC, expand=True)
        y = 280 - r.size[1] // 2 + (26 if i != 1 else 0)
        im.paste(r, (int(xs[i] - r.size[0] / 2), y), r)
    return vignette(im, 0.5)


# —— 新版建筑一排 ——
TOWERS = ['arrowTower', 'cannon', 'holyFlameTower', 'heavyCatapult', 'lightningTower', 'repairCenter', 'musketTower']


def towers():
    im = bg(glow=(120, 150, 90), seed=4); gy = 452; ground(im, gy)
    ims = [Image.open(os.path.join(SITE, 'media', 'towers', k + '.webp')).convert('RGBA') for k in TOWERS if os.path.exists(os.path.join(SITE, 'media', 'towers', k + '.webp'))]
    gap = 22; s = min(2.2, (W * 0.95 - gap * (len(ims) - 1)) / sum(t.size[0] for t in ims), 360 / max(t.size[1] for t in ims))   # 原图已是 2 倍像素，再放大到一排刚好
    ims = [t.resize((max(1, round(t.size[0] * s)), max(1, round(t.size[1] * s))), Image.NEAREST) for t in ims]
    tot = sum(t.size[0] for t in ims) + gap * (len(ims) - 1); x = (W - tot) / 2
    for t in ims:
        shadow(im, int(x + t.size[0] / 2), gy + 6, t.size[0] // 2); im.paste(t, (int(x), gy + 8 - t.size[1]), t); x += t.size[0] + gap
    return vignette(im, 0.5)


# —— 横版分享图 ——
def title_font(text, size):   # 从游戏同款字体（media/fonts/zcool 的分块）里取这几个字，合成一个临时字体
    from fontTools.ttLib import TTFont
    from fontTools import subset
    from fontTools.merge import Merger
    FD = os.path.join(SITE, 'media', 'fonts'); css = open(os.path.join(FD, 'fonts.css'), encoding='utf-8').read()
    blocks = re.findall(r"src: url\((zcool/[^)]+)\).*?unicode-range: ([^;]+);", css, re.S)
    def covers(r, o):
        for p in r.split(','):
            a, _, b = p.strip()[2:].partition('-')
            if int(a, 16) <= o <= int(b or a, 16): return True
        return False
    parts = []
    for f, r in blocks:
        want = {c for c in text if covers(r, ord(c))}
        if not want: continue
        ft = TTFont(os.path.join(FD, f)); o = subset.Options(); o.layout_features = []; o.notdef_outline = True
        sb = subset.Subsetter(o); sb.populate(unicodes=[ord(c) for c in want]); sb.subset(ft); ft.flavor = None
        b = io.BytesIO(); ft.save(b); b.seek(0); parts.append(b)
    m = Merger().merge(parts); b = io.BytesIO(); m.save(b); b.seek(0)
    return ImageFont.truetype(b, size)


def share():
    w, h = 1200, 630; im = Image.new('RGB', (w, h), (11, 8, 13))
    k = Image.open(os.path.join(SITE, 'media', 'keyart.webp')).convert('RGB'); k = k.resize((h * k.size[0] // k.size[1], h), Image.LANCZOS)
    im.paste(k, (w - k.size[0] + 40, 0))
    g = Image.new('L', (w, h), 0); gp = g.load()
    for x in range(w):
        a = int(255 * max(0.0, min(1.0, (720 - x) / 420)))
        for y in range(h): gp[x, y] = a
    im = Image.composite(Image.new('RGB', (w, h), (11, 8, 13)), im, g)
    d = ImageDraw.Draw(im); T = '死国开拓者'; S1 = '像素塔防 · 英雄操控 · 家族传承 · 肉鸽卡牌'; S2 = '免费游玩 · 网页 / 电脑 / 安卓'
    ft = title_font(T + S1 + S2, 118); fs = title_font(T + S1 + S2, 34); fx = title_font(T + S1 + S2, 28)
    x0 = 72
    d.text((x0 + 5, 190 + 6), T, font=ft, fill=(20, 10, 4))
    d.text((x0, 190), T, font=ft, fill=(243, 198, 74))
    def seg(y, text, font, col):   # 「·」游戏字体里没有：按「·」切开，中间画一个小方点
        x = x0 + 4; ps = [p.strip() for p in text.split('·')]
        for i, p in enumerate(ps):
            if i: cy = y + font.size * 0.62; d.rectangle((x + 10, cy - 3, x + 15, cy + 2), fill=(124, 196, 100)); x += 26
            d.text((x, y), p, font=font, fill=col); x += d.textlength(p, font=font)
    seg(345, S1, fs, (232, 222, 200)); seg(400, S2, fx, (170, 160, 150))
    d.rectangle((x0 + 4, 450, x0 + 124, 453), fill=(124, 196, 100))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    for n, f in (('heroes', heroes), ('cards', cards), ('towers', towers)):
        f().save(os.path.join(OUT, n + '.webp'), 'WEBP', quality=86, method=6)
    share().save(os.path.join(SITE, 'media', 'share.jpg'), 'JPEG', quality=88, optimize=True, progressive=True)
    print('宣传图：', ', '.join(sorted(os.listdir(OUT))), '+ share.jpg')


if __name__ == '__main__':
    main()
