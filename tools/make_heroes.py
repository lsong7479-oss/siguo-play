"""英雄攻略的配图：作者阵容、培养路线、主力四人技能、其他前期英雄，共四张。
用法：python3 tools/make_heroes.py ../siguo-kaituozhe
立绘取 art/portraits/<id>.webp，技能图标取 art/gemini/技能图标/成品/<技能>.png（30×30 像素图，最近邻放大）。
配色同科技攻略（tools/make_tech.py）。"""
import sys, os, re
from PIL import Image, ImageDraw, ImageFont

GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '../siguo-kaituozhe')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'media', 'guide')
COPY = sys.argv[2] if len(sys.argv) > 2 else ''
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
BG, PLATE, IRON = (18, 16, 24), (28, 24, 36), (63, 56, 73)
BRASS, BRASS_HI, BONE, ASH = (211, 155, 58), (243, 212, 124), (236, 228, 208), (163, 155, 176)
GREEN, WHITE_Q = (120, 196, 120), (214, 210, 222)
BLUE_Q = (110, 160, 232)
QCOL = {'白': WHITE_Q, '绿': GREEN, '蓝': BLUE_Q}

def f(n): return ImageFont.truetype(FONT, n)

def portrait(hid, h):
    im = Image.open(os.path.join(GAME, 'art/portraits/%s.webp' % hid)).convert('RGBA')
    w = round(im.width * h / im.height); return im.resize((w, h), Image.LANCZOS)

def icon(key, k=2):
    im = Image.open(os.path.join(GAME, 'art/gemini/技能图标/成品/%s.png' % key)).convert('RGBA')
    return im.resize((im.width * k, im.height * k), Image.NEAREST)

def wrap(d, text, font, width):
    toks = re.findall(r'[0-9A-Za-z.%×+～/→()\-]+ ?|.', text); lines, cur = [], ''
    for t in toks:
        if d.textlength(cur + t, font=font) > width and cur and t not in '，、；。）': lines.append(cur.rstrip()); cur = t.lstrip()
        else: cur += t
    if cur: lines.append(cur)
    return lines

def frame(d, box, col=IRON, w=2):
    d.rectangle(box, fill=PLATE, outline=col, width=w)

