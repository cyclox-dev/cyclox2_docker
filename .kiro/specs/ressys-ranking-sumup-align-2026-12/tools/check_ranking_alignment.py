#!/usr/bin/env python3
"""ressys ランキング表の集計列 class 検査（T1/T2）と、前後比較用スナップショット（T4/T5）。

使い方:
  check_ranking_alignment.py check    BASE_URL         # T1/T2: 全ランキングページの td class を検査
  check_ranking_alignment.py snapshot BASE_URL OUT_DIR # T4/T5: HTML を保存
  check_ranking_alignment.py diff     DIR_BEFORE DIR_AFTER  # T4/T5: td の sumup/race class を除いた差分を比較
集計列数 k は <th> から独立に推定する（th[3:3+k] == th[-k:] となる最大 k。td の class には依存しない）。
"""
import sys, re, os, urllib.request
from html.parser import HTMLParser
from collections import Counter

def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode('utf-8', 'replace')

class T(HTMLParser):
    def __init__(s):
        super().__init__(); s.on = False; s.row = None; s.ths = []; s.rows = []; s.intd = False
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == 'table' and a.get('id') == 'jcx_ranking_table': s.on = True
        if not s.on: return
        if tag == 'tr': s.row = {'th': [], 'td': []}
        if tag == 'th': s.cur = ''; s.kind = 'th'
        if tag == 'td': s.cur = ''; s.kind = 'td'; s.cls = a.get('class', '')
    def handle_data(s, d):
        if s.on and getattr(s, 'kind', None): s.cur += d
    def handle_endtag(s, tag):
        if not s.on: return
        if tag == 'table': s.on = False
        if tag in ('th', 'td') and s.row is not None and getattr(s, 'kind', None) == tag:
            if tag == 'th': s.row['th'].append(s.cur.strip())
            else: s.row['td'].append((s.cur.strip(), s.cls.split()))
            s.kind = None
        if tag == 'tr' and s.row is not None:
            if s.row['th']: s.ths = s.row['th']
            elif s.row['td']: s.rows.append(s.row['td'])
            s.row = None

def est_k(th):
    n = len(th)
    for k in range((n - 3) // 2, -1, -1):
        if k == 0 or th[3:3 + k] == th[n - k:]: return k
    return 0

def check_page(html):
    p = T(); p.feed(html)
    if not p.ths or not p.rows: return None, []
    n = len(p.ths); k = est_k(p.ths); races = n - 3 - 2 * k; errs = []
    for ri, row in enumerate(p.rows):
        if len(row) != n: errs.append(f'row{ri}: cells={len(row)} th={n}'); continue
        for i, (_, cls) in enumerate(row):
            if i < 3: exp = None
            elif i < 3 + k: exp = 'sumup_head'
            elif i < 3 + k + races: exp = 'race'
            else: exp = 'sumup_tail'
            if exp is None:
                if 'sumup' in cls or 'race' in cls: errs.append(f'row{ri} col{i}: 余計なclass {cls}')
            elif exp == 'race':
                if cls != ['race'] and 'race' not in cls: errs.append(f'row{ri} col{i}: race 無し {cls}')
                if 'sumup' in cls: errs.append(f'row{ri} col{i}: race に sumup {cls}')
            else:
                if 'sumup' not in cls or exp not in cls: errs.append(f'row{ri} col{i}: {exp} 無し {cls}')
        if len(errs) > 5: break
    return (k, races, len(p.rows)), errs

def urls(base):
    u = [f'{base}/point_series/{m}' for m in sorted(set(int(x) for x in re.findall(r'point_series/(\d+)', get(base + '/point_series'))))]
    u += sorted(set(re.findall(r'href="(%s/ajocc_ranking/\d+/\d+/\w+)"' % re.escape(base), get(base + '/ajocc_ranking'))))
    return u

def strip(html): return re.sub(r'(<td[^>]*?) class="(?:sumup[^"]*|race)"', r'\1', html)

def main():
    m = sys.argv[1]
    if m == 'check':
        base = sys.argv[2]; dist = Counter(); bad = 0; pages = 0; ks = {}
        for u in urls(base):
            try: info, errs = check_page(get(u))
            except Exception as e: print('ERR', u, e); continue
            if info is None: continue
            pages += 1; dist[info[0]] += 1; ks.setdefault(info[0], u)
            if errs: bad += 1; print('FAIL', u, 'k=%d' % info[0], errs[:2])
        print('pages=%d  集計列数別=%s  例=%s  FAIL=%d' % (pages, dict(sorted(dist.items())), {k: v.split(base)[1] for k, v in sorted(ks.items())}, bad))
        sys.exit(1 if bad or pages == 0 else 0)
    if m == 'snapshot':
        base, out = sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
        extra = [f'{base}/point_series', f'{base}/ajocc_ranking', f'{base}/']
        for u in urls(base) + extra:
            open(os.path.join(out, re.sub(r'\W+', '_', u.split(base)[1]) or 'root'), 'w', encoding='utf-8').write(get(u))
        print('saved', len(os.listdir(out)))
    if m == 'diff':
        a, b = sys.argv[2], sys.argv[3]; d = 0
        for f in sorted(os.listdir(a)):
            x = open(os.path.join(a, f), encoding='utf-8').read(); y = strip(open(os.path.join(b, f), encoding='utf-8').read())
            if x != y: d += 1; print('DIFF', f)
        print('files=%d diff=%d' % (len(os.listdir(a)), d)); sys.exit(1 if d else 0)
main()
