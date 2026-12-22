#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2; p=$(realpath "$3")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
f="$w/research"
if [[ $mode == net ]]; then f="$w/net-source/parts"; expected=90ed6d72688a27d2b39effe724b2346fc90d1c6a710c048717c8b5edbc315ad1
else [[ $mode == original ]]; expected=0ddd852a499ad42d3afa822c276d5fd8fa9ae064088f2aa200d2f67ddb5ea9ef
fi
printf '%s  %s\n' "$expected" "$p" | sha256sum -c --status
python3 -B "$d/make.py" "$s" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$p"
