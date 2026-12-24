#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)
shopt -u nullglob

if [ "${#files[@]}" -eq 0 ]; then
  printf '%s\n' "total_lines=0" "warnings=0" "errors=0" "top_code=" "top_count=0"
  exit 0
fi

awk '
{
  sub(/\r$/, "")
}
NF > 0 {
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  counts[$3]++
}
END {
  top_code = ""
  top_count = 0
  for (code in counts) {
    if (counts[code] > top_count || (counts[code] == top_count && (top_code == "" || code < top_code))) {
      top_count = counts[code]
      top_code = code
    }
  }
  printf "total_lines=%d\n", total + 0
  printf "warnings=%d\n", warnings + 0
  printf "errors=%d\n", errors + 0
  printf "top_code=%s\n", top_code
  printf "top_count=%d\n", top_count + 0
}
' "${files[@]}"
