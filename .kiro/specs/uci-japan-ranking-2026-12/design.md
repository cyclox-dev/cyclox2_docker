# Design Document

## Overview

**Purpose**: UCI シクロクロス個人ランキングの日本人選手を、AJOCC サイト（ressys）で常に表示できるようにする。取得は管理システム（cyclox2web）の定期実行が担い、公開サイトは保存済みのデータだけを表示する。

**Users**: サイト閲覧者はランキングを見て選手ページへ移る。運用者はログで取得の成否を確認し、必要なら手動で取得する。

**Impact**: 管理システムに取得バッチと表を1つ追加する。表は既存の複製で公開サイトのDBにも届く。公開サイトにはページとメニュー項目を追加する。既存の表とページは変更しない（共通ヘッダーのメニューを除く）。

### Goals

- UCI の公表から6時間以内に、人手なしでページへ反映する
- UCI が止まっても、最後に取れたランキングを時点つきで表示し続ける
- お試し版で決めた表示仕様を保つ

### Non-Goals

- 履歴の保存と表示、メール通知、管理画面、得点の内訳
- 本番の選手データの是正
- 複製の仕組み自体の監視や変更

## Boundary Commitments

### This Spec Owns

- `uci_rankings` 表の定義と、その中身（書き込むのは `UciRankingShell` だけ）
- UCI DataRide への問い合わせ、応答の検証、失敗時に前回分を残す判断
- 公開サイトの `/uci_ranking` ページと、RANKINGS メニューの「UCI」項目
- UCI の選手と AJOCC 選手の引き当ての規則（表示時に行う）

### Out of Boundary

- `racers` を含む既存の表の内容（読み取りのみ）
- 既存の集計バッチと、その定期実行の設定
- UCI 側のデータの正しさと、API の継続
- DB の複製の設定

### Allowed Dependencies

- cyclox2web: CakePHP の Shell / Model / CakeLog、PHP の curl、MySQL の `GET_LOCK`
- ressys: `XSYS_Controller`、`racers` の読み取り、`uci_rankings` の読み取り
- ressys は UCI へ通信しない。cyclox2web は ressys の画面仕様（順位の付け方、「-」表記、U23 の抽出）を知らない
- 新しいライブラリは追加しない

### Revalidation Triggers

- `uci_rankings` の列、または `riders_json` の項目の変更（両リポジトリの確認が必要）
- UCI の API の項目名・区分ID・応答形式の変更
- `racers` の UCI ID 関連の列、`united_to`、`deleted` の意味の変更
- 複製の対象や向きの変更

## Architecture

### Existing Architecture Analysis

- 管理システムのDBが正本で、`cyclox2` データベースが公開サイトのDBへ複製されている（公開サイト側の設定は `replicate-do-db=cyclox2`、形式は ROW）。
- 管理システムには CakePHP のシェルを定期実行する前例と、機能別ログの前例がある。
- 公開サイトは CodeIgniter 3。自動テストの基盤は無い。
- お試し版（PR 30）は画面・ルーティング・メニューを再利用し、UCI への通信と一時保存の部分は捨てる。

### Architecture Pattern & Boundary Map

```mermaid
graph LR
    Cron[cron] --> Shell[UciRankingShell]
    Operator[Operator] --> Shell
    Shell --> Client[UciDatarideClient]
    Client --> Uci[UCI DataRide]
    Shell --> Model[UciRanking model]
    Model --> MainDb[Main DB]
    MainDb --> PublicDb[Public DB by replication]
    PublicDb --> PageModel[Uciranking_model]
    PageModel --> Builder[Uci_ranking_builder]
    PageModel --> Page[Uci_ranking page]
    Visitor[Visitor] --> Page
```

- **方式**: 取得と表示を表1つで切り離す。書き手は1つ、読み手は1つ。
- **依存の向き**: `UciDatarideClient` ← `UciRankingShell` → `UciRanking`。公開サイトは `Uci_ranking_builder` ← `Uciranking_model` ← `Uci_ranking`（コントローラー）← view。逆向きの参照はしない。
- **不採用の案**:
  - 公開サイトのDBに直接保存: 複製先への書き込みで両DBがずれる。
  - 公開サイトのファイルに保存: 表の追加は不要だが、公開サイトに定期実行・ログ・テストの前例が無く、デプロイやサーバー入れ替えで消えうる。

