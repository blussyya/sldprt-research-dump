#!/usr/bin/env bash
set -euo pipefail
fixtures=$1
reader=$2
net_sphere=$3
evidence=$4
here=$(cd "$(dirname "$0")" && pwd)
files=()
for version in SW2011 SW2022; do
    for kind in C13_cone C14_sphere C15_torus C17_torus_quarter; do
        files+=("$fixtures/test files new/$version/$kind/model.SLDPRT")
    done
done
files+=("$net_sphere")
node "$here/predict_grid.cjs" "$reader" "${files[@]}" > predictions.json
node "$here/verify_heldout_sphere.cjs" "$reader" "${files[1]}" "$net_sphere" > heldout_sphere.json
node "$here/scan_quality_word.cjs" "$reader" "${files[@]}" > quality_word_scan.json
python3 -B "$here/compare_counts.py" predictions.json "$evidence/EXP941/checked-grid.json" \
    heldout_sphere.json "$evidence/EXP452/counts.jsonl" "$evidence/EXP960/native-envelopes.json.xz" >checked_counts.json
python3 -B "$here/check_patch_bounds.py" predictions.json > checked_patch_bounds.json
node "$here/compare_paired_stl_grids.cjs" "$reader" "$fixtures" > paired_stl_grids.json
