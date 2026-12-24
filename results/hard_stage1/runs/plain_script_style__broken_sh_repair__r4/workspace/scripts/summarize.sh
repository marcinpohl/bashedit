#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

if [ ${#files[@]} -eq 0 ]; then
  printf 'total_lines=0\nwarnings=0\nerrors=0\ntop_code=\ntop_count=0\n'
  exit 0
fi

awk '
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
    c = counts[code]
    if (c > top_count || (c == top_count && (top_code == "" || code < top_code))) {
      top_count = c
      top_code = code
    }
  }
  print "total_lines=" (total + 0)
  print "warnings=" (warnings + 0)
  print "errors=" (errors + 0)
  print "top_code=" top_code
  print "top_count=" top_count
}
' "${files[@]}"
