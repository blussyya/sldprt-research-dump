#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 3 ]]; then
    printf '%s\n' 'Usage: reproduce.sh FROZEN_READER EVIDENCE_SCRIPTS FIXTURE_ROOT_OR_FILE...' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
reader=$1
evidence=$2
shift 2
node "$here/check_writer.cjs" "$reader" "$evidence" "$here/labels.json" "$@"
