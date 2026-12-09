# 背单词 · Android 离线版

用 `hongbaoshu_2027_full.json`（2027 考研英语红宝书，6549 词 / 95 单元）做的手机背单词 App。
单 Activity + WebView 壳，页面、字体、数据全部打包进 APK，**不联网、不申请任何运行时权限**。

安装包：`dist/beidanci-1.6.apk`（0.52 MB，已签名，包名 `com.beidanci.app`，支持 Android 7.0+）

---

## 一、装到手机上

1. 把 `dist/beidanci-1.6.apk` 传到手机（微信文件传输 / USB / 网盘都行）。
2. 在文件管理器里点开它，按提示允许「安装未知应用」。
3. 装完桌面图标叫「背单词」，红底白字「红」印章。

升级时直接覆盖安装即可（同一个签名密钥），**不要装 debug 包**（签名不同，会提示冲突，需要先卸载）。

## 二、做了什么

### 1. 一屏多个词，像词表一样翻

- 每页 10 / 20 / 30 / 50 个词（默认 20），底部「‹ 2／5 页 ›」翻页，也支持左右滑动和键盘方向键。
- 每行：页边序号（本单元第几个）｜单词 + 音标 + 收藏星标｜词性与释义摘要。
- 按「必考词 / 基础词 / 简单基础词 / 超纲词」分组，组内按 Unit 1…N 排列，顶部可切换单元。
  每个板块末尾有一个「补充词」单元（超纲词则是按 A..Y 字母分单元），放上游词表没收录、按页投票归回来的词。
- **默认全部算「已学」**：一进 App 就是「已学 6549 / 6549」、进度条满格、右边圆圈全空心。你要挑出来的是**不会的词**。
- **点一行 = 标为生词**：整个单词矩形都是点击区，按下去右侧的**空心圆圈变实心**（玉色），这个词进生词队列，头部「已学 N / M」**立刻 −1**、旁边多出「· 生词 1」；再点一下取消，已学加回 1。滑动翻页/滚列表不会误触（超过 12px 的拖动不算点击），数字和进度条即时刷新，不整页重绘，滚动位置和展开状态都不丢。
- **右下角「展开」按钮**才展开详情：音标（英/美）、完整释义、词源拆词、例句+译文、同义替换、易错提示、出处（红宝书序号 · 单元）；展开后按钮变「收起」，位置不动，点一下就收回去。
- 生词还能再分档：详情里「不认识」= 当天就复习，「模糊」= 1 天后，「认识」= 取消生词标记（回到已学）。
  筛选在「全部 / 生词 / 已收藏」之间切；「我的」页给的是 已学词条 / 生词 / 待复习 / 累计收藏 四个数。
- 搜索：输入英文或中文释义都能搜（精确 → 前缀 → 释义包含）。

### 2. 单词本：一个词可以同时属于多个本

- 每行的星标点开是「收藏到单词本」弹层，列出所有本并带勾选状态；**可以同时勾多个本**，也可以当场「＋ 新建单词本并收藏」。
- 「被收藏次数」= 这个词当前在几个本里。星标上的数字、弹层标题、单词本详情页的「累计被收藏 N 次」都是同一个口径。
- 单词本页：卡片显示「N 词」，可新建 / 改名 / 删除；本内详情可「开始背这本」直接把该本当背诵源。
- 删除单词本只删「这个词在这个本里」这层关系，**学习进度一条不动**：确认框会写明「N 个词离开本子，其中 M 个只在这个本里会从『已收藏』消失」，删完 5 秒内可点提示条上的「撤销」整本恢复（含成员与顺序）。
- 默认两个本：生词本、难词。

### 3. 数据备份（换包不丢）

