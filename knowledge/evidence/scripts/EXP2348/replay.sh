#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p=$(realpath "$2")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
printf '%s  %s\n' 7d6e9fac70ab742d613803e2b2d53b1e821adccc17619ac8f67256bbcd6f8cdf "$p" | sha256sum -c --status
python3 -B "$d/make.py" "$s" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$p"
