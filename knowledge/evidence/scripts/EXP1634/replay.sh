#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
node "$here/census.cjs" "$1" "$s" "$3" "$s/EXP1633/net.json" | cmp - "$here/census.json"
node "$here/check_domains.cjs" "$1" "$s" "$3" "$s/EXP1633/net.json" | cmp - "$here/domains.json"
