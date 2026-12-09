# -*- coding: utf-8 -*-
"""真机验证：导出 → 剪贴板 → 卸载重装 → 恢复；以及「就地升级不丢数据」"""
import json
import os
import re
import subprocess
import sys
import time

from cdp import WS, first_page

sys.stdout.reconfigure(encoding='utf-8')
ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')
APK = r'D:\beidanci\app\android\app\build\outputs\apk\debug\app-debug.apk'
PKG = 'com.beidanci.app'
FAIL = []
_MISS = object()
ARROW = re.compile(r'^\([^)]*\)\s*=>')


def sh(*a):
    p = subprocess.run([ADB] + list(a), capture_output=True, text=True, errors='replace')
    return ((p.stdout or '') + (p.stderr or '')).strip()


def check(name, ok, detail=''):
    print(('  OK   ' if ok else '  FAIL ') + name + (('  -> ' + str(detail)) if detail else ''))
    if not ok:
        FAIL.append(name)


def info(name, detail=''):
    print('  info ' + name + (('  -> ' + str(detail)) if detail else ''))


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


def start():
    sh('shell', 'am', 'force-stop', PKG)
    time.sleep(0.8)
    sh('shell', 'am', 'start', '-n', PKG + '/.MainActivity')
    time.sleep(4.5)
    return conn()


def ev(ws, src, wait=0, arg=_MISS):
    s = src.strip()
    if arg is _MISS:
        expr = '(' + s + ')()' if ARROW.match(s) else s
    else:
        expr = '(' + s + ')(' + json.dumps(arg, ensure_ascii=False) + ')'
    v = ws.evaluate(expr)
    if wait:
        time.sleep(wait)
    return v


def media_rows():
    return sh('shell', 'content', 'query', '--uri', 'content://media/external/downloads',
              '--user', '10', '--projection', '_display_name:_size')


SNAP = """() => {
    const s = window.Store.s();
    return {favWords: Object.keys(s.fav).length, favTimes: window.Store.favTotal(),
            revWords: Object.keys(s.rev).length, perPage: s.set.perPage};
}"""

MAKE = """() => {
    window.Store.reset();
    const ids = window.Dict.wordsInUnit(window.Dict.unitsOfGroup(0)[0].ui).slice(0, 4).map(w => w[0]);
    ids.forEach(i => window.Store.mark(i));
    window.Store.toggleFav(ids[0], 'b1');
    window.Store.toggleFav(ids[1], 'b2');
    window.Store.set({perPage: 30});
    window.Store.flush();
    return window.Store.stats();
}"""

# ---------- A. 干净安装 ----------
sh('uninstall', PKG)
info('install', sh('install', APK).splitlines()[-1])
ws = start()
ev(ws, MAKE)
time.sleep(0.4)
made = ev(ws, SNAP)
print('造数据:', json.dumps(made, ensure_ascii=False))
check('造数据', made['revWords'] == 4 and made['favTimes'] == 2 and made['perPage'] == 30, made)

# ---------- B. 导出到「下载」 ----------
res = ev(ws, """() => {
    const r = JSON.parse(window.AndroidBackup.save(JSON.stringify(window.Store.exportObj()), 'manual'));
    return {r: r, list: JSON.parse(window.AndroidBackup.list())};
}""")
name = res['r']['name']
print('保存:', json.dumps(res['r'], ensure_ascii=False))
check('保存成功', res['r'].get('ok'), res['r'])
check('写进下载目录', bool(res['r'].get('where')), res['r'].get('where'))
rows = media_rows()
check('系统里能看到文件', name in rows, rows[-160:])
check('同一次安装内能列出', any(x['name'] == name for x in res['list']), [x['name'] for x in res['list']])