### Technology Stack

| Layer | Choice / Version | Role in Feature | Notes |
|---|---|---|---|
| 取得バッチ | PHP 5.6.40、CakePHP 2.x | 取得・検証・保存 | PHP 7 以降の構文は使わない |
| 公開ページ | PHP 7.1.12、CodeIgniter 3.1 | 表示 | 本番は 7.1、ローカルは 7.3 |
| データ | MySQL 5.7（InnoDB、utf8） | `uci_rankings` を追加 | 既存の複製で公開サイトへ届く |
| 定期実行 | cron（管理システム側） | 3時間ごと | 登録は人間が行う |
| 新しい依存 | なし | | |

## File Structure Plan

### cyclox2web（管理システム、サブモジュール `cyclox2_svr/cyclox2`）

```
app/
├── Cyclox/Util/UciDatarideClient.php                  # UCI への通信、応答の検証と正規化
├── Model/UciRanking.php                               # uci_rankings の読み書き
├── Console/Command/UciRankingShell.php                # 4区分の取得と保存の進行、0名の判定、排他、ログ、終了コード
├── Config/bootstrap.php                               # （変更）ログ設定 uci_ranking を追加
└── Test/
    ├── Fixture/UciRankingFixture.php
    └── Case/
        ├── Cyclox/Util/UciDatarideClientTest.php
        ├── Model/UciRankingTest.php
        └── Console/Command/UciRankingShellTest.php
doc/dev_data/20261222_create_uci_rankings.sql          # 表の作成SQL
```

### ressys（公開サイト、サブモジュール `cyclox2ressys_svr/cyclox2res_sys`）

```
application/
├── controllers/Uci_ranking.php            # 区分の判定と404、描画（お試し版を流用）
├── models/Uciranking_model.php            # uci_rankings と racers の読み取り（作り直し）
├── libraries/Uci_ranking_builder.php      # 引き当て・順位・U23・「-」の組み立て。CI とDBに依存しない
├── views/uci_ranking/view.php             # 表示（お試し版に0名の表示を追加）
├── views/templates/header.php             # （変更）メニューに UCI を追加
└── config/routes.php                      # （変更）/uci_ranking のルートを追加
tests/uci_ranking_builder_test.php         # PHP だけで動くテスト（公開ディレクトリの外）
```

### 親リポジトリ（cyclox2_docker）

- サブモジュールの参照の更新、本 spec の `runbook.md`（導入・確認・手動実行・切り戻し）

## System Flows

### 取得（1回の実行）

```mermaid
sequenceDiagram
    participant S as UciRankingShell
    participant C as UciDatarideClient
    participant U as UCI
    participant M as UciRanking
    S->>M: acquire lock
    loop ME WE MJ WJ
        S->>C: fetch category
        opt first category only
            C->>U: seasons and ranking list
        end
        C->>U: Japanese riders
        opt zero Japanese riders
            C->>U: one rider of any country
        end
        C-->>S: ranking or exception
    end
    alt at least one category has Japanese riders
        loop fetched categories
            S->>M: replace latest
        end
    else every fetched category has zero
        S->>S: keep previous data
    end
    S->>S: write log line per category
    S->>M: release lock
```

- **区分の独立**: 1区分の例外は記録して次の区分へ進む。シーズン一覧かランキング一覧を取得できないときは、区分ごとに取得を試み、だめならその区分を失敗として記録する。
- **シーズンの選択**: 新しい順に2シーズンまで調べる。全ての国を含めて0件、または対象のランキングが一覧に無い場合だけ、1つ前のシーズンを使う。通信エラーでは切り替えず、その区分を失敗にする。

### 0名の判定（区分ごと）

| 日本人の件数 | 全ての国の件数 | 扱い |
|---|---|---|
| 1件以上 | （確認しない） | 正常。保存する |
| 0件 | 1件以上 | 0名の候補。空の一覧と、全ての国の応答にある時点を返す。保存するかは下の「実行全体の判定」で決める |
| 0件 | 0件 | 1つ前のシーズンを調べる。そこも0件なら失敗とし、前回分を残す |

### 保存の判定（実行全体）

