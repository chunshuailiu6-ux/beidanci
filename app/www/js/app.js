/* 红宝书 · 背单词 —— 界面与交互 */
(function () {
  'use strict';

  var D = window.Dict, S = window.Store;
  var viewEl = document.getElementById('view');
  var tabEl = document.getElementById('tabbar');
  var sheetRoot = document.getElementById('sheet-root');
  var toastEl = document.getElementById('toast');

  /* ===================== 工具 ===================== */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function el(html) {
    var d = document.createElement('div');
    d.innerHTML = html.trim();
    return d.firstElementChild;
  }

  /* ===================== 原生桥：发音 / 触感 ===================== */
  function nativeB() {
    return (typeof window.AndroidBridge === 'object' && window.AndroidBridge) ? window.AndroidBridge : null;
  }
  function speak(text) {
    var accent = S.s().set.accent;
    var b = nativeB();
    if (b && b.speak) { b.speak(text, accent); return; }
    try {
      var u = new SpeechSynthesisUtterance(text);
      u.lang = accent === 'uk' ? 'en-GB' : 'en-US';
      u.rate = 0.92;
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(u);
    } catch (e) { /* 无语音环境 */ }
  }
  function haptic() {
    var b = nativeB();
    if (b && b.tap) { b.tap(); return; }
    if (navigator.vibrate) { try { navigator.vibrate(8); } catch (e) {} }
  }

  /* ===================== 图标 ===================== */
  var SVG = {
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.6l4.3 4.3L19 7.6"/></svg>',
    book: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 5.6A2.1 2.1 0 0 1 6.6 3.5H18a.9.9 0 0 1 .9.9v15.2a.9.9 0 0 1-.9.9H6.6a2.1 2.1 0 0 1-2.1-2.1z"/><path d="M4.5 17.2h13.5"/><path d="M8.4 7.6h6"/></svg>',
    stack: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4.2" width="16" height="4.4" rx="1.3"/><rect x="4" y="10" width="16" height="4.4" rx="1.3"/><rect x="4" y="15.8" width="16" height="4.4" rx="1.3"/></svg>',
    search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="11" cy="11" r="6.4"/><path d="M15.8 15.8L20 20"/></svg>',
    me: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8.4" r="3.6"/><path d="M4.8 20.2c.6-3.6 3.5-5.7 7.2-5.7s6.6 2.1 7.2 5.7"/></svg>',
    gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><circle cx="12" cy="12" r="3.1"/><path d="M12 3.6v2M12 18.4v2M4.4 12h2M17.6 12h2M6.6 6.6l1.4 1.4M16 16l1.4 1.4M17.4 6.6L16 8M8 16l-1.4 1.4"/></svg>',
    star: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"><path d="M12 3.4l2.7 5.7 6.1.8-4.5 4.3 1.1 6.2L12 17.5 6.6 20.4l1.1-6.2-4.5-4.3 6.1-.8z"/></svg>',
    chevL: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M14.5 5.5L8 12l6.5 6.5"/></svg>',
    chevR: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M9.5 5.5L16 12l-6.5 6.5"/></svg>',
    chevD: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 8.5L12 15l7-6.5"/></svg>',
    plus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
    dots: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="6" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="18" cy="12" r="1.5"/></svg>',
    sound: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.6h3.2L12 5.4v13.2L7.2 14.4H4z"/><path d="M15.6 9a4.2 4.2 0 0 1 0 6"/></svg>'
  };
  function starSVG(on) {
    return '<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" fill="' + (on ? 'currentColor' : 'none') + '"><path d="M12 3.4l2.7 5.7 6.1.8-4.5 4.3 1.1 6.2L12 17.5 6.6 20.4l1.1-6.2-4.5-4.3 6.1-.8z"/></svg>';
  }

  /* ===================== 主题 / 字号 ===================== */
  var mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  function applyTheme() {
    var th = S.s().set.theme;
    var dark = th === 'dark' || (th === 'auto' && mq && mq.matches);
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', dark ? '#131211' : '#F6F0E2');
    document.documentElement.style.setProperty('--f-scale', String(S.s().set.scale || 1));
    var b = nativeB();
    if (b && b.chrome) { try { b.chrome(dark ? 'dark' : 'light'); } catch (e) {} }
  }
  if (mq && mq.addEventListener) {
    mq.addEventListener('change', function () { if (S.s().set.theme === 'auto') applyTheme(); });
  }

  /* ===================== 路由 ===================== */
  var stack = [{ name: 'study' }];
  function top() { return stack[stack.length - 1]; }
  function go(name, params) {
    var v = { name: name };
    if (params) Object.keys(params).forEach(function (k) { v[k] = params[k]; });
    stack.push(v);
    openSet = {};
    paint();
  }
  function back() {
    if (stack.length > 1) { stack.pop(); openSet = {}; paint(); }
  }
  function switchTab(name) {
    if (top().name === name) { viewEl.scrollTop = 0; return; }
    stack = [{ name: name }];
    openSet = {};
    paint();
  }
  var openSet = {};

  /* ===================== 学习会话状态 ===================== */
  var nav = S.s().nav || {};
  var study = {
    type: (nav.bookId && S.book(nav.bookId)) ? 'book' : 'unit',
    gi: nav.group | 0,
    ui: nav.unit == null ? null : nav.unit,
    filter: nav.filter || 'all',
    page: nav.page | 0,
    bookId: nav.bookId || null
  };
  if (!D.groupByGi(study.gi)) study.gi = D.groups.length ? D.groups[0].gi : 0;

  function persistStudy() {
    S.nav({
      group: study.gi,
      unit: study.ui,
      page: study.page,
      filter: study.filter,
      bookId: study.type === 'book' ? study.bookId : null
    });
  }

  function currentUnit() {
    var us = D.unitsOfGroup(study.gi);
    if (!us.length) return null;
    for (var i = 0; i < us.length; i++) if (us[i].ui === study.ui) return us[i];
    study.ui = us[0].ui;
    return us[0];
  }

  function sourceWords() {
    var list;
    if (study.type === 'book') {
      var b = S.book(study.bookId);
      if (!b) { study.type = 'unit'; return []; }
      list = S.bookWords(study.bookId).map(function (i) { return D.get(i); }).filter(Boolean);
    } else {
      var u = currentUnit();
      list = u ? D.wordsInUnit(u.ui) : [];
    }
    if (study.filter === 'sp') list = list.filter(function (w) { return S.isMarked(w[0]); });
    else if (study.filter === 'fav') list = list.filter(function (w) { return S.favCount(w[0]) > 0; });
    return list;
  }

  /* 进度统计不受筛选影响：始终按当前单元 / 当前单词本的全量词算 */
  function scopeWords() {
    if (study.type === 'book') {
      if (!S.book(study.bookId)) return [];
      return S.bookWords(study.bookId).map(function (i) { return D.get(i); }).filter(Boolean);
    }
    var u = currentUnit();
    return u ? D.wordsInUnit(u.ui) : [];
  }

  /* 已学 = 全部 − 生词：默认全已学，标一个生词就减一 */
  function progress() {
    var all = scopeWords(), marked = 0;
    for (var i = 0; i < all.length; i++) if (S.isMarked(all[i][0])) marked++;
    return { marked: marked, learned: all.length - marked, total: all.length };
  }

  /* 标记后只更新头部进度条，不整页重绘（保住滚动位置和展开状态） */
  function updateProgress() {
    var p = progress();
    var pct = p.total ? Math.round(p.learned / p.total * 100) : 0;
    var bar = $('#view .hd-meta .bar > i');
    var cnt = $('#view .hd-meta .counts');
    if (bar) bar.style.width = pct + '%';
    if (cnt) cnt.innerHTML = '已学 <b>' + p.learned + '</b> / ' + p.total
      + (p.marked ? ' · 生词 ' + p.marked : '');
  }

  /* ===================== 备份：导出 / 导入 ===================== */
  var BK_NATIVE = typeof window.AndroidBackup !== 'undefined';
  var BK_PREFIX = 'bkjson:';

  function bkPad(n) { return (n < 10 ? '0' : '') + n; }

  function bkStamp() {
    var d = new Date();
    return d.getFullYear() + bkPad(d.getMonth() + 1) + bkPad(d.getDate())
      + '-' + bkPad(d.getHours()) + bkPad(d.getMinutes()) + bkPad(d.getSeconds());
  }

  function bkSave(json, tag) {
    if (BK_NATIVE) {
      try { return JSON.parse(AndroidBackup.save(json, tag)); } catch (e) { return { ok: false, err: '保存失败' }; }
    }
    var name = tag + '-' + bkStamp() + '.json';
    try { localStorage.setItem(BK_PREFIX + name, json); } catch (e) { return { ok: false, err: '空间不足' }; }
    bkPruneLs(tag);
    return { ok: true, name: name, local: true, where: '浏览器 localStorage' };
  }

  function bkPruneLs(tag) {
    try {
      var names = [];
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf(BK_PREFIX) === 0 && k.slice(BK_PREFIX.length).indexOf(tag + '-') === 0) {
          names.push(k.slice(BK_PREFIX.length));
        }
      }
      names.sort();
      while (names.length > 6) localStorage.removeItem(BK_PREFIX + names.shift());
    } catch (e) {}
  }

  function bkList() {
    if (BK_NATIVE) {
      try { return JSON.parse(AndroidBackup.list()) || []; } catch (e) { return []; }
    }
    var out = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf(BK_PREFIX) === 0) {
          var v = localStorage.getItem(k) || '';
          out.push({ name: k.slice(BK_PREFIX.length), size: v.length, time: 0, where: '浏览器' });
        }
      }
    } catch (e) {}
    out.sort(function (a, b) { return a.name < b.name ? 1 : -1; });
    return out;
  }

  function bkRead(name) {
    if (BK_NATIVE) {
      try {
        var r = JSON.parse(AndroidBackup.read(name));
        return r && r.ok ? r.data : null;
      } catch (e) { return null; }
    }
    try { return localStorage.getItem(BK_PREFIX + name); } catch (e) { return null; }
  }

  function bkWhen(ms) {
    if (!ms) return '';
    var d = new Date(ms);
    return d.getFullYear() + '-' + bkPad(d.getMonth() + 1) + '-' + bkPad(d.getDate())
      + ' ' + bkPad(d.getHours()) + ':' + bkPad(d.getMinutes());
  }

  function bkKB(n) { return (n / 1024).toFixed(1) + ' KB'; }

  function exportSheet() {
    var st = S.stats();
    var json = JSON.stringify(S.exportObj());
    openSheet('<div class="sheet-hd"><h3>导出备份</h3>'
      + '<p>收藏 ' + st.favs + ' 次 · 生词 ' + st.flagged + ' 个 · 单词本 ' + st.books
      + ' 本 · 约 ' + bkKB(json.length) + '</p></div>'
      + '<div class="sheet-body">'
      + '<button class="pickitem" data-act="bk-do-save"><span class="tick">↓</span>'
      + '<span class="nm">保存到「下载」</span><span class="ct">下载/beidanci</span></button>'
      + '<button class="pickitem" data-act="bk-do-share"><span class="tick">↗</span>'
      + '<span class="nm">分享出去</span><span class="ct">微信 · 网盘</span></button>'
      + '<button class="pickitem" data-act="bk-do-copy"><span class="tick">⧉</span>'
      + '<span class="nm">复制 JSON</span><span class="ct">' + bkKB(json.length) + '</span></button>'
      + '<div class="empty" style="padding:16px 24px 6px"><p style="font-size:12px">'
      + '存在「下载/beidanci」里，卸载也不会被删；重装后在「恢复」里用「选择备份文件」选回来。'
      + '最保险是再点一次「分享出去」存到网盘或发给自己。</p></div>'
      + '</div>');
  }

  function importSheet() {
    var list = bkList().slice(0, 20);
    var rows = list.map(function (b) {
      return '<button class="pickitem" data-act="bk-restore" data-name="' + esc(b.name) + '">'
        + '<span class="tick">↺</span><span class="nm">' + esc(b.name) + '</span>'
        + '<span class="ct">' + (b.time ? bkWhen(b.time) : '') + ' ' + bkKB(b.size) + '</span></button>';
    }).join('');
    openSheet('<div class="sheet-hd"><h3>从备份恢复</h3>'
      + '<p>' + (list.length ? '选一份覆盖当前数据' : '还没有可直接读取的备份') + '</p></div>'
      + '<div class="sheet-body">'
      + (BK_NATIVE ? '<button class="pickitem" data-act="bk-do-pick"><span class="tick">⇱</span>'
        + '<span class="nm">选择备份文件…</span><span class="ct">下载/beidanci</span></button>' : '')
      + rows
      + '<button class="pickitem" data-act="bk-do-paste"><span class="tick">⧉</span>'
      + '<span class="nm">从剪贴板恢复</span><span class="ct">粘贴 JSON</span></button>'
      + (list.length ? '' : '<div class="empty" style="padding:16px 24px 6px"><p style="font-size:12px">'
        + '重装后系统不让读旧安装写的文件，改用上面的「选择备份文件」把 beidanci/*.json 选回来即可。</p></div>')
      + '</div>');
  }

  function applyBackup(text, src) {
    if (!text || !text.trim()) { toast('没有内容'); return; }
    var obj;
    try { obj = JSON.parse(text); } catch (e) { toast('不是有效的 JSON'); return; }
    var favN = obj.fav ? Object.keys(obj.fav).length : 0;
    var revN = obj.rev ? Object.keys(obj.rev).length : 0;
    var bk = Array.isArray(obj.books) ? obj.books.length : 0;
    confirmSheet('用这份备份覆盖当前数据？',
      (src ? src + '：' : '') + '备份里 收藏 ' + favN + ' 词 · 生词 ' + revN + ' 个 · 单词本 ' + bk + ' 本；'
      + '当前 收藏 ' + Object.keys(S.s().fav).length + ' 词 · 生词 ' + S.stats().flagged + ' 个。覆盖后无法撤销。',
      '确认恢复', function () {
        try {
          var r = S.importObj(obj);
          study = { type: 'unit', gi: 0, ui: null, filter: 'all', page: 0, bookId: null };
          applyTheme();
          stack = [{ name: 'study' }];
          paint();
          toast('已恢复 ' + r.flagged + ' 个生词标记 · ' + r.books + ' 本单词本');
        } catch (e) {
          toast('恢复失败：' + e.message);
        }
      });
  }

  function autoBackup() {
    if (!BK_NATIVE) return;
    var s = S.s().set;
    if (s.autoBackup === false) return;
    if (!Object.keys(S.s().fav).length && !Object.keys(S.s().rev).length) return;
    if (Date.now() - (s.lastAuto || 0) < 12 * 3600 * 1000) return;
    try {
      var r = bkSave(JSON.stringify(S.exportObj()), 'auto');
      if (r && r.ok) S.set({ lastAuto: Date.now() });
    } catch (e) {}
  }

  window.__onBackupPick = function (text) {
    if (!text) { toast('没有取到文件内容'); return; }
    applyBackup(text, '从文件恢复');
  };

  /* ===================== 词条行 ===================== */
  function phoneOf(w) {
    var a = S.s().set.accent;
    var uk = D.uk(w), us = D.us(w);
    if (a === 'uk') return uk || us;
    return us || uk;
  }

  var POS_RE = /^((?:[a-z]{1,5}\.\s*){1,3})([\s\S]+)$/i;
  function senseLine(text) {
    var m = POS_RE.exec(text);
    if (m && m[2] && m[1].length < 18) {
      return '<div class="sense"><span class="pos">' + esc(m[1].trim()) + '</span><span class="txt">' + esc(m[2]) + '</span></div>';
    }
    return '<div class="sense"><span class="txt">' + esc(text) + '</span></div>';
  }

  function detailHTML(w) {
    var idx = w[0];
    var r = S.revOf(idx) || {};
    var senses = D.senses(w);
    var h = '';

    h += '<div class="dsec">';
    if (senses.length) {
      var shown = 0;
      for (var i = 0; i < senses.length && shown < 4; i++) { h += senseLine(senses[i]); shown++; }
    } else {
      h += senseLine(D.meaning(w));
    }
    h += '</div>';

    var uk = D.uk(w), us = D.us(w);
    if (uk || us) {
      h += '<div class="dsec"><div class="cap">音标</div><div class="sense">'
        + '<span class="pos">UK</span><span class="txt" style="font-family:var(--sans)">' + esc(uk || '—') + '</span>'
        + '<span class="pos" style="margin-left:12px">US</span><span class="txt" style="font-family:var(--sans)">' + esc(us || '—') + '</span>'
        + '</div></div>';
    }

    if (D.origin(w)) {
      h += '<div class="dsec"><div class="cap">词源 · 拆词</div><div class="origin">' + esc(D.origin(w)) + '</div></div>';
    }
    if (D.ex(w)) {
      h += '<div class="dsec"><div class="cap">例句</div><div class="quote">' + esc(D.ex(w)) + '</div>'
        + (D.exZh(w) ? '<div class="quote-zh">' + esc(D.exZh(w)) + '</div>' : '') + '</div>';
    }
    if (D.syn(w)) {
      h += '<div class="dsec"><div class="cap">同义替换</div><div class="sense"><span class="txt" style="font-family:var(--sans);color:var(--ink-2)">' + esc(D.syn(w)) + '</span></div></div>';
    }
    if (D.note(w)) {
      h += '<div class="dsec"><div class="tipline"><em>关联</em><span>' + esc(D.note(w)) + '</span></div></div>';
    }
    if (D.tip(w)) {
      h += '<div class="dsec"><div class="tipline"><em>易错</em><span>' + esc(D.tip(w)) + '</span></div></div>';
    }

    h += '<div class="marks">'
      + '<button class="mk' + (S.isMarked(idx) && r.s !== 1 ? ' on' : '') + '" data-act="mark" data-g="0" data-idx="' + idx + '">不认识</button>'
      + '<button class="mk' + (S.isMarked(idx) && r.s === 1 ? ' on' : '') + '" data-act="mark" data-g="1" data-idx="' + idx + '">模糊</button>'
      + '<button class="mk' + (!S.isMarked(idx) ? ' on' : '') + '" data-act="mark" data-g="2" data-idx="' + idx + '">认识</button>'
      + '</div>'
      + '<button class="speak" data-act="speak" data-idx="' + idx + '">' + SVG.sound + '朗读发音</button>'
      + '<div class="tipline" style="border-top:0;padding-top:11px;margin-top:2px;opacity:.85">'
      + '<em>出处</em><span>红宝书 #' + idx + ' · ' + esc(D.groupName(w)) + ' ' + esc(D.unitName(w)) + '</span></div>';

    return h;
  }

  function rowHTML(w, i, pos) {
    var idx = w[0];
    var cnt = S.favCount(idx);
    var done = S.isMarked(idx);
    var ph = phoneOf(w);
    var opens = !!openSet[idx];
    return '<li class="wrow' + (cnt ? ' fav' : '') + (done ? ' done' : '') + (opens ? ' open' : '') + '" data-idx="' + idx + '" style="--d:' + Math.min(i * 15, 260) + 'ms">'
      + '<div class="wmain" data-act="quick-done" data-idx="' + idx + '" role="button" tabindex="0"'
      + ' aria-label="' + (done ? '取消生词标记' : '标记为生词') + '">'
      + '<span class="widx">' + pad2(pos || (i + 1)) + '</span>'
      + '<div class="wbody">'
      + '<div class="whead"><span class="wh">' + esc(D.word(w)) + '</span>'
      + (ph ? '<span class="wph">' + esc(ph) + '</span>' : '') + '</div>'
      + '<div class="wdef">' + esc(D.meaning(w)) + '</div>'
      + '</div>'
      + '<span class="wq-dot' + (done ? ' on' : '') + '" aria-hidden="true"></span>'
      + '<button class="wstar' + (cnt ? ' on' : '') + '" data-act="fav" data-idx="' + idx + '" aria-label="收藏">'
      + starSVG(cnt > 0) + '<span class="cnt">' + (cnt || '') + '</span></button>'
      + '<button class="wexp" data-act="toggle" data-idx="' + idx + '">' + (opens ? '收起' : '展开') + '</button>'
      + '</div>'
      + '<div class="wdetail"' + (opens ? ' style="height:auto"' : '') + '><div class="wdetail-in">' + detailHTML(w) + '</div></div>'
      + '</li>';
  }

  function listHTML(words, startAt) {
    if (!words.length) {
      if (study.filter === 'sp') {
        return '<div class="empty"><div class="glyph">生</div><h3>还没有标生词</h3>'
          + '<p>点任意一行，右边空心圈变成实心，就算标了生词；上面的「已学」会减一，再点一下取消。</p></div>';
      }
      return '<div class="empty"><div class="glyph">空</div><h3>这一组没有词</h3>'
        + '<p>换个筛选条件，或者翻到别的单元看看。</p></div>';
    }
    var from = startAt || 0;
    var h = '<ul class="wlist">';
    for (var i = 0; i < words.length; i++) h += rowHTML(words[i], i, from + i + 1);
    return h + '</ul>';
  }

  function pagerHTML(page, pages) {
    return '<div class="pager">'
      + '<button class="pgbtn" data-act="page" data-dir="-1"' + (page <= 0 ? ' disabled' : '') + '>' + SVG.chevL + '</button>'
      + '<div class="pgnum"><b>' + (page + 1) + '</b>／' + pages + ' 页</div>'
      + '<button class="pgbtn" data-act="page" data-dir="1"' + (page >= pages - 1 ? ' disabled' : '') + '>' + SVG.chevR + '</button>'
      + '</div>';
  }

  function brandHTML(label, acts) {
    return '<div class="hd-top">'
      + '<span class="brand"><span class="seal">红</span><span class="t">' + esc(label) + '</span></span>'
      + '<div class="hd-acts">' + (acts || '') + '</div></div>';
  }

  /* ===================== 视图：背单词 ===================== */
  function viewStudy() {
    var words = sourceWords();
    var per = S.s().set.perPage || 20;
    var pages = Math.max(1, Math.ceil(words.length / per));
    if (study.page > pages - 1) study.page = pages - 1;
    if (study.page < 0) study.page = 0;
    var slice = words.slice(study.page * per, study.page * per + per);

    var title, totalWords, learned;
    if (study.type === 'book') {
      var b = S.book(study.bookId);
      title = b ? b.name : '单词本';
    } else {
      var g = D.groupByGi(study.gi);
      title = g ? g.name : '词库';
    }
    var pr = progress();
    totalWords = pr.total;
    learned = pr.learned;
    var pct = totalWords ? Math.round(learned / totalWords * 100) : 0;
    var pill = '';
    if (study.type === 'unit') {
      var cu = currentUnit();
      pill = '<button class="pill" data-act="pick-unit">' + esc(cu ? cu.name : '选择单元') + SVG.chevD + '</button>';
    } else {
      pill = '<button class="pill" data-act="pick-unit">' + (totalWords ? '共 ' + totalWords + ' 词' : '空本') + SVG.chevD + '</button>';
    }

    var filters = [['all', '全部'], ['sp', '生词'], ['fav', '已收藏']].map(function (f) {
      return '<button class="fbtn' + (study.filter === f[0] ? ' on' : '') + '" data-act="filter" data-f="' + f[0] + '">' + f[1] + '</button>';
    }).join('');

    return '<header class="hd">'
      + brandHTML('Hongbaoshu · 2027',
        '<button class="iconbtn" data-act="go" data-view="search" aria-label="搜索">' + SVG.search + '</button>'
        + '<button class="iconbtn" data-act="go" data-view="me" aria-label="我的">' + SVG.gear + '</button>')
      + '<div class="hd-title"><h1>' + esc(title) + '</h1>' + pill + '</div>'
      + '<div class="hd-meta"><div class="bar"><i style="width:' + pct + '%"></i></div>'
      + '<div class="counts">已学 <b>' + learned + '</b> / ' + totalWords
      + (pr.marked ? ' · 生词 ' + pr.marked : '') + '</div></div>'
      + '<div class="filters">' + filters + '</div>'
      + '</header>'
      + listHTML(slice, study.page * per)
      + (pages > 1 ? pagerHTML(study.page, pages) : '<div style="height:26px"></div>');
  }

  /* ===================== 视图：单词本列表 ===================== */
  function viewBooks() {
    var books = S.books();
    var cards = books.map(function (b, i) {
      var n = S.bookWords(b.id).length;
      return '<button class="bcard" data-act="open-book" data-book="' + b.id + '" style="--d:' + Math.min(i * 40, 240) + 'ms">'
        + '<h3>' + esc(b.name) + '</h3>'
        + '<div class="n"><b>' + n + '</b> 词</div></button>';
    }).join('');

    return '<header class="hd">'
      + brandHTML('Wordbooks', '<button class="iconbtn" data-act="new-book" aria-label="新建">' + SVG.plus + '</button>')
      + '<div class="hd-title"><h1>单词本</h1></div>'
      + '<div class="hd-meta" style="margin-top:6px"><div class="counts">' + books.length + ' 本 · 收藏 <b>' + S.favTotal() + '</b> 次</div></div>'
      + '<div style="height:12px"></div>'
      + '</header>'
      + '<div class="books">' + cards
      + '<button class="bcard new" data-act="new-book"><span><span class="plus">＋</span>新建单词本</span></button>'
      + '</div>'
      + '<div class="empty" style="padding-top:6px"><p>一个词可以同时收进多个本子，<br>词条右上角的数字就是它被收藏的次数。</p></div>';
  }

  /* ===================== 视图：单词本详情 ===================== */
  function viewBook(v) {
    var b = S.book(v.bookId);
    if (!b) return '<div class="empty"><h3>这本不见了</h3></div>';
    var idxs = S.bookWords(b.id);
    var words = idxs.map(function (i) { return D.get(i); }).filter(Boolean);
    var cross = words.reduce(function (a, w) { return a + S.favCount(w[0]); }, 0);

    return '<div class="navbar"><div class="navbar-row">'
      + '<button class="backbtn" data-act="back" aria-label="返回">' + SVG.chevL + '</button>'
      + '<h1>' + esc(b.name) + '</h1>'
      + '<button class="iconbtn" data-act="book-menu" data-book="' + b.id + '" aria-label="更多">' + SVG.dots + '</button>'
      + '</div></div>'
      + '<div style="padding:14px 16px 6px">'
      + '<div class="counts" style="margin-bottom:12px">本内 <b>' + words.length + '</b> 词 · 累计被收藏 <b>' + cross + '</b> 次</div>'
      + '<button class="btnline solid" data-act="study-book" data-book="' + b.id + '"' + (words.length ? '' : ' disabled') + '>开始背这本</button>'
      + '</div>'
      + (words.length ? listHTML(words)
        : '<div class="empty"><div class="glyph">零</div><h3>还是空的</h3><p>在词条右边点星号，就能把它收进这里。</p></div>');
  }

  /* ===================== 视图：搜索 ===================== */
  function viewSearch() {
    return '<header class="hd">'
      + brandHTML('Search', '')
      + '<div class="hd-title" style="margin-bottom:12px"><h1>搜索</h1></div>'
      + '<div class="searchbar" id="sbar" style="margin:0 0 12px">' + SVG.search
      + '<input id="sq" type="search" placeholder="词形或中文释义" autocomplete="off" autocorrect="off" spellcheck="false">'
      + '<button class="clr" data-act="clr-search" aria-label="清空">✕</button>'
      + '</div></header>'
      + '<div id="sresults"><div class="empty"><div class="glyph">检</div><h3>查一个词</h3>'
      + '<p>输入英文或中文，从 ' + D.size + ' 个词条里找。<br>点星号即可收藏。</p></div></div>';
  }

  function renderSearchResults(q) {
    var box = $('#sresults');
    if (!box) return;
    if (!q) {
      box.innerHTML = '<div class="empty"><div class="glyph">检</div><h3>查一个词</h3>'
        + '<p>输入英文或中文，从 ' + D.size + ' 个词条里找。<br>点星号即可收藏。</p></div>';
      return;
    }
    var res = D.search(q, 50);
    if (!res.length) {
      box.innerHTML = '<div class="empty"><div class="glyph">无</div><h3>没找到「' + esc(q) + '」</h3><p>换个拼写，或者用中文释义搜搜看。</p></div>';
      return;
    }
    box.innerHTML = '<div class="sect"><h2>找到 ' + res.length + ' 条</h2></div>' + listHTML(res);
  }

  /* ===================== 视图：我的 ===================== */
  function viewMe() {
    var st = S.stats();
    var seg = function (act, key, opts, cur) {
      return '<div class="seg">' + opts.map(function (o) {
        return '<button class="' + (cur === o[0] ? 'on' : '') + '" data-act="' + act + '" data-v="' + o[0] + '">' + o[1] + '</button>';
      }).join('') + '</div>';
    };
    var s = S.s().set;

    return '<header class="hd">'
      + brandHTML('Me', '')
      + '<div class="hd-title"><h1>我的</h1></div>'
      + '<div class="hd-meta" style="margin-top:6px"><div class="counts">词库 ' + D.size + ' 词 · 红宝书 2027</div></div>'
      + '<div style="height:12px"></div></header>'
      + '<div class="sect"><h2>学习进度</h2></div>'
      + '<div class="stats">'
      + '<div class="stat hi"><b>' + (D.size - st.flagged) + '</b><span>已学词条</span></div>'
      + '<div class="stat"><b>' + st.flagged + '</b><span>生词</span></div>'
      + '<div class="stat"><b>' + st.due + '</b><span>待复习</span></div>'
      + '<div class="stat"><b>' + st.favs + '</b><span>累计收藏</span></div>'
      + '</div>'
      + '<div class="sect"><h2>设置</h2></div>'
      + '<div class="rows">'
      + '<div class="srow"><div class="k">发音口音</div>' + seg('set-accent', 'accent', [['us', '美式'], ['uk', '英式']], s.accent) + '</div>'
      + '<div class="srow"><div class="k">每页词数<small>一屏翻页的词量</small></div>' + seg('set-perpage', 'perPage', [['10', '10'], ['20', '20'], ['30', '30'], ['50', '50']], String(s.perPage)) + '</div>'
      + '<div class="srow"><div class="k">主题</div>' + seg('set-theme', 'theme', [['light', '浅'], ['dark', '深'], ['auto', '自动']], s.theme) + '</div>'
      + '<div class="srow"><div class="k">字号</div>' + seg('set-scale', 'scale', [['0.92', '小'], ['1', '标准'], ['1.1', '大']], String(s.scale)) + '</div>'
      + '</div>'
      + '<div class="sect"><h2>数据</h2></div>'
      + '<div class="rows">'
      + '<div class="srow"><div class="k">备份<small>收藏 · 进度 · 单词本 · 设置</small></div>'
      + '<div style="display:flex;gap:8px;flex:0 0 auto">'
      + '<button class="btnline" style="width:auto;height:34px;padding:0 14px" data-act="bk-export">导出</button>'
      + '<button class="btnline" style="width:auto;height:34px;padding:0 14px" data-act="bk-import">恢复</button>'
      + '</div></div>'
      + '<div class="srow"><div class="k">自动备份<small>每天一份到「下载/beidanci」</small></div>'
      + seg('bk-auto', 'autoBackup', [['on', '开'], ['off', '关']], (s.autoBackup === false ? 'off' : 'on')) + '</div>'
      + '<div class="srow"><div class="k">最近备份<small>' + (s.lastAuto ? bkWhen(s.lastAuto) : '还没有自动备份') + '</small></div>'
      + '<span class="counts">' + (s.lastAuto ? '自动' : '—') + '</span></div>'
      + '<div class="srow"><div class="k">收藏分布<small>词 → 单词本</small></div>'
      + '<span class="counts">' + S.favTotal() + ' 次 / ' + Object.keys(S.s().fav).length + ' 词</span></div>'
      + '<div class="srow"><div class="k">清空所有记录<small>收藏、单词本、学习进度</small></div>'
      + '<button class="btnline danger" style="width:auto;height:34px;padding:0 14px" data-act="ask-reset">清空</button></div>'
      + '</div>'
      + '<div class="empty" style="padding:26px 30px 34px"><p>词库来自 2027 考研英语红宝书<br>仅供个人学习使用</p></div>';
  }

  /* ===================== 底部导航 ===================== */
  var TABS = [
    { k: 'study', label: '背单词', icon: SVG.book },
    { k: 'books', label: '单词本', icon: SVG.stack },
    { k: 'search', label: '搜索', icon: SVG.search },
    { k: 'me', label: '我的', icon: SVG.me }
  ];
  function paintTabs() {
    var cur = top().name;
    var active = cur === 'book' ? 'books' : cur;
    var due = S.stats().due;
    tabEl.innerHTML = TABS.map(function (t) {
      var on = t.k === active;
      var badge = (t.k === 'study' && due > 0) ? '<span class="badge">' + (due > 99 ? '99+' : due) + '</span>' : '';
      return '<button class="tab' + (on ? ' on' : '') + '" data-act="tab" data-tab="' + t.k + '">'
        + t.icon + '<span>' + t.label + '</span>' + badge + '</button>';
    }).join('');
  }

  /* ===================== 渲染 ===================== */
  function paint() {
    var v = top();
    var html;
    if (v.name === 'study') html = viewStudy();
    else if (v.name === 'books') html = viewBooks();
    else if (v.name === 'book') html = viewBook(v);
    else if (v.name === 'search') html = viewSearch();
    else html = viewMe();

    viewEl.innerHTML = html;
    viewEl.className = 'view view-enter';
    viewEl.scrollTop = 0;
    paintTabs();
    if (v.name === 'search') {
      var q = $('#sq');
      if (q) setTimeout(function () { q.focus(); }, 60);
    }
    // 恢复已展开行的高度
    Object.keys(openSet).forEach(function (idx) {
      var li = viewEl.querySelector('.wrow[data-idx="' + idx + '"]');
      if (li) { var d = li.querySelector('.wdetail'); if (d) d.style.height = 'auto'; }
    });
  }

  /* ===================== 行内交互 ===================== */
  function syncStar(idx, pop) {
    $$('.wstar[data-idx="' + idx + '"]').forEach(function (btn) {
      var c = S.favCount(idx);
      btn.classList.toggle('on', c > 0);
      var svg = btn.querySelector('svg');
      if (svg) svg.setAttribute('fill', c > 0 ? 'currentColor' : 'none');
      var cnt = btn.querySelector('.cnt');
      if (cnt) {
        cnt.textContent = c > 0 ? c : '';
        if (pop && c > 0) { cnt.classList.remove('pop'); void cnt.offsetWidth; cnt.classList.add('pop'); }
      }
    });
    $$('.wrow[data-idx="' + idx + '"]').forEach(function (r) {
      r.classList.toggle('fav', S.favCount(idx) > 0);
    });
  }

  function toggleRow(li) {
    var d = li.querySelector('.wdetail');
    if (!d) return;
    var chip = li.querySelector('.wexp');
    var isOpen = li.classList.contains('open');
    if (isOpen) {
      d.style.height = d.scrollHeight + 'px';
      li.classList.remove('open');
      requestAnimationFrame(function () { d.style.height = '0px'; });
      delete openSet[li.dataset.idx];
      if (chip) chip.textContent = '展开';
    } else {
      li.classList.add('open');
      d.style.height = d.scrollHeight + 'px';
      openSet[li.dataset.idx] = 1;
      if (chip) chip.textContent = '收起';
      var onEnd = function (ev) {
        if (ev.propertyName !== 'height') return;
        d.removeEventListener('transitionend', onEnd);
        if (li.classList.contains('open')) d.style.height = 'auto';
      };
      d.addEventListener('transitionend', onEnd);
    }
  }

  function syncMark(idx) {
    var r = S.revOf(idx) || {};
    var marked = S.isMarked(idx);
    $$('.wrow[data-idx="' + idx + '"] .mk').forEach(function (b) {
      var g = +b.dataset.g;
      b.classList.toggle('on', g === 2 ? !marked : (g === 1 ? marked && r.s === 1 : marked && r.s !== 1));
    });
    $$('.wrow[data-idx="' + idx + '"] .wq-dot').forEach(function (d) {
      d.classList.toggle('on', marked);
    });
    $$('.wrow[data-idx="' + idx + '"] .wmain').forEach(function (m) {
      m.setAttribute('aria-label', marked ? '取消生词标记' : '标记为生词');
    });
    $$('.wrow[data-idx="' + idx + '"]').forEach(function (r2) {
      r2.classList.toggle('done', marked);
    });
  }

  /* ===================== 弹层 ===================== */
  var pendingOk = null;
  function openSheet(html) {
    closeSheet(true);
    var wrap = el('<div class="sheet-wrap"><div class="sheet-bd" data-act="sheet-close"></div>'
      + '<div class="sheet"><div class="grip"></div>' + html + '</div></div>');
    sheetRoot.appendChild(wrap);
  }
  function closeSheet(instant) {
    var wrap = sheetRoot.firstElementChild;
    if (!wrap) return;
    if (instant) { sheetRoot.innerHTML = ''; return; }
    var sh = wrap.querySelector('.sheet');
    if (sh) sh.classList.add('closing');
    var bd = wrap.querySelector('.sheet-bd');
    if (bd) bd.style.opacity = '0';
    setTimeout(function () { sheetRoot.innerHTML = ''; }, 200);
  }

  function favSheet(idx) {
    var w = D.get(idx);
    if (!w) return;
    var books = S.books();
    var cnt = S.favCount(idx);
    var body = books.map(function (b) {
      var on = S.inBook(idx, b.id);
      return '<button class="pickitem' + (on ? ' on' : '') + '" data-act="pick-book" data-idx="' + idx + '" data-book="' + b.id + '">'
        + '<span class="tick">✓</span><span class="nm">' + esc(b.name) + '</span>'
        + '<span class="ct">' + S.bookWords(b.id).length + ' 词</span></button>';
    }).join('');

    openSheet('<div class="sheet-hd"><h3>收藏到单词本</h3>'
      + '<p>' + esc(D.word(w)) + ' · 已被收藏 <b id="favcnt" style="font-family:var(--sans);font-weight:500">' + cnt + '</b> 次</p></div>'
      + '<div class="sheet-body">' + body
      + '<div class="empty" style="padding:20px 24px 8px"><p style="font-size:12px">勾选多个本，收藏次数就会累加。</p></div></div>'
      + '<div class="sheet-foot"><button class="btnline" data-act="pick-new" data-idx="' + idx + '">＋ 新建单词本并收藏</button></div>');
  }

  function unitSheet() {
    var gi = study.gi;
    var groups = D.groups.map(function (g) {
      return '<button class="uchip' + (g.gi === gi ? ' on' : '') + '" data-act="pick-group" data-gi="' + g.gi + '">'
        + esc(g.name) + '<small>' + g.count + '</small></button>';
    }).join('');
    var units = D.unitsOfGroup(gi).map(function (u) {
      var ws = D.wordsInUnit(u.ui);
      var done = ws.length - ws.filter(function (w) { return S.isMarked(w[0]); }).length;
      return '<button class="uchip' + (u.ui === study.ui && study.type === 'unit' ? ' on' : '') + '" data-act="pick-unit-go" data-ui="' + u.ui + '">'
        + esc(u.name) + '<small>' + done + '/' + u.count + '</small></button>';
    }).join('');

    openSheet('<div class="sheet-hd"><h3>选择学习范围</h3><p>按板块和单元取词，共 ' + D.size + ' 词</p></div>'
      + '<div class="sheet-body"><div class="unitlist">' + groups + '</div>'
      + '<div class="unitlist">' + units + '</div></div>');
  }

  function promptSheet(title, value, hint, onOk) {
    pendingOk = onOk;
    openSheet('<div class="sheet-hd"><h3>' + esc(title) + '</h3>' + (hint ? '<p>' + esc(hint) + '</p>' : '') + '</div>'
      + '<div style="padding:16px 20px 4px"><input id="prompt-input" type="text" value="' + esc(value || '') + '" maxlength="18" '
      + 'style="width:100%;padding:12px 14px;border:1px solid var(--rule-2);border-radius:11px;background:var(--paper);color:var(--ink);font-family:inherit;font-size:16px;outline:none"></div>'
      + '<div class="sheet-foot" style="display:flex;gap:10px">'
      + '<button class="btnline" data-act="prompt-cancel">取消</button>'
      + '<button class="btnline solid" data-act="prompt-ok">确定</button></div>');
    setTimeout(function () {
      var inp = document.getElementById('prompt-input');
      if (inp) { inp.focus(); inp.select(); }
    }, 120);
  }

  function bookMenuSheet(bookId) {
    var b = S.book(bookId);
    if (!b) return;
    openSheet('<div class="sheet-hd"><h3>' + esc(b.name) + '</h3><p>' + S.bookWords(bookId).length + ' 个词</p></div>'
      + '<div class="sheet-body">'
      + '<button class="pickitem" data-act="rename-book" data-book="' + bookId + '"><span class="nm">重命名</span></button>'
      + '<button class="pickitem" data-act="del-book" data-book="' + bookId + '"><span class="nm" style="color:var(--seal)">删除这个单词本</span></button>'
      + '</div><div class="sheet-foot"></div>');
  }

  function confirmSheet(title, desc, okLabel, onOk) {
    pendingOk = onOk;
    openSheet('<div class="sheet-hd"><h3>' + esc(title) + '</h3><p>' + esc(desc) + '</p></div>'
      + '<div class="sheet-foot" style="display:flex;gap:10px">'
      + '<button class="btnline" data-act="prompt-cancel">取消</button>'
      + '<button class="btnline solid" data-act="prompt-ok" style="border-color:var(--seal);background:var(--seal)">' + esc(okLabel) + '</button></div>');
  }

  /* ===================== 提示 ===================== */
  var toastTimer = null;
  var pendingUndo = null;
  function toast(msg) {
    pendingUndo = null;
    toastEl.textContent = msg;
    toastEl.classList.add('on');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('on'); }, 1600);
  }

  /* 带「撤销」的提示：删除单词本这类操作给 5 秒后悔期 */
  function toastUndo(msg, label, cb) {
    pendingUndo = cb;
    toastEl.innerHTML = '<span>' + esc(msg) + '</span>'
      + '<button class="toast-act" data-act="toast-undo">' + esc(label) + '</button>';
    toastEl.classList.add('on');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toastEl.classList.remove('on');
      pendingUndo = null;
    }, 5400);
  }

  /* ===================== 事件 ===================== */
  document.addEventListener('click', function (e) {
    var t = e.target.closest ? e.target.closest('[data-act]') : null;
    if (!t) return;
    var act = t.dataset.act;
    var idx = t.dataset.idx ? +t.dataset.idx : 0;
    var bookId = t.dataset.book;

    switch (act) {
      case 'toggle': {
        var li = t.closest('.wrow');
        if (li) toggleRow(li);
        break;
      }
      case 'fav':
        favSheet(idx);
        haptic();
        break;
      case 'speak': {
        var w = D.get(idx);
        if (w) speak(D.word(w));
        break;
      }
      case 'mark': {
        var g = +t.dataset.g;
        if (g === 2) { S.unmark(idx); toast('已标为「已学」'); }
        else { S.review(idx, g); toast(g === 1 ? '已标为生词 · 模糊' : '已标为生词 · 不认识'); }
        syncMark(idx);
        updateProgress();
        haptic();
        break;
      }
      case 'quick-done': {
        // 整行都是「标生词」的点击区，但滑动（翻页/滚动）不能算数，否则一划就误标
        if (t.classList.contains('wmain') && Date.now() - lastDragAt < 260) break;
        if (S.isMarked(idx)) {
          S.unmark(idx);
          toast('已取消生词标记');
        } else {
          S.mark(idx);
          toast('已标为生词 · 已学 −1');
        }
        syncMark(idx);
        updateProgress();
        haptic();
        break;
      }
      case 'pick-book': {
        var on = S.toggleFav(idx, bookId);
        t.classList.toggle('on', on);
        var fc = $('#favcnt');
        if (fc) fc.textContent = S.favCount(idx);
        syncStar(idx, true);
        haptic();
        if (top().name === 'book' && !on) {
          // 从本子里移除了，刷新列表
          var sk = sheetRoot.innerHTML;
          paint();
          sheetRoot.innerHTML = sk;
        }
        break;
      }
      case 'pick-new': {
        var targetIdx = idx;
        promptSheet('新建单词本', '', '创建后会把这个词直接收藏进去', function (name) {
          var nb = S.createBook(name, true);
          S.addFav(targetIdx, nb.id);
          syncStar(targetIdx, true);
          toast('已收藏到「' + nb.name + '」');
          if (top().name === 'books') paint();
        });
        break;
      }
      case 'sheet-close':
        closeSheet();
        break;
      case 'prompt-cancel':
        pendingOk = null;
        closeSheet();
        break;
      case 'prompt-ok': {
        var fn = pendingOk;
        pendingOk = null;
        var inp = document.getElementById('prompt-input');
        var val = inp ? inp.value : '';
        closeSheet();
        if (fn) fn(val);
        break;
      }
      case 'page': {
        var dir = +t.dataset.dir;
        var per = S.s().set.perPage || 20;
        var total = sourceWords().length;
        var pages = Math.max(1, Math.ceil(total / per));
        var np = Math.min(pages - 1, Math.max(0, study.page + dir));
        if (np !== study.page) {
          study.page = np;
          openSet = {};
          persistStudy();
          paint();
          viewEl.scrollTop = 0;
        }
        break;
      }
      case 'filter':
        study.filter = t.dataset.f;
        study.page = 0;
        openSet = {};
        persistStudy();
        paint();
        break;
      case 'pick-unit':
        unitSheet();
        break;
      case 'pick-group': {
        var gi = +t.dataset.gi;
        study.gi = gi;
        study.type = 'unit';
        study.ui = null;
        study.page = 0;
        currentUnit();
        persistStudy();
        unitSheet();
        break;
      }
      case 'pick-unit-go': {
        study.type = 'unit';
        study.ui = +t.dataset.ui;
        study.page = 0;
        openSet = {};
        persistStudy();
        closeSheet();
        if (top().name !== 'study') { stack = [{ name: 'study' }]; }
        paint();
        break;
      }
      case 'tab':
        switchTab(t.dataset.tab);
        break;
      case 'go':
        go(t.dataset.view);
        break;
      case 'back':
        back();
        break;
      case 'open-book':
        go('book', { bookId: bookId });
        break;
      case 'study-book': {
        study.type = 'book';
        study.bookId = bookId;
        study.filter = 'all';
        study.page = 0;
        openSet = {};
        persistStudy();
        stack = [{ name: 'study' }];
        paint();
        break;
      }
      case 'book-menu':
        bookMenuSheet(bookId);
        break;
      case 'new-book':
        promptSheet('新建单词本', '', '比如「易错」「写作替换词」', function (name) {
          if (!name.trim()) { toast('名字不能为空'); return; }
          S.createBook(name, true);
          if (top().name === 'books') paint();
          toast('已创建');
        });
        break;
      case 'rename-book': {
        var b = S.book(bookId);
        promptSheet('重命名', b ? b.name : '', '', function (name) {
          if (name.trim()) { S.renameBook(bookId, name); paint(); toast('已改名'); }
        });
        break;
      }
      case 'del-book': {
        var bid = bookId;
        var bkName = (S.book(bid) || {}).name || '这个本';
        var inBook = S.bookWords(bid).length;
        var onlyHere = S.bookWords(bid).filter(function (i) { return S.booksOf(i).length === 1; }).length;
        closeSheet();
        setTimeout(function () {
          confirmSheet('删除「' + bkName + '」？',
            inBook + ' 个词会离开这个本，其中 ' + onlyHere + ' 个只在这个本里，会从「已收藏」里消失、收藏次数减 1。'
            + '学习进度不受影响，删完 5 秒内可撤销。',
            '删除', function () {
              var snap = S.snapshotBook(bid);
              S.deleteBook(bid);
              back();
              paint();
              toastUndo('已删除「' + bkName + '」', '撤销', function () {
                if (snap && S.restoreBook(snap)) {
                  paint();
                  toast('已恢复「' + bkName + '」');
                } else {
                  toast('恢复失败，可用备份恢复');
                }
              });
            });
        }, 220);
        break;
      }
      case 'toast-undo': {
        var fn = pendingUndo;
        pendingUndo = null;
        toastEl.classList.remove('on');
        if (toastTimer) clearTimeout(toastTimer);
        if (fn) fn();
        break;
      }
      case 'bk-export':
        exportSheet();
        break;
      case 'bk-import':
        importSheet();
        break;
      case 'bk-do-save': {
        var rSave = bkSave(JSON.stringify(S.exportObj()), 'manual');
        closeSheet(true);
        if (rSave && rSave.ok) {
          toast(rSave.where ? ('已保存到 ' + rSave.where) : '已保存');
        } else {
          toast('保存失败：' + ((rSave && rSave.err) || '未知错误'));
        }
        break;
      }
      case 'bk-do-share':
        if (BK_NATIVE) {
          AndroidBackup.share(JSON.stringify(S.exportObj()));
          closeSheet(true);
        } else {
          toast('浏览器里请用「复制 JSON」');
        }
        break;
      case 'bk-do-copy': {
        var jsCopy = JSON.stringify(S.exportObj());
        if (BK_NATIVE) AndroidBackup.copy(jsCopy);
        else { try { navigator.clipboard.writeText(jsCopy); } catch (e) {} }
        closeSheet(true);
        toast('已复制 ' + bkKB(jsCopy.length) + ' 的 JSON');
        break;
      }
      case 'bk-do-paste': {
        var tx = '';
        if (BK_NATIVE) tx = AndroidBackup.paste();
        else tx = window.prompt('粘贴备份 JSON') || '';
        closeSheet(true);
        applyBackup(tx, '从剪贴板恢复');
        break;
      }
      case 'bk-do-pick':
        if (BK_NATIVE) AndroidBackup.pick();
        break;
      case 'bk-restore': {
        var nm = t.dataset.name;
        var txt = bkRead(nm);
        closeSheet(true);
        applyBackup(txt, nm);
        break;
      }
      case 'bk-auto':
        S.set({ autoBackup: t.dataset.v === 'on' });
        paint();
        break;
      case 'ask-reset':
        confirmSheet('清空所有记录', '收藏、单词本、学习进度都会消失，词库不受影响。', '确认清空', function () {
          S.reset();
          study = { type: 'unit', gi: 0, ui: null, filter: 'all', page: 0, bookId: null };
          applyTheme();
          stack = [{ name: 'study' }];
          paint();
          toast('已恢复初始状态');
        });
        break;
      case 'clr-search': {
        var q = $('#sq');
        if (q) { q.value = ''; q.focus(); }
        renderSearchResults('');
        break;
      }
      case 'set-accent':
        S.set({ accent: t.dataset.v });
        paint();
        break;
      case 'set-perpage':
        S.set({ perPage: +t.dataset.v });
        study.page = 0;
        paint();
        break;
      case 'set-theme':
        S.set({ theme: t.dataset.v });
        applyTheme();
        paint();
        break;
      case 'set-scale':
        S.set({ scale: +t.dataset.v });
        applyTheme();
        paint();
        break;
    }
  });

  /* 搜索输入（不重渲染整页，避免丢焦点） */
  document.addEventListener('input', function (e) {
    if (e.target && e.target.id === 'sq') {
      var bar = document.getElementById('sbar');
      if (bar) bar.classList.toggle('has', !!e.target.value);
      renderSearchResults(e.target.value.trim());
    }
  });

  /* 回车提交搜索输入框 */
  document.addEventListener('keydown', function (e) {
    var v = top();
    if (v.name === 'study') {
      if (e.key === 'ArrowRight') { var n = document.querySelector('.pgbtn[data-dir="1"]'); if (n && !n.disabled) n.click(); }
      if (e.key === 'ArrowLeft') { var p = document.querySelector('.pgbtn[data-dir="-1"]'); if (p && !p.disabled) p.click(); }
    }
    if (e.key === 'Escape') closeSheet();
    if (e.key === 'Enter' && document.activeElement && document.activeElement.id === 'prompt-input') {
      var ok = document.querySelector('[data-act="prompt-ok"]');
      if (ok) ok.click();
    }
  });

  /* 左右滑动翻页 */
  var tx = 0, ty = 0, tt = 0;
  var lastDragAt = 0;
  viewEl.addEventListener('touchstart', function (e) {
    if (e.touches.length !== 1) return;
    tx = e.touches[0].clientX; ty = e.touches[0].clientY; tt = Date.now();
  }, { passive: true });
  viewEl.addEventListener('touchmove', function (e) {
    if (e.touches.length !== 1) return;
    if (Math.abs(e.touches[0].clientX - tx) > 12 || Math.abs(e.touches[0].clientY - ty) > 12) {
      lastDragAt = Date.now();
    }
  }, { passive: true });
  viewEl.addEventListener('touchend', function (e) {
    if (top().name !== 'study') return;
    var t0 = e.changedTouches[0];
    var dx = t0.clientX - tx, dy = t0.clientY - ty;
    if (Date.now() - tt > 700) return;
    if (Math.abs(dx) > 62 && Math.abs(dy) < 46) {
      var btn = document.querySelector('.pgbtn[data-dir="' + (dx < 0 ? 1 : -1) + '"]');
      if (btn && !btn.disabled) btn.click();
    }
  }, { passive: true });

  /* ===================== 启动 ===================== */
  applyTheme();
  paint();
  // 有数据时每天自动存一份到「下载/beidanci」，重装后可从这里恢复
  setTimeout(function () { try { autoBackup(); } catch (e) {} }, 1500);
  document.addEventListener('contextmenu', function (e) { e.preventDefault(); });

  /* 安卓返回键：先关弹层，再回上一层，最后交给系统退出 */
  window.onAndroidBack = function () {
    if (sheetRoot.firstElementChild) { closeSheet(); return true; }
    if (stack.length > 1) { back(); return true; }
    return false;
  };
})();
