#!/usr/bin/env python3
# 官网卡牌图廊：从 tools/export_cards.py 截的整张卡面（media/cards/<id>.webp）里裁出左边的小卡牌图，写 media/cards/art/<id>.webp
# 卡面截图的高度随说明文字长短变（300～564），图廊改成网页自己排版的定尺寸卡牌（名字、品质、说明都是文字），只用这张小图
# 用法：python3 tools/card_art.py；导完再跑 node tools/build_gallery.js（重新截了卡面也要再跑一次）
import glob, json, os
from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CD = os.path.join(SITE, 'media', 'cards'); OD = os.path.join(CD, 'art')
CW, CH = 168, 244   # 裁出来的大小（截图是 2 倍像素：页面上 84 × 122）


def art(f):
    im = Image.open(f).convert('RGB'); w, h = im.size; px = im.load(); bg = px[300, h - 12]
    x0 = y0 = 10 ** 9; x1 = y1 = -1
    for y in range(10, h - 10):
        for x in range(12, 186):   # 小卡牌在左边一栏，右边是卡名和说明
            p = px[x, y]
            if abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]) > 60:
                x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
    cx, cy = (x0 + x1 + 1) // 2, (y0 + y1 + 1) // 2
    L, T = cx - CW // 2, cy - CH // 2
    out = Image.new('RGB', (CW, CH), bg); out.paste(im.crop((max(0, L), max(0, T), min(w, L + CW), min(h, T + CH))), (max(0, -L), max(0, -T)))
    return out, '#%02x%02x%02x' % bg


def main():
    os.makedirs(OD, exist_ok=True); bgs = {}
    for f in sorted(glob.glob(os.path.join(CD, '*.webp'))):
        n = os.path.splitext(os.path.basename(f))[0]; im, bg = art(f)
        im.save(os.path.join(OD, n + '.webp'), 'WEBP', quality=82, method=6); bgs[n] = bg
    json.dump(bgs, open(os.path.join(OD, 'bg.json'), 'w'), indent=0, sort_keys=True)
    print('卡牌小图', len(bgs), '张')


if __name__ == '__main__':
    main()
