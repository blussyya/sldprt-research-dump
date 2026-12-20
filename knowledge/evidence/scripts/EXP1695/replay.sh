#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES EXP1692_ORIGINAL_PROOF_XZ' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' > "$tmp/none.json"
xz -dc "$4" > "$tmp/prior.json"
python3 -B - "$tmp/prior.json" > "$tmp/scope.json" <<'PY'
import json
import sys
data=json.load(open(sys.argv[1]))
json.dump([{'rows':[[h] for h in sorted({r['h'] for r in data['frames']})]}],sys.stdout)
PY
node "$2/EXP1604/read_rf.cjs" "$1" "$3" "$tmp/none.json" "$tmp/scope.json" |
  node "$here/read.cjs" "$1" Original "$tmp/prior.json" |
  python3 -B "$here/audit.py"
