#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
bash "$d/read.sh" "$1" |
  python3 -B "$d/report.py" |
  cmp - <(xz -dc "$d/proof.json.xz")
