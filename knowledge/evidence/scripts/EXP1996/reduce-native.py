"""Retain counts and typed identity evidence but omit unused diagnostic counters."""
import json,sys
q=json.load(sys.stdin)
for r in q:
    if 'stats' in r:r['stats'].pop('shiftedCornerPlane')
print(json.dumps(q,sort_keys=True,separators=(',',':')))
