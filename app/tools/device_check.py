# -*- coding: utf-8 -*-
"""真机（模拟器）验证：干净安装 → CDP 驱动检查 → 截图像素分析 → 重启持久化"""
import base64
import json
import os
import subprocess
import sys
import time

from cdp import WS, first_page

ADB = os.path.join(os.environ['LOCALAPPDATA'], 'Android', 'Sdk', 'platform-tools', 'adb.exe')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')
os.makedirs(OUT, exist_ok=True)
FAIL = []


def sh(*args, check=False):
    p = subprocess.run([ADB] + list(args), capture_output=True, text=True, errors='replace')
    if check and p.returncode != 0:
        raise RuntimeError(' '.join(args) + ' -> ' + (p.stderr or p.stdout))
    return (p.stdout or '') + (p.stderr or '')


def check(name, ok, detail=''):
    print(('  OK   ' if ok else '  FAIL ') + name + (('  -> ' + str(detail)) if detail else ''))
    if not ok:
        FAIL.append(name)


def connect(pid, port=9222):
    sh('forward', 'tcp:%d' % port, 'localabstract:webview_devtools_remote_' + pid)
    last = None
    for _ in range(12):
        try:
            t = first_page(port)
            ws = WS(t['webSocketDebuggerUrl'])
            ws.call('Runtime.enable')
            return ws
        except Exception as e:
            last = e
            time.sleep(1.5)
    raise RuntimeError('连不上 WebView 调试端口: %s' % last)


def mk(ws):
    def ev(src, wait=0, timeout=25):
        s = src.strip()
        v = ws.evaluate(('(' + s + ')()') if s.startswith('(') else s, timeout=timeout)
        if wait:
            time.sleep(wait)
        return v
    return ev


def launch():
    sh('shell', 'am', 'force-stop', 'com.beidanci.app')
    time.sleep(0.8)
    sh('shell', 'am', 'start', '-n', 'com.beidanci.app/.MainActivity')
    time.sleep(4)
    return sh('shell', 'pidof', 'com.beidanci.app').strip()


apk = sys.argv[1] if len(sys.argv) > 1 else 'D:/beidanci/app/android/app/build/outputs/apk/debug/app-debug.apk'
print('安装:', apk)
# debug / release 签名不同，直接覆盖装会失败，先卸载
sh('uninstall', 'com.beidanci.app')
print(sh('install', '-r', '-d', apk).strip()[-140:])

pid = launch()
print('pid =', pid)
ws = connect(pid)
ev = mk(ws)

# 这台模拟器上 adb pm clear 是空操作，改用 App 自己的重置
try:
    ev("""() => { window.Store.reset(); window.Store.set({theme: 'light', perPage: 20}); window.Store.flush(); return 1; }""")
except Exception as e:
    print('reset warn:', e)
time.sleep(0.4)
try:
    ev("""() => { location.reload(); return 1; }""")
except Exception:
    pass
time.sleep(3)
ws.close()
pid = sh('shell', 'pidof', 'com.beidanci.app').strip()
ws = connect(pid)
ev = mk(ws)
st = ev("""() => ({favs: window.Store.favTotal(), page: window.Store.s().nav.page,
                   revs: Object.keys(window.Store.s().rev).length,
                   theme: window.Store.s().set.theme})""")
print('重置后状态:', json.dumps(st, ensure_ascii=False))
check('重置成功（空状态）', st['favs'] == 0 and st['page'] == 0 and st['revs'] == 0, st)

print('\n== 环境 ==')
env = ev("""() => ({
    iw: innerWidth, ih: innerHeight, dpr: devicePixelRatio,
    ua: navigator.userAgent.slice(0, 70),
    bridge: typeof AndroidBridge, store: typeof AndroidStore,
    platform: AndroidBridge.platform()
})""")
print('   ', json.dumps(env, ensure_ascii=False))
check('原生桥可用', env['bridge'] == 'object' and env['store'] == 'object' and env['platform'] == 'android', env['platform'])
check('视口合理', env['iw'] > 250 and env['ih'] > 400, (env['iw'], env['ih']))

