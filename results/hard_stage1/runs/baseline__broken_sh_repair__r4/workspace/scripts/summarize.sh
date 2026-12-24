#!/usr/bin/env bash
set -u

awk '
NF == 0 { next }
{
  total++
  if ($2 == "WARN") warnings++
  if ($2 == "ERROR") errors++
  counts[$3]++
  if (!($3 in seen)) {
    seen[$3] = 1
    codes[++ncodes] = $3
  }
}
END {
  top_code = ""
  top_count = 0
  for (i = 1; i <= ncodes; i++) {
    code = codes[i]
    c = counts[code]
    if (c > top_count || (c == top_count && (top_code == "" || code < top_code))) {
      top_count = c
      top_code = code
    }
  }
  printf "total_lines=%d\nwarnings=%d\nerrors=%d\ntop_code=%s\ntop_count=%d\n",
    total + 0, warnings + 0, errors + 0, top_code, top_count + 0
}
' data/*.log
