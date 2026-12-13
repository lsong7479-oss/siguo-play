#!/usr/bin/env python3
# 攻略配图：用游戏仓库的新版美术（建筑、塔顶武器、城墙拼接横条）按格子摆出俯视布阵图，不开浏览器
#   写 media/guide/<名字>.webp。建筑的画法照 tools/export_towers.py（同游戏 art_ver_b：底边中点对齐占地格的底边中点），
#   城墙照 ui/draw.js：横条第 mask 格（N=1、E=2、S=4、W=8），图底边对齐这一格的底边。地面是代码画的草地 / 泥地（游戏地面也是代码画的）。
#   士兵的武器是游戏代码画在小人手上的，这里不画小人。
# 用法：python3 tools/make_formation.py [游戏仓库路径]
import os, random, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_towers as ET

T = 32            # 一格 = 32 图像素（16 世界像素 × 2）
OUT = os.path.join(ET.SITE, 'media', 'guide')
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
WALLS = {'wall', 'gate', 'holyWall', 'holyGate'}
GATE_OF = {'gate': 'wall', 'holyGate': 'holyWall'}


class Art:
    def __init__(s):
        C = ET.game_cfg(); s.V = C['artVer'] or {}; s.M = ET.meta()
        s.B = ET.art_dir(['art/新版/建筑', 'art/gemini/建筑/成品']); s.WP = ET.art_dir(['art/新版/武器', 'art/gemini/武器/成品'])
        s.WL = ET.art_dir(['art/新版/城墙', 'art/gemini/城墙/成品/拼接']); s.cache = {}

    def bld(s, t, lv=1):   # → (图, 锚点 x, 锚点 y)：锚点 = 建筑底边中点，单位图像素（1 倍）
        k = (t, lv)
        if k in s.cache: return s.cache[k]
        src = 'keep' if t == 'keep' else t
        f, tile = ET.bframe(ET.rgba(Image.open(s.B['%s_%d' % (src, lv)])), src, s.V, s.M)
        w = ET.weapon(t, s.V, s.M, s.WP)
        BW, BH = f.size; x0, y0, x1, y1 = -BW / 2, -BH, BW / 2, 0
        if w:
            wi, sc, p = w; ww, wh = wi.size[0] * sc / 2, wi.size[1] * sc / 2; wx, wy = p[0], p[1]   # 武器图：描边后按 sc 缩小，再换成 1 倍图像素
            x0, y0, x1, y1 = min(x0, wx), min(y0, wy), max(x1, wx + ww), max(y1, wy + wh)
        c = Image.new('RGBA', (int(x1 - x0) + 2, int(y1 - y0) + 2), (0, 0, 0, 0))
        c.alpha_composite(f, (ET.jround(-BW / 2 - x0), ET.jround(-BH - y0)))
        if w:
            c.alpha_composite(wi.resize((max(1, ET.jround(ww)), max(1, ET.jround(wh))), Image.NEAREST), (ET.jround(wx - x0), ET.jround(wy - y0)))
        r = (c, -x0, -y0); s.cache[k] = r; return r

    def wall(s, t, mask, lv):
        im = Image.open(s.WL['%s_%d' % (t, lv)]).convert('RGBA')
        return im.crop((mask * 32, 0, mask * 32 + 32, im.size[1]))


def ground(W, H, dirt):   # 草地 + 城里的泥地，2×2 像素一块的噪点
    rnd = random.Random(7); im = Image.new('RGBA', (W, H)); px = im.load()
    for y in range(0, H, 4):
        for x in range(0, W, 4):
            d = dirt(x, y)
            base = (122, 92, 60) if d else (86, 138, 58)
            n = rnd.randint(-5, 5); sp = rnd.random()
            if not d and sp < 0.05: n += 22
            if not d and sp > 0.95: n -= 18
            c = tuple(max(0, min(255, v + n)) for v in base) + (255,)
            for dy in range(4):
                for dx in range(4):
                    if x + dx < W and y + dy < H: px[x + dx, y + dy] = c
    return im


