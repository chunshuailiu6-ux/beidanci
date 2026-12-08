# -*- coding: utf-8 -*-
"""本地 UI 走查：截图 + 收集控制台报错"""
import os
import sys
from playwright.sync_api import sync_playwright

URL = 'http://127.0.0.1:8765/index.html'
OUT = os.path.join(os.path.dirname(__file__), 'shots')
os.makedirs(OUT, exist_ok=True)

errors = []


def shot(page, name):
    p = os.path.join(OUT, name + '.png')
    page.screenshot(path=p)
    print('shot ->', os.path.basename(p))


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    ctx = browser.new_context(
        viewport={'width': 390, 'height': 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        locale='zh-CN',
    )
    page = ctx.new_page()
    page.on('console', lambda m: errors.append(('console:' + m.type, m.text)) if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: errors.append(('pageerror', str(e))))

    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(700)

    print('title:', page.title())
    print('rows on page:', page.locator('.wrow').count())
    print('first word:', page.locator('.wh').first.inner_text())
    print('header:', page.locator('.hd-title h1').first.inner_text(),
          '|', page.locator('.hd-meta .counts').first.inner_text())
    shot(page, '01-study')

    # 展开第一条
    page.locator('.wrow .wmain').first.click()
    page.wait_for_timeout(500)
    print('detail height:', page.locator('.wdetail').first.evaluate('el => el.getBoundingClientRect().height'))
    shot(page, '02-expanded')

    # 标记"认识"
    page.locator('.mk[data-g="2"]').first.click()
    page.wait_for_timeout(350)
    print('row done:', page.locator('.wrow').first.get_attribute('class'))
    shot(page, '03-marked')

    # 收藏：勾选两个本
    page.locator('.wstar').first.click()
    page.wait_for_timeout(450)
    print('sheet books:', page.locator('.pickitem').count())
    shot(page, '04-favsheet')
    page.locator('.pickitem').nth(0).click()
    page.wait_for_timeout(250)
    page.locator('.pickitem').nth(1).click()
    page.wait_for_timeout(400)
    print('favcnt:', page.locator('#favcnt').inner_text())
    shot(page, '05-favsheet-2books')
    page.locator('.sheet-bd').click()
    page.wait_for_timeout(350)
    print('star text:', page.locator('.wstar').first.inner_text().strip())
    shot(page, '06-star-count')

    # 翻页
    page.locator('.pgbtn[data-dir="1"]').click()
    page.wait_for_timeout(500)
    print('pager:', page.locator('.pgnum').inner_text())
    shot(page, '07-page2')

    # 单词本
    page.locator('.tab[data-tab="books"]').click()
    page.wait_for_timeout(600)
    print('book cards:', page.locator('.bcard').count())
    shot(page, '08-books')

    page.locator('.bcard').first.click()
    page.wait_for_timeout(600)
    print('book detail words:', page.locator('.wrow').count())
    shot(page, '09-book-detail')

    # 搜索
    page.locator('.tab[data-tab="search"]').click()
    page.wait_for_timeout(400)
    page.locator('#sq').fill('radia')
    page.wait_for_timeout(500)
    print('search results:', page.locator('.wrow').count())
    shot(page, '10-search')

    # 我的
    page.locator('.tab[data-tab="me"]').click()
    page.wait_for_timeout(500)
    shot(page, '11-me')

    # 深色
    page.locator('[data-act="set-theme"][data-v="dark"]').click()
    page.wait_for_timeout(500)
    shot(page, '12-me-dark')
    page.locator('.tab[data-tab="study"]').click()
    page.wait_for_timeout(500)
    shot(page, '13-study-dark')

    # 单元选择
    page.locator('[data-act="set-theme"][data-v="light"]').click() if page.locator('[data-act="set-theme"]').count() else None
    page.wait_for_timeout(200)
    page.locator('[data-act="pick-unit"]').first.click()
    page.wait_for_timeout(500)
    shot(page, '14-unit-sheet')

    browser.close()

print('---- errors ----')
if not errors:
    print('none')
for e in errors[:30]:
    print(e)
sys.exit(0)
