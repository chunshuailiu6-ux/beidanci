# -*- coding: utf-8 -*-
"""查一眼 SQLite 结构"""
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')
c = sqlite3.connect(r'D:\beidanci\words_2027.db')
names = [r[0] for r in c.execute(
    "select name, type from sqlite_master where type in ('table','view') order by type, name")]
print('对象:', names)
for t in ('words', 'review'):
    try:
        cols = [r[1] for r in c.execute('pragma table_info(%s)' % t)]
        n = c.execute('select count(*) from %s' % t).fetchone()[0]
        print('%s: %d 行, 列 %s' % (t, n, cols))
    except Exception as e:
        print(t, 'ERR', e)
try:
    n = c.execute("select count(*) from words_fts").fetchone()[0]
    print('words_fts: %d 行' % n)
except Exception as e:
    print('fts ERR', e)