4区分を取得し終えてから、保存するかを決める。

| 取得できた区分の日本人選手 | 扱い |
|---|---|
| 1名以上の区分が1つでもある | 取得できた区分をすべて、取得した内容で置き換える（0名の区分も含む） |
| すべて0名 | 失敗とみなし、どの区分も書き込まない |

- 取得に失敗した区分は、どちらの場合も前回分を残す。
- 保存済みの時点との新旧は比べない。一時的に誤った内容を保存しても、次の回の正しい内容で置き換わる。
- 国IDや絞り込み方が UCI 側で変わると4区分すべてが0名になるため、この判定で止まる。
- ジュニアはシーズン開始直後に0名になりうる（実例は research.md）。エリートに日本人がいるので、正常に保存される。

## Requirements Traceability

| Requirement | Summary | Components | Flows / 備考 |
|---|---|---|---|
| 1.1, 1.2, 1.3 | 5区分のタブ、既定は男子エリート、不正な区分は404 | Uci_ranking、view | |
| 1.4, 1.5, 1.6 | 列、並び、同点の順位 | Uci_ranking_builder、view | |
| 1.7 | 男子U23 の抽出と注記 | Uci_ranking_builder、view | シーズン年齢は `riders_json.age` |
| 1.8, 1.9 | シーズン名なし、体裁 | view | お試し版を流用 |
| 1.13 | 女子ジュニアの注記 | view | 男子U23 の注記と同じ位置と条件 |
| 1.10, 1.11, 1.12 | 男女エリートの U23以下の「*」と説明 | Uci_ranking_builder、view | 判定は `riders_json.age <= 22` |
| 2.1, 2.2 | 時点・出典、注意書き | view | |
| 2.3 | 未取得時の表示 | Uciranking_model、view | 行が無い状態 |
| 2.4 | 読み取り失敗時の表示 | Uciranking_model、view | `none` |
| 3.1, 3.2, 3.3, 3.4, 3.5 | 引き当て | Uciranking_model、Uci_ranking_builder | 引き当ての規則 |
| 3.6 | 選手データの修正をすぐ反映 | Uciranking_model | 表示のたびに `racers` を読む |
| 3.7, 3.8 | 「-」の統一 | Uci_ranking_builder | |
| 4.1 | 6時間以内 | cron、UciRankingShell | 3時間ごと |
| 4.2, 4.3, 4.5 | 最新のみ、途中を見せない、重複なし | UciRanking、uci_rankings | 区分ごとに1行を1文で更新 |
| 4.4 | 閲覧時に問い合わせない | Uciranking_model | 通信コードを持たない |
| 4.6 | 手動実行 | UciRankingShell | cron と同じコマンド |
| 4.7 | 新シーズンへの切り替え | UciDatarideClient | シーズンの選択 |
| 5.1, 5.2, 5.3 | 失敗時に前回分を残す | UciDatarideClient、UciRanking、UciRankingShell | 検証の規則 |
| 5.4 | 未公表の間は前シーズン | UciDatarideClient | シーズンの選択 |
| 5.5, 5.6 | ログのみ | UciRankingShell、bootstrap | cron の出力も捨て、メールを発生させない |
| 5.7 | 重複実行の防止 | UciRankingShell、UciRanking | `GET_LOCK` |
| 5.8, 5.9 | 正常な0名 | UciDatarideClient、UciRankingShell、Uci_ranking_builder、view | 0名の判定 |
| 5.10, 5.11 | 全区分0名は保存しない、それ以外は置き換え | UciRankingShell、UciRanking | 保存の判定 |
| 6.1, 6.2, 6.3 | メニュー | header、routes | |
| 6.4, 6.5 | サブメニューは閉じ切ってから移動 | header（インラインのスクリプト） | `cmn2018.js`（www 側が配信し両サイトで共用）の閉じる動き `animate(..., 'slow')` の完了を待つ。秒数は固定しない。`cmn2018.js` は変えない |
| 6.7, 6.8 | 移動を待つ間の再クリックを無視 | header（インラインのスクリプト） | `document` のキャプチャ段階で `li.rankings` 内の通常クリックを止める。`pageshow` で解除 |
| 6.6 | スマホ幅で下の項目に重ねない | ressys_util.css | `li.rankings.subOpen_sp` の下余白を 245px にする（12項目=5段）。項目数が変わったら見直す |
| 7.1 | 既存データを変えない | 全体 | 書き込み先は `uci_rankings` だけ |
| 7.2 | 生年だけ表示 | Uci_ranking_builder | 組み立て結果に生年月日を含めない |
| 7.3 | 他への影響なし | UciRankingShell | 独立したシェルと cron 行 |

