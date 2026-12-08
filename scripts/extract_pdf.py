# -*- coding: utf-8 -*-
"""从「2027考研英语红宝书（正序版）.pdf」抽取 6550 个词条。

版面：左右两栏，左栏 `序号 单词`，右栏 `序号 释义`。
长释义的序号标签会独立成一个块（如 `'58\\n'`），正文在另一个更靠右的块里，
所以右栏按块顺序累积：遇到"只有数字"的块就把它设为 pending，后续无数字的块并入。
"""
import pymupdf, re, json, io, os, unicodedata

def _find_pdf():
    here = os.path.dirname(os.path.abspath(__file__))
    for d in (here, os.path.dirname(here)):
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(".pdf"):
                    return os.path.join(d, f)
    raise SystemExit("未在脚本目录或其上级找到 PDF")

PDF = _find_pdf()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 输出到 scripts 的上一级

# CJK 部首补充区（U+2E80–U+2EF3）NFKC 不处理，需要手工映射
RADICAL_MAP = {
    '⺟': '母', '⺠': '民', '⻓': '长', '⻔': '门', '⻢': '马', '⻄': '西',
    '⻅': '见', '⻉': '贝', '⻋': '车', '⻛': '风', '⻜': '飞', '⻝': '食', '⻆': '角',
    '⻚': '页', '⻮': '齿', '⻰': '龙', '⻨': '麦', '⻩': '黄', '⻬': '齐',
    '⻮': '齿', '⺩': '王', '⺧': '牛', '⺨': '犬', '⺭': '示', '⺮': '竹',
    '⺷': '羊', '⺼': '肉', '⺾': '艹', '⻂': '衤', '⻊': '足', '⻌': '辶',
    '⻎': '辶', '⻏': '阝', '⻐': '钅', '⻑': '長', '⻒': '镸', '⻗': '雨',
    '⻘': '青', '⻙': '韋', '⻚': '頁', '⻛': '風', '⻜': '飛', '⻝': '食',
    '⻟': '飠', '⻠': '饣', '⻢': '馬', '⻣': '骨', '⻤': '鬼', '⻥': '魚',
    '⻦': '鳥', '⻧': '鹵', '⻩': '黃', '⻮': '齒', '⻳': '龜', '⻴': '麗',
    '⻵': '麥', '⻶': '麻', '⻷': '黃', '⻸': '黽', '⻹': '齊', '⻺': '齒',
    '⻻': '龍', '⻼': '龜', '⻽': '龠', '⺂': '丿', '⺃': '乙', '⺄': '乚',
    '⺅': '亻', '⺆': '冂', '⺈': '刀', '⺊': '卜', '⺋': '㔾', '⺌': '小',
    '⺍': '小', '⺎': '兀', '⺏': '尢', '⺐': '尢', '⺑': '尢', '⺒': '巳',
    '⺓': '幺', '⺔': '彑', '⺖': '忄', '⺗': '心', '⺘': '扌', '⺙': '攵',
    '⺛': '旡', '⺜': '日', '⺝': '月', '⺞': '歹', '⺟': '母', '⺠': '民',
    '⺡': '氵', '⺢': '氺', '⺣': '灬', '⺤': '爫', '⺥': '爫', '⺦': '丬',
    '⺨': '犭', '⺩': '王', '⺪': '疋', '⺫': '罒', '⺬': '示', '⺭': '礻',
    '⺮': '竹', '⺯': '糸', '⺰': '纟', '⺱': '罒', '⺲': '罒', '⺳': '网',
    '⺴': '网', '⺵': '网', '⺶': '羊', '⺷': '羊', '⺸': '羊', '⺹': '耂',
    '⺺': '肀', '⺻': '聿', '⺼': '月', '⺽': '臼', '⺾': '艹', '⺿': '艹',
    '⻀': '艹', '⻁': '虎', '⻂': '衤', '⻃': '西', '⻄': '西', '⻅': '见',
}

