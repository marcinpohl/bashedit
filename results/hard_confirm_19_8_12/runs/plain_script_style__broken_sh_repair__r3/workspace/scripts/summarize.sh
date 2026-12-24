#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)
awk '
  {
    if ($0 ~ /^[ \t]*$/) next
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    code = $3
    counts[code]++
  }
  END {
    best = ""
    best_count = 0
    for (c in counts) {
      if (counts[c] > best_count || (counts[c] == best_count && (best == "" || c < best))) {
        best = c
        best_count = counts[c]
      }
    }
    print "total_lines=" total + 0
    print "warnings=" warnings + 0
    print "errors=" errors + 0
    print "top_code=" best
    print "top_count=" best_count
  }
' "${files[@]}"
