#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
node "$d/read.cjs" "$r" "$s" "$f" "$d" |
    python3 -B "$d/check.py" "$s" "$d" | cmp - "$d/proof.json"
