# 官网的像素边框图（border-image 九宫格用）：python3 tools/make_ui.py → media/ui/*.png
# 每张 12×12 格、一格 2 像素（24×24），CSS 里 border-image 切 8px、边宽 8px，原样不缩放，边角是台阶形的像素圆角
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'media', 'ui')
N, U = 12, 2

def hx(c):
    c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)

# 名字: (外描边, 边框亮面(上左), 边框暗面(下右), 内阴影, 填充, 顶部高光)
STYLES = {
    'panel': ('#07050a', '#6a5236', '#4a3826', '#140e16', '#1c1520', '#2a2030'),
    'stone': ('#07050a', '#8a7454', '#5a4632', '#1a1420', '#2a2130', '#3a2e3c'),
    'stoneh': ('#07050a', '#d8b464', '#a0803e', '#1a1420', '#342838', '#4a3a48'),
    'gold': ('#2a1a08', '#fff0b4', '#a8781e', '#c89a3c', '#e4b850', '#f2d27a'),
    'goldh': ('#2a1a08', '#ffffff', '#c08c26', '#dcae48', '#f2c95e', '#ffe39a'),
    'soul': ('#06100a', '#9ef07a', '#3e8a3a', '#0e1a10', '#16241a', '#22382a'),
    'blood': ('#0a0405', '#d8545a', '#7a2228', '#1a0c10', '#2a1418', '#3a1c22'),
}

def make(name, out, hi, lo, shade, fill, top):
    im = Image.new('RGBA', (N * U, N * U), (0, 0, 0, 0))
    px = im.load()
    for y in range(N):
        for x in range(N):
            dx, dy = min(x, N - 1 - x), min(y, N - 1 - y)
            if dx == 0 and dy == 0: continue                      # 角上挖掉一格：台阶圆角
            if dx == 0 or dy == 0 or (dx == 1 and dy == 1): c = out
            elif dx == 1 or dy == 1:                               # 边框：上、左亮，下、右暗
                c = lo if (x == N - 2 or y == N - 2) else hi
            elif dx == 2 or dy == 2:
                c = top if (y == 2 and 2 < x < N - 3) else shade
            else: c = fill
            for j in range(U):
                for i in range(U): px[x * U + i, y * U + j] = hx(c)
    im.save(os.path.join(OUT, name + '.png'), optimize=True)

os.makedirs(OUT, exist_ok=True)
for k, v in STYLES.items(): make(k, *v)
print('ok', sorted(os.listdir(OUT)))
