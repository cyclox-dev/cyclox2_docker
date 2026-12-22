# 合意形成記録: JCFランキングで全判定項目が同一の選手を同順位にする

| 項目 | 内容 |
|---|---|
| タスクID | `jcf-ranking-tie-rank-2026-27` |
| 作成日 | 2026-12-15 |
| 関係者 | kyamady（依頼・承認）、Claude（調査・実装） |

## 発端
2026-27 JCFシクロクロスランキング 女子マスターズ（point_series.id=504）で、神田 たか子（TCX-267-0013, WM35）と
小林 可奈子（TCX-267-0014, WM50）が、集計点280・内訳（全日本亘理で280、3位）とも同一なのに5位・6位と別順位だった。

## 調査結果（原因）
- `cyclox2web` `app/Cyclox/Const/PointSeriesSumUpRule.php` の `__calcJCF234()` が `$rank += 1` の単純連番で、
  `__compareOfJCF234()` が 0（全項目同一）でも同順位にしなかった。JCX21-22 / KNS_156 には同順位実装があるが JCF_234 だけ未対応だった。
- `sum_up_rule=5`（JCF_234）は全66シリーズ（2026-27は21本）。他ルールは対象外。
- ressys への影響: シリーズ別ランキング表 `/point_series/{id}` と選手ページ `/racer/{code}`（保存済み rank を出力するだけでコード変更不要）。
  上位3位表示（`Pointseries_model::get_rankings()` の `rank<=3`）は未使用コードで影響なし。

## 決定事項（2026-12-15 人間が承認）
1. 同順位時の表示順位は 1,2,2,4 方式。
2. 同順位内の並びは選手コード昇順（PHP5.6 の usort が不安定ソートのため入力順に依存させない）。

## 未決・留意
- JCF-WM 集計ルールで「同点は同順位」と書かれた一次資料（規程原文/URL）は未提示。リポジトリ内にも原文は無い。
  現行の説明文（5判定項目）は2023-24の実装時のもの。同点時の扱いは本修正で説明文に追記した。
- 過去のJCF系公開ランキングに同一内訳の同点があったかは未調査（調査クエリが別セッションのDROP TABLEを塞いだため中断）。
- 既存データの再生成は不要。デプロイ後の次回ランキング生成（毎日0時バッチ／ResultShell手動）から同順位が反映される。過去世代は変更しない。
- 本番DBへの書き込みなし。スキーマ変更なし。公開インターフェース追加なし（`rank` の意味が「同順位あり」に変わる挙動変更）。

## レビュー結果と非ブロッキング推奨事項（2026-12-15・MODERATE-1/2は人間の指示で同日対応済み）
- MODERATE-1: ressys `Pointseries_model::get_ranking()`（ORDER BY rank のみ）と管理画面 `PointSeriesController`（order rank のみ）に第2ソートキー（id/racer_code昇順）が無く、同順位内のコード昇順表示がDB任せ。現状は保存順(id)がコード昇順のため通常は一致。
- MODERATE-2: `ApiController::sorted_by_series` の比較関数が最後に `return 0` で、JCFシリーズ指定時に全条件同一の選手の順序が不定になり得る。この APIをスタート順・コールアップ等に使う呼び出し元の有無を要確認。
- MINOR: 既存の `__comparePointDate`/`__compareRank` が空要素を先頭に並べる癖（現行の配点計算では発生しない）。

## 非ブロッキング推奨への対応（2026-12-15 人間指示「今回対応する」）
- MODERATE-1 対応: ressys `Pointseries_model::get_ranking()`（別submodule `cyclox2res_sys`、ブランチ `fix/jcf-ranking-tie-order-2026-27`）と
  cyclox2web `PointSeriesController::view_ranking` の並びに第2キー `racer_code ASC` を追加。
- MODERATE-2 対応: `ApiController::__compare_series_rankings` の末尾を `return 0` から `strcmp($a['code'], $b['code'])` に変更。
  全ての条件が同一の選手の並びは選手コード昇順に固定。なお JCF 以外で全条件が同じ選手の並びも同様にコード昇順になる（従来は usort 依存）。
  呼び出し元（スタート順等）の有無は未確認のまま。
