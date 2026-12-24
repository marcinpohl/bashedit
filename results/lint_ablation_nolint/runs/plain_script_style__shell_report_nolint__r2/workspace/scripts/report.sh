#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

awk '
{
    if ($0 ~ /^[[:space:]]*$/) next
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    code = $3
    counts[code]++
}
END {
    top_code = ""
    top_count = 0
    for (c in counts) {
        n = counts[c]
        if (n > top_count || (n == top_count && (top_code == "" || c < top_code))) {
            top_code = c
            top_count = n
        }
    }
    print "total_lines=" total + 0
    print "warnings=" warnings + 0
    print "errors=" errors + 0
    print "top_code=" top_code
    print "top_count=" top_count + 0
}
' "${files[@]}"