## Components and Interfaces

| Component | Layer | Intent | Req Coverage | Contracts |
|---|---|---|---|---|
| UciDatarideClient | cyclox2web / 外部連携 | UCI から1区分の検証済みランキングを得る | 4.7, 5.3, 5.4, 5.8 | Service |
| UciRanking | cyclox2web / データ | 最新分の置き換えと排他 | 4.2, 4.3, 4.5, 5.7, 5.11 | State |
| UciRankingShell | cyclox2web / バッチ | 4区分の進行、保存の判定、ログ | 4.1, 4.6, 5.1, 5.2, 5.5, 5.6, 5.7, 5.10 | Batch |
| Uci_ranking_builder | ressys / ロジック | 表示する行の組み立て | 1.4–1.7, 3.1–3.5, 3.7, 3.8, 5.9, 7.2 | Service |
| Uciranking_model | ressys / データ | 保存分と選手候補の読み取り | 2.3, 3.6, 4.4 | Service |
| Uci_ranking、view、header | ressys / 画面 | 表示と導線 | 1.1–1.4, 1.7–1.9, 2.1–2.3, 5.8, 6.1–6.3 | 概要のみ |

### cyclox2web

#### UciDatarideClient

```php
class UciDatarideException extends RuntimeException {}

class UciDatarideClient {
    /** @param callable|null $transport function($method, $path, array $params): string 本文を返す。テストで差し替える */
    public function __construct($transport = null);

    /**
     * @param int $uciCategoryId 22 / 23 / 24 / 25
     * @return array {ranking_name: string, computed_at: 'Y-m-d H:i:s'(JST), riders: array}
     * @throws UciDatarideException 通信・形式・検証の失敗。メッセージは理由
     */
    public function fetchJapaneseRanking($uciCategoryId);
}
```

- シーズン一覧とランキング一覧は、最初に必要になったときに取得し、同じ実行の間は使い回す。1つ前のシーズンの一覧は、切り替えるときだけ取得する。通常の問い合わせは1回の実行で6件。
- 対象は、区分IDが一致し、個人の種別（`RankingTypeId=1`）で、名称に `Individual` を含むランキング。ワールドカップ順位を取り違えないため。
- **通信**: 接続5秒、全体20秒。通信エラーと 5xx は5秒おきに2回まで再試行する。証明書の検証は有効のまま。連絡先は送らない。
- **検証（1つでも外れたら例外）**:
  - HTTP 200 で、JSON として読め、`data` と `total` がある
  - `total` と `data` の件数が一致する
  - 全行が日本（`CountryId=98`）で、`UciId` が重複しない
  - `UciId`、`DisplayName`、`BirthDate`、`ComputationDate` が空でなく、`Rank` と `Ages` が正の整数、`Points` が数値
  - 全行の `ComputationDate` が同じ日
- `TeamName` は空でもよい。

#### UciRanking

```php
class UciRanking extends AppModel {
    public $primaryKey = 'category_code';

    /** @return bool 取得できたら true。待たずに返る */
    public function acquireLock();
    public function releaseLock();

    /**
     * 1区分を置き換える。
     * @return string 'updated' | 'same'（保存済みと同じ時点）。どちらも内容は上書きする
     */
    public function replaceLatest($categoryCode, array $ranking);
}
```

- 1区分の書き込みは `INSERT` か `UPDATE` の1文だけ。
- 排他は接続が切れると自動で解放されるため、異常終了しても次の実行を妨げない。

#### UciRankingShell

##### Batch / Job Contract

