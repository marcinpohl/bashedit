#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

awk '
{
  sub(/\r$/, "")
  if ($0 ~ /^[ \t]*$/) next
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
  print "total_lines=" total
  print "warnings=" warnings + 0
  print "errors=" errors + 0
  print "top_code=" top_code
  print "top_count=" top_count
}
' "${files[@]}"
