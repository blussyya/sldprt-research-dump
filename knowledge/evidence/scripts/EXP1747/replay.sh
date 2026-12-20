#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE DUMP_FIXTURES [LATER_EVIDENCE]' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); l=$(realpath "${4:-$s}")
(cd "$s" && sha256sum -c "$here/base-inputs.sha256" >/dev/null)
(cd "$l" && sha256sum -c "$here/later-inputs.sha256" >/dev/null)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$l/EXP1670/scope.json.xz" >"$tmp/scope.json"
xz -dc "$l/EXP1688/proof.json.xz" >"$tmp/earlier.json"
python3 -B "$here/inject.py" "$l/EXP1706/read.cjs" "$here/support.jsinc" >"$tmp/read.cjs"
node "$tmp/read.cjs" "$r" "$s" "$f" "$tmp/scope.json" "$tmp/earlier.json" |
    python3 -B "$here/check.py" "$s" "$l/EXP1706/proof.json.xz" "$l/EXP1706/prior-proof.json" |
    cmp - <(xz -dc "$here/proof.json.xz")
