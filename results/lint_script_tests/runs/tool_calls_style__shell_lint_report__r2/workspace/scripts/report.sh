#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if ((${#files[@]} == 0)); then
    printf '%s\n' \
        'total_lines=0' \
        'warnings=0' \
        'errors=0' \
        'top_code=' \
        'top_count=0'
    exit 0
fi

awk '
NF > 0 {
    total++
    if ($2 == "WARN") {
        warnings++
    } else if ($2 == "ERROR") {
        errors++
    }
    counts[$3]++
}
END {
    top_code = ""
    top_count = 0
    for (code in counts) {
        count = counts[code]
        if (count > top_count ||
            (count == top_count && (top_code == "" || ("x" code) < ("x" top_code)))) {
            top_code = code
            top_count = count
        }
    }
    printf "total_lines=%d\n", total
    printf "warnings=%d\n", warnings
    printf "errors=%d\n", errors
    printf "top_code=%s\n", top_code
    printf "top_count=%d\n", top_count
}
' "${files[@]}"
