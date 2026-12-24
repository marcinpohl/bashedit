#!/usr/bin/env bash
set -euo pipefail

for f in data/*.log; do
  [ -e "$f" ] || continue
  awk 'NF > 0 { print $2, $3 }' "$f"
done | awk '
{
  total++
  if ($1 == "WARN") warnings++
  if ($1 == "ERROR") errors++
  counts[$2]++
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
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings + 0
  printf "errors=%d\n", errors + 0
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count
}'
