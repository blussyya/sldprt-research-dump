#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP1454/membership-input.json" <<'PY' >"$tmp/membership.json"
import json,sys
d=json.load(open(sys.argv[1]))
d['rows']=[r for r in d['rows']if r['h'].startswith('678a73af')]
assert len(d['rows'])==1
print(json.dumps(d,separators=(',',':')))
PY
node "$s/EXP1456/read-parameters.cjs" "$@" "$tmp/membership.json" |
    python3 -B -c 'import json,sys;print(*[s.rstrip()for s in sys.stdin if json.loads(s)["edge"] in (3123,3137)],sep="\n")' >"$tmp/parameters.ndjson"
python3 -B "$here/check.py" <"$tmp/parameters.ndjson" | cmp - "$here/roots.json"
for digits in 80 105;do
 python3 -B "$here/neighbourhood.py" "$digits" <"$tmp/parameters.ndjson" | cmp - "$here/ambient-$digits.json"
done
for digits in 85 110;do
 python3 -B "$here/independent/audit.py" "$tmp/parameters.ndjson" "$digits" | cmp - "$here/independent/proof.json"
done
