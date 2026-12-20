#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "${4:-$2}")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B -c 'import mpmath; assert mpmath.__version__=="1.3.0"'
xz -dc "$p/EXP1670/scope.json.xz" >"$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" >"$t/frame-proof.json"
node "$p/EXP1709/read.cjs" "$r" "$s" "$3" "$t/scope.json" "$t/frame-proof.json" >"$t/native.tmp"
for digits in 80 140; do
    python3 -B "$d/probe.py" "$digits" <"$t/native.tmp" | cmp - "$d/proof.json"
done
python3 -B "$d/certify.py" "$d/proof.json" <"$t/native.tmp" | cmp - "$d/series-proof.json"
python3 -B "$d/propose.py" "$d/proof.json" "$p/EXP1688/proof.json.xz" |
    sha256sum | cut -d' ' -f1 | cmp - "$d/delta.sha256"
