# -*- coding: utf-8 -*-
"""真机确认：板块只剩 4 个、补充词单元可进入、标题不错位"""
import json
import os
import subprocess
import sys
import time

from cdp import WS, first_page

sys.stdout.reconfigure(encoding='utf-8')
ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')
FAIL = []


def sh(*a):
    p = subprocess.run([ADB] + list(a), capture_output=True, text=True, errors='replace')
    return ((p.stdout or '') + (p.stderr or '')).strip()


def check(name, ok, detail=''):
    print(('  OK   ' if ok else '  FAIL ') + name + (('  -> ' + str(detail)) if detail else ''))
    if not ok:
        FAIL.append(name)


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


sh('shell', 'am', 'force-stop', 'com.beidanci.app')
time.sleep(0.8)
sh('shell', 'am', 'start', '-n', 'com.beidanci.app/.MainActivity')
time.sleep(5)
ws = conn()


def ev(src, wait=0):
    s = src.strip()
    v = ws.evaluate(('(' + s + ')()') if s.startswith('(') else s)
    if wait:
        time.sleep(wait)
    return v


ev("""() => { window.Store.reset(); window.Store.flush(); return 1; }""")
time.sleep(0.4)
try:
    ev("""() => { location.reload(); return 1; }""")
except Exception:
    pass
time.sleep(3)
ws.close()
ws = conn()

ev("""() => { document.querySelector('.pill').click(); return 1; }""", 0.6)
chips = ev("""() => [...document.querySelectorAll('.unitlist')[0].querySelectorAll('.uchip')].map(c => c.textContent.trim())""")
print('板块:', chips)
check('真机无「未标注」', not any('未标注' in c for c in chips), chips)
check('板块数 = 4', len(chips) == 4, len(chips))

# 基础词 → 最后一个单元（补充词）
ev("""() => { const cs=[...document.querySelectorAll('.unitlist')[0].querySelectorAll('.uchip')];
    const t=cs.find(c=>c.textContent.indexOf('基础词')===0); t.click(); return 1; }""", 0.6)
units = ev("""() => [...document.querySelectorAll('.unitlist')[1].querySelectorAll('.uchip')].map(c => c.textContent.trim())""")
print('基础词单元尾部:', units[-3:])
check('补充词是最后一个单元', units and units[-1].startswith('补充词'), units[-1:])

ev("""() => { const us=[...document.querySelectorAll('.unitlist')[1].querySelectorAll('.uchip')];
    us[us.length-1].click(); return 1; }""", 0.8)
st = ev("""() => ({
    h1: document.querySelector('.hd-title h1').textContent,
    pill: document.querySelector('.pill').textContent.trim(),
    rows: document.querySelectorAll('.wrow').length,
    first: document.querySelector('.wrow .wh') ? document.querySelector('.wrow .wh').textContent : null,
    pager: document.querySelector('.pgnum') ? document.querySelector('.pgnum').textContent : null,
    gutter: document.querySelector('.widx') ? document.querySelector('.widx').textContent : null
})""")
print('补充词页:', json.dumps(st, ensure_ascii=False))
check('标题是基础词', st['h1'] == '基础词', st['h1'])
check('单元名是补充词', st['pill'] == '补充词', st['pill'])
check('能看到词（snap 开头）', st['rows'] > 0 and st['first'] == 'snap', st['first'])

# 超纲词标题不应再显示成「未标注」
ev("""() => { document.querySelector('.pill').click(); return 1; }""", 0.5)
ev("""() => { const cs=[...document.querySelectorAll('.unitlist')[0].querySelectorAll('.uchip')];
    const t=cs.find(c=>c.textContent.indexOf('超纲词')===0); t.click(); return 1; }""", 0.5)
ev("""() => { const us=[...document.querySelectorAll('.unitlist')[1].querySelectorAll('.uchip')];
    if (us[0]) us[0].click(); return 1; }""", 0.8)
o = ev("""() => ({h1: document.querySelector('.hd-title h1').textContent,
                pill: document.querySelector('.pill').textContent.trim(),
                rows: document.querySelectorAll('.wrow').length})""")
print('超纲词:', json.dumps(o, ensure_ascii=False))
check('超纲词标题正确', o['h1'] == '超纲词', o['h1'])
check('超纲词有词', o['rows'] > 0, o)

ws.close()
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
