#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 6 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES ORIGINAL_MANAGER_PROOF NET_MANAGER_PROOF' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
(cd "$2" && sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$2/EXP1448/checked.json.xz" | node "$d/check.cjs" "$@"