def fix_chars(s: str) -> str:
    # 只对部首区做兼容分解，避免 NFKC 把中文标点（，；：）折成半角
    out = []
    for ch in s:
        o = ord(ch)
        if 0x2E80 <= o <= 0x2FDF:
            n = unicodedata.normalize('NFKC', ch)
            out.append(RADICAL_MAP.get(n, RADICAL_MAP.get(ch, n)))
        else:
            out.append(ch)
    s = ''.join(out).replace('\u00ad', '')
    return re.sub(r'[\u200b\u200c\u200d\ufeff]', '', s)

try:
    import opencc
    T2S = opencc.OpenCC('t2s')      # 繁体→简体，PDF 里混有 戶/頁/長 等
except Exception:
    T2S = None

def clean(s: str) -> str:
    s = re.sub(r'\s+', ' ', fix_chars(s).strip())
    return T2S.convert(s) if T2S else s

NUM_RE = re.compile(r'^\s*(\d+)\s*(.*)$', re.S)

def parse_page(pg):
    left, right = {}, {}
    pending = None          # 只有数字的右栏块
    current = None          # 最近一个右栏序号
    for b in pg.get_text("blocks"):
        x0, y0, y1, txt = b[0], b[1], b[3], b[4]
        if y0 < 78 or y1 > 778:
            continue
        m = NUM_RE.match(txt)
        is_left = x0 < 250
        if m:
            idx = int(m.group(1))
            lines = [clean(x) for x in m.group(2).split('\n')]
            lines = [x for x in lines if x]
            if is_left:
                if lines:
                    left[idx] = ' '.join(lines)
                continue
            current = idx
            if lines:
                right.setdefault(idx, []).extend(lines)
                pending = None
            else:
                pending = idx
                right.setdefault(idx, [])
            continue
        # 无序号块：并入 pending 或 current
        lines = [clean(x) for x in txt.split('\n')]
        lines = [x for x in lines if x]
        if not lines:
            continue
        target = pending if pending is not None else current
        if target is not None:
            right.setdefault(target, []).extend(lines)
    return left, right

def main():
    doc = pymupdf.open(PDF)
    words, anomalies = {}, []
    for pno in range(doc.page_count):
        L, R = parse_page(doc[pno])
        for idx, w in L.items():
            if idx in words:
                anomalies.append(('dup', pno + 1, idx))
            words[idx] = {'index': idx, 'word': w,
                          'senses': R.get(idx, []), 'page': pno + 1}
        for idx in R:
            if idx not in L:
                anomalies.append(('orphan', pno + 1, idx))

    rows = [words[i] for i in sorted(words)]
    for r in rows:
        r['meaning'] = '；'.join(r['senses'])
        pos = []
        for s in r['senses']:
            m = re.match(r'^(n|vt|vi|v|adj|adv|prep|conj|pron|num|art|int|aux|vlink)\b\.?', s)
            if m and m.group(1) not in pos:
                pos.append(m.group(1))
        r['pos'] = pos

    with io.open(os.path.join(BASE, 'pdf_words.json'), 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

    print('页数 %d，抽出词条 %d' % (doc.page_count, len(rows)))
    print('缺释义: %d' % sum(1 for r in rows if not r['senses']))
    print('异常: %d %s' % (len(anomalies), anomalies[:5]))
    print('索引范围 %d–%d，连续性检查: %s' %
          (rows[0]['index'], rows[-1]['index'],
           '连续' if [r['index'] for r in rows] == list(range(1, len(rows) + 1)) else '有断号'))

    # 残留部首字符体检
    bad = {}
    for r in rows:
        for ch in (r['word'] + ''.join(r['senses'])):
            if 0x2E80 <= ord(ch) <= 0x2FDF:
                bad[ch] = bad.get(ch, 0) + 1
    print('残留部首字符: %s' % (bad if bad else '无'))
    print('--- 抽样 ---')
    for i in (0, 57, 3000, 6549):
        r = rows[i] if i < len(rows) else rows[-1]
        print('  %4d %-16s | %s' % (r['index'], r['word'], r['meaning'][:64]))

if __name__ == '__main__':
    main()

