#!/usr/bin/env bash
shopt -s nullglob
files=(data/*.log)
awk '
{
    if ($0 ~ /^[[:space:]]*$/) next
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    counts[$3]++
}
END {
    top = ""
    top_count = 0
    for (code in counts) {
        if (counts[code] > top_count || (counts[code] == top_count && (top == "" || code < top))) {
            top = code
            top_count = counts[code]
        }
    }
    print "total_lines=" total + 0
    print "warnings=" warnings + 0
    print "errors=" errors + 0
    print "top_code=" top
    print "top_count=" top_count + 0
}
' "${files[@]}"