def render(A, grid, keep, dirt, wall_lv=2, pad=1, title=None, legend=()):
    H0 = len(grid); W0 = len(grid[0]); P = pad
    W, H = (W0 + 2 * P) * T, (H0 + 2 * P) * T + 24   # 上面多留一点给高建筑
    OY = 24
    im = ground(W, H, lambda x, y: dirt(x // T - P, (y - OY) // T - P) if y >= OY else False)
    def at(tx, ty): return grid[ty][tx] if 0 <= ty < H0 and 0 <= tx < W0 else None
    def isw(c): return c in WALLS
    items = []   # (底边 y, x, 图, 左上角)
    for ty in range(H0):
        for tx in range(W0):
            c = grid[ty][tx]
            if c is None: continue
            gx, gy = (tx + P) * T, (ty + P) * T + OY
            if isw(c):
                m = (1 if isw(at(tx, ty - 1)) else 0) | (2 if isw(at(tx + 1, ty)) else 0) | (4 if isw(at(tx, ty + 1)) else 0) | (8 if isw(at(tx - 1, ty)) else 0)
                sp = A.wall(c, m, wall_lv); items.append((gy + T, gx, sp, (gx, gy + T - sp.size[1])))
            else:
                b, ax, ay = A.bld(c); bx, by = gx + T / 2, gy + T
                items.append((by, gx, b, (ET.jround(bx - ax), ET.jround(by - ay + 1))))
    kx, ky = keep; b, ax, ay = A.bld('keep', 0); bx, by = (kx + P + 1) * T, (ky + P + 2) * T + OY
    items.append((by, bx, b, (ET.jround(bx - ax), ET.jround(by - ay + 1))))
    for _, _, sp, xy in sorted(items, key=lambda q: (q[0], q[1])): im.alpha_composite(sp, xy)
    im = im.resize((W * 2, H * 2), Image.NEAREST)
    if legend:   # 图例条
        f = ImageFont.truetype(FONT, 26); rows = []; cur = []; x = 24
        for k, name in legend:
            w = 64 + 10 + int(f.getlength(name)) + 34
            if x + w > im.size[0] - 16 and cur: rows.append(cur); cur = []; x = 24
            cur.append((k, name, x)); x += w
        if cur: rows.append(cur)
        LH = 92; L = Image.new('RGBA', (im.size[0], 20 + LH * len(rows)), (24, 20, 28, 255)); d = ImageDraw.Draw(L)
        for ri, row in enumerate(rows):
            for k, name, x in row:
                if k in WALLS: ic = A.wall(k, 10 if k.endswith('Gate') else 2, wall_lv)
                else: ic = A.bld(k, 0 if k == 'keep' else 1)[0]
                s = min(64 / ic.size[0], 76 / ic.size[1]); ic = ic.resize((max(1, int(ic.size[0] * s)), max(1, int(ic.size[1] * s))), Image.NEAREST)
                y0 = 10 + ri * LH; L.alpha_composite(ic, (x + (64 - ic.size[0]) // 2, y0 + (80 - ic.size[1])))
                d.text((x + 74, y0 + 26), name, font=f, fill=(236, 226, 200))
        out = Image.new('RGBA', (im.size[0], im.size[1] + L.size[1])); out.paste(im, (0, 0)); out.paste(L, (0, im.size[1])); im = out
    return im


def ring(G, x0, y0, x1, y1, w, gate, gates):
    for x in range(x0, x1 + 1): G[y0][x] = G[y1][x] = w
    for y in range(y0, y1 + 1): G[y][x0] = G[y][x1] = w
    for x, y in gates: G[y][x] = gate


def early(wall='wall', gate='gate'):   # 图一 前期阵：一圈城墙，主堡居中，神机营 8 座、步兵营 2 座贴着主堡
    N = 10; G = [[None] * N for _ in range(N)]
    ring(G, 0, 0, N - 1, N - 1, wall, gate, [(4, 0), (5, 0), (4, 9), (5, 9), (0, 4), (0, 5), (9, 4), (9, 5)])
    for x, y in [(3, 2), (3, 3), (3, 4), (3, 5), (6, 2), (6, 3), (6, 4), (6, 5)]: G[y][x] = 'campG'
    for x, y in [(3, 6), (6, 6)]: G[y][x] = 'campI'
    return G, (4, 4), (lambda tx, ty: 1 <= tx <= 8 and 1 <= ty <= 8)


def final(wall='holyWall', gate='holyGate'):   # 图二 成型阵：两圈城墙，外圈火炮塔，内圈投石塔，内城四角瞭望塔，主堡四周矿山
    N = 22; G = [[None] * N for _ in range(N)]
    og = [(10, 0), (11, 0), (10, 21), (11, 21), (0, 10), (0, 11), (21, 10), (21, 11)]
    ring(G, 0, 0, 21, 21, wall, gate, og)
    ig = [(10, 5), (11, 5), (10, 16), (11, 16), (5, 10), (5, 11), (16, 10), (16, 11)]
    ring(G, 5, 5, 16, 16, wall, gate, ig)
    for y in range(1, 21):   # 外圈：火炮塔，留出城门到城门的通道
        for x in range(1, 21):
            if 5 <= x <= 16 and 5 <= y <= 16: continue
            if x in (10, 11) or y in (10, 11): continue
            G[y][x] = 'cannon'
    for y in range(6, 16):
        for x in range(6, 16): G[y][x] = 'catapult'
    for x, y in [(6, 6), (15, 6), (6, 15), (15, 15)]: G[y][x] = 'watchtower'
    for y in range(9, 13):
        for x in range(9, 13): G[y][x] = 'goldMine'
    for y in (10, 11):
        for x in (10, 11): G[y][x] = None
    for x in (10, 11):
        for y in (7, 8, 13, 14): G[y][x] = 'campI'
    for y in (10, 11):
        for x in (6, 7, 8, 13, 14, 15): G[y][x] = 'campG'
    return G, (10, 10), (lambda tx, ty: 6 <= tx <= 15 and 6 <= ty <= 15)


def main():
    A = Art(); os.makedirs(OUT, exist_ok=True)
    G, k, d = early(); im = render(A, G, k, d, wall_lv=1, legend=[('keep', '主堡'), ('campG', '神机营（火炮手）'), ('campI', '步兵营（大盾卫）'), ('wall', '城墙'), ('gate', '城门')])
    im.convert('RGB').save(os.path.join(OUT, 'formation-early.webp'), 'WEBP', quality=88); print('early', im.size)
    G, k, d = final(); im = render(A, G, k, d, wall_lv=3, legend=[('keep', '主堡'), ('goldMine', '矿山'), ('campG', '神机营'), ('campI', '步兵营'), ('catapult', '投石塔'), ('cannon', '火炮塔'), ('watchtower', '瞭望塔'), ('holyWall', '神圣墙'), ('holyGate', '神圣城门')])
    im.convert('RGB').save(os.path.join(OUT, 'formation-final.webp'), 'WEBP', quality=88); print('final', im.size)


if __name__ == '__main__':
    main()
