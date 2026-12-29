---
name: prod-db-local-sync
description: 本番DB（cyclox2-prod の MySQL `cyclox2`）をダンプして手元に取得し、ローカルの docker コンテナ `cyclox2_mysql` に反映する一連の定型作業。起動キーワードは「ローカルDBを更新」（「ローカルDB更新して」「ローカルDBを最新にして」等の言い換えも同じ）。「本番DBをダンプしてローカルに反映」「本番データをローカルに入れて」「ローカルDBを本番に同期」「本番ダンプ取得してローカル取込」でも起動する。ローカルDBの一部の行・設定だけを直す依頼や、本番DBの更新には使わない。本番DBは読み取りのみ。
---

# 本番DB → ローカルDB 同期（「ローカルDBを更新」）

本番側は**読み取りのみ**。本番DBへの書き込みは一切しない。

## 前提（各自の環境で設定済みであること）

- `~/.ssh/config` に本番の管理システムサーバーを指す接続名 `cyclox2-prod` があり、パスワードなしで接続できる。実ホスト名・ポート・ユーザー名はこのリポジトリ（公開）に書かない。
- サーバー側で `mysql_config_editor` の `login-path=client` が設定済みで、`mysql cyclox2` / `mysqldump cyclox2` がそのまま通る。
- 個人環境に `prod-access` スキルがあれば、その安全ルールを先に確認する。

`Permission denied` / `Access denied` など認証で失敗したら、自分で直そうとせず止まり、人間に設定を依頼する。Claude はパスワードを扱わない。チャットに貼られても使わない。

## 承認の範囲

「ローカルDBを更新」の指示で承認済みになるのは次の2つだけ。改めて確認を取らず、最後まで進める。
- 本番サーバー `~/tmp` への新規ダンプファイル作成と、手元への転送
- ローカル `cyclox2` の上書き（直前の退避が前提）

## 手順（上から順に。失敗したらそこで止めて人間に報告）

- シェル変数は Bash 呼び出しをまたいで残らない。`D` は手順1で決めた値を**各ブロックの先頭に毎回書く**。
- 手順2と3は、本番への書き込みを検査するフックや権限設定がある環境では確認ダイアログが出ることがある。人間に承認してもらい、検査を避ける書き方に変えない。
- コマンドはこのリポジトリの中（worktree 可）で実行する。`ROOT` はメインチェックアウトを指す。

### 1. 事前確認と名前決め

```bash
date +%Y%m%d
docker ps --filter name=cyclox2_mysql --format '{{.Names}} {{.Status}}'
ls -la ~/ajocc-prod-dumps; df -h ~ | tail -1
ssh -o BatchMode=yes -o ConnectTimeout=10 cyclox2-prod 'ls -la ~/tmp; df -h ~ | tail -1'
```

- `cyclox2_mysql` が Up であること。
- `D` は今日の日付。サーバー・手元のどちらかに同名のダンプか退避ファイルがあれば `日付_2`、`日付_3` とする（上書き禁止。既存ダンプを使い回さず取り直す）。

ローカルの利用状況を見る:

```bash
ROOT="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
export MYSQL_PWD="$(grep -E '^MYSQL_ROOT_PASSWORD=' "$ROOT/.env" | cut -d= -f2-)"   # 値は表示しない
docker exec -e MYSQL_PWD cyclox2_mysql mysql -uroot -e 'show processlist'
```

別の取込やテストが `cyclox2` で実行中なら、始めずに人間に伝える。

### 2. 本番でダンプ作成（`--single-transaction` でロックなし）

```bash
D=YYYYMMDD
ssh -o BatchMode=yes cyclox2-prod "set -o pipefail; cd ~/tmp && umask 077 && test ! -e ${D}_dump.sql.gz \
  && mysqldump --single-transaction --routines --triggers cyclox2 | gzip > ${D}_dump.sql.gz \
  && ls -la ${D}_dump.sql.gz && zcat ${D}_dump.sql.gz | tail -1 && sha256sum ${D}_dump.sql.gz"
```

末尾が `-- Dump completed on ...` であること（無ければ失敗）。サイズの目安は圧縮後 約77MB（2026-12 時点）。

### 3. 手元へ転送・SHA256照合

```bash
D=YYYYMMDD
mkdir -p ~/ajocc-prod-dumps && chmod 700 ~/ajocc-prod-dumps
test ! -e ~/ajocc-prod-dumps/${D}_dump.sql.gz \
  && scp -q cyclox2-prod:tmp/${D}_dump.sql.gz ~/ajocc-prod-dumps/ \
  && chmod 600 ~/ajocc-prod-dumps/${D}_dump.sql.gz \
  && shasum -a 256 ~/ajocc-prod-dumps/${D}_dump.sql.gz
```

