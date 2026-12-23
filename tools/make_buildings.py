"""建筑攻略的配图：塔楼、魔法塔与功能建筑、城墙与陷阱、兵营四张一览卡。
用法：python3 tools/make_buildings.py ../siguo-kaituozhe
建筑图取游戏新版美术（画法同 tools/make_formation.py），数值从游戏数据表读（读法同 tools/export_towers.py）。"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont

GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '../siguo-kaituozhe')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import export_towers as ET
ET.GAME = GAME
import make_formation as MF
OUT = os.path.join(HERE, '..', 'media', 'guide')
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
BG, PANEL, LINE = (23, 20, 28), (34, 30, 40), (70, 60, 50)
GOLD, TXT, MUT, HOT = (226, 194, 122), (232, 226, 212), (165, 156, 138), (120, 196, 120)

def f(n): return ImageFont.truetype(FONT, n)

def cfg():
    head = ET.LOADER.split('const C=ctx.CFG')[0]
    tail = ("const C=ctx.CFG,P=C.mapPages,pt=m=>{for(let k=0;k<P.length;k++)if((P[k].maps||[]).includes(m))return k+1;return 0};"
            "const o={err:ctx.__E,b:C.buildings,camps:C.camps,design:{}};"
            "for(const d of C.designTree)o.design[d.id]={cost:d.cost,tier:d.costTier||d.tier||(d.map?pt(d.map):0)};"
            "process.stdout.write(JSON.stringify(o));")
    old = ET.LOADER; ET.LOADER = head + tail
    try: return ET.game_cfg()
    finally: ET.LOADER = old

CORE = {'cannon', 'catapult', 'watchtower', 'campG', 'campI', 'camp1', 'camp2', 'goldMine', 'wall', 'holyWall', 'fireTower', 'windTower'}
NOTE = {
    'arrowTower': '开局自带；弹匣 10 发，造价低，前期补火力',
    'ballista': '弩箭贯穿 3 个目标，物理穿透 6',
    'catapult': '抛射越过建筑，1.4 格范围；最小射程 3 格，越远越难打准',
    'cannon': '1.4 格范围伤害，物理穿透 10；物理路线主力',
    'musketTower': '每秒一发，每升 2 级多贯穿 1 个，物理穿透 4',
    'flameTower': '向 3.2 格扇形持续喷火并点燃；防御 6',
    'toxTower': '毒属性法术伤害，中毒每秒受这一发 20%',
    'aaGun': '命中后 1.5 格爆炸；打飞行单位 ×150% 并能迫降',
    'watchtower': '周围 9×9 格的塔射程、精度 +10%，命中 +5；视野 13 格',
    'iceTower': '命中减速 40%，20% 概率冰冻 1.2 秒',
    'windTower': '旋风持续 4 秒，每 0.5 秒一跳伤害并减速 50%',
    'fireTower': '1.3 格范围法术伤害，灼烧并留下火坑',
    'earthTower': '目标周围 1.8 格最多 6 个亡灵，定身 0.5 秒',
    'lightningTower': '1.1 格落雷，单发伤害高，麻痹 0.15 秒',
    'laserTower': '锁定一个目标持续照射，射线贯穿；适合打首领',
    'magCircle': '自己不攻击；5×5 格内魔法塔、魔法士兵法术攻击 +10',
    'goldMine': '每波结束 +20～60 铜币，最多 10 座',
    'repairTower': '每秒修理 4 格内受损最重的 3 座建筑',
    'warDrum': '范围内士兵、英雄攻击力提高，多座取最高',
    'wall': '守军和亡灵都不能通过；远程士兵可登墙',
    'holyWall': '生命为城墙的 80%，战斗中每秒回复 1% 生命',
    'thornWall': '反弹近战伤害 30% + 4',
    'iceWall': '攻击它的亡灵移速降低 40%、攻速降低 30%',
    'shockWall': '每 1.5 秒电击 1.2 格内亡灵并麻痹 0.6 秒',
    'bearTrap': '开局自带；夹住第一个经过的敌人，定身 2 秒',
    'spikes': '持续生效，每 0.5 秒伤害并减速 20%',
    'mine': '1.5 格范围爆炸，20 秒后恢复',
    'fireMine': '爆炸后留下 1.6 格火坑，每秒造成爆炸伤害的 25%',
    'camp1': '开局自带：战士、弓手；前期主力',
    'camp2': '盾卫、弩手、刺客；前期主力',
    'campG': '火枪手、盾弩手、火炮手、神射手；通关荒漠后研发',
    'campI': '忍者、长枪手、狂战士、大盾卫；通关丛林后研发',
    'campC': '轻骑兵、重骑兵、弓骑兵、火枪骑兵；通关冰原后研发',
    'campW': '火、冰、风、土四系法师',
    'church': '圣骑士、牧师、僧侣；通关圣堂墓园后研发',
    'campM': '维修工、铁傀儡、加农炮、投石车；通关机械工厂后研发',
}
TIER_N = {2: '二阶地区', 3: '三阶地区'}

def stats(C, k):
    if k in C['camps']:
        c = C['camps'][k]
        return [('造价', c['cost']), ('生命', c['hp']), ('驻军', '2～6'), ('训练', '%gs' % c['train'])]
    b = C['b'][k]; w = b.get('weapon') or {}; t = b.get('trap')
    if b['cat'] == 'wall':
        return [('造价/格', b['cost']), ('生命', b['hp']), ('防御', b['def']), ('Lv5 生命', '×%g' % b['lvHp'][-1])]
    if t:
        last = ('恢复', '%gs' % t['rearm']) if t.get('rearm') else ('减速', '%d%%' % round(t.get('slow', 0) * 100))
        if k == 'bearTrap': last = ('定身', '%gs' % t['root'])
        return [('造价', b['cost']), ('伤害', t['dmg']), last]
    if w:
        d = w['dmg']; dn = '%g' % d
        if k in ('windTower',): dn += '/跳'
        if k in ('flameTower', 'laserTower'): dn += '/次'
        return [('造价', b['cost']), ('生命', b['hp']), ('伤害', dn), ('射程', w['range'])]
    extra = {'goldMine': ('收入', '20～60'), 'watchtower': ('视野', b.get('vision')), 'warDrum': ('攻击', '+2～4'),
             'repairTower': ('范围', '4 格'), 'magCircle': ('法攻', '+10')}[k]
    return [('造价', b['cost']), ('生命', b['hp']), extra]

def wrap(d, text, font, width):   # 数字、字母连在一起不拆行
    import re
    toks = re.findall(r'[0-9A-Za-z.%×+～/]+ ?|.', text); lines, cur = [], ''
    for t in toks:
        if d.textlength(cur + t, font=font) > width and cur and t not in '，、；。）': lines.append(cur.rstrip()); cur = t.lstrip()
        else: cur += t
    if cur: lines.append(cur)
    return lines

def art(A, C, k):
    b = C['b'].get(k) or {}
    if b.get('cat') == 'wall':   # 城墙：横向三格拼在一起
        segs = [A.wall(k, 2, 3), A.wall(k, 10, 3), A.wall(k, 8, 3)]
        h = max(s.size[1] for s in segs); im = Image.new('RGBA', (96, h))
        for i, s in enumerate(segs): im.alpha_composite(s, (i * 32, h - s.size[1]))
        return im
    try: return A.bld(k, 2)[0]
    except KeyError: return A.bld(k, 1)[0]

def name_of(C, k): return (C['b'].get(k) or {}).get('name') or C['camps'][k]['name']

def card(A, C, k, W, H):
    im = Image.new('RGB', (W, H), PANEL); d = ImageDraw.Draw(im)
    core = k in CORE
    d.rectangle([0, 0, W - 1, H - 1], outline=GOLD if core else LINE, width=3 if core else 2)
    box = 162; sp = art(A, C, k); sp = sp.crop(sp.getbbox())
    s = max(1, min(4, (box - 16) // sp.size[1], (W - 30) // sp.size[0]))
    sp = sp.resize((sp.size[0] * s, sp.size[1] * s), Image.NEAREST)
    im.paste(sp, ((W - sp.size[0]) // 2, box - sp.size[1] - 4), sp)
    if core:
        d.rounded_rectangle([8, 8, 76, 34], 6, fill=(92, 72, 30)); d.text((42, 21), '主力', font=f(17), fill=GOLD, anchor='mm')
    y = box + 6
    d.text((W // 2, y), name_of(C, k), font=f(27), fill=GOLD, anchor='ma'); y += 34
    ds = C['design'].get(k, {}); cost = ds.get('cost', 0); tier = ds.get('tier', 0)
    tag = '开局自带' if not cost else '研发 %d 设计点' % cost
    if tier in TIER_N: tag += ' · ' + TIER_N[tier]
    d.text((W // 2, y), tag, font=f(17), fill=MUT, anchor='ma'); y += 30
    st = stats(C, k); cw = (W - 20) // len(st)
    for i, (a, b) in enumerate(st):
        x = 10 + cw * i + cw // 2
        d.text((x, y), a, font=f(15), fill=MUT, anchor='ma')
        d.text((x, y + 20), b if isinstance(b, str) else '%g' % b, font=f(20), fill=TXT, anchor='ma')
    y += 54
    for ln in wrap(d, NOTE[k], f(17), W - 26)[:3]:
        d.text((W // 2, y), ln, font=f(17), fill=TXT, anchor='ma'); y += 23
    return im

def sheet(A, C, keys, cols, W, H, title, path, foot='金框为主力打法里的核心建筑；数值为 Lv1 基础值，造价单位铜币；图像取自游戏素材'):
    rows = (len(keys) + cols - 1) // cols; gap = 14; top = 64
    S = Image.new('RGB', (cols * W + (cols + 1) * gap, top + rows * H + (rows - 1) * gap + 52), BG)
    d = ImageDraw.Draw(S); d.text((gap + 4, 18), title, font=f(30), fill=GOLD)
    for i, k in enumerate(keys):
        S.paste(card(A, C, k, W, H), (gap + (i % cols) * (W + gap), top + (i // cols) * (H + gap)))
    d.text((S.width - gap, S.height - 32), foot, font=f(16), fill=MUT, anchor='ra')
    S.save(path, 'WEBP', quality=90); print(path, S.size)

if __name__ == '__main__':
    C = cfg(); A = MF.Art(); os.makedirs(OUT, exist_ok=True)
    W, H = 252, 352
    sheet(A, C, ['cannon', 'catapult', 'watchtower', 'arrowTower', 'ballista', 'musketTower', 'flameTower', 'toxTower', 'aaGun'], 5, W, H,
          '物理塔楼', os.path.join(OUT, 'build-towers.webp'))
    sheet(A, C, ['fireTower', 'windTower', 'laserTower', 'lightningTower', 'iceTower', 'earthTower', 'magCircle', 'goldMine', 'repairTower', 'warDrum'], 5, W, H,
          '魔法塔与功能建筑', os.path.join(OUT, 'build-magic.webp'))
    sheet(A, C, ['wall', 'holyWall', 'thornWall', 'iceWall', 'shockWall', 'bearTrap', 'spikes', 'mine', 'fireMine'], 5, W, H,
          '城墙与陷阱', os.path.join(OUT, 'build-walls.webp'))
    sheet(A, C, ['campG', 'campI', 'camp1', 'camp2', 'campC', 'campW', 'church', 'campM'], 4, 300, H,
          '兵营', os.path.join(OUT, 'build-camps.webp'), foot='金框为主力打法里的核心兵营；驻军上限随兵营等级 2～6 名；图像取自游戏素材')

ROUTES = [   # 主力建筑的进化路线：(建筑, [(一阶, 说明), (二阶, 说明), (三阶, 说明) 或 None])
    ('camp2', [('屯驻', '驻军上限 +1'), None, None]),
    ('campG', [('抛射轰炸', '火炮手伤害 +30%，越过建筑'), ('喷射火药', '射程 +1 格，伤害 +30%'), ('火药增压', '伤害 +50%，爆炸更大')]),
    ('campI', [('方阵训练', '身边士兵越多减伤越高'), ('拦截禁令', '大盾卫圆阵挡远程'), ('重盾屏障', '替队友承伤，格挡得盾')]),
    ('cannon', [('燃烧弹', '落点留下火坑'), ('高燃汽油', '火坑 2.2 格，烧 5 秒'), ('火焰蔓延', '火坑向前蔓延 3 次')]),
    ('catapult', [('巨石', '范围 +45%（面积），眩晕'), ('滚动投石', '落地再滚 4 格，眩晕'), ('大力滚石', '滚到射程尽头，射程 -30%')]),
    ('watchtower', [('烽火台', '光环内塔伤害 +10%'), ('照明 / 弱点洞悉', '有隐身图选照明'), None]),
    ('goldMine', [('盾构机械', '每波 +10 铜币'), ('钢铁盾构', '每波再 +10 铜币'), None]),
    ('holyWall', [('紧急加厚', '生命 +20%'), ('神圣庇佑', '受伤后照样回血'), ('免疫屏障', '每 5 秒 3 秒 90% 免伤')]),
    ('fireTower', [('燃烧', '火坑更大更久'), ('火海', '3 格火坑，每秒 25%'), ('引燃', '引爆灼烧，点燃周围')]),
    ('windTower', [('漩涡', '把亡灵吸向中心'), ('龙卷', '吸得更猛，受伤 +10%'), ('抛落', '摔下造成伤害并晕眩')]),
]

def routes(A, C, path):
    L, T, rh, cw = 250, 110, 112, 330
    W = L + 3 * cw + 30; H = T + len(ROUTES) * rh + 60
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.text((18, 16), '主力建筑进阶路线', font=f(30), fill=GOLD)
    for i, h in enumerate(('一段进阶', '二段进阶', '三段进阶（局内 Lv5 强化 3 次后生效）')):
        d.text((L + i * cw + cw // 2, T - 34), h, font=f(20), fill=MUT, anchor='ma')
    for r, (k, ev) in enumerate(ROUTES):
        y = T + r * rh
        d.rectangle([12, y + 4, W - 12, y + rh - 4], fill=PANEL)
        sp = art(A, C, k); sp = sp.crop(sp.getbbox()); s = max(1, (rh - 20) // sp.size[1]) if sp.size[1] < rh - 20 else 1
        if sp.size[1] * s > rh - 16: sp = sp.resize((int(sp.size[0] * (rh - 16) / sp.size[1]), rh - 16), Image.NEAREST)
        else: sp = sp.resize((sp.size[0] * s, sp.size[1] * s), Image.NEAREST)
        sp_w = min(sp.size[0], 100)
        if sp.size[0] > 100: sp = sp.resize((100, int(sp.size[1] * 100 / sp.size[0])), Image.NEAREST)
        im.paste(sp, (24 + (100 - sp.size[0]) // 2, y + (rh - sp.size[1]) // 2), sp)
        d.text((134, y + rh // 2), name_of(C, k), font=f(24), fill=GOLD, anchor='lm')
        for i, e in enumerate(ev):
            x = L + i * cw + 8
            if e is None:
                d.text((x + cw // 2 - 8, y + rh // 2), '无%s段进阶' % '一二三'[i], font=f(18), fill=(110, 104, 94), anchor='mm'); continue
            d.rounded_rectangle([x, y + 14, x + cw - 24, y + rh - 14], 8, fill=(48, 42, 52), outline=(96, 82, 60))
            d.text((x + 14, y + 26), e[0], font=f(22), fill=TXT)
            d.text((x + 14, y + 58), e[1], font=f(17), fill=MUT)
            if i < 2 and ev[i + 1] is not None:
                cx, cy = x + cw - 13, y + rh // 2; d.polygon([(cx - 5, cy - 9), (cx + 6, cy), (cx - 5, cy + 9)], fill=GOLD)
    d.text((W - 20, H - 40), '瞭望塔二段、火球塔三段、旋风塔三段为建议路线，其余按作者打法，可按地图调整', font=f(16), fill=MUT, anchor='ra')
    im.save(path, 'WEBP', quality=90); print(path, im.size)

if __name__ == '__main__':
    routes(A, C, os.path.join(OUT, 'build-routes.webp'))
