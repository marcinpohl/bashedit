#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

LC_ALL=C awk '
{
  if ($0 ~ /^[[:space:]]*$/) next
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  count[$3]++
}
END {
  top_code = ""
  top_count = 0
  for (code in count) {
    if (count[code] > top_count || (count[code] == top_count && (top_code == "" || code < top_code))) {
      top_code = code
      top_count = count[code]
    }
  }
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count
}
' "${files[@]}"
