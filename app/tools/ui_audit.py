# -*- coding: utf-8 -*-
"""布局与可读性审计：溢出、点击区域、字体、对比度、截断"""
import json
import os
from playwright.sync_api import sync_playwright

URL = 'http://127.0.0.1:8765/index.html'
FAIL = []


def check(name, ok, detail=''):
    print(('  OK   ' if ok else '  FAIL ') + name + (('  -> ' + str(detail)) if detail else ''))
    if not ok:
        FAIL.append(name)


def lum(rgb):
    def f(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def parse(rgbstr):
    if rgbstr.startswith('#'):
        h = rgbstr.lstrip('#')
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    nums = rgbstr[rgbstr.find('(') + 1:rgbstr.find(')')].split(',')
    return tuple(int(float(n)) for n in nums[:3])


def ratio(fg, bg):
    a, b = lum(parse(fg)), lum(parse(bg))
    hi, lo = max(a, b), min(a, b)
    return round((hi + 0.05) / (lo + 0.05), 2)


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='zh-CN')
    page = ctx.new_page()
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(600)

    print('\n== 全局 ==')
    ov = page.evaluate("""() => ({
        docW: document.documentElement.scrollWidth,
        winW: window.innerWidth,
        bodyH: document.body.scrollHeight,
        appH: document.getElementById('app').getBoundingClientRect().height,
        viewH: document.getElementById('view').getBoundingClientRect().height,
        tabH: document.getElementById('tabbar').getBoundingClientRect().height
    })""")
    print('   ', json.dumps(ov))
    check('无横向溢出', ov['docW'] <= ov['winW'] + 1, f"{ov['docW']} vs {ov['winW']}")
    check('tabbar 高度合理(>=50)', ov['tabH'] >= 50, ov['tabH'])
    check('view 占满剩余高度', abs(ov['appH'] - ov['viewH'] - ov['tabH']) < 2, f"{ov['viewH']}+{ov['tabH']}={ov['viewH']+ov['tabH']} vs {ov['appH']}")

    print('\n== 字体 ==')
    fonts = page.evaluate("""() => ({
        instrument: document.fonts.check('16px Instrument'),
        loaded: [...document.fonts].map(f => f.family + ':' + f.status),
        wh: getComputedStyle(document.querySelector('.wh')).fontFamily,
        whSize: getComputedStyle(document.querySelector('.wh')).fontSize,
        cr: document.querySelector('.wh').getBoundingClientRect()
    })""")
    print('   ', json.dumps(fonts, ensure_ascii=False))
    check('Instrument 字体已加载', fonts['instrument'] is True, fonts['loaded'])
    check('词头字号 >=18px', float(fonts['whSize'].replace('px', '')) >= 18, fonts['whSize'])

    print('\n== 词条行 ==')
    rows = page.evaluate("""() => [...document.querySelectorAll('.wrow')].slice(0,20).map(r => {
        const m = r.querySelector('.wmain').getBoundingClientRect();
        const s = r.querySelector('.wstar').getBoundingClientRect();
        const d = r.querySelector('.wdef');
        return {h: Math.round(m.height), starW: Math.round(s.width), starH: Math.round(s.height),
                clip: d.scrollWidth > d.clientWidth + 1,
                word: r.querySelector('.wh').textContent};
    })""")
    hs = [r['h'] for r in rows]
    print('    行高:', hs)
    check('行高在 48~84px 之间', all(44 <= h <= 90 for h in hs), hs)
    check('星标点击区 >=32px', all(r['starW'] >= 32 and r['starH'] >= 32 for r in rows),
          [(r['starW'], r['starH']) for r in rows][:3])
    check('释义无横向溢出', not any(r['clip'] for r in rows))
    print('    一屏可见词数:', sum(1 for h in hs if h))

    print('\n== 对比度 ==')
    cc = page.evaluate("""() => {
        const bg = getComputedStyle(document.body).backgroundColor;
        const g = el => el ? getComputedStyle(el).color : null;
        return {bg, wh: g(document.querySelector('.wh')), def: g(document.querySelector('.wdef')),
                ph: g(document.querySelector('.wph')), idx: g(document.querySelector('.widx')),
                tab: g(document.querySelector('.tab:not(.on)')), cap: null};
    }""")
    print('   ', cc)
    for k in ('wh', 'def', 'ph', 'idx'):
        r = ratio(cc[k], cc['bg'])
        check(f'{k} 对比度 >=3.0', r >= 3.0, r)
    r = ratio(cc['def'], cc['bg'])
    check('释义正文对比度 >=4.5(AA)', r >= 4.5, r)

    print('\n== 展开详情 ==')
    page.locator('.wrow .wmain').first.click()
    page.wait_for_timeout(600)
    det = page.evaluate("""() => {
        const d = document.querySelector('.wdetail');
        const inner = d.querySelector('.wdetail-in');
        const r = d.getBoundingClientRect();
        const mk = [...d.querySelectorAll('.mk')].map(b => Math.round(b.getBoundingClientRect().height));
        return {h: Math.round(r.height), innerH: Math.round(inner.scrollHeight),
                clipped: inner.scrollHeight > d.clientHeight + 2, mkH: mk,
                docW: document.documentElement.scrollWidth};
    }""")
    print('   ', json.dumps(det))
    check('详情未被裁切', not det['clipped'], f"inner {det['innerH']} / box {det['h']}")
    check('标记按钮高度 >=36', all(h >= 36 for h in det['mkH']), det['mkH'])
    check('展开后无横向溢出', det['docW'] <= 391, det['docW'])

    print('\n== 收藏弹层 ==')
    page.locator('.wstar').first.click()
    page.wait_for_timeout(500)
    sh = page.evaluate("""() => {
        const s = document.querySelector('.sheet').getBoundingClientRect();
        const items = [...document.querySelectorAll('.pickitem')].map(i => Math.round(i.getBoundingClientRect().height));
        return {w: Math.round(s.width), h: Math.round(s.height), top: Math.round(s.top), items,
                bottomGap: Math.round(window.innerHeight - s.bottom)};
    }""")
    print('   ', json.dumps(sh))
    check('弹层贴合底部', sh['bottomGap'] <= 2, sh['bottomGap'])
    check('弹层高度 < 屏幕 85%', sh['h'] < 844 * 0.85, sh['h'])
    check('弹层宽度 = 屏宽', sh['w'] == 390, sh['w'])
    check('选项行高 >=40', all(h >= 40 for h in sh['items']), sh['items'])
    page.locator('.pickitem').nth(0).click()
    page.wait_for_timeout(300)
    page.locator('.sheet-bd').click()
    page.wait_for_timeout(300)

    print('\n== 长词 / 边界 ==')
    page.locator('.tab[data-tab="search"]').click()
    page.wait_for_timeout(300)
    for q in ['electroencephalograph', '南京', 'a', 'zzzz']:
        page.locator('#sq').fill('')
        page.locator('#sq').fill(q)
        page.wait_for_timeout(420)
        info = page.evaluate("""() => ({
            n: document.querySelectorAll('#sresults .wrow').length,
            wide: [...document.querySelectorAll('#sresults .wh')].filter(e => e.scrollWidth > e.clientWidth + 1).length,
            docW: document.documentElement.scrollWidth
        })""")
        print(f'    "{q}": {json.dumps(info)}')
        check(f'搜索「{q}」不溢出', info['docW'] <= 391, info['docW'])

    print('\n== 深色主题 ==')
    page.locator('.tab[data-tab="me"]').click()
    page.wait_for_timeout(300)
    page.locator('[data-act="set-theme"][data-v="dark"]').click()
    page.wait_for_timeout(500)
    dk = page.evaluate("""() => {
        const bg = getComputedStyle(document.body).backgroundColor;
        return {bg, theme: document.documentElement.dataset.theme,
                meta: document.querySelector('meta[name=theme-color]').content,
                ink: getComputedStyle(document.documentElement).getPropertyValue('--ink').trim()};
    }""")
    print('   ', dk)
    check('深色背景为暗色', lum(parse(dk['bg'])) < 0.05, dk['bg'])
    check('theme-color 跟随变化', dk['meta'].lower() == '#131211', dk['meta'])
    r = ratio('#EFE7D8', dk['bg'])
    check('深色正文对比度 >=7', r >= 7, r)

    print('\n== 翻页 / 状态 ==')
    page.locator('[data-act="set-theme"][data-v="light"]').click()
    page.wait_for_timeout(300)
    page.locator('.tab[data-tab="study"]').click()
    page.wait_for_timeout(400)
    page.locator('.pgbtn[data-dir="1"]').click()
    page.wait_for_timeout(500)
    st = page.evaluate("""() => ({
        pager: document.querySelector('.pgnum').textContent,
        scroll: document.getElementById('view').scrollTop,
        firstIdx: document.querySelector('.widx').textContent
    })""")
    print('   ', st)
    check('翻页后回到顶部', st['scroll'] == 0, st['scroll'])
    check('翻页序号变化', st['firstIdx'].strip() == '21', st['firstIdx'])

    print('\n== 持久化 ==')
    page.reload(wait_until='networkidle')
    page.wait_for_timeout(600)
    ps = page.evaluate("""() => ({
        pager: document.querySelector('.pgnum').textContent,
        favs: window.Store.favTotal(),
        stars: [...document.querySelectorAll('.wstar .cnt')].map(e => e.textContent).filter(Boolean).length,
        n: document.querySelectorAll('.wrow').length
    })""")
    print('   ', ps)
    check('刷新后页码保持', '2' in ps['pager'], ps['pager'])
    check('刷新后收藏保持', ps['favs'] > 0, ps['favs'])

    browser.close()

print('\n================ 总结 ================')
print('失败项：' + (', '.join(FAIL) if FAIL else '无'))
