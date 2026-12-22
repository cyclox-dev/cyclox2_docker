# 設計: JCFランキングのカテゴリタブの並び順

Tier: S ／ DB変更・マイグレーション: なし

## 1. 方針
公開サイト側に短縮タイトルの順番表を持ち、DBから取得した後に PHP で並べ替える。

## 2. 変更内容
| ファイル | 変更 |
|---|---|
| `application/etc/cyclox/Util/Point_series_tab_order.php`（新規） | 順番表と並べ替え。CodeIgniter・DBに依存しない |
| `application/models/Pointseries_model.php` `get_series_grouped` | `ps.id` 順で取得し、`ps_short_name`（`point_series.short_name` の別名）で並べ替える |
| 同 `get_ranking_list` | `ps_short_name` の別名と、並び順の末尾の `ps.id` を追加し、グループ内（`psg['list']`）を並べ替える |
| `tests/point_series_tab_order_test.php`（新規） | 単体テスト |

view と controller は変更しない。

### 判定
1. 短縮タイトルの前後の空白を除き、末尾の `(...)` を除き、再び空白を除く。
2. `JCF-` + カテゴリ名が順番表にあれば、その位置で並べる。
3. 無ければ順番表の後ろに置き、取得順（ID順）を保つ。

`seasons` にも `short_name` があるため、`select *` の結果の `short_name` はシーズン側の値になる。並べ替えには別名の `ps_short_name` を使う。

## 3. 影響
- タブ: JCFグループの全シーズン（本番の season_id 14〜17）の並びが変わる。
  - 16: `MJ … MM70, WM, MU23` → `MU23, MJ … MM70, WM`
  - 14・15: 現在の並びが順番表の順と同じため変わらない。17: 順番表の順になる。
- 一覧ページ: 現状はグループ内の順の指定が無い。`ps.id` の追加で、JCF以外のグループはID順に固定される。
  表示が現状と変わらないかを実装時にローカルで前後比較する。

## 4. 技術要件・制約チェック
- PHP: 本番 ressys は 7.1.12、ローカルは 7.3。7.1 で動く書き方にする。
- 依存の追加なし。公開インターフェース（URL・API）の変更なし。
- 同順位の並びを保つため、`array_multisort` で順番表の位置と取得順の2つを比較する（PHP 7 の並べ替えは安定ではない）。
- 未マージの PR cyclox-dev/cyclox2res-sys#31（U23抽出）も `Pointseries_model.php` を変更する。
  後からマージする側で競合を確認する。

## 5. テスト方針
- 単体: `php tests/point_series_tab_order_test.php`（TDD）。
- 結合: ローカルの使い捨てコンテナで画面を確認する（`integration-test-checklist.md`）。
- 検証区分: 利用者環境の Tier 1（`tester` に委譲）。

## 6. 運用上の注意
- カテゴリを追加する、または短縮タイトルの形を変えるときは、順番表の修正が必要。
  修正しない場合、そのタブは末尾に出る。
