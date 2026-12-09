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
    quick: document.querySelectorAll('.wmain').length,
    rows: document.querySelectorAll('.wrow').length,
    vw: innerWidth, docW: document.documentElement.scrollWidth,
    qw: Math.round(document.querySelector('.wmain').getBoundingClientRect().width),
    dot: Math.round(document.querySelector('.wq-dot').getBoundingClientRect().width),
    chip: document.querySelector('.wexp').textContent.trim(),
    qh: Math.round(document.querySelector('.wmain').getBoundingClientRect().height)
})""")
print('初始:', json.dumps(state, ensure_ascii=False))
check('每行都有可点区域', state['quick'] == state['rows'], (state['quick'], state['rows']))
check('整行够大（>=44 高）', state['qw'] >= 240 and state['qh'] >= 44, (state['qw'], state['qh']))
check('圆圈 15px', state['dot'] == 15, state['dot'])
check('按钮写着「展开」', state['chip'] == '展开', state['chip'])
check('无横向溢出', state['docW'] <= state['vw'] + 1, (state['docW'], state['vw']))

# 用真实点击（不是 JS click），走触摸命中测试
box = ev("""() => { const r = document.querySelector('.wmain').getBoundingClientRect();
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
    quickOn: document.querySelector('.wq-dot').classList.contains('on'),
    open: document.querySelector('.wrow').classList.contains('open'),
    done: document.querySelector('.wrow').classList.contains('done'),
    rev: JSON.stringify(window.Store.revOf(+document.querySelector('.wrow').dataset.idx)),
    toast: (document.querySelector('.toast') || {}).textContent || null
})""")
print('点一下:', json.dumps(after, ensure_ascii=False))
check('触摸命中按钮', after['quickOn'], after['quickOn'])
check('没有展开', not after['open'], after['open'])
check('已学 −1', after['learned'] == str(int(state['learned']) - 1), after['counts'])
check('进度条热更新', after['barPx'] > 0 and after['bar'] != state['bar'], (after['bar'], after['barPx']))
check('生词记录已写入', after['rev'] is not None and '"s":0' in (after['rev'] or ''), after['rev'])

# 再点一次撤销
ws.call('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': box['x'], 'y': box['y']}]})
time.sleep(0.05)
ws.call('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
time.sleep(0.7)
undo = ev("""() => ({learned: document.querySelector('.hd-meta .counts b').textContent,
    quickOn: document.querySelector('.wq-dot').classList.contains('on'),
    rev: window.Store.revOf(+document.querySelector('.wrow').dataset.idx)})""")
print('再点一下:', json.dumps(undo, ensure_ascii=False))
check('再点恢复已学', undo['learned'] == state['learned'] and not undo['quickOn'] and undo['rev'] is None, undo)

# 右下角「展开」：位置、尺寸、真机点一下能展开且不算学会
geo = ev("""() => {
    const r = document.querySelector('.wrow').getBoundingClientRect();
    const c = document.querySelector('.wrow .wexp').getBoundingClientRect();
    return {rightGap: Math.round(r.right - c.right), bottomGap: Math.round(r.bottom - c.bottom),
            w: Math.round(c.width), h: Math.round(c.height),
            x: c.left + c.width / 2, y: c.top + c.height / 2};
}""")
print('展开按钮:', json.dumps(geo, ensure_ascii=False))
check('按钮在右下角', 0 <= geo['rightGap'] <= 14 and 0 <= geo['bottomGap'] <= 12, (geo['rightGap'], geo['bottomGap']))
check('按钮够大（>=42×24）', geo['w'] >= 42 and geo['h'] >= 24, (geo['w'], geo['h']))

ws.call('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': geo['x'], 'y': geo['y']}]})
time.sleep(0.05)
ws.call('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
time.sleep(0.9)
op = ev("""() => ({open: document.querySelector('.wrow').classList.contains('open'),
    chip: document.querySelector('.wrow .wexp').textContent.trim(),
    learned: document.querySelector('.hd-meta .counts b').textContent,
    detailH: Math.round(document.querySelector('.wrow .wdetail').getBoundingClientRect().height)})""")
print('点展开:', json.dumps(op, ensure_ascii=False))
check('真机点开详情', op['open'] and op['detailH'] > 60, (op['open'], op['detailH']))
check('按钮变「收起」', op['chip'] == '收起', op['chip'])
check('展开不改变已学数', op['learned'] == state['learned'], op['learned'])

# 收起，别影响后面的连点（重新取坐标，顺便验证按钮没跑位）
geo2 = ev("""() => { const c = document.querySelector('.wrow .wexp').getBoundingClientRect();
    return {x: c.left + c.width / 2, y: c.top + c.height / 2}; }""")
check('展开后按钮没跑位', abs(geo2['y'] - geo['y']) <= 2, (geo['y'], geo2['y']))
ws.call('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': geo2['x'], 'y': geo2['y']}]})
time.sleep(0.05)
ws.call('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
time.sleep(0.9)
check('再点收起', not ev("""() => document.querySelector('.wrow').classList.contains('open')"""), 'open')

# 连点 5 行：已学应减 5（每行先滚到视野中间，避免点到被底栏挡住的半截行）
for i in range(5):
    b = ev("""() => { const rows = document.querySelectorAll('.wrow');
        rows[%d].scrollIntoView({block: 'center'});
        const m = rows[%d].querySelector('.wmain').getBoundingClientRect();
        const v = document.querySelector('.view').getBoundingClientRect();
        return {x: m.left + m.width / 2, y: m.top + m.height / 2,
                inView: m.top >= v.top - 1 && m.bottom <= v.bottom + 1,
                h: Math.round(m.height)}; }""" % (i, i))
    check('第 %d 行完整在视野内' % (i + 1), b['inView'], b)
    ws.call('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': b['x'], 'y': b['y']}]})
    time.sleep(0.04)
    ws.call('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    time.sleep(0.35)
five = ev("""() => ({learned: document.querySelector('.hd-meta .counts b').textContent,
    on: [...document.querySelectorAll('.wq-dot')].filter(b => b.classList.contains('on')).length})""")
print('连点 5 行:', json.dumps(five, ensure_ascii=False))
check('连点 5 行 → 已学 −5、5 个实心',
      int(five['learned']) == int(state['learned']) - 5 and five['on'] == 5, five)

# 重启后保持
sh('shell', 'am', 'force-stop', 'com.beidanci.app')
time.sleep(1)
sh('shell', 'am', 'start', '-n', 'com.beidanci.app/.MainActivity')
time.sleep(5)
ws.close()
ws = conn()
persist = ev("""() => ({learned: document.querySelector('.hd-meta .counts b').textContent,
    on: [...document.querySelectorAll('.wq-dot')].filter(b => b.classList.contains('on')).length})""")
print('重启后:', json.dumps(persist, ensure_ascii=False))
check('重启后标记保持',
      int(persist['learned']) == int(state['learned']) - 5 and persist['on'] == 5, persist)

ws.close()
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
