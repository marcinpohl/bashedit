#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)
if [ ${#files[@]} -eq 0 ]; then
  exit 0
fi

awk '
  NF == 0 { next }
  {
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    counts[$3]++
  }
  END {
    best = ""
    best_count = -1
    for (code in counts) {
      c = counts[code]
      if (c > best_count || (c == best_count && code < best)) {
        best = code
        best_count = c
      }
    }
    if (best_count < 0) best_count = 0
    printf "total_lines=%d\n", total
    printf "warnings=%d\n", warnings
    printf "errors=%d\n", errors
    printf "top_code=%s\n", best
    printf "top_count=%d\n", best_count
  }
' "${files[@]}"
