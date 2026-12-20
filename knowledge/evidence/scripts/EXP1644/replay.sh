#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python -B - "$s/EXP1454/membership-input.json" <<'PY' > "$tmp/membership.json"
import json,sys
x=json.load(open(sys.argv[1]));x['rows']=[q for q in x['rows'] if q['h'].startswith('bc6cecd6')]
assert len(x['rows'])==1
print(json.dumps(x,separators=(',',':')))
PY
node "$s/EXP1456/read-parameters.cjs" "$@" "$tmp/membership.json" |
    python -B -c 'import json,sys;print(*[x.rstrip() for x in sys.stdin if json.loads(x)["edge"] in (1293,1453,1456)],sep="\n")' > "$tmp/parameters.ndjson"
for n in 32 128; do
    python -B "$here/check.py" "$s" "$tmp/parameters.ndjson" "$s/EXP1639/net.json" "$n" |
        cmp - <(xz -dc "$here/proof-$n.json.xz")
done
