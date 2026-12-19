#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 6 ]]; then
    printf '%s\n' 'Usage: reproduce.sh FROZEN_READER FIXTURE_ROOT EVIDENCE_SCRIPTS EXP1297_DIAGONALS EXP1297_EXCLUSIONS OUTPUT_DIR' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
reader=$(realpath -- "$1")
root=$(realpath -- "$2")
evidence=$(realpath -- "$3")
diagonals=$(realpath -- "$4")
exclusions=$(realpath -- "$5")
mkdir -p "$6"
cd "$6"
node "$here/check_owners.cjs" "$reader" "$root" "$evidence" "$diagonals" "$exclusions" source > native-before-sibling-check.json
node "$here/check_owners.cjs" "$reader" "$root" "$evidence" "$diagonals" "$exclusions" compare native-before-sibling-check.json > checked-siblings.json
