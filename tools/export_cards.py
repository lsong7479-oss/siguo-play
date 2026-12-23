#!/usr/bin/env python3
# 官网图廊：卡牌按游戏里选卡时的样子截图（三张一组放进选卡弹窗），写 media/cards/<id>.webp；
# 停用的旧卡（rsOff，同游戏里的卡牌图鉴）不列。效果文字（各品质的取值区间、名词说明）写 media/cards/list.json，点开卡牌时显示
# 用法：python3 tools/export_cards.py [游戏仓库路径] [只导前 N 张]
import asyncio, io, json, os, sys
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '-' else os.path.join(SITE, '..', 'siguo-kaituozhe'))
LIM = int(sys.argv[2]) if len(sys.argv) > 2 else 0
sys.path.insert(0, os.path.join(GAME, 'tools'))
import pwlib
from PIL import Image

SETUP = r"""()=>{const H=[{id:'arthur',star:5,weapons:[{base:'longsword',enh:0,q:'common'}],offhand:null,armor:[],acc:[],spc:null}];
newGame({mode:'regular',diff:'normal',map:'wild',seed:7,loadout:Object.keys(CFG.buildings).concat(Object.keys(CFG.camps)),btech:{},tech:techMods(true),heroes:H});beginRun();
const L=[];const Q=CFG.cardQ,P=(CFG.cardPack&&CFG.cardPack.packs)||{};
for(const c of CFG.cards){const qs=cardQs(c);if(!qs.length||c.rsOff)continue;const q=qs[qs.length-1];
  const tags=[];if(c.unique)tags.push('唯一');if(c.map&&CFG.maps[c.map])tags.push(CFG.maps[c.map].name+'专属');if(c.sg)tags.push('死国专属');
  let help=[];try{help=cardHelp({c,q,mul:cardMul(c,q,null)})}catch(e){}
  L.push({id:c.id,name:cardName(c,q),q,qs,qn:typeof u1QTag==='function'?u1QTag(c):qs.length>1?Q[qs[0]].name+'～'+Q[q].name:Q[q].name,color:Q[q].color,pk:c.pk&&P[c.pk]?P[c.pk].name:'',tags,eff:u1DescAll(c),help})}
return L}"""
SHOW = r"""(ids)=>{const L=ids.map(id=>{const c=CFG.cards.find(x=>x.id===id),qs=cardQs(c);return{c,q:qs[qs.length-1],mul:cardMul(c,qs[qs.length-1],null)}});
openCardModal('dexshow',`<div class="cards"${cardsN(L)}>${L.map((o,i)=>cardHTML(o,i,null)).join('')}</div>`);sheet.classList.remove('pop');if(typeof zaFit==='function')zaFit();return L.length}"""

async def main():
    from playwright.async_api import async_playwright
    errs = []
    od = os.path.join(SITE, 'media', 'cards'); os.makedirs(od, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=2)   # 同 pwlib.page，放大 2 倍截清楚
        await ctx.add_init_script("window.__seaOff=true;window.__ktInstant=true;window.__ecOn=true;try{localStorage.setItem('wlwc_lang','zh')}catch(e){}")
        await ctx.route('**/*', lambda r: r.abort() if ('fonts.g' in r.request.url or 'gstatic' in r.request.url) else r.continue_())
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + pwlib.html(False), timeout=180000)
        await pg.wait_for_function(pwlib.READY, timeout=180000); await pg.wait_for_timeout(800); await pg.evaluate(pwlib.INIT)
        L = await pg.evaluate(SETUP)
        await pg.evaluate("()=>{window.requestAnimationFrame=()=>0;for(const c of document.querySelectorAll('body>canvas,#cv,#game'))c.style.display='none'}")   # 12-24：背后的战斗不用画，截图快很多
        if LIM: L = L[:LIM]
        else:
            for f in os.listdir(od):
                if os.path.isfile(os.path.join(od, f)): os.remove(os.path.join(od, f))
        for i in range(0, len(L), 3):
            ids = [x['id'] for x in L[i:i + 3]]
            await pg.evaluate(SHOW, ids)
            await pg.wait_for_timeout(250)
            els = await pg.query_selector_all('#sheet .cards .card')
            for el, cid in zip(els, ids):
                png = await el.screenshot()
                Image.open(io.BytesIO(png)).save(os.path.join(od, cid + '.webp'), 'WEBP', quality=82)
        await b.close()
    for x in L: x['img'] = 'media/cards/' + x['id'] + '.webp'
    if not LIM: json.dump(L, open(os.path.join(od, 'list.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('cards', len(L), 'errors', errs[:3])

asyncio.run(main())
