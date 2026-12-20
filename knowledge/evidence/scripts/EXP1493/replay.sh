#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_PARTS' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
xz -dc "$s/EXP1456/parallel-arcs-70.ndjson.xz" >"$tmp/old-keys.ndjson"
{ cat "$s/EXP1460/native-input.cjs" "$here/bind.cjs"; } |
  TORUS_OLD="$tmp/old-keys.ndjson" node - "$@" "$tmp/membership.json" 3>"$tmp/raw.ndjson" |
  cmp - "$here/binding.json"
python3 -B - "$tmp/raw.ndjson" "$tmp/new.ndjson" <<'PY'
import json, sys
with open(sys.argv[1]) as f, open(sys.argv[2],'w') as out:
    for line in f:
        if not json.loads(line)['old']: out.write(line)
PY
python3 -B "$s/EXP1456/check_parallel_arcs.py" "$tmp/new.ndjson" 70 | cmp - "$here/new-parallel-70.ndjson"
python3 -B "$s/EXP1461/check_perpendicular_arcs.py" "$tmp/new.ndjson" 60 | cmp - "$here/new-perpendicular-60.ndjson"
python3 -B "$s/EXP1490/check_meridian_arcs.py" "$tmp/new.ndjson" 55 | cmp - "$here/new-meridian-55.ndjson"
python3 -B - "$tmp/new.ndjson" "$here/new-meridian-55.ndjson" "$tmp/meridians.ndjson" <<'PY'
import json, sys
with open(sys.argv[2]) as proof:
    keys = {(q['h'],q['edge']) for q in map(json.loads,proof) if q['status']=='certified meridian graph'}
with open(sys.argv[1]) as f, open(sys.argv[3],'w') as out:
    for line in f:
        q=json.loads(line)
        if (q['h'],q['edge']) in keys: out.write(line)
PY
python3 -B "$s/EXP1490/check_meridian_arcs.py" "$tmp/meridians.ndjson" 75 | cmp - "$here/new-meridian-repeat-75.ndjson"
python3 -B "$s/EXP1490/check_meridian_arcs.py" "$tmp/meridians.ndjson" 55 reverse | cmp - "$here/new-meridian-reverse-55.ndjson"
python3 -B "$here/audit.py" "$here"
