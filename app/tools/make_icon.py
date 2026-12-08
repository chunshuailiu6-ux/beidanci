# -*- coding: utf-8 -*-
"""生成启动图标：宣纸底 + 朱砂印章「红」"""
import os
from PIL import Image, ImageDraw, ImageFont

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'android', 'app', 'src', 'main', 'res')
FONT = r'C:\Windows\Fonts\msyh.ttc'
PAPER = (246, 240, 226, 255)
SEAL = (178, 58, 38, 255)


def seal_art(size):
    """只在透明画布上画红色印章方块 + 红字，用于 adaptive foreground"""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    box = size * 0.46
    x0 = (size - box) / 2
    r = box * 0.17
    d.rounded_rectangle([x0, x0, x0 + box, x0 + box], radius=r, fill=SEAL)
    # 内框细线
    pad = box * 0.10
    d.rounded_rectangle([x0 + pad, x0 + pad, x0 + box - pad, x0 + box - pad],
                        radius=r * 0.62, outline=PAPER, width=max(1, int(size * 0.006)))
    font = ImageFont.truetype(FONT, int(box * 0.56))
    ch = '红'
    bb = d.textbbox((0, 0), ch, font=font)
    d.text((x0 + (box - (bb[2] - bb[0])) / 2 - bb[0],
            x0 + (box - (bb[3] - bb[1])) / 2 - bb[1]), ch, font=font, fill=PAPER)
    return img


def full_icon(size):
    img = Image.new('RGBA', (size, size), PAPER)
    d = ImageDraw.Draw(img)
    # 极细的纸边
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=size * 0.22,
                        outline=(227, 216, 194, 255), width=max(1, int(size * 0.008)))
    img.alpha_composite(seal_art(size))
    return img


def main():
    dens = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
    for name, k in dens.items():
        d = os.path.join(RES, 'mipmap-' + name)
        os.makedirs(d, exist_ok=True)
        full_icon(int(48 * k)).save(os.path.join(d, 'ic_launcher.png'))
        seal_art(int(108 * k)).save(os.path.join(d, 'ic_launcher_foreground.png'))
    store = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icon-512.png')
    full_icon(512).save(store)
    print('icons written ->', RES)
    print('store icon ->', os.path.abspath(store))


if __name__ == '__main__':
    main()
