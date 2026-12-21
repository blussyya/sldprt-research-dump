set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
(cd "$p/EXP1451" && printf '%s  %s\n' c7cb8f0647ae7554ae12939f5bfe133bff1e5d1ef2a8cd24c878de87d3857c07 read-net.cjs aa19c3c27600f4d1556767d4f37ea68bbff2d88bc394c8ef7cc789a1b236d806 original-parts.json | sha256sum -c >/dev/null)
node "$p/EXP1451/read-net.cjs" "$w/reader-7fc7a2e" "$w/net-source/parts" "$p/EXP1451/original-parts.json" |
python3 -B "$d/check.py"
