#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS NET_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$d/inject.py" "$s/EXP1795/inspect.inc" "$d/plane.inc" > "$t/inspect.inc"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$t/inspect.inc" net "$s/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$1" "$s" "$3" "$t/roster" 2>"$t/census.json" |
  python3 -B "$d/check.py" "$s" "$s/EXP1795/proof-v.json.xz" > "$t/proof.json"
cmp "$t/census.json" "$s/EXP1795/counts-v.json"
cmp "$t/proof.json" "$d/proof.json"
python3 -B "$d/pairs.py" "$t/proof.json" | cmp - "$d/peer-pairs.json"

