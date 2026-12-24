#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

if [ ${#files[@]} -eq 0 ]; then
  printf 'total_lines=0\nwarnings=0\nerrors=0\ntop_code=\ntop_count=0\n'
  exit 0
fi

awk '
{
  line = $0
  sub(/^[ \t\r]+/, "", line)
  if (line == "") next
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  counts[$3]++
}
END {
  best = ""
  bestn = 0
  for (c in counts) {
    n = counts[c]
    if (n > bestn || (n == bestn && (best == "" || c < best))) {
      best = c
      bestn = n
    }
  }
  printf "total_lines=%d\n", total
  printf "warnings=%d\n", warnings
  printf "errors=%d\n", errors
  printf "top_code=%s\n", best
  printf "top_count=%d\n", bestn
}
' "${files[@]}"
