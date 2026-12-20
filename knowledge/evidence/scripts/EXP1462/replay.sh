#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 6 ]; then
  echo 'usage: replay.sh BRIDGE_PACKET RAW_PARAMETER_READER READER EVIDENCE_SCRIPTS ORIGINAL_PARTS NET_PARTS' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
packet=$1
raw_reader=$2
shift 2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$packet/manifest.json.xz" >"$tmp/manifest.json"
python3 -B - "$tmp/manifest.json" "$here/interval.json" >"$tmp/raw-manifest.json" <<'PYFILTER'
import json
import sys

manifest, witness = (json.load(open(x)) for x in sys.argv[1:])
wanted = {row[0] for row in witness['rows']}
rows = [row for row in manifest['rows'] if row['h'] in wanted]
assert len(rows) == len(wanted)
json.dump({'rows': rows}, sys.stdout)
PYFILTER
node "$raw_reader" "$@" "$tmp/raw-manifest.json" >"$tmp/raw.ndjson"
{ cat "$packet/native-input.cjs" "$here/read-bridge-points.cjs"; } |
  TRIM_CHORD_METRES=2e-10 node - "$@" "$tmp/manifest.json" >"$tmp/points.json"
python3 -B "$here/check_bridge.py" "$tmp/raw.ndjson" "$tmp/points.json" --digits "${INTERVAL_DIGITS:-90}"
