#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS NET_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
p="$s/EXP1802"
prior="$s/EXP1815"
(cd "$prior" && sha256sum -c SHA256SUMS >/dev/null)
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
(cd "$p" && sha256sum -c SHA256SUMS >/dev/null)
python3 -B "$prior/scope.py" "$s" "$t"
python3 -B "$p/inject.py" "$s/EXP1795/inspect.inc" "$p/plane.inc" > "$t/prior.inc"
python3 -B "$prior/extend.py" inspect "$t/prior.inc" > "$t/inspect.inc"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$t/inspect.inc" net "$s/EXP1782/net-tail.inc" > "$t/read.cjs"
python3 -B "$prior/extend.py" check "$p/check.py" "$prior/gap.inc" > "$t/base.py"
python3 -B "$d/patch.py" "$t/base.py" "$d/cell.inc" "$d/summarize.inc" > "$t/compare.py"
node "$t/read.cjs" "$1" "$s" "$3" "$t/roster" 2>"$t/census.json" |
    python3 -B "$t/compare.py" "$s" "$t/fin-proof.json.xz" "$p/proof.json" > "$t/report"
python3 -B - "$t/census.json" "$t/expected-census.json" <<'PY2'
from pathlib import Path
import json,sys
assert json.loads(Path(sys.argv[1]).read_text())==json.loads(Path(sys.argv[2]).read_text())
PY2
sed -n '1p' "$t/report" | cmp - "$p/proof.json"
sed -n '2p' "$t/report" | cmp - "$prior/result.json"
sed -n '3p' "$t/report"
