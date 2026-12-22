# 公開サイトのヘッダーメニュー

## 構成（どこを直せるか）

| 対象 | data.cyclocross.jp（ressys） | www.cyclocross.jp（MovableType） |
|---|---|---|
| メニューの HTML | `application/views/templates/header.php` | 外部に依頼 |
| `js/cmn2018.js`・`css/base.css` | www が配信するものを読み込む | 同じファイル。外部に依頼 |
| `assets/css/ressys_util.css` | 読み込む | 読み込まない |

- `cmn2018.js`・`base.css` の変更は両サイトに影響する。ressys だけの変更は `header.php` と `ressys_util.css` に置く。
- メニュー項目を変えたら、www 側にも同じ変更の依頼が必要。

## 項目を足す・減らすときの確認

- スマホ幅（375px）で**メニューを開いて**、サブメニューが下の項目（RESULTS）に重ならないことを確認する。ページの表示確認だけでは足りない。
- 理由: サブメニューの下余白（`li.rankings.subOpen_sp` の `padding-bottom`）は固定値で、段数（3項目で1段）が増えると自動では広がらない。2026-12-22 に項目を1つ足して、RESULTS が押せなくなった。

## サブメニューのリンク

- 全項目で、閉じる動きが終わってから移動する（`header.php`）。一部の項目だけ遅らせない。
- 理由: すぐ移動すると、閉じる動きの見え方が移動先の応答の速さで変わる。
