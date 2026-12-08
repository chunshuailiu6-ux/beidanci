# -*- coding: utf-8 -*-
"""真机：列表页一键「学会」是否可用、进度条是否即时更新"""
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
    for _ in range(14):
        try:
            ws = WS(first_page()['webSocketDebuggerUrl'])
            ws.call('Runtime.enable')
            return ws
        except Exception:
            time.sleep(1.5)
    raise RuntimeError('no cdp')


sh('shell', 'am', 'force-stop', 'com.beidanci.app')
time.sleep(1)
sh('shell', 'am', 'start', '-n', 'com.beidanci.app/.MainActivity')
time.sleep(5)
ws = conn()


def ev(src, wait=0):
    s = src.strip()
    v = ws.evaluate(('(' + s + ')()') if s.startswith('(') else s)
    if wait:
        time.sleep(wait)
    return v


ev("""() => { window.Store.reset(); window.Store.flush(); return 1; }""", 0.5)
try:
    ev("""() => { location.reload(); return 1; }""")
except Exception:
    pass
time.sleep(3)
ws.close()
ws = conn()

state = ev("""() => ({
    learned: document.querySelector('.hd-meta .counts b').textContent,
    counts: document.querySelector('.hd-meta .counts').textContent.trim(),
    bar: document.querySelector('.hd-meta .bar > i').style.width,
    quick: document.querySelectorAll('.wquick').length,
    rows: document.querySelectorAll('.wrow').length,
    vw: innerWidth, docW: document.documentElement.scrollWidth,
    qw: Math.round(document.querySelector('.wquick').getBoundingClientRect().width),
    qh: Math.round(document.querySelector('.wquick').getBoundingClientRect().height)
})""")
print('初始:', json.dumps(state, ensure_ascii=False))
check('每行都有按钮', state['quick'] == state['rows'], (state['quick'], state['rows']))
check('按钮尺寸可点', state['qw'] >= 28 and state['qh'] >= 32, (state['qw'], state['qh']))
check('无横向溢出', state['docW'] <= state['vw'] + 1, (state['docW'], state['vw']))

# 用真实点击（不是 JS click），走触摸命中测试
box = ev("""() => { const r = document.querySelector('.wquick').getBoundingClientRect();
    return {x: r.left + r.width/2, y: r.top + r.height/2}; }""")
ws.call('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': box['x'], 'y': box['y']}]})
time.sleep(0.05)
ws.call('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
time.sleep(0.7)

after = ev("""() => ({
    learned: document.querySelector('.hd-meta .counts b').textContent,
    counts: document.querySelector('.hd-meta .counts').textContent.trim(),
    bar: document.querySelector('.hd-meta .bar > i').style.width,
    barPx: Math.round(document.querySelector('.hd-meta .bar > i').getBoundingClientRect().width),
    quickOn: document.querySelector('.wquick').classList.contains('on'),
    open: document.querySelector('.wrow').classList.contains('open'),
    done: document.querySelector('.wrow').classList.contains('done'),
    rev: JSON.stringify(window.Store.revOf(+document.querySelector('.wrow').dataset.idx)),
    toast: (document.querySelector('.toast') || {}).textContent || null
})""")
print('点一下:', json.dumps(after, ensure_ascii=False))
check('触摸命中按钮', after['quickOn'], after['quickOn'])
check('没有展开', not after['open'], after['open'])
check('进度数字热更新', after['learned'] == str(int(state['learned']) + 1), after['counts'])
check('进度条热更新', after['barPx'] > 0 and after['bar'] != state['bar'], (after['bar'], after['barPx']))
check('记录已写入', '"s":2' in (after['rev'] or ''), after['rev'])

# 再点一次撤销
ws.call('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': box['x'], 'y': box['y']}]})
time.sleep(0.05)
ws.call('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
time.sleep(0.7)
undo = ev("""() => ({learned: document.querySelector('.hd-meta .counts b').textContent,
    quickOn: document.querySelector('.wquick').classList.contains('on'),
    rev: window.Store.revOf(+document.querySelector('.wrow').dataset.idx)})""")
print('再点一下:', json.dumps(undo, ensure_ascii=False))
check('可以撤销', undo['learned'] == state['learned'] and not undo['quickOn'] and undo['rev'] is None, undo)

# 连点 5 行，进度应等于 5
for i in range(5):
    b = ev("""(i) => { const r = document.querySelectorAll('.wquick')[i].getBoundingClientRect();
        return {x: r.left + r.width/2, y: r.top + r.height/2}; }""".replace('(i) =>', '() =>').replace('[i]', '[%d]' % i))
    ws.call('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': b['x'], 'y': b['y']}]})
    time.sleep(0.04)
    ws.call('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    time.sleep(0.35)
five = ev("""() => ({learned: document.querySelector('.hd-meta .counts b').textContent,
    on: [...document.querySelectorAll('.wquick')].filter(b => b.classList.contains('on')).length})""")
print('连点 5 行:', json.dumps(five, ensure_ascii=False))
check('连续标记计数正确', five['learned'] == '5' and five['on'] == 5, five)

# 重启后保持
sh('shell', 'am', 'force-stop', 'com.beidanci.app')
time.sleep(1)
sh('shell', 'am', 'start', '-n', 'com.beidanci.app/.MainActivity')
time.sleep(5)
ws.close()
ws = conn()
persist = ev("""() => ({learned: document.querySelector('.hd-meta .counts b').textContent,
    on: [...document.querySelectorAll('.wquick')].filter(b => b.classList.contains('on')).length})""")
print('重启后:', json.dumps(persist, ensure_ascii=False))
check('重启后进度保持', persist['learned'] == '5' and persist['on'] == 5, persist)

ws.close()
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
