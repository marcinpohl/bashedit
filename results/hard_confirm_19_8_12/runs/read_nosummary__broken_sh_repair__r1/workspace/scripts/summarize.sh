#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if [ "${#files[@]}" -eq 0 ]; then
  printf 'total_lines=0\nwarnings=0\nerrors=0\ntop_code=\ntop_count=0\n'
  exit 0
fi

awk '
NF > 0 {
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  counts[$3]++
}
END {
  top_code = ""
  top_count = 0
  for (code in counts) {
    count = counts[code]
    if (count > top_count || (count == top_count && (top_code == "" || code < top_code))) {
      top_code = code
      top_count = count
    }
  }
  printf "total_lines=%d\nwarnings=%d\nerrors=%d\ntop_code=%s\ntop_count=%d\n", total, warnings, errors, top_code, top_count
}
' "${files[@]}"
