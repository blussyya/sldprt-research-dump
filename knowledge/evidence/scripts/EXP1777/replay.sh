#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE ORIGINAL_FIXTURES NET_FIXTURES LATER_EVIDENCE' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "$5")
(cd "$s" && sha256sum -c "$d/base-inputs.sha256" >/dev/null)
(cd "$p" && sha256sum -c "$d/later-inputs.sha256" >/dev/null)
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames.json"
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster.json"
python3 -B "$d/inject.py" "$p/EXP1759/inspect.inc" > "$t/body.inc"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/body.inc" original > "$t/original.cjs"
node "$t/original.cjs" "$r" "$s" "$3" "$t/scope.json" "$t/frames.json" | python3 -B "$d/check.py" > "$t/original.json"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/body.inc" net "$p/EXP1759/net-tail.inc" > "$t/net.cjs"
node "$t/net.cjs" "$r" "$s" "$4" "$t/roster.json" 2>"$t/net-census.json" | python3 -B "$d/check.py" > "$t/net.json"
for kind in original net; do
    python3 -B "$d/compare.py" "$p/EXP1767/$kind-proof.json.xz" "$t/$kind.json"
    cmp "$t/$kind.json" <(xz -dc "$d/$kind-proof.json.xz")
done
