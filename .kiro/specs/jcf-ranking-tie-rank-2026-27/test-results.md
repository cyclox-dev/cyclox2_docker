# テスト結果: jcf-ranking-tie-rank-2026-27

## 単体テスト（2026-12-15）
- 対象: `app/Test/Case/Cyclox/Const/PointSeriesSumUpRuleJcf234Test.php`（cyclox2web 新規, DB非依存）
- 実行: 使い捨てコンテナ（kyamady/img_cyclox2_svr, PHP 7.3.20, PHPUnit 3.7.38）に worktree の submodule をマウントして
  `Console/cake.php test app Cyclox/Const/PointSeriesSumUpRuleJcf234`
- 実装前（TDD赤）: 6テスト中4件失敗（同順位・1,2,2,4・コード昇順に関する4件。KNS_156不変と判定項目別の別順位は成功）
- 実装後: OK (6 tests, 23 assertions)
- ケース: (1)全項目同一→同順位 (2)5判定項目を1つずつ変えると別順位 (3)3名同順位の次が4位 (4)中位同順位で 1,2,2,4 (5)同順位内が入力順に依らずコード昇順 (6)KNS_156不変
- 未実施: 既存の全スイート、実DBでのランキング生成による結合確認（結合試験項目は integration-test-checklist.md）

## 検証（Tier 2: tester → reviewer）
- 追加修正: tester指摘（rankが文字列とintで混在すると偽の同点）を受け、maxPt/maxRank の等値判定を `!==` → `!=` に変更しテスト(7)を追加。再実行 OK (7 tests, 25 assertions)。
- tester: PASS。ミューテーション6種を全て検出、適応的ケース（空・単独・bonus・null順位・30名シャッフル60回・比較関数ファジング）問題なし。PHP5.6実機は未検証。
- reviewer: APPROVED（ブロッキングなし）。ランダム3000組でプロパティ検証（反対称・全順序・1,2,2,4・コード昇順）違反0。

## 追加対応のテスト（2026-12-15）
- `app/Test/Case/Controller/ApiCompareSeriesRankingsTest.php`（新規・DB非依存）: 実装前 4件中2件失敗 → 実装後 OK (4 tests, 6 assertions)。
- 既存 `PointSeriesSumUpRuleJcf234Test` は引き続き OK (7 tests, 25 assertions)。
- ressys `Pointseries_model.php`: `php -l` 構文OK。ORDER BY の追加のみで単体テスト基盤は無く、画面確認は未実施。
