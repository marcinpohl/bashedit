#!/usr/bin/env bash
set -u

awk '
NF == 0 { next }
{
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  counts[$3]++
}
END {
  top_code = ""
  top_count = -1
  for (code in counts) {
    count = counts[code]
    if (count > top_count || (count == top_count && (top_code == "" || code < top_code))) {
      top_code = code
      top_count = count
    }
  }
  if (top_count < 0) {
    top_code = ""
    top_count = 0
  }
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count
}
' data/*.log
