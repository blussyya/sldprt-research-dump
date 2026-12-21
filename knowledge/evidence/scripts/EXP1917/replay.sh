#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
node "$d/read.cjs" "$(realpath "$1")" "$(realpath "$2")" "$(realpath "$3")" "$d/roster.json"
