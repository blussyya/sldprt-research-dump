#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 7 ]]; then
    printf '%s\n' 'Usage: reproduce_head_transfer.sh READER EVIDENCE_SCRIPTS ORIGINAL_MAP_DIR NET_PARTS EARLIER_PARTS SHEET_PARTS ORIGINAL_ROOT...' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
reader=$1
evidence=$2
maps=$3
net=$4
earlier=$5
sheet=$6
shift 6
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
node "$here/census_head_streams.cjs" "$reader" "$evidence" "$maps" \
    "Net=$net" "CherryNist=$earlier" "sheet=$sheet" > "$temp/census.json"
node "$here/transfer_primary_head.cjs" "$reader" "$evidence" "$temp/census.json" \
    "$net" "$earlier" "$sheet" > "$temp/primary-before-reference.json"
node "$here/transfer_unmarked_import.cjs" native "$reader" "$evidence" - \
    "$@" > "$temp/withheld-imports-before-display.json"
python -B "$here/compare_primary_reference.py" "$temp/primary-before-reference.json" \
    "$evidence/EXP447/rows.json.gz" > "$temp/independent-primary-step-counts.json"
node "$here/join_selected_primary_atoms.cjs" "$reader" "$evidence" "$temp/primary-before-reference.json" \
    "$net" "$earlier" > "$temp/independent-atom.json"
node "$here/transfer_unmarked_import.cjs" score "$reader" "$evidence" "$temp/withheld-imports-before-display.json" \
    "$@" > "$temp/withheld-imports-display.json"
python -B "$here/package_transfer.py" "$temp"
