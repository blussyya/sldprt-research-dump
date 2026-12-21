set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$p/EXP1885/seed.py" "$p" "$2" "$3" > "$t/join"
xz -dc "$p/EXP1670/scope.json.xz" | python3 -c 'import sys,json; W={tuple(r[:3]) for r in json.load(open(sys.argv[1]))["targets"]}; print(json.dumps([r for r in json.load(sys.stdin) if (r["h"][:8],r["stream"],r["frame"]) in W]))' "$t/join" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" | python3 -c 'import sys,json; W={tuple(r[:3]) for r in json.load(open(sys.argv[1]))["targets"]}; v=json.load(sys.stdin); v["frames"]=[r for r in v["frames"] if (r["h"][:8],r["stream"],r["frame"]) in W]; print(json.dumps(v))' "$t/join" > "$t/frames"
python3 -B "$p/EXP1885/project-inject.py" "$p/EXP1730/read.cjs" "$t/join" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" |
python3 -B "$d/compete.py" "$t/join" "$p/EXP1715/certify.py" "$d/original.json"
