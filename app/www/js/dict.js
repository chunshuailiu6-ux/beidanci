/* 词库访问层：window.__DICT__ 由 data/words.js 注入
   字段索引：0 index 1 word 2 meaning 3 uk 4 us 5 groupIdx 6 unitIdx
            7 origin 8 note 9 syn 10 ex 11 exZh 12 tip 13 senses[] 14 pos[] */
window.Dict = (function () {
  'use strict';
  var D = window.__DICT__ || { g: [], u: [], w: [] };
  var G = D.g, U = D.u, W = D.w;

  var byIdx = Object.create(null);
  var byUnit = Object.create(null);
  var byGroup = Object.create(null);
  var low = new Array(W.length);

  for (var n = 0; n < W.length; n++) {
    var w = W[n];
    byIdx[w[0]] = w;
    (byUnit[w[6]] = byUnit[w[6]] || []).push(w);
    (byGroup[w[5]] = byGroup[w[5]] || []).push(w);
    low[n] = w[1].toLowerCase();
  }

  function unitNo(name) {
    var m = /(\d+)/.exec(name || '');
    return m ? +m[1] : 9999;
  }

  // 排序键：数字单元 → 字母单元(A..Z) → 补充词垫底
  function unitKey(name) {
    name = name || '';
    if (name === '补充词') return [2, 0];
    if (/^\d+/.test(name) || /(\d+)/.test(name)) return [0, unitNo(name)];
    if (/^[A-Z]$/.test(name)) return [1, name.charCodeAt(0)];
    return [3, 0];
  }

  var units = U.map(function (u, i) {
    return {
      ui: i,
      group: u[0],
      gi: G.indexOf(u[0]),
      name: u[1] || '未分单元',
      count: (byUnit[i] || []).length
    };
  });

  // 板块展示顺序：必考 → 基础 → 简单基础 → 超纲 → 未标注
  var ORDER = ['必考词', '基础词', '简单基础词', '超纲词', '未标注'];
  var groups = ORDER
    .filter(function (name) { return G.indexOf(name) >= 0; })
    .concat(G.filter(function (name) { return ORDER.indexOf(name) < 0; }))
    .map(function (name) {
      var gi = G.indexOf(name);
      return { gi: gi, name: name, count: (byGroup[gi] || []).length };
    });

  // gi 是「原始数组下标」，不是 groups 里的位置，两者顺序不同，必须靠表查
  var byGi = Object.create(null);
  groups.forEach(function (g) { byGi[g.gi] = g; });

  function groupByGi(gi) {
    return byGi[gi] || null;
  }

  function unitsOfGroup(gi) {
    return units
      .filter(function (u) { return u.gi === gi; })
      .sort(function (a, b) {
        var ka = unitKey(a.name), kb = unitKey(b.name);
        return (ka[0] - kb[0]) || (ka[1] - kb[1]) || (a.ui - b.ui);
      });
  }

  function search(q, limit) {
    q = (q || '').trim().toLowerCase();
    if (!q) return [];
    var hitWord = [], hitPrefix = [], hitMean = [];
    for (var i = 0; i < W.length; i++) {
      var lw = low[i];
      if (lw === q) hitWord.push(W[i]);
      else if (lw.indexOf(q) === 0) hitPrefix.push(W[i]);
      else if (W[i][2].toLowerCase().indexOf(q) >= 0) hitMean.push(W[i]);
    }
    return hitWord.concat(hitPrefix, hitMean).slice(0, limit || 60);
  }

  return {
    W: W,
    groups: groups,
    groupByGi: groupByGi,
    units: units,
    unitsOfGroup: unitsOfGroup,
    wordsInUnit: function (ui) { return byUnit[ui] || []; },
    wordsInGroup: function (gi) { return byGroup[gi] || []; },
    get: function (idx) { return byIdx[idx]; },
    search: search,
    size: W.length,
    word: function (w) { return w[1]; },
    meaning: function (w) { return w[2]; },
    uk: function (w) { return w[3]; },
    us: function (w) { return w[4]; },
    groupName: function (w) { return G[w[5]]; },
    unitName: function (w) { return (U[w[6]] || [])[1] || '未分单元'; },
    origin: function (w) { return w[7]; },
    note: function (w) { return w[8]; },
    syn: function (w) { return w[9]; },
    ex: function (w) { return w[10]; },
    exZh: function (w) { return w[11]; },
    tip: function (w) { return w[12]; },
    senses: function (w) { return w[13] || []; },
    pos: function (w) { return w[14] || []; }
  };
})();
