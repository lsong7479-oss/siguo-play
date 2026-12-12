# 官网标题字体的小子集：python3 tools/make_font.py → media/fonts/title.woff2（要 pip install fonttools brotli）
# 首页标题、按钮、顶栏这些用游戏同款的站酷庆科黄油体（media/fonts/zcool/ 按 unicode-range 切成 93 块，整套约 3MB）。
# 一页要用到的字散在二十多块里，第一次打开要下 1MB 多；这里把首页实际用到的字（下面 PATS 选到的文字）从各块里取出来合成一个小文件。
# 改了首页标题、按钮文字后重跑一次；漏了的字照样能显示（CSS 里排在后面的整套字体会按需补那一块），只是多下一块。
import os, re, io, html
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.merge import Merger

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = os.path.join(SITE, 'media', 'fonts')
PATS = [r'<h1>(.*?)</h1>', r'<h2>(.*?)</h2>', r'class="tag">(.*?)<', r'class="kicker">(.*?)<', r'<h3>(.*?)</h3>',
        r'class="who">(.*?)<', r'<b>([^<]*)</b><span>', r'class="btn[^"]*"[^>]*>([^<]*)<', r'<a href="#\w+">([^<]+)</a>',
        r'role="tab">(.*?)<', r'class="nav-sch"[^>]*>.*?<span>(.*?)</span>', r'class="link"[^>]*>(.*?)<', r'class="brand"[^>]*>.*?<span>(.*?)</span>']
s = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
chars = set(html.unescape(''.join(''.join(re.findall(p, s, re.S)) for p in PATS)))
chars |= set('0123456789+·，、：；！？（）「」……—→↑▶ ') | set('已复制正式版测试版更新读取中失败')
chars = {c for c in chars if not c.isspace() or c == ' '}
css = open(os.path.join(FD, 'fonts.css'), encoding='utf-8').read()
blocks = re.findall(r"src: url\((zcool/[^)]+)\).*?unicode-range: ([^;]+);", css, re.S)

def covers(r, o):
    for p in r.split(','):
        a, _, b = p.strip()[2:].partition('-')
        if int(a, 16) <= o <= int(b or a, 16): return True
    return False

parts, got = [], set()
for f, r in blocks:
    want = [c for c in chars if covers(r, ord(c))]
    if not want: continue
    ft = TTFont(os.path.join(FD, f))
    opt = subset.Options(); opt.layout_features = []; opt.notdef_outline = True; opt.name_IDs = ['*']
    sub = subset.Subsetter(opt); sub.populate(unicodes=[ord(c) for c in want]); sub.subset(ft)
    ft.flavor = None; b = io.BytesIO(); ft.save(b); b.seek(0); parts.append(b)
    got |= set(want)
m = Merger().merge(parts)
m.flavor = 'woff2'
out = os.path.join(FD, 'title.woff2'); m.save(out)
cp = sorted(ord(c) for c in got)
rng = ','.join('U+%x' % c for c in cp)
open(os.path.join(FD, 'title.css'), 'w', encoding='utf-8').write(
    "/* tools/make_font.py 生成：首页标题字的小子集（站酷庆科黄油体，SIL OFL），别手改 */\n"
    "@font-face{font-family:'SiguoTitle';font-style:normal;font-display:swap;font-weight:400;src:url(title.woff2) format('woff2');unicode-range:%s;}\n" % rng)
print('chars', len(got), 'missing', ''.join(sorted(chars - got)), 'size', os.path.getsize(out) // 1024, 'KB')
