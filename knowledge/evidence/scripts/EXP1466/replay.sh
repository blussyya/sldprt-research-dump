#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
  echo 'usage: replay.sh BRIDGE_PACKET READER EVIDENCE_SCRIPTS ORIGINAL_PARTS NET_PARTS' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
base=$1
shift
{ cat "$base/native-input.cjs" "$here/probe.cjs"; } |
  node - "$@" <(xz -dc "$base/manifest.json.xz")
