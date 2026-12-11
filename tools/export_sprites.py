#!/usr/bin/env python3
# 官网图廊：从游戏里导出建筑贴图（基础形态 + 50 级进阶形态），放大成像素风 webp，写 media/towers/ 和 media/towers/list.json
# 用法：python3 tools/export_sprites.py [游戏仓库路径，默认 ../siguo-kaituozhe]；导完再跑 node tools/build_gallery.js
import asyncio, base64, io, json, os, sys
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SITE, '..', 'siguo-kaituozhe'))
sys.path.insert(0, os.path.join(GAME, 'tools'))
import pwlib
from PIL import Image

JS = r"""async()=>{
// 新版美术（设置「美术资源」= 新版）：建筑新图 + 塔顶武器（朝右下）合成；没有新图的用旧图
SET.artVer='new';artvApply();
const CAT={tower:'塔楼',magic:'魔法',util:'功能',trap:'陷阱',wall:'城墙'};
const T=Object.keys(CFG.buildings).filter(t=>CAT[CFG.buildings[t].cat]);
const wall=t=>isWallT(t);
for(const t of T){if(wall(t))artvWall(t,0,5);else if(artvBKeys().has(t))artvBLoad(t);if(ARTV_M.wp&&ARTV_M.wp[t])artvW(t,2)}
for(let k=0;k<200;k++){let busy=false;for(const t of T){if(wall(t)){if(artvWLKeys().has(t)&&!artvWall(t,0,5))busy=true}else{if(artvBKeys().has(t)&&!ARTV_B.has(t)&&ARTV_BS.get(t)!=='bad')busy=true;if(ARTV_M.wp&&ARTV_M.wp[t]&&!artvW(t,2)&&ARTV_BS.get('w:'+t+2)!=='bad')busy=true}}
  if(!busy)break;await new Promise(r=>setTimeout(r,100))}
function comp(b,w,wp,flipW){   // 图像像素（世界 ×2）里合成：建筑底边中点为锚点，武器在锚点 + 位置 ×2
  if(!b)return null;const bc=b.c,BW=bc.width,BH=bc.height,L=(ARTV_BO.get(b)||[0,0])[0]*2;
  let x0=-BW/2,y0=-BH,x1=BW/2,y1=0,wx=0,wy=0;
  if(w){wx=wp[0]*2;wy=wp[1]*2;x0=Math.min(x0,wx);y0=Math.min(y0,wy);x1=Math.max(x1,wx+w.c.width);y1=Math.max(y1,wy+w.c.height)}
  const c=document.createElement('canvas');c.width=Math.ceil(x1-x0);c.height=Math.ceil(y1-y0);const x=c.getContext('2d');x.imageSmoothingEnabled=false;
  x.drawImage(bc,Math.round(-BW/2-x0),Math.round(-BH-y0));if(w)x.drawImage(w.c,Math.round(wx-x0),Math.round(wy-y0));return c}
function url(c,s){if(!c)return null;const d=document.createElement('canvas');d.width=c.width*s;d.height=c.height*s;const x=d.getContext('2d');x.imageSmoothingEnabled=false;x.drawImage(c,0,0,d.width,d.height);return d.toDataURL('image/png')}
const out=[];
for(const t of T){const B=CFG.buildings[t],A=CFG.towerAdv&&CFG.towerAdv[t];let base=null,adv=null,nw=false;
  if(wall(t)){const r=artvWall(t,0,5);if(r){base=r.c;nw=true}else{const o=SPR.wall[wkey(t,0,5)];base=o&&o.c}}
  else{const N=ARTV_B.get(t);const F=ARTV_M.wp&&ARTV_M.wp[t]?artvW(t,2):null,wi=F?(ARTV_M.wp[t][2]?0:3):0;   // 3 = 朝右下；投掷的取「待发」
    if(N&&N[2]){nw=true;base=comp(N[2],F&&F.r[wi],F&&F.p[wi]);if(A){const ta=artvBTa(t,N,2);if(ta)adv=comp(ta,F&&F.r[wi],F&&F.p[wi]);else{const ao=SPR.tadv&&SPR.tadv[t]?SPR.tadv[t][2]:null;adv=ao&&ao.c}}}
    else{const o=bSpr(t,5);base=o&&o.c;const ao=A&&SPR.tadv&&SPR.tadv[t]?SPR.tadv[t][2]:null;adv=ao&&ao.c}}
  out.push({id:t,name:B.name,cat:B.cat,catN:CAT[B.cat],nw,img:url(base,2),adv:A?A.name:null,advImg:url(adv,2)})}
return out}"""

async def main():
    from playwright.async_api import async_playwright
    errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await pwlib.page(b, 'desk', errs)
        L = await pg.evaluate(JS)
        print('new art', sum(1 for x in L if x.get('nw')), '/', len(L))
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
            im.save(os.path.join(od, fn + '.webp'), 'WEBP', lossless=True)
            x[k] = 'media/towers/' + fn + '.webp'
        keep.append(x)
    json.dump(keep, open(os.path.join(od, 'list.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('buildings', len(keep), 'adv', sum(1 for x in keep if x.get('advImg')), 'errors', errs[:3])

asyncio.run(main())
