# -*- coding: utf-8 -*-
"""验证备份：导出 → 清空 → 从备份恢复，数据完整回来"""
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


def snap(pg):
    return pg.evaluate("""() => {
        const s = window.Store.s();
        return {favWords: Object.keys(s.fav).length,
                favTimes: window.Store.favTotal(),
                revWords: Object.keys(s.rev).length,
                books: s.books.map(b => b.name),
                perPage: s.set.perPage, theme: s.set.theme};
    }""")


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844})
    pg.goto(URL)
    pg.evaluate("() => { localStorage.clear(); }")
    pg.reload()
    pg.wait_for_timeout(900)

    # 造点数据：3 个已学 + 1 个词收进两个本
    pg.evaluate("""() => {
        window.Store.reset();
        const ids = window.Dict.wordsInUnit(window.Dict.unitsOfGroup(0)[0].ui).slice(0, 3).map(w => w[0]);
        ids.forEach(i => window.Store.review(i, 2));
        window.Store.toggleFav(ids[0], 'b1');
        window.Store.toggleFav(ids[0], 'b2');
        window.Store.set({perPage: 30});
        window.Store.flush();
        return 1;
    }""")
    pg.reload()
    pg.wait_for_timeout(1000)
    before = snap(pg)
    print('备份前:', json.dumps(before, ensure_ascii=False))
    check('造数据成功', before['revWords'] == 3 and before['favTimes'] == 2, before)

    # 我的 → 导出 → 保存到下载
    pg.evaluate("""() => { document.querySelector('.tab[data-tab="me"]').click(); }""")
    pg.wait_for_timeout(500)
    check('我的页有导出按钮', pg.locator('[data-act="bk-export"]').count() == 1)
    pg.locator('[data-act="bk-export"]').click()
    pg.wait_for_timeout(500)
    sheet_txt = pg.locator('.sheet').inner_text()
    print('导出弹层:', sheet_txt.replace('\n', ' | ')[:120])
    check('弹层显示统计', '已学 3' in sheet_txt and 'KB' in sheet_txt, sheet_txt[:80])
    pg.locator('[data-act="bk-do-save"]').click()
    pg.wait_for_timeout(600)
    toast1 = pg.locator('.toast').inner_text()
    print('toast:', toast1)
    check('保存成功提示', '已保存' in toast1, toast1)

    saved = pg.evaluate("""() => {
        const out = [];
        for (let i = 0; i < localStorage.length; i++) {
            const k = localStorage.key(i);
            if (k.indexOf('bkjson:') === 0) out.push({name: k.slice(7), len: (localStorage.getItem(k)||'').length});
        }
        return out;
    }""")
    print('已存备份:', saved)
    check('生成备份文件', len(saved) == 1 and saved[0]['len'] > 200, saved)
    name = saved[0]['name'] if saved else ''

    # 备份内容本身要能解析，且字段齐全
    body = pg.evaluate("""(n) => localStorage.getItem('bkjson:' + n)""", name)
    obj = json.loads(body)
    check('备份含收藏', len(obj.get('fav', {})) == 1, list(obj.get('fav', {}).keys()))
    check('备份含进度', len(obj.get('rev', {})) == 3, len(obj.get('rev', {})))
    check('备份含设置', obj.get('set', {}).get('perPage') == 30, obj.get('set'))

    # 清空 → 确认真的空了
    pg.evaluate("""() => { window.Store.reset(); window.Store.flush(); location.reload(); }""")
    pg.wait_for_timeout(1400)
    after_reset = snap(pg)
    print('清空后:', json.dumps(after_reset, ensure_ascii=False))
    check('已清空', after_reset['revWords'] == 0 and after_reset['favTimes'] == 0, after_reset)

    # 恢复：我的 → 恢复 → 选备份 → 确认
    pg.evaluate("""() => { document.querySelector('.tab[data-tab="me"]').click(); }""")
    pg.wait_for_timeout(400)
    pg.locator('[data-act="bk-import"]').click()
    pg.wait_for_timeout(500)
    rows = pg.locator('[data-act="bk-restore"]')
    print('恢复弹层列出:', rows.count(), '份')
    check('列出备份', rows.count() >= 1, rows.count())
    rows.first.click()
    pg.wait_for_timeout(500)
    confirm_txt = pg.locator('.sheet').inner_text()
    print('确认框:', confirm_txt.replace('\n', ' | ')[:110])
    check('确认框说明覆盖内容', '覆盖' in confirm_txt and '3 词' in confirm_txt, confirm_txt[:90])
    pg.locator('[data-act="prompt-ok"]').click()
    pg.wait_for_timeout(900)
    restored = snap(pg)
    print('恢复后:', json.dumps(restored, ensure_ascii=False))
    check('进度恢复', restored['revWords'] == 3, restored['revWords'])
    check('收藏恢复', restored['favTimes'] == 2 and restored['favWords'] == 1, restored)
    check('设置恢复', restored['perPage'] == 30, restored['perPage'])

    # 刷新后仍在（写进 state.json / localStorage）
    pg.reload()
    pg.wait_for_timeout(1000)
    kept = snap(pg)
    check('刷新后保持', kept['revWords'] == 3 and kept['favTimes'] == 2, kept)

    # 坏数据要被挡住
    bad = pg.evaluate("""() => {
        try { window.Store.importObj({hello: 1}); return 'accepted'; }
        catch (e) { return e.message; }
    }""")
    print('坏数据:', bad)
    check('拒绝无效备份', bad != 'accepted', bad)

    # 坏 URL 的 JSON 不影响现有数据
    pg.evaluate("""() => { window.__onBackupPick('{oops'); }""")
    pg.wait_for_timeout(400)
    check('坏 JSON 不破坏数据', snap(pg)['revWords'] == 3, snap(pg)['revWords'])

    b.close()

print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
