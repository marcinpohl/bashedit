#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)
if ((${#files[@]} == 0)); then
  files=(/dev/null)
fi

LC_ALL=C awk '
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
  counts[$3]++
}
END {
  top_code = ""
  top_count = 0
  for (code in counts) {
    count = counts[code]
    if (count > top_count || (count == top_count && (top_code == "" || code < top_code))) {
      top_code = code
      top_count = count
    }
  }
  print "total_lines=" total
  print "warnings=" warnings + 0
  print "errors=" errors + 0
  print "top_code=" top_code
  print "top_count=" top_count
}
' "${files[@]}"
