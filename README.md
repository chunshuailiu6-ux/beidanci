# 27 考研红宝书词库

> 数据目录：`D:\beidanci`
> 来源：`2027考研英语红宝书-不背单词版.pdf`（328 页 / 6550 词，文字版 PDF，非扫描件）
> 仓库：<https://github.com/chunshuailiu6-ux/beidanci>（分支 `main`）

## 仓库说明

- 本目录就是仓库工作区，`git push` / `git pull` 直接对上面这个地址。
- **本机推送要走代理**（仓库局部配置已设好）：`http.proxy = http://127.0.0.1:7890`，即 Clash 的端口；换机器后如果 `git push` 卡住，执行
  `git config http.proxy http://127.0.0.1:7890` 再推。
- 不入库的东西（见 `.gitignore`）：`app/android/**/build/`、`.gradle/`、`*.bak`、`__pycache__`、临时文件，以及原始 PDF（版权 + 体积）。
- ⚠️ 仓库里有 `app/android/app/beidanci.jks`（签名钥匙，口令 `beidanci`）和红宝书释义数据。**建议把仓库设为 Private**；如果保持公开，任何人都能用这把钥匙签出能覆盖安装你手机的 APK，释义数据也属于版权内容。

## 目录结构

```
D:\beidanci\
├── 2027考研英语红宝书-不背单词版.pdf   原始 PDF
├── words_2027.db                      SQLite：6549 词 + FTS5 全文检索 + review 复习表
├── hongbaoshu_2027_core.json          5464 条核心词（必考 + 基础 + 简单基础）
├── hongbaoshu_2027_full.json          6549 条全量
├── words_2027_light.json              739 KB 精简版（i/w/m/p/g）
├── words_2027.csv                     表格版
├── pdf_words.json                     PDF 直抽的原始结构（index/word/senses/page）
├── diff_words.json                    与开源词库的词表差异
├── hongbaoshu_full.json               开源词库（合并时补音标/词源）
├── README.md
└── scripts\
    ├── extract_pdf.py                 PDF → pdf_words.json
    └── merge_pdf.py                   合并音标/词源 → JSON / CSV / SQLite
```

## 重新生成

```bash
cd D:\beidanci\scripts
python extract_pdf.py     # 从 PDF 抽取（约 10 秒）
python merge_pdf.py       # 合并并生成全部数据文件
```

---


给背单词 App 用的离线词库，已按板块、单元切好，并附带释义、词源（记忆法）、音标、常用搭配、例句。

## 数据来源

