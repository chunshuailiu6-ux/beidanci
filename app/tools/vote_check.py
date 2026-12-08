# -*- coding: utf-8 -*-
"""验证「按页投票回填板块」是否靠得住（留一法）"""
import io
import json
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8')

full = json.load(io.open(r'D:\beidanci\hongbaoshu_2027_full.json', encoding='utf-8'))
full.sort(key=lambda r: r.get('index') or 0)
for r in full:
    r['g'] = (r.get('group') or '').strip()
    r['u'] = (r.get('unit') or '').strip()
    r['p'] = r.get('page')

known = [r for r in full if r['g']]
unk = [r for r in full if not r['g']]
print('已知 %d / 未知 %d' % (len(known), len(unk)))

# 1. page 与 unit 是否一一对应
by_page = defaultdict(list)
for r in known:
    by_page[r['p']].append(r)
pure_unit = multi_unit = 0
for p, rs in by_page.items():
    us = set((r['g'], r['u']) for r in rs)
    if len(us) == 1:
        pure_unit += 1
    else:
        multi_unit += 1
print('页→(板块,单元) 唯一: %d 页, 跨单元: %d 页' % (pure_unit, multi_unit))

conflicts = [(p, Counter((r['g'], r['u']) for r in rs).most_common(3)) for p, rs in by_page.items() if len(set((r['g'], r['u']) for r in rs)) > 1]
for p, c in sorted(conflicts)[:6]:
    print('   p%-4s %s' % (p, c))

# 2. 留一法：用同页其他已知词预测该词板块
hit = tot = 0.0
unit_hit = unit_tot = 0
for p, rs in by_page.items():
    if len(rs) < 2:
        continue
    for i, r in enumerate(rs):
        others = [x for j, x in enumerate(rs) if j != i]
        c = Counter(x['g'] for x in others)
        if not c:
            continue
        pred = c.most_common(1)[0][0]
        tot += 1
        if pred == r['g']:
            hit += 1
        cu = Counter((x['g'], x['u']) for x in others)
        pred_u = cu.most_common(1)[0][0]
        unit_tot += 1
        if pred_u == (r['g'], r['u']):
            unit_hit += 1
print('\n留一法（同页投票）板块准确率: %d/%d = %.2f%%' % (hit, tot, 100 * hit / tot))
print('留一法（同页投票）板块+单元准确率: %d/%d = %.2f%%' % (unit_hit, unit_tot, 100 * unit_hit / unit_tot))

# 3. 未知词能被同页投票覆盖多少
cover = nocover = 0
nocover_pages = Counter()
for r in unk:
    others = [x for x in known if x['p'] == r['p']]
    if others:
        cover += 1
    else:
        nocover += 1
        nocover_pages[r['p']] += 1
print('\n未知词中：同页有已知词的 %d，整页都缺的 %d' % (cover, nocover))
print('整页全缺的页:', dict(nocover_pages))

# 4. 整页全缺的页，用相邻页（前后各找最近有已知词的页）推断
page_ids = sorted(by_page)
def nearest_known(p, step):
    q = p
    for _ in range(40):
        q += step
        if q in by_page:
            return q
    return None
print('\n整页全缺页的邻居推断:')
for p in sorted(nocover_pages):
    lo, hi = nearest_known(p, -1), nearest_known(p, 1)
    lo_s = Counter(r['g'] for r in by_page[lo]).most_common(1)[0][0] if lo else '-'
    hi_s = Counter(r['g'] for r in by_page[hi]).most_common(1)[0][0] if hi else '-'
    lo_u = Counter(r['u'] for r in by_page[lo]).most_common(1)[0][0] if lo else '-'
    hi_u = Counter(r['u'] for r in by_page[hi]).most_common(1)[0][0] if hi else '-'
    same = '一致' if (lo_s, lo_u) == (hi_s, hi_u) else '不一致'
    print('  p%-4s(%2d词) 前一页 p%s=%s/%s  后一页 p%s=%s/%s  → %s' %
          (p, nocover_pages[p], lo, lo_s, lo_u, hi, hi_s, hi_u, same))