print('\n== 首屏 ==')
r1 = ev("""() => {
    const q = s => document.querySelector(s);
    const rows = [...document.querySelectorAll('.wrow')];
    return {
        rows: rows.length, first: rows[0] ? q('.wh').textContent : null,
        gutter: rows[0] ? q('.widx').textContent : null,
        headerH: Math.round(q('.hd').getBoundingClientRect().height),
        headerTop: Math.round(q('.hd').getBoundingClientRect().top),
        tabTop: Math.round(q('.tabbar').getBoundingClientRect().top),
        tabH: Math.round(q('.tabbar').getBoundingClientRect().height),
        docW: document.documentElement.scrollWidth,
        fontOk: document.fonts.check('16px Instrument'),
        bodyBg: getComputedStyle(document.body).backgroundColor,
        rowH: Math.round(rows[0].getBoundingClientRect().height),
        starW: Math.round(q('.wstar').getBoundingClientRect().width)
    };
}""")
print('   ', json.dumps(r1, ensure_ascii=False))
check('词条已渲染', r1['rows'] >= 10, r1['rows'])
check('页边序号从 01 开始', r1['gutter'] == '01', r1['gutter'])
check('页眉未被状态栏遮挡', r1['headerTop'] >= 0 and 100 <= r1['headerH'] <= 200, (r1['headerTop'], r1['headerH']))
check('导航栏贴底', abs(r1['tabTop'] + r1['tabH'] - env['ih']) <= 2, (r1['tabTop'], r1['tabH'], env['ih']))
check('无横向溢出', r1['docW'] <= env['iw'] + 1, (r1['docW'], env['iw']))
check('自定义字体真机加载', r1['fontOk'] is True, r1['fontOk'])
check('底色宣纸', r1['bodyBg'] == 'rgb(246, 240, 226)', r1['bodyBg'])
check('行高可点按', r1['rowH'] >= 44, r1['rowH'])

print('\n== 展开 ==')
ev("""() => { document.querySelector('.wrow .wmain').click(); return 1; }""", wait=0.75)
r2 = ev("""() => {
    const row = document.querySelector('.wrow'), d = row.querySelector('.wdetail');
    return {open: row.classList.contains('open'), h: Math.round(d.getBoundingClientRect().height),
            clipped: d.querySelector('.wdetail-in').scrollHeight > d.clientHeight + 2,
            hasOrigin: !!d.querySelector('.origin'), originText: d.querySelector('.origin') ? d.querySelector('.origin').textContent.slice(0,18) : null,
            marks: d.querySelectorAll('.mk').length};
}""")
print('   ', json.dumps(r2, ensure_ascii=False))
check('展开高度正常未裁切', r2['open'] and r2['h'] > 120 and not r2['clipped'], r2)
check('详情有词源块', r2['hasOrigin'], r2['originText'])
check('有 3 个记忆标记', r2['marks'] == 3, r2['marks'])

print('\n== 标记 ==')
r3 = ev("""() => {
    const row = document.querySelector('.wrow');
    row.querySelector('.mk[data-g="2"]').click();
    return {cls: row.className, active: [...row.querySelectorAll('.mk')].map(b => b.classList.contains('on'))};
}""")
print('   ', r3)
check('标记“认识”生效', 'done' in r3['cls'] and r3['active'][2], r3)

print('\n== 收藏：一个词进多个本，次数累加 ==')
ev("""() => { document.querySelector('.wstar').click(); return 1; }""", wait=0.5)
r4 = ev("""() => {
    const items = [...document.querySelectorAll('.pickitem')];
    const names = items.map(i => i.querySelector('.nm').textContent);
    const before = window.Store.favCount(+document.querySelector('.wrow').dataset.idx);
    items[0].click();
    const one = {cnt: window.Store.favCount(+document.querySelector('.wrow').dataset.idx),
                 text: document.getElementById('favcnt').textContent,
                 star: document.querySelector('.wstar .cnt').textContent};
    items[1].click();
    const two = {cnt: window.Store.favCount(+document.querySelector('.wrow').dataset.idx),
                 text: document.getElementById('favcnt').textContent,
                 star: document.querySelector('.wstar .cnt').textContent};
    return {names, before, one, two};
}""", wait=0.6)
print('   ', json.dumps(r4, ensure_ascii=False))
check('弹层列出单词本', len(r4['names']) >= 2, r4['names'])
check('收藏 1 个本 → 次数 1', r4['before'] == 0 and r4['one']['cnt'] == 1 and r4['one']['star'] == '1', r4['one'])
check('收藏 2 个本 → 次数 2', r4['two']['cnt'] == 2 and r4['two']['star'] == '2', r4['two'])