- 検証: 新規テスト `ApiCompareSeriesRankingsTest`（4件、赤→緑を確認）と既存の JCF234 テストが緑。ressys は php -l のみ（テスト基盤なし）。
  この追加対応には tester/reviewer を回していない（軽量Tierの自己検証のみ）。

## PR（2026-12-15/16）
- cyclox2web: https://github.com/cyclox-dev/cyclox2web/pull/33 （`fix/jcf-ranking-tie-rank-2026-27`）
- cyclox2res-sys: https://github.com/cyclox-dev/cyclox2res-sys/pull/28 （`fix/jcf-ranking-tie-order-2026-27`）
- 親リポジトリのsubmoduleポインタ更新は、両PRのマージ後に別コミットで行う（本PRには含めない）。

## マージ・ポインタ同期（2026-12-16）
- cyclox2res-sys #28 → main `2ba187e`、cyclox2web #33 → main `93c50e2`、親 #102（記録）マージ済み。
- 親リポジトリの submodule ポインタを cyclox2web `93c50e2` / cyclox2res-sys `2ba187e`（#29 の css キャッシュ回避も含む）へ同期。
- 本番反映はデプロイ後の次回ランキング生成から。実DBでの再生成・ressys画面確認は未実施（integration-test-checklist.md 参照）。

## API の並び固定（2026-12-16）
- Opus レビュー MODERATE 指摘（`sorted_by_series` の同順位・同点が選手コード昇順に固定され、呼び出し側の送信順を無視する）に対し、
  人間が A 案（最後の判定をリクエスト中の位置にする）を指示。cyclox2web #34 → main `5157293`。
- 親リポジトリの cyclox2web ポインタを `93c50e2` → `5157293` へ同期（ressys は `2ba187e` のまま）。
- 詳細は ai-review.md を参照。

## cyclox2web 本番反映（2026-12-16）
- 人間が手順を承認のうえ、本番（cyclox2-prod `/var/www/html`）へ反映。手順は本番の読み取り調査にもとづく。
  - 反映前: HEAD `cbbb507`、本番のみの未コミット変更は `app/Config/bootstrap.php`・`app/Config/core.php`・`app/Controller/AppController.php` の3件。
  - 反映範囲の確認: `HEAD..origin/main` が `5157293`・`37814ea`・`93c50e2`・`79ca239` の4件のみ。
  - 反映: 人間が `sudo git merge --ff-only origin/main`（fast-forward のみ）を実行 → HEAD `5157293`。未コミット変更は3件のまま不変。
  - 反映後: 変更3ファイルの `php -l` はエラーなし。`error.log` に反映後の新規エラーなし（00:30 の既存エラー「ポイントシリーズの指定が不正です」は本件と無関係）。
- ランキングの再生成は未実施。公開中の世代（504 は世代 87）は反映前のコードで生成されたまま。同順位は次回の自動生成から反映される。
  `ResultShell updateRanking` の手動実行は本番DBへの書き込みのため、人間の指示と実行直前の再確認が必要。
- ressys のデプロイは別セッションで実施中のため、本記録の対象外。
- 未実施: 反映後の公開ページ確認（ポイントシリーズ504で神田・小林が5位同士か）、管理画面 `view_ranking` と `sorted_by_series` の実運用確認。

## 残確認の結果（2026-12-16・読み取り調査のみ。コード変更・本番DB書き込みなし）
前提: API の並びは A 案（リクエスト中の位置を最後の判定にする）で決定済み。cyclox2web #34（5157293）と ressys は本番反映済み。

