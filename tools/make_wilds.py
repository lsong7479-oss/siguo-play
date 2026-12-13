"""荒野分析攻略的配图：亡灵图鉴卡、精英与首领卡、20 波出怪表。
用法：python3 tools/make_wilds.py ../siguo-kaituozhe
数值从游戏数据表读（tools/game_cfg 同 export_towers 的读取方式），亡灵像素图取 art/gemini/亡灵/成品。"""
import sys, os
from PIL import Image, ImageDraw, ImageFont

GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '../siguo-kaituozhe')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'media', 'guide')
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
BG, PANEL, LINE = (23, 20, 28), (34, 30, 40), (70, 60, 50)
GOLD, TXT, MUT, RED = (226, 194, 122), (232, 226, 212), (165, 156, 138), (214, 108, 92)

def f(n): return ImageFont.truetype(FONT, n)

def cfg():   # 读数据表的办法照 tools/export_towers.py（srcorder 给的 data/ 文件顺序 + 同一个沙箱），只换最后输出的那几项
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import export_towers as ET
    ET.GAME = GAME
    head = ET.LOADER.split('const C=ctx.CFG')[0]
    tail = ("const C=ctx.CFG,ks=['zombie','skeleton','ghoul','skArcher','troll','skRider','vampire','skSniper','captain','skMage','baron','lich'];"
            "const o={err:ctx.__E,enemies:{},wild:C.maps.wild,reg:C.regularWaves};for(const k of ks)o.enemies[k]=C.enemies[k];"
            "process.stdout.write(JSON.stringify(o));")
    old = ET.LOADER
    ET.LOADER = head + tail
    try: return ET.game_cfg()
    finally: ET.LOADER = old

def sprite(k, scale):
    im = Image.open(os.path.join(GAME, 'art/gemini/亡灵/成品', k + '.png')).convert('RGBA')
    im = im.crop(im.getbbox())
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)

def boss(C):
    b = C['wild']['boss']
    return b[0] if isinstance(b, list) else b

def first_wave(C):
    w = C['wild']['waveGroups']; g = w['groups']; first = {}
    for i, row in enumerate(w['rows'], 1):
        for gk in row:
            for u in g[gk]['units']:
                first.setdefault(u, i)
    for i, r in enumerate(C['reg'], 1):
        for e in (r.get('elites') or []):
            first.setdefault(e, i)
    first.setdefault(boss(C), len(C['reg']))
    return first

TRAIT = {
    'zombie': '前排：血厚、走得慢', 'skeleton': '近战输出，偏斜 5%', 'ghoul': '快攻：移速快，偏斜 10%',
    'skArcher': '远程 5 格：先射士兵，再射塔', 'troll': '每秒回 0.6% 生命；打建筑 ×2', 'skRider': '冲锋：第一击伤害 ×2',
    'vampire': '吸血 25%，偏斜 15%', 'skSniper': '远程 8 格，暴击 +20%',
    'skMage': '法术弹 1.2 格范围；每 12 秒召唤 3 个骷髅',
    'captain': '冲锋第一击 ×2.5；4 格内亡灵移速 +20%；格挡 33%',
    'baron': '吸血 50%，偏斜 20%；4 格内亡灵吸血 +20%',
    'lich': '法术弹 1.8 格范围；每 15 秒召唤 6 骷髅 + 2 弓手；每 20 秒蓄力 1.2 秒放死亡新星（5 格 60 法伤）；不会被龙卷风卷走',
}
TIER = {1: '一阶', 2: '二阶', 3: '三阶', 4: '四阶 · 精英', 5: '五阶 · 首领'}

def wrap(d, text, font, width):
    lines, cur = [], ''
    for ch in text:
        if d.textlength(cur + ch, font=font) > width:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur: lines.append(cur)
    return lines

