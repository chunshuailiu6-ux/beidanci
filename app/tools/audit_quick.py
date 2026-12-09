# -*- coding: utf-8 -*-
"""验证新模型：默认全部「已学」；点整行 = 标生词（圆变实心、已学 −1、进度条退回一格）
   右下角「展开」按钮单独管展开，不影响生词标记"""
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
    return pg.evaluate("""() => {
        const r = document.querySelector('.wrow');
        const txt = document.querySelector('.hd-meta .counts').textContent.trim();
        const m = txt.match(/已学\\s*(\\d+)\\s*\\/\\s*(\\d+)/) || [];
        return {
            counts: txt,
            learned: document.querySelector('.hd-meta .counts b').textContent,
            total: m[2] || '',
            barW: document.querySelector('.hd-meta .bar > i').style.width,
            barPx: Math.round(document.querySelector('.hd-meta .bar > i').getBoundingClientRect().width),
            rowOpen: r.classList.contains('open'),
            dotOn: r.querySelector('.wq-dot').classList.contains('on'),
            rowDone: r.classList.contains('done'),
            chip: r.querySelector('.wexp').textContent.trim(),
            rowW: Math.round(r.querySelector('.wmain').getBoundingClientRect().width),
            rowH: Math.round(r.querySelector('.wmain').getBoundingClientRect().height),
            docW: document.documentElement.scrollWidth,
            iw: innerWidth
        };
    }""")


def n(x):
    try:
        return int(x)
    except Exception:
        return -999


