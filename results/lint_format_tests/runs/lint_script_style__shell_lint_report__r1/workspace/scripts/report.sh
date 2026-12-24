#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if [ "${#files[@]}" -eq 0 ]; then
    printf 'total_lines=0\nwarnings=0\nerrors=0\ntop_code=\ntop_count=0\n'
    exit 0
fi

awk '
{
    line = $0
    sub(/^[[:space:]]+/, "", line)
    sub(/[[:space:]]+$/, "", line)
    if (line == "") next
    total++
    level = $2
    code = $3
    if (level == "WARN") warnings++
    if (level == "ERROR") errors++
    counts[code]++
}
END {
    top_code = ""
    top_count = 0
    for (code in counts) {
        c = counts[code]
        if (c > top_count || (c == top_count && (top_code == "" || code < top_code))) {
            top_code = code
            top_count = c
        }
    }
    printf "total_lines=%d\nwarnings=%d\nerrors=%d\ntop_code=%s\ntop_count=%d\n", total, warnings, errors, top_code, top_count
}
' "${files[@]}"
