# テスト結果: ressys ランキング表の集計列の揃え位置

| 項目 | 内容 |
|---|---|
| タスクID | `ressys-ranking-sumup-align-2026-12` |
| 実施日 | 2026-12-15 |
| 環境 | 使い捨てコンテナ `ressys_verify`（8082、イメージ `kyamady/img_cyclox2ressys_svr`）。worktree の view 2本と `ressys_util.css` を `:ro` で重ねた。DB はローカル（2026-12-13 本番ダンプ反映済み） |
| スクリプト | `tools/check_ranking_alignment.py`（check / snapshot / diff） |
| 対象ブランチ | ressys 側 `fix/ranking-sumup-align`（基点 `71fb00e`） |

## テスト項目

| # | 項目 | 方法 |
|---|---|---|
| T1 | 集計列セルの class | 全ポイントシリーズ・AJOCC ランキングの HTML で `sumup_head`/`sumup_tail` 位置を検査（集計列数は `<th>` から独立推定） |
| T2 | レース列セルの class | `race` 位置を検査 |
| T3 | 見た目 | ブラウザで全セルの computed `text-align` を検査 |
| T4 | 出力内容の不変 | 変更前後の HTML から追加 class を除いて比較 |
| T5 | 他画面・th の不変 | `point_series/index` 等を含む全保存ファイルで比較 |

## RED（変更前）

- T1/T2: 460ページ全て FAIL（class が無い）。集計列数の内訳は 1列=199、2列=137、4列=124。3列・0列のページはローカルDBに無く、検査対象外。
- 変更前 HTML を 956 ファイル保存（T4/T5 のベースライン）。

## GREEN（変更後）

| # | 結果 |
|---|---|
| T1/T2 | pages=460 FAIL=0（1列=199, 2列=137, 4列=124） |
| T3 | `point_series/504`（1列）: 集計=right、WM35・WM50 を含むレース列=center、選手・チーム=left、順位=center。`point_series/90`（2列）、`ajocc_ranking/11/0/C1`（4列、241行）も同様。全行同一 |
| T4/T5 | 956ファイル、diff=0（class 除去後に変更前と完全一致） |
| 構文 | `php -l` 2ファイルとも OK |

## 未検証

- 集計列3・0の表は実データが無く未検証（コードは列数に依存しない）。
- tester による独立検証は未実施。

## tester による独立検証（2026-12-15）: APPROVED

- 差分は3ファイルのみ（15追加/7削除）。コンテナ内のマウントファイルとホストの md5 が一致。
- 独自パーサで `point_series/504`・`/90`・`ajocc_ranking/11/0/C1` を検査し、全行の構成が `無class×3 → sumup_head×k → race×m → sumup_tail×k` で一致。
- 8081（変更前）と 8082（変更後）の11ページ＋red_line 2ページを class 除去後に比較し、全て同一。
- ヘッドレス Chrome で computed `text-align` を実測。変更前は不具合（最後のレース列が右）を再現、変更後は集計=右・レース=中央・選手/チーム=左・順位=中央。合成の k=0 / k=3 でも期待どおり。
- 全ページスイープ（独自）で 460 ページ bad=0。付属スクリプトも FAIL=0。
- MINOR（対応不要）: スクリプトの k 推定はレース名が集計列名と一致する場合に過大推定しうる（誤FAIL側）。検査範囲に限界（行なしページ493件は対象外ほか）。
- INFO: 検証コンテナは PHP 7.3、本番は 7.1.12（変更は文字列リテラルのみで非互換なし）。tester の並行スイープ中に `/point_series/61` で1回だけ 500 が出たが再現せず（DBロック詰まりの時間帯と重なる可能性。直後は 200）。
