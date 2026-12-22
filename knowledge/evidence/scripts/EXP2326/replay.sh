#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
base=$(mktemp -d); trap 'rm -rf "$base"' EXIT
for prefix in ceefa2a9 c72513ca c0ef9eb3; do
    t=$base/$prefix; mkdir "$t"
    jq --arg p "$prefix" '.[] | select(.h|startswith($p)) | .archive |= map(select((.planeCandidateRings|length)==1))' "$s/EXP2313/proof.json" > "$t/cohort.json"
    python3 -B "$d/prepare.py" "$s" "$d" "$t"
    { cat "$s/EXP1460/native-input.cjs" "$d/alias.inc"; } > "$t/alias.cjs"
    node "$t/alias.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" >"$t/aliases"
    node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
        python3 -B "$d/check.py" "$s" "$t/cohort.json" "$t/aliases"
done | jq -cs .
