# -*- coding: utf-8 -*-
"""真机像素级确认：未学是空心圈，学会后是实心。

用 Page.captureScreenshot 的 clip（CSS 坐标）直接截圆圈那一小块，
避免 DOM 坐标与整屏截图之间的系统栏偏移。
"""
import base64
import io
import os
import subprocess
import sys
import time

from PIL import Image

from cdp import WS, first_page

sys.stdout.reconfigure(encoding='utf-8')
ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')
PKG = 'com.beidanci.app'
FAIL = []
PAPER, JADE, INK3 = (246, 240, 226), (47, 106, 82), (140, 130, 116)


def sh(*a):
    p = subprocess.run([ADB] + list(a), capture_output=True, text=True, errors='replace')
    return ((p.stdout or '') + (p.stderr or '')).strip()


def check(name, ok, detail=''):
    print(('  OK   ' if ok else '  FAIL ') + name + (('  -> ' + str(detail)) if detail else ''))
    if not ok:
        FAIL.append(name)


def conn():
    pid = sh('shell', 'pidof', PKG)
    sh('forward', 'tcp:9222', 'localabstract:webview_devtools_remote_' + pid)
    for _ in range(14):
        try:
            ws = WS(first_page()['webSocketDebuggerUrl'])
            ws.call('Runtime.enable')
            return ws
        except Exception:
            time.sleep(1.5)
    raise RuntimeError('no cdp')


def ev(ws, src):
    s = src.strip()
    return ws.evaluate(('(' + s + ')()') if s.startswith('(') else s)


def restart():
    sh('shell', 'am', 'force-stop', PKG)
    time.sleep(0.8)
    sh('shell', 'am', 'start', '-n', PKG + '/.MainActivity')
    time.sleep(4.5)
    return conn()


def rect_of(ws, i):
    return ev(ws, """() => {
        const d = document.querySelectorAll('.wrow')[%d].querySelector('.wq-dot');
        const b = d.getBoundingClientRect();
        const cs = getComputedStyle(d);
        return {x: b.left, y: b.top, s: b.width, on: d.closest('.wquick').classList.contains('on'),
                fill: cs.backgroundColor, ring: cs.borderTopWidth, ringColor: cs.borderTopColor};
    }""" % i)


def grab(ws, r, pad=5.0, scale=6):
    clip = {'x': r['x'] - pad, 'y': r['y'] - pad, 'width': r['s'] + pad * 2,
            'height': r['s'] + pad * 2, 'scale': scale}
    shot = ws.call('Page.captureScreenshot', {'format': 'png', 'clip': clip})
    return Image.open(io.BytesIO(base64.b64decode(shot['data']))).convert('RGB')


def near(c, t, tol=26):
    return all(abs(a - b) <= tol for a, b in zip(c, t))


def lum(c):
    def f(v):
        v /= 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in c)
    return .2126 * r + .7152 * g + .0722 * b


def ratio(a, b):
    l1, l2 = lum(a), lum(b)
    return round((max(l1, l2) + .05) / (min(l1, l2) + .05), 2)


ws = restart()
ev(ws, """() => { window.Store.reset(); window.Store.flush(); return 1; }""")
ws.close()
ws = restart()      # 干净 DOM，避免上一轮 .on 类残留

r0 = rect_of(ws, 0)
check('起始未学且空心', not r0['on'] and r0['fill'] == 'rgba(0, 0, 0, 0)', (r0['on'], r0['fill']))

box = ev(ws, """() => { const b = document.querySelector('.wrow .wquick').getBoundingClientRect();
    return {x: b.left + b.width / 2, y: b.top + b.height / 2}; }""")
for t in ('touchStart', 'touchEnd'):
    ws.call('Input.dispatchTouchEvent', {'type': t,
                                         'touchPoints': [{'x': box['x'], 'y': box['y']}] if t == 'touchStart' else []})
    time.sleep(0.06)
time.sleep(0.8)

on = rect_of(ws, 0)
idle = rect_of(ws, 1)
print('已学行:', on)
print('未学行:', idle)
check('点击后变实心', on['on'] and on['fill'] != 'rgba(0, 0, 0, 0)', on['fill'])
check('圆圈 15 CSS px', abs(on['s'] - 15) < .05, on['s'])
check('圆环约 1.5px（按设备像素取整）', 1.2 <= float(on['ring'][:-2]) <= 1.6, on['ring'])
counts = ev(ws, """() => document.querySelector('.hd-meta .counts').textContent""")
check('进度 +1', counts.startswith('已学 1'), counts)

