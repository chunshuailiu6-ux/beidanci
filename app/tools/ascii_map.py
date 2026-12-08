# -*- coding: utf-8 -*-
"""把截图降采样成字符图，便于无图像输入时判断排版"""
import sys

from PIL import Image

RAMP = ' .:-=+*#%@'


def ascii_map(path, cols=44):
    im = Image.open(path).convert('L')
    w, h = im.size
    rows = max(1, int(cols * h / w * 0.5))
    small = im.resize((cols, rows), Image.LANCZOS)
    px = small.load()
    for y in range(rows):
        line = ''
        for x in range(cols):
            v = px[x, y]
            line += RAMP[min(len(RAMP) - 1, (255 - v) * len(RAMP) // 256)]
        print('%2d|%s|' % (y, line))


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print('===', p)
        ascii_map(p)