def card(C, first, k, W, H, scale, big=False):
    e = C['enemies'][k]
    im = Image.new('RGB', (W, H), PANEL); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=LINE, width=2)
    box_h = 196 if big else 176
    sp = sprite(k, 1); s = min(scale, (box_h - 22) // sp.height, (W - 30) // sp.width)
    sp = sp.resize((sp.width * s, sp.height * s), Image.NEAREST)
    im.paste(sp, ((W - sp.width) // 2, box_h - sp.height - 6), sp)
    y = box_h + 4
    fs = 30 if big else 26
    d.text((W // 2, y), e['name'], font=f(fs), fill=GOLD, anchor='ma'); y += fs + 6
    tag = TIER[e['tier']] + '  ·  第 %d 波起' % first[k] if e['tier'] < 4 else TIER[e['tier']] + '  ·  第 %d 波' % first[k]
    d.text((W // 2, y), tag, font=f(18), fill=MUT, anchor='ma'); y += 30
    stats = [('生命', e['hp']), ('防御', e['def']), ('伤害', e['dmg']), ('移速', e['speed'])]
    if e.get('range'): stats[3] = ('射程', e['range'])
    cw = (W - 24) // 4
    for i, (a, b) in enumerate(stats):
        x = 12 + cw * i + cw // 2
        d.text((x, y), a, font=f(16), fill=MUT, anchor='ma')
        d.text((x, y + 20), ('%g' % b), font=f(22), fill=TXT, anchor='ma')
    y += 54
    for ln in wrap(d, TRAIT[k], f(17), W - 28)[:4]:
        d.text((W // 2, y), ln, font=f(17), fill=TXT, anchor='ma'); y += 23
    return im

def sheet(C, first, keys, cols, W, H, scale, title, big, path):
    rows = (len(keys) + cols - 1) // cols; gap = 14; top = 64
    S = Image.new('RGB', (cols * W + (cols + 1) * gap, top + rows * H + (rows + 1) * gap - gap + 40), BG)
    d = ImageDraw.Draw(S)
    d.text((gap + 4, 18), title, font=f(30), fill=GOLD)
    for i, k in enumerate(keys):
        S.paste(card(C, first, k, W, H, scale, big), (gap + (i % cols) * (W + gap), top + (i // cols) * (H + gap)))
    d.text((S.width - gap, S.height - 30), '数值为普通难度第 1 波的基础值，之后逐波成长；图像取自游戏素材', font=f(16), fill=MUT, anchor='ra')
    S.save(path, 'WEBP', quality=90); print(path, S.size)

def waves(C, path):
    w = C['wild']['waveGroups']; g = w['groups']; rows = w['rows']; reg = C['reg']
    units = ['zombie', 'skeleton', 'ghoul', 'skArcher', 'troll', 'vampire', 'skRider', 'skSniper']
    cnt = [[0] * 20 for _ in units]
    for i, row in enumerate(rows):
        for gk, n in row.items():
            for u, m in g[gk]['units'].items():
                cnt[units.index(u)][i] += n * m
    L, T, cw, ch = 210, 96, 52, 46
    W = L + 20 * cw + 24; H = T + (len(units) + 2) * ch + 70
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.text((18, 16), '荒野 20 波出怪表（普通难度，每格数字为该波基础数量）', font=f(28), fill=GOLD)
    for c in range(20):
        x = L + c * cw
        d.text((x + cw // 2, T - 30), str(c + 1), font=f(18), fill=MUT, anchor='ma')
    mx = max(max(r) for r in cnt)
    for r, u in enumerate(units):
        y = T + r * ch
        sp = sprite(u, 1); sp = sp.resize((int(sp.width * 36 / sp.height), 36), Image.NEAREST)
        im.paste(sp, (14, y + (ch - 36) // 2), sp)
        d.text((62, y + ch // 2), C['enemies'][u]['name'], font=f(20), fill=TXT, anchor='lm')
        for c in range(20):
            x = L + c * cw; v = cnt[r][c]
            d.rectangle([x + 2, y + 2, x + cw - 2, y + ch - 2], fill=(30, 27, 35))
            if v:
                t = 0.25 + 0.75 * v / mx
                col = tuple(int(PANEL[i] + (GOLD[i] - PANEL[i]) * t * 0.85) for i in range(3))
                d.rectangle([x + 2, y + 2, x + cw - 2, y + ch - 2], fill=col)
                d.text((x + cw // 2, y + ch // 2), str(v), font=f(17), fill=(20, 18, 24) if t > 0.55 else TXT, anchor='mm')
    y = T + len(units) * ch
    d.text((62, y + ch // 2), '精英 / 首领', font=f(20), fill=TXT, anchor='lm')
    for c in range(20):
        x = L + c * cw; el = list(reg[c].get('elites') or [])
        if c == 19: el = [boss(C)]
        d.rectangle([x + 2, y + 2, x + cw - 2, y + ch - 2], fill=(30, 27, 35))
        if el:
            d.rectangle([x + 2, y + 2, x + cw - 2, y + ch - 2], fill=(92, 40, 36))
            sp = sprite(el[0], 1); s = 40 / max(sp.width, sp.height)
            sp = sp.resize((max(1, int(sp.width * s)), max(1, int(sp.height * s))), Image.NEAREST)
            im.paste(sp, (x + (cw - sp.width) // 2, y + (ch - sp.height) // 2), sp)
    y += ch
    d.text((62, y + ch // 2), '进攻方向', font=f(20), fill=TXT, anchor='lm')
    for c in range(20):
        x = L + c * cw
        d.text((x + cw // 2, y + ch // 2), '%d 路' % reg[c]['sides'], font=f(16), fill=MUT, anchor='mm')
    d.text((W - 20, H - 34), '第 5 波骷髅法师、第 10 波骷髅骑兵队长、第 15 波吸血鬼男爵、第 20 波首领亡灵大法师', font=f(17), fill=MUT, anchor='ra')
    im.save(path, 'WEBP', quality=90); print(path, im.size)

if __name__ == '__main__':
    C = cfg(); first = first_wave(C); os.makedirs(OUT, exist_ok=True)
    sheet(C, first, ['zombie', 'skeleton', 'ghoul', 'skArcher', 'troll', 'vampire', 'skRider', 'skSniper'], 4, 300, 336, 5,
          '荒野常见亡灵', False, os.path.join(OUT, 'wilds-undead.webp'))
    sheet(C, first, ['skMage', 'captain', 'baron', 'lich'], 4, 300, 430, 5, '荒野精英与首领', True, os.path.join(OUT, 'wilds-elites.webp'))
    waves(C, os.path.join(OUT, 'wilds-waves.webp'))
