#!/usr/bin/env bash
set -u

awk '
  /^[[:space:]]*$/ { next }
  {
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    code = $3
    counts[code]++
  }
  END {
    top_code = ""
    top_count = 0
    for (code in counts) {
      if (counts[code] > top_count ||
          (counts[code] == top_count && (top_code == "" || code < top_code))) {
        top_count = counts[code]
        top_code = code
      }
    }
    printf "total_lines=%d\n", total
    printf "warnings=%d\n", warnings
    printf "errors=%d\n", errors
    printf "top_code=%s\n", top_code
    printf "top_count=%d\n", top_count
  }
' data/*.log
