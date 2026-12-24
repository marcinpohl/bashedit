#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if ((${#files[@]} == 0)); then
  printf 'total_lines=0\nwarnings=0\nerrors=0\ntop_code=\ntop_count=0\n'
  exit 0
fi

LC_ALL=C awk '
NF > 0 {
  total++
  if ($2 == "WARN") warn++
  if ($2 == "ERROR") err++
  counts[$3]++
}
END {
  top_code = ""
  top_count = 0
  for (code in counts) {
    if (counts[code] > top_count ||
        (counts[code] == top_count && (top_code == "" || code < top_code))) {
      top_code = code
      top_count = counts[code]
    }
  }
  printf "total_lines=%d\nwarnings=%d\nerrors=%d\ntop_code=%s\ntop_count=%d\n", \
    total + 0, warn + 0, err + 0, top_code, top_count
}
' "${files[@]}"
