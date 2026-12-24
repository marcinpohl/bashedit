#!/usr/bin/env bash
set -u

LC_ALL=C awk '
{
  if ($0 ~ /^[[:space:]]*$/) {
    next
  }
  total++
  if ($2 == "WARN") {
    warnings++
  }
  if ($2 == "ERROR") {
    errors++
  }
  code = $3
  counts[code]++
}
END {
  top_code = ""
  top_count = 0
  for (c in counts) {
    if (counts[c] > top_count || (counts[c] == top_count && (top_code == "" || c < top_code))) {
      top_count = counts[c]
      top_code = c
    }
  }
  printf "total_lines=%d\n", total + 0
  printf "warnings=%d\n", warnings + 0
  printf "errors=%d\n", errors + 0
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count
}
' data/*.log
