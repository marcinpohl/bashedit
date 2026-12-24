#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if [ "${#files[@]}" -eq 0 ]; then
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
            if (counts[code] > top_count ||
                (counts[code] == top_count && (top_code == "" || code < top_code))) {
                top_code = code
                top_count = counts[code]
            }
        }
        printf "total_lines=%d\n", total + 0
        printf "warnings=%d\n", warnings + 0
        printf "errors=%d\n", errors + 0
        printf "top_code=%s\n", top_code
        printf "top_count=%d\n", top_count
    }
' "${files[@]}"
