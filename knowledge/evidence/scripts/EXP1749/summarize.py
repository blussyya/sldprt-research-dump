"""Tie selected two-support samples to the strictly interior chart rows."""
import json
import lzma
from pathlib import Path
import sys

selected = json.loads(Path(sys.argv[1]).read_bytes())
old = json.loads(lzma.decompress(Path(sys.argv[2]).read_bytes()))
charts = {(f['h'], f['stream'], f['frame'],r['curve']):r for f in old['frames'] for r in f['records']}
uses = []
seen = set()
for p in selected:
    for r in p['rows']:
        if r['status'] != 'sameSelectedPrimarySource':
            continue
        point = r['point']['unroundedSplinePlane']
        arc = r['archive']
        k = p['h'], arc['i'], arc['j'], arc['c']
        rows=charts[k]['sampleCount']
        assert r['selectedConfig']==arc['config'] and r['ownership']['visibleMember']==1
        assert r['source']['expandedDigest']==arc['ed'] and point['unroundedXYZNotEqual'] and point['roundedXYZBitsEqual']
        uses.append({'scope':k,'edge':r['ownership']['edge'],'row':arc['row'],'rows':rows,
                     'strictInteriorRow':0<arc['row']<rows-1,'sign':point['sign'],
                     'exactFINMatch':bool(point['exactFINPointMatches']),
                     'exactLIMITMatch':bool(point['exactLimitPointMatches'])})
        seen.add((*k[:3],r['ownership']['edge']))
assert len(uses)==11 and len(seen)==9
assert sum(r['sign']==0 for r in uses)==3
assert all(r['strictInteriorRow'] and not r['exactFINMatch'] and not r['exactLIMITMatch'] for r in uses if r['sign']==0)
print(json.dumps({'uses':uses,'distinctEdges':len(seen)},separators=(',',':')))
