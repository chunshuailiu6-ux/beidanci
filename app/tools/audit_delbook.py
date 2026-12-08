# -*- coding: utf-8 -*-
"""删单词本：只丢「词在意本里」这层关系，进度不动；删完能撤销"""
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


SNAP = """() => {
    const s = window.Store.s();
    return {
        books: s.books.map(b => b.name),
        rev: Object.keys(s.rev).length,
        fav: Object.keys(s.fav).length,
        times: window.Store.favTotal(),
        row0: (document.querySelector('.wstar .cnt') || {}).textContent || ''
    };
}"""


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844})
    pg.goto(URL)
    pg.evaluate("() => localStorage.clear()")
    pg.reload()
    pg.wait_for_timeout(900)

    setup = pg.evaluate("""() => {
        const S = window.Store, D = window.Dict;
        S.reset();
        const ids = D.wordsInUnit(D.unitsOfGroup(0)[0].ui).slice(0, 3).map(w => w[0]);
        const [w1, w2, w3] = ids;
        S.review(w1, 2); S.review(w2, 2); S.review(w3, 1);
        S.addFav(w1, 'b1');            // 只在生词本
        S.addFav(w2, 'b1'); S.addFav(w2, 'b2');   // 两个本
        S.addFav(w3, 'b2');            // 只在难词
        S.flush();
        return {ids: ids, rev: Object.keys(S.s().rev).length, times: S.favTotal(),
                b1: S.bookWords('b1'), b2: S.bookWords('b2')};
    }""")
    print('初始:', json.dumps(setup, ensure_ascii=False))
    before = pg.evaluate(SNAP)
    check('初始状态', before['rev'] == 3 and before['times'] == 4, before)
    check('生词本有 2 词', len(setup['b1']) == 2, setup['b1'])

    # 单词本 → 生词本 → 更多 → 删除
    pg.evaluate("""() => { document.querySelector('.tab[data-tab="books"]').click(); }""")
    pg.wait_for_timeout(600)
    pg.locator('[data-act="open-book"][data-book="b1"]').first.click()
    pg.wait_for_timeout(600)
    pg.locator('[data-act="book-menu"][data-book="b1"]').first.click()
    pg.wait_for_timeout(500)
    pg.locator('[data-act="del-book"]').click()
    pg.wait_for_timeout(700)
    dlg = pg.locator('.sheet').inner_text()
    print('确认框:', dlg.replace('\n', ' | '))
    check('确认框说清影响词数', '2 个词' in dlg and '1 个只在这个本里' in dlg, dlg[:120])
    check('确认框说明进度不受影响', '学习进度不受影响' in dlg, dlg[:120])
    check('确认框提到可撤销', '撤销' in dlg, dlg[:120])

    pg.locator('[data-act="prompt-ok"]').click()
    pg.wait_for_timeout(900)
    gone = pg.evaluate(SNAP)
    print('删除后:', json.dumps(gone, ensure_ascii=False))
    check('本子没了', gone['books'] == ['难词'], gone['books'])
    check('学习进度一条没少', gone['rev'] == 3, gone['rev'])
    check('收藏次数从 4 变 2', gone['times'] == 2, gone['times'])
    check('只留在另一个本的词还在', gone['fav'] == 2, gone['fav'])
    toast = pg.locator('.toast').inner_text()
    print('撤销提示:', toast)
    check('有撤销按钮', '撤销' in toast, toast)

    # 撤销
    pg.locator('[data-act="toast-undo"]').click()
    pg.wait_for_timeout(800)
    back = pg.evaluate(SNAP)
    print('撤销后:', json.dumps(back, ensure_ascii=False))
    check('本子回来了', back['books'] == ['生词本', '难词'], back['books'])
    check('收藏关系全回来', back['times'] == 4 and back['fav'] == 3, back)
    check('进度没被影响', back['rev'] == 3, back['rev'])
    detail = pg.evaluate("""() => ({b1: window.Store.bookWords('b1'), b2: window.Store.bookWords('b2')})""")
    check('两个本成员一致', sorted(detail['b1']) == sorted(setup['b1'])
          and sorted(detail['b2']) == sorted(setup['b2']), detail)

    # 刷新后仍是恢复后的状态
    pg.reload()
    pg.wait_for_timeout(1000)
    kept = pg.evaluate(SNAP)
    check('撤销结果已落盘', kept['books'] == ['生词本', '难词'] and kept['times'] == 4, kept)

    # 单词本顺序（撤销要放回原位）：删中间那个试验
    mid = pg.evaluate("""() => {
        const S = window.Store;
        const nb = S.createBook('中间本');
        S.addFav(134, nb.id); S.flush();
        return {id: nb.id, order: S.books().map(b => b.name)};
    }""")
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("""() => { document.querySelector('.tab[data-tab="books"]').click(); }""")
    pg.wait_for_timeout(500)
    pg.evaluate("""(id) => {
        document.querySelector('[data-act="open-book"][data-book="' + id + '"]').click();
        return 1;
    }""", mid['id'])
    pg.wait_for_timeout(600)
    pg.evaluate("""(id) => {
        document.querySelector('[data-act="book-menu"][data-book="' + id + '"]').click();
        return 1;
    }""", mid['id'])
    pg.wait_for_timeout(500)
    pg.locator('[data-act="del-book"]').click()
    pg.wait_for_timeout(700)
    pg.locator('[data-act="prompt-ok"]').click()
    pg.wait_for_timeout(800)
    pg.locator('[data-act="toast-undo"]').click()
    pg.wait_for_timeout(700)
    order = pg.evaluate("""() => window.Store.books().map(b => b.name)""")
    print('删中间本再撤销:', order)
    check('撤销后顺序还原', order == mid['order'], (mid['order'], order))

    b.close()

print('\n失败项：' + (', '.join(FAIL) if FAIL else '无'))
