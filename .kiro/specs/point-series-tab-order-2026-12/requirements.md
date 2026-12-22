# 要件: JCFランキングのカテゴリタブを決めた順に並べる

Tier: S ／ 対象: `cyclox2res_sys`（サブモジュール）

## 1. 背景
- `https://data.cyclocross.jp/point_series/374` のカテゴリタブが、シリーズを作成した順（ID順）に並んでいる。
- 原因: `Pointseries_model::get_series_grouped` に並び順の指定がない。`point_series` には並び順の列がない
  （`priority_value` はシリーズグループ用）。

## 2. 要件
1. JCFシリーズのタブは次の順に並べる。
   ME → WE → MU23 → MJ → WJ → MU17 → WU17 → MU15 → WU15 → MM35 → MM40 → MM45 → MM50 → MM55 → MM60 → MM65 → MM70 → MM75 → WM
2. そのシーズンに無いカテゴリは飛ばし、残りを上の順に並べる。
3. 短縮タイトル末尾の年度表記（例 `(23-24)`）と前後の空白は無視して判定する（過去シーズンにも適用する）。
4. 順番表に無いシリーズは、順番表にあるものの後ろに、ID順で並べる。
5. 順番表のシリーズを含まないグループ（JCFシリーズ以外）は、ID順のまま変えない。
6. ランキング一覧ページ（`/point_series`、`/point_series/index/before`）のグループ内の並びにも同じ順を適用する。

## 3. 対象外
- DBの列・データの変更、管理システム（`cyclox2_svr`）の変更。
- タブのURL・表示名・順位の集計内容の変更。
- `Pointseries_model::get_rankings`（呼び出し元が無い）。トップページはポイントシリーズの一覧を表示しない。
- 本番への配置（人間が実施）。
