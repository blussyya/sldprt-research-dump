#!/usr/bin/env bash
set -euo pipefail
reader=$1
fixtures=$2
net_sphere=$3
public_dir=$4
exp452=$5
here=$(cd "$(dirname "$0")" && pwd)
modern="$fixtures/test files new/SW2022/C14_sphere/model.SLDPRT"
legacy="$fixtures/test files new/SW2011/C14_sphere/model.SLDPRT"
public="$public_dir/pongrobot-ball.SLDPRT"
node "$here/predict_modern_sphere.cjs" "$reader" 68 34 "$modern" >native_only_modern.json
node "$here/predict_modern_sphere.cjs" "$reader" 68 34 "$public" >native_only_pongrobot.json
node "$here/validate_modern_sphere.cjs" "$reader" 68 34 "$modern" "$legacy" "$net_sphere" >modern_sphere_checks.json
node "$here/validate_modern_sphere.cjs" "$reader" 68 34 "$public" >pongrobot_holdout.json
node "$here/compare_modern_polar.cjs" "$reader" 68 34 "$modern" "$public" >modern_polar_controls.json
node "$here/check_public_spheres.cjs" "$reader" "$public" "$public_dir/practicalstudent.SLDPRT" "$public_dir/fabacademy.SLDPRT" >public_sphere_scope.json
node "$exp452" "$reader" "$public_dir" >public_sphere_grids.jsonl
