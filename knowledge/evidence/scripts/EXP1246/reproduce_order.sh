#!/usr/bin/env bash
set -euo pipefail
reader=$1
fixtures=$2
net=$3
scanner=$4
here=$(cd "$(dirname "$0")" && pwd)
node "$here/predict_legacy_sphere.cjs" "$reader" 68 34 "$net/056926.sldprt" >native_only_sphere.json
node "$here/validate_legacy_sphere_order.cjs" "$reader" 68 34 \
    "$fixtures/test files new/SW2011/C14_sphere/model.SLDPRT" "$net/056926.sldprt" \
    "$fixtures/test files new/SW2022/C14_sphere/model.SLDPRT" >legacy_order_checks.json
node "$scanner" "$reader" "$net" >net_full_grid_census.jsonl
