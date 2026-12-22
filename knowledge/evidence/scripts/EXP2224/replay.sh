#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$1")
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$d/audit.py" "$s"
