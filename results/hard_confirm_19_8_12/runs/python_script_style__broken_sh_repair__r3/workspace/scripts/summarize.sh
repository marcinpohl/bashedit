#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

awk '
/^[[:space:]]*$/ { next }
{
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  count[$3]++
}
END {
  top_code = ""
  top_count = 0
  for (code in count) {
    if (count[code] > top_count || (count[code] == top_count && code < top_code)) {
      top_code = code
      top_count = count[code]
    }
  }
  print "total_lines=" total + 0
  print "warnings=" warnings + 0
  print "errors=" errors + 0
  print "top_code=" top_code
  print "top_count=" top_count
}
' "${files[@]}"
