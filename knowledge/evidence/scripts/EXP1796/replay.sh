#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$d/inject.py" "$s/EXP1783/inspect.inc" > "$t/inspect"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
node "$t/read.cjs" "$1" "$s" "$3" "$t/scope" "$t/frames" |
  python3 -B "$d/check.py" "$s" "$s/EXP1783/original.json" |
  cmp - "$d/proof.json"

