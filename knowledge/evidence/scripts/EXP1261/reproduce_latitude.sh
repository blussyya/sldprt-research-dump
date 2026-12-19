#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 8 ]] || {
    printf '%s\n' 'Usage: reproduce_latitude.sh READER EXP1246_SCRIPTS EXP1250_SCRIPTS ORIGINAL_CONTROLS NET_056926 EARLIER_PUBLIC_SPHERES EXP1259_PUBLIC_SPHERES OUTPUT_DIR' >&2
    exit 2
}
p="$(cd "$(dirname "$0")" && pwd)"
reader="$1"
legacy="$2"
modern="$3"
fixtures="$4"
net="$5"
public="$6"
new="$7"
out="$8"
mkdir -p "$out"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
(cd "$p" && sha256sum -c frozen-after-sattarov-before-controls.sha256)
node "$p/classify_positions.cjs" "$reader" "$legacy" "$new/sattarov.SLDPRT" 39 20 > "$out/sattarov-initial.json"
while IFS='|' read -r key f U V digest; do
    printf '%s  %s\n' "$digest" "$f" | sha256sum --check --status
    node "$p/predict_forward_latitude.cjs" "$reader" "$legacy" "$modern" "$f" "$U" "$V" > "$work/$key-native.json"
    node "$p/check_forward_latitude.cjs" "$reader" "$legacy" "$modern" "$f" "$U" "$V" > "$work/$key.json"
done <<FILES
sattarov|$new/sattarov.SLDPRT|39|20|7339835a598b3ca806ebb31bff48c3ae82cb2fa566f438668ad7a557a0f824bf
mahsa|$new/mahsa.SLDPRT|68|34|f4f467d3579bbe82d7aa21ddb4b727487be38d946f8a78581db74464a20874f3
nickel|$new/nickel.SLDPRT|68|34|54b942958d76f039d076fa0b0eff0cb5f6573a9d9447776d1e2f730ba720394f
mit|$new/mit-ball.SLDPRT|68|34|85cf774ebeba65c359c71d9a64921d125445f1a5a112b395f8106e7545df99e3
sw2011|$fixtures/SW2011/C14_sphere/model.SLDPRT|68|34|4811427e99a684c8076a502f433c06c6887e1205bbe836d7c9acceb226471ca7
sw2022|$fixtures/SW2022/C14_sphere/model.SLDPRT|68|34|03b72028c5a3169a2af63cb3da896f5df1546641f6a660f583d27e39431a36a1
net|$net|68|34|55877f0df36b5bd8d2951d16d3263e65a12b7eac2094bb8374131783242b7805
pongrobot|$public/pongrobot-ball.SLDPRT|68|34|2c9f6a7950235a52e7dd9a8d11717c9c6ae859321ac005e697c0dff3342ed3ac
metalball|$public/metal-ball.SLDPRT|68|34|c8d5882c9abda0060f70875b034110314b549168fb22f61a0cd8cb6919920b97
practical|$public/practicalstudent.SLDPRT|129|65|9cf43f08425054481a5f8440b8e7d51cfc88075849bfa38b159a1b68f0b2d840
FILES
node "$p/summarize_latitude.cjs" "$work" sattarov mahsa nickel mit sw2011 sw2022 net pongrobot metalball practical > "$out/summary.json"
for f in "$work/"*.json; do xz -c "$f" > "$out/${f##*/}.xz"; done
