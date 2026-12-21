#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
tar -xJf "$d/prior-deltas.tar.xz" -C "$t" --no-same-owner --no-same-permissions 1709.json 1715.json 1721.json 1744.json 1745.json
bash "$d/replay.sh" "$w" "$t" "$s/EXP1882/proof.json" | cmp - "$d/original.json"
bash "$d/competition.sh" "$w" "$t" "$s/EXP1882/proof.json" | cmp - "$d/competition.json"
bash "$d/replay-net.sh" "$w" | cmp - <(xz -dc "$d/net.json.xz")
bash "$d/ledger.sh" "$s" | cmp - "$d/counts.json"
