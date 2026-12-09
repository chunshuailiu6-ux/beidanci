# -*- coding: utf-8 -*-
"""覆盖安装（adb install -r，不卸载）：学习进度、收藏、单词本必须原样保留

这就是「改完功能重新装一版」的正确姿势 —— 千万别先卸载。
"""
import os
import subprocess
import sys
import time

from cdp import WS, first_page

sys.stdout.reconfigure(encoding='utf-8')
ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')
PKG = 'com.beidanci.app'
APK = r'D:\beidanci\app\android\app\build\outputs\apk\debug\app-debug.apk'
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
    for i in range(20):
        if pid:
            break
        if i % 3 == 2:
            sh('shell', 'input', 'keyevent', '4')      # 别的 App / 文件选择器挡住了，按返回
            time.sleep(1)
        sh('shell', 'am', 'start', '-n', PKG + '/.MainActivity')
        time.sleep(2)
        pid = sh('shell', 'pidof', PKG)
    if not pid:
        raise RuntimeError('App 起不来：' + sh('shell', 'dumpsys', 'activity', 'activities')[:400])
    pid = pid.split()[0]
    sh('forward', 'tcp:9222', 'localabstract:webview_devtools_remote_' + pid)
    for _ in range(12):
        try:
            ws = WS(first_page()['webSocketDebuggerUrl'])
            ws.call('Runtime.enable')
            return ws
        except Exception:
            time.sleep(1.5)
    raise RuntimeError('no cdp')


def ev(src):
    s = src.strip()
    return ws.evaluate(('(' + s + ')()') if s.startswith('(') else s)


def snap():
    return ev("""() => {
        const rows = [...document.querySelectorAll('.wrow')];
        const S = window.Store;
        const txt = document.querySelector('.hd-meta .counts').textContent.trim();
        return {learned: +document.querySelector('.hd-meta .counts b').textContent,
                total: +((txt.match(/\\/\\s*(\\d+)/) || [0, 0])[1]),
                done: rows.filter(r => r.classList.contains('done')).length,
                favs: rows.filter(r => r.classList.contains('fav')).length,
                revs: rows.filter(r => S.revOf(+r.dataset.idx)).length,
                books: S.books().map(b => b.name + ':' + S.bookWords(b.id).length).join(',')};
    }""")


def version():
    out = sh('shell', 'dumpsys', 'package', PKG, '|', 'grep', 'versionName')
    return [l.strip() for l in out.splitlines() if 'versionName' in l][:1]


print('APK:', APK, '%.2f MB' % (os.path.getsize(APK) / 1048576))
sh('shell', 'am', 'force-stop', PKG)
time.sleep(1)
sh('shell', 'am', 'start', '-n', PKG + '/.MainActivity')
time.sleep(5)
ws = conn()

# 造点数据：学 3 个词、建一个单词本并收 2 个词
ev("""() => { const S = window.Store; S.reset();
    const ids = [...document.querySelectorAll('.wrow')].slice(0, 3).map(r => +r.dataset.idx);
    ids.forEach(i => S.mark(i));
    const b = S.createBook('升级测试本');
    S.toggleFav(ids[0], b.id); S.toggleFav(ids[1], b.id);
    S.flush(); return 1; }""")
ev("""() => { location.reload(); return 1; }""")
time.sleep(3)
ws.close()
ws = conn()
time.sleep(0.8)

before = snap()
print('升级前:', before)
check('准备数据：3 个生词标记', before['revs'] == 3 and before['learned'] == before['total'] - 3, before)
check('准备数据：本里有 2 个', '升级测试本:2' in before['books'], before['books'])
print('版本:', version())

r = sh('install', '-r', APK)
check('覆盖安装成功（没有卸载）', 'Success' in r, (r.splitlines() or [''])[-1])
sh('shell', 'am', 'force-stop', PKG)
time.sleep(1)
sh('shell', 'am', 'start', '-n', PKG + '/.MainActivity')
time.sleep(5)
ws.close()
ws = conn()
time.sleep(0.8)

after = snap()
print('升级后:', after)
check('进度保留', after['learned'] == before['learned'], (before['learned'], after['learned']))
check('复习记录保留', after['revs'] == before['revs'], (before['revs'], after['revs']))
check('收藏保留', after['favs'] == before['favs'], (before['favs'], after['favs']))
check('单词本保留', after['books'] == before['books'], (before['books'], after['books']))
print('新版本:', version())
check('版本号是 1.6', any('1.6' in l for l in version()), version())

ws.close()
print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
