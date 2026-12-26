# 設計: JCFエリートランキングの「U23選手のみ表示」

Tier: 2 ／ 対象: `cyclox2res_sys`（サブモジュール）／ DB定義変更・マイグレーション: なし（データとして hint に `u23_filter` を書く）

## 1. 方針

- U23 の判定は **名前末尾の `*`** で行う。cyclox2 が付けた `*` と画面の表示が必ず一致し、ressys 側に年齢判定を二重に持たない。
- スイッチは `point_series.hint` のフラグ `u23_filter`。ressys は `get_ranking()` で `ps.*` を既に取得しているので、SQL の変更は不要。
- 切替は **画面内の JavaScript のみ**（URL を変えない、要件3.4）。外部 jQuery に依存せず素の JavaScript で書く。
- スタイルは既存の `public/assets/css/ressys_util.css`（更新時刻クエリでキャッシュ回避済み）に追記する。

## 2. 変更内容

### 2.1 `application/models/Pointseries_model.php`

静的メソッドを追加する（インスタンス不要にして単体で検査できるようにする）。

```php
public static function has_hint_flag($series, $flag)
```

- `$series['hint']` を `,` で分割し、各要素を `trim()` して `$flag` と `===` で比較。1つでも一致すれば TRUE。
- `$series['hint']` が空・未設定、`$flag` が空なら FALSE。
- `key:value` 形式の要素は、要素全体が `$flag` と一致しない限り一致しない（`u23_filter:1` は FALSE）。

### 2.2 `application/controllers/Point_series.php`（`view()`）

```php
$data['u23_filter_enabled'] = !empty($ranking['series'])
        && Pointseries_model::has_hint_flag($ranking['series'], 'u23_filter');
```

### 2.3 `application/views/point_series/view.php`

- `$u23_filter_enabled` が真のとき、`$ranking` の各行で `substr($r['name'], -1) === '*'` を数える（`$u23_count`）。
- `$u23_filter_enabled && $u23_count > 0` のときだけ（`$shows_u23_tool`）、`#cat_tab` の直後・`<table>` の直前に次を出す。
  - `<div class="u23_filter_tool" id="u23_filter_tool" hidden>`: ボタン `#u23_filter_btn`（`aria-pressed="false"`、`aria-controls="jcx_ranking_table"`）と注記 `<p class="u23_filter_notice">`（該当人数を含む）。
  - 直後の `<script>`: `hidden` を外し（JS 無効時は出ない、要件2.4）、ボタンのクリックで `aria-pressed`・文言・`#u23_filter_tool.u23_filter_on`・`#jcx_ranking_table.u23_only` を切り替える。
  - 行と注記の表示は JS が直接切り替える（要件5.1、2026-12-22 変更）。
    - 行: `tbody.ranking_data` の各 `<tr>` について、抽出ON かつ `u23_racer` でない行は `style.display = 'none'`、それ以外は `''` に戻す。
    - 注記: `<p class="u23_filter_notice" hidden>` とし、JS で `hidden` を付け外しする。
    - CSS はボタン・注記の見た目だけを受け持ち、表示・非表示の規則は持たない。
- `$shows_u23_tool` のとき、U23選手行の `<tr>` に `class="u23_racer"` を付ける。それ以外の行・`$shows_u23_tool` が偽のときは `<tr>` のまま（要件2.2: 無効シリーズの HTML は不変）。

注記の文言:

> このランキングから U23 以下の選手（* 印）だけを抜き出して表示しています（N名）。
> 順位・ポイントはこのランキングのものをそのまま表示しており、U23 の独自ランキングではありません。

### 2.4 `public/assets/css/ressys_util.css`（末尾に追記）

```css
/* ポイントシリーズ: U23選手のみ表示（抽出ツール） */
.u23_filter_tool { margin: 12px 0 8px; text-align: left; }
.u23_filter_tool[hidden] { display: none; }
#u23_filter_btn { cursor: pointer; padding: 6px 14px; border: 1px solid #888; border-radius: 4px; background: #fff; color: #333; font-size: 13px; }
#u23_filter_btn[aria-pressed="true"] { background: #555; border-color: #555; color: #fff; }
.u23_filter_notice { margin: 8px 0 0; padding: 8px 12px; border-left: 4px solid #e0a000; background: #fff8e1; font-size: 13px; line-height: 1.6; text-align: left; }
.u23_filter_notice[hidden] { display: none; }
```

