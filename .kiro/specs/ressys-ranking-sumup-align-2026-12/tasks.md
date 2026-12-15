# タスク: ressys ランキング表の集計列の揃え位置を正す

承認ゲート: タスク承認後に実装開始。コミットは自動で行わない（区切りで推奨提示）。
対象: サブモジュール `cyclox2res_sys`（ressys）。ブランチ名は `fix/ranking-sumup-align`（案）。

- [ ] 1. 準備
  - [ ] 1.1 ブランチ方針を決める（このworktreeのブランチは DB ダンプ用のため、`.kiro`/`outputs` は `docs/` 系の別ブランチに切り替えてコミットする。人間に確認）
  - [x] 1.2 サブモジュール `cyclox2res_sys` を worktree で初期化（メモリ記載の `--reference` 手順）し、ressys 側に `fix/ranking-sumup-align` を作成
  - [x] 1.3 使い捨てコンテナで、worktree の ressys を `:ro` マウントして起動できることを確認（常駐 8081 のコンテナは別物）
- [ ] 2. テスト先行（RED）— 要件1〜4 / T1〜T5
  - [x] 2.1 `tools/check_ranking_alignment.*` を作成: T1 集計列class数、T2 `td.race` 数、T4 class除去diff、T5 他画面diff
  - [x] 2.2 ブラウザ用 computed style 検査（T3）を作成: 全セルの `text-align` を、集計列/レース列/選手・チーム/順位ごとに判定
  - [x] 2.3 変更前の ressys で実行し、T1・T2・T3 が失敗（RED）することを `test-results.md` に記録。T4・T5 のベースライン HTML を保存
  - 対象ページ: series 504（集計列1）、集計列2の series、AJOCC（集計列4・3・2）、可能なら集計列0
- [ ] 3. 実装（GREEN）— 要件1〜5
  - [x] 3.1 `point_series/view.php`: 前の集計列 `sumup sumup_head`、レース列 `race`、後ろの集計列 `sumup sumup_tail`
  - [x] 3.2 `ajocc_ranking/view.php`: 同上（レース列は `align="center"` を残す）
  - [x] 3.3 `public/assets/css/ressys_util.css` に `#jcx_ranking_table td.sumup` / `td.race` の2規則を追記
  - [x] 3.4 `php -l` で構文確認。T1〜T5 がすべて GREEN になることを確認し `test-results.md` に記録
- [x] 4. 目視確認（人間）
  - [x] 4.1 `integration-test-checklist.md` を作成し、WM型（series 504）と AJOCC 型のスクリーンショットを前後で提示
  - [x] 4.2 前の集計列が右揃えになること、最後のレース列が中央になることを人間が確認
- [ ] 5. 検証・反映
  - [x] 5.1 Tier S 検証（tester による独立検証）を実施し、指摘があれば対応
  - [x] 5.2 ressys リポジトリで PR → マージ（人間）後、cyclox2_docker でサブモジュールポインタ同期 PR
  - [x] 5.3 `outputs/ressys-ranking-sumup-align-2026-12/` に tasks 二次成果物も反映（一方向再生成）

## 要件トレーサビリティ

| 要件 | タスク |
|---|---|
| 1 class付与 | 3.1, 3.2 / T1 |
| 2 集計列を右揃え | 3.3 / T3 |
| 3 レース列は常に中央 | 3.1〜3.3 / T2, T3 |
| 4 他列・thは不変 | T4, T5 |
| 5 外部CSS不変・ressys側で実現 | 3.3 |