def title(d, W, text, sub=''):
    d.text((W // 2, 30), text, font=f(30), fill=BRASS_HI, anchor='mm')
    if sub: d.text((W // 2, 66), sub, font=f(17), fill=ASH, anchor='mm')

def save(S, name):
    p = os.path.join(OUT, name + '.webp'); S.save(p, 'WEBP', quality=90); print(p, S.size)
    if COPY: S.save(os.path.join(COPY, name + '.png'))
    return S

# ---------- 1 作者阵容 ----------
LINEUP = [
    ('1 号位', 'merlin', '梅林', '法师', '白', '开局上阵', '暴雪减速、龙卷风吹散、火环推开'),
    ('2 号位', 'merchant', '马可·波罗', '商人', '绿', '英雄支援后开局上阵', '降建造费、多铜币、多结算资源'),
    ('3 号位', 'engineer', '达·芬奇', '工程师', '白', '主堡 Lv3 上阵', '超频提高塔楼射速，范围维修修复城墙'),
    ('4 号位', 'poisoner', '帕拉塞尔苏斯', '绝命毒师', '绿', '主堡 Lv5 上阵', '5 星后 10 格内友军攻击叠毒'),
]

def lineup():
    CW, CH, gap = 300, 560, 22
    W = 4 * CW + 5 * gap; H = 110 + CH + 40
    S = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(S)
    title(d, W, '作者 Song 的前期阵容', '点了科技「英雄支援」后最多 4 位英雄上阵；三阶火炮流可用高星拿破仑换梅林')
    for i, (slot, hid, name, cls, q, when, use) in enumerate(LINEUP):
        x = gap + i * (CW + gap); y = 100
        frame(d, [x, y, x + CW, y + CH], BRASS if i == 0 else IRON, 3 if i == 0 else 2)
        d.text((x + CW // 2, y + 26), slot, font=f(22), fill=BRASS_HI, anchor='mm')
        if hid:
            p = portrait(hid, 320); S.paste(p, (x + (CW - p.width) // 2, y + 50), p)
            d.text((x + CW // 2, y + 392), name, font=f(28), fill=BONE, anchor='mm')
            d.text((x + CW // 2, y + 426), '%s · %s' % (cls, q), font=f(17), fill=QCOL[q], anchor='mm')
        else:
            for hh, off in (('arthur', -62), ('merchant', 62)):
                p = portrait(hh, 230); p.putalpha(p.getchannel('A').point(lambda a: a * 0.55))
                S.paste(p, (x + CW // 2 + off - p.width // 2, y + 120), p)
            d.text((x + CW // 2, y + 392), name, font=f(26), fill=ASH, anchor='mm')
        d.text((x + CW // 2, y + 462), when, font=f(17), fill=BRASS, anchor='mm')
        yy = y + 492
        for ln in [l for part in use.split('\n') for l in wrap(d, part, f(17), CW - 36)]: d.text((x + CW // 2, yy), ln, font=f(17), fill=BONE, anchor='mm'); yy += 24
    # 角标：1 号位三阶可换拿破仑；4 号位招募前先放罗宾汉
    def badge(slot, hid, label, col, bg):
        xs = gap + slot * (CW + gap)
        p = portrait(hid, 120); px = xs + CW - p.width - 10; py = 100 + 40
        d.rounded_rectangle([px - 6, py - 4, px + p.width + 6, py + p.height + 30], 8, fill=bg, outline=col, width=2)
        S.paste(p, (px, py), p); d.text((px + p.width // 2, py + p.height + 13), label, font=f(14), fill=col, anchor='mm')
    badge(0, 'napoleon', '三阶换拿破仑', BLUE_Q, (18, 26, 40))
    badge(3, 'robin', '招募前罗宾汉', WHITE_Q, (30, 30, 34))
    return save(S, 'heroes-lineup')

# ---------- 2 培养路线 ----------
ROUTE = [
    (['merlin'], '梅林 1→3 星', '30 个英雄之魄', '解锁龙卷风，稳住前期'),
    (['engineer'], '达·芬奇 1→3 星', '30 个', '解锁超频'),
    (['merlin', 'poisoner'], '梅林 3→5 星\n帕拉塞尔苏斯 招募→5 星', '95 个 ＋ 10＋180 个', '帕拉塞尔苏斯 5 星：10 格内友军叠毒'),
    (['engineer'], '达·芬奇 3→5 星', '95 个', '集束地雷 5 枚子雷、超频 +50%'),
]

def route():
    BW, BH, gap, arrow = 300, 380, 20, 40
    W = 4 * BW + 3 * arrow + 2 * gap + 20; H = 110 + BH + 40
    S = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(S)
    title(d, W, '作者的英雄培养顺序', '英雄之魄集中给一位，3 星解锁第三技能，5 星质变')
    x = gap + 10
    for i, (ids, name, cost, why) in enumerate(ROUTE):
        y = 100; frame(d, [x, y, x + BW, y + BH], BRASS, 2)
        d.ellipse([x + 12, y + 12, x + 46, y + 46], fill=BRASS); d.text((x + 29, y + 29), str(i + 1), font=f(22), fill=(28, 20, 10), anchor='mm')
        if len(ids) == 1:
            p = portrait(ids[0], 230); S.paste(p, (x + (BW - p.width) // 2, y + 30), p)
        else:
            for j, hid in enumerate(ids):
                p = portrait(hid, 200); S.paste(p, (x + 10 + j * (BW - 20 - p.width), y + 52), p)
        yy = y + 278
        for ln in name.split('\n'):
            d.text((x + BW // 2, yy), ln, font=f(22 if len(ids) == 1 else 19), fill=BONE, anchor='mm'); yy += 28
        yy = max(yy, y + 330)
        d.text((x + BW // 2, yy), cost, font=f(17), fill=BRASS_HI, anchor='mm'); yy += 32
        for ln in wrap(d, why, f(16), BW - 30): d.text((x + BW // 2, yy), ln, font=f(16), fill=ASH, anchor='mm'); yy += 22
        if i < 3:
            ax = x + BW + 6; ay = y + BH // 2
            d.polygon([(ax, ay - 14), (ax + arrow - 12, ay), (ax, ay + 14)], fill=BRASS)
        x += BW + arrow
    return save(S, 'heroes-route')

# ---------- 3 主力四人 ----------
MAIN = [
    ('merlin', '梅林', '法师 · 白', [('blizzard', '暴雪'), ('firering', '抗拒火环'), ('tornado', '龙卷风 · 3 星')],
     '三重风暴：一次 3 道龙卷风，终点留旋涡牵引；火环边缘留火墙'),
    ('engineer', '达·芬奇', '工程师 · 白', [('hemine', '高爆地雷'), ('repair', '范围维修'), ('overclock', '超频 · 3 星')],
     '集束地雷：最多 6 颗，炸出 5 枚子雷；超频至多 12 座塔；维修溢出转护盾'),
    ('robin', '罗宾汉', '弓箭手 · 白', [('arrowRain', '箭雨'), ('backstep', '后撤步'), ('volley', '连珠箭 · 3 星')],
     '箭如雨下：连珠箭冷却 2 秒，连射 2 轮各 7 支，贯穿 2 个目标'),
    ('poisoner', '帕拉塞尔苏斯', '绝命毒师 · 绿', [('psnAura', '绝命毒素 · 被动'), ('acidPool', '酸液池'), ('massHeal', '群体治疗'), ('toxicBurst', '绝命毒爆 · 3 星')],
     '10 格内的士兵、英雄和塔的攻击都叠毒；毒爆击杀传毒'),
]

def card_hero(hid, name, cls, skills, q5, W, H, compact=False):
    im = Image.new('RGB', (W, H), PLATE); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=IRON, width=2)
    ph = H - 40; p = portrait(hid, ph); im.paste(p, (12, 20), p)
    x0 = 12 + p.width + 14
    d.text((x0, 18), name, font=f(28), fill=BONE)
    qc = GREEN if '绿' in cls else WHITE_Q
    d.text((x0, 56), cls, font=f(17), fill=qc)
    y = 90
    for key, label in skills:
        ic = icon(key, 2); im.paste(ic, (x0, y), ic)
        d.text((x0 + 72, y + 30), label, font=f(18), fill=BONE, anchor='lm'); y += 66
    y += 4
    d.text((x0, y), '5 星质变', font=f(17), fill=BRASS_HI); y += 26
    for ln in wrap(d, q5, f(16), W - x0 - 18)[:3]: d.text((x0, y), ln, font=f(16), fill=ASH); y += 22
    return im

def main4():
    CW, CH, gap = 620, 470, 20
    W = 2 * CW + 3 * gap; H = 90 + 2 * CH + 3 * gap
    S = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(S)
    title(d, W, '主力四人')
    for i, m in enumerate(MAIN):
        c = card_hero(*m, CW, CH); S.paste(c, (gap + (i % 2) * (CW + gap), 70 + gap + (i // 2) * (CH + gap)))
    return save(S, 'heroes-main')

# ---------- 4 其他前期英雄 ----------
OTHERS = [
    ('arthur', '亚瑟', '骑士 · 白', '开局拥有', ['aegis', 'charge', 'whirl'], '前排。和梅林、罗宾汉同场触发「开拓者联盟」'),
    ('assassin', '夜鸦', '刺客 · 绿', '剧情荒野', ['stealth', 'darts', 'blink'], '隐身暴击、背刺加倍，瞬杀精英首领'),
    ('merchant', '马可·波罗', '商人 · 绿', '英雄商店、英雄奖池', ['bargain', 'scrap', 'treasure'], '三个被动：省建造费、多铜币、多结算资源'),
    ('hunter', '范海辛', '猎魔人 · 绿', '冰原困难及以上', ['hunterSnipe', 'dreadField', 'grapple'], '10 格狙击，击杀刷新冷却'),
    ('gunslinger', '霍青', '火枪镖客 · 绿', '荒漠困难及以上', ['gsBurst', 'gsNet', 'gsBarrage'], '跟随自身的弹幕，范围群伤'),
    ('jaguar', '奥塞洛特', '猎豹勇士 · 绿', '丛林困难及以上', ['jav', 'pounce', 'jagSoul'], '标枪拾取刷新猛进，熟练后强'),
]

def others():
    CW, CH, gap = 400, 290, 18
    W = 3 * CW + 4 * gap; H = 120 + 2 * CH + 2 * gap + 40
    S = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(S)
    title(d, W, '其他前期英雄', '上排一阶，下排二阶（作者看法：二阶英雄偏娱乐）')
    for i, (hid, name, cls, src, sk, note) in enumerate(OTHERS):
        x = gap + (i % 3) * (CW + gap); y = 100 + (i // 3) * (CH + gap + 20)
        im = Image.new('RGB', (CW, CH), PLATE); dd = ImageDraw.Draw(im)
        dd.rectangle([0, 0, CW - 1, CH - 1], outline=IRON, width=2)
        p = portrait(hid, 230); im.paste(p, (8, 14), p)
        x0 = 8 + p.width + 12
        dd.text((x0, 16), name, font=f(25), fill=BONE)
        dd.text((x0, 50), cls, font=f(16), fill=GREEN if '绿' in cls else WHITE_Q)
        dd.text((x0, 76), '来源', font=f(14), fill=ASH)
        yy = 96
        for ln in wrap(dd, src, f(15), CW - x0 - 12): dd.text((x0, yy), ln, font=f(15), fill=BRASS); yy += 20
        for j, k in enumerate(sk):
            ic = icon(k, 2); im.paste(ic, (x0 + j * 66, 152), ic)
        yy = 250
        for ln in wrap(dd, note, f(16), CW - 24)[:3]: dd.text((12, yy), ln, font=f(16), fill=BONE); yy += 23
        S.paste(im, (x, y + 8))
    return save(S, 'heroes-others')

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    lineup(); route(); main4(); others()
