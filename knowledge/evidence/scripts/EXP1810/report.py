import json,sys
x=json.load(sys.stdin)
assert len(x['frames'])==289
z=[{k:r[k] for k in ('h','stream','frame','code','config','expandedDigest','sweptHeads')} for r in x['frames'] if r['sweptHeads']]
assert sum(len(r['sweptHeads']) for r in z)==5
print(json.dumps(z,separators=(',',':'),sort_keys=True))
