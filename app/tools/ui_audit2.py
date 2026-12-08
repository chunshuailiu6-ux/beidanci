# -*- coding: utf-8 -*-
"""第二轮审计：布局对齐、吸顶、单词本工作流、收藏语义、空态"""
import json
from playwright.sync_api import sync_playwright

URL = 'http://127.0.0.1:8765/index.html'
FAIL = []


def check(name, ok, detail=''):
    print(('  OK   ' if ok else '  FAIL ') + name + (('  -> ' + str(detail)) if detail else ''))
    if not ok:
        FAIL.append(name)


def lum(h):
    if h.startswith('rgb'):
        nums = [int(float(n)) for n in h[h.find('(') + 1:h.find(')')].split(',')[:3]]
    else:
        h = h.lstrip('#')
        nums = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    f = lambda c: (c / 255) / 12.92 if (c / 255) <= 0.03928 else (((c / 255) + 0.055) / 1.055) ** 2.4
    r, g, b = [f(c) for c in nums]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return round((max(la, lb) + .05) / (min(la, lb) + .05), 2)


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='zh-CN')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(500)
    page.evaluate("localStorage.clear()")
    page.reload(wait_until='networkidle')
    page.wait_for_timeout(600)

    print('\n== 对齐 ==')
    al = page.evaluate("""() => {
        const r = s => document.querySelector(s).getBoundingClientRect();
        return {wh: r('.wh').left, def: r('.wdef').left, idxR: r('.widx').right,
                starR: r('.wstar').right, rowR: r('.wrow').right,
                whTop: r('.wh').top, wphTop: r('.wph').top};
    }""")
    print('   ', json.dumps(al))
    check('词头与释义左对齐', abs(al['wh'] - al['def']) < 0.6, f"{al['wh']} vs {al['def']}")
    check('序号右缘紧邻词头', al['idxR'] <= al['wh'] and al['wh'] - al['idxR'] < 12, al['wh'] - al['idxR'])
    check('星标不越界', al['starR'] <= al['rowR'] + 0.5, f"{al['starR']} <= {al['rowR']}")
    check('音标与词头同基线附近', abs(al['whTop'] - al['wphTop']) < 8, abs(al['whTop'] - al['wphTop']))

    print('\n== 吸顶 ==')
    page.evaluate("document.getElementById('view').scrollTop = 700")
    page.wait_for_timeout(300)
    st = page.evaluate("""() => {
        const h = document.querySelector('.hd').getBoundingClientRect();
        return {top: Math.round(h.top), h: Math.round(h.height),
                firstRowTop: Math.round(document.querySelector('.wrow').getBoundingClientRect().top),
                scroll: document.getElementById('view').scrollTop};
    }""")
    print('   ', json.dumps(st))
    check('页眉滚动后吸顶', st['top'] == 0, st['top'])
    check('页眉高度 < 190', st['h'] < 190, st['h'])
    page.evaluate("document.getElementById('view').scrollTop = 0")
    page.wait_for_timeout(200)

    print('\n== 点星不触发展开 ==')
    before = page.locator('.wrow').first.get_attribute('class')
    page.locator('.wstar').first.click()
    page.wait_for_timeout(400)
    after = page.locator('.wrow').first.get_attribute('class')
    check('点星后行未展开', 'open' not in after, after)
    page.locator('.pickitem').nth(0).click()
    page.wait_for_timeout(200)
    page.locator('.pickitem').nth(1).click()
    page.wait_for_timeout(300)
    cnt = page.evaluate("() => ({fav: document.querySelector('#favcnt').textContent, star: document.querySelector('.wstar .cnt').textContent})")
    check('勾两个本 → 收藏次数 2', cnt['fav'] == '2' and cnt['star'] == '2', cnt)
    page.locator('.sheet-bd').click()
    page.wait_for_timeout(300)
    check('行出现收藏标记', 'fav' in page.locator('.wrow').first.get_attribute('class'))

    print('\n== 新建单词本 ==')
    page.locator('.wstar').first.click()
    page.wait_for_timeout(350)
    page.locator('[data-act="pick-new"]').click()
    page.wait_for_timeout(400)
    page.locator('#prompt-input').fill('写作替换词')
    page.locator('[data-act="prompt-ok"]').click()
    page.wait_for_timeout(600)
    page.locator('.sheet-bd').click() if page.locator('.sheet-bd').count() else None
    page.wait_for_timeout(300)
    page.locator('.tab[data-tab="books"]').click()
    page.wait_for_timeout(600)
    cards = page.evaluate("""() => [...document.querySelectorAll('.bcard')].map(c => ({
        name: c.querySelector('h3') ? c.querySelector('h3').textContent : '(new)',
        n: c.querySelector('.n') ? c.querySelector('.n').textContent.trim() : ''}))""")
    print('   ', json.dumps(cards, ensure_ascii=False))
    names = [c['name'] for c in cards if c['name'] != '(new)']
    check('新本已创建', '写作替换词' in names, names)
    check('新本里有 1 词', any('1 词' in c['n'] for c in cards), cards)

    print('\n== 单词本详情 + 开始背这本 ==')
    page.locator('.bcard').nth(0).click()
    page.wait_for_timeout(600)
    dv = page.evaluate("""() => ({
        title: document.querySelector('.navbar h1').textContent,
        words: document.querySelectorAll('.wrow').length,
        meta: document.querySelector('.counts').textContent.trim(),
        btn: !!document.querySelector('[data-act="study-book"]')
    })""")
    print('   ', json.dumps(dv, ensure_ascii=False))
    check('单词本详情有词', dv['words'] >= 1, dv['words'])
    check('有开始背按钮', dv['btn'])
    check('显示累计收藏次数', '累计被收藏' in dv['meta'], dv['meta'])

    page.locator('[data-act="study-book"]').click()
    page.wait_for_timeout(600)
    sv = page.evaluate("""() => ({
        title: document.querySelector('.hd-title h1').textContent,
        rows: document.querySelectorAll('.wrow').length,
        tab: document.querySelector('.tab.on') ? document.querySelector('.tab.on').dataset.tab : null
    })""")
    print('   ', json.dumps(sv, ensure_ascii=False))
    check('进入按本背诵', sv['tab'] == 'study' and sv['rows'] >= 1, sv)
    check('标题是本名', sv['title'] == dv['title'], (sv['title'], dv['title']))

    print('\n== 筛选 ==')
    page.locator('[data-act="filter"][data-f="fav"]').click()
    page.wait_for_timeout(500)
    only_fav = page.evaluate("""() => ({n: document.querySelectorAll('.wrow').length,
        allFav: [...document.querySelectorAll('.wrow')].every(r => r.classList.contains('fav'))})""")
    check('已收藏筛选只剩收藏词', only_fav['n'] >= 1 and only_fav['allFav'], only_fav)
    page.locator('[data-act="filter"][data-f="all"]').click()
    page.wait_for_timeout(400)

    print('\n== 空本 ==')
    page.locator('.tab[data-tab="books"]').click()
    page.wait_for_timeout(500)
    page.locator('[data-act="new-book"]').last.click()
    page.wait_for_timeout(400)
    page.locator('#prompt-input').fill('测试空本')
    page.locator('[data-act="prompt-ok"]').click()
    page.wait_for_timeout(700)
    page.locator('.bcard').nth(0).click()
    page.wait_for_timeout(500)
    em = page.evaluate("() => ({empty: !!document.querySelector('.empty'), btnDisabled: document.querySelector('[data-act=\\'study-book\\']').disabled})")
    print('   ', em)
    check('空本显示空态', em['empty'])
    check('空本的背诵按钮禁用', em['btnDisabled'] is True, em['btnDisabled'])

    print('\n== 长名字撑不坏卡片 ==')
    page.locator('[data-act="back"]').click()
    page.wait_for_timeout(400)
    page.locator('[data-act="new-book"]').last.click()
    page.wait_for_timeout(400)
    page.locator('#prompt-input').fill('一二三四五六七八九十一二三四五六七八')
    page.locator('[data-act="prompt-ok"]').click()
    page.wait_for_timeout(700)
    lw = page.evaluate("""() => ({docW: document.documentElement.scrollWidth,
        clipped: [...document.querySelectorAll('.bcard h3')].some(h => h.scrollWidth > h.clientWidth + 1)})""")
    print('   ', lw)
    check('长本名不撑破布局', lw['docW'] <= 391, lw['docW'])
    check('长本名省略号截断', lw['clipped'], lw['clipped'])

    print('\n== 对比度复测 ==')
    page.locator('.tab[data-tab="study"]').click()
    page.wait_for_timeout(500)
    cc = page.evaluate("""() => {
        const bg = getComputedStyle(document.body).backgroundColor;
        const g = s => getComputedStyle(document.querySelector(s)).color;
        return {bg, ph: g('.wph'), idx: g('.widx'), def: g('.wdef'),
                tab: getComputedStyle(document.querySelector('.tab:not(.on)')).color};
    }""")
    for k in ('ph', 'idx', 'def', 'tab'):
        r = ratio(cc[k], cc['bg'])
        need = 4.5 if k == 'def' else 3.2
        check(f'{k} 对比度 >= {need}', r >= need, r)

    print('\n== 深色对比度 ==')
    page.locator('.tab[data-tab="me"]').click()
    page.wait_for_timeout(300)
    page.locator('[data-act="set-theme"][data-v="dark"]').click()
    page.wait_for_timeout(400)
    page.locator('.tab[data-tab="study"]').click()
    page.wait_for_timeout(500)
    dk = page.evaluate("""() => {
        const bg = getComputedStyle(document.body).backgroundColor;
        const g = s => getComputedStyle(document.querySelector(s)).color;
        return {bg, def: g('.wdef'), ph: g('.wph'), wh: g('.wh')};
    }""")
    for k in ('wh', 'def', 'ph'):
        r = ratio(dk[k], dk['bg'])
        check(f'dark {k} 对比度 >= 4.5', r >= 4.5, r)
    page.locator('.tab[data-tab="me"]').click()
    page.wait_for_timeout(300)
    page.locator('[data-act="set-theme"][data-v="light"]').click()
    page.wait_for_timeout(300)

    print('\n== 重置 ==')
    page.locator('[data-act="ask-reset"]').click()
    page.wait_for_timeout(500)
    page.locator('[data-act="prompt-ok"]').click()
    page.wait_for_timeout(600)
    rs = page.evaluate("""() => ({books: document.querySelectorAll('.bcard').length,
        tab: document.querySelector('.tab.on').dataset.tab})""")
    print('   ', rs)
    check('重置后回到初始', rs['tab'] == 'study', rs)
    page.locator('.tab[data-tab="books"]').click()
    page.wait_for_timeout(500)
    n_books = page.locator('.bcard').count()
    check('重置后剩 2 本 + 新建卡', n_books == 3, n_books)

    check('全程无 JS 异常', not errs, errs[:3])
    browser.close()

print('\n================ 总结 ================')
print('失败项：' + (', '.join(FAIL) if FAIL else '无'))
