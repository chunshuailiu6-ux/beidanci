# -*- coding: utf-8 -*-
"""验证：列表页一键「学会」+ 进度条即时更新"""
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


def head(pg):
    return pg.evaluate("""() => ({
        counts: document.querySelector('.hd-meta .counts').textContent.trim(),
        learned: document.querySelector('.hd-meta .counts b').textContent,
        barW: document.querySelector('.hd-meta .bar > i').style.width,
        barPx: Math.round(document.querySelector('.hd-meta .bar > i').getBoundingClientRect().width),
        rowOpen: document.querySelector('.wrow').classList.contains('open'),
        quickOn: document.querySelector('.wrow .wquick').classList.contains('on'),
        rowDone: document.querySelector('.wrow').classList.contains('done'),
        quickW: Math.round(document.querySelector('.wrow .wquick').getBoundingClientRect().width),
        quickH: Math.round(document.querySelector('.wrow .wquick').getBoundingClientRect().height),
        docW: document.documentElement.scrollWidth,
        iw: innerWidth
    })""")


with sync_playwright() as p:
    b = p.chromium.launch()
    for vw, vh, tag in ((390, 844, '390×844'), (288, 519, '288×519 小屏')):
        print('\n== %s ==' % tag)
        pg = b.new_page(viewport={'width': vw, 'height': vh}, device_scale_factor=2)
        pg.goto(URL)
        pg.evaluate("() => { localStorage.clear(); }")
        pg.reload()
        pg.wait_for_timeout(900)
        pg.evaluate("""() => { window.Store.reset(); window.Store.set({theme:'light', perPage:20}); document.querySelector('.tab[data-tab=\"study\"]').click(); location.reload(); }""")
        pg.wait_for_timeout(1200)

        h0 = head(pg)
        print('   初始:', json.dumps(h0, ensure_ascii=False))
        check('%s 无横向溢出' % tag, h0['docW'] <= h0['iw'] + 1, (h0['docW'], h0['iw']))
        check('%s 按钮可点' % tag, h0['quickW'] >= 28 and h0['quickH'] >= 32, (h0['quickW'], h0['quickH']))
        check('%s 初始未学' % tag, h0['learned'] == '0' and not h0['quickOn'], h0['counts'])

        # 一键学会（不展开）
        pg.locator('.wrow .wquick').first.click()
        pg.wait_for_timeout(500)
        h1 = head(pg)
        print('   点学会:', json.dumps(h1, ensure_ascii=False))
        check('%s 没有展开' % tag, not h1['rowOpen'], h1['rowOpen'])
        check('%s 按钮变已选' % tag, h1['quickOn'], h1['quickOn'])
        check('%s 行变已学' % tag, h1['rowDone'], h1['rowDone'])
        check('%s 进度数字 +1' % tag, h1['learned'] == '1', h1['counts'])
        check('%s 进度条前进' % tag, h1['barW'] != '' and int(h1['barPx']) > 0, (h1['barW'], h1['barPx']))

        # 再点一下取消
        pg.locator('.wrow .wquick').first.click()
        pg.wait_for_timeout(500)
        h2 = head(pg)
        print('   再点取消:', json.dumps(h2, ensure_ascii=False))
        check('%s 取消后回到 0' % tag, h2['learned'] == '0' and not h2['quickOn'], h2['counts'])

        # 连续点几个，看进度递增
        for i in range(3):
            pg.locator('.wrow .wquick').nth(i).click()
            pg.wait_for_timeout(280)
        h3 = head(pg)
        check('%s 连点 3 个 → 已学 3' % tag, h3['learned'] == '3', h3['counts'])

        # 展开面板里的标记也要更新进度（换一个还没碰过的词：已学=过了一遍，任何档位都算）
        row4 = pg.locator('.wrow').nth(4)
        row4.locator('.wmain').click()
        pg.wait_for_timeout(700)
        before = int(head(pg)['learned'])
        row4.locator('.mk[data-g="2"]').click()
        pg.wait_for_timeout(400)
        after = head(pg)
        check('%s 面板标记也刷新进度' % tag, int(after['learned']) == before + 1,
              (before, after['learned']))
        # 行高不应被按钮撑大
        geo = pg.evaluate("""() => {
            const r = document.querySelector('.wrow');
            const q = r.querySelector('.wquick').getBoundingClientRect();
            const s = r.querySelector('.wstar').getBoundingClientRect();
            return {rowH: Math.round(r.getBoundingClientRect().height),
                    gapQS: Math.round(s.left - q.right),
                    overlap: q.right > s.left + 1};
        }""")
        check('%s 行高不变' % tag, geo['rowH'] <= 74, geo['rowH'])
        check('%s 两按钮不重叠' % tag, not geo['overlap'] and geo['gapQS'] >= 0, geo)

        # 图标对比度（非文本 UI 元素，按 3:1 要求）
        con = pg.evaluate("""() => {
            const lum = c => {
                const [r, g, b] = c.match(/\\d+/g).slice(0, 3).map(Number).map(v => {
                    v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
                });
                return 0.2126 * r + 0.7152 * g + 0.0722 * b;
            };
            const ratio = (a, b) => {
                const l1 = lum(a), l2 = lum(b);
                return Math.round((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05) * 100) / 100;
            };
            const rows = [...document.querySelectorAll('.wrow')];
            const idle = rows[5].querySelector('.wq-dot');
            const on = rows[0].querySelector('.wq-dot');
            const bg = getComputedStyle(document.body).backgroundColor;
            const cs0 = getComputedStyle(idle), cs1 = getComputedStyle(on);
            return {idle: ratio(cs0.borderTopColor, bg),
                    on: ratio(cs1.backgroundColor, bg),
                    idleRing: cs0.borderTopColor, onFill: cs1.backgroundColor,
                    idleBg: cs0.backgroundColor, ring: cs0.borderTopWidth,
                    size: [cs0.width, cs0.height],
                    cls0: on.className, cls5: idle.className};
        }""")
        print('   对比度:', con)
        check('%s 未选空心圈 >=3:1' % tag, con['idle'] >= 3.0, con['idle'])
        check('%s 已选实心 >=3:1' % tag, con['on'] >= 3.0, con['on'])
        check('%s 未选是空心（无填充）' % tag, con['idleBg'] in ('rgba(0, 0, 0, 0)', 'transparent'), con['idleBg'])
        check('%s 圆圈 15px 圆环' % tag, con['size'] == ['15px', '15px'] and 1.0 <= float(con['ring'][:-2]) <= 2.0,
              (con['size'], con['ring']))
        check('%s 选中后填色' % tag, con['onFill'] != con['idleBg'] and 'rgb' in con['onFill'], con['onFill'])

        # 刷新后保持
        pg.reload()
        pg.wait_for_timeout(1000)
        h4 = head(pg)
        print('   刷新后:', json.dumps(h4, ensure_ascii=False))
        check('%s 刷新后进度保持' % tag, h4['learned'] == after['learned'], (h4['learned'], after['learned']))
        pg.close()

    b.close()

print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
