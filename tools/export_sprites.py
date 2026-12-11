#!/usr/bin/env python3
# 官网图廊：从游戏里导出建筑贴图（基础形态 + 50 级进阶形态），放大成像素风 webp，写 media/towers/ 和 media/towers/list.json
# 用法：python3 tools/export_sprites.py [游戏仓库路径，默认 ../siguo-kaituozhe]；导完再跑 node tools/build_gallery.js
import asyncio, base64, io, json, os, sys
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SITE, '..', 'siguo-kaituozhe'))
sys.path.insert(0, os.path.join(GAME, 'tools'))
import pwlib
from PIL import Image

JS = r"""()=>{
const CAT={tower:'塔楼',magic:'魔法',util:'功能',trap:'陷阱',wall:'城墙'};
const out=[];
function url(r,k){if(!r)return null;const c=r.c;if(!c||!c.width)return null;
  const s=Math.max(1,Math.round(k*(r.k?1/r.k:1)));const w=Math.round(c.width*s),h=Math.round(c.height*s);
  const d=document.createElement('canvas');d.width=w;d.height=h;const x=d.getContext('2d');x.imageSmoothingEnabled=false;x.drawImage(c,0,0,w,h);return d.toDataURL('image/png');}
for(const t in CFG.buildings){const b=CFG.buildings[t];if(!CAT[b.cat])continue;
  const base=b.cat==='wall'&&typeof wkey==='function'&&SPR.wall?SPR.wall[wkey(t,0,5)]:(SPR.bL&&SPR.bL[t]?SPR.bL[t][2]:SPR.b&&SPR.b[t]);
  const A=CFG.towerAdv&&CFG.towerAdv[t],ar=A&&SPR.tadv&&SPR.tadv[t]?SPR.tadv[t][2]||SPR.tadv[t][0]:null;
  out.push({id:t,name:b.name,cat:b.cat,catN:CAT[b.cat],img:url(base,4),adv:A?A.name:null,advImg:url(ar,4)});}
return out;}"""

async def main():
    from playwright.async_api import async_playwright
    errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await pwlib.page(b, 'desk', errs)
        L = await pg.evaluate(JS)
        await b.close()
    od = os.path.join(SITE, 'media', 'towers'); os.makedirs(od, exist_ok=True)
    for f in os.listdir(od): os.remove(os.path.join(od, f))
    keep = []
    for x in L:
        if not x['img']: continue
        for k, fn in (('img', x['id']), ('advImg', x['id'] + '_adv')):
            if not x.get(k): continue
            im = Image.open(io.BytesIO(base64.b64decode(x[k].split(',', 1)[1]))).convert('RGBA')
            bb = im.getbbox()
            if bb: im = im.crop(bb)
            f = max(1, min(3, 72 // max(1, im.height)))
            if f > 1: im = im.resize((im.width * f, im.height * f), Image.NEAREST)
            im.save(os.path.join(od, fn + '.webp'), 'WEBP', lossless=True)
            x[k] = 'media/towers/' + fn + '.webp'
        keep.append(x)
    json.dump(keep, open(os.path.join(od, 'list.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('buildings', len(keep), 'adv', sum(1 for x in keep if x.get('advImg')), 'errors', errs[:3])

asyncio.run(main())
