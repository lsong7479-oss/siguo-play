#!/usr/bin/env python3
# 官网玩法区另外六张图（地图、开拓地与大地图、剧情、模式与难度、精英与家族、养成与收集）：用游戏仓库和官网现有的游戏素材合成，不用截图
#   media/promo/map.webp     12 张地图的局内画面拼成一墙（官网地图图廊 media/maps/，tools/export_maps.py 在游戏里截的），每张取中间放大，左下标地图名
#   media/promo/settle.webp  大地图：游戏的新版大地图（art/gemini/大地图/成品 的底图和图标，国名地名、商路照游戏的叠法），取王国一带
#   media/promo/story.webp   剧情对话：亚瑟、罗宾汉的立绘（art/portraits/）+ 第一卷亚瑟的一句原台词（src/data/story_n1_say.js），底图是荒野地图
#   media/promo/modes.webp   常规、无尽、噩梦、炼狱四栏，底图是四张地图的局内画面
#   media/promo/family.webp  一家人：新版精英小人（art/gemini/兵种/成品 的 el_ 男版、elf_ 女版、孩子、婴儿）
#   media/promo/gacha.webp   五张英雄立绘扇形摆开（art/portraits/）
#   media/promo/play.webp    娱乐模式：突破模式的局内画面（tools/promo_src/breakout.webp，游戏仓库 tools/stats/bka_shot.py 在正式版里截的）
#   media/promo/device.webp  精英装置：15 种装置（art/gemini/精英装置/成品，名单读 CFG.y2.dv.list）
#   media/promo/silk.webp    丝绸古道：主堡行军途中的局内画面（media/maps/<丝绸古道>.webp）
# 用法：python3 tools/make_promo2.py [游戏仓库路径]
import json, math, os, re, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_promo import SITE, GAME, OUT, W, H, BODY, bg, ground, shadow, vignette, title_font, wrap

MAPS = {m['id']: m for p in json.load(open(os.path.join(SITE, 'media', 'maps', 'list.json'), encoding='utf-8')) for m in p['maps']}
EL = os.path.join(GAME, 'art', 'gemini', '兵种', '成品'); POR = os.path.join(GAME, 'art', 'portraits')


def mapshot(k, zoom=1.0):   # 地图图廊的局内画面（1280 × 720），zoom > 1 取中间一块放大
    im = Image.open(os.path.join(SITE, MAPS[k]['img'])).convert('RGB')
    if zoom > 1:
        w, h = im.size; cw, ch = w / zoom, h / zoom; im = im.crop((int((w - cw) / 2), int((h - ch) / 2), int((w + cw) / 2), int((h + ch) / 2)))
    return im


def fit(im, w, h):   # 等比铺满再居中裁
    s = max(w / im.size[0], h / im.size[1]); im = im.resize((max(w, round(im.size[0] * s)), max(h, round(im.size[1] * s))), Image.LANCZOS)
    x, y = (im.size[0] - w) // 2, (im.size[1] - h) // 2; return im.crop((x, y, x + w, y + h))


def label(d, xy, text, font, fill=(243, 198, 74), sh=(10, 6, 4)):
    x, y = xy; d.text((x + 2, y + 2), text, font=font, fill=sh); d.text((x, y), text, font=font, fill=fill)


# —— 地图：12 张拼一墙 ——
MAPWALL = ['wild', 'tundra', 'desert', 'temple', 'cathedral', 'elemForest', 'lavaLand', 'despairIsle', 'ghostShip', 'vampCastle', 'hbsAbyss', 'silkRoad']


