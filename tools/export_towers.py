#!/usr/bin/env python3
# 官网图廊：不开浏览器，直接用游戏仓库里的新版美术图合成建筑贴图（基础形态 + 50 级进阶形态），写 media/towers/*.webp 和 list.json
# 用法：python3 tools/export_towers.py [游戏仓库路径，默认 ../siguo-kaituozhe]；导完再跑 node tools/build_gallery.js
#
# 照游戏的画法做（12-12，游戏 main 0666ba6）：
#   建筑 = src/art/art_ver_b.artvBFrame：新图放进原图尺寸（ARTV_M.bs）的画布，水平居中、底边对齐（CFG.artVer.bBot），再代码描边（art_ver.artvOl）
#   塔顶武器 = artvWLoad：第 3 档（ti=2），转向的取「朝右下」、投掷的取「待发」；描边后按 CFG.artVer.wpS 缩小（火炮 0.6 等），
#     根部锁塔顶中心（art/新版/wpn_root.json），没量过根部的按格子中心 + 偏移（pivot.json、weapons.json），投掷的投臂底部对齐（arm_pivot.json、armPiv）
#   进阶 = tadv_art.taDecor：染一层主色、底座护边、塔顶三角旗（蒸汽火塔加黄铜管）
#   城墙、城门 = artvWall：第 5 级横条的第 0 格（不描边）
#   没有新图的（熔火岩浆、人工浅滩）和进阶自己画底图的（火箭阵地）不重做，沿用 media/towers 里现有的图
# 和 tools/export_sprites.py（开浏览器跑游戏导出）出的图摆法一样，只是武器按游戏里的缩小倍数画（老脚本画的是原尺寸）
import csv, glob, json, math, os, re, subprocess, sys, tempfile
from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SITE, '..', 'siguo-kaituozhe'))
OUT = os.path.join(SITE, 'media', 'towers')
CAT = {'tower': '塔楼', 'magic': '魔法', 'util': '功能', 'trap': '陷阱', 'wall': '城墙'}

# —— 游戏数据：按 src/order.txt 的顺序跑 src/data/*.js，取 CFG.artVer、CFG.towerAdv、CFG.buildings ——
LOADER = r"""
const vm=require('vm'),fs=require('fs'),path=require('path');
const G=process.argv[2],files=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const mk=()=>{const f=function(){return mk()};return new Proxy(f,{get:(t,k)=>k===Symbol.toPrimitive?()=>0:k==='length'?0:mk(),set:()=>true,apply:()=>mk(),construct:()=>mk(),has:()=>true})};
const ctx={};vm.createContext(ctx);
const known=new Set(vm.runInContext('Object.getOwnPropertyNames(globalThis)',ctx));known.add('CFG');
let src='';
for(const f of files){let s=fs.readFileSync(path.join(G,f),'utf8').replace(/^(const|let)\s+/gm,'var ');
  for(const m of s.matchAll(/^var\s+([A-Za-z_$][\w$]*)/gm))known.add(m[1]);
  for(const m of s.matchAll(/^var\s+[^;\n]*?,\s*([A-Za-z_$][\w$]*)\s*=/gm))known.add(m[1]);
  for(const m of s.matchAll(/^function\s+([A-Za-z_$][\w$]*)/gm))known.add(m[1]);
  src+='try{\n'+s+'\n}catch(e){__E.push(['+JSON.stringify(f)+',String(e).slice(0,100)])}\n'}
ctx.__P=new Proxy({},{has:(t,k)=>typeof k==='string'&&!known.has(k),get:()=>mk()});ctx.__E=[];
vm.runInContext('var CFG={};with(__P){\n'+src+'}',ctx);
const C=ctx.CFG,out={err:ctx.__E,artVer:C.artVer,towerAdv:{},buildings:{}};
for(const k in C.towerAdv||{}){const a=C.towerAdv[k];if(a&&a.col)out.towerAdv[k]={col:a.col,deco:a.deco||null,noFlag:!!a.noFlag,name:a.name||null}}
for(const k in C.buildings||{}){const b=C.buildings[k];if(b&&typeof b.name==='string')out.buildings[k]={name:b.name,cat:b.cat}}
process.stdout.write(JSON.stringify(out));
"""


