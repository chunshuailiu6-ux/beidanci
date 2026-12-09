# -*- coding: utf-8 -*-
"""真机像素级确认：未学是空心圈，学会后是实心。

用 Page.captureScreenshot 的 clip（CSS 坐标）直接截圆圈那一小块，
避免 DOM 坐标与整屏截图之间的系统栏偏移。
"""
import base64
import io
import os
import subprocess
import re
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
    # 按下时 CSS 有个 scale(.78) 的按压反馈，等它回到 1 再量，否则量到 11.7px
    for _ in range(20):
        r = ev(ws, """() => {
            const d = document.querySelectorAll('.wrow')[%d].querySelector('.wq-dot');
            const b = d.getBoundingClientRect();
            const cs = getComputedStyle(d);
            return {x: b.left, y: b.top, s: b.width, on: d.classList.contains('on'),
                    fill: cs.backgroundColor, ring: cs.borderTopWidth, ringColor: cs.borderTopColor,
                    tf: cs.transform};
        }""" % i)
        if r['tf'] in ('none', 'matrix(1, 0, 0, 1, 0, 0)') or r['s'] > 14.5:
            return r
        time.sleep(0.15)
    return r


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
check('起始未标且空心', not r0['on'] and r0['fill'] == 'rgba(0, 0, 0, 0)', (r0['on'], r0['fill']))
c0 = ev(ws, """() => document.querySelector('.hd-meta .counts').textContent""")
start_total = int(re.search(r'/\s*(\d+)', c0).group(1))
start_learned = int(re.search(r'已学\s*(\d+)', c0).group(1))
check('起始全已学', start_learned == start_total, c0)

box = ev(ws, """() => { const b = document.querySelector('.wrow .wmain').getBoundingClientRect();
    return {x: b.left + b.width / 2, y: b.top + b.height / 2}; }""")
for t in ('touchStart', 'touchEnd'):
    ws.call('Input.dispatchTouchEvent', {'type': t,
                                         'touchPoints': [{'x': box['x'], 'y': box['y']}] if t == 'touchStart' else []})
    time.sleep(0.06)
time.sleep(0.8)

on = rect_of(ws, 0)
idle = rect_of(ws, 1)
print('标了生词的行:', on)
print('没标的行:', idle)
check('点击后变实心', on['on'] and on['fill'] != 'rgba(0, 0, 0, 0)', on['fill'])
check('圆圈 15 CSS px', abs(on['s'] - 15) < .05, on['s'])
check('圆环约 1.5px（按设备像素取整）', 1.2 <= float(on['ring'][:-2]) <= 1.6, on['ring'])
counts = ev(ws, """() => document.querySelector('.hd-meta .counts').textContent""")
check('已学 −1', int(re.search(r'已学\s*(\d+)', counts).group(1)) == start_learned - 1, counts)

img_on, img_idle = grab(ws, on), grab(ws, idle)
print('截块尺寸:', img_on.size, img_idle.size)


def analyze(im):
    """按「墨色像素的质心」定位圆圈，避开截图裁剪的几像素偏移和邻居干扰"""
    px = im.load()
    w, h = im.size
    ppc = w / 25.0                      # 图像像素 / CSS px
    gx, gy = w / 2, h / 2
    ink = [(x, y) for y in range(h) for x in range(w)
           if sum(abs(a - b) for a, b in zip(px[x, y], PAPER)) > 60
           and ((x - gx) ** 2 + (y - gy) ** 2) ** .5 <= 10 * ppc]
    if not ink:
        return None
    mx = sum(p[0] for p in ink) / len(ink)
    my = sum(p[1] for p in ink) / len(ink)
    r_dot = max(((x - mx) ** 2 + (y - my) ** 2) ** .5 for x, y in ink)
    r_nom = 7.5 * ppc          # 设计值：15px 圆的半径（像素）

    def pct(lo, hi):
        """lo/hi 用「设计半径」的比例，避免个别边缘像素把 r_dot 撑大后判定跑偏"""
        n = t = 0
        for y in range(h):
            for x in range(w):
                d = ((x - mx) ** 2 + (y - my) ** 2) ** .5
                if lo * r_nom <= d <= hi * r_nom:
                    t += 1
                    n += 0 if near(px[x, y], PAPER, 20) else 1
        return round(100.0 * n / max(t, 1), 1)

    cx, cy = int(round(mx)), int(round(my))
    center = tuple(int(round(sum(px[cx + dx, cy + dy][k] for dx in (-1, 0, 1) for dy in (-1, 0, 1)) / 9))
                   for k in range(3))
    jade_n = sum(1 for y in range(h) for x in range(w)
                 if near(px[x, y], JADE, 30) and ((x - mx) ** 2 + (y - my) ** 2) ** .5 <= r_nom)
    # 角度覆盖：从圆心朝 36 个方向往外扫，能扫到墨色 → 该方向有环
    covered = 0
    for a in range(36):
        th = a * 3.14159265 / 18
        for step in range(8, 45):
            d = step * 0.25 * ppc
            x = int(round(mx + d * __import__('math').cos(th)))
            y = int(round(my + d * __import__('math').sin(th)))
            if 0 <= x < w and 0 <= y < h and not near(px[x, y], PAPER, 20):
                covered += 1
                break
    return {'center': center, 'r_css': round(r_dot / ppc, 2), 'offset': round(((mx - gx) ** 2 + (my - gy) ** 2) ** .5, 1),
            'inner': pct(0.0, 0.42), 'angles': covered,
            'jade': round(100.0 * jade_n / max(3.1416 * r_nom * r_nom, 1), 1)}


a_on, a_idle = analyze(img_on), analyze(img_idle)
print('实心:', a_on)
print('空心:', a_idle)
check('圆圈直径约 15px', 7.0 <= a_on['r_css'] <= 8.0 and 7.0 <= a_idle['r_css'] <= 8.0,
      (a_on['r_css'], a_idle['r_css']))
check('实心：圆心是玉色', near(a_on['center'], JADE, 40), a_on['center'])
check('实心：里面是满的', a_on['inner'] >= 95, a_on['inner'])
check('空心：圆心是纸色（中间空的）', near(a_idle['center'], PAPER, 18), a_idle['center'])
check('空心：里面是空的', a_idle['inner'] <= 10, a_idle['inner'])
check('空心：边缘一圈都在（36 个方向）', a_idle['angles'] >= 33, a_idle['angles'])
check('空心：几乎没玉色', a_idle['jade'] <= 3, a_idle['jade'])
check('实心：玉色铺满', a_on['jade'] >= 90, a_on['jade'])
on_corner = img_on.load()[2, 2]
idle_corner = img_idle.load()[2, 2]
check('周围纸色底', near(on_corner, PAPER, 20) and near(idle_corner, PAPER, 20), (on_corner, idle_corner))

print('对比度：实心 %.2f:1  圆环 %.2f:1' % (ratio(JADE, PAPER), ratio(INK3, PAPER)))
check('实心 >=3:1', ratio(JADE, PAPER) >= 3.0, ratio(JADE, PAPER))
check('圆环 >=3:1', ratio(INK3, PAPER) >= 3.0, ratio(INK3, PAPER))

img_on.save(r'D:\beidanci\app\dist\_dot_on.png')
img_idle.save(r'D:\beidanci\app\dist\_dot_idle.png')
ws.close()
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
