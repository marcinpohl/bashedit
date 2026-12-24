#!/usr/bin/env bash
set -u
export LC_ALL=C

awk '
  /^[[:space:]]*$/ { next }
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
      c = counts[code]
      if (c > top_count || (c == top_count && (top_code == "" || code < top_code))) {
        top_count = c
        top_code = code
      }
    }
    printf "total_lines=%d\nwarnings=%d\nerrors=%d\ntop_code=%s\ntop_count=%d\n", total, warnings, errors, top_code, top_count
  }
' data/*.log