def game_cfg():
    sys.path.insert(0, os.path.join(GAME, 'tools'))
    from srcorder import src_files
    cwd = os.getcwd(); os.chdir(GAME)
    try: files = [str(f) for f in src_files('.') if '/data/' in str(f)]
    finally: os.chdir(cwd)
    with tempfile.TemporaryDirectory() as td:
        lf, ff = os.path.join(td, 'load.js'), os.path.join(td, 'files.json')
        open(lf, 'w').write(LOADER); json.dump(files, open(ff, 'w'))
        C = json.loads(subprocess.check_output(['node', lf, GAME, ff]))
    if C['err']: print('数据脚本报错（继续）：', C['err'][:5])
    return C


def jround(v):   # JS 的 Math.round（.5 往大的方向）
    return math.floor(v + 0.5)


def jsonf(p, d=None):
    f = os.path.join(GAME, p)
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else d


def art_dir(dirs):   # 键 → 文件（前面的目录优先，同 build.py 的 AV_CAT）
    m = {}
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(GAME, d, '*'))):
            n, e = os.path.splitext(os.path.basename(f))
            if e.lower() in ('.png', '.webp') and n not in m: m[n] = f
    return m


def meta():   # 同 build.py 的 av_meta
    M = {'bs': {}, 'wp': {}, 'wo': {}, 'wr': {}, 'wt': {}, 'ap': {}}
    f = os.path.join(GAME, 'art/gemini/建筑/index.csv')
    if os.path.exists(f):
        for r in csv.DictReader(open(f, encoding='utf-8-sig')):
            sz = [q.strip() for q in r['原尺寸(宽x高，每列)'].split('/') if 'x' in q]
            if sz: M['bs'][r['key']] = [int(v) for v in sz[0].split('x')]
    for k, v in jsonf('art/gemini/武器/pivot.json', {}).items():
        M['wp'][k] = [v['cellCenterWorld'][0], v['cellCenterWorld'][1], 1 if v['kind'] == 'throw' else 0]
    for k, v in jsonf('art/gemini/武器/weapons.json', {}).items(): M['wo'][k] = v['off']
    D = jsonf('art/新版/wpn_root.json', {}); M['wr'] = D.get('r', {}); M['wt'] = D.get('t', {})
    M['ap'] = jsonf('art/新版/arm_pivot.json', {})
    return M


def rgba(im):
    im = im.convert('RGBA'); return im


