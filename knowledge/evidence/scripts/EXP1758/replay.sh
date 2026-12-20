#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 4 ] || [ "$#" -gt 5 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE DUMP_FIXTURES NET_FIXTURES [LATER_EVIDENCE]' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); n=$(realpath "$4"); l=$(realpath "${5:-$s}")
(cd "$s" && sha256sum -c "$here/base-inputs.sha256" >/dev/null)
(cd "$l" && sha256sum -c "$here/later-inputs.sha256" >/dev/null)
bash "$l/EXP1672/replay.sh" "$r" "$s" "$f" "$n"
{ cat "$s/EXP1460/native-input.cjs" "$here/check.cjs"; } |
    ENDPOINTS="$l/EXP1672/plane.json" PRECISION=<(xz -dc "$l/EXP1675/proof.json.xz")     node - "$r" "$s" "$f" "$n" <(xz -dc "$s/EXP1448/checked.json.xz") |
    cmp - <(xz -dc "$here/proof.json.xz")
