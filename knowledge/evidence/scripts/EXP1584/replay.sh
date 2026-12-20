#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 1 ]; then
    echo 'usage: replay.sh EVIDENCE_SCRIPTS' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$1;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
for row in convex:1573 prism:1579 coax:1581;do
    name=${row%:*}; exp=${row#*:}
    cat "$s"/EXP"$exp"/proof.part??.xz >"$tmp/$name.xz"
done
for row in cylinder:1575 cone:1578 periodic:1576 mixed:1582;do
    name=${row%:*}; exp=${row#*:}
    cp "$s"/EXP"$exp"/proof.json.xz "$tmp/$name.xz"
done
python3 -B "$here/manifest.py" "$tmp" | cmp - "$here/manifest.json"
