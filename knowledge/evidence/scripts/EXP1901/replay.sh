#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); p=$(realpath "$2"); a=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/rank.py" "$p" "$t/census" > /dev/null
python3 -B "$d/inspect.py" "$p" "$a" "$t/census" "$t/observed" > /dev/null
cmp "$t/observed" "$d/original-proof.json"
node "$d/check-ordinary-rf.cjs" "$r" "$a" "$t/observed" > "$t/direct"
cmp "$t/direct" "$d/direct-streams.json"
python3 -B "$d/summarize.py" "$t/census" "$t/observed" "$t/direct" | cmp - "$d/summary.json"
cat "$d/summary.json"
