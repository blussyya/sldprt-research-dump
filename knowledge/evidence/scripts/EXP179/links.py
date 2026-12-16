"""EXP-179. Compare the optional ghost word with the preceding named feature."""
import gzip
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE/'EXP170'))
from names import inputs, candidates, features_tag

root, maps, records, output = map(Path, sys.argv[1:])
controls = {}
for row in json.loads((HERE/'EXP088/ghost/controlled.json').read_text()):
    controls[row['sha256'][:8]] = {x['id']:x['refs'][0] for x in row['ghosts']}
tables = {(d,i):spans for d,i,spans in json.loads(gzip.decompress(records.read_bytes()))}
pattern = re.compile(rb'(?=.[\x80-\xff]\x02\x00\x00\x00.{11}.{4}\x00{12})', re.S)
counts = Counter()
controls_by_type = Counter()
links = []
for f in inputs(root, maps):
    d = f['sha'][:8]
    archives = {s['name'].split('/')[-1]:s for s in f['streams'] if s['type']=='Config-N-ResolvedFeatures'}
    local = {entry[3] for s in f['streams'] for entry in tables.get((d,s['id']),[]) if entry[2]=='ghost'}
    for s in f['streams']:
        entries = tables.pop((d,s['id']), [])
        keys = {entry[3]:entry for entry in entries if entry[2]=='ghost'}
        if not keys:
            continue
        high, = [entry[4] for entry in entries if entry[2]=='ghostHeader']
        b = s['data']
        rf = archives[s['name'].split('/')[-1]+'-ResolvedFeatures']
        raw = rf['data']
        names = [(x,ident) for x,y,ident,name in candidates(raw,features_tag(raw))]
        hits = defaultdict(list)
        for match in pattern.finditer(raw):
            a = match.start()
            ref, = struct.unpack_from('<H', raw, a)
            key, = struct.unpack_from('<I', raw, a+17)
            if not (32768 < ref < 65535 and 10000 < key <= high):
                continue
            if key not in keys:
                counts['otherConfig' if key in local else 'unlisted'] += 1
                continue
            hits[key].append(a)
        known = controls.pop(d, None)
        if known is not None:
            assert set(known) == set(keys)
        for ident,(start,end,label,_,kind) in keys.items():
            positions = hits.get(ident, [])
            counts['hits.'+str(len(positions))] += 1
            ident_value = struct.unpack_from('<i',b,start+20)[0] if kind else None
            if kind and ident_value != -1:
                assert ident_value > 0 and positions
                counts['positive'] += 1
                counts['positionsChecked'] += len(positions)
                for at in positions:
                    before = max((x,k) for x,k in names if x < at)
                    assert ident_value == before[1]
            if known is not None:
                row = known[ident]
                assert positions == [row['compAt']]
                controls_by_type[str(kind)+'/'+row['class']] += 1
                if kind == 8:
                    assert ident_value == row['within']['id'] and ident_value != row['feature']
                else:
                    assert kind == 20 and ident_value == -1 and row['feature'] == 5
            links.append([d, s['id'], start, ident, kind, ident_value, rf['id'], positions])
assert not tables and not any(controls.values())
output.write_text(json.dumps(links,separators=(',', ':'))+'\n')
print(json.dumps(dict(counts=counts,controls=controls_by_type),indent=2,sort_keys=True))
