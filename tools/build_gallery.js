// 官网图廊生成：从游戏仓库读数据，复制立绘，把图廊 HTML 写进 index.html 的标记之间
// 用法：node tools/build_gallery.js [游戏仓库路径，默认 ../siguo-kaituozhe]
const fs = require('fs'), path = require('path'), vm = require('vm');
const SITE = path.join(__dirname, '..');
const GAME = path.resolve(process.argv[2] || path.join(SITE, '..', 'siguo-kaituozhe'));

function loadCFG() {
  const ctx = { console }; vm.createContext(ctx);
  const order = fs.readFileSync(path.join(GAME, 'src', 'order.txt'), 'utf8').split('\n').map(s => s.trim())
    .filter(s => s && !s.startsWith('#') && s.startsWith('data/'));
  for (const f of order) {
    const src = fs.readFileSync(path.join(GAME, 'src', f), 'utf8')
      .replace("if(typeof module!=='undefined')module.exports={CFG,PERF};", '');
    vm.runInContext(src, ctx, { filename: f });
  }
  vm.runInContext('this.CFG=CFG', ctx);
  return ctx.CFG;
}

const esc = s => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

function heroes(C) {
  const hidden = new Set((C.run && C.run.noRewardHeroes) || C.noRewardHeroes || []);
  const qOrder = ['ancient', 'red', 'gold', 'purple', 'blue', 'green', 'white'];
  const roles = Object.fromEntries((C.heroRoles && C.heroRoles.names) || []);
  const list = [];
  for (const id in C.heroes) {
    const h = C.heroes[id];
    if (hidden.has(id)) continue;
    const por = path.join(GAME, 'art', 'portraits', id + '.webp');
    if (!fs.existsSync(por)) continue;
    const base = id.replace(/\d+$/, '');
    const adv = base !== id && C.heroes[base];
    const tier = C.heroTier[id] || (adv && C.heroTier[base]) || 0;
    const sd = h.soulDrop || (adv && C.heroes[base].soulDrop);
    const where = sd && C.maps[sd.map] ? C.maps[sd.map].name : (tier ? '第' + '一二三四五六七八九十'[tier - 1] + '阶' : '');
    const role = roles[(C.heroRoles.of || {})[id] || (C.heroRoles.of || {})[base]] || '';
    list.push({ id, name: h.name, title: h.title || '', q: h.quality, qn: (C.heroQualities[h.quality] || {}).name || '', adv: !!adv, tier, where, role, por });
  }
  list.sort((a, b) => qOrder.indexOf(a.q) - qOrder.indexOf(b.q) || a.tier - b.tier || (a.adv - b.adv));
  return list;
}

function writeBetween(html, key, inner) {
  const a = `<!-- gallery:${key} -->`, b = `<!-- /gallery:${key} -->`;
  const i = html.indexOf(a), j = html.indexOf(b);
  if (i < 0 || j < 0) throw new Error('index.html 缺少标记 ' + a);
  return html.slice(0, i + a.length) + '\n' + inner + '\n' + html.slice(j);
}

const C = loadCFG();
const H = heroes(C);
const outDir = path.join(SITE, 'media', 'heroes');
fs.mkdirSync(outDir, { recursive: true });
for (const f of fs.readdirSync(outDir)) if (!H.find(h => h.id + '.webp' === f)) fs.unlinkSync(path.join(outDir, f));
for (const h of H) fs.copyFileSync(h.por, path.join(outDir, h.id + '.webp'));

const counts = {};
for (const h of H) counts[h.q] = (counts[h.q] || 0) + 1;
const qTabs = ['ancient', 'red', 'gold', 'purple', 'blue', 'green', 'white'].filter(q => counts[q]);
const tabs = `<div class="tabs" role="tablist"><button class="on" data-q="">全部 ${H.length}</button>` +
  qTabs.map(q => `<button data-q="${q}">${esc((C.heroQualities[q] || {}).name)} ${counts[q]}</button>`).join('') + '</div>';
const cards = H.map(h => `<figure class="hc q-${h.q}" data-q="${h.q}"><img src="media/heroes/${h.id}.webp" alt="${esc(h.name)}" loading="lazy" width="288" height="384"><figcaption><b>${esc(h.name)}</b><i>${esc(h.title)}</i><span>${esc(h.qn)}${h.adv ? ' · 进阶' : ''}${h.role ? ' · ' + esc(h.role) : ''}${h.where ? ' · ' + esc(h.where) : ''}</span></figcaption></figure>`).join('\n');

const idx = path.join(SITE, 'index.html');
let html = fs.readFileSync(idx, 'utf8');
html = writeBetween(html, 'heroes', tabs + '\n<div class="rail-wrap"><button class="arr l" aria-label="向左">‹</button><div class="rail" id="heroRail">\n' + cards + '\n</div><button class="arr r" aria-label="向右">›</button></div>');
fs.writeFileSync(idx, html);

const sz = fs.readdirSync(outDir).reduce((s, f) => s + fs.statSync(path.join(outDir, f)).size, 0);
console.log(`heroes ${H.length}（隐藏英雄已排除），立绘 ${(sz / 1024 / 1024).toFixed(1)}MB`, JSON.stringify(counts));