def maps():
    im = Image.new('RGB', (W, H), (14, 10, 16)); d = ImageDraw.Draw(im); nf = title_font(''.join(MAPS[k]['name'] for k in MAPWALL), 22)
    cols, rows, g = 4, 3, 6; tw = (W - g * (cols + 1)) // cols; th = (H - g * (rows + 1)) // rows
    for i, k in enumerate(MAPWALL):
        x = g + (i % cols) * (tw + g); y = g + (i // cols) * (th + g)
        im.paste(fit(mapshot(k, 1.8), tw, th), (x, y))
        n = MAPS[k]['name']; bw = d.textlength(n, font=nf) + 18
        d.rectangle((x, y + th - 34, x + bw, y + th), fill=(14, 10, 16)); label(d, (x + 9, y + th - 30), n, nf)
    return vignette(im, 0.35)


# —— 开拓地与大地图：游戏的新版大地图（12-12 铁R1 新版美术：art/gemini/大地图/成品 的 2 倍自然色底图 + 96 × 96 斜俯视图标，
#     国名地名、商路照 ui/worldmap.js 的新版画法用代码叠：图标按 48 摆、top = y − 48 + 3；陆路浅金实线；地名 data/wm_names.js）
WMV = os.path.join(GAME, 'art', 'gemini', '大地图', '成品')


def wm_data():   # 用 node 读游戏的 data/worldmap.js、data/wm_names.js
    import subprocess
    js = ("global.CFG={};const fs=require('fs');for(const f of ['worldmap.js','wm_names.js'])eval(fs.readFileSync(process.argv[1]+'/'+f,'utf8'));"
          "const M=CFG.worldMap;process.stdout.write(JSON.stringify({W:M.W,H:M.H,regions:M.regions,roads:M.roads||[],names:CFG.worldMapNames||[]}))")
    return json.loads(subprocess.check_output(['node', '-e', js, os.path.join(GAME, 'src', 'data')]))


def settle():
    D = wm_data(); base = Image.open(os.path.join(WMV, 'base_nat_2x.webp')).convert('RGBA'); k = base.size[0] / D['W']
    x0, y0, cw = 500, 120, 1100; ch = cw * H / W   # 王国一带（底图像素）
    im = base.crop((int(x0 * k), int(y0 * k), int((x0 + cw) * k), int((y0 + ch) * k))); P = lambda x, y: ((x - x0) * k, (y - y0) * k)
    d = ImageDraw.Draw(im); R = D['regions']
    for a, b in D['roads']:   # 陆路：同 wmOverlay 的弯法，两头离地区中心 14 像素以内不画
        A, B = R.get(a), R.get(b)
        if not A or not B: continue
        dx, dy = B['x'] - A['x'], B['y'] - A['y']; n = math.hypot(dx, dy) or 1; bend = 5 if (len(a) + len(b)) % 2 else -5; pts = []
        for t in [i / 24 for i in range(25)]:
            sv = math.sin(t * math.pi) * bend; x = A['x'] + dx * t - dy / n * sv; y = A['y'] + dy * t + dx / n * sv
            if math.hypot(x - A['x'], y - A['y']) < 14 or math.hypot(x - B['x'], y - B['y']) < 14: continue
            pts.append(P(x, y))
        if len(pts) > 1: d.line(pts, fill=(226, 196, 138, 210), width=max(2, round(2.4 * k)), joint='curve')
    for t, x, y, sz, kind in D['names']:
        f = ImageFont.truetype(BODY, max(10, round(sz * k * (1.0 if kind == 'n' else 0.95))))
        if kind == 'n': t = ' '.join(t)
        tw = d.textlength(t, font=f); px, py = P(x, y)
        d.text((px - tw / 2, py - f.size / 2), t, font=f, fill=(58, 42, 28, 110 if kind == 'n' else 215))
    ic = Image.open(os.path.join(WMV, 'icons96.png')).convert('RGBA'); s48 = round(48 * k)
    for r in sorted(R.values(), key=lambda r: r['y']):
        if 'i' not in r: continue
        cell = ic.crop((r['i'] * 96, 0, r['i'] * 96 + 96, 96)).resize((s48, s48), Image.LANCZOS)
        px, py = P(r['x'] - 24, r['y'] - 48 + 3); im.alpha_composite(cell, (int(px), int(py)))
    return vignette(im.resize((W, H), Image.LANCZOS).convert('RGB'), 0.4)


# —— 剧情：立绘 + 一句原台词 ——
SAY = ('亚瑟', 'arthur')


def story_line():   # 第一卷台本里亚瑟的这一句（从 story_n1_say.js 里取，确认原文还在）
    s = open(os.path.join(GAME, 'src', 'data', 'story_n1_say.js'), encoding='utf-8').read()
    t = '等我们把这片荒野守下来、种出了粮食，就把留在王都城外的家人都接过来。'
    assert '["arthur","%s"' % t in s, '台词不在台本里了，换一句'
    return t


def story():
    im = mapshot('wild', 1.6); im = fit(im, W, H).filter(ImageFilter.GaussianBlur(1.2)); im = ImageEnhance.Brightness(im).enhance(0.42).convert('RGBA')
    rb = Image.open(os.path.join(POR, 'robin.webp')).convert('RGBA'); rb = rb.resize((int(rb.size[0] * 1.3), int(rb.size[1] * 1.3)), Image.LANCZOS)
    rb = Image.alpha_composite(Image.new('RGBA', rb.size, (0, 0, 0, 0)), rb); k = ImageEnhance.Brightness(rb).enhance(0.55); rb = Image.composite(k, Image.new('RGBA', rb.size, (0, 0, 0, 0)), rb.split()[3])
    rb = rb.transpose(Image.FLIP_LEFT_RIGHT)
    im.alpha_composite(rb, (W - rb.size[0] - 190, H - rb.size[1] - 90))
    ar = Image.open(os.path.join(POR, 'arthur.webp')).convert('RGBA'); ar = ar.resize((int(ar.size[0] * 1.45), int(ar.size[1] * 1.45)), Image.LANCZOS)
    im.alpha_composite(ar, (190, H - ar.size[1] - 50))
    d = ImageDraw.Draw(im); x0, y0, x1, y1 = 212, 396, W - 212, H - 46   # 手机上玩法图居中裁成正方形（中间 576 宽），对话框放在这一段里
    d.rectangle((x0, y0, x1, y1), fill=(16, 11, 16, 236)); d.rectangle((x0, y0, x1, y1), outline=(7, 5, 10), width=2); d.rectangle((x0 + 2, y0 + 2, x1 - 2, y1 - 2), outline=(176, 132, 58), width=3)
    nm, _ = SAY; nf = title_font(nm, 30); bw = d.textlength(nm, font=nf) + 34
    d.rectangle((x0 + 22, y0 - 22, x0 + 22 + bw, y0 + 18), fill=(40, 26, 18)); d.rectangle((x0 + 22, y0 - 22, x0 + 22 + bw, y0 + 18), outline=(176, 132, 58), width=3)
    label(d, (x0 + 39, y0 - 19), nm, nf)
    tf = ImageFont.truetype(BODY, 25)
    for i, l in enumerate(wrap(d, story_line(), tf, x1 - x0 - 64)): d.text((x0 + 32, y0 + 36 + i * 38), l, font=tf, fill=(236, 226, 204))
    d.polygon([(x1 - 40, y1 - 34), (x1 - 26, y1 - 34), (x1 - 33, y1 - 26)], fill=(243, 198, 74))
    return im.convert('RGB')


# —— 模式与难度：四栏 ——
MODES = [('常规', 'wild', None, 0.0), ('无尽', 'endlessDesert', (60, 110, 200), 0.0), ('噩梦', 'vampCastle', (130, 60, 190), 0.0), ('炼狱', 'lavaAbyss', (210, 40, 30), 0.0)]


def modes():
    im = Image.new('RGB', (W, H), (8, 6, 10)); d = ImageDraw.Draw(im); nf = title_font(''.join(m[0] for m in MODES), 64)
    g = 6; pw = (W - g * 5) // 4
    for i, (n, k, tint, dx) in enumerate(MODES):
        m = mapshot(k); w0, h0 = m.size; ch = h0 / 1.5; cw = ch * pw / (H - 2 * g); cx = w0 / 2 + dx * w0   # 放大 1.5 倍，取中间（主堡在中间）
        p = m.crop((int(cx - cw / 2), int((h0 - ch) / 2), int(cx + cw / 2), int((h0 + ch) / 2))).resize((pw, H - 2 * g), Image.LANCZOS)
        if tint: p = Image.blend(p, Image.new('RGB', p.size, tint), 0.22)
        p = ImageEnhance.Brightness(p).enhance(0.8 + 0.0 * i)
        sh = Image.new('L', p.size, 0); ds = ImageDraw.Draw(sh)
        for y in range(p.size[1]): ds.line((0, y, p.size[0], y), fill=int(200 * max(0, (y / p.size[1] - 0.45) / 0.55) ** 1.4))
        p = Image.composite(Image.new('RGB', p.size, (8, 6, 10)), p, sh)
        x = g + i * (pw + g); im.paste(p, (x, g))
        col = (243, 198, 74) if not tint else tuple(min(255, int(c * 0.5 + 150)) for c in tint)
        tw = d.textlength(n, font=nf); label(d, (x + (pw - tw) / 2, H - 150), n, nf, fill=col)
        for s in range(i + 1):   # 难度格：一格到四格
            cx = x + pw / 2 + (s - i / 2) * 20; d.rectangle((cx - 6, H - 58, cx + 6, H - 46), fill=col, outline=(10, 6, 4))
    return vignette(im, 0.3)


# —— 精英与家族：一家人 ——
FAM_FRONT = ['el_paladin', 'el_kid', 'el_baby', 'elf_priest']   # 父亲、孩子、婴儿、母亲
FAM_BACK = ['el_wizard', 'elf_ranger', 'el_greatsword', 'elf_bard', 'el_musketeer', 'elf_druid', 'el_templar', 'elf_mage']


def el(k, s):
    im = Image.open(os.path.join(EL, k + '.png')).convert('RGBA'); return im.resize((im.size[0] * s, im.size[1] * s), Image.NEAREST)


def family():
    im = bg(glow=(220, 150, 110), seed=6).convert('RGBA'); gy = 470; ground(im, gy)
    back = [el(k, 4) for k in FAM_BACK if os.path.exists(os.path.join(EL, k + '.png'))]
    gap = 22; tot = sum(b.size[0] for b in back) + gap * (len(back) - 1); x = (W - tot) / 2
    for b in back:
        b2 = Image.composite(ImageEnhance.Brightness(b).enhance(0.6), Image.new('RGBA', b.size, (0, 0, 0, 0)), b.split()[3])
        im.alpha_composite(b2, (int(x), gy - 150 - b.size[1])); x += b.size[0] + gap
    front = [el(k, 6) for k in FAM_FRONT]; gap = 26; tot = sum(f.size[0] for f in front) + gap * (len(front) - 1); x = (W - tot) / 2; mid = []
    for f in front:
        shadow(im, int(x + f.size[0] / 2), gy + 4, f.size[0] // 2); im.alpha_composite(f, (int(x), gy + 6 - f.size[1])); mid.append(x + f.size[0] / 2); x += f.size[0] + gap
    return vignette(im.convert('RGB'), 0.5)


# —— 养成与收集：立绘扇形 ——
GACHA = ['merlin', 'saintKnightW', 'arthur3', 'sk_carolineRoyal', 'ironMarshal']


def gacha():
    im = bg(glow=(214, 170, 80), seed=7).convert('RGBA'); n = len(GACHA)
    order = sorted(range(n), key=lambda i: -abs(i - n // 2))
    for i in order:
        p = Image.open(os.path.join(POR, GACHA[i] + '.webp')).convert('RGBA'); s = 1.32 if i == n // 2 else 1.08
        p = p.resize((int(p.size[0] * s), int(p.size[1] * s)), Image.LANCZOS)
        if i != n // 2: p = Image.composite(ImageEnhance.Brightness(p).enhance(0.72), Image.new('RGBA', p.size, (0, 0, 0, 0)), p.split()[3])
        off = i - n // 2; r = p.rotate(-off * 6, resample=Image.BICUBIC, expand=True)
        x = int(W / 2 + off * 190 - r.size[0] / 2); y = int(H - r.size[1] + abs(off) * 26 + 6)
        im.alpha_composite(r, (x, y))
    return vignette(im.convert('RGB'), 0.5)


# —— 娱乐模式：突破模式局内画面 ——
def play():
    im = Image.open(os.path.join(SITE, 'tools', 'promo_src', 'breakout.webp')).convert('RGB').crop((345, 212, 1125, 651))   # 士兵、英雄、亡灵都在这一块，两者交界在正中（手机裁成正方形也看得到）
    return vignette(im.resize((W, H), Image.LANCZOS), 0.3)


# —— 精英装置：15 种摆三排 ——
def device():
    s = open(os.path.join(GAME, 'src', 'data', 'el_dev.js'), encoding='utf-8').read()
    ks = re.findall(r"'(\w+)'", re.search(r'list:\[([^\]]+)\]', s).group(1)); D = os.path.join(GAME, 'art', 'gemini', '精英装置', '成品')
    im = bg(glow=(200, 140, 70), seed=8).convert('RGBA'); d = ImageDraw.Draw(im); cols = 5; c = 172; g = 14; x0 = (W - cols * c - (cols - 1) * g) // 2; rows = (len(ks) + cols - 1) // cols; y0 = (H - rows * c - (rows - 1) * g) // 2
    for i, k in enumerate(ks):
        x = x0 + i % cols * (c + g); y = y0 + i // cols * (c + g)
        d.rectangle((x, y, x + c, y + c), fill=(24, 17, 24, 235), outline=(7, 5, 10), width=3); d.rectangle((x + 3, y + 3, x + c - 3, y + c - 3), outline=(150, 110, 52), width=3)
        a = Image.open(os.path.join(D, 'dvb_' + k + '.png')).convert('RGBA').resize((128, 128), Image.NEAREST); im.alpha_composite(a, (x + (c - 128) // 2, y + (c - 128) // 2))
    return vignette(im.convert('RGB'), 0.35)


# —— 丝绸古道 ——
SILK = 'silkRoad'


def silk(): return vignette(fit(mapshot(SILK, 1.35), W, H), 0.4)


def main():
    os.makedirs(OUT, exist_ok=True)
    for n, f in (('map', maps), ('settle', settle), ('story', story), ('modes', modes), ('family', family), ('gacha', gacha), ('play', play), ('device', device), ('silk', silk)):
        f().save(os.path.join(OUT, n + '.webp'), 'WEBP', quality=86, method=6)
    print('玩法图：', ', '.join(sorted(os.listdir(OUT))))


if __name__ == '__main__':
    main()
