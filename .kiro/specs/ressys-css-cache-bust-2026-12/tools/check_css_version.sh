#!/bin/bash
# ressys_util.css のバージョン付与(?v=<mtime>)の検査。usage: check_css_version.sh BASE_URL CONTAINER CSS_PATH_IN_CONTAINER
B=${1:-http://localhost:8082}; C=${2:-ressys_verify}; P=${3:-/var/www/html/ajocc_xsys/public/assets/css/ressys_util.css}
fail=0; mt=$(docker exec $C stat -c %Y $P 2>/dev/null)
[ -n "$mt" ] || { echo "FAIL: コンテナ内CSSの mtime を取得できない(C=$C)"; exit 1; }
for u in point_series/504 point_series/90 ajocc_ranking/11/0/C1 point_series ajocc_ranking meet racers ""; do
  h=$(curl -s "$B/$u" | grep -o 'href="[^"]*ressys_util.css[^"]*"')
  v=$(echo "$h" | sed -n 's/.*ressys_util.css?v=\([0-9]*\)".*/\1/p')
  n=$(echo "$h" | grep -c .)
  if [ "$n" = 1 ] && [ -n "$v" ] && [ "$v" = "$mt" ]; then echo "PASS /$u v=$v"; else echo "FAIL /$u link='$h' (期待 v=$mt, 本数=$n)"; fail=1; fi
done
code=$(curl -s -o /dev/null -w '%{http_code}' "$B/assets/css/ressys_util.css?v=$mt"); rule=$(curl -s "$B/assets/css/ressys_util.css?v=$mt" | grep -c 'td.sumup')
[ "$code" = 200 ] && [ "$rule" -ge 1 ] && echo "PASS css 200 + 規則あり" || { echo "FAIL css code=$code rule=$rule"; fail=1; }
exit $fail
