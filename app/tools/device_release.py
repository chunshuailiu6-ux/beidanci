# -*- coding: utf-8 -*-
"""正式包（release，没有调试口）冒烟：用 adb 真点击 + 截图数像素

正式包关了 WebView 调试，所以只能靠屏幕像素判断：
点一下列表里某一行 → 玉色像素变多（圆圈变实心 + 进度条前进）；再点返回。
"""
import io
import os
import subprocess
import sys
import time

from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')
PKG = 'com.beidanci.app'
JADE = (47, 106, 82)
PAPER = (246, 240, 226)
FAIL = []


def sh(*a):
    p = subprocess.run([ADB] + list(a), capture_output=True, text=True, errors='replace')
    return ((p.stdout or '') + (p.stderr or '')).strip()


def check(name, ok, detail=''):
    print(('  OK   ' if ok else '  FAIL ') + name + (('  -> ' + str(detail)) if detail else ''))
    if not ok:
        FAIL.append(name)


def shot():
    # Windows 下 exec-out 会把 PNG 的 \n 变成 \r\n，所以先落到设备上再 pull
    tmp = '/data/local/tmp/_shot.png'
    local = os.path.join(os.environ['TEMP'], '_beidanci_shot.png')
    sh('shell', 'screencap', '-p', tmp)
    sh('pull', tmp, local)
    return Image.open(local).convert('RGB')


def near(c, t, tol=26):
    return all(abs(a - b) <= tol for a, b in zip(c, t))


def jade_count(im, y0, y1):
    px = im.load()
    w, h = im.size
    n = 0
    for y in range(y0, min(y1, h)):
        for x in range(w):
            if near(px[x, y], JADE, 26):
                n += 1
    return n


sh('shell', 'am', 'force-stop', PKG)
time.sleep(1)
sh('shell', 'am', 'start', '-n', PKG + '/.MainActivity')
time.sleep(6)

im0 = shot()
w, h = im0.size
print('屏幕:', im0.size)
base = jade_count(im0, 0, h)
print('初始玉色像素:', base)

# 点列表左侧（避开右下角「展开」和右侧星标），一定是某一行
x, y = int(w * 0.30), int(h * 0.34)
sh('shell', 'input', 'tap', str(x), str(y))
time.sleep(1.2)
im1 = shot()
after = jade_count(im1, 0, h)
print('点一行后玉色像素:', after, '（x=%d y=%d）' % (x, y))
check('真机点击后有反馈（圆圈变实心 + 进度条）', after > base + 1500, (base, after))

# 再点一下撤销
sh('shell', 'input', 'tap', str(x), str(y))
time.sleep(1.2)
im2 = shot()
back = jade_count(im2, 0, h)
print('再点一下玉色像素:', back)
check('再点撤销回原样', abs(back - base) < 1500, (base, back))

# 点右下角「展开」位置：看是否出现详情（版面结构变化 → 纸色/墨色分布变化）
row_y = int(h * 0.34)
sh('shell', 'input', 'tap', str(int(w * 0.955)), str(row_y + int(h * 0.03)))
time.sleep(1.2)
im3 = shot()
diff = sum(1 for yy in range(0, h, 8) for xx in range(0, w, 8)
           if not near(im3.getpixel((xx, yy)), im2.getpixel((xx, yy)), 12))
print('点右下角后变化的采样点:', diff)
check('点右下角有版式变化（展开/收起）', diff > 200, diff)

im1.save(r'D:\beidanci\app\dist\_release_state.png')
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
