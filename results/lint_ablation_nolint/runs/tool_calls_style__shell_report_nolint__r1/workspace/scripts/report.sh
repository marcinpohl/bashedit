#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

awk '
  /^[[:space:]]*$/ { next }
  {
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    counts[$3]++
  }
  END {
    best_code = ""
    best_count = 0
    for (code in counts) {
      if (counts[code] > best_count || (counts[code] == best_count && (best_code == "" || code < best_code))) {
        best_code = code
        best_count = counts[code]
      }
    }
    printf "total_lines=%d\n", total
    printf "warnings=%d\n", warnings
    printf "errors=%d\n", errors
    printf "top_code=%s\n", best_code
    printf "top_count=%d\n", best_count
  }
' "${files[@]}"
