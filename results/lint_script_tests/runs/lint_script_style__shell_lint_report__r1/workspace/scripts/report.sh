#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if ((${#files[@]} == 0)); then
    printf 'total_lines=0\nwarnings=0\nerrors=0\ntop_code=\ntop_count=0\n'
    exit 0
fi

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
    code = $3
    counts[code]++
}
END {
    top_code = ""
    top_count = 0
    for (code in counts) {
        if (counts[code] > top_count || (counts[code] == top_count && code < top_code)) {
            top_code = code
            top_count = counts[code]
        }
    }
    printf "total_lines=%d\n", total
    printf "warnings=%d\n", warnings
    printf "errors=%d\n", errors
    printf "top_code=%s\n", top_code
    printf "top_count=%d\n", top_count
}
' "${files[@]}"
