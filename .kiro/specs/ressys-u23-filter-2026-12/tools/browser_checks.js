// ressys-u23-filter-2026-12: ブラウザ検査（T6 / T9 / T10）
// 使い方: 対象ページ（/point_series/374 など）を開き、この関数を評価する。
//   T9 は ressys_util.css を無効化した状態でも切替が効くかを見る（古い CSS のキャッシュを想定）。
async () => {
  const $ = (id) => document.getElementById(id);
  const rows = () => [...document.querySelectorAll('#jcx_ranking_table tbody.ranking_data tr')];
  const shown = () => rows().filter((r) => getComputedStyle(r).display !== 'none');
  const isStar = (r) => r.cells[1].textContent.trim().endsWith('*');
  const notice = () => document.querySelector('.u23_filter_notice');
  const state = () => ({
    btn: $('u23_filter_btn').textContent,
    pressed: $('u23_filter_btn').getAttribute('aria-pressed'),
    shown: shown().length,
    allStar: shown().every(isStar),
    notice: getComputedStyle(notice()).display,
  });
  const starCount = rows().filter(isStar).length;
  const total = rows().length;
  const ok = (s, on) => on
    ? s.btn === '全選手を表示' && s.pressed === 'true' && s.shown === starCount && s.allStar && s.notice !== 'none'
    : s.btn === 'U23選手のみ表示' && s.pressed === 'false' && s.shown === total && s.notice === 'none';
  const url0 = location.href;
  const result = {};

  // T10: 左寄せ・タブと表の間
  const btnRect = $('u23_filter_btn').getBoundingClientRect();
  const tblRect = $('jcx_ranking_table').getBoundingClientRect();
  const tabRect = $('cat_tab').getBoundingClientRect();
  result.T10 = {
    textAlign: getComputedStyle($('u23_filter_tool')).textAlign,
    btnLeft: Math.round(btnRect.left), tableLeft: Math.round(tblRect.left),
    order: tabRect.bottom <= btnRect.top && btnRect.bottom <= tblRect.top,
  };
  result.T10.pass = Math.abs(btnRect.left - tblRect.left) <= 2 && result.T10.order;

  // T6: CSS ありで切替
  const s0 = state(); $('u23_filter_btn').click(); const s1 = state(); $('u23_filter_btn').click(); const s2 = state();
  result.T6 = { s0, s1, s2, pass: ok(s0, false) && ok(s1, true) && ok(s2, false) && location.href === url0 };

  // T9: ressys_util.css を無効化して切替
  const util = [...document.styleSheets].filter((x) => (x.href || '').includes('ressys_util.css'));
  util.forEach((x) => { x.disabled = true; });
  const c0 = state(); $('u23_filter_btn').click(); const c1 = state(); $('u23_filter_btn').click(); const c2 = state();
  util.forEach((x) => { x.disabled = false; });
  result.T9 = { disabledSheets: util.length, c0, c1, c2, pass: util.length > 0 && ok(c0, false) && ok(c1, true) && ok(c2, false) };

  result.counts = { total, starCount };
  return result;
}
