#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)
if [ ${#files[@]} -eq 0 ]; then
  files=(/dev/null)
fi

LC_ALL=C awk '
/^[[:space:]]*$/ { next }
{
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  counts[$3]++
}
END {
  top = ""
  max = 0
  for (code in counts) {
    n = counts[code]
    if (n > max || (n == max && (top == "" || code < top))) {
      max = n
      top = code
    }
  }
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", top
  printf "top_count=%d\n", max
}' "${files[@]}"