def outline(im):   # art_ver.artvOl
    w, h = im.size; o = Image.new('RGBA', (w + 2, h + 2), (0, 0, 0, 0)); o.paste(im, (1, 1))
    W, H = o.size; px = o.load(); lt = [[False] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a and (max(r, g, b) + min(r, g, b)) / 510 >= 0.22: lt[y][x] = True
    for y in range(H):
        for x in range(W):
            if px[x, y][3]: continue
            if (x > 0 and lt[y][x - 1]) or (x < W - 1 and lt[y][x + 1]) or (y > 0 and lt[y - 1][x]) or (y < H - 1 and lt[y + 1][x]):
                px[x, y] = (22, 20, 28, 255)
    return o


def bframe(im, q, V, M):   # art_ver_b.artvBFrame → (画布, 是否铺满一格)
    w, h = im.size; tile = bool((V.get('tile') or {}).get(q))
    S = [32, 32] if tile else (M['bs'].get(q) or [w, h]); W0, H0 = S; m = 0 if tile else int((V.get('bBot') or {}).get(q, 0))
    L = max(0, math.ceil((w - W0) / 2)); L += L & 1
    T = max(0, h + m - H0); T += T & 1
    c = Image.new('RGBA', (W0 + 2 * L, H0 + T), (0, 0, 0, 0))
    c.alpha_composite(im, (L + math.ceil((W0 - w) / 2), T + H0 - m - h))
    return (c if tile else outline(c)), tile


def hexc(s):
    s = s.lstrip('#')
    if len(s) == 3: s = ''.join(ch * 2 for ch in s)
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


class Ctx:   # 够 taDecor 用的一点 2D 画布：fillRect + globalAlpha + source-over / source-atop
    def __init__(s, im): s.im = im.copy(); s.px = s.im.load(); s.a = 1.0; s.op = 'source-over'; s.col = (0, 0, 0)
    def rect(s, x, y, w, h):
        W, H = s.im.size; x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        cr, cg, cb = s.col; a = s.a
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                r, g, b, da = s.px[xx, yy]
                if s.op == 'source-atop':
                    if not da: continue
                    s.px[xx, yy] = (jround(cr * a + r * (1 - a)), jround(cg * a + g * (1 - a)), jround(cb * a + b * (1 - a)), da)
                else:
                    d = da / 255; oa = a + d * (1 - a)
                    if oa <= 0: continue
                    f = lambda c1, c2: jround((c1 * a + c2 * d * (1 - a)) / oa)
                    s.px[xx, yy] = (f(cr, r), f(cg, g), f(cb, b), jround(oa * 255))


def steam_pipe(g, w, h):   # tadv_art.taSteamPipe
    pw = max(2, jround(w * 0.07)); x0 = max(1, jround(w * 0.07)); top = jround(h * 0.4); bot = jround(h * 0.74); hl = max(pw + 2, jround(w * 0.22))
    g.col = hexc('#c8963a'); g.rect(x0, top, pw, bot - top); g.rect(x0, top, hl, pw)
    g.col = hexc('#f0d48a'); g.rect(x0, top, 1, bot - top); g.rect(x0, top, hl, 1)
    g.col = hexc('#6a4a1e'); g.rect(x0 + pw - 1, top + pw, 1, bot - top - pw); g.rect(x0 + pw, top + pw - 1, hl - pw, 1)
    for y in (jround(top + (bot - top) * 0.45), bot - 2): g.rect(x0 - 1, y, pw + 2, 1)
    g.rect(x0 + hl - 1, top - 1, 1, pw + 2)
    vy = jround(top + (bot - top) * 0.7); g.col = hexc('#c4482a'); g.rect(x0 + pw, vy - 1, 2, 3); g.col = hexc('#ffd25a'); g.rect(x0 + pw, vy, 1, 1)
    g.col = hexc('#f4f4f0')
    for dx, dy, a in ((-1, -3, 0.75), (1, -5, 0.6), (-2, -7, 0.45), (0, -9, 0.3)):
        y = top + dy
        if y < 0: continue
        g.a = a; g.rect(x0 + dx, y, 3, 2)
    g.a = 1


def ta_decor(im, col, deco, no_flag):   # tadv_art.taDecor
    w, h = im.size; g = Ctx(im); C = hexc(col)
    g.op = 'source-atop'; g.a = 0.16; g.col = C; g.rect(0, 0, w, h)
    g.a = 0.6; by = jround(h * 0.74); bh = max(2, jround(h * 0.045)); g.rect(0, by, w, bh); g.a = 0.35; g.col = hexc('#fff3c4'); g.rect(0, by, w, 1)
    g.a = 1; g.op = 'source-over'
    if deco == 'steam': steam_pipe(g, w, h)
    if no_flag: return g.im
    px = min(w - 8, jround(w * 0.72)); py = 1; ph = max(10, jround(h * 0.2)); fw = max(5, jround(w * 0.2)); fh = max(4, jround(ph * 0.55))
    g.col = hexc('#2b2733'); g.rect(px, py, 2, ph); g.col = hexc('#f3d47c'); g.rect(px, py, 2, 1)
    for r in range(fh):
        L = max(1, jround(fw * (1 - abs(r - (fh - 1) / 2) / ((fh + 1) / 2))))
        g.col = hexc('#2b2733') if r == 0 or r == fh - 1 else C; g.rect(px + 2, py + 1 + r, min(L, w - px - 2), 1)
    return g.im


def weapon(t, V, M, WP):   # art_ver_b.artvWLoad，第 3 档 → (描边后的图, 缩小倍数, 位置[世界像素，离塔底中点]) 或 None
    P = M['wp'].get(t)
    if not P: return None
    D = ['ready', 'throw', 'fall'] if P[2] else ['right', 'upRight', 'up', 'downRight', 'down']
    ks = ['%s_2_%s' % (t, d) for d in D]
    if any(k not in WP for k in ks): return None
    sc = (V.get('wpS') or {}).get(t) or 1; ol = 1; T = None if P[2] else M['wt'].get(t + '_2')
    I = [outline(rgba(Image.open(WP[k]))) for k in ks]; pos = []
    for k in ks:
        rt = M['wr'].get(k) if T else None
        if rt: pos.append([T[0] - (rt[0] + ol) * sc / 2, T[1] - (rt[1] + ol) * sc / 2])
        else:
            o = M['wo'].get(k) or [0, 0]; pos.append([P[0] + (o[0] - ol) / 2, P[1] + (o[1] - ol) / 2])
    if P[2]:   # artvArm：投臂底部对齐
        Q = [M['ap'].get(k) for k in ks]
        if all(Q):
            Wv = (V.get('armPiv') or {}).get(t)
            bx = Wv[0] if Wv else pos[0][0] + (Q[0][0] + ol) / 2; by = Wv[1] if Wv else pos[0][1] + (Q[0][1] + ol) / 2
            pos = [[bx - (q[0] + ol) / 2, by - (q[1] + ol) / 2] for q in Q]
    i = 0 if P[2] else 3   # 投掷的取「待发」，转向的取「朝右下」
    return I[i], sc, pos[i]


def comp(b, w, S=2):   # 放大 S 倍合成：建筑底边中点为锚点（图像素 = 半个世界像素），武器在锚点 + 位置 × 2，按 sc 缩小
    BW, BH = b.size; x0, y0, x1, y1 = -BW / 2, -BH, BW / 2, 0
    if w:
        wi, sc, p = w; ww, wh = wi.size[0] * sc, wi.size[1] * sc; wx, wy = p[0] * 2, p[1] * 2
        x0, y0, x1, y1 = min(x0, wx), min(y0, wy), max(x1, wx + ww), max(y1, wy + wh)
    c = Image.new('RGBA', (math.ceil((x1 - x0) * S), math.ceil((y1 - y0) * S)), (0, 0, 0, 0))
    c.alpha_composite(b.resize((BW * S, BH * S), Image.NEAREST), (jround((-BW / 2 - x0) * S), jround((-BH - y0) * S)))
    if w:
        tw, th = max(1, jround(ww * S)), max(1, jround(wh * S))
        c.alpha_composite(wi.resize((tw, th), Image.NEAREST), (jround((wx - x0) * S), jround((wy - y0) * S)))
    return c


def main():
    C = game_cfg(); V = C['artVer'] or {}; M = meta()
    B = art_dir(['art/新版/建筑', 'art/gemini/建筑/成品']); WP = art_dir(['art/新版/武器', 'art/gemini/武器/成品'])
    WL = art_dir(['art/新版/城墙', 'art/gemini/城墙/成品/拼接'])
    terr = V.get('terr') or {}
    bkeys = {('keep' if m.group(1) == 'keepHi' else m.group(1)) for n in B for m in [re.match(r'^(.*)_\d$', n)] if m and not terr.get(m.group(1))}
    wkeys = {m.group(1) for n in WL for m in [re.match(r'^(.*)_\d$', n)] if m}
    old = {x['id']: x for x in json.load(open(os.path.join(OUT, 'list.json'), encoding='utf-8'))} if os.path.exists(os.path.join(OUT, 'list.json')) else {}
    T = [t for t, b in C['buildings'].items() if b['cat'] in CAT]; out = []; kept = []
    for t in T:
        b = C['buildings'][t]; A = C['towerAdv'].get(t); fn = re.sub(r'[^\w]', '_', t)
        x = {'id': t, 'name': b['name'], 'cat': b['cat'], 'catN': CAT[b['cat']], 'nw': False, 'img': None, 'adv': A['name'] if A and A.get('name') else None, 'advImg': None}
        base = adv = None
        if b['cat'] == 'wall':
            if t in wkeys and t + '_5' in WL:
                im = rgba(Image.open(WL[t + '_5'])).crop((0, 0, 32, Image.open(WL[t + '_5']).size[1])); base = im.resize((64, im.size[1] * 2), Image.NEAREST); x['nw'] = True
        elif t in bkeys and t + '_2' in B:
            f, tile = bframe(rgba(Image.open(B[t + '_2'])), t, V, M); w = weapon(t, V, M, WP)
            base = comp(f, w); x['nw'] = True
            if A and x['adv'] and t != 'rocketBattery':   # 火箭阵地：进阶自己画底图（TA_ART），沿用旧图
                adv = comp(ta_decor(f, A['col'], A.get('deco'), A.get('noFlag')), w)
        o = old.get(t) or {}
        for key, im, suf in (('img', base, ''), ('advImg', adv, '_adv')):
            p = os.path.join(OUT, fn + suf + '.webp')
            if im is not None:
                bb = im.getbbox()
                if bb: im = im.crop(bb)   # 去掉四周透明的边（老脚本导出的图也是贴着内容的）
                im.save(p, 'WEBP', lossless=True); x[key] = 'media/towers/' + fn + suf + '.webp'
            elif o.get(key) and os.path.exists(os.path.join(SITE, o[key])):
                x[key] = o[key]; kept.append(fn + suf)
        if not base and o.get('nw') is not None: x['nw'] = o['nw']
        out.append(x)
    json.dump(out, open(os.path.join(OUT, 'list.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('建筑', len(out), '种；进阶', sum(1 for x in out if x['advImg']), '张；沿用旧图：', ' '.join(kept) or '无')


if __name__ == '__main__':
    main()
