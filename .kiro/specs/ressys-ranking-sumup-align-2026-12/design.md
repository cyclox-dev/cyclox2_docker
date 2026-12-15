# 設計: ressys ランキング表の集計列の揃え位置を正す

Tier: S ／ 対象: `cyclox2res_sys`（サブモジュール）／ DB変更・マイグレーション: なし

## 1. 方針

外部 CSS（`rankings_data.css`、www 管理）は変えず、
(a) `view.php` 2本で `<td>` に class を付け、(b) `ressys_util.css` に **ID セレクタ付きの上書き**を足す。

### 外部 CSS の現状（確認済み）

| セレクタ | 詳細度 | 効果 |
|---|---|---|
| `table tr td`（既定） | (0,0,3) | 中央 |
| `table tr td:nth-child(2), td:nth-child(3)` | (0,1,3) | 選手・チームは左 |
| `table tr td:nth-last-child(1), td:nth-last-child(2)` | (0,1,3) | **右端2セルを右（不具合の原因）** |

上書きは `#jcx_ranking_table td.xxx`（詳細度 (1,1,1)）にして、読み込み順（`ressys_util.css` が先）に関係なく勝たせる。
`jcx_ranking_table` は両 view の `<table>` に既にある ID。

## 2. 変更内容

### 2.1 `application/views/point_series/view.php`（78〜102行付近）

| ループ | 変更前 | 変更後 |
|---|---|---|
| 前の集計列（78行） | `echo '<td>';` | `echo '<td class="sumup sumup_head">';` |
| レース列（87行） | `echo '<td>';` | `echo '<td class="race">';` |
| 後ろの集計列（96行） | `echo '<td>';` | `echo '<td class="sumup sumup_tail">';` |

### 2.2 `application/views/ajocc_ranking/view.php`（115〜164行付近）

| ループ | 変更前 | 変更後 |
|---|---|---|
| 前の集計列（116行） | `<td>` | `<td class="sumup sumup_head">` |
| レース列（130行） | `<td align="center">` | `<td class="race" align="center">`（`align` は残す） |
| 後ろの集計列（152行） | `<td>` | `<td class="sumup sumup_tail">` |

出力内容（数値・書式）は一切変えない。`<tr class="red_line">` など行側の class も触らない。

### 2.3 `public/assets/css/ressys_util.css`（末尾に追記）

```css
/* ランキング表: 集計列は右、レース列は中央（外部 rankings_data.css の
   td:nth-last-child(1/2) 右揃えが列数により意図しない列に当たるのを防ぐ） */
#jcx_ranking_table td.sumup { text-align: right; }
#jcx_ranking_table td.race  { text-align: center; }
```

## 3. 設計判断

- **要件1との差分（要承認）**: 要件は集計列への class 付与のみを述べているが、
  「レース列は位置によらず常に中央」（要件3）を位置指定なしで満たすため、**レース列にも `race` class を付ける**。
  代替の `td:not(.sumup):not(:nth-child(2)):not(:nth-child(3))` は列構成への依存が残り、脆いので採らない。
- `sumup_head`/`sumup_tail` は現状 CSS では使わない（共通 `sumup` で右揃え）。将来の前後別指定のために残す。
- 順位・選手・チーム列は class を付けず外部 CSS のまま（要件4）。`<th>` は変更しない。
- `point_series/index`、`__view.php` は変更しない（範囲外）。

## 4. 技術要件・制約チェック

| 項目 | 内容 |
|---|---|
| 言語・FW | PHP 7.1.12（ressys本番）／ CodeIgniter 3。構文は PHP 5 互換の範囲（文字列連結のみ） |
| 外部依存 | `https://www.cyclocross.jp/css/rankings_data.css`（変更不可）。読み込み順: `ressys_util.css` → 外部CSS |
| DB変更 | なし。マイグレーション不要 |
| 変更波及 | 上記 view 2本と CSS 1本のみ。同CSSを使う画面は `point_series/view`・`ajocc_ranking/view` の2つで、両方を本変更で扱う |
| キャッシュ | ブラウザが `ressys_util.css` をキャッシュすると反映が遅れる可能性（強制リロードで確認）。クエリ文字列でのバージョン付与は現行 `header.php` に無く、今回は追加しない |
| 本番反映 | ressys のみ（サブモジュール `cyclox2res_sys` の PR → マージ後に cyclox2_docker でポインタ同期 PR）。cyclox2 管理側は無関係 |

## 5. テスト設計（TDD）

view/CSS は単体テスト基盤が無いため、ローカル ressys（localhost:8081、本変更を載せた使い捨てコンテナ）に対する**自動チェック**で RED→GREEN を取る。

| # | 項目 | 方法 | 期待（変更前=RED / 後=GREEN） |
|---|---|---|---|
| T1 | 集計列セルに class | `curl` で HTML を取得し `td.sumup_head`/`sumup_tail` を数える。対象: series 504（集計列1）、2集計列の series、AJOCC（集計列4・3・2） | 各行で head=tail=集計列数。変更前は 0 |
| T2 | レース列セルに class | 同上で `td.race` を数える | 各行でレース列数と一致 |
| T3 | 見た目（computed style） | ブラウザで `getComputedStyle(td).textAlign` を全セル検査 | 集計列=right、レース列=center（最後のレース列含む）、選手・チーム=left、順位=center |
| T4 | 出力内容の不変 | 変更前後の HTML から class 属性を除去して diff | 差分なし（値・書式・行構造は同一） |
| T5 | `<th>` 不変・他画面 | `point_series/index`、他ランキング画面の HTML を変更前後で diff | 差分なし |

チェック用スクリプトは `.kiro/specs/ressys-ranking-sumup-align-2026-12/tools/` に置き、結果は `test-results.md` に記録する。結合試験（目視）は `integration-test-checklist.md` に残す。

## 6. 実装手順（tasks で詳細化）

1. サブモジュールを初期化し、ressys 側に作業ブランチ（`fix/`）を作る。
2. T1〜T5 のチェックを先に書き、変更前の ressys で RED を確認。
3. view 2本と CSS を修正。T1〜T5 が GREEN になることを確認。
4. 目視確認（WM 型・AJOCC 型）→ ressys PR → マージ後に cyclox2_docker のポインタ同期 PR。

## 7. リスク

| リスク | 対応 |
|---|---|
| 前の集計列の見た目が中央→右に変わる（全ランキング） | 要件で承認済み。目視確認時にスクリーンショットで確認 |
| 外部 CSS が将来変わる | ID 付きの上書きなので外部側の nth-last-child 規則には影響されない |
| 集計列0の表 | `sumup` セルが無いだけで影響なし（T1で確認対象に含める） |