- **「我的 → 数据」**：导出 / 恢复 / 每天自动备份开关。
- 导出三种方式：存到「下载/beidanci/*.json」、分享到微信或网盘、复制 JSON。备份内容是 `state.json` 全文（收藏、单词本、每个词的复习档位与间隔、页码、设置）。
- 恢复三种来源：选择备份文件（系统文件选择器，直接落在 `下载/beidanci`）、本机备份列表、剪贴板。
- 自动备份：有数据时每天一份，每个 tag 只留最近 6 份。
- **升级安装不会丢数据**：同签名的 APK 直接覆盖安装（点开新包安装，或 `adb install -r`），`files/state.json` 原样保留。只有**卸载**才会清掉。
- 真的卸载了也能救：文件在「下载/beidanci」里不会被删。但 Android 11+ 的分区存储不允许新安装的包读旧包写的文件，所以恢复时要用「选择备份文件」手动选一次（系统会授权）；或者卸载前先「复制 JSON／分享出去」，重装后从剪贴板／文件恢复。
- 换手机同理：把 `beidanci/*.json` 拷到新手机，装 App 后「恢复 → 选择备份文件」。
- 各种丢失场景的现象 / 原因 / 急救办法：[docs/数据丢失与恢复.md](docs/数据丢失与恢复.md)

### 4. 其它

- 浅色 / 深色 / 跟随系统，字号 0.92 / 1 / 1.1 三档，英音 / 美音切换。
- 点「朗读发音」走系统 TTS；标记与收藏有轻微震动反馈。
- 状态（收藏、标记、复习进度、页码、设置）写在 App 私有目录 `files/state.json`，冷启动完整恢复；返回键优先关弹层/回上一页，不直接退出。

## 三、目录结构

```
app/
├── www/                      ← 前端（会被整个打进 APK 的 assets）
│   ├── index.html
│   ├── css/app.css           宣纸词典风格：纸底、墨色、朱砂印章红、发丝分隔线
│   ├── js/dict.js            词典索引：分组/单元/搜索/字段访问
│   ├── js/store.js           状态层：收藏(多本)、记忆排期、设置、防抖落盘
│   ├── js/app.js             视图与交互：列表/详情/单词本/搜索/我的
│   ├── data/words.js         生成物：window.__DICT__ = {g,u,w}
│   └── fonts/                Instrument Serif（标题/页码用，含斜体；词头走系统无衬线）
├── android/                  ← Gradle 工程（AGP 8.13.1 / Gradle 8.13 / JDK 21）
│   └── app/src/main/
│       ├── java/com/beidanci/app/MainActivity.java   WebView 壳 + 原生桥
│       ├── AndroidManifest.xml
│       └── res/              图标、主题（浅/深两套）、文案
├── tools/                    ← 数据生成 + 验证脚本
├── dist/beidanci-1.6.apk     ← 成品
└── dist/preview-*.png        ← 预览图
```

## 四、技术栈

没有框架、没有后端、没有 npm 构建步骤，整个 App 就是「一个 Java 壳 + 一叠离线网页」。

| 层 | 技术 | 版本 / 体量 | 干什么 |
| --- | --- | --- | --- |
| 词库管道 | Python 3 + PyMuPDF + OpenCC | 标准库为主 | 从文字版 PDF 抽词条 → 清洗简繁 → 生成 JSON / SQLite / `words.js` |
| 词库索引 | SQLite + FTS5 | `words_2027.db` 1.7 MB，6549 行 + 全文索引 | 桌面端写作、检索、复习表（`words` / `words_fts` / `review`） |
| 客户端外壳 | Java（单 Activity，628 行） | compileSdk 35 / minSdk 24 / targetSdk 34 | 建 WebView、注册 JS 桥、管 TTS/震动/系统栏/文件选择 |
| UI | 原生 HTML + CSS + ES5 JS | `app.js` 50 KB、`store.js` 11 KB、`dict.js` 4 KB、`app.css` 22 KB | 列表/展开/单词本/搜索/我的，全部手写 |
| 词库载体 | `window.__DICT__` 全局变量 | `words.js` 1.3 MB | 免 `fetch`（`file://` 下跨域会挂），启动时一次解析 |
| 持久化 | 原生 JSON 文件 + `@JavascriptInterface` | `files/state.json` | 收藏/进度/设置；不依赖 localStorage，卸载前可被备份桥直接读走 |
| 备份通道 | MediaStore + SAF + 剪贴板 | Android 10+ | 导出到 `下载/beidanci`、系统选择器回读、跨重装搬运 |
| 字体 | 词头/音标/例句用系统无衬线（Roboto → Noto Sans），标题页码用自带 Instrument Serif | 2 个 TTF，138 KB | 英文一律方正无衬线、不斜体；中文标题走宋体栈 |
| 构建 | Gradle 8.13 + AGP 8.13.1 + JDK 21（source 17） | 无 wrapper，`minifyEnabled false` | 打出 0.52 MB 的 release APK，`beidanci.jks` 签名 |
| 验证 | Playwright（Chromium）+ 自写 CDP 客户端 + Pillow + adb | 桌面 + 真机 | 几何/对比度断言、真实触摸、像素统计——不靠肉眼看图 |

几个刻意的选择：

- **不引 AndroidX / Compose / Kotlin**：APK 0.52 MB，冷启动快，改样式只改 CSS。
- **状态不放 localStorage**：原生文件才能被备份桥整份导出，也避免「清 WebView 数据」误伤。
- **词库编译成 JS 而不是 JSON**：`file://` 下没有服务端，`fetch` 会被同源策略拦住。
- **验证面向机器**：DOM 几何与对比度用数值断言，真机用 CDP 发 `Input.dispatchTouchEvent`，截图只做像素统计。

## 五、数据从哪来

`hongbaoshu_2027_full.json` → `tools/build_data.py` → `www/data/words.js`

```bash
python tools/build_data.py
# 6549 词 / 95 单元 / senses 6549 / origin 6126  → 1.28 MB
```

字段固定顺序（省体积）：`[index, word, meaning, uk, us, groupIdx, unitIdx, origin, note, syn, ex, exZh, tip, senses[], pos[]]`。

注意：原书序号**不按单元顺序**排（必考词 Unit 1 是 134–216，Unit 2 从 1 开始），所以列表左边的页边序号用「本单元第几个」，原书序号放在展开详情的「出处」里。

## 六、重新构建

```powershell
$env:JAVA_HOME='D:\android-jdk21\jdk-21.0.13.1+2'
$env:ANDROID_HOME="$env:LOCALAPPDATA\Android\Sdk"
& 'C:\Users\29120\.gradle\wrapper\dists\gradle-8.13-all\54h0s9kvb6g2sinako7ub77ku\gradle-8.13\bin\gradle.bat' `
  -p 'D:\beidanci\app\android' assembleRelease --no-daemon --console=plain
```

产物：`android/app/build/outputs/apk/release/app-release.apk`，复制到 `dist/beidanci-1.6.apk`。

- 签名：`android/app/beidanci.jks`，别名/库口令/密钥口令都是 `beidanci`（12000 天）。**换密钥会导致覆盖安装失败**，务必留着。
- `targetSdk 34`：这样 Android 15 不会强制边到边，状态栏/导航栏颜色由原生 `applyChrome()` 显式跟随主题，观感最稳。
- 改前端（`www/`）后重新 `assembleRelease` 即可，assets 直接映射到 `www/`。

## 七、验证脚本（都不需要看图）

| 脚本 | 作用 |
| --- | --- |
| `tools/ui_check.py` | Playwright 走一遍主要流程并截图 |
| `tools/ui_audit.py` | 几何/溢出/对比度审计（含 WCAG 对比度计算） |
| `tools/ui_audit2.py` | 第二轮交互审计（收藏、单词本改名删除、空态、长名字） |
| `tools/device_check.py` | 真机/模拟器端到端：装包 → CDP 驱动 30+ 断言 → 截图像素分析 → 冷启持久化 |
| `tools/device_quick.py` | 真机触摸验证「点整行=标生词、已学 −1」+ 右下角「展开」按钮 + 撤销 + 冷启保持 |
| `tools/audit_quick.py` | 浏览器端同项验证（含两种视口、默认全已学、面板三档、生词筛选、行高与按钮位置） |
| `tools/audit_font.py` | 字体验收：词头/音标/例句无衬线、音标不斜体、行高不被撑开、窄屏省略规则 |
| `tools/device_groups.py` | 真机确认板块/补充词单元可进入、标题不错位 |
| `tools/verify_groups.py` | 浏览器端板块与补充词回归（四个板块标题逐个核对） |
| `tools/device_dot.py` | 真机像素级验收「空心圈 → 实心」：中心取样、环像素计数、对比度 |
| `tools/audit_delbook.py` | 删本语义回归：进度不动、次数递减、撤销整本还原（含顺序）、落盘 |
| `tools/device_delbook.py` | 真机删本 + 撤销按钮真实触摸，冷启动后仍还原 |
| `tools/audit_backup.py` | 浏览器端备份往返：导出 → 清空 → 恢复 → 刷新后仍在，含坏数据拒绝 |
| `tools/device_backup.py` | 真机备份：写进下载 → 剪贴板 → 卸载重装 → 恢复；并验证「就地升级保数据」 |
| `tools/device_upgrade.py` | 覆盖安装（`adb install -r`）保数据：进度/收藏/单词本逐项比对 |
| `tools/device_release.py` | 正式包冒烟：没有调试口时用 adb 真点击 + 截图像素变化判断 |
| `tools/shot_me.py` | 给「我的 · 数据」拍预览图 |
| `tools/detail_dump.py` | 打印展开卡片的各个内容块，确认详情完整 |
| `tools/previews.py` | 生成 `dist/preview-*.png` |
| `tools/ascii_map.py` | 把截图降成字符图，方便无图像输入时判断排版 |
| `tools/cdp.py` | 极简 stdlib WebSocket/CDP 客户端 |

浏览器侧要先起静态服务：`python -m http.server 8765 --directory app/www`，脚本访问 `http://127.0.0.1:8765`。

## 八、已知情况

- **极窄屏（≈288px 宽）下个别长音标会被省略号截断**：词头永远完整，音标只在放不下时省略，完整音标在展开详情里（UK/US 都有）。正常手机（≈390px 以上）不会触发。

- 车机镜像（`Car on x86_64`）的 SystemUI 把状态栏/导航栏画成不透明黑带，系统设置页也一样，属于镜像特性；真机上系统栏会跟页面同色。
- 该镜像上 `adb shell pm clear` 是空操作（清完数据还在），所以 `device_check.py` 改用 App 内的 `Store.reset()` + 重新加载来重置。
- 红宝书释义仅限个人学习使用；如果要发布，请替换释义等版权内容。