## 3. 設計判断

- **名前末尾 `*` で判定**: 生年月日から再判定すると cyclox2 の判定（シーズン終了日時点の UCI 年齢）と食い違う恐れがある。`*` は同じ表に見えている印そのものなので、利用者の認識とも一致する。名前自体が `*` で終わる選手はいない前提（現データで該当なし）。
- **hint のフラグ形式**: 既存の `only_jcfer` と同じ「`:` の無い要素」の形にした。cyclox2 の解析はこの形の未知要素を無視する（要件1.4）。
- **静的メソッド**: CodeIgniter のモデルは生成時に DB 接続するため、単体検査用に静的にした。
- **0人のとき非表示**: 押しても空の表になるだけのボタンは出さない（要件2.3）。
- **表示切替を JS で直接行う**（2026-12-22 変更）: 当初は CSS のクラスで行と注記を隠していた。目視確認で、古い `ressys_util.css` がキャッシュされたブラウザでは押しても行が隠れず、動いていないように見えた（r-MINOR-2 の弱点が実際に出た）。CSS に頼らないよう JS で直接切り替える。`u23_only`・`u23_filter_on` のクラスは、見た目を調整するための目印として残す。
- **ボタンは左寄せ**（2026-12-22 人間の指示）: 位置はタブと表の間のまま。
- **URL 非変更**: クエリパラメータ方式にすると抽出結果のリンクが独立ランキングとして出回りうるため採らない（要件1の趣旨）。

## 4. 技術要件・制約チェック

| 観点 | 内容 |
|---|---|
| 言語・FW | PHP（本番 ressys は 7.1.12、ローカルは 7.3）/ CodeIgniter 3。`static` メソッド・`substr` のみで 7.1 互換 |
| JS | 素の JavaScript（`classList.toggle(name, force)`、`addEventListener`）。IE は対象外 |
| 既存結合 | `get_ranking()` が `ps.*` を返すので `hint` は取得済み。SQL 変更なし |
| DB | 定義変更なし。設定は hint へのデータ書き込みのみ（本番反映時は人間の明示指示が必要） |
| テスト | ressys に単体テストの仕組みが無いため、spec 配下 `tools/` の検査スクリプトで行う（前例: `ressys-ranking-sumup-align-2026-12`）。has_hint_flag は PHP CLI の検査スクリプト、画面は HTML 比較とブラウザ（Playwright）で検査 |
| 検証環境 | 使い捨てコンテナ（イメージ `kyamady/img_cyclox2ressys_svr`）に worktree の変更をディレクトリ単位で `:ro` マウント。変更前用と変更後用の2つ |

## 5. テスト方針

| # | 検査 | 要件 |
|---|---|---|
| T1 | `has_hint_flag` の判定表（空、NULL、`u23_filter`、前後空白、他キーとの併記、`u23_filter:1`、`xu23_filter`、`U23_FILTER`） | 1.1, 1.2 |
| T2 | 有効シリーズ（374/377）の HTML: 抽出ツールが1つ、`hidden` 付き、注記も `hidden` 付き、`u23_racer` の行数＝名前が `*` で終わる行数＝注記の人数、`u23_racer` が `*` 行にだけ付く | 2.1, 4.2 |
| T3 | 無効シリーズ（ローカルの全公開ポイントシリーズ）の HTML が変更前と完全一致 | 2.2 |
| T4 | 有効シリーズの HTML から抽出ツールと `class="u23_racer"` を除くと変更前と完全一致（順位・値が不変） | 4.1 |
| T5 | 有効だが U23 が0人のシリーズ（一時的に hint を設定）で抽出ツールが出ない | 2.3 |
| T6 | ブラウザで切替: 初期は全行表示・注記なし、押下で U23 行のみ・文言・aria-pressed・注記表示、再押下で元に戻る、URL 不変 | 3.1〜3.5, 4.3 |
| T7 | JS 無効のブラウザでボタンが見えず、全行表示 | 2.4 |
| T9 | `ressys_util.css` を外した状態（スタイルシートを無効化）でも、切替で行と注記が正しく出し入れされる | 5.1 |
| T10 | ボタンが左寄せで、タブと表の間にある（ボタンの左端が表の左端とそろう） | 2.5 |
| T8 | cyclox2 の hint 解析が `u23_filter` を無視する（コード確認と、cyclox2 の既存テストがあれば実行） | 1.4 |