- **Trigger**: `Console/cake uci_ranking update`。cron と手動で同じ。
- **定期実行**: 毎日 1:45 から3時間ごと（`45 1-22/3 * * *`、日本時間）。UCI の計算時刻（10:00、夏は9:00）の後の回は 10:45。
- **区分**: `ME`=22、`WE`=23、`MJ`=24、`WJ`=25。定義はシェルに置く。
- **Output**: `uci_rankings`、ログ `app/tmp/logs/uci_ranking.log`
- **終了コード**: 全区分の成功は 0、1区分でも失敗は 1（取得できた区分がすべて0名の場合を含む）、別の実行が動作中なら何もせず 0（ログに記録）
- **Idempotency & recovery**: 何度実行しても結果は同じ。失敗した区分は次の回で取り直す。
- **ログの形式**: 区分ごとに1行。成功は info、失敗は warning。

```
[ME] updated computed_at=2026-12-22 10:00:10 riders=28
[WJ] failed reason="total=6 but data=5" kept=2026-12-15 10:00:09
[ME] failed reason="all fetched categories have zero Japanese riders" kept=2026-12-15 10:00:09
```

- 選手名や生年月日はログに書かない。
- cron の行は標準出力とエラー出力を捨てる。cron が出力をメールで送るのを防ぐため（5.6）。

### ressys

#### Uci_ranking_builder

```php
class Uci_ranking_builder {
    /**
     * @param array $riders  riders_json の中身
     * @param array $racers  選手コード => racers の行（候補と、統合先をたどるのに必要な行）
     * @param int|null $min_age, $max_age  男子U23 のとき 19 と 22
     * @return array 各行 {jp_rank, uci_rank, racer_code|null, name, team, birth_year, points, under23}
     */
    public function build(array $riders, array $racers, $min_age = NULL, $max_age = NULL);
}
```

**引き当ての規則**

1. 候補は、削除されていない選手と、削除済みでも統合先がある選手。
2. UCI ID（`uci_id`、`uci_code`、`uci_number` から空白を除いた値）が一致する選手を集める。
3. 候補が複数なら、生年月日が一致する選手に絞る。一致する選手がいなければ絞らない。
4. 2 で1人もいなければ、英字氏名（大文字に揃える）と生年月日の両方が一致する選手を集める。
5. 各候補の統合先を最後までたどる。上限は10段。循環、行き止まり、たどった先が削除済みなら、その候補を捨てる。
6. 残りが同じ1名になれば引き当て成功。0名か2名以上ならリンクなし。

お試し版は手順1で削除済みをすべて除いていた。統合済みの選手はほとんどが削除済み（991名中977名）なので、3.5 を満たすにはこの変更が要る。

**U23以下の印**: 各行に `under23`（`age <= 22`）を持たせる。`name` には「*」を混ぜない。どのタブで印を出すかは view が決める（`ME` と `WE` だけ）。他のランキングは AJOCC の生年月日とシリーズのシーズン最終日で判定するが、本ページは男子U23 の抽出と同じ UCI のシーズン年齢を使う。引き当てできない選手も判定でき、同じページ内で U23 の扱いがそろうため。

**順位**: 抽出した後の並びで計算する。ポイントが直前と同じなら同順位、違えば「上にいる人数 + 1」。

#### Uciranking_model

```php
/** @return array {status: 'none'|'empty'|'ok', ranking_name, computed_at, rows} */
public function get_japan_ranking($tab_code);
```

- `none`: 行が無い、`riders_json` を読めない、または DB の読み取りに失敗した。読み取りの間は `db_debug` を無効にして、エラー画面ではなく戻り値で失敗を受ける（公開サイトがデータベースに接続できない場合は、サイト全体の障害として対象外）。`empty`: 該当者が0名。`ok`: 1名以上。
- 男子U23 は `ME` の行を使う。
- 候補の選手は、UCI ID、生年月日、統合先の順に最小限の問い合わせで集める。

#### Uci_ranking、view、header

- `none` は「ランキングデータがありません。」と注意書き、`empty` は「該当する日本人選手はいません」と時点・出典・注意書きを表示する。
- `ME` と `WE` の表を出すときは、見出しの下・タブの上に `<p class="proviso">（* はU23以下の選手です。）</p>` を置き（ポイントシリーズのページと同じ文言と位置）、`under23` の行は名前の直後に「*」を付ける（リンクがある行はリンクの中）。
- `WJ` で `none` 以外のときは、男子U23 の注記と同じ位置に「※ UCI のサイトに女子ジュニアの個人ランキングは掲載されておらず、公式のランキングではありません。UCI が保持する集計データを参考として表示しています。」を出す。取得・保存・出典の表示は変えない。
- 画面に出す値はすべて `h()` を通す。
- 表の体裁、時点・出典・注意書きの位置と文言は、お試し版の最終形をそのまま使う。

