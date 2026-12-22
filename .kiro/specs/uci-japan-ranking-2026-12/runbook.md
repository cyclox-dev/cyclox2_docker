# 運用手順書: UCIランキング（日本人選手）

本番の操作（DBの変更、サーバー上のファイル、cron 登録）は **1つずつ人間が指示し、直前に確認してから** 行う。

## 仕組み

管理システム（cyclox2svr）の cron が `Console/cake uci_ranking update` を実行 → 表 `uci_rankings` に区分ごと1行で保存 → DB複製で公開サイト（ressys）へ届く → 公開サイトが表示のたびに読む。公開サイトは UCI へ通信しない。

## 導入（順番を守る）

| # | 場所 | 操作 | 確認 |
|---|---|---|---|
| 1 | cyclox2 本番DB | `doc/dev_data/20261222_create_uci_rankings.sql` を実行する（`USE cyclox2;` 込み） | cyclox2 と ressys の両方に `uci_rankings` がある |
| 2 | cyclox2svr | コードを更新し、`app/tmp/cache/models` を空にする | 管理システムの画面が開ける |
| 3 | cyclox2svr | 手動で1回実行する（下記） | ログに4区分の `updated`。ressys の表に4行。**公開サイトのアプリが使う DB ユーザーで** `uci_rankings` を読める（読めないと、ページは「ランキングデータがありません。」になる） |
| 4 | ressys | コードを更新する | 5区分のページが開き、メニューに「UCI」がある |
| 5 | cyclox2svr | cron に登録する | 次の回のログに `same` か `updated` |

- 手順1より前にコードを置かない。手順2でキャッシュを空にしないと、表を作った後も `MissingTable` になる場合がある（本番 debug=0 はテーブル一覧をキャッシュする）。
- 手順1の後に ressys に表が無ければ、複製が止まっていないかを確かめる（先へ進まない）。

## 手動実行

Web アプリと同じ apache ユーザーで実行する（`sudo` のパスワードは人間が入力する）。

```bash
cd /var/www/html/app && sudo -u apache Console/cake uci_ranking update
```

何度実行してもよい。実行中にもう一度起動すると `skipped: another run is in progress` を記録して終わる。

## cron

毎日 1:45 から3時間ごと。出力は捨てる（cron がメールを送らないようにするため）。

```cron
45 1-22/3 * * * cd /var/www/html/app && Console/cake uci_ranking update >/dev/null 2>&1
```

登録先（apache か root か）は、人間が既存の定期実行の登録を見て決める。cake の場所や PHP の指定は、既存の行に合わせる。

## ログ

`app/tmp/logs/uci_ranking.log`（1MB × 10世代）。選手名・生年月日は書かれない。

| 行の例 | 意味 |
|---|---|
| `[ME] updated computed_at=... riders=28` | 新しい時点を保存した |
| `[ME] same computed_at=... riders=28` | 時点は変わらず、内容を上書きした |
| `[MJ] failed reason="..." kept=2026-..` | 失敗。前回分（kept の時点）を表示し続ける。`kept=none` は一度も保存が無い |
| `[ME] failed reason="all fetched categories have zero Japanese riders"` | 取得できた区分がすべて0名。何も保存していない |
| `skipped: another run is in progress` | 二重実行を避けた |

失敗の通知はログだけ。メールは送らない。

## 画面の時点が2週以上古いとき

シーズンの合間（UCI が更新しない時期）でなければ、次の順に調べる。

1. `uci_ranking.log` に直近の行があるか。無ければ cron が動いていない。
2. `failed` の `reason` を見る。
   - `request failed (HTTP 0, curl N)`: UCI に届かない（回線・DNS・証明書）。
   - `HTTP 4xx/5xx`、検証の失敗: DataRide の仕様が変わった可能性。非公開の API なので予告なく変わる。
3. 管理システムでは更新されているのに公開サイトが古ければ、DB複製を確かめる。

## 0名の扱い

| 状況 | 動き |
|---|---|
| 一部の区分だけ日本人が0名 | その区分を0名で保存し、画面は「該当する日本人選手はいません」。ジュニアはシーズン開始直後に起こりうる |
| 取得できた区分がすべて0名 | 何も保存せず、前回分を表示し続ける。ログは `failed reason="all fetched categories have zero Japanese riders"`、終了コード1 |

2つ目が続くときは、UCI 側で日本の国ID（`CountryId` 98）や絞り込み方が変わった可能性を疑う。

保存済みより古い時点が返っても置き換える。一時的に誤った内容が保存されても、次の回の正しい内容で直る。

## 切り戻し

| 対象 | 操作 | 影響 |
|---|---|---|
| 表示 | ressys を前の版に戻す | メニューの「UCI」とページが消える |
| 取得 | cron の行を消す | 取得が止まる。表示は最後の時点のまま |
| 表 | 残しても他に影響しない | — |

## ベータ版の注意書きを外すとき

`application/views/uci_ranking/view.php` のコメント直下の2行を削除する。

## 公開までに人間が確認すること

- UCI DataRide の利用条件（未確認）。
