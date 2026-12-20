#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$(cd "$2" && pwd)
file=3d3b65c2a54be0301af216f11f55ca7d538cf4f714c1619ef2918cc9e2dafab2.sldprt
node "$here/check_source.cjs" "$1" "$s" "$3" | cmp - "$here/original.json"
node "$here/check_net.cjs" "$1" "$s" "$4/$file" | cmp - <(xz -dc "$here/net.json.xz")
python -B "$here/propose.py" "$s" "$here/original.json" | cmp - <(xz -dc "$here/delta.json.xz")
python -B "$here/check_audit_merge.py" "$s/EXP1641" | cmp - <(cat "$here"/full-audit.part??.xz | xz -dc)
