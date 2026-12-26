# 運用手順書: UCIランキング（日本人選手）

本番の操作（DBの変更、サーバー上のファイル、cron 登録）は **1つずつ人間が指示し、直前に確認してから** 行う。

## 仕組み

管理システム（cyclox2svr）の cron が `Console/cake uci_ranking update` を実行 → 表 `uci_rankings` に区分ごと1行で保存 → DB複製で公開サイト（ressys）へ届く → 公開サイトが表示のたびに読む。公開サイトは UCI へ通信しない。

## 本番リリース手順

> 2026-12-22 に手順1〜5を実施し、公開した。実施記録は agreement-log.md。定期実行の初回の確認は未実施。

### 調査で分かった現状（2026-12-22、読み取りのみ）

| 項目 | 状態 |
|---|---|
| 版 | 管理システム `5157293`、公開サイト `2ba187e`。どちらも今回のPRの直前で、差分は今回の分だけ |
| 管理システムの手元変更 | 未コミット3件。うち `app/Config/bootstrap.php` は今回も変わる（手元の変更はコメント1行の追加）。そのまま `git merge` すると中止される |
| 公開サイトの手元変更 | 追跡外ファイルのみ。今回のファイルと重ならない |
| 表 `uci_rankings` | 両方のDBに無い |
| DB複製 | `racers`、`racer_results` の最終更新と件数が両方で一致 |
| PHP | 5.6.40 / 7.1.12。今回の全ファイルが構文確認を通過。管理システムの CLI は curl・mbstring・pdo_mysql あり、時刻は Asia/Tokyo |
| UCI への到達 | 管理システムから応答あり |
| 定期実行 | 既存のバッチは root の crontab にある（apache には無い）。毎時 0・2〜27・30分台などを使っており、今回の45分とは重ならない |
| 公開サイトのDB権限 | アプリ用ユーザーは `cyclox2`.* の全権限を持つ。新しい表も読める（人間が確認） |

### 事前確認（2026-12-22 に完了。版や設定が変わったら再実行）

```bash
ssh -t cyclox2-prod 'sudo crontab -l; echo "--- apache"; sudo crontab -l -u apache'
```

`ssh -t ressys-prod` で入り、アプリと同じ接続設定で権限を表示する（パスワードは画面に出ない。参照のみ）。

```bash
php -r 'define("BASEPATH",1); define("ENVIRONMENT","production"); include "/var/www/html/ajocc_xsys/application/config/production/database.php"; $c=$db["default"]; $m=new mysqli($c["hostname"],$c["username"],$c["password"],$c["database"]); foreach($m->query("SHOW GRANTS") as $r) echo current($r),"\n";'
```

`cyclox2`.* への SELECT があればよい。表ごとの権限なら、表を作ったあとに付与が必要（DBの管理者権限がいる）。

UCI DataRide の利用条件は、2026-12-22 に人間が問題なしと判断した。

### リリース（順番を守る。1操作ごとに確認して進む）

#### 1. 表を作る（本番DBへの書き込み。指示と直前の再確認が必要）

`doc/dev_data/20261222_create_uci_rankings.sql`（`USE cyclox2;` を含む）を cyclox2 で実行する。影響は表の追加1つ、既存の行は0件。
確認: cyclox2 と ressys の両方で `show tables like 'uci_rankings'` に出る。ressys に出なければ複製を確かめ、先へ進まない。

#### 2. 管理システムのコードを更新する

`ssh -t cyclox2-prod` で入り、1行ずつ実行する。

```bash
cd /var/www/html
git diff app/Config/bootstrap.php > ~/tmp/uci_release_bootstrap_local.patch
cat ~/tmp/uci_release_bootstrap_local.patch
sudo git fetch origin
git log --oneline HEAD..origin/main
sudo git checkout -- app/Config/bootstrap.php
sudo git merge --ff-only origin/main
sudo git apply ~/tmp/uci_release_bootstrap_local.patch
git status --short
git log --oneline -1
php -l app/Config/bootstrap.php
sudo -u apache rm app/tmp/cache/models/myapp_cake_model_default_cyclox2_list
```

確認: patch はコメント1行の追加だけ。`git log HEAD..origin/main` は今回のPR分だけ。反映後の HEAD は `7d3138c`、`git status` は反映前と同じ3件。管理システムの画面が開く。
`checkout` で一時的に消えるのはコメント行だけで、動作は変わらない。`core.php` と `AppController.php` の手元変更には触れない。

#### 3. 手動で1回取得する

```bash
cd /var/www/html/app && sudo -u apache Console/cake uci_ranking update
```

確認: 4区分の `updated`。cyclox2 と ressys の `uci_rankings` が4行で、`computed_at` が一致する。

#### 4. 公開サイトのコードを更新する

`ssh -t ressys-prod` で入る。

```bash
cd /var/www/html/ajocc_xsys
sudo git fetch origin
git log --oneline HEAD..origin/main
sudo git merge --ff-only origin/main
git log --oneline -1
```

確認: 反映後の HEAD は `d99c323`。`/uci_ranking` の5区分が開き、件数がログと合う。RANKINGS の先頭に「UCI」がある。選手リンクが選手ページへ移る。既存のランキングが今までどおり開く。
「ランキングデータがありません。」になる場合は、アプリ用DBユーザーの権限と `application/logs` を見る。

#### 5. 定期実行を登録する

既存のランキング更新と同じ root の crontab（`sudo crontab -e`）に、下の1行を足す。
確認: 次の回のあと、`uci_ranking.log` に `same` か `updated`。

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

登録先は root の crontab。書き方は既存の行に合わせている。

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
| 表示 | ressys で `sudo git reset --keep 2ba187e` | メニューの「UCI」とページが消える。追跡外ファイルは残る |
| 取得 | cron の行を消す | 取得が止まる。表示は最後の時点のまま |
| 管理システムのコード | 戻さなくてよい（cron を消せば動かない） | — |
| 表 | 残しても他に影響しない | — |

## ベータ版の注意書きを外すとき

`application/views/uci_ranking/view.php` のコメント直下の2行を削除する。

## 公開までに人間が確認すること

- UCI DataRide の利用条件: 2026-12-22 に人間が問題なしと判断。

## 改修の反映（タスク 5.6、2026-12-22 実施）

公開サイトだけ。DB・cron・管理システムの変更はない。`ssh -t ressys-prod` で入る。

```bash
cd /var/www/html/ajocc_xsys
sudo git fetch origin
git log --oneline HEAD..origin/main
sudo git merge --ff-only origin/main
git log --oneline -1
```

反映後の HEAD は `8f84e75`。切り戻しは `sudo git reset --keep d99c323`。

## 本番反映の記録（タスク 5.7・5.8、2026-12-26 までに実施）

| 操作 | 承認 | 結果 |
|---|---|---|
| ressys で `git fetch` と `git merge --ff-only origin/main`（人間が sudo で実行） | 人間が実施 | `d6357ca` → `0c96f85`。追跡中のファイルに手元変更なし。DB の変更なし |

切り戻しは `sudo git reset --keep d6357ca`。