r5 = ev("""() => {
    document.querySelector('.sheet-bd').click();
    const idx = document.querySelector('.wrow').dataset.idx;
    window.Store.flush();
    const st = JSON.parse(AndroidStore.load('beidanci.state.v1') || '{}');
    return {idx, books: st.fav && st.fav[idx] ? st.fav[idx].map(x => x.b) : null, bytes: (AndroidStore.load('beidanci.state.v1') || '').length};
}""", wait=0.4)
print('   ', json.dumps(r5, ensure_ascii=False))
check('原生存储落盘两个本', bool(r5['books']) and len(r5['books']) == 2, r5['books'])

print('\n== 翻页 ==')
r6 = ev("""() => {
    const before = document.querySelector('.wrow').dataset.idx;
    const gutterBefore = document.querySelector('.widx').textContent;
    document.querySelector('.pgbtn[data-dir="1"]').click();
    return {before, gutterBefore};
}""", wait=0.6)
r6b = ev("""() => ({
    after: document.querySelector('.wrow').dataset.idx,
    gutter: document.querySelector('.widx').textContent,
    pager: document.querySelector('.pgnum').textContent,
    scroll: document.getElementById('view').scrollTop,
    perPage: window.Store.s().set.perPage
})""")
print('   ', json.dumps(dict(r6, **r6b), ensure_ascii=False))
check('翻页换了词条', r6['before'] != r6b['after'], (r6['before'], r6b['after']))
check('页边序号连续到 21', r6b['gutter'] == '21', r6b['gutter'])
check('翻页回到顶部', r6b['scroll'] == 0, r6b['scroll'])

print('\n== 单词本 ==')
r7 = ev("""() => {
    document.querySelector('.tab[data-tab="books"]').click();
    const cards = [...document.querySelectorAll('.bcard')];
    return {cards: cards.length,
            names: cards.slice(0, 4).map(c => c.querySelector('h3') ? c.querySelector('h3').textContent : '新建'),
            counts: cards.slice(0, 3).map(c => c.querySelector('.n') ? c.querySelector('.n').textContent : '')};
}""", wait=0.5)
print('   ', json.dumps(r7, ensure_ascii=False))
check('单词本卡片', r7['cards'] >= 3, r7['cards'])

r8 = ev("""() => {
    document.querySelectorAll('.bcard')[0].click();
    return {title: document.querySelector('.navbar h1').textContent,
            words: document.querySelectorAll('.wrow').length,
            gutter: document.querySelector('.widx') ? document.querySelector('.widx').textContent : null,
            meta: document.querySelector('.counts').textContent,
            btn: !!document.querySelector('[data-act="study-book"]')};
}""", wait=0.5)
print('   ', json.dumps(r8, ensure_ascii=False))
check('单词本详情显示收藏词', r8['words'] >= 1 and r8['btn'], r8)
check('本内序号从 01 开始', r8['gutter'] == '01', r8['gutter'])
check('显示累计被收藏次数', '累计被收藏' in r8['meta'] and '2' in r8['meta'], r8['meta'])

print('\n== 深色（等过渡结束）==')
r9 = ev("""() => {
    document.querySelector('.tab[data-tab="me"]').click();
    document.querySelector('[data-act="set-theme"][data-v="dark"]').click();
    return 1;
}""", wait=0.9)
r9 = ev("""() => ({
    theme: document.documentElement.dataset.theme,
    bg: getComputedStyle(document.body).backgroundColor,
    ink: getComputedStyle(document.querySelector('.stat b')).color,
    meta: document.querySelector('meta[name=theme-color]').content
})""")
print('   ', r9)
check('切深色生效', r9['theme'] == 'dark' and r9['bg'] == 'rgb(19, 18, 17)', r9['bg'])
check('深色文字变浅', int(r9['ink'].split('(')[1].split(',')[0]) > 180, r9['ink'])

print('\n== 搜索 ==')
r10 = ev("""() => {
    document.querySelector('.tab[data-tab="search"]').click();
    const q = document.getElementById('sq');
    q.value = 'abandon';
    q.dispatchEvent(new Event('input', {bubbles: true}));
    return {n: document.querySelectorAll('#sresults .wrow').length,
            first: document.querySelector('#sresults .wh') ? document.querySelector('#sresults .wh').textContent : null};
}""", wait=0.4)
print('   ', r10)
check('搜索有结果', r10['n'] >= 1, r10)

