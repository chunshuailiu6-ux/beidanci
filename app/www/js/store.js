/* 本地状态：单词本 / 收藏 / 复习进度 / 设置
   持久化：优先走原生桥 AndroidStore，浏览器回退 localStorage */
window.Store = (function () {
  'use strict';
  var KEY = 'beidanci.state.v1';
  var DAY = 864e5;
  var native = typeof window.AndroidStore === 'object' && window.AndroidStore;

  /* ---------- 读写 ---------- */
  function readRaw() {
    try {
      if (native) return native.load(KEY);
      return localStorage.getItem(KEY);
    } catch (e) { return null; }
  }
  function writeRaw(str) {
    try {
      if (native) native.save(KEY, str);
      else localStorage.setItem(KEY, str);
    } catch (e) { /* 存储不可用时静默降级 */ }
  }

  function fresh() {
    var t = Date.now();
    return {
      v: 1,
      model: 2,       // 2 = 「默认全部已学，rev 里存的是我标的生词」
      books: [
        { id: 'b1', name: '生词本', created: t },
        { id: 'b2', name: '难词', created: t }
      ],
      fav: {},        // idx -> [{ b: bookId, t: ts }]
      rev: {},        // idx -> { s, ease, ivl, reps, lapses, due, last }；存在即「生词」
      set: { accent: 'us', perPage: 20, theme: 'auto', scale: 1, autoBackup: true, lastAuto: 0 },
      nav: { group: 0, unit: null, page: 0, filter: 'all' }
    };
  }

  var state = (function () {
    var raw = readRaw();
    var base = fresh();
    if (!raw) return base;
    try {
      var st = JSON.parse(raw);
      if (!st || typeof st !== 'object') return base;
      // 兼容与补全
      st.books = Array.isArray(st.books) && st.books.length ? st.books : base.books;
      st.fav = st.fav && typeof st.fav === 'object' ? st.fav : {};
      st.rev = st.rev && typeof st.rev === 'object' ? st.rev : {};
      st.set = Object.assign({}, base.set, st.set || {});
      st.nav = Object.assign({}, base.nav, st.nav || {});
      st.v = 1;
      // 旧格式（字符串数组）升级
      Object.keys(st.fav).forEach(function (k) {
        var arr = st.fav[k];
        if (Array.isArray(arr)) {
          st.fav[k] = arr.map(function (x) {
            return typeof x === 'string' ? { b: x, t: 0 } : x;
          }).filter(function (x) { return x && x.b; });
        } else { delete st.fav[k]; }
      });
      // 模型升级：旧版的 rev 存的是「学会了的词」，新版默认人人已学，
      // 所以只把当时标成「不认识 / 模糊」的词留作生词，标过「认识」的直接算已学。
      if (st.model !== 2) {
        Object.keys(st.rev).forEach(function (k) {
          var r = st.rev[k];
          if (!r || typeof r !== 'object' || r.s === 2 || r.s === undefined) delete st.rev[k];
        });
        st.model = 2;
        writeRaw(JSON.stringify(st));
      }
      if (st.nav.filter === 'new') st.nav.filter = 'sp';
      return st;
    } catch (e) { return base; }
  })();

  var timer = null;
  function save() {
    if (timer) return;
    timer = setTimeout(function () {
      timer = null;
      writeRaw(JSON.stringify(state));
    }, 220);
  }
  function flush() {
    if (timer) { clearTimeout(timer); timer = null; }
    writeRaw(JSON.stringify(state));
  }
  window.addEventListener('pagehide', flush);
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') flush();
  });

  /* ---------- 单词本 ---------- */
  function newId() {
    return 'b' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5);
  }
  function books() { return state.books.slice(); }
  function book(id) {
    for (var i = 0; i < state.books.length; i++) if (state.books[i].id === id) return state.books[i];
    return null;
  }
  function createBook(name, atTop) {
    var nm = (name || '').trim().slice(0, 18) || '未命名单词本';
    var b = { id: newId(), name: nm, created: Date.now() };
    if (atTop) state.books.unshift(b); else state.books.push(b);
    save();
    return b;
  }
  function renameBook(id, name) {
    var b = book(id);
    if (b && (name || '').trim()) { b.name = name.trim().slice(0, 18); save(); return true; }
    return false;
  }
  function deleteBook(id) {
    state.books = state.books.filter(function (b) { return b.id !== id; });
    Object.keys(state.fav).forEach(function (k) {
      var left = state.fav[k].filter(function (x) { return x.b !== id; });
      if (left.length) state.fav[k] = left; else delete state.fav[k];
    });
    save();
  }

  /* 删本前留一份快照：只包含这个本的词条关系，复习进度本来就不动 */
  function snapshotBook(id) {
    var pos = -1, bk = null;
    for (var i = 0; i < state.books.length; i++) {
      if (state.books[i].id === id) { pos = i; bk = state.books[i]; break; }
    }
    if (!bk) return null;
    var entries = {};
    Object.keys(state.fav).forEach(function (k) {
      var hit = state.fav[k].filter(function (x) { return x && x.b === id; });
      if (hit.length) entries[k] = hit.map(function (x) { return { b: x.b, t: x.t || 0 }; });
    });
    return {
      pos: pos,
      book: { id: bk.id, name: bk.name, created: bk.created || 0 },
      entries: entries
    };
  }

  function restoreBook(snap) {
    if (!snap || !snap.book || !snap.book.id) return false;
    if (book(snap.book.id)) return false;
    var pos = Math.max(0, Math.min(snap.pos | 0, state.books.length));
    state.books.splice(pos, 0, snap.book);
    Object.keys(snap.entries || {}).forEach(function (k) {
      var cur = state.fav[k] || [];
      (snap.entries[k] || []).forEach(function (e) {
        if (!cur.some(function (x) { return x.b === e.b; })) cur.push(e);
      });
      if (cur.length) state.fav[k] = cur;
    });
    save();
    return true;
  }

  /* ---------- 收藏（一个词可进多个单词本） ---------- */
  function favArr(idx) { return state.fav[idx] || []; }
  function favCount(idx) { return favArr(idx).length; }
  function booksOf(idx) {
    return favArr(idx).map(function (x) { return x.b; });
  }
  function inBook(idx, bookId) {
    return favArr(idx).some(function (x) { return x.b === bookId; });
  }
  function addFav(idx, bookId) {
    if (!book(bookId) || inBook(idx, bookId)) return false;
    (state.fav[idx] = state.fav[idx] || []).push({ b: bookId, t: Date.now() });
    save();
    return true;
  }
  function removeFav(idx, bookId) {
    if (!state.fav[idx]) return false;
    var before = state.fav[idx].length;
    state.fav[idx] = state.fav[idx].filter(function (x) { return x.b !== bookId; });
    if (!state.fav[idx].length) delete state.fav[idx];
    save();
    return state.fav[idx] ? true : before > 0;
  }
  function toggleFav(idx, bookId) {
    if (inBook(idx, bookId)) { removeFav(idx, bookId); return false; }
    addFav(idx, bookId); return true;
  }
  function bookWords(bookId) {
    var out = [];
    Object.keys(state.fav).forEach(function (k) {
      var arr = state.fav[k];
      for (var i = 0; i < arr.length; i++) {
        if (arr[i].b === bookId) { out.push({ idx: +k, t: arr[i].t }); return; }
      }
    });
    out.sort(function (a, b) { return b.t - a.t; });
    return out.map(function (x) { return x.idx; });
  }
  function favTotal() {
    var n = 0;
    Object.keys(state.fav).forEach(function (k) { n += state.fav[k].length; });
    return n;
  }
  function allFavIdx() {
    return Object.keys(state.fav)
      .map(Number)
      .sort(function (a, b) {
        var ta = Math.max.apply(null, state.fav[a].map(function (x) { return x.t; }));
        var tb = Math.max.apply(null, state.fav[b].map(function (x) { return x.t; }));
        return tb - ta;
      });
  }

  /* ---------- 生词标记 / 记忆状态 ----------
     模型（v2，2026-02 起）：默认「所有词都已学」，进度 = 总数 − 生词数。
     state.rev[idx] 存在 = 我把它标成了生词（列表右边圆圈变实心）。
     s: 0 不认识 / 1 模糊；标成生词的同时排一次复习（ivl 0 / 1 天）。 */
  var STEPS = [1, 2, 4, 7, 15, 30, 60, 120];
  function revOf(idx) { return state.rev[idx] || null; }
  function isMarked(idx) { return !!state.rev[idx]; }
  /* 取消生词标记 → 回到「已学」 */
  function unmark(idx) {
    if (!state.rev[idx]) return false;
    delete state.rev[idx];
    save();
    return true;
  }
  /* 标为生词并排复习：grade 0 不认识 / 1 模糊 / 2 = 取消标记 */
  function review(idx, grade) {
    if (grade === 2) return unmark(idx);
    var r = state.rev[idx] || { s: 0, ease: 2.5, ivl: 0, reps: 0, lapses: 0, due: 0, last: 0 };
    var now = Date.now();
    r.reps += 1;
    if (grade === 1) {
      r.s = 1;
      r.ivl = 1;
      r.ease = Math.max(1.3, r.ease - 0.15);
    } else {
      r.s = 0;
      r.ivl = 0;
      r.lapses += 1;
      r.ease = Math.max(1.3, r.ease - 0.3);
      r.reps = 1;
    }
    r.last = now;
    r.due = r.ivl > 0 ? now + r.ivl * DAY : now;
    state.rev[idx] = r;
    save();
    return r;
  }
  /* 点一下整行：标 / 取消「生词」 */
  function mark(idx) { return !!review(idx, 0); }
  function dueNow(idx) {
    var r = state.rev[idx];
    return !!r && r.ivl > 0 && r.due <= Date.now();
  }

  function stats() {
    var keys = Object.keys(state.rev);
    var flagged = keys.length, fuzzy = 0, due = 0;
    keys.forEach(function (k) {
      var r = state.rev[k];
      if (r.s === 1) fuzzy++;
      if (r.ivl > 0 && r.due <= Date.now()) due++;
    });
    return {
      flagged: flagged, fuzzy: fuzzy, due: due,
      favs: favTotal(), books: state.books.length
    };
  }

  /* ---------- 备份：导出 / 导入 ---------- */
  function exportObj() {
    return JSON.parse(JSON.stringify(state));
  }

  function importObj(obj) {
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) throw new Error('不是备份文件');
    if (!obj.fav && !obj.rev && !obj.books) throw new Error('里面没有收藏或进度数据');
    var base = fresh();
    var next = {
      v: 1,
      books: (Array.isArray(obj.books) && obj.books.length) ? obj.books : base.books,
      fav: (obj.fav && typeof obj.fav === 'object' && !Array.isArray(obj.fav)) ? obj.fav : {},
      rev: (obj.rev && typeof obj.rev === 'object' && !Array.isArray(obj.rev)) ? obj.rev : {},
      set: Object.assign({}, base.set, obj.set || {}),
      nav: Object.assign({}, base.nav, obj.nav || {})
    };
    // 丢掉形状不对的条目，避免脏数据把界面搞崩
    Object.keys(next.fav).forEach(function (k) {
      if (!/^\d+$/.test(k) || !Array.isArray(next.fav[k])) { delete next.fav[k]; return; }
      next.fav[k] = next.fav[k].filter(function (x) {
        return x && typeof x === 'object' && typeof x.b === 'string';
      });
      if (!next.fav[k].length) delete next.fav[k];
    });
    Object.keys(next.rev).forEach(function (k) {
      if (!/^\d+$/.test(k) || !next.rev[k] || typeof next.rev[k] !== 'object') delete next.rev[k];
    });
    // 旧备份（model 1）里 rev 存的是「学会」，转成「生词」模型
    if (obj.model !== 2) {
      Object.keys(next.rev).forEach(function (k) {
        var r = next.rev[k];
        if (r.s === 2 || r.s === undefined) delete next.rev[k];
      });
    }
    next.model = 2;
    next.books = next.books.filter(function (b) { return b && typeof b.id === 'string'; });
    if (!next.books.length) next.books = base.books;

    state = next;
    save();
    flush();
    return {
      favWords: Object.keys(next.fav).length,
      favTimes: favTotal(),
      flagged: Object.keys(next.rev).length,
      books: next.books.length
    };
  }

  /* ---------- 设置 / 导航 ---------- */
  function set(patch) { Object.assign(state.set, patch); save(); }
  function nav(patch) { Object.assign(state.nav, patch); save(); }

  function reset() {
    var keepTheme = state.set.theme;
    state = fresh();
    state.set.theme = keepTheme;
    flush();
  }

  return {
    s: function () { return state; },
    save: save, flush: flush,
    books: books, book: book, createBook: createBook, renameBook: renameBook, deleteBook: deleteBook,
    snapshotBook: snapshotBook, restoreBook: restoreBook,
    favCount: favCount, booksOf: booksOf, inBook: inBook, addFav: addFav, removeFav: removeFav,
    toggleFav: toggleFav, bookWords: bookWords, favTotal: favTotal, allFavIdx: allFavIdx,
    revOf: revOf, isMarked: isMarked, review: review, mark: mark, unmark: unmark, dueNow: dueNow,
    stats: stats, exportObj: exportObj, importObj: importObj,
    set: set, nav: nav, reset: reset
  };
})();
