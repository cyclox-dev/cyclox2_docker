#!/usr/bin/env python3
"""U23選手のみ表示（ressys-u23-filter-2026-12）の HTML 検査。

  snapshot <base_url> <out_dir>               公開ポイントシリーズ全ページの HTML を保存する
  check    <base_url> <ids>                   T2: 有効シリーズ（カンマ区切り）の抽出ツールと u23_racer を検査する
  absent   <base_url> <ids>                   T5: 指定シリーズに抽出ツールと u23_racer が無いことを検査する
  diff     <before_dir> <after_dir> <ids>     T3/T4: 変更前後の HTML を比較する（ids は有効シリーズ）

ページ一覧は /point_series と /point_series/index/before のリンクから集める。
"""
import html
import re
import sys
import urllib.request
from pathlib import Path

TOOL_RE = re.compile(
    r'\n?[ \t]*<div class="u23_filter_tool" id="u23_filter_tool" hidden>.*?</script>\n', re.S)
ROW_RE = re.compile(r'<tbody class="ranking_data">(.*?)</tbody>', re.S)
TR_RE = re.compile(r'<tr( class="u23_racer")?>\s*<td>(.*?)</td>\s*<td><a [^>]*>(.*?)</a></td>', re.S)
CSS_V_RE = re.compile(r'ressys_util\.css\?v=\d+')
HOST_RE = re.compile(r'//localhost:\d+/')  # base_url は比較用コンテナのポートを含む


def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode("utf-8")


def series_ids(base):
    ids = set()
    for path in ("/point_series", "/point_series/index/before"):
        ids.update(int(x) for x in re.findall(r'point_series/(\d+)', fetch(base + path)))
    return sorted(ids)


def rows(page):
    m = ROW_RE.search(page)
    if not m:
        return []
    return [(bool(c), html.unescape(rank).strip(), html.unescape(name).strip())
            for c, rank, name in TR_RE.findall(m.group(1))]


def normalize(page):
    return HOST_RE.sub("//localhost:PORT/", CSS_V_RE.sub("ressys_util.css?v=X", page))


def strip_tool(page):
    return TOOL_RE.sub("\n", page, count=1).replace('<tr class="u23_racer">', "<tr>")


def cmd_snapshot(base, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ids = series_ids(base)
    for i in ids:
        (out / f"{i}.html").write_text(fetch(f"{base}/point_series/{i}"), encoding="utf-8")
    print(f"saved {len(ids)} pages to {out}")


def cmd_check(base, ids):
    fails = 0
    for i in ids:
        page = fetch(f"{base}/point_series/{i}")
        rs = rows(page)
        star = [r for r in rs if r[2].endswith("*")]
        marked = [r for r in rs if r[0]]
        problems = []
        if page.count('id="u23_filter_tool"') != 1:
            problems.append("抽出ツールが1つでない")
        if '<div class="u23_filter_tool" id="u23_filter_tool" hidden>' not in page:
            problems.append("抽出ツールに hidden が無い")
        if page.count('id="u23_filter_btn"') != 1 or 'aria-pressed="false"' not in page:
            problems.append("ボタン（aria-pressed=false）が無い")
        if not star:
            problems.append("U23選手行が0行（検査対象として不適）")
        if [r for r in marked if not r[2].endswith("*")]:
            problems.append("* で終わらない行に u23_racer がある")
        if [r for r in star if not r[0]]:
            problems.append("* で終わる行に u23_racer が無い")
        m = re.search(r'（(\d+)名）', page)
        if not m or int(m.group(1)) != len(star):
            problems.append(f"注記の人数 {m.group(1) if m else None} != * 行数 {len(star)}")
        if '<p class="u23_filter_notice" hidden>' not in page:
            problems.append("注記に hidden が無い（CSS が無いと常に表示される）")
        if "U23 の独自ランキングではありません" not in page:
            problems.append("独自ランキングではない旨の注記が無い")
        status = "OK" if not problems else "FAIL"
        fails += bool(problems)
        print(f"T2 {i}: {status} rows={len(rs)} star={len(star)} marked={len(marked)} {' / '.join(problems)}")
    return fails


def cmd_absent(base, ids):
    fails = 0
    for i in ids:
        page = fetch(f"{base}/point_series/{i}")
        bad = ('u23_filter_tool' in page) or ('u23_racer' in page)
        fails += bad
        print(f"T5 {i}: {'FAIL' if bad else 'OK'} star={sum(1 for r in rows(page) if r[2].endswith('*'))}")
    return fails


def cmd_diff(before, after, ids):
    before, after = Path(before), Path(after)
    files = sorted(p.name for p in before.glob("*.html"))
    missing = sorted(set(files) ^ {p.name for p in after.glob("*.html")})
    fails = len(missing)
    if missing:
        print("ファイルの過不足:", missing)
    t3 = t4 = 0
    for name in files:
        if not (after / name).exists():
            continue
        sid = int(name.split(".")[0])
        b = normalize((before / name).read_text(encoding="utf-8"))
        a = normalize((after / name).read_text(encoding="utf-8"))
        if sid in ids:
            t4 += 1
            ok = strip_tool(a) == b
            print(f"T4 {sid}: {'OK' if ok else 'FAIL'}")
        else:
            t3 += 1
            ok = a == b
            if not ok:
                print(f"T3 {sid}: FAIL")
        fails += not ok
    print(f"T3 無効シリーズ {t3} 件 / T4 有効シリーズ {t4} 件 / FAIL={fails}")
    return fails


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    ids = lambda s: [int(x) for x in s.split(",") if x]
    if cmd == "snapshot":
        cmd_snapshot(*args)
        return 0
    if cmd == "check":
        return cmd_check(args[0], ids(args[1]))
    if cmd == "absent":
        return cmd_absent(args[0], ids(args[1]))
    if cmd == "diff":
        return cmd_diff(args[0], args[1], ids(args[2]))
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
