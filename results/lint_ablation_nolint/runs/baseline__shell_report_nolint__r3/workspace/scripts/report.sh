#!/usr/bin/env bash
set -euo pipefail

find data -maxdepth 1 -type f -name '*.log' -exec cat {} + | awk '
NF == 0 { next }
{
    total++
    if ($2 == "WARN") warnings++
    else if ($2 == "ERROR") errors++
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
    printf "total_lines=%d\nwarnings=%d\nerrors=%d\ntop_code=%s\ntop_count=%d\n", \
        total, warnings, errors, top_code, top_count
}
'
