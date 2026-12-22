#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
{ cat "$s/EXP1460/native-input.cjs"
echo "for(const h of proof.keys())if(!h.startsWith('0739c559'))proof.delete(h);"
sed '/const raw=fs.readFileSync(path.join(root,name))/i\ if(!path.basename(name).startsWith("0739c559"))continue;' "$s/EXP1552/read.cjs" |
sed "s/if(e.tolerant)continue;/if(e.id!==1627||e.tolerant)continue;/; /fs.push(/i\\      if(s.name==='TORUS'){const v=s.values;geo={p:v.centre,a:v.axis,x:v.x_axis,M:v.major_radius,m:v.minor_radius};}"
} | node - "$w/reader-7fc7a2e" "$s" "$w/research" "$d" <(xz -dc "$s/EXP1448/checked.json.xz") | python3 -B "$d/check.py" "$s"