## Data Models

### Physical Data Model

```sql
USE cyclox2;
CREATE TABLE uci_rankings (
  category_code varchar(8)   NOT NULL COMMENT 'ME/WE/MJ/WJ',
  ranking_name  varchar(255) NOT NULL COMMENT 'UCI のランキング名（出典の表示に使う）',
  computed_at   datetime     NOT NULL COMMENT 'UCI の計算日時（日本時間）',
  riders_json   mediumtext   NOT NULL COMMENT '日本人選手の一覧。0名は []',
  fetched_at    datetime     NOT NULL COMMENT '取得した日時',
  PRIMARY KEY (category_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;
```

- **`USE cyclox2` は必須**。複製の対象かどうかが、実行時に選んでいるデータベースで決まるため。
- 行は最大4行。男子U23 は保存しない。

### Data Contract: `riders_json`

UCI順位の昇順の配列。非ASCII文字は `\u` 形式で保存する。

| 項目 | 型 | 内容 |
|---|---|---|
| `uci_id` | string | UCI ID |
| `uci_rank` | int | UCI順位 |
| `points` | number | ポイント |
| `name` | string | UCI の表示名 |
| `team` | string / null | UCI のチーム名 |
| `birth_date` | string | `YYYY-MM-DD` |
| `age` | int | シーズン年齢 |

## Error Handling

| 事象 | 対応 | 画面 |
|---|---|---|
| UCI に接続できない、5xx | 2回まで再試行し、失敗として記録 | 前回分 |
| 形式や件数が想定と違う | 失敗として記録し、保存しない | 前回分 |
| 取得できた区分がすべて0名 | 失敗として記録し、どの区分も保存しない | 前回分 |
| DB への保存に失敗 | 失敗として記録し、次の区分へ進む | 前回分 |
| 一度も取得できていない | — | データが無い旨 |
| 公開サイトで DB を読めない（権限、表が未反映） | CI がログに残す | データが無い旨 |
| 前の実行が動作中 | 何もせず終了 | 変化なし |

**Monitoring**: 失敗はログだけに残る。画面の時点が2週以上古ければ、シーズンの合間を除いて異常を疑う。確認手順は `runbook.md` に書く。

## Testing Strategy

外部への通信はテストで行わない。応答の見本は架空の選手で作り、実在の選手の情報をリポジトリに入れない。

### Unit（cyclox2web、PHPUnit）

- UciDatarideClient: 正常な応答の正規化（5.8 の0名を含む）、検証の規則ごとに1件ずつの失敗（5.3）
- UciDatarideClient: 新シーズンが0件なら前シーズンを使う（4.7, 5.4）。通信エラーでは前シーズンに切り替えない
- UciRanking: 新規、更新、同じ時点の再保存で行が増えない（4.2, 4.5）、古い時点でも置き換える（5.11）
- UciRankingShell: 1区分だけ失敗したとき、他は更新され、その区分は前回のまま（5.1, 5.2）。ログの内容と終了コード（5.5）、動作中の二重実行（5.7）
- UciRankingShell: 取得できた区分がすべて0名なら何も書き込まない（一部の区分が取得失敗の場合を含む）（5.10）。ジュニアだけ0名なら0名で保存する（5.8）

### Unit（ressys、PHP だけで動くテスト）

- 同点の順位と、その次の順位（1.6）。U23 の境界 18 / 19 / 22 / 23 歳と、抽出後の順位（1.7）
- 引き当て: UCI ID、複数一致の絞り込み、氏名と生年月日、該当なし、削除済みから統合先、連鎖、循環、統合先が削除済み（3.1–3.5）
- 「-」に変える値（要件 3.7 の列挙。前後の空白と丸括弧を外して判定する）と変えない値（3.7, 3.8）、結果に生年月日が無いこと（7.2）

