#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

run_awk() {
  awk '
    {
      line = $0
      sub(/^[[:space:]]+/, "", line)
      if (line == "") next
      total++
      n = split(line, f, /[[:space:]]+/)
      level = f[2]
      code = f[3]
      if (level == "WARN") warnings++
      if (level == "ERROR") errors++
      if (code != "") counts[code]++
    }
    END {
      top_code = ""
      top_count = 0
      for (c in counts) {
        if (counts[c] > top_count || (counts[c] == top_count && (top_code == "" || c < top_code))) {
          top_count = counts[c]
          top_code = c
        }
      }
      printf "total_lines=%d\n", total
      printf "warnings=%d\n", warnings
      printf "errors=%d\n", errors
      printf "top_code=%s\n", top_code
      printf "top_count=%d\n", top_count
    }
  ' "$@"
}

if ((${#files[@]})); then
  run_awk "${files[@]}"
else
  run_awk /dev/null
fi
