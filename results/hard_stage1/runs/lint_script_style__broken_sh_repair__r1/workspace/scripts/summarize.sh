#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

awk '
{
    if (NF == 0) {
        next
    }
    total++
    level = $2
    code = $3
    if (level == "WARN") {
        warnings++
    } else if (level == "ERROR") {
        errors++
    }
    counts[code]++
}
END {
    top_code = ""
    top_count = 0
    for (code in counts) {
        count = counts[code]
        if (count > top_count || (count == top_count && (top_code == "" || code < top_code))) {
            top_count = count
            top_code = code
        }
    }
    printf "total_lines=%d\n", total
    printf "warnings=%d\n", warnings
    printf "errors=%d\n", errors
    printf "top_code=%s\n", top_code
    printf "top_count=%d\n", top_count
}
' "${files[@]}"