手順2の値と一致しなければ取り込まない。

### 4. ローカルを退避（必須）

```bash
set -o pipefail; umask 077
D=YYYYMMDD
B=~/ajocc-prod-dumps/local_backup_before_${D}_import.sql.gz
ROOT="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
export MYSQL_PWD="$(grep -E '^MYSQL_ROOT_PASSWORD=' "$ROOT/.env" | cut -d= -f2-)"
test ! -e "$B" \
  && docker exec -e MYSQL_PWD cyclox2_mysql mysqldump -uroot --single-transaction --routines --triggers cyclox2 | gzip > "$B" \
  && ls -la "$B" && gzcat "$B" | tail -1
```

末尾が `-- Dump completed on ...` であることを確認するまで、次へ進まない。

### 5. 取込

約2分超かかる。Bash は**バックグラウンド実行**にし、完了通知を待つ。二重起動しない。

```bash
set -o pipefail
D=YYYYMMDD
ROOT="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
export MYSQL_PWD="$(grep -E '^MYSQL_ROOT_PASSWORD=' "$ROOT/.env" | cut -d= -f2-)"
gzcat ~/ajocc-prod-dumps/${D}_dump.sql.gz \
  | docker exec -i -e MYSQL_PWD cyclox2_mysql mysql -uroot --max_allowed_packet=512M cyclox2
```

終了コードが 0 以外なら、ローカルは新旧が混ざった状態。エラーと退避ファイル名を人間に伝え、取込のやり直しか退避からの復元かを選んでもらう。復元は同じコマンドの入力を退避ファイルに替えて行う。

### 6. 検証

同じ SQL を両方に流して突き合わせる。

```bash
ROOT="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
export MYSQL_PWD="$(grep -E '^MYSQL_ROOT_PASSWORD=' "$ROOT/.env" | cut -d= -f2-)"
docker exec -i -e MYSQL_PWD cyclox2_mysql mysql -uroot -N cyclox2 <<'SQL'
select 'racer_results', count(*), max(modified) from racer_results
union all select 'entry_racers', count(*), max(modified) from entry_racers
union all select 'entry_categories', count(*), max(modified) from entry_categories
union all select 'racers', count(*), max(modified) from racers
union all select 'category_racers', count(*), max(modified) from category_racers
union all select 'meets', count(*), max(modified) from meets;
select table_name from information_schema.tables where table_schema='cyclox2' order by 1;
SQL
```

```bash
ssh -o BatchMode=yes cyclox2-prod 'mysql -N cyclox2' <<'SQL'
select 'racer_results', count(*), max(modified) from racer_results
union all select 'entry_racers', count(*), max(modified) from entry_racers
union all select 'entry_categories', count(*), max(modified) from entry_categories
union all select 'racers', count(*), max(modified) from racers
union all select 'category_racers', count(*), max(modified) from category_racers
union all select 'meets', count(*), max(modified) from meets;
select table_name from information_schema.tables where table_schema='cyclox2' order by 1;
SQL
```

- 本番は稼働中なので、ダンプ後の更新で数件ずれうる。差があれば、本番の `max(modified)` がダンプ時刻以降かを確認して報告する。ダンプ時刻より前なら取込の失敗を疑う。
- 本番のテーブルがローカルに全てあること。ローカルにしか無いテーブル（例: `tmp_first_meet`）は取込では消えない。勝手に削除しない。

### 7. 報告

ダンプのファイル名・サイズ、SHA256 の一致、退避ファイル名、件数照合の結果を簡潔に伝える。

## 注意

- 取込でローカルの `cyclox2` は本番の内容に置き換わる。ローカルだけで直したデータ・設定・索引は消える（2026-12-22 に選手データの手直しが消えた例あり）。必要なら退避ファイルから戻す。進行中の作業でローカル限定の変更があると分かっている場合は、取込前に人間に伝える。
- `.env` は worktree に無い。メインチェックアウトの `.env`（`$ROOT/.env`）を読む（読み取りのみ・値は出力しない）。
- 反映先は `cyclox2` のみ。`cyclox2_test` / `cyclox2_test_me1` はテスト用で触らない。
- ressys（`ressys-prod`）の同期は対象外。指示があれば別途行う。
- ダンプ・退避ファイルは個人情報を含む。`~/ajocc-prod-dumps/`（700）以外・git管理下に置かない。古いファイルの削除は人間の指示があるときだけ行う。
- ワンストップ/ノンストップ等のキーワードでも本番DB書き込み禁止は解除されない（この手順は本番DBに書き込まない）。
