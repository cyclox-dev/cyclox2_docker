# タスク: JCFエリートランキングの「U23選手のみ表示」

承認ゲート: 「ワンストップ」指示により承認済み（2026-12-22）。コミット・push・PR発行まで行う（マージは人間）。
対象: サブモジュール `cyclox2res_sys`（ressys）ブランチ `feat/u23-filter`。記録は cyclox2_docker のブランチ `claude/u23-athlete-filter-b6a733`。

- [x] 1. 準備
  - [x] 1.1 お試し版（未コミット、ブランチ `feat/u23-filter-trial`）を `feat/u23-filter` に改名し、設計どおりに整える前提で作業する
  - [x] 1.2 変更前（`2ba187e`）と変更後の使い捨てコンテナを用意する（変更前=8085、変更後=8083。8082・8084 は他の作業が使用中）
- [x] 2. テスト先行（RED）— T1〜T7
  - [x] 2.1 `tools/test_has_hint_flag.php`（T1）を作成し、変更前のモデルで失敗することを確認
  - [x] 2.2 `tools/check_u23_filter.py`（T2〜T5）を作成し、変更前コンテナに対して T2 が失敗することを確認。T3/T4 のベースライン HTML を保存
  - [x] 2.3 ブラウザ検査（T6/T7）の手順を `test-results.md` に先行記載
- [x] 3. 実装（GREEN）— 要件1〜4
  - [x] 3.1 `Pointseries_model::has_hint_flag` を静的メソッドにする
  - [x] 3.2 `Point_series::view()` で `u23_filter_enabled` を設定
  - [x] 3.3 `point_series/view.php`: 0人時非表示、`hidden` と JS での解除、`u23_racer` は表示時のみ、インラインの style を削除
  - [x] 3.4 `ressys_util.css` に抽出ツールの規則を追記
  - [x] 3.5 `php -l`、T1〜T7 を実行して GREEN を確認し `test-results.md` に記録
- [x] 4. 検証
  - [x] 4.1 tester による独立検証
  - [x] 4.2 reviewer（Opus、フレッシュ・反証的）による AI レビュー。結果を `ai-review.md` に記録
  - [x] 4.3 `integration-test-checklist.md` を作成（人間の目視確認用）
- [ ] 5. 反映
  - [x] 5.1 ressys: コミット → push → PR（cyclox-dev/cyclox2res-sys#31、コミット `dda04d7`）
  - [x] 5.2 cyclox2_docker: spec・二次成果物をコミット → push → PR
  - [ ] 5.3 ressys の PR がマージされた後、cyclox2_docker でサブモジュールのポインタを同期する（マージは人間）
- [ ] 6. 目視確認後の修正（2026-12-22 人間の指示）
  - [x] 6.1 要件2.5・5.1、設計、テスト（T2 追加条件、T9、T10）を更新
  - [x] 6.2 検査を追加し、変更前のコードで RED を確認
  - [x] 6.3 view.php の JS で行と注記を直接切り替え、CSS を左寄せにして表示規則を削除。T1〜T10 で GREEN を確認
  - [x] 6.4 tester による再検証（Tier 1。人間の選択による）
  - [x] 6.5 ressys・cyclox2_docker の PR に追加コミットして push（ressys `4ac82da`）

## 要件トレーサビリティ

| 要件 | タスク / テスト |
|---|---|
| 1.1, 1.2 スイッチ判定 | 3.1, 3.2 / T1 |
| 1.3, 1.4 cyclox2 不変 | — / T8 |
| 2.1 表示条件 | 3.3 / T2 |
| 2.2 無効時 HTML 不変 | 3.3 / T3 |
| 2.3 0人時非表示 | 3.3 / T5 |
| 2.4 JS 無効時 | 3.3, 3.4 / T7 |
| 3.1〜3.5 切替 | 3.3, 3.4 / T6 |
| 4.1 順位・値不変 | 3.3 / T4 |
| 4.2, 4.3 注記 | 3.3, 3.4 / T2, T6 |
| 2.5 ボタン左寄せ | 6.3 / T10 |
| 5.1 CSS 非依存 | 6.3 / T9 |
