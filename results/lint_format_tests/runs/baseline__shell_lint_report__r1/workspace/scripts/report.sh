#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

if (( ${#files[@]} == 0 )); then
    awk 'BEGIN {
        print "total_lines=0"
        print "warnings=0"
        print "errors=0"
        print "top_code="
        print "top_count=0"
    }'
    exit 0
fi

awk '
    /^[[:space:]]*$/ { next }
    {
        total++
        if ($2 == "WARN") warn++
        if ($2 == "ERROR") err++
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
        print "total_lines=" total
        print "warnings=" warn + 0
        print "errors=" err + 0
        print "top_code=" top_code
        print "top_count=" top_count + 0
    }
' "${files[@]}"
