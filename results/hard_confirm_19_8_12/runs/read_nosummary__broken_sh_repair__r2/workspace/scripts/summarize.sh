#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)
if [ "${#files[@]}" -eq 0 ]; then
  files=(/dev/null)
fi

LC_ALL=C awk '
NF == 0 { next }
{
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  counts[$3]++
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
}' "${files[@]}"
