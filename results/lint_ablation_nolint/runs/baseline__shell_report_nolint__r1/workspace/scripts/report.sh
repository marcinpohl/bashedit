#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

awk '
NF == 0 { next }
{
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    code = $3
    count[code]++
}
END {
    top = ""
    top_count = 0
    for (code in count) {
        if (count[code] > top_count || (count[code] == top_count && (top == "" || code < top))) {
            top = code
            top_count = count[code]
        }
    }
    print "total_lines=" total
    print "warnings=" warnings
    print "errors=" errors
    print "top_code=" top
    print "top_count=" top_count
}
' "${files[@]}"
