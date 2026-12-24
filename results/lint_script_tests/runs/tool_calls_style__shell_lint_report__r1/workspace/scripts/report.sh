#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if ((${#files[@]} == 0)); then
  files=(/dev/null)
fi

awk '
{
  line = $0
  sub(/^[[:space:]]+/, "", line)
  sub(/[[:space:]]+$/, "", line)
  if (line == "") next

  $0 = line
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  if (NF >= 3) counts[$3]++
}
END {
  top_code = ""
  top_count = 0
  for (code in counts) {
    count = counts[code]
    if (count > top_count || (count == top_count && (top_code == "" || code < top_code))) {
      top_code = code
      top_count = count
    }
  }

  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count
}
' "${files[@]}"
