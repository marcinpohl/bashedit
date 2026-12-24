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
    if (counts[code] > top_count || (counts[code] == top_count && (top_code == "" || code < top_code))) {
      top_count = counts[code]
      top_code = code
    }
  }
  print "total_lines=" total
  print "warnings=" warnings + 0
  print "errors=" errors + 0
  print "top_code=" top_code
  print "top_count=" top_count
}
' "${files[@]}"
