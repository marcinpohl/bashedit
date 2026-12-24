#!/usr/bin/env bash
set -euo pipefail

awk '
NF == 0 { next }
{
    total++
    if ($2 == "WARN") warnings++
    if ($2 == "ERROR") errors++
    count[$3]++
    codes[$3] = 1
}
END {
    top = ""
    top_count = 0
    for (code in codes) {
        c = count[code]
        if (top == "" || c > top_count || (c == top_count && code < top)) {
            top = code
            top_count = c
        }
    }
    printf "total_lines=%d\n", total + 0
    printf "warnings=%d\n", warnings + 0
    printf "errors=%d\n", errors + 0
    printf "top_code=%s\n", top
    printf "top_count=%d\n", top_count
}
' data/*.log
