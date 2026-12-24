#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

awk '
NF == 0 { next }
{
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
  for (code in counts) {
    count = counts[code]
    if (top_count == 0 || count > top_count || (count == top_count && code < top_code)) {
      top_code = code
      top_count = count
    }
  }
  print "total_lines=" total + 0
  print "warnings=" warnings + 0
  print "errors=" errors + 0
  print "top_code=" top_code
  print "top_count=" top_count
}
' "${files[@]}" /dev/null

