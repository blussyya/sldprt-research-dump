#!/usr/bin/env bash
set -euo pipefail
own=$(cd "$(dirname "$0")" && pwd)
case "${1:?Use transverse or tangent}" in
  transverse|tangent) mode=$1 ;;
  *) exit 2 ;;
esac
shift
cat "$own/native-scope.cjs" "$own/trim-$mode.cjs" | node - "$@"
