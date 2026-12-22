# テスト結果: JCFエリートランキングの「U23選手のみ表示」

| 項目 | 内容 |
|---|---|
| タスクID | `ressys-u23-filter-2026-12` |
| 実施日 | 2026-12-22 |
| 環境 | 使い捨てコンテナ2つ（イメージ `kyamady/img_cyclox2ressys_svr`、PHP 7.3）。変更前 `ressys_u23_filter_before`（8085、`2ba187e` を `git archive` した models / controllers / views/point_series / public/assets/css を `:ro`）、変更後 `ressys_u23_filter_trial`（8083、worktree の同じディレクトリを `:ro`）。DB はローカル `cyclox2_mysql` |
| ローカルDB設定 | `point_series` 374（JCF-ME）/ 377（JCF-WE）の hint を `''` → `u23_filter`（ローカルのみ） |
| スクリプト | `tools/test_has_hint_flag.php`（T1）、`tools/check_u23_filter.py`（T2〜T5）、ブラウザ検査は Playwright MCP の evaluate（T6/T7） |
| 対象ブランチ | ressys `feat/u23-filter`（基点 `2ba187e`） |

## テスト項目

| # | 項目 | 方法 | 要件 |
|---|---|---|---|
| T1 | `has_hint_flag` の判定表14件 | PHP CLI（CI_Model をスタブ） | 1.1, 1.2 |
| T2 | 有効シリーズの抽出ツール・`u23_racer`・注記人数 | HTML 検査（374 / 377） | 2.1, 4.2 |
| T3 | 無効シリーズの HTML が変更前と完全一致 | 公開ポイントシリーズ全346ページを前後比較（ポート番号・CSS の `?v=` のみ正規化） | 2.2 |
| T4 | 有効シリーズの HTML から抽出ツールと `class="u23_racer"` を除くと変更前と一致 | 同上 | 4.1 |
| T5 | 有効だが U23 が0人なら抽出ツールを出さない | 506（JCF-MM40）の hint に一時的に `u23_filter` を設定して検査し、元に戻した | 2.3 |
| T6 | ブラウザで切替（初期・ON・OFF） | 374 でボタンを2回押下し、表示行・文言・aria-pressed・注記・URL を確認 | 3.1〜3.5, 4.1, 4.3 |
| T7 | JavaScript 無効時はボタンが見えず全行表示 | スクリプトを許可しない iframe（`sandbox="allow-same-origin"`）に同じ HTML を表示 | 2.4 |
| T8 | cyclox2 の hint 解析が `u23_filter` を無視する | コード確認（`getSeriesHints` と利用3か所） | 1.4 |

## RED（変更前、8085）

- T1: `Call to undefined method Pointseries_model::has_hint_flag()` で致命エラー。
- T2: 374 / 377 とも FAIL（抽出ツール・hidden・ボタン・`u23_racer`・注記がいずれも無い）。
- T3/T4 のベースラインとして、全346ページの HTML を保存。

## GREEN（変更後、8083）

| # | 結果 |
|---|---|
| T1 | 14件すべて OK |
| T2 | 374: OK（164行、`*` 31行＝`u23_racer` 31行＝注記31名）／ 377: OK（39行、7行＝7行＝7名） |
| T3 | 無効シリーズ344件すべて変更前と完全一致 |
| T4 | 374 / 377 とも OK |
| T5 | 506: 抽出ツール・`u23_racer` なし、HTML も変更前と一致。hint は `''` に戻した |
| T6 | 初期: ボタン表示・164行すべて表示・注記なし・`aria-pressed=false`。ON: 31行のみ（全行が `*`）、順位は元のまま（2,10,16,19,…,162）、文言「全選手を表示」、`aria-pressed=true`、注記表示。OFF: 164行・文言・aria-pressed・注記が初期に戻る。URL は終始 `/point_series/374` のまま |
| T7 | `hidden` 属性が残り `display:none`、表は164行すべて表示 |
| T8 | 未知のフラグは数値キーの配列要素になり、`cat_limit` キーと `only_jcfer` 値の比較にしか使われない。JCX 系の集計も `race_count` 等のキー参照のみ。cyclox2 の集計結果に影響しない |
| 構文 | `php -l` 3ファイル OK |
| JS エラー | コンソールに出たのは外部リソースの読み込み拒否（Playwright の origin 制限）と、T7 で意図的に止めたスクリプトのみ |

## 未検証・制約

- ブラウザ検査では外部の www の CSS・JS が読み込まれない（Playwright の origin 制限）。本番と同じ見た目の確認は人間の目視（`integration-test-checklist.md`）で行う。
- 使い捨てコンテナのテンプレート（header.php 等）はイメージ内のもので、サブモジュールの最新とは異なる（CSS の `?v=` が付かない）。今回の変更はテンプレートに触れないので結果に影響しない。
- 本番 PHP は 7.1.12。使用構文（`static`、`substr`、`trim`）は 7.1 互換だが、7.1 での実行は未検証。

## tester による独立検証（2026-12-22）: APPROVED

T1〜T7 を再実行し、すべて Pass。追加で、hint の表記ゆれ、不正な ID、他ページの不変、キーボード操作、幅375px を確認した。指摘と対応は `ai-review.md` に記録。

## 人間の目視確認での不具合報告と原因（2026-12-22）

- **報告**: 8083 でボタンは表示されるが、押しても機能しない（人間のブラウザ）。
- **再現**: 外部の CSS・JS を読み込める組み込みブラウザで 8083 を開き、マウスで実際にクリックした。374 は31名、377 は7名に絞り込まれ、注記も出た。www 側の base.css・rankings_data.css・cmn2018.js・results.js にも、ボタン・`hidden`・行の表示を上書きする指定は無かった。
- **推定原因（確認環境の問題）**: 人間のブラウザが、古い `ressys_util.css` をキャッシュしていた可能性が高い。
  - 前日のお試し版も同じ 8083 で、同じ URL の CSS を配っていた。当時の CSS には今回の規則が無かった（スタイルはページ内に書いていた）。
  - 使い捨てコンテナのヘッダーはイメージ内の古いテンプレートで、CSS に `?v=更新時刻` が付かず、URL が変わらなかった。
  - 古い CSS が使われると、ボタンの文言は変わっても行の非表示規則が効かないため、動いていないように見える。
- **対処（確認環境のみ）**: worktree の `application/views/templates` もマウントして作り直した。CSS が `ressys_util.css?v=1797915983` で読み込まれるようになった（本番のテンプレートと同じ）。コードは変更していない。
- **関連する指摘**: 注記の表示と行の非表示が CSS だけに依存している（r-MINOR-2）。今回の現象はこの弱点が表に出たもの。対応するかは人間が判断する。
