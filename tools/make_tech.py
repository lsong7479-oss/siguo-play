"""科技攻略的配图：优先级路线一张，通用、英雄、建筑、训练四类科技各一张卡片图。
用法：python3 tools/make_tech.py ../siguo-kaituozhe
科技数据由 tools/tech_dump.js 从游戏数据表导出（一阶、三阶两档上限和价位）；评价在 tools/tech_notes.py。
卡片配色取游戏科技页（底板、铁框、黄铜色标题）；图标、立绘、建筑图取游戏素材。"""
import sys, os, json, re, subprocess
from PIL import Image, ImageDraw, ImageFont

GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '../siguo-kaituozhe')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tech_notes as TN
OUT = os.path.join(HERE, '..', 'media', 'guide')
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
BG, PLATE, IRON = (18, 16, 24), (28, 24, 36), (63, 56, 73)
BRASS, BRASS_HI, BONE, ASH, LINE = (211, 155, 58), (243, 212, 124), (236, 228, 208), (163, 155, 176), (90, 82, 102)
GREEN, PINK = (120, 196, 120), (255, 122, 184)
PCOL = {'S': BRASS, 'A': GREEN, 'B': (120, 112, 134), 'C': (80, 74, 92)}

def f(n): return ImageFont.truetype(FONT, n)

def dump(tl):
    r = subprocess.run(['node', os.path.join(HERE, 'tech_dump.js'), GAME, str(tl)], capture_output=True, text=True, check=True)
    return {x['id']: x for x in json.loads(r.stdout)}

def short(x):
    s = TN.N.get(x['id'], ('', '', ''))[1]
    if s: return s.replace('−', '-')
    d = re.sub(r'\([^)]*\)', '', x['dm']).replace('−', '-'); return d.split('；')[0].strip()

def wrap(d, text, font, width):
    toks = re.findall(r'[0-9A-Za-z.%×+～/→−]+ ?|.', text); lines, cur = [], ''
    for t in toks:
        if d.textlength(cur + t, font=font) > width and cur and t not in '，、；。）': lines.append(cur.rstrip()); cur = t.lstrip()
        else: cur += t
    if cur: lines.append(cur)
    return lines

def lvl_text(x):
    if x['ht'] > 1: return '通关%s阶开放 · %d 级' % ('一二三'[x['ht'] - 1], x['max'])
    if x['max1'] == x['max']: return '%d 级' % x['max']
    return '一阶 %d 级 · 三阶 %d 级' % (x['max1'], x['max'])

CW, CH = 300, 128
def card(x):
    pr = TN.N.get(x['id'], ('C',))[0]
    im = Image.new('RGB', (CW, CH), PLATE); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, CW - 1, CH - 1], outline=PCOL[pr] if pr in 'SA' else IRON, width=3 if pr in 'SA' else 2)
    for cx, cy in ((5, 5), (CW - 6, 5), (5, CH - 6), (CW - 6, CH - 6)): d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=(10, 9, 13))
    nx = 14
    if x['id'] in TN.STEP:
        n = TN.STEP[x['id']]
        d.ellipse([10, 10, 38, 38], fill=BRASS); d.text((24, 24), str(n), font=f(19), fill=(28, 20, 10), anchor='mm'); nx = 46
    d.text((nx, 12), x['name'], font=f(22), fill=BRASS_HI if pr == 'S' else BONE)
    g = TN.GRADE.get(x['g'], '')
    if g:
        tw = d.textlength('价位 ' + g, font=f(14)) + 14
        d.rounded_rectangle([CW - 12 - tw, 13, CW - 12, 35], 5, fill=(44, 38, 54)); d.text((CW - 19, 24), '价位 ' + g, font=f(14), fill=ASH, anchor='rm')
    d.text((14, 42), lvl_text(x), font=f(15), fill=ASH)
    y = 64
    for ln in wrap(d, short(x), f(16), CW - 28)[:2]:
        d.text((14, y), ln, font=f(16), fill=BONE); y += 21
    d.text((CW - 14, CH - 10), TN.PRIO[pr], font=f(15), fill=PCOL[pr] if pr in 'SA' else ASH, anchor='rd')
    return im

RENAME = {('训练', '其他'): '编制', ('建筑', '其他'): '王牌', ('英雄', '其他'): '体魄', ('训练', '通用'): '通用训练', ('建筑', '通用'): '通用'}

def tree(T3, cat, title, path, cols=4, sub=''):
    groups = []
    for x in T3.values():
        if x['cat'] != cat: continue
        g = RENAME.get((cat, x['grp']), x['grp'])
        for gg in groups:
            if gg[0] == g: gg[1].append(x); break
        else: groups.append([g, [x]])
    HH, gap = 44, 12
    colh = [0] * cols; place = []
    for g, xs in groups:   # 每组放进当前最矮的一列
        c = colh.index(min(colh)); place.append((c, colh[c], g, xs)); colh[c] += HH + len(xs) * (CH + gap) + 14
    top = 70 + (34 if sub else 0)
    W = cols * CW + (cols + 1) * 18; H = top + max(colh) + 56
    S = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(S)
    d.text((18, 16), title, font=f(30), fill=BRASS_HI)
    if sub: d.text((18, 58), sub, font=f(17), fill=ASH)
    for c, y0, g, xs in place:
        x0 = 18 + c * (CW + 18); y = top + y0
        d.text((x0 + 2, y + 6), g, font=f(21), fill=(201, 162, 74)); d.line([x0, y + HH - 8, x0 + CW, y + HH - 8], fill=LINE, width=2)
        y += HH
        for x in xs: S.paste(card(x), (x0, y)); y += CH + gap
    foot = '金框：作者路线必点（数字为路线图里的第几步）；绿框：整理者建议优先。等级为通关一阶、三阶地区后的上限；效果为三阶满级'
    d.text((W - 18, H - 34), foot, font=f(15), fill=ASH, anchor='ra')
    S.save(path, 'WEBP', quality=90); print(path, S.size); return S

