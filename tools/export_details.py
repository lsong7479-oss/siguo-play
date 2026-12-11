#!/usr/bin/env python3
# 官网图廊：点开英雄 / 建筑看详情。用游戏自己的文字（技能弹窗的简略版 / 详细版、建筑页的属性表、进化、进阶效果），
# 写 media/data/h/<英雄>.json、media/data/b/<建筑>.json（点开时才取）
# 用法：python3 tools/export_details.py [游戏仓库路径]
import asyncio, json, os, re, sys
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SITE, '..', 'siguo-kaituozhe'))
sys.path.insert(0, os.path.join(GAME, 'tools'))
import pwlib

JS = r"""()=>{
const hidden=new Set(CFG.run.noRewardHeroes||[]);const H={},B={};
const txt=(s,p,st,f,br)=>{const o=SET.skBrief;SET.skBrief=br;try{return skHL(skTxt(s,p,st,f))}finally{SET.skBrief=o}};
for(const f in CFG.heroes){if(hidden.has(f))continue;const D=CFG.heroes[f];
  try{const L=hskList(f),sk=[];
    for(const[s,k]of L){const S=CFG.skills[s];if(!S)continue;const MX=Math.min(D.stars.length+(wdpHas(f)&&S.plat?1:0),99),pages=[];
      for(let st=1;st<=MX;st++){const p=skillParams(f,st,s),un=k<0||skillUnlocked(f,st,k%3);
        pages.push({st,lock:!un,type:hskType(p,k),brief:S.brief?txt(s,p,st,f,true):null,full:txt(s,p,st,f,false)})}
      const p5=skillParams(f,Math.min(5,MX),s);sk.push({name:hskName(D,p5,k),passive:k<0,pages})}
    const stars=(D.stars||[]).map((x,i)=>x&&x.desc?{st:i+1,desc:skHL(x.desc)}:null).filter(Boolean);
    H[f]={name:D.name,title:D.title||'',skills:sk,stars}}catch(e){H[f]={err:String(e)}}}
const EV=[['evo','一阶进化'],['evo2','二阶进化'],['evo3','三阶进化']];
for(const t in CFG.buildings){const b=CFG.buildings[t];if(!['tower','magic','util','trap','wall'].includes(b.cat))continue;
  try{const o={name:b.name,stats:bStatsHTML(t,true)};
    const bd=BDEF[t]||b;if(bd.note){const full=noteFill(bd.note,bd);o.note={brief:u3BriefB(t,full),full}}
    const T=BTT[t]||{};o.evo=EV.filter(([g])=>T[g]&&Object.keys(T[g]).length).map(([g,n])=>({tier:n,opts:Object.entries(T[g]).map(([id,e])=>{const d=e.desc||'';
      return{name:e.name,full:d,brief:d.length>U3_LONG2?(U3_EV[g+':'+t+':'+id]||u3Cut(d,U3_LONG2)):d}})}));
    const A=CFG.towerAdv[t];if(A&&A.fx)o.adv={name:A.name,base:taBaseTxt(A),brief:U3_TA[t]||A.fx.map(([n])=>n).join('、'),fx:A.fx.map(([n,d])=>({n,d}))};
    B[t]=o}catch(e){B[t]={name:b.name,err:String(e)}}}
return{H,B}}"""

KEEP = {'b', 'br', 'span', 'table', 'tr', 'td', 'th', 'p', 'em', 'i'}
def clean(s):
    if not isinstance(s, str): return s
    s = re.sub(r'<button\b.*?</button>|<h4>.*?</h4>|<span class="hq"[^>]*>\?</span>', '', s, flags=re.S)
    def tag(m):
        close, name, attrs = m.group(1), m.group(2).lower(), m.group(3) or ''
        if name not in KEEP: return ''
        if close: return '</' + name + '>'
        c = re.search(r'class="([^"]*)"', attrs)
        tt = re.search(r'title="([^"]*)"', attrs)
        if name == 'span' and tt and c and 'u2c' in c.group(1): return '<span class="u2c">' + tt.group(1) + ' '
        return '<' + name + (' class="' + c.group(1) + '"' if c and name == 'span' else '') + '>'
    return re.sub(r'<(/?)([a-zA-Z0-9]+)([^>]*)>', tag, s)

def walk(o):
    if isinstance(o, dict): return {k: walk(v) for k, v in o.items()}
    if isinstance(o, list): return [walk(v) for v in o]
    return clean(o)

async def main():
    from playwright.async_api import async_playwright
    errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await pwlib.page(b, 'desk', errs)
        R = await pg.evaluate(JS)
        await b.close()
    for k, sub in (('H', 'h'), ('B', 'b')):
        od = os.path.join(SITE, 'media', 'data', sub); os.makedirs(od, exist_ok=True)
        for f in os.listdir(od): os.remove(os.path.join(od, f))
        bad = [i for i, v in R[k].items() if v.get('err')]
        for i, v in R[k].items():
            if v.get('err'): continue
            json.dump(walk(v), open(os.path.join(od, i + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(k, len(R[k]) - len(bad), 'bad', [(i, R[k][i]['err'][:80]) for i in bad][:5])
    print('errors', errs[:3])

asyncio.run(main())
