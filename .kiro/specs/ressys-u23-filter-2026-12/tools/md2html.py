#!/usr/bin/env python3
"""一次成果物(md)から二次成果物(html)を一方向に生成する簡易コンバーター。

使い方: python3 md2html.py <spec_dir> <out_dir>
対応: 見出し / 段落 / 箇条書き(入れ子・チェックボックス) / 表 / コードブロック / 引用 / `code` / **bold**
"""
import html
import re
import sys
from pathlib import Path

DOCS = [("requirements.md", "requirements.html", "要件"),
        ("design.md", "design.html", "設計"),
        ("tasks.md", "tasks.html", "タスク")]

CSS = """
:root{--bg:#f6f7f9;--surface:#fff;--ink:#1c2430;--muted:#5b6675;--line:#dde2e9;--accent:#1f5fae;--code:#eef1f5;
--font-body:"Noto Sans JP","Hiragino Sans","Yu Gothic",system-ui,sans-serif;--font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#12161c;--surface:#1a2029;--ink:#e6eaf0;--muted:#9aa5b4;--line:#2c3440;--accent:#7fb2ee;--code:#232b36;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--font-body);line-height:1.75;font-size:16px}
main{max-width:920px;margin:0 auto;padding:28px 16px 64px}
nav{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:20px}
nav a{padding:4px 12px;border:1px solid var(--line);border-radius:999px;color:var(--accent);text-decoration:none;font-size:.9rem;background:var(--surface)}
nav a.cur{background:var(--accent);color:var(--surface);border-color:var(--accent)}
.src{color:var(--muted);font-size:.85rem;margin:0 0 16px}
h1{font-size:1.55rem;line-height:1.35;margin:0 0 12px;text-wrap:balance}
h2{font-size:1.2rem;margin:28px 0 10px;padding-bottom:4px;border-bottom:1px solid var(--line)}
h3{font-size:1.05rem;margin:20px 0 8px}
section.card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:18px 22px}
code{font-family:var(--font-mono);font-size:.86em;background:var(--code);border-radius:4px;padding:1px 5px}
pre{background:var(--code);border-radius:8px;padding:12px 14px;overflow-x:auto;font-size:.85rem;line-height:1.55}
pre code{background:none;padding:0}
table{border-collapse:collapse;width:100%;margin:8px 0 14px;font-size:.92rem;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}
th{background:var(--code)}
blockquote{margin:8px 0;padding:6px 14px;border-left:4px solid var(--accent);color:var(--muted)}
ul{padding-left:1.4em;margin:6px 0}
li.task{list-style:none;margin-left:-1.2em}
.box{display:inline-block;width:1em;text-align:center;color:var(--muted)}
.box.done{color:#1b7a43}
"""


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", lambda m: "<code>" + m.group(1) + "</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s


def convert(md):
    lines = md.split("\n")
    out = []
    i = 0
    list_stack = []  # indent levels

    def close_lists(to=-1):
        while list_stack and list_stack[-1] > to:
            list_stack.pop()
            out.append("</li></ul>")

    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            close_lists()
            buf = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(html.escape(lines[i], quote=False))
                i += 1
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            i += 1
            continue
        m = re.match(r"^(#{1,4}) (.*)$", line)
        if m:
            close_lists()
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
            i += 1
            continue
        if line.startswith("|"):
            close_lists()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells(rows[0])) + "</tr></thead><tbody>")
            for r in rows[2:]:
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(r)) + "</tr>")
            out.append("</tbody></table>")
            continue
        if line.startswith(">"):
            close_lists()
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(inline(lines[i].lstrip(">").strip()))
                i += 1
            out.append("<blockquote>" + "<br>".join(b for b in buf if b) + "</blockquote>")
            continue
        m = re.match(r"^(\s*)- (.*)$", line)
        if m:
            indent = len(m.group(1))
            text = m.group(2)
            if not list_stack or indent > list_stack[-1]:
                out.append("<ul>")
                list_stack.append(indent)
            else:
                close_lists(indent)
                out.append("</li>")
            cm = re.match(r"^\[([ x])\] (.*)$", text)
            if cm:
                done = cm.group(1) == "x"
                box = '<span class="box done">☑</span>' if done else '<span class="box">☐</span>'
                out.append(f'<li class="task">{box} {inline(cm.group(2))}')
            else:
                out.append(f"<li>{inline(text)}")
            i += 1
            continue
        if not line.strip():
            close_lists()
            i += 1
            continue
        close_lists()
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||>|```|\s*- )", lines[i]):
            buf.append(inline(lines[i]))
            i += 1
        out.append("<p>" + "<br>".join(buf) + "</p>")
    close_lists()
    return "\n".join(out)


def main():
    spec_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    spec_id = spec_dir.name
    for src, dst, label in DOCS:
        md = (spec_dir / src).read_text(encoding="utf-8")
        title = re.search(r"^# (.*)$", md, re.M).group(1)
        nav = "".join(
            '<a href="%s"%s>%s</a>' % (d, ' class="cur"' if d == dst else '', l) for _, d, l in DOCS)
        page = f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style>
</head>
<body>
<main>
<nav>{nav}</nav>
<p class="src">一次成果物 <code>.kiro/specs/{spec_id}/{src}</code> から自動生成（手編集しない）</p>
<section class="card">
{convert(md)}
</section>
</main>
</body>
</html>
"""
        (out_dir / dst).write_text(page, encoding="utf-8")
        print("wrote", out_dir / dst)

    # 3文書をまとめた1ページ（アーティファクト提示用）
    anchors = {"requirements.md": "requirements", "design.md": "design", "tasks.md": "tasks"}
    nav = "".join(f'<a href="#{anchors[s]}">{l}</a>' for s, _, l in DOCS)
    body = "\n".join(
        f'<section class="card" id="{anchors[s]}" style="margin-bottom:24px">\n'
        f'<p class="src">一次成果物 <code>.kiro/specs/{spec_id}/{s}</code> から自動生成（手編集しない）</p>\n'
        f'{convert((spec_dir / s).read_text(encoding="utf-8"))}\n</section>'
        for s, _, _ in DOCS)
    page = f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>U23選手のみ表示 spec</title>
<meta name="claude:search" content="ランキングページにU23選手だけを抜き出して表示する切替ツールを足す改修の、要件・設計・タスクを1ページにまとめたレビュー用の仕様書。上部のリンクで各文書へ移動でき、表と箇条書きで受け入れ基準や変更ファイルを読める。仕様書、設計レビュー資料とも呼べる。">
<style>{CSS}</style>
</head>
<body>
<main>
<nav>{nav}</nav>
{body}
</main>
</body>
</html>
"""
    (out_dir / "spec.html").write_text(page, encoding="utf-8")
    print("wrote", out_dir / "spec.html")


if __name__ == "__main__":
    main()
