# -*- coding: utf-8 -*-
"""查清「未知/未标注」板块的词到底是怎么来的"""
import io
import json
import os
import re
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')

BASE = r'D:\beidanci'
full = json.load(io.open(os.path.join(BASE, 'hongbaoshu_2027_full.json'), encoding='utf-8'))
full.sort(key=lambda r: r.get('index') or 0)

groups = Counter(r.get('group') or '∅' for r in full)
print('板块分布:', dict(groups))
print('总计:', len(full))

unk = [r for r in full if (r.get('group') or '') in ('未知', '', None)]
print('\n=== 未标注词 %d 个 ===' % len(unk))
print('index 范围:', unk[0]['index'], '→', unk[-1]['index'])
print('页码范围:', min(r['page'] for r in unk), '→', max(r['page'] for r in unk))

# 页码分布：未知词落在哪些页
pages = Counter(r['page'] for r in unk)
allp = Counter(r['page'] for r in full)
print('\n未知词分布最多的页（页:未知数/该页总数）:')
for p, c in pages.most_common(12):
    print('  p%-4s %3d / %3d' % (p, c, allp[p]))
print('涉及页码数:', len(pages), '| 全书页码数:', len(allp))

# 未知页占比：这些页里有多少词是未知的
print('\n整页几乎全是未知词的页（>70%）:')
bad_pages = sorted(p for p, c in pages.items() if c / allp[p] > 0.7)
for p in bad_pages:
    print('  p%-4s 未知 %d / 共 %d' % (p, pages[p], allp[p]))
print('这类页共 %d 页，占 %d 个未知词' % (len(bad_pages), sum(pages[p] for p in bad_pages)))

print('\n=== 形态特征 ===')
feats = {
    '含空格/词组': lambda w: ' ' in w,
    '含连字符': lambda w: '-' in w,
    '首字母大写': lambda w: w[:1].isupper(),
    '含括号': lambda w: '(' in w or '（' in w,
    '纯小写单词': lambda w: bool(re.fullmatch(r'[a-z]+', w)),
    '长度>=12': lambda w: len(w) >= 12,
}
for k, f in feats.items():
    n = sum(1 for r in unk if f(r['word']))
    print('  %-12s %4d  (%.0f%%)' % (k, n, 100 * n / len(unk)))

print('\n样例 25 个:')
for r in unk[:25]:
    print('  #%-5d p%-4d %-22s %s' % (r['index'], r['page'], r['word'][:22],
                                      (r.get('meaning') or '')[:34].replace('\n', ' ')))

# 未知词是否在别的板块作为词根出现过
known = set()
for r in full:
    if (r.get('group') or '') not in ('未知', '', None):
        known.add(r['word'].strip().lower())
derive = 0
for r in unk:
    w = r['word'].strip().lower()
    for k in known:
        if len(k) >= 4 and (w.startswith(k) or w.endswith(k)) and w != k:
            derive += 1
            break
print('\n未知词中能在已知词里找到词根/派生关系的: %d (%.0f%%)' % (derive, 100 * derive / len(unk)))

# 差异文件
p = os.path.join(BASE, 'diff_words.json')
if os.path.exists(p):
    d = json.load(io.open(p, encoding='utf-8'))
    print('\n=== diff_words.json ===')
    for k, v in d.items():
        if isinstance(v, list):
            print('  %s: %d 条, 样例 %s' % (k, len(v), [str(x)[:26] for x in v[:5]]))
        elif isinstance(v, dict):
            print('  %s: dict(%d)' % (k, len(v)))
        else:
            print('  %s: %s' % (k, str(v)[:80]))