with sync_playwright() as p:
    b = p.chromium.launch()
    for vw, vh, tag in ((390, 844, '390×844'), (288, 519, '288×519 小屏')):
        print('\n== %s ==' % tag)
        pg = b.new_page(viewport={'width': vw, 'height': vh}, device_scale_factor=2)
        pg.goto(URL)
        pg.evaluate("() => { localStorage.clear(); }")
        pg.reload()
        pg.wait_for_timeout(900)
        pg.evaluate("""() => { window.Store.reset(); window.Store.set({theme:'light', perPage:20}); location.reload(); }""")
        pg.wait_for_timeout(1200)

        h0 = head(pg)
        print('   初始:', json.dumps(h0, ensure_ascii=False))
        T = n(h0['total'])
        check('%s 无横向溢出' % tag, h0['docW'] <= h0['iw'] + 1, (h0['docW'], h0['iw']))
        check('%s 整行可点（>=44 高）' % tag, h0['rowW'] >= 240 and h0['rowH'] >= 44, (h0['rowW'], h0['rowH']))
        check('%s 默认全部已学' % tag, n(h0['learned']) == T and T > 0, h0['counts'])
        check('%s 默认圆是空心' % tag, not h0['dotOn'], h0['dotOn'])
        check('%s 默认没生词' % tag, '生词' not in h0['counts'], h0['counts'])
        check('%s 进度条满格' % tag, h0['barW'] in ('100%',), h0['barW'])
        check('%s 按钮写着「展开」' % tag, h0['chip'] == '展开', h0['chip'])

        # 点整行 → 标生词，且不展开
        pg.locator('.wrow .wmain').first.click()
        pg.wait_for_timeout(500)
        h1 = head(pg)
        print('   点整行:', json.dumps(h1, ensure_ascii=False))
        check('%s 点整行没有展开' % tag, not h1['rowOpen'], h1['rowOpen'])
        check('%s 圆圈变实心' % tag, h1['dotOn'], h1['dotOn'])
        check('%s 行带上生词标记' % tag, h1['rowDone'], h1['rowDone'])
        check('%s 已学 −1' % tag, n(h1['learned']) == T - 1, h1['counts'])
        check('%s 同时显示生词 1' % tag, '生词 1' in h1['counts'], h1['counts'])
        check('%s 进度条退回一格' % tag, h1['barPx'] < h0['barPx'], (h0['barPx'], h1['barPx']))

        # 再点一下取消
        pg.locator('.wrow .wmain').first.click()
        pg.wait_for_timeout(500)
        h2 = head(pg)
        check('%s 再点恢复已学' % tag, n(h2['learned']) == T and not h2['dotOn'], h2['counts'])
        check('%s 生词归零' % tag, '生词' not in h2['counts'], h2['counts'])

        # 「展开」按钮：展开 / 收起，且不改变标记
        pg.locator('.wrow .wexp').first.click()
        pg.wait_for_timeout(650)
        h3 = head(pg)
        print('   点展开:', json.dumps(h3, ensure_ascii=False))
        check('%s 展开了详情' % tag, h3['rowOpen'], h3['rowOpen'])
        check('%s 按钮变「收起」' % tag, h3['chip'] == '收起', h3['chip'])
        check('%s 展开不算生词' % tag, n(h3['learned']) == T, h3['counts'])
        detail_h = pg.evaluate("""() => Math.round(document.querySelector('.wrow .wdetail').getBoundingClientRect().height)""")
        check('%s 详情有高度' % tag, detail_h > 60, detail_h)
        pg.locator('.wrow .wexp').first.click()
        pg.wait_for_timeout(650)
        h4 = head(pg)
        check('%s 再点收起' % tag, not h4['rowOpen'] and h4['chip'] == '展开', (h4['rowOpen'], h4['chip']))

        # 星标不该触发标记
        pg.locator('.wrow .wstar').first.click()
        pg.wait_for_timeout(500)
        check('%s 点星标不误标生词' % tag, n(head(pg)['learned']) == T, head(pg)['counts'])
        pg.locator('.sheet-bd').click(position={'x': 8, 'y': 8})
        pg.wait_for_timeout(400)

        # 连续点 3 行
        for i in range(3):
            pg.locator('.wrow .wmain').nth(i).click()
            pg.wait_for_timeout(280)
        h5 = head(pg)
        check('%s 连点 3 行 → 已学 −3' % tag, n(h5['learned']) == T - 3, h5['counts'])
        check('%s 连点 3 行 → 生词 3' % tag, '生词 3' in h5['counts'], h5['counts'])

        # 详情面板的三个标记：不认识 → 生词；认识 → 还原
        row4 = pg.locator('.wrow').nth(4)
        row4.locator('.wexp').click()
        pg.wait_for_timeout(650)
        before = n(head(pg)['learned'])
        row4.locator('.mk[data-g="0"]').click()
        pg.wait_for_timeout(400)
        mid = head(pg)
        check('%s 面板「不认识」→ 已学 −1' % tag, n(mid['learned']) == before - 1, (before, mid['learned']))
        check('%s 面板「不认识」→ 圆变实心' % tag,
              pg.evaluate("""() => document.querySelectorAll('.wrow')[4].querySelector('.wq-dot').classList.contains('on')"""),
              'dot')
        row4.locator('.mk[data-g="2"]').click()
        pg.wait_for_timeout(400)
        after = head(pg)
        check('%s 面板「认识」→ 回到已学' % tag, n(after['learned']) == before, (before, after['learned']))

        # 布局：行高不变、展开按钮在右下角、不与星标重叠、展开后位置不动
        geo = pg.evaluate("""() => {
            const r = document.querySelector('.wrow');
            const m = r.querySelector('.wmain').getBoundingClientRect();
            const c = r.querySelector('.wexp').getBoundingClientRect();
            const s = r.querySelector('.wstar').getBoundingClientRect();
            const d = r.querySelector('.wq-dot').getBoundingClientRect();
            const def = r.querySelector('.wdef');
            const range = document.createRange();
            range.selectNodeContents(def);
            const textRight = range.getBoundingClientRect().right;
            return {rowH: Math.round(r.getBoundingClientRect().height),
                    rightGap: Math.round(m.right - c.right),
                    bottomGap: Math.round(m.bottom - c.bottom),
                    chipW: Math.round(c.width), chipH: Math.round(c.height),
                    chipRel: Math.round(c.top - r.getBoundingClientRect().top),
                    chipStarOverlap: !(c.right <= s.left + 1 || c.top >= s.bottom - 1),
                    chipDotOverlap: !(c.right <= d.left + 1 || c.top >= d.bottom - 1),
                    defClear: textRight <= c.left + 1};
        }""")
        print('   布局:', json.dumps(geo, ensure_ascii=False))
        check('%s 行高没被撑大' % tag, geo['rowH'] <= 76, geo['rowH'])
        check('%s 按钮贴着右下角' % tag, 0 <= geo['rightGap'] <= 14 and 0 <= geo['bottomGap'] <= 12,
              (geo['rightGap'], geo['bottomGap']))
        check('%s 按钮够大（>=42×24）' % tag, geo['chipW'] >= 42 and geo['chipH'] >= 24, (geo['chipW'], geo['chipH']))
        check('%s 不与星标/圆圈重叠' % tag, not geo['chipStarOverlap'] and not geo['chipDotOverlap'], geo)
        check('%s 释义不压按钮' % tag, geo['defClear'], geo['defClear'])

        # 展开后按钮原地不动（否则收起要点两下）
        pg.locator('.wrow .wexp').first.click()
        pg.wait_for_timeout(700)
        after_open = pg.evaluate("""() => {
            const c = document.querySelector('.wrow .wexp').getBoundingClientRect();
            const rr = document.querySelector('.wrow').getBoundingClientRect();
            return {rel: Math.round(c.top - rr.top), h: Math.round(rr.height)};
        }""")
        check('%s 展开后按钮不跑位' % tag, abs(after_open['rel'] - geo['chipRel']) <= 2,
              (geo['chipRel'], after_open['rel']))
        check('%s 展开的是详情不是摘要' % tag, after_open['h'] > geo['rowH'] + 80, after_open['h'])
        pg.locator('.wrow .wexp').first.click()
        pg.wait_for_timeout(700)

        # 圆圈对比度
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
            return {idle: ratio(cs0.borderTopColor, bg), on: ratio(cs1.backgroundColor, bg),
                    idleBg: cs0.backgroundColor, ring: cs0.borderTopWidth,
                    size: [cs0.width, cs0.height], onFill: cs1.backgroundColor};
        }""")
        print('   对比度:', json.dumps(con, ensure_ascii=False))
        check('%s 空心圈 >=3:1' % tag, con['idle'] >= 3.0, con['idle'])
        check('%s 实心 >=3:1' % tag, con['on'] >= 3.0, con['on'])
        check('%s 没标是空心' % tag, con['idleBg'] in ('rgba(0, 0, 0, 0)', 'transparent'), con['idleBg'])
        check('%s 圆圈 15px' % tag, con['size'] == ['15px', '15px'], con['size'])
        check('%s 标了填色' % tag, con['onFill'] != con['idleBg'] and 'rgb' in con['onFill'], con['onFill'])

        # 刷新后保持
        pg.reload()
        pg.wait_for_timeout(1000)
        h6 = head(pg)
        check('%s 刷新后标记保持' % tag, n(h6['learned']) == n(after['learned']), (h6['learned'], after['learned']))

        # 生词筛选：只剩标过的词
        pg.locator('.fbtn[data-f="sp"]').click()
        pg.wait_for_timeout(500)
        sp = pg.evaluate("""() => ({rows: document.querySelectorAll('.wrow').length,
            on: [...document.querySelectorAll('.wq-dot')].every(d => d.classList.contains('on')),
            counts: document.querySelector('.hd-meta .counts').textContent.trim()})""")
        print('   生词筛选:', json.dumps(sp, ensure_ascii=False))
        check('%s 生词筛选只留标过的词' % tag, sp['rows'] == 3 and sp['on'], sp)
        pg.locator('.fbtn[data-f="all"]').click()
        pg.wait_for_timeout(400)

        # 「我的」页的四个数要和列表口径对得上
        pg.locator('.tab[data-tab="me"]').click()
        pg.wait_for_timeout(600)
        st = pg.evaluate("""() => [...document.querySelectorAll('.stat')].map(e => ({
            k: e.querySelector('span').textContent, v: +e.querySelector('b').textContent}))""")
        print('   我的:', json.dumps(st, ensure_ascii=False))
        d = {x['k']: x['v'] for x in st}
        size = pg.evaluate("""() => window.Dict.size""")
        flagged = pg.evaluate("""() => Object.keys(window.Store.s().rev).length""")
        check('%s 我的：已学 = 词库 − 生词' % tag, d.get('已学词条') == size - flagged, (d, size, flagged))
        check('%s 我的：生词数对得上' % tag, d.get('生词') == flagged, (d.get('生词'), flagged))
        pg.locator('.tab[data-tab="study"]').click()
        pg.wait_for_timeout(500)
        pg.close()

    b.close()

print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
