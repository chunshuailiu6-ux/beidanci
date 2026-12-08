# -*- coding: utf-8 -*-
"""把「未标注」的词按同页投票归回板块，单元统一放「补充词」

依据：红宝书按页连续编排，同一页的词必属同一板块（留一法验证 99.8%）。
只判定板块，不猜单元 —— 单元准确率只有 93%，硬塞会把词塞错单元。
"""
import io
import json
import os
import shutil
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8')

FULL = r'D:\beidanci\hongbaoshu_2027_full.json'
BAK = FULL + '.bak'
NEW_UNIT = '补充词'

rows = json.load(io.open(FULL, encoding='utf-8'))
rows.sort(key=lambda r: r.get('index') or 0)

def gname(r):
    return (r.get('group') or '').strip()

known = [r for r in rows if gname(r)]
unknown = [r for r in rows if not gname(r)]
print('已知 %d / 未标注 %d' % (len(known), len(unknown)))

page_votes = defaultdict(Counter)      # page -> Counter(group)
for r in known:
    page_votes[r.get('page')][gname(r)] += 1

# 每组现有单元名：字母分单元的（超纲词 A..Y）按首字母归位，其余进「补充词」
group_units = defaultdict(set)
for r in known:
    group_units[gname(r)].add((r.get('unit') or '').strip())

def letter_mode(g):
    us = {u for u in group_units.get(g, set()) if u}
    return bool(us) and all(len(u) == 1 and u.isalpha() and u.isupper() for u in us)

def pick_unit(word, g):
    if letter_mode(g):
        letter = word[:1].upper()
        if letter in group_units[g]:
            return letter
    return NEW_UNIT

ks = sorted(known, key=lambda r: r['index'])
kids = [r['index'] for r in ks]
import bisect

def nearest(idx, step):
    i = bisect.bisect_left(kids, idx)
    j = i - 1 if step < 0 else i
    if 0 <= j < len(ks):
        return ks[j]
    return None

assigned = Counter()
low_conf = []
for r in unknown:
    pg = page_votes.get(r.get('page'), {})
    votes = Counter()
    for g, c in pg.items():
        votes[g] += 2 * c                     # 同页证据权重更高
    for step in (-1, 1):
        nb = nearest(r['index'], step)
        if nb:
            votes[gname(nb)] += 1

    if not votes:
        r['group'] = '基础词'                  # 极端兜底：整本词都没有同页/邻域依据
        r['unit'] = pick_unit(r['word'], r['group'])
        assigned[r['group']] += 1
        low_conf.append((r['index'], r['word'], '无依据→基础词'))
        continue

    if pg:
        best, n = votes.most_common(1)[0]
    else:
        # 整页都没有已知词：按阅读顺序，取后面那一词的板块（该板块接下来还要延续很多页）
        after = nearest(r['index'], 1)
        best = gname(after) if after else votes.most_common(1)[0][0]
        n = 1
    total = sum(votes.values())
    r['group'] = best
    r['unit'] = pick_unit(r['word'], best)
    assigned[best] += 1
    if n / total < 0.6:
        low_conf.append((r['index'], r['word'], '低置信 %s (%d/%d)' % (best, n, total)))

print('\n回填结果:')
for g, c in assigned.most_common():
    print('  %-6s %4d 词 → %s' % (g, c, NEW_UNIT))
print('低置信/无依据: %d' % len(low_conf))
for i, w, why in low_conf[:12]:
    print('   #%-5d %-16s %s' % (i, w, why))

if not os.path.exists(BAK):
    shutil.copyfile(FULL, BAK)
    print('\n已备份原文件 →', BAK)

with io.open(FULL, 'w', encoding='utf-8') as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)

final = Counter(gname(r) for r in rows)
print('\n最终板块统计:', dict(final), '合计', sum(final.values()))
print('仍未标注:', final.get('', 0))
