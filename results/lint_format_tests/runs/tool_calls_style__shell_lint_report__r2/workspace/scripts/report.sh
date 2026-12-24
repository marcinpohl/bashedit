#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

awk '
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
        if (counts[code] > top_count || (counts[code] == top_count && (top_code == "" || code < top_code))) {
            top_count = counts[code]
            top_code = code
        }
    }
    printf "total_lines=%d\nwarnings=%d\nerrors=%d\ntop_code=%s\ntop_count=%d\n", total, warnings, errors, top_code, top_count
}
' "${files[@]}"