- U23以下の印の境界 22 / 23 歳と、引き当ての有無にかかわらず付くこと（1.10）
- view を PHP だけで描画し、`ME`・`WE` では説明と「*」が出て、他の3タブと「データなし」「該当者なし」では出ないことを確かめる（`tests/uci_ranking_view_test.php`、1.10–1.12）

- view の描画で、女子ジュニアの注記が `WJ` の表と該当者なしで出て、データなしと他の4タブでは出ないことを確かめる（1.13）

### Integration（ローカルの使い捨てコンテナ）

- 実際の UCI から取得して保存し、5区分の表示をお試し版の仕様と見比べる
- 取得先を到達できない状態にして実行し、画面が前回分のままであること（5.1）
- 更新を繰り返しながらページを読み続け、空や混在が出ないこと（4.3）
- 既存の表の件数と最終更新が変わらないこと（7.1）
- PHP 5.6 と 7.1 相当での構文確認。7.1 の環境が用意できない場合は、その旨を記録して本番反映時に確認する

### UI（Playwright、localhost のみ）

- メニューからの遷移、タブの切り替え、選手ページへのリンク、404（1.1–1.3, 3.1, 6.1, 6.2）
- 0名と未取得の表示（2.3, 5.8）、PC幅とスマホ幅の体裁（1.9）
- 既存のランキングページのメニューと表示が変わらないこと（6.3, 7.3）

## Security Considerations

- UCI の応答は信頼しない入力として扱い、保存前に検証し、表示時にエスケープする。
- 生年月日は引き当てのためDBに保存するが、画面とログには出さない。ただし、公開サイトで選手データの読み取りに失敗した場合に、CodeIgniter が SQL 全文（UCI ID と生年月日の一覧）をサーバー内のエラーログに残すことは許容する。
- 認証情報は使わない。UCI へ利用者やサイト運用者の情報を送らない。

## Migration Strategy

本番への書き込みと定期実行の登録は、それぞれ人間の指示と直前の確認を得てから1つずつ行う。

1. 本番DB（管理システム側）に `uci_rankings` を作り、公開サイト側のDBにも現れることを確認する
2. cyclox2web を反映し、実際の実行ユーザーで手動実行する。4行の保存とログを確認する
3. 公開サイト側のDBに4行が届いたことを確認する
4. ressys を反映し、5区分の表示を確認する（この時点で一般に公開される）
5. cron に登録し、次の回のログを確認する

**切り戻し**: ressys を前の版に戻せばメニューとページが消える。cron の行を消せば取得が止まる。表は残しても他に影響しない。

**お試し版のPR 30**: マージせず、正式版の PR を出すときに閉じる。

## 技術要件・制約チェック（SDD overlay / 初回実装時）

### 環境固有の制約

| 制約 | 内容 |
|---|---|
| 言語ランタイムのバージョン制約 | cyclox2web は PHP 5.6（`??`、`intdiv`、スカラー型宣言は不可）。ressys は PHP 7.1 |
| データストアのバージョン制約 | MySQL 5.7。複製は ROW 形式、`replicate-do-db` による絞り込みあり |
| Docker / 実行環境での考慮事項 | ローカルは両方とも PHP 7.3。テストは専用のスキーマを使い、共有のテストDBと競合させない |
| その他 | cron の登録先と実行ユーザーは、人間が既存の登録を確認して決める。候補は apache（ログの書き込み権限あり） |

### 初回実装前の確認

- [ ] 上記スタック・テスト方針・既存結合・環境制約を確認した
- [ ] 人間が技術要件を確認した（承認の記録は `spec.json` の design ゲートに集約）

## Open Questions / Risks

- **UCI の利用条件が未確認**: データの自動取得と転載が許されるかを、公開前に人間が判断する。
- **新シーズンへの切り替わり時の応答は未確認**: 「0件」になる見込みで設計した。外れた場合も、全区分が0名なら保存しない。
- **一部の区分だけの誤り**: ある区分だけの誤った0名や、前シーズンの古い一覧は、次の回まで表示される可能性がある（受け入れる）。
- **同じ区分の個人ランキングが複数になった場合**: 一覧の先頭を選ぶため、違う順位表になりうる。現在は各区分1つ（受け入れる）。
- **複製の稼働状態は直接見られない**: 導入手順の 1 と 3 で、実際に届くことを確かめる。