# ---------- C. 同一次安装内恢复 ----------
ev(ws, """() => { window.Store.reset(); window.Store.flush(); return 1; }""")
time.sleep(0.4)
empty = ev(ws, SNAP)
restored = ev(ws, """() => {
    const r = JSON.parse(window.AndroidBackup.read(ARG));
    return r.ok ? window.Store.importObj(JSON.parse(r.data)) : r;
}""".replace('ARG', json.dumps(name)))
print('恢复:', json.dumps(restored, ensure_ascii=False))
check('清空后能恢复', empty['revWords'] == 0 and restored.get('flagged') == 4, restored)
check('收藏也回来', restored.get('favTimes') == 2, restored)

# ---------- D. 复制到剪贴板（跨卸载通道）----------
copied = ev(ws, """() => {
    window.AndroidBackup.copy(JSON.stringify(window.Store.exportObj()));
    return {len: JSON.stringify(window.Store.exportObj()).length};
}""")
time.sleep(1.0)
back_read = ev(ws, """() => (window.AndroidBackup.paste() || '').length""")
print('剪贴板:', copied, back_read)
check('写入剪贴板并可读回', back_read > 100, back_read)

# ---------- E. 卸载重装 ----------
ws.close()
sh('uninstall', PKG)
info('reinstall', sh('install', APK).splitlines()[-1])
ws = start()
after = ev(ws, SNAP)
print('重装后:', json.dumps(after, ensure_ascii=False))
check('重装后数据清空', after['revWords'] == 0 and after['favTimes'] == 0, after)

listed = ev(ws, """() => JSON.parse(window.AndroidBackup.list())""") or []
info('重装后 list()', listed)
check('重装后列表为空（系统限制，符合预期）', listed == [], listed)

still = media_rows()
check('备份文件本身没被卸载删掉', name in still, name in still)

pasted = ev(ws, """() => { const t = window.AndroidBackup.paste(); return {len: (t||'').length, head: (t||'').slice(0, 40)}; }""")
print('重装后剪贴板:', json.dumps(pasted, ensure_ascii=False))
check('剪贴板跨重装还在', pasted['len'] > 100, pasted)

if pasted['len'] > 100:
    back = ev(ws, """() => window.Store.importObj(JSON.parse(window.AndroidBackup.paste()))""")
    print('从剪贴板恢复:', json.dumps(back, ensure_ascii=False))
    check('卸载重装后数据恢复', back.get('flagged') == 4 and back.get('favTimes') == 2, back)
    check('设置也恢复', ev(ws, SNAP)['perPage'] == 30, ev(ws, SNAP))
    ws.close()
    ws = start()
    kept = ev(ws, SNAP)
    print('重启后:', json.dumps(kept, ensure_ascii=False))
    check('恢复的数据能持久化', kept['revWords'] == 4 and kept['favTimes'] == 2, kept)

# ---------- F. 就地升级（不卸载）必须保数据 ----------
ev(ws, MAKE)
time.sleep(0.4)
before_up = ev(ws, SNAP)
info('就地升级前', before_up)
ws.close()
up = sh('install', '-r', APK)
info('install -r', up.splitlines()[-1])
ws = start()
after_up = ev(ws, SNAP)
print('升级后:', json.dumps(after_up, ensure_ascii=False))
check('就地升级保留数据', after_up == before_up, (before_up, after_up))

# ---------- G. 选择文件会拉起系统文件选择器 ----------
ev(ws, """() => { window.AndroidBackup.pick(); return 1; }""")
time.sleep(2.5)
focus = sh('shell', 'dumpsys window | grep -i mCurrentFocus')
info('当前焦点', focus)
check('能拉起文件选择器', 'documentsui' in focus.lower(), focus[:120])
sh('shell', 'input', 'keyevent', '4')
time.sleep(1)
# 一次返回有时关不掉，别把文件选择器留给下一个脚本
sh('shell', 'input', 'keyevent', '4')
time.sleep(0.6)
sh('shell', 'am', 'force-stop', 'com.android.car.documentsui')

ws.close()
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