### 1. `sorted_by_series` の呼び出し元
- **検索範囲**: cyclox2web（origin/main 5157293）・cyclox2res-sys（2ba187e / origin/main / origin/dev）・親リポジトリ（`.claude` 配下を除く）を `sorted_by_series` で検索。
  - cyclox2web: 定義（`ApiController.php:1557`）と自身のエラーメッセージのみ。サーバー内からの呼び出しなし。
  - cyclox2res-sys・親リポジトリ: 呼び出し元なし（親は `.kiro/specs` の記録のみ）。
  - **呼び出し元は別リポジトリのデスクトップアプリ `cyclox2app`（Java）**。ローカルの HEAD は `f53a310`。
    - `ApiManager.getSortedWithPointSeries()`（`ApiManager.java:3538`）が `api/sorted_by_series` に POST。
    - 呼び出し箇所は2つ。`EntryRacerPanel.java:1796`（出走選手の並び替え）と `EntryGroupPanel.java:1228`（出走グループ分割時の並び替え）。どちらも「ポイントシリーズで並び替え」を選んだときのみ。
    - 送信内容: 選択したシリーズ（`series`）と、画面上の現在の選手コード順（`racer`）。応答の `sorted` の並びをそのまま新しい順序として使う。
    - → 同順位・同点の選手は、A 案により画面上の現在の並びを保つ。
- **本番アクセスログ**: 取得不可。`/var/log/httpd` は root 専用（権限 700）で、yamada_cxdev では読めない。sudo は使っていない。送信元（IP）は未確認。
  - 代替として、CakePHP の `app/tmp/logs/debug.log*`（全リクエストの URL とログインユーザーの有無を記録。IP は無し）を読み取りで確認した。
  - 対象期間は 2026-12-03 21:07 〜 2026-12-16 09:06（サーバー時刻）。`sorted_by_series` は **4件**、すべて 2026-12-14 23:32〜23:36 に認証済みユーザーから（個人の特定はしない）。
    - 各リクエストの約20秒前に `/point_series/series_json.json`（シリーズ選択ダイアログの取得）があり、`cyclox2app` の操作の流れと一致する。
    - これは今回の本番反映（2026-12-16）より前のため、旧コードでの応答。その後（12-15 13:19 〜 12-16 09:06）の呼び出しは 0 件。
    - 12-03〜12-14 05:28 の10世代のログでも 0 件。最近のリクエストは極めて少なく、実際の運用は出走準備の時期に限られるとみられる。
    - 4件がシリーズ504を指定したか、どの選手を送ったかは、ログから分からない。
- **ローカル検証（逆順送信）**: origin/main 5157293 のコードを一時ディレクトリに展開し、ローカル DB（2026-12-15 22:44 の本番ダンプ反映済み）に対して `ApiController::sorted_by_series()` を直接呼んだ。認証は経由していない。
  - シリーズ504に、全判定項目が同一の 神田 たか子（TCX-267-0013）と 小林 可奈子（TCX-267-0014）を送信。
    - 逆順 [0014, 0013] を送ると、応答も [0014, 0013]。どちらも rank=5・280pt。
    - 正順 [0013, 0014] を送ると、応答も [0013, 0014]。
  - → 応答は送った順のまま。A 案の設計どおり。
  - ローカルの稼働中コンテナは旧コード（cbbb507）のままのため、別コンテナ（`docker run --rm`）で実行し、終了後に削除した。ローカル DB は読み取りのみ。

### 2. 管理画面 `view_ranking`
- **画面確認は未実施。人間の判断（2026-12-21）で確認完了扱いとした。**
  - 実施した範囲: 最新コード（cyclox2web 5157293）を載せた検証用コンテナ（`localhost:8094`、別ポート）で、ローカルのシリーズ504を `ResultShell updateRanking 504` で再生成。DB 上で 4位 松井 紀子、5位 神田 たか子（TCX-267-0013）、5位 小林 可奈子（TCX-267-0014）、7位 小幡 智恵子。同順位内の保存順（id）は選手コード昇順。
  - 未確認: 管理画面 `view_ranking` の表示（第2ソートキー `racer_code ASC` の効き）。ログインが必要で、ヘッドレスの Playwright では人間が入力できなかった。
  - 後始末: 検証用コンテナは削除済み。再生成した世代（当時の世代85、13行）は、その後ローカル DB が再同期され、残っていないことを確認した（同じ id 範囲には別のデータが入っているため、削除操作はしていない）。
  - 本番への書き込みはなし。コード変更なし。
