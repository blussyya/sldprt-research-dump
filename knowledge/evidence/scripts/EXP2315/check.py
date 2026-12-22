from collections import Counter
import json
from pathlib import Path
import sys

mode, baseline = sys.argv[1:3]
before=json.load(open(baseline))
key=lambda r: tuple(r[k] for k in ('h','stream','frame')) if mode=='optional' else r['h']
frames={
    tuple(row[:3]) if mode=='optional' else row[0]: row
    for row in before['frames']
}
groups={}
examples={}
by_type=Counter()
by_archive=Counter()
for raw in sorted(json.load(sys.stdin),key=key):
    row=frames.pop(key(raw))
    if mode=='optional':
        cols=['h','stream','frame','code','config','expandedDigest','streamDigest','counts']
    else:
        cols=['h','code','config','digest','streamDigest','counts']
    assert [raw[c] for c in cols] == row
    assert sum(n for _,n in raw['single']) == raw['counts'].get('single-use typed surface',0)
    for label,n in raw['single']:
        name,*values=label.split('|')
        shape='|'.join(values)
        by_type[(name,shape)]+=n
        by_archive[(raw['code'],shape)]+=n
        groups.setdefault(shape,set()).add(raw['h'])
    for shape,example in raw['examples']:
        k=(raw['code'],shape)
        examples.setdefault(k,[raw['h'],raw['config'],raw.get('stream'),raw.get('frame'),example])
assert not frames
assert sum(by_archive.values())==before['counts']['single-use typed surface']
print(json.dumps({
    'mode': mode,
    'byType': [[*k,n] for k,n in sorted(by_type.items())],
    'bySaveCode': [[*k,n] for k,n in sorted(by_archive.items())],
    'byShape': [[k,len(v)] for k,v in sorted(groups.items())],
    'firstExamples':[[*k,x] for k,x in sorted(examples.items())],
},sort_keys=True,separators=(',',':')))
