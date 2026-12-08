# -*- coding: utf-8 -*-
"""真机：删单词本只丢收藏关系，进度不动；撤销按钮能真的点到"""
import json
import os
import subprocess
import sys
import time

from cdp import WS, first_page

sys.stdout.reconfigure(encoding='utf-8')
ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')
PKG = 'com.beidanci.app'
FAIL = []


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


def ev(ws, src, wait=0):
    s = src.strip()
    v = ws.evaluate('(' + s + ')()' if s.startswith('(') else s)
    if wait:
        time.sleep(wait)
    return v


def tap(ws, sel):
    """真触摸点一下选择器命中的元素"""
    box = ev(ws, """() => {
        const e = document.querySelector(%s);
        if (!e) return null;
        const r = e.getBoundingClientRect();
        return {x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height};
    }""" % json.dumps(sel))
    if not box:
        return None
    for t in ('touchStart', 'touchEnd'):
        ws.call('Input.dispatchTouchEvent', {
            'type': t,
            'touchPoints': [{'x': box['x'], 'y': box['y']}] if t == 'touchStart' else []
        })
        time.sleep(0.06)
    return box


SNAP = """() => {
    const s = window.Store.s();
    return {books: s.books.map(b => b.name), rev: Object.keys(s.rev).length,
            times: window.Store.favTotal()};
}"""

sh('shell', 'am', 'force-stop', PKG)
time.sleep(0.8)
sh('shell', 'am', 'start', '-n', PKG + '/.MainActivity')
time.sleep(4.5)
ws = conn()

ev(ws, """() => {
    const S = window.Store, D = window.Dict;
    S.reset();
    const ids = D.wordsInUnit(D.unitsOfGroup(0)[0].ui).slice(0, 3).map(w => w[0]);
    window.__ids = ids;
    S.review(ids[0], 2); S.review(ids[1], 2); S.review(ids[2], 1);
    S.addFav(ids[0], 'b1');
    S.addFav(ids[1], 'b1'); S.addFav(ids[1], 'b2');
    S.addFav(ids[2], 'b2');
    S.flush();
    return S.books().map(b => b.name + ':' + S.bookWords(b.id).length);
}""")
before = ev(ws, SNAP)
print('初始:', json.dumps(before, ensure_ascii=False))
check('初始 3 词进度 / 4 次收藏', before['rev'] == 3 and before['times'] == 4, before)

tap(ws, '.tab[data-tab="books"]')
time.sleep(0.9)
tap(ws, '[data-act="open-book"][data-book="b1"]')
time.sleep(0.9)
tap(ws, '[data-act="book-menu"][data-book="b1"]')
time.sleep(0.7)
tap(ws, '[data-act="del-book"]')
time.sleep(1.0)
dlg = ev(ws, """() => (document.querySelector('.sheet') || {}).innerText || ''""") or ''
print('确认框:', dlg.replace('\n', ' | ')[:160])
check('确认框写明影响范围', '只在这个本里' in dlg and '学习进度不受影响' in dlg, dlg[:80])
tap(ws, '[data-act="prompt-ok"]')
time.sleep(1.2)
gone = ev(ws, SNAP)
print('删除后:', json.dumps(gone, ensure_ascii=False))
check('本子删掉', gone['books'] == ['难词'], gone['books'])
check('进度一条没少', gone['rev'] == 3, gone['rev'])
check('收藏次数 4 → 2', gone['times'] == 2, gone['times'])

box = tap(ws, '[data-act="toast-undo"]')
print('撤销按钮尺寸:', box)
check('撤销按钮可点', bool(box), box)
if box:
    check('按钮高 ≥ 30px', box['h'] >= 30, box['h'])
    check('按钮在屏幕内', 0 < box['y'] < 519, box['y'])
time.sleep(1.2)
back = ev(ws, SNAP)
print('撤销后:', json.dumps(back, ensure_ascii=False))
check('本子回来了', back['books'] == ['生词本', '难词'], back['books'])
check('收藏次数回到 4', back['times'] == 4, back['times'])
check('进度仍然 3', back['rev'] == 3, back['rev'])

ev(ws, """() => { document.querySelector('.tab[data-tab="study"]').click(); window.Store.flush(); return 1; }""")
time.sleep(1.2)
ws.close()
sh('shell', 'am', 'force-stop', PKG)
time.sleep(1.0)
sh('shell', 'am', 'start', '-n', PKG + '/.MainActivity')
time.sleep(4.5)
ws = conn()
cold = ev(ws, SNAP)
check('冷启动后仍是恢复状态', cold['books'] == ['生词本', '难词'] and cold['times'] == 4, cold)
ws.close()
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
