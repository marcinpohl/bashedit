#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

LC_ALL=C awk '
BEGIN {
  total = 0
  warnings = 0
  errors = 0
}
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
  codes[$3]++
}
END {
  top_code = ""
  top_count = 0
  for (code in codes) {
    if (codes[code] > top_count || (codes[code] == top_count && (top_code == "" || code < top_code))) {
      top_code = code
      top_count = codes[code]
    }
  }
  print "total_lines=" total
  print "warnings=" warnings
  print "errors=" errors
  print "top_code=" top_code
  print "top_count=" top_count
}
' "${files[@]}" /dev/null
