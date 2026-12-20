#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1;s=$2;o=$3;n=$4;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
{
    node "$here/read_active_config_logs.cjs" "$r" "$o" "$here/active-log-scope.json"
    node "$here/read_active_config_logs.cjs" "$r" "$n" "$here/active-log-scope.json"
} | python3 -B "$here/check_active_config_logs.py" "$s" "$tmp/membership.json" >"$tmp/log-proof.json"
cmp "$tmp/log-proof.json" "$here/active-log-proof.json"
for g in original net; do
    dir=$o; if [ "$g" = net ]; then dir=$n; fi
    node "$here/check_active_log_native.cjs" "$r" "$s" "$dir" "$tmp/log-proof.json" "$g" |
        cmp - "$here/active-log-native-$g.json"
done
