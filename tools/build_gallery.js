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

const crypto = require('crypto');
const ver = rel => { try { return '?v=' + crypto.createHash('md5').update(fs.readFileSync(path.join(SITE, rel))).digest('hex').slice(0, 8) } catch (e) { return '' } };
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
const cards = H.map(h => `<figure class="hc q-${h.q}" data-q="${h.q}" data-h="${h.id}" tabindex="0" role="button"><img src="media/heroes/${h.id}.webp${ver('media/heroes/' + h.id + '.webp')}" alt="${esc(h.name)}" loading="lazy" width="288" height="384"><figcaption><b>${esc(h.name)}</b><i>${esc(h.title)}</i><span>${esc(h.qn)}${h.adv ? ' · 进阶' : ''}${h.role ? ' · ' + esc(h.role) : ''}${h.where ? ' · ' + esc(h.where) : ''}</span></figcaption></figure>`).join('\n');

const rail = (tabsHtml, items) => tabsHtml + '\n<div class="rail-wrap"><button class="arr l" aria-label="向左">‹</button><div class="rail">\n' + items + '\n</div><button class="arr r" aria-label="向右">›</button></div>';
const tabRow = (all, list) => `<div class="tabs" role="tablist"><button class="on" data-q="">全部 ${all}</button>` +
  list.map(([q, n, c]) => `<button data-q="${q}">${esc(n)} ${c}</button>`).join('') + '</div>';

const idx = path.join(SITE, 'index.html');
let html = fs.readFileSync(idx, 'utf8');
html = writeBetween(html, 'heroes', rail(tabs, cards));
const out = { heroes: H.length };

// 建筑：tools/export_sprites.py 导出的 media/towers/list.json
const twf = path.join(SITE, 'media', 'towers', 'list.json');
if (fs.existsSync(twf)) {
  const T = JSON.parse(fs.readFileSync(twf, 'utf8')).filter(t => t.img);   // 没有新版美术的不放（篝火、融冰塔、弹射伞）
  const cats = [['tower', '塔楼'], ['magic', '魔法'], ['util', '功能'], ['trap', '陷阱'], ['wall', '城墙']];
  const tc = {}; for (const t of T) tc[t.cat] = (tc[t.cat] || 0) + 1;
  T.sort((a, b) => (b.advImg ? 1 : 0) - (a.advImg ? 1 : 0) || cats.findIndex(c => c[0] === a.cat) - cats.findIndex(c => c[0] === b.cat));
  const items = T.map(t => `<figure class="bc" data-q="${t.cat}" data-b="${t.id}" tabindex="0" role="button"><div class="bc-img"><img src="${t.img}${ver(t.img)}" alt="${esc(t.name)}" loading="lazy">${t.advImg ? `<em>→</em><img src="${t.advImg}${ver(t.advImg)}" alt="${esc(t.adv)}" loading="lazy">` : ''}</div><figcaption><b>${esc(t.name)}</b><span>${esc(t.catN)}${t.adv ? ' · 进阶：' + esc(t.adv) : ''}</span></figcaption></figure>`).join('\n');
  html = writeBetween(html, 'towers', rail(tabRow(T.length, cats.filter(c => tc[c[0]]).map(c => [c[0], c[1], tc[c[0]]])), items));
  out.towers = T.length;
}

// 地图：tools/export_maps.py 导出的 media/maps/list.json
const mpf = path.join(SITE, 'media', 'maps', 'list.json');
if (fs.existsSync(mpf)) {
  const P = JSON.parse(fs.readFileSync(mpf, 'utf8'));
  let n = 0; const items = [];
  for (const p of P) for (const m of p.maps) {
    if (!m.img) continue; n++;
    items.push(`<figure class="mc" data-q="t${p.tier}"><img src="${m.img}${ver(m.img)}" alt="${esc(m.name)}" loading="lazy" width="1280" height="720"><figcaption><b>${esc(m.name)}</b><span>${esc(p.page)}</span><i>${esc(m.desc)}</i></figcaption></figure>`);
  }
  html = writeBetween(html, 'maps', rail(tabRow(n, P.filter(p => p.maps.some(m => m.img)).map(p => ['t' + p.tier, p.page.replace('地区', ''), p.maps.filter(m => m.img).length])), items.join('\n')));
  out.maps = n;
}

// 卡牌：tools/export_cards.py 导出的游戏内卡面 media/cards/<id>.webp + list.json（点开看效果）
const cdf = path.join(SITE, 'media', 'cards', 'list.json');
if (fs.existsSync(cdf)) {
  const L = JSON.parse(fs.readFileSync(cdf, 'utf8')), Q = C.cardQ;
  const top = c => c.qs[c.qs.length - 1];
  const grp = c => c.qs.length > 1 ? 'all' : top(c);
  const qn = g => g === 'all' ? '随品质' : (Q[g] || {}).name || g;
  const cnt = {}; for (const c of L) cnt[grp(c)] = (cnt[grp(c)] || 0) + 1;
  const ord = ['myth', 'abyss', 'saint', 'legend', 'epic', 'rare', 'fine', 'common', 'all', 'curse'];
  L.sort((a, b) => ord.indexOf(grp(a)) - ord.indexOf(grp(b)));
  // 定尺寸卡牌：小卡牌图（tools/card_art.py 从卡面截图裁的）+ 品质、种类、卡名、说明（说明太长由样式截到 4 行，点开看全文）
  const bgf = path.join(SITE, 'media', 'cards', 'art', 'bg.json'), BG = fs.existsSync(bgf) ? JSON.parse(fs.readFileSync(bgf, 'utf8')) : {};
  const catN = (C.cardRules && C.cardRules.catName) || {}, kind = c => catN[(C.cardCat || {})[c.id] || 'other'] || '';
  const plain = s => String(s || '').replace(/<[^>]*>/g, '');
  const items = L.map(c => {
    const art = 'media/cards/art/' + c.id + '.webp', tg = [c.qn].concat(c.tags.filter(t => t === '唯一'));
    return `<figure class="cf" data-q="${grp(c)}" data-c="${c.id}" tabindex="0" role="button" style="--qc:${esc(c.color)};--bg:${esc(BG[c.id] || '#2a2030')}"><div class="cf-top"><span class="cf-q">${esc(tg.join(' · '))}</span><span class="cf-k">${esc(c.pk ? c.pk.replace('卡包', '') : kind(c))}</span></div><img class="cf-art" src="${art}${ver(art)}" alt="" loading="lazy" width="84" height="122"><b class="cf-n">${esc(c.name)}</b><p class="cf-d">${esc(plain(c.eff))}</p></figure>`;
  }).join('\n');
  html = writeBetween(html, 'cards', rail(tabRow(L.length, ord.filter(g => cnt[g] >= 5).map(g => [g, qn(g), cnt[g]])), items));
  out.cards = L.length;
}
fs.writeFileSync(idx, html);
console.log(JSON.stringify(out));

const sz = fs.readdirSync(outDir).reduce((s, f) => s + fs.statSync(path.join(outDir, f)).size, 0);
console.log(`heroes ${H.length}（隐藏英雄已排除），立绘 ${(sz / 1024 / 1024).toFixed(1)}MB`, JSON.stringify(counts));
