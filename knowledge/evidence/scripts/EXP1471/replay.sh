#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=${1:?use the EXP1460 packet}
shift
{ cat "$base/native-input.cjs" "$here/probe.cjs"; } |
  node - "$@" <(xz -dc "$base/manifest.json.xz")