def icon(p, k=4):
    im = Image.open(os.path.join(GAME, p)).convert('RGBA'); im = im.crop(im.getbbox())
    return im.resize((im.size[0] * k, im.size[1] * k), Image.NEAREST)

def route(T1, path):
    import make_formation as MF, export_towers as ET
    ET.GAME = GAME; A = MF.Art()
    def tot(ids): a = [0, 0]; [a.__setitem__(i, a[i] + T1[k]['tot'][i]) for k in ids for i in (0, 1)]; return a
    portrait = Image.open(os.path.join(GAME, 'art/portraits/merlin.webp')).convert('RGBA')
    pw = portrait.size[0]; portrait = portrait.crop((int(pw * .18), 0, int(pw * .82), int(pw * .64))).resize((120, 120), Image.LANCZOS)
    def bimg(k):
        im = A.bld(k, 2)[0]; im = im.crop(im.getbbox()); s = max(1, min(3, 128 // im.size[1], 150 // im.size[0]))
        return im.resize((im.size[0] * s, im.size[1] * s), Image.NEAREST)
    steps = [
        ('经济', icon('art/gemini/零碎图标/成品/rla_coin.png'), ['赏金猎人 点满 9 级', '赚钱能手 点满 5 级', '再点矿石开采、矿石采掘'], ['killBountyT', 'waveBountyT', 'mineT', 'mineIncT'], '经济拉完就点矿山科技'),
        ('英雄', portrait, ['英雄征召 点满 5 级', '英雄支援 1 级'], ['heroRespT', 'heroSupT'], '2 号位英雄开局上阵'),
        ('本命王牌', bimg('cannon'), ['本命王牌 1 级', '有多余科技点就点'], ['aceBmT'], '开局选一种王牌塔楼'),
        ('兵营扩编', bimg('campG'), ['兵营扩编 一阶满级 5 级', '兵营上限 10 → 20 座'], ['campT'], '远程兵、盾兵 16/4 或 12/8'),
        ('伤害科技', icon('art/gemini/零碎图标/成品/ei_st_dmg.png'), ['建筑：重装弹药、火药改良、', '投石改良、投石强化', '训练：武器改装'], ['bdmgT', 'gunT', 'stoneT', 'stonePowT', 'rgDmgT'], '以物理路线为例'),
    ]
    cw, chh, gap = 290, 400, 34
    W = len(steps) * cw + (len(steps) - 1) * gap + 60; H = 120 + chh + 90
    S = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(S)
    d.text((30, 20), '科技优先级：作者 Song 的点法', font=f(32), fill=BRASS_HI)
    d.text((30, 66), '从左到右依次点。每步下面是按一阶上限点到要求等级的合计花费', font=f(18), fill=ASH)
    for i, (nm, ic, lines, ids, tip) in enumerate(steps):
        x = 30 + i * (cw + gap); y = 120
        d.rectangle([x, y, x + cw, y + chh], fill=PLATE, outline=BRASS, width=3)
        d.ellipse([x + 12, y + 12, x + 48, y + 48], fill=BRASS); d.text((x + 30, y + 30), str(i + 1), font=f(22), fill=(28, 20, 10), anchor='mm')
        d.text((x + cw // 2, y + 22), nm, font=f(26), fill=BRASS_HI, anchor='ma')
        S.paste(ic, (x + (cw - ic.size[0]) // 2, y + 66 + (130 - ic.size[1])), ic)
        if nm == '本命王牌':
            d.rounded_rectangle([x + cw - 82, y + 70, x + cw - 14, y + 98], 6, fill=PINK); d.text((x + cw - 48, y + 84), '本命', font=f(17), fill=(40, 10, 24), anchor='mm')
        yy = y + 214
        for ln in lines: d.text((x + cw // 2, yy), ln, font=f(18), fill=BONE, anchor='ma'); yy += 26
        c = tot(ids)
        d.text((x + cw // 2, y + chh - 80), '科研点 %d · 银币 %d' % (c[0], c[1]), font=f(17), fill=BRASS, anchor='ma')
        d.text((x + cw // 2, y + chh - 46), tip, font=f(16), fill=ASH, anchor='ma')
        if i < len(steps) - 1:
            ax = x + cw + gap // 2; ay = y + chh // 2; d.polygon([(ax - 9, ay - 15), (ax + 10, ay), (ax - 9, ay + 15)], fill=BRASS)
    d.text((W // 2, H - 52), '主要科技点满之后，再去刷噩梦、炼狱和深渊', font=f(22), fill=BONE, anchor='ma')
    S.save(path, 'WEBP', quality=90); print(path, S.size); return S

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    T1, T3 = dump(1), dump(3)
    route(T1, os.path.join(OUT, 'tech-route.webp'))
    tree(T3, '通用', '通用科技', os.path.join(OUT, 'tech-general.webp'))
    tree(T3, '英雄', '英雄科技', os.path.join(OUT, 'tech-hero.webp'), cols=3)
    tree(T3, '建筑', '建筑科技', os.path.join(OUT, 'tech-building.webp'), sub='物理路线点火药、投石两组，法术路线点魔法一组；弓弩一组主力打法不用')
    tree(T3, '训练', '训练科技', os.path.join(OUT, 'tech-training.webp'), sub='弓手、弩手、火炮手吃「物理远程」，盾卫、大盾卫吃「通用训练」里的生命、防御、格挡')
