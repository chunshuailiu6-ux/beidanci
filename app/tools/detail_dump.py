# -*- coding: utf-8 -*-
"""打印展开卡片的各内容块，确认详情完整"""
import json
import os
import subprocess
import time

from cdp import WS, first_page

ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')


def sh(*a):
    p = subprocess.run([ADB] + list(a), capture_output=True, text=True, errors='replace')
    return ((p.stdout or '') + (p.stderr or '')).strip()


sh('shell', 'am', 'force-stop', 'com.beidanci.app')
time.sleep(0.8)
sh('shell', 'am', 'start', '-n', 'com.beidanci.app/.MainActivity')
time.sleep(5)

pid = sh('shell', 'pidof', 'com.beidanci.app').strip()
print('pid =', pid)
assert pid, '应用没起来'
sh('forward', 'tcp:9222', 'localabstract:webview_devtools_remote_' + pid)

ws = None
for _ in range(12):
    try:
        ws = WS(first_page()['webSocketDebuggerUrl'])
        ws.call('Runtime.enable')
        break
    except Exception as e:
        print('  重试:', e)
        time.sleep(1.5)
assert ws, '连不上'


def ev(src, wait=0):
    s = src.strip()
    v = ws.evaluate(('(' + s + ')()') if s.startswith('(') else s)
    if wait:
        time.sleep(wait)
    return v


JS = r"""() => {
    const row = document.querySelector('.wrow');
    if (!row.classList.contains('open')) row.querySelector('.wmain').click();
    const d = row.querySelector('.wdetail');
    const norm = t => t.replace(/\s+/g, ' ').trim();
    return {
        word: row.querySelector('.wh').textContent,
        detailH: Math.round(d.getBoundingClientRect().height),
        innerScrollH: d.querySelector('.wdetail-in').scrollHeight,
        blocks: [...d.querySelectorAll('.dsec')].map(s => ({
            cap: (s.querySelector('.cap') || {}).textContent || '',
            len: norm(s.textContent).length,
            h: Math.round(s.getBoundingClientRect().height)
        })),
        fullText: norm(d.textContent).slice(0, 400)
    };
}"""

time.sleep(1)
print(json.dumps(ev(JS, 0.8), ensure_ascii=False, indent=1))
ws.close()
