#!/usr/bin/env python3
# 官网图廊：每张地图开一局普通难度、主堡周围摆一圈塔、打第 1 波一段时间，拉远镜头截图（隐藏界面），写 media/maps/<id>.webp 和 list.json
# 用法：python3 tools/export_maps.py [游戏仓库路径] [只导这几张，逗号分隔]
import asyncio, io, json, os, sys
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '-' else os.path.join(SITE, '..', 'siguo-kaituozhe'))
ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else None
sys.path.insert(0, os.path.join(GAME, 'tools'))
import pwlib
from PIL import Image

LIST = r"""()=>CFG.mapPages.map((p,i)=>({page:p.name,tier:i+1,maps:p.maps.map(m=>({id:m,name:(CFG.maps[m]||{}).name||m,desc:(CFG.maps[m]||{}).desc||''}))}))"""
SETUP = r"""(id)=>{
const H=[{id:'arthur',star:5,weapons:[{base:'longsword',enh:0,q:'common'}],offhand:null,armor:[],acc:[],spc:null}];
newGame({mode:'regular',diff:'normal',map:id,seed:7,loadout:Object.keys(CFG.buildings).concat(Object.keys(CFG.camps)),btech:{},tech:techMods(true),heroes:H});
beginRun();const m=document.querySelector('#modal');if(m)m.hidden=true;G.gold=1e9;
const T=['arrowTower','cannon','fireTower','iceTower','ballista','musketTower','rapidTower','catapult'].filter(t=>CFG.buildings[t]);
const B=G.base;let n=0;
for(const r of [4,7])for(let a=-r;a<=r;a+=3)for(const [dx,dy] of [[a,-r],[a,r],[-r,a],[r,a]]){
  try{if(tryBuild(T[n%T.length],B.tx+dx,B.ty+dy,true)===true||G.structs.length>n+1)n++}catch(e){}}
startWave();for(let k=0;k<2700;k++)update(1/60);
cam.follow=false;zzSetZoom(Math.max(zoomMin,2));
if(!document.getElementById('__hideui')){const st=document.createElement('style');st.id='__hideui';st.textContent='body *{visibility:hidden!important} #game,#ov{visibility:visible!important}';document.head.appendChild(st);}
return n}"""

async def main():
    from playwright.async_api import async_playwright
    errs = []
    od = os.path.join(SITE, 'media', 'maps'); os.makedirs(od, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await pwlib.page(b, 'desk', errs)
        pages = await pg.evaluate(LIST)
        for pgx in pages:
            for m in pgx['maps']:
                if ONLY and m['id'] not in ONLY: continue
                try:
                    m['towers'] = await pg.evaluate(SETUP, m['id'])
                    await pg.wait_for_timeout(1200)
                    png = await pg.screenshot()
                    im = Image.open(io.BytesIO(png)).convert('RGB')
                    im.save(os.path.join(od, m['id'] + '.webp'), 'WEBP', quality=78)
                    m['img'] = 'media/maps/' + m['id'] + '.webp'
                    print('ok', m['id'], m['towers'], flush=True)
                except Exception as e:
                    print('fail', m['id'], str(e)[:200], flush=True)
        await b.close()
    if not ONLY:
        json.dump(pages, open(os.path.join(od, 'list.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('errors', errs[:3])

asyncio.run(main())
