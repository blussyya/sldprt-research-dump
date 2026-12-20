#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=${1:?use the EXP1454 packet}
shift
{ cat "$base/native-input.cjs" "$here/check-contact.cjs"; } |
  node - "$@" <(xz -dc "$base/manifest.json.xz")
