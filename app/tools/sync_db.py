# -*- coding: utf-8 -*-
"""让 words_2027.db / csv 里的板块与回填后的 full.json 保持一致"""
import csv
import io
import json
import shutil
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

FULL = r'D:\beidanci\hongbaoshu_2027_full.json'
DB = r'D:\beidanci\words_2027.db'
CSV = r'D:\beidanci\words_2027.csv'

rows = json.load(io.open(FULL, encoding='utf-8'))
by_idx = {(r.get('index') or 0): r for r in rows}

con = sqlite3.connect(DB)
bad = 0
for i, w in con.execute('select id, word from words'):
    r = by_idx.get(i)
    if not r or (r.get('word') or '').strip() != (w or '').strip():
        bad += 1
print('db.id 与 full.index 对不上的行数:', bad)
if bad:
    print('  对不上就按 word 兜底匹配')

upd = 0
by_word = {}
for r in rows:
    by_word.setdefault((r.get('word') or '').strip(), r)

cur = con.cursor()
for i, w, g in con.execute('select id, word, "group" from words'):
    r = by_idx.get(i)
    if not r or (r.get('word') or '').strip() != (w or '').strip():
        r = by_word.get((w or '').strip())
    if not r:
        continue
    if (g or '') != (r.get('group') or '') or True:
        cur.execute('update words set "group"=?, unit=? where id=?',
                    (r.get('group') or '', r.get('unit') or '', i))
        upd += 1
con.commit()

print('更新行数:', upd)
print('空 group:', con.execute('select count(*) from words where "group" is null or "group"=""').fetchone()[0])
print('板块统计:', con.execute('select "group", count(*) from words group by "group" order by 2 desc').fetchall())

# 重建 FTS（group 进过索引的话）
try:
    cur.execute("insert into words_fts(words_fts) values('rebuild')")
    con.commit()
    print('FTS 已重建')
except Exception as e:
    print('FTS 重建跳过:', e)
con.close()

# csv 同步
with io.open(CSV, encoding='utf-8-sig', newline='') as f:
    rd = list(csv.reader(f))
hdr = rd[0]
print('\ncsv 列:', hdr)
gi = hdr.index('group') if 'group' in hdr else -1
ui = hdr.index('unit') if 'unit' in hdr else -1
wi = hdr.index('word') if 'word' in hdr else -1
if gi >= 0 and wi >= 0:
    changed = 0
    for row in rd[1:]:
        r = by_word.get(row[wi].strip())
        if not r:
            continue
        if row[gi] != (r.get('group') or '') or (ui >= 0 and row[ui] != (r.get('unit') or '')):
            row[gi] = r.get('group') or ''
            if ui >= 0:
                row[ui] = r.get('unit') or ''
            changed += 1
    shutil.copyfile(CSV, CSV + '.bak')
    with io.open(CSV, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rd)
    print('csv 更新行数:', changed)
else:
    print('csv 没有 group 列，跳过')
