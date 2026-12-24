#!/usr/bin/env bash
set -u

awk '
{
  if (NF == 0) next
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
    c = counts[code]
    if (c > top_count || (c == top_count && (top_code == "" || code < top_code))) {
      top_count = c
      top_code = code
    }
  }
  print "total_lines=" total
  print "warnings=" warnings
  print "errors=" errors
  print "top_code=" top_code
  print "top_count=" top_count
}
' data/*.log
