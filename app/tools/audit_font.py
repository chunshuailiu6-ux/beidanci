# -*- coding: utf-8 -*-
"""确认词头/音标已经换成方正无衬线，且没把行撑高、没横向溢出"""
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
    for vw, vh in ((390, 844), (288, 519)):
        print('\n== %d×%d ==' % (vw, vh))
        pg = b.new_page(viewport={'width': vw, 'height': vh}, device_scale_factor=2)
        pg.goto(URL)
        pg.evaluate("() => { localStorage.clear(); }")
        pg.reload()
        pg.wait_for_timeout(900)
        pg.evaluate("""() => { window.Store.reset(); window.Store.set({theme:'light', perPage:20}); location.reload(); }""")
        pg.wait_for_timeout(1200)

        d = pg.evaluate("""() => {
            const rows = [...document.querySelectorAll('.wrow')];
            const wh = rows[0].querySelector('.wh');
            const ph = rows[0].querySelector('.wph');
            const cs = getComputedStyle(wh), cp = getComputedStyle(ph);
            const hs = rows.map(r => Math.round(r.getBoundingClientRect().height));
            const wrap = rows.filter(r => r.querySelector('.whead').getBoundingClientRect().height > 30).length;
            const clip = rows.filter(r => { const e = r.querySelector('.wh'); return e.scrollWidth > e.clientWidth + 1; }).length;
            return {whFont: cs.fontFamily, whWeight: cs.fontWeight, whSize: cs.fontSize,
                    whStyle: cs.fontStyle, whLh: cs.lineHeight,
                    phFont: cp.fontFamily, phStyle: cp.fontStyle, phSize: cp.fontSize,
                    rowH: hs.slice(0, 6), maxRowH: Math.max(...hs), minRowH: Math.min(...hs),
                    wrapped: wrap, clipped: clip,
                    docW: document.documentElement.scrollWidth, iw: innerWidth,
                    wordW: Math.round(wh.getBoundingClientRect().width),
                    serif: cs.fontFamily.indexOf('Instrument') >= 0};
        }""")
        print('   ', json.dumps(d, ensure_ascii=False))
        check('%dx%d 词头不是衬线体' % (vw, vh), ('Roboto' in d['whFont'] or 'Noto Sans' in d['whFont']
                                                 or 'YaHei' in d['whFont'] or 'Arial' in d['whFont']), d['whFont'])
        check('%dx%d 音标不是斜体' % (vw, vh), d['phStyle'] == 'normal', d['phStyle'])
        check('%dx%d 音标同样无衬线' % (vw, vh), d['phFont'] == d['whFont'], (d['phFont'], d['whFont']))
        check('%dx%d 行高没被撑开（<=76）' % (vw, vh), d['maxRowH'] <= 76, (d['minRowH'], d['maxRowH']))
        check('%dx%d 词头没有换行' % (vw, vh), d['wrapped'] == 0, d['wrapped'])
        check('%dx%d 词头没有被截断' % (vw, vh), d['clipped'] == 0, d['clipped'])
        check('%dx%d 无横向溢出' % (vw, vh), d['docW'] <= d['iw'] + 1, (d['docW'], d['iw']))

        # 音标只在实在挤不下时才省略（390 宽不该省略）
        trunc = pg.evaluate("""() => [...document.querySelectorAll('.wph')]
            .filter(e => e.scrollWidth > e.clientWidth + 1)
            .map(e => e.textContent)""")
        print('    被省略的音标:', trunc)
        if vw >= 390:
            check('%dx%d 宽屏下音标不省略' % (vw, vh), not trunc, trunc)
        else:
            check('%dx%d 窄屏最多省略 1 条音标' % (vw, vh), len(trunc) <= 1, trunc)

        # 展开详情里的音标/例句字体
        pg.locator('.wrow .wexp').first.click()
        pg.wait_for_timeout(600)
        det = pg.evaluate("""() => {
            const q = document.querySelector('.wdetail .quote');
            const ps = [...document.querySelectorAll('.wdetail .sense .txt')];
            const g = el => el ? getComputedStyle(el).fontFamily : null;
            return {quote: g(q), quoteItalic: q ? getComputedStyle(q).fontStyle : null,
                    phone: ps.length ? g(ps[0]) : null,
                    pos: g(document.querySelector('.wdetail .pos'))};
        }""")
        print('    详情字体:', json.dumps(det, ensure_ascii=False))
        check('%dx%d 例句无衬线' % (vw, vh), det['quote'] and 'Instrument' not in det['quote'], det['quote'])
        check('%dx%d 详情音标无衬线' % (vw, vh), det['phone'] and 'Instrument' not in det['phone'], det['phone'])
        pg.close()
    b.close()

print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
