from collections import defaultdict
import json,lzma,sys
with lzma.open(sys.argv[1]) as f:
    a=json.load(f)
with lzma.open(sys.argv[2]) as f:
    frames={(r['h'],r['stream'],r['frame']):r for r in json.load(f)['frames']}
ranges=defaultdict(list)
for h,cfg,stream,frame,digest,code,_,_,ax,off,flag,verdict,_ in a['rows']:
    k=(h,stream,frame)
    r=frames[k]
    assert (r['config'],r['expandedDigest'],r['code'])==(cfg,digest,code)
    if flag or verdict!='unequalCorner':
        continue
    assert 0<=off<r['bytes']
    ranges[k].append([off,off+1,'localNurbsSurface.'+['u','v'][ax]+'StoredOpenFlag',1787,'plain'])
assert sum(map(len,ranges.values()))==1684
for spans in ranges.values():
    spans.sort()
    assert len({r[0] for r in spans})==len(spans)
print(json.dumps([[*k,v] for k,v in sorted(ranges.items())],separators=(',',':')))
