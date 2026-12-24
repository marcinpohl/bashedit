#!/usr/bin/env bash

set -euo pipefail

shopt -s nullglob
files=(data/*.log)

awk '
NF == 0 { next }
{
  total++
  if ($2 == "WARN") warnings++
  else if ($2 == "ERROR") errors++
  counts[$3]++
}
END {
  top = ""
  top_count = 0
  for (code in counts) {
    if (counts[code] > top_count ||
        (counts[code] == top_count && (top == "" || code < top))) {
      top = code
      top_count = counts[code]
    }
  }
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", top
  printf "top_count=%d\n", top_count
}' "${files[@]}" < /dev/null
