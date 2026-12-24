#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

if [ "${#files[@]}" -eq 0 ]; then
  printf '%s\n' \
    "total_lines=0" \
    "warnings=0" \
    "errors=0" \
    "top_code=" \
    "top_count=0"
  exit 0
fi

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
  for (c in counts) {
    n = counts[c]
    if (n > top_count || (n == top_count && (top_code == "" || c < top_code))) {
      top_count = n
      top_code = c
    }
  }
  printf "total_lines=%d\nwarnings=%d\nerrors=%d\ntop_code=%s\ntop_count=%d\n", total, warnings, errors, top_code, top_count
}
' "${files[@]}"
