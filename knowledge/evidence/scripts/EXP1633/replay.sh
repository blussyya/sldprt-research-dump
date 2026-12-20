#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd);s=$2
node "$here/check_face_support.cjs" "$1" "$s" "$3" "$s/EXP1625/refs-net.json" | cmp - "$here/net.json"
node "$here/check_finite_face_pair.cjs" "$1" "$s" "$3" "$here/net.json" | cmp - "$here/net-finite-face-check.json"
