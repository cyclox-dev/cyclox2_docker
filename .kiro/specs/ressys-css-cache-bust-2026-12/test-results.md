# テスト結果: ressys_util.css のキャッシュ対策

| 項目 | 内容 |
|---|---|
| 実施日 | 2026-12-16 |
| 環境 | 使い捨てコンテナ `ressys_verify`（8082、PHP 7.3.20。本番は 7.1.12）。header.php・view・CSS を `:ro` で重ねた |
| スクリプト | `tools/check_css_version.sh`（引数なしで実行可） |

## テスト項目と結果

| # | 項目 | 結果 |
|---|---|---|
| V1 | 全ページで `ressys_util.css?v=<mtime>` の link が1本、v がCSSの mtime と一致（8ページ: `/`、`/meet`、`/racers`、`/point_series`、`/point_series/504`、`/point_series/90`、`/ajocc_ranking`、`/ajocc_ranking/11/0/C1`） | 変更前=全FAIL（RED）→ 変更後=全PASS（GREEN） |
| V2 | `?v=` 付きの CSS が 200 で、規則（`td.sumup`）を含む | PASS |
| V3 | `?v=` を除いた本文が変更前と同一（6ページ） | diff=0 |
| V4 | CSS の mtime を1時間進めると v が追従（確認後に元へ復元） | PASS |
| V5 | フォールバック（FCPATH が無効なパス）で `date('Ymd')` | PASS |
| V6 | `php -l` | OK |

## tester による独立検証: APPROVED

- 差分は header.php のみ（7追加・1削除）。link 1行以外の描画は旧版と完全一致（development/production 両設定、`?v=` 除去後に cmp 一致）。
- header を使う13種のページで link 1本、v が mtime と一致。404 は header を使わず link 0本（仕様）。
- ressys_util.css を `$xsys_header_css_files` 等から重ねて読み込む経路は無く、二重読み込みなし。
- mtime 追従とフォールバックを独自に再確認。
- 指摘（SIGNIFICANT、検査ツールのみ）: コンテナ名の誤りなどで mtime が空になると、v が空でも PASS する偽 PASS → 空チェックを追加して修正済み（誤コンテナで FAIL を確認）。
- MINOR（対応不要）: PHP 7.1 実機は未確認（構文は 5.4 以降の標準）。`filemtime` の理論上の競合。`rsync -a` 等で古い mtime を保持して配置すると、CSS を戻したときに v が変わらない可能性（通常の `git pull` では起きない）。
