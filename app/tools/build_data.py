# -*- coding: utf-8 -*-
"""把 hongbaoshu_2027_full.json 压成 App 用的紧凑词库 words.js

输出：app/www/data/words.js
  window.__DICT__ = {
    g: ["必考词", ...],          板块字典
    u: [["必考词", "Unit 1"], ...] 单元字典
    w: [ [字段...], ... ]         每个词条一个数组（定长）
  }

字段顺序（FIDX）：
  0 index  1 word  2 meaning  3 uk  4 us  5 groupIdx  6 unitIdx
  7 origin  8 note  9 syn  10 ex  11 exZh  12 tip  13 senses[]  14 pos[]
"""
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "hongbaoshu_2027_full.json")
OUT_DIR = os.path.join(ROOT, "app", "www", "data")
OUT = os.path.join(OUT_DIR, "words.js")


def clean(v):
    if v is None:
        return ""
    if isinstance(v, list):
        return [clean(x) for x in v]
    s = str(v).strip()
    # 去掉不可见字符 / 多余空白
    s = s.replace("\u200b", "").replace("\ufeff", "")
    s = re.sub(r"[ \t]+", " ", s)
    return s


def main():
    with open(SRC, encoding="utf-8") as f:
        rows = json.load(f)

    rows.sort(key=lambda r: r.get("index") or 0)

    groups, units = [], []
    gmap, umap = {}, {}

    def gidx(name):
        if name not in gmap:
            gmap[name] = len(groups)
            groups.append(name)
        return gmap[name]

    def uidx(group, unit):
        key = (group, unit)
        if key not in umap:
            umap[key] = len(units)
            units.append([group, unit])
        return umap[key]

    words = []
    for r in rows:
        group = clean(r.get("group")) or "未标注"
        unit = clean(r.get("unit"))
        meaning = clean(r.get("meaning"))
        # 中文释义里已有词性前缀，pos 数组只做轻量保留
        senses = [s for s in (clean(r.get("senses")) or []) if s]
        if not senses and meaning:
            senses = [p for p in re.split(r"[；;]\s*(?=[a-z]{1,5}\.)", meaning) if p.strip()]
        words.append([
            r.get("index"),
            clean(r.get("word")),
            meaning,
            clean(r.get("ukphone")),
            clean(r.get("usphone")),
            gidx(group),
            uidx(group, unit),
            clean(r.get("origin")),
            clean(r.get("note")),
            clean(r.get("syn")),
            clean(r.get("ex")),
            clean(r.get("exZh")),
            clean(r.get("tip")),
            senses[:4],
            clean(r.get("pos"))[:4],
        ])

    payload = {"g": groups, "u": units, "w": words}
    os.makedirs(OUT_DIR, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("window.__DICT__=")
        f.write(body)
        f.write(";\n")

    size = os.path.getsize(OUT) / 1024 / 1024
    with_senses = sum(1 for w in words if w[13])
    with_origin = sum(1 for w in words if w[7])
    print(f"words.js  {len(words)} 词  {size:.2f} MB  groups={groups}  units={len(units)}")
    print(f"带拆解释义 {with_senses} / 带词源 {with_origin}")


if __name__ == "__main__":
    main()
