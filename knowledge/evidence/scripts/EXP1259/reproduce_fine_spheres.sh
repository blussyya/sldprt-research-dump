#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 4 ]] || {
    printf '%s\n' 'Usage: reproduce_fine_spheres.sh FROZEN_READER EVIDENCE_SCRIPTS SOURCES OUTPUT' >&2
    exit 2
}
here="$(cd "$(dirname "$0")" && pwd)"
reader="$1"
evidence="$2"
source="$3"
out="$4"
mkdir -p "$out"
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --check --status
}
check f4f467d3579bbe82d7aa21ddb4b727487be38d946f8a78581db74464a20874f3 "$source/mahsa.SLDPRT"
check 54b942958d76f039d076fa0b0eff0cb5f6573a9d9447776d1e2f730ba720394f "$source/nickel.SLDPRT"
check 7339835a598b3ca806ebb31bff48c3ae82cb2fa566f438668ad7a557a0f824bf "$source/sattarov.SLDPRT"
check e363e38213c8dc7fb294978cadcdaace8cbbb4ef211f7331cb0c4a960ab6fdb6 "$source/mgr.SLDPRT"
check 85cf774ebeba65c359c71d9a64921d125445f1a5a112b395f8106e7545df99e3 "$source/mit-ball.SLDPRT"
(cd "$here" && sha256sum -c frozen-before-download.sha256)
first=("$source/mahsa.SLDPRT" "$source/nickel.SLDPRT" "$source/sattarov.SLDPRT")
next=("$source/mgr.SLDPRT" "$source/mit-ball.SLDPRT")
node "$here/predict_sphere_definition.cjs" "$reader" "$evidence/EXP1246" "${first[@]}" > "$out/native-first-three.jsonl"
node "$here/predict_sphere_definition.cjs" "$reader" "$evidence/EXP1246" "${next[@]}" > "$out/native-next-two.jsonl"
node "$evidence/EXP452/heldout_grid.cjs" "$reader" "${first[@]}" > "$out/saved-first-three.jsonl"
node "$evidence/EXP452/heldout_grid.cjs" "$reader" "${next[@]}" > "$out/saved-next-two.jsonl"
node "$here/compare_sphere_grid.cjs" "$out/native-first-three.jsonl" "$out/saved-first-three.jsonl" > "$out/check-first-three.jsonl"
node "$here/compare_sphere_grid.cjs" "$out/native-next-two.jsonl" "$out/saved-next-two.jsonl" > "$out/check-next-two.jsonl"
node "$here/check_current_schedules.cjs" "$reader" "$evidence/EXP1246" "$evidence/EXP1250" \
    "$out/native-first-three.jsonl" "$source/sattarov.SLDPRT" > "$out/odd-order-check.json"
node "$evidence/EXP1250/check_public_spheres.cjs" "$reader" "${first[@]}" "${next[@]}" |
    jq '[.[] | {sha,ole,schema,declaredSaveCodes,displayWriter,faceCount,nativeSphereFaces,
        savedFaceCount:(.savedFaces | length), savedFaces:(if .faceCount==1 then .savedFaces else null end)}]' > "$out/scope-summary.json"
