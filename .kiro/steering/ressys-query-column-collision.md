# ressys: `select *` の結合では同名の列が上書きされる

- `Pointseries_model` などは `select('*, ...')` で複数テーブルを結合している。同名の列は後ろのテーブルの値で上書きされる。
  例: `short_name` は `point_series` と `seasons` の両方にあり、`$row['short_name']` はシーズン名になることがある。
- 結合結果の列は `ps.short_name as ps_short_name` のように別名で取り出して使う。
- 模擬データの単体テストでは検出できない。DB の取得結果を使う変更は、ローカル画面の変更前後を比べて確認する。
- 並び順が必要な一覧には `order_by` を必ず指定する（指定が無いと作成順のように見える並びになり、保証もされない）。

由来: `.kiro/specs/point-series-tab-order-2026-12/`（2026-12-23）
