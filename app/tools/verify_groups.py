# -*- coding: utf-8 -*-
"""验证：四个板块标题正确、补充词单元可见可进、未标注不再存在"""
import json
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')
URL = 'http://127.0.0.1:8765/index.html'
FAIL = []


def check(name, ok, detail=''):
    print(('  OK   ' if ok else '  FAIL ') + name + (('  -> ' + str(detail)) if detail else ''))
    if not ok:
        FAIL.append(name)


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg.goto(URL)
    pg.evaluate("() => { localStorage.clear(); }")
    pg.reload()
    pg.wait_for_timeout(1000)

    pg.locator('[data-act="pick-unit"]').first.click()
    pg.wait_for_timeout(500)
    chips = pg.evaluate("""() => [...document.querySelectorAll('.unitlist')[0].querySelectorAll('.uchip')]
        .map(c => c.textContent.trim())""")
    print('板块:', chips)
    check('未标注已消失', not any('未标注' in c for c in chips), chips)
    check('四个板块齐全', len(chips) == 4, len(chips))
    check('总数仍是 6549', sum(int(''.join(ch for ch in c if ch.isdigit()) or 0) for c in chips) == 6549,
          sum(int(''.join(ch for ch in c if ch.isdigit()) or 0) for c in chips))

    # 逐个板块：点板块 → 点最后一个单元 → 标题必须与板块一致
    for i in range(4):
        pg.evaluate("""(i) => {
            const cs = [...document.querySelectorAll('.unitlist')[0].querySelectorAll('.uchip')];
            cs[i].click();
        }""", i)
        pg.wait_for_timeout(400)
        info = pg.evaluate("""() => {
            const lists = [...document.querySelectorAll('.unitlist')];
            const us = [...lists[1].querySelectorAll('.uchip')];
            return {units: us.map(c => c.textContent.trim()), last: us.length ? us[us.length - 1].textContent.trim() : null};
        }""")
        label = chips[i].rstrip('0123456789')
        # 数字单元板块：补充词应排在最后；字母单元板块（超纲词）应无补充词
        if info['units'] and '补充词' in ' '.join(info['units']):
            check('%s 的补充词排在最后' % label, info['units'][-1].startswith('补充词'), info['units'][-3:])
        else:
            print('       （%s 无补充词单元）' % label)

        # 打开第一个单元看标题
        pg.evaluate("""() => {
            const us = [...document.querySelectorAll('.unitlist')[1].querySelectorAll('.uchip')];
            if (us[0]) us[0].click();
        }""")
        pg.wait_for_timeout(600)
        got = pg.evaluate("""() => ({
            h1: document.querySelector('.hd-title h1').textContent,
            pill: document.querySelector('.pill').textContent.trim(),
            rows: document.querySelectorAll('.wrow').length,
            first: document.querySelector('.wrow .wh') ? document.querySelector('.wrow .wh').textContent : null
        })""")
        check('%s 标题正确' % label, got['h1'] == label, (got['h1'], label))
        check('%s 有词可背' % label, got['rows'] > 0, got)

        pg.locator('[data-act="pick-unit"]').first.click()
        pg.wait_for_timeout(400)

    # 从列表里直接跳到「基础词 / 补充词」看 snap 是否可见
    pg.evaluate("""() => {
        const cs = [...document.querySelectorAll('.unitlist')[0].querySelectorAll('.uchip')];
        const t = cs.find(c => c.textContent.indexOf('基础词') === 0);
        t.click();
    }""")
    pg.wait_for_timeout(400)
    supp = pg.evaluate("""() => {
        const us = [...document.querySelectorAll('.unitlist')[1].querySelectorAll('.uchip')];
        const t = us.find(c => c.textContent.indexOf('补充词') === 0);
        if (t) t.click();
        return t ? t.textContent.trim() : null;
    }""")
    pg.wait_for_timeout(600)
    snap = pg.evaluate("""() => ({
        h1: document.querySelector('.hd-title h1').textContent,
        pill: document.querySelector('.pill').textContent.trim(),
        rows: document.querySelectorAll('.wrow').length,
        pager: document.querySelector('.pgnum') ? document.querySelector('.pgnum').textContent : null,
        first: document.querySelector('.wrow .wh') ? document.querySelector('.wrow .wh').textContent : null
    })""")
    print('基础词/补充词:', supp, json.dumps(snap, ensure_ascii=False))
    check('补充词单元可进入', snap['h1'] == '基础词' and snap['rows'] > 0, snap)

    # 搜索 still 能找到 snap
    pg.evaluate("""() => { document.querySelector('.tab[data-tab="search"]').click(); }""")
    pg.wait_for_timeout(400)
    s = pg.evaluate("""() => {
        const q = document.getElementById('sq');
        q.value = 'snap';
        q.dispatchEvent(new Event('input', {bubbles: true}));
        return {n: document.querySelectorAll('#sresults .wrow').length,
                first: document.querySelector('#sresults .wh') ? document.querySelector('#sresults .wh').textContent : null};
    }""")
    pg.wait_for_timeout(300)
    check('搜索 snap 命中', s['n'] >= 1, s)
    b.close()

print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