| 来源 | 用途 | 许可 |
|---|---|---|
| [Faust-cloud/kaoyan-vocab](https://github.com/Faust-cloud/kaoyan-vocab) | 词表划分（必考/基础/简单基础/超纲）、释义、词源、搭配、例句 | MIT |
| [Kaiyiwing/qwerty-learner](https://github.com/Kaiyiwing/qwerty-learner) `public/dicts/2025KaoYanHongBaoShu.json`、`hongbaoshu-2026.json` | 英/美音标 | MIT |

两处均按 MIT 发布，可自由使用、修改、分发。**注意**：释义与词源属于对原书内容的改写/整理，个人自用没有问题；若要上架应用商店，建议改为自写释义，或改用 ECDICT（MIT）+ 官方考研大纲词表。

## 统计

```
必考词      1823
基础词      2434
简单基础词  1180
超纲词      1030
─────────────────
合计        6467

必考 + 基础               = 4257   → hongbaoshu_essential.json
必考 + 基础 + 简单基础     = 5437   → hongbaoshu_5600.json  ← 这就是你说的"5600 词"
```

关于 5600：红宝书 2027 版的"必备 + 基础"其实就是**必考词 + 基础词 + 简单基础词**，这版数据算下来 5437 条，和 5600 的说法吻合。只取"必考 + 基础"是 4257 条（`hongbaoshu_essential.json`）。

音标覆盖 6302 / 6467，带例句的重点词 87 个（上游仍在补，`extra.js` 里有多少就带多少）。

## 文件清单

| 文件 | 内容 |
|---|---|
| **`words.db`** | SQLite，`words` 表 + `review` 表（含 SRS 字段），App 可直接拷进 assets |
| **`words_light.json`** | 414 KB 精简版（`i/w/m/p/g`），用于首屏快速加载 |
| **`hongbaoshu_5600.json`** | 5437 条核心词，字段最全 |
| `hongbaoshu_essential.json` | 4257 条（必考 + 基础） |
| `hongbaoshu_beyond.json` | 1030 条超纲词，备用/冲刺 |
| `hongbaoshu_full.json` | 6467 条全量 |
| `words.csv` | Excel/表格用（UTF-8 BOM） |
| `units.json` / `extra.json` | 中间产物：按单元分组的原始结构、重点词补充数据 |
| `raw/` | 上游原始 JS 词书（65 个文件） |
| `extract.js` / `build.py` | 可复现的构建脚本（Node 求值 JS → Python 组装） |

## 字段说明

| 字段 | 含义 | 示例 |
|---|---|---|
| `word` | 词条（原书写法，可能含同根合并） | `able / ability` |
| `headword` | 拼写/排序用的主词 | `able` |
| `variants` | 同条目的其它词形 | `["ability"]` |
| `meaning` | 释义（带词性） | `v. 放弃;抛弃` |
| `ukphone` / `usphone` | 英/美音标 | `əˈbændən` |
| `group` | 中文板块名 | `必考词` |
| `group_en` | 板块（英文键） | `essential` / `basic` / `simple` / `beyond` |
| `unit` / `unit_id` | 单元 | `Unit 6` / `u6` |
| `section` | 词根分组（记忆线索） | `ab- 和 able` |
| `origin` | 词源/构词 | `古法语 a bandon(交给别人处置)← ban(号令)` |
| `note` | 易混/关联提示 | `ban 就是 Unit 4 的禁止` |
| `syn` | 同义替换 | `give up · desert · drop` |
| `senses` | 常用搭配 | `["abandon a plan 放弃计划", "with abandon 放纵地"]` |
| `ex` / `exZh` | 例句 / 译文 | `The project was abandoned due to lack of funding.` |
| `tip` | 易错提醒 | `阅读里几乎都是"欣然接受"` |

## App 集成建议

**表结构**（`words.db` 里已建好）：

```sql
CREATE TABLE words(
  id INTEGER PRIMARY KEY, word TEXT NOT NULL UNIQUE, meaning TEXT,
  ukphone TEXT, usphone TEXT, "group" TEXT, unit TEXT,
  origin TEXT, note TEXT, syn TEXT, ex TEXT, exZh TEXT, tip TEXT);

CREATE TABLE review(
  word_id INTEGER PRIMARY KEY REFERENCES words(id),
  state INTEGER DEFAULT 0,      -- 0 新词 1 学习中 2 复习中 3 已掌握
  ease REAL DEFAULT 2.5,        -- FSRS/SM-2 难度因子
  interval_days INTEGER DEFAULT 0,
  reps INTEGER DEFAULT 0, lapses INTEGER DEFAULT 0,
  due TEXT, last_review TEXT);
```

**取词逻辑**：

```sql
-- 今日新词（按板块+单元顺序，跳过已学）
SELECT w.* FROM words w LEFT JOIN review r ON r.word_id = w.id
WHERE r.word_id IS NULL AND w."group" = '必考词'
ORDER BY w.id LIMIT 20;

-- 今日到期复习
SELECT w.*, r.* FROM review r JOIN words w ON w.id = r.word_id
WHERE r.due <= date('now') ORDER BY r.due LIMIT 200;
```

**其它实现要点**

- 发音：不打包音频，用系统 TTS（Flutter `flutter_tts` / RN `react-native-tts`）读 `word`，省 500 MB 体积；需要真人音就按 `word` 拼有道/剑桥的音频 URL。
- 分组学习：`unit` 已按书的分册切好（必考 26 个单元、基础 30 个、简单基础 15 个），可直接做"每天一单元"。
- 间隔重复：`review` 表已留 FSRS 字段；新词 20/天 + 复习不限量的组合最稳。
- 词源/词根字段（`origin` + `section`）是这个库最大的差异化优势，建议在卡片背面做成"拆词记忆"，比纯释义更容易记住。

## 重新生成

```bash
node extract.js raw .          # 求值 65 个 JS 词书 → units.json / extra.json
python build.py                # 组装 → JSON / CSV / SQLite
```

---

# 附：2027 红宝书 PDF 抽取版（权威词表）

用户提供的 `2027考研英语红宝书-不背单词版.pdf`（328 页、15.6 MB、共 6550 词）已完整抽取，
并与上面的开源词库合并。

## 抽取方式

- 版面：左右两栏，左栏 `序号 单词`，右栏 `序号 释义`；
- 工具：PyMuPDF 按文本块 + 坐标切栏，按序号配对；
- 长释义的序号标签会单独成块（如 `'58\n'`），用 pending 逻辑并入；
- 字符归一化：康熙部首 / CJK 部首（`⾹`→`香`、`⽬`→`目`）+ OpenCC 繁体转简体（`账戶`→`账户`）；
- 跨行连字符修正（`air- conditioning` → `air-conditioning`）。

## 结果

```
PDF 原始词条        6550
去掉完全重复         6549   （仅 passerby，其余 March/march、May/may 为同形异义，保留）
缺释义               0
异常配对             0
序号连续性           1–6550 连续
与开源库匹配        6126  (93.5%)  → 拿到音标/词源/例句
带音标              5926
带词根词源          6126
带例句                50
核心（必考+基础+简单基础） 5464
```

## 新增文件

| 文件 | 内容 |
|---|---|
| **`words_2027.db`** | SQLite，6549 条 + `review` 表 + **FTS5 全文检索**，1.7 MB |
| **`hongbaoshu_2027_core.json`** | 5464 条核心词（必考+基础+简单基础），2.4 MB |
| **`words_2027_light.json`** | 739 KB 精简版（`i/w/m/p/g`） |
| `hongbaoshu_2027_full.json` | 6549 条全量，2.9 MB |
| `words_2027.csv` | 表格版 |
| `diff_words.json` | 与开源库的词表差异（PDF 独有 622 / 开源库独有 418） |
| `pdf_words.json` | PDF 直抽的原始结构（index / word / senses / page） |
| `extract_pdf.py` / `merge_pdf.py` | 可复现的抽取与合并脚本 |

## 统计（按板块）

```
必考词      1856
基础词      2482   （含 补充词 50）
简单基础词  1199   （含 补充词 23）
超纲词      1012   （已按首字母归回 A..Y）
──────────────
合计        6549
```

### 上一版里那 423 个「未标注」是怎么来的、怎么修掉的

板块/单元来自上游 [Faust-cloud/kaoyan-vocab](https://github.com/Faust-cloud/kaoyan-vocab) 的 6467 条词表，
合并时以 PDF 的词为基准、按词形去上游查板块，**查不到就留空**。两边词表不是一个版本：

- PDF 独有 427 条（`diff_words.json` 的 `pdf_only`），上游独有 674 条
- 上游把同根词合成一条（`able / ability`、`a / an`），PDF 里是独立条目 —— 分词粒度不同
- PDF 有若干页是按字母序编的补充页（如 p162：bind→biology→bit→bite→bitter→bizarre→coherent→…），
  上游按 Unit 编排，整页对不上，所以 p161/162/163、p280/282 这几页几乎整页空

**回填办法**（`app/tools/backfill_groups.py`）：按「同页其他词的板块」投票判定，留一法验证准确率
**99.79%**（6112/6125）；单元不乱猜（只有 93%），统一放进该组末尾的「补充词」单元。
例外是超纲词按 A..Y 字母分单元，补充页本身就是字母序的，直接归回对应字母单元。
p162 整页没有同页证据的 20 个词，按阅读顺序归给紧随其后的「基础词」。

回填后 `words_2027.db` / `words_2027.csv` 已用 `app/tools/sync_db.py` 同步（0 个空板块）。
原始文件备份在 `hongbaoshu_2027_full.json.bak`、`words_2027.db.bak`。

## 手机 App

`app/` 是配套的安卓离线 App（单 Activity + WebView，词库由本目录的 JSON 生成）：
安装包 `app/dist/beidanci-1.2.apk`，功能与构建说明见 [app/README.md](app/README.md)。

学习数据只存在手机里（`files/state.json`）：**覆盖安装（同签名）不会丢，卸载才会丢**。
App 里「我的 → 数据」可以导出备份到 `下载/beidanci/*.json`、分享出去或复制 JSON，
并有每天自动备份；换包/换手机后从那里恢复即可。

## 版权

PDF 的释义来自该书的导出排版（元数据作者为「不背单词App」），**个人背诵、自用 App 没问题**；
对外发布或上架需自行重写释义，或改用官方大纲词表 + ECDICT。
