#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mode=${1:?mode}
shift
if [ "$#" != 4 ]; then
  printf '%s\n' 'usage: run.sh MODE FROZEN_READER EVIDENCE_SCRIPTS ORIGINAL_PARTS NET_PARTS' >&2
  exit 1
fi
case "$mode" in
  periodic-face|cut-transverse|cut-mixed-terminal10|cut-3137-terminal30|precision-mixed|bridge) ;;
  *) exit 2 ;;
esac
{ cat "$here/native-input.cjs" "$here/$mode.cjs"; } |
  node - "$@" <(xz -dc "$here/manifest.json.xz")
