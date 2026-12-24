#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)
if ((${#files[@]} == 0)); then
  files=(/dev/null)
fi

awk '
NF == 0 { next }
{
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  code = $3
  counts[code]++
}
END {
  best_code = ""
  best_count = 0
  for (code in counts) {
    count = counts[code]
    if (count > best_count || (count == best_count && code < best_code)) {
      best_count = count
      best_code = code
    }
  }
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", best_code
  printf "top_count=%d\n", best_count
}
' "${files[@]}"
