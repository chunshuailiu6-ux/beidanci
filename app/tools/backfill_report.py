# -*- coding: utf-8 -*-
"""回填（423 个未标注词）去了哪里：对比 .bak 与现在的分组"""
import io
import json
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
NEW = r'D:\beidanci\hongbaoshu_2027_full.json'
OLD = r'D:\beidanci\hongbaoshu_2027_full.json.bak'


def load(p):
    with io.open(p, encoding='utf-8') as f:
        d = json.load(f)
    return d if isinstance(d, list) else d.get('words') or d.get('data')


old, new = load(OLD), load(NEW)
print('旧 %d 条 / 新 %d 条' % (len(old), len(new)))
print('字段样例:', list(old[0].keys()))


def key(w):
    return w.get('word') or w.get('w')


def grp(w):
    return (w.get('group') or w.get('板块') or '').strip()


unlabeled = [w for w in old if not grp(w)]
print('旧数据里未标注:', len(unlabeled))

newmap = {}
for w in new:
    newmap.setdefault(key(w), w)

moved = Counter()
missing = 0
for w in unlabeled:
    nw = newmap.get(key(w))
    if not nw:
        missing += 1
        continue
    moved[grp(nw) or '(仍空)'] += 1
print('回填后落点:', dict(moved), '| 找不到:', missing)
print()

units = Counter()
for w in new:
    units[(grp(w), (w.get('unit') or w.get('单元') or '').strip())] += 1
print('各板块单元数:')
for g in sorted({k[0] for k in units}):
    us = sorted({u for (gg, u) in units if gg == g})
    print('  %-6s %2d 个单元: %s' % (g, len(us), ' '.join(us[:30])))

print()
print('补充词单元词数:', {g: n for (g, u), n in units.items() if u == '补充词'})
print()

# 回填词的落点细分
detail = Counter()
ex = {}
for w in unlabeled:
    nw = newmap.get(key(w))
    if not nw:
        continue
    k = (grp(nw), (nw.get('unit') or '').strip())
    detail[k] += 1
    ex.setdefault(k, []).append(key(w))
print('回填词落点细分（前 12）:')
for (g, u), n in detail.most_common(12):
    print('  %-6s %-6s %3d 词  %s' % (g, u, n, '、'.join(ex[(g, u)][:5])))

pages = [w.get('page') or 0 for w in unlabeled]
print()
print('回填词的页码范围: %d – %d，共 %d 个页面' % (min(pages), max(pages), len(set(pages))))