img_on, img_idle = grab(ws, on), grab(ws, idle)
print('截块尺寸:', img_on.size, img_idle.size)


def stats(im, fill):
    px = im.load()
    w, h = im.size
    cx, cy = w // 2, h // 2
    c = tuple(int(round(sum(px[cx + dx, cy + dy][k] for dx in (-1, 0, 1) for dy in (-1, 0, 1)) / 9))
              for k in range(3))
    n = sum(1 for y in range(h) for x in range(w) if near(px[x, y], fill, 30))
    return c, round(n * 100.0 / (w * h), 1), px[2, 2]


on_c, on_pct, on_corner = stats(img_on, JADE)
idle_c, idle_pct, idle_corner = stats(img_idle, JADE)
print('已学：中心 %s，玉色占 %.1f%%，角落 %s' % (on_c, on_pct, on_corner))
print('未学：中心 %s，玉色占 %.1f%%，角落 %s' % (idle_c, idle_pct, idle_corner))
check('实心：中心是玉色', near(on_c, JADE, 40), on_c)
check('实心：颜色铺开（不是细线）', on_pct >= 20, on_pct)
check('空心：中心是纸色', near(idle_c, PAPER, 18), idle_c)
check('空心：几乎没玉色', idle_pct <= 2, idle_pct)
check('周围纸色底', near(on_corner, PAPER, 20) and near(idle_corner, PAPER, 20), (on_corner, idle_corner))

def profile(im):
    """以裁剪块中心为原点：r_out = 最外圈有色像素半径，内圈/中环的有色占比"""
    px = im.load()
    w, h = im.size
    cx, cy = w / 2, h / 2
    hits = [(x, y) for y in range(h) for x in range(w) if not near(px[x, y], PAPER, 20)]
    if not hits:
        return None
    r_out = max(((x - cx) ** 2 + (y - cy) ** 2) ** .5 for x, y in hits)
    inner = tot_i = band = tot_b = 0
    for y in range(h):
        for x in range(w):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
            if d <= r_out * 0.55:
                tot_i += 1
                inner += 0 if near(px[x, y], PAPER, 20) else 1
            elif d >= r_out * 0.72:
                tot_b += 1
                band += 0 if near(px[x, y], PAPER, 20) else 1
    return {'r_out': round(r_out / (w / 25.0), 2),
            'inner': round(100.0 * inner / max(tot_i, 1), 1),
            'band': round(100.0 * band / max(tot_b, 1), 1)}


pon, pdl = profile(img_on), profile(img_idle)
print('实心剖面:', pon)
print('空心剖面:', pdl)
check('实心：里面是满的', pon['inner'] >= 90, pon['inner'])
check('空心：里面是空的', pdl['inner'] <= 12, pdl['inner'])

# 圆环存在性：中心 3px 内是纸色、3 到 9px 之间有成片有色像素 = 空心圈
def ring_pixels(im):
    px = im.load()
    w, h = im.size
    cx, cy = w / 2, h / 2
    ppc = w / 25.0
    n = 0
    for y in range(h):
        for x in range(w):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5 / ppc
            if 3.0 <= d <= 9.0 and not near(px[x, y], PAPER, 20):
                n += 1
    return n


rh, rh_on = ring_pixels(img_idle), ring_pixels(img_on)
print('空心环上像素:', rh, '| 实心环区:', rh_on)
check('空心有可见圆环', rh >= 200, rh)
check('实心明显更满', rh_on > rh * 1.5, (rh_on, rh))

print('对比度：实心 %.2f:1  圆环 %.2f:1' % (ratio(JADE, PAPER), ratio(INK3, PAPER)))
check('实心 >=3:1', ratio(JADE, PAPER) >= 3.0, ratio(JADE, PAPER))
check('圆环 >=3:1', ratio(INK3, PAPER) >= 3.0, ratio(INK3, PAPER))

img_on.save(r'D:\beidanci\app\dist\_dot_on.png')
img_idle.save(r'D:\beidanci\app\dist\_dot_idle.png')
ws.close()
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
