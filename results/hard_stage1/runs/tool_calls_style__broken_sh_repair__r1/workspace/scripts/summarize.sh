#!/usr/bin/env bash
set -u

LC_ALL=C awk '
  NF == 0 { next }
  {
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    counts[$3]++
  }
  END {
    top_code = ""
    top_count = 0
    for (code in counts) {
      if (counts[code] > top_count ||
          (counts[code] == top_count && (top_code == "" || code < top_code))) {
        top_code = code
        top_count = counts[code]
      }
    }
    print "total_lines=" total
    print "warnings=" warnings
    print "errors=" errors
    print "top_code=" top_code
    print "top_count=" top_count
  }
' data/*.log