ev("""() => {
    document.querySelector('.tab[data-tab="me"]').click();
    document.querySelector('[data-act="set-theme"][data-v="light"]').click();
    document.querySelector('.tab[data-tab="study"]').click();
    return 1;
}""", wait=1.2)

print('\n== 截图 + 像素分析 ==')
shot = ws.call('Page.captureScreenshot', {'format': 'png'})
png = os.path.join(OUT, 'device-study.png')
with open(png, 'wb') as f:
    f.write(base64.b64decode(shot['data']))
print('   ->', os.path.basename(png), os.path.getsize(png), 'bytes')

from PIL import Image
im = Image.open(png).convert('RGB')
w, h = im.size
px = im.load()
paper = (246, 240, 226)


def near(c, ref, tol=14):
    return all(abs(c[i] - ref[i]) <= tol for i in range(3))


total = paper_ct = ink_ct = 0
for y in range(0, h, 4):
    for x in range(0, w, 4):
        c = px[x, y]
        total += 1
        if near(c, paper):
            paper_ct += 1
        elif sum(c) < 360:
            ink_ct += 1
colors = len(im.getcolors(maxcolors=2000000) or [])
print('    尺寸 %dx%d 纸色 %.1f%% 深色 %.2f%% 颜色 %d' % (w, h, paper_ct / total * 100, ink_ct / total * 100, colors))
check('不是白屏/黑屏', paper_ct / total > 0.35, round(paper_ct / total, 3))
check('有文字像素', ink_ct / total > 0.004, round(ink_ct / total, 4))
check('抗锯齿层次正常', colors > 800, colors)

print('\n== 重启持久化 ==')
pid = launch()
ws2 = connect(pid)
ev2 = mk(ws2)
r11 = ev2("""() => {
    const s = window.Store.s();
    const favWords = Object.keys(s.fav);
    const first = favWords[0] ? +favWords[0] : 0;
    const pageBefore = s.nav.page, themeBefore = s.set.theme;
    // 收藏词可能在上一页，先翻回第 1 页再核对星标
    const prev = document.querySelector('.pgbtn[data-dir="-1"]');
    if (prev && !prev.disabled) prev.click();
    return {favs: window.Store.favTotal(),
            favWords: favWords.length,
            booksOfFav: first ? window.Store.booksOf(first).length : 0,
            revs: Object.keys(s.rev).length,
            page: pageBefore,
            theme: themeBefore,
            favIdx: first};
}""", wait=0.7)
r11['starForFav'] = ev2("""() => {
    const el = document.querySelector('.wstar[data-idx="' + %d + '"] .cnt');
    return el ? el.textContent : null;
}""" % r11['favIdx'])
print('   ', json.dumps(r11, ensure_ascii=False))
check('重启后收藏次数保留', r11['favWords'] == 1 and r11['booksOfFav'] == 2, r11)
check('重启后记忆标记保留', r11['revs'] >= 1, r11['revs'])
check('重启后页码与主题保留', r11['page'] == 1 and r11['theme'] == 'light', (r11['page'], r11['theme']))
check('重启后收藏词自带星标计数', r11['starForFav'] == '2', r11['starForFav'])

print('\n== 日志 ==')
log = sh('logcat', '-d', '-s', 'chromium:*', 'AndroidRuntime:E')
bad = []
for l in log.splitlines():
    if 'variations_seed_loader' in l:      # WebView 自身的实验种子噪音
        continue
    if 'FATAL' in l and 'com.beidanci' not in l:  # 系统服务（车机镜像）的崩溃
        continue
    if ':ERROR' in l or 'FATAL' in l or 'CONSOLE' in l:
        bad.append(l)
print('    关注行 %d' % len(bad))
for l in bad[:8]:
    print('   ', l[:150])
check('无 JS/chromium 错误', not bad, bad[:1])
crash = sh('logcat', '-d', '-b', 'crash')
check('本应用无崩溃记录', 'beidanci' not in crash, crash[:120])

ws2.close()
print('\n================ 总结 ================')
print('失败项：' + (', '.join(FAIL) if FAIL else '无'))
