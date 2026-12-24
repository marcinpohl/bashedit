#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if ((${#files[@]} == 0)); then
  printf '%s\n' \
    'total_lines=0' \
    'warnings=0' \
    'errors=0' \
    'top_code=' \
    'top_count=0'
  exit 0
fi

awk '
{
  if (NF == 0) {
    next
  }
  total++
  level = $2
  code = $3
  if (level == "WARN") {
    warnings++
  }
  if (level == "ERROR") {
    errors++
  }
  counts[code]++
}
END {
  top_count = -1
  top_code = ""
  for (code in counts) {
    if (counts[code] > top_count || (counts[code] == top_count && code < top_code)) {
      top_count = counts[code]
      top_code = code
    }
  }
  if (top_count < 0) {
    top_count = 0
  }
  printf "total_lines=%d\n", total + 0
  printf "warnings=%d\n", warnings + 0
  printf "errors=%d\n", errors + 0
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count
}
' "${files[@]}"
