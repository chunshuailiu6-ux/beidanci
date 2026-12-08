# -*- coding: utf-8 -*-
"""用 debug 包生成预览图（截图只含 WebView，无车机黑边）"""
import base64
import json
import os
import subprocess
import time

from cdp import WS, first_page

ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
OUT = os.path.abspath(OUT)
os.makedirs(OUT, exist_ok=True)


def sh(*a):
    p = subprocess.run([ADB] + list(a), capture_output=True, text=True, errors='replace')
    return ((p.stdout or '') + (p.stderr or '')).strip()


def conn():
    pid = sh('shell', 'pidof', 'com.beidanci.app')
    sh('forward', 'tcp:9222', 'localabstract:webview_devtools_remote_' + pid)
    for _ in range(12):
        try:
            ws = WS(first_page()['webSocketDebuggerUrl'])
            ws.call('Runtime.enable')
            return ws
        except Exception:
            time.sleep(1.5)
    raise RuntimeError('no cdp')


def ev(ws, src, wait=0):
    s = src.strip()
    v = ws.evaluate(('(' + s + ')()') if s.startswith('(') else s)
    if wait:
        time.sleep(wait)
    return v


def shot(ws, name):
    r = ws.call('Page.captureScreenshot', {'format': 'png'})
    p = os.path.join(OUT, name)
    with open(p, 'wb') as f:
        f.write(base64.b64decode(r['data']))
    print('  ->', name, os.path.getsize(p), 'B')
    return p


def launch():
    sh('shell', 'am', 'force-stop', 'com.beidanci.app')
    time.sleep(0.8)
    sh('shell', 'am', 'start', '-n', 'com.beidanci.app/.MainActivity')
    time.sleep(4.5)


launch()
ws = conn()

print('准备演示数据…')
ev(ws, """() => {
    const S = window.Store, D = window.Dict;
    S.reset(); S.set({theme: 'light', perPage: 20});
    // 找一个有词源的词，做展开样例
    window.__demo = {};
    const b1 = S.books()[0].id, b2 = S.books()[1].id;
    // 必考词 Unit 1 前 20 个词里挑几个收藏
    const rows = [...document.querySelectorAll('.wrow')].map(r => +r.dataset.idx);
    S.addFav(rows[0], b1); S.addFav(rows[0], b2);   // 两个本 → 次数 2
    S.addFav(rows[3], b1);
    S.addFav(rows[5], b1);
    S.addFav(rows[7], b2);
    S.review(rows[0], 2); S.review(rows[3], 1); S.review(rows[5], 0);
    const nb = S.createBook('写作替换词');
    S.addFav(rows[9], nb.id); S.addFav(rows[11], nb.id); S.addFav(rows[13], nb.id);
    S.flush();
    return S.books().map(b => b.name + ':' + S.bookWords(b.id).length);
}""")
print('   ', ev(ws, """() => { location.reload(); return 1; }""") if False else '')
time.sleep(0.3)
try:
    ev(ws, """() => { location.reload(); return 1; }""")
except Exception:
    pass
time.sleep(3)
ws.close()
ws = conn()

print('截图…')
ev(ws, """() => { document.querySelector('.tab[data-tab="study"]').click(); return 1; }""", wait=0.9)
shot(ws, 'preview-01-list.png')

ev(ws, """() => {
    const rows = [...document.querySelectorAll('.wrow')];
    const row = rows.find(r => r.querySelector('.wstar .cnt') && r.querySelector('.wstar .cnt').textContent === '2') || rows[0];
    row.querySelector('.wmain').click();
    return 1;
}""", wait=1.0)
shot(ws, 'preview-02-detail.png')

ev(ws, """() => { document.querySelector('.tab[data-tab="books"]').click(); return 1; }""", wait=0.9)
shot(ws, 'preview-03-books.png')

ev(ws, """() => {
    document.querySelectorAll('.bcard')[2].click();
    return 1;
}""", wait=0.9)
shot(ws, 'preview-04-book.png')

ev(ws, """() => {
    document.querySelector('.tab[data-tab="me"]').click();
    document.querySelector('[data-act="set-theme"][data-v="dark"]').click();
    document.querySelector('.tab[data-tab="study"]').click();
    return 1;
}""", wait=1.6)
shot(ws, 'preview-05-dark.png')

ev(ws, """() => {
    document.querySelector('.tab[data-tab="me"]').click();
    document.querySelector('[data-act="set-theme"][data-v="light"]').click();
    return 1;
}""", wait=1.2)

print('尺寸检查:')
from PIL import Image
for f in sorted(os.listdir(OUT)):
    if f.startswith('preview'):
        im = Image.open(os.path.join(OUT, f))
        print('   ', f, im.size)
ws.close()
