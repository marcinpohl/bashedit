#!/usr/bin/env bash
set -u
shopt -s nullglob

files=(data/*.log)
if [ "${#files[@]}" -eq 0 ]; then
  printf '%s\n' \
    'total_lines=0' \
    'warnings=0' \
    'errors=0' \
    'top_code=' \
    'top_count=0'
  exit 0
fi

awk '
NF == 0 { next }
{
  total++
  level = $2
  code = $3
  if (level == "WARN") warnings++
  if (level == "ERROR") errors++
  counts[code]++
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
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count
}
' "${files[@]}"
