#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
bash "$d/read.sh" "$w" | python3 -B "$d/screen.py" > "$t/proof"
cmp "$t/proof" "$d/proof.json"
python3 -B "$d/propose.py" "$s" < "$t/proof" | cmp - "$d/delta.json"
