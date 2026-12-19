#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 4 ]]; then
    printf '%s\n' 'Usage: reproduce.sh FROZEN_READER FIXTURE_ROOT EVIDENCE_SCRIPTS OUTPUT_DIR' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
reader=$(realpath -- "$1")
fixtures=$(realpath -- "$2")
evidence=$(realpath -- "$3")
mkdir -p "$4"
cd "$4"
node "$here/sphere_pair.cjs" "$reader" "$fixtures" "$evidence" source > source-before-comparison.json
node "$here/check_archive_chart_bits.cjs" "$reader" "$fixtures" "$evidence" source-before-comparison.json > native-chart-bits.json
node "$here/sphere_pair.cjs" "$reader" "$fixtures" "$evidence" compare source-before-comparison.json > measured-comparison.json
