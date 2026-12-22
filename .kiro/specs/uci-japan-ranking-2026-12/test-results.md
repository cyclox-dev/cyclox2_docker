# テスト結果: uci-japan-ranking-2026-12

実施日: 2026-12-22 ／ 環境: ローカル（PHP 7.3 の使い捨てコンテナ、MySQL 5.7、専用スキーマ）

## 自動テスト

| 対象 | 結果 |
|---|---|
| Cyclox/Util/UciDatarideClient | OK (26 tests, 70 assertions) |
| Model/UciRanking | OK (6 tests, 18 assertions) |
| Console/Command/UciRankingShell | OK (8 tests, 29 assertions) |
| Console/Command/JcxLineageCheckShell（既存） | OK (5 tests, 14 assertions) |
| 公開サイト tests/uci_ranking_builder_test.php | 59 checks, 0 failures |

## 構文確認

| 版 | 対象 | 結果 |
|---|---|---|
| PHP 5.6 | 管理システム側の変更ファイル、公開サイト側の変更ファイル | エラーなし |
| PHP 7.1 | 公開サイト側 | **未実施**（ローカルに環境が無い。取得は人間の了承が必要） |

## 独立検証（tester）

ブロッキングなし。指摘6件（非ブロッキング）。

| # | 指摘 | 対応 |
|---|---|---|
| 1 | 公開サイトの SQL が、空白の混在やタブを含む UCI ID を取りこぼす | 修正済み。全角/半角の混在・タブ・改行・NBSP の4件で引き当てを確認 |
| 2 | 「特になし」「所属チームなし」「N/A」などが「-」にならない | 決定 #11 で対応（タスク 5.5） |
| 3 | 同じ公表日でも計算時刻が早いと「古い」と拒否する | 決定 #9 で古い時点の拒否を廃止し、解消 |
| 4 | 寄せ（要件 1.9）が未確認 | 共通CSSを読み込んだ画面で測定。順位・UCI順位=中央、選手名・チーム=左。要件を満たす。生年は共通CSSにより右寄せ（要件の指定外） |
| 5 | 公開サイトの変更が一部だけステージされている | 対応済み（全ファイルをステージ。コミットはしていない） |
| 6 | 専用ログの内容が debug.log / error.log にも出る | 既存の仕組み。個人情報は出ない。cron の登録先を決めるときに所有者に注意 |

テストの抜け（11段ちょうどの連鎖、統合先の無い削除済みを無視して氏名で探す）は、テスト2件を追加した。
公開サイトのモデル・コントローラー・画面には自動テストが無い（手動で確認）。

## 追加修正（決定 #9〜#11、タスク 5.1〜5.5）: 2026-12-22

テストを先に書き、失敗を確認してから実装した。

| 対象 | 結果 |
|---|---|
| Cyclox/Util/UciDatarideClient | OK (26 tests, 70 assertions) |
| Model/UciRanking | OK (6 tests, 20 assertions) |
| Console/Command/UciRankingShell | OK (12 tests, 41 assertions) |
| Console/Command/JcxLineageCheckShell | OK (5 tests, 14 assertions) |
| 公開サイト builder テスト | 93 checks, 0 failures |
| PHP 5.6 構文 | エラーなし（PHP 7.1 は未実施） |
| 実 UCI から取得（ローカル） | 4区分 same（28/24/17/6名）。5区分の表示 28/24/17/6/10 |
| 読み取り失敗（表が無いDB） | 5区分とも 200、「ランキングデータがありません。」 |

### 独立検証（tester）: ブロッキングなし

| # | 指摘 | 対応 |
|---|---|---|
| 1 | 「記号や0だけの値」が一部しか「-」にならない | 修正済み |
| 2 | 記録が古い | 修正済み |
| 3 | ロック解放の例外が未捕捉 | 記録のみ（ロックは切断で外れる） |
| 4 | 読み取り失敗時、CodeIgniter のエラーログに SQL 全文（UCI ID、場合により生年月日の一覧）が残りうる | 決定 #12 で許容 |
| 5 | DB 保存失敗の自動テストが無い | 記録のみ（tester が手動で確認） |
| 6 | 公開サイトのモデルに自動テストが無い | 記録のみ |
