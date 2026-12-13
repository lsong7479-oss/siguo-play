// 科技数据导出：node tools/tech_dump.js <游戏仓库> <通关阶数>，输出 JSON 到标准输出（给 make_tech.py 用）
const fs=require('fs'),vm=require('vm');
const R=require('path').resolve(process.argv[2]||'../siguo-kaituozhe')+'/src/';
const files=fs.readFileSync(R+'order.txt','utf8').split('\n').map(s=>s.trim()).filter(s=>s&&!s.startsWith('#')&&s.startsWith('data/'));
const ctx={CFG:{},console,Math,JSON,Object,Array,String,Number,Date,Set,Map};ctx.globalThis=ctx;ctx.window=ctx;vm.createContext(ctx);
let src='';for(const f of files)src+=fs.readFileSync(R+f,'utf8')+'\n;\n';
try{vm.runInContext(src,ctx,{filename:'data.js'})}catch(e){console.error('ERR',e.message)}
const C=vm.runInContext('CFG',ctx);
const T=C.techs,MX=[9,8,7,6,5,4,3,2,1],TL=+process.argv[3]||3;
const pages=C.mapPages;const mapT=m=>{const i=pages.findIndex(p=>p.maps.includes(m));return C.maps[m]?Math.max(0,i)+1:pages.length+1};
const capT=(id,lv)=>{const t=T[id];if(!t||t.max>=lv)return 0;for(const k of MX.slice().reverse())if(t['maxT'+k]&&t['maxT'+k]>=lv)return k;return 99};
const HT={};function ht(id){if(HT[id]!==undefined)return HT[id];HT[id]=1;const t=T[id];let r=1;if(t.tier)r=Math.max(r,t.tier);if(t.map)r=Math.max(r,mapT(t.map));for(const q of[t.req,t.req2,t.req3])if(q&&T[q[0]])r=Math.max(r,ht(q[0]),capT(q[0],q[1]));if(t.reqOr&&t.reqOr.length)r=Math.max(r,Math.min(...t.reqOr.map(q=>T[q[0]]?ht(q[0]):1)));return HT[id]=r}
const mxAt=(t,tl)=>{let m=t.max;for(const k of MX)if(t['maxT'+k]&&tl>=k){m=t['maxT'+k];break}return m};
const val=(t,L)=>L<=0?0:t.vals?t.vals[Math.min(L,t.vals.length)-1]:t.per*L+(t.first||0);
const sides=t=>t.side?[].concat(t.side):[];
const pc=v=>Math.round(v*1000)/10+'%';const num=(t,v)=>t.fmt==='%'?pc(v):String(Math.round(v*10)/10);
function desc(t,L){try{if(t.dl)return t.dl(val(t,L),L,sides(t).map(s=>val(s,L)),t)}catch(e){return '[dl err '+e.message+'] '+t.desc}if(t.fmt==='on')return t.desc;const f=num(t,val(t,L));return t.desc.endsWith('−')?t.desc+f:t.desc+' +'+f}
ctx.techCampNames=tier=>Object.keys(C.camps).filter(k=>C.camps[k].tier===tier).map(k=>C.camps[k].name).join('、');
const ecoRound=vm.runInContext('ecoRound',ctx),E=C.eco.tech,TK=C.eco.tierK,ecoTK=t=>TK[Math.max(0,Math.min(TK.length-1,(t|0)-1))]||1;
const lvT=(t,L)=>{const b=Math.max(1,t.tier||1);if(L<=t.max)return b;for(let j=1;j<=9;j++){const c=t['maxT'+j];if(c&&L<=c)return Math.max(j,b)}return Math.max(9,b)};
const old=(t,L)=>{const m=1+L*L*0.05-L*0.05,k=TK[lvT(t,L)-1]||1;return[Math.ceil(t.cost[0]*m*k),Math.ceil(t.cost[1]*m)]};
function cost(id,L){const t=T[id],g=E.g[id];if(!g)return old(t,L);if(g==='x'){const o=old(t,L),d=E.sciDrop[Math.min(E.sciDrop.length-1,lvT(t,L)-1)];return[ecoRound(o[0]*d),ecoRound(o[1]*d)]}
 const C2=[];const m=E.grade[g];let mx=t.max||1;for(let j=1;j<=12;j++)if(t['maxT'+j]>mx)mx=t['maxT'+j];let pv=0,i=1;while(i<=mx){const tt=lvT(t,i);let n=0;while(i+n<=mx&&lvT(t,i+n)===tt)n++;const st=n>5?0.5/n:0.1;for(let j=1;j<=n;j++){const p=Math.max(ecoTK(tt)*(1+st*j),pv);pv=p;C2.push([ecoRound(E.base[0]*p*m),ecoRound(E.base[1]*p*m)])}i+=n}return C2[Math.max(0,Math.min(C2.length-1,L-1))]}
const out=[];
for(const[cat,cn]of C.techCats){const G=(C.techGroups||{})[cat]||[];
 const ids=Object.keys(T).filter(k=>T[k].cat===cat&&ht(k)<=TL);
 const par=id=>[T[id].req,T[id].req2,T[id].req3].filter(r=>r&&ids.includes(r[0])).map(r=>r[0]);
 const root=id=>{let r=id,p;while((p=par(r)).length)r=p[0];return r};
 const gOf={};G.forEach(([n,L])=>L.forEach(r=>gOf[r]=n));
 for(const id of ids){const t=T[id],m=mxAt(t,TL),m1=mxAt(t,1);
  out.push({id,cat:cn,grp:gOf[root(id)]||'其他',name:t.name,tier:t.tier||0,ht:ht(id),max:m,max1:mxAt(t,1),req:[t.req,t.req2,t.req3].filter(Boolean).map(r=>(T[r[0]]||{}).name+' '+r[1]).join('、'),d1:desc(t,1),dmx1:desc(t,m1),dm:desc(t,m),key:t.key,on:t.fmt==='on',g:E.g[id]||'-',c1:cost(id,1),tot:[...Array(m)].map((_,i)=>cost(id,i+1)).reduce((a,b)=>[a[0]+b[0],a[1]+b[1]],[0,0]),lvT:[...Array(m)].map((_,i)=>lvT(t,i+1)).join('')})}}
process.stdout.write(JSON.stringify(out));
