#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 9 ]] || {
    printf '%s\n' 'Usage: reproduce_odd.sh READER LEGACY_SCRIPTS MODERN_SCRIPTS ODD_PART SW2011_C14 NET_056926 METAL_BALL SDM_SPHERE OUTPUT_DIR' >&2
    exit 2
}
script="$(cd "$(dirname "$0")" && pwd)"
reader="$1"
export LEGACY_EVIDENCE="$2"
modern="$3"
odd="$4"
old="$5"
net="$6"
metal="$7"
sdm="$8"
out="$9"
mkdir -p "$out"
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --check --status
}
check 9cf43f08425054481a5f8440b8e7d51cfc88075849bfa38b159a1b68f0b2d840 "$odd"
check 4811427e99a684c8076a502f433c06c6887e1205bbe836d7c9acceb226471ca7 "$old"
check 55877f0df36b5bd8d2951d16d3263e65a12b7eac2094bb8374131783242b7805 "$net"
check c8d5882c9abda0060f70875b034110314b549168fb22f61a0cd8cb6919920b97 "$metal"
check c2310afe25ad6536400aa091cda208090861e39c8ce62c0617b21e452f53191b "$sdm"
check e26b2d83c1d976e16dcb871d292bb8adcce845913d44c65df24635cf400fdaca "$modern/compare_modern_polar.cjs"
check 075ae6dc31a9c3653ccd488d71d6bc18a4a32c4c947205a9d0673646532f5367 "$modern/validate_modern_sphere.cjs"
(cd "$modern" && sha256sum -c model_before_holdout.sha256)
node "$script/check_odd_legacy.cjs" "$reader" "$odd" 129 65 > "$out/practicalstudent.json"
node "$script/check_odd_legacy.cjs" "$reader" "$old" 68 34 > "$out/sw2011-stop-control.json"
node "$script/check_odd_legacy.cjs" "$reader" "$net" 68 34 > "$out/net-stop-control.json"
node "$modern/check_public_spheres.cjs" "$reader" "$metal" "$sdm" > "$out/extra-sphere-scope.json"
node "$modern/validate_modern_sphere.cjs" "$reader" 68 34 "$metal" > "$out/metal-ball-modern-order.json"
node "$modern/compare_modern_polar.cjs" "$reader" 68 34 "$metal" > "$out/metal-ball-modern-polar.json"
