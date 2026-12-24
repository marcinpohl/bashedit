#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

if [ ${#files[@]} -eq 0 ]; then
  printf 'total_lines=0\nwarnings=0\nerrors=0\ntop_code=\ntop_count=0\n'
  exit 0
fi

LC_ALL=C awk '
  /^[[:space:]]*$/ { next }
  {
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    if ($3 != "") counts[$3]++
  }
  END {
    top_code = ""
    top_count = 0
    for (code in counts) {
      c = counts[code]
      if (c > top_count || (c == top_count && (top_code == "" || code < top_code))) {
        top_count = c
        top_code = code
      }
    }
    printf "total_lines=%d\n", total
    printf "warnings=%d\n", warnings
    printf "errors=%d\n", errors
    printf "top_code=%s\n", top_code
    printf "top_count=%d\n", top_count
  }
' "${files[@]}"
