#!/usr/bin/env bash
set -u

shopt -s nullglob

awk '
{
  line = $0
  sub(/^[ \t\r]+/, "", line)
  sub(/[ \t\r]+$/, "", line)
  if (line == "") next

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
  for (c in counts) {
    if (counts[c] > top_count || (counts[c] == top_count && (top_code == "" || c < top_code))) {
      top_count = counts[c]
      top_code = c
    }
  }
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count
}
' data/*.log
