#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 10 ]] || {
    printf '%s\n' 'Usage: reproduce_grid_metadata.sh READER EVIDENCE_SCRIPTS RESEARCH_ORIGINAL NET_PARTS EXTRA_KEYS EXTRA_SHEET_PARTS ACTUAL_ONLINE ACTUAL_CONTROLS PUBLIC_SPHERES OUT_DIR' >&2
    exit 2
}
here="$(cd "$(dirname "$0")" && pwd)"
reader="$1"
evidence="$2"
research_original="$3"
net_parts="$4"
extra_keys="$5"
extra_sheet_parts="$6"
actual_online="$7"
actual_controls="$8"
public_spheres="$9"
out="${10}"
mkdir -p "$out"
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
xz -dc "$evidence/EXP972/checked.json.xz" > "$temp/intervals.json"
node "$here/check_sphere_grid_metadata.cjs" "$reader" "$evidence/EXP1246" \
    "$actual_controls/SW2011/C14_sphere/model.SLDPRT" "$actual_controls/SW2022/C14_sphere/model.SLDPRT" \
    "$net_parts/056926.sldprt" "$public_spheres/pongrobot-ball.SLDPRT" "$public_spheres/metal-ball.SLDPRT" \
    "$public_spheres/practicalstudent.SLDPRT" > "$temp/selector.json"
node "$here/check_definition_prefix.cjs" "$reader" "$temp/intervals.json" "$evidence/EXP1242/checked_counts.json" \
    "$research_original" "$net_parts" "$extra_keys" "$extra_sheet_parts" "$actual_online" "$actual_controls" \
    "$public_spheres" > "$temp/definition-controls.json"
for name in selector definition-controls; do
    xz -c "$temp/$name.json" > "$out/$name.json.xz"
done
