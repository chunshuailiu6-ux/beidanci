# -*- coding: utf-8 -*-
"""把 PDF 抽出的 6550 词（红宝书正序版，权威释义）与开源词库合并：
   PDF 提供 word / 释义 / 词性 / 页码；
   开源库补充 音标 / 词根词源 / 同义替换 / 例句 / 板块。
"""
import json, io, os, csv, sqlite3, re, collections

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 数据在 scripts 的上一级
pdf = json.load(io.open(os.path.join(BASE, 'pdf_words.json'), encoding='utf-8'))
_mit_path = os.path.join(BASE, 'hongbaoshu_full.json')
if os.path.exists(_mit_path):
    mit = json.load(io.open(_mit_path, encoding='utf-8'))
else:
    print('警告: 缺少 hongbaoshu_full.json，跳过音标/词源补充')
    mit = []

# 去掉完全重复（同词同义），保留 March/march 这类同形异义
_dedup, _seen = [], set()
for r in pdf:
    # 修正跨行连字符造成的 "air- conditioning"
    r['word'] = re.sub(r'-\s+', '-', r['word'].strip())
    r['word'] = re.sub(r'\s{2,}', ' ', r['word'])
    k = (r['word'].lower(), r['meaning'])
    if k in _seen:
        continue
    _seen.add(k)
    _dedup.append(r)
print('去重: %d → %d' % (len(pdf), len(_dedup)))
pdf = _dedup

def norm(w):
    w = w.lower().strip()
    w = re.sub(r'[①②③④⑤⑥⑦⑧⑨⑩]', '', w)
    return re.sub(r'\s+', ' ', w).strip()

# 开源库索引：word / headword / variants 都能命中
idx = {}
for r in mit:
    for k in [r['word'], r.get('headword') or ''] + list(r.get('variants') or []):
        k = norm(k)
        if k and k not in idx:
            idx[k] = r

matched, conflicts = 0, []
for r in pdf:
    src = idx.get(norm(r['word']))
    r['ukphone'] = r['usphone'] = ''
    r['origin'] = r['note'] = r['syn'] = r['ex'] = r['exZh'] = r['tip'] = ''
    r['group'] = r['unit'] = ''
    if src:
        matched += 1
        for f in ('ukphone', 'usphone', 'origin', 'note', 'syn', 'ex', 'exZh', 'tip', 'group', 'unit'):
            r[f] = src.get(f) or ''
        if src.get('senses'):
            r['senses_extra'] = src['senses']

dups = [w for w, c in collections.Counter(norm(r['word']) for r in pdf).items() if c > 1]
pdf_words = {norm(r['word']) for r in pdf}
mit_only = [r for r in mit if norm(r['word']) not in pdf_words and norm(r.get('headword') or '') not in pdf_words]

print('PDF 词条 %d（重复 %d 个: %s）' % (len(pdf), len(dups), dups[:5]))
print('与开源库匹配上 %d (%.1f%%)' % (matched, 100.0*matched/len(pdf)))
print('PDF 独有 %d，开源库独有 %d' % (len(pdf_words - {norm(r["word"]) for r in mit}), len(mit_only)))
print('带音标 %d，带词源 %d，带例句 %d' % (
    sum(1 for r in pdf if r['ukphone']),
    sum(1 for r in pdf if r['origin']),
    sum(1 for r in pdf if r['ex'])))

# 板块推断：开源库里有的用它的；没有的按"是否含在红宝书必考/基础词"未知，留空
json.dump(pdf, io.open(os.path.join(BASE, 'hongbaoshu_2027_full.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

CORE = {'必考词', '基础词', '简单基础词'}
core = [r for r in pdf if r['group'] in CORE]
json.dump(core, io.open(os.path.join(BASE, 'hongbaoshu_2027_core.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('核心词（必考+基础+简单基础）: %d → hongbaoshu_2027_core.json' % len(core))

light = [{'i': r['index'], 'w': r['word'], 'm': r['meaning'], 'p': r['ukphone'],
          'g': r['group']} for r in pdf]
io.open(os.path.join(BASE, 'words_2027_light.json'), 'w', encoding='utf-8').write(
    json.dumps(light, ensure_ascii=False, separators=(',', ':')))

with io.open(os.path.join(BASE, 'words_2027.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['index', 'word', 'meaning', 'pos', 'ukphone', 'usphone', 'group', 'unit',
                'origin', 'note', 'syn', 'ex', 'exZh', 'tip', 'page'])
    for r in pdf:
        w.writerow([r['index'], r['word'], r['meaning'], ' '.join(r['pos']), r['ukphone'],
                    r['usphone'], r['group'], r['unit'], r['origin'], r['note'], r['syn'],
                    r['ex'], r['exZh'], r['tip'], r['page']])

dbp = os.path.join(BASE, 'words_2027.db')
if os.path.exists(dbp):
    os.remove(dbp)
con = sqlite3.connect(dbp)
con.execute('''CREATE TABLE words(
  id INTEGER PRIMARY KEY, word TEXT NOT NULL, meaning TEXT, pos TEXT,
  ukphone TEXT, usphone TEXT, "group" TEXT, unit TEXT,
  origin TEXT, note TEXT, syn TEXT, ex TEXT, exZh TEXT, tip TEXT, page INTEGER, seq INTEGER)''')
con.execute('''CREATE TABLE review(
  word_id INTEGER PRIMARY KEY REFERENCES words(id), state INTEGER DEFAULT 0,
  ease REAL DEFAULT 2.5, interval_days INTEGER DEFAULT 0, reps INTEGER DEFAULT 0,
  lapses INTEGER DEFAULT 0, due TEXT, last_review TEXT)''')
con.execute('CREATE INDEX idx_words_word ON words(word)')
con.execute('CREATE INDEX idx_words_group ON words("group")')
for r in pdf:
    con.execute('INSERT INTO words(id,word,meaning,pos,ukphone,usphone,"group",unit,origin,note,syn,ex,exZh,tip,page,seq)'
                ' VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (r['index'], r['word'], r['meaning'], ' '.join(r['pos']), r['ukphone'], r['usphone'],
                 r['group'], r['unit'], r['origin'], r['note'], r['syn'], r['ex'], r['exZh'],
                 r['tip'], r['page'], r['index']))
con.commit()
con.execute('CREATE VIRTUAL TABLE words_fts USING fts5(word, meaning, content=words, content_rowid=id)')
con.execute("INSERT INTO words_fts(words_fts) VALUES('rebuild')")
con.commit()
con.close()
print('已生成 hongbaoshu_2027_full.json / words_2027_light.json / words_2027.csv / words_2027.db')
print('--- 抽样（PDF 释义 + 开源补充）---')
for i in (0, 57, 1200):
    r = pdf[i]
    print('  %4d %-14s %s' % (r['index'], r['word'], r['meaning'][:50]))
    print('       音标 %s | 词源 %s | 板块 %s' % (r['ukphone'] or '—', (r['origin'] or '—')[:40], r['group'] or '—'))
