"""Add literal sense bytes only inside the checked exact residual."""
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

observed,prior,source=map(Path,sys.argv[1:])
read=lambda p:lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes()
raw=read(prior)
assert sha256(raw).hexdigest()=='a6a9b81d261660c23e96353646a796d2ac12bd418289f62abe6c3b943709e0eb'
old={(h,s,i):v for h,s,i,v in map(json.loads,raw.splitlines())}
q=json.loads(read(source))
key=lambda f:(f['h'],f['stream'],f['frame'])
frames={key(f):f for f in q['frames']}
assert old.keys()==frames.keys() and len(frames)==289
result=json.loads(read(observed))
out=[]; total=0
for h,s,i,stream,expanded,rows,_ in result['frames']:
    f=frames[h,s,i]
    assert (f['streamDigest'],f['expandedDigest'])==(stream,expanded)
    actual={(a,b) for a,b,k,t in old[h,s,i] if (k,t)==('CYLINDER.sense','c')}
    expect={(a,a+1) for _,a,*_ in rows}
    assert actual==expect and len(expect)==len(rows)
    out.append([h,s,i,expanded,[[a,a+1,'localCYLINDER.sense.literal'+('Plus' if octet==43 else 'Minus')+'Octet',1854,'plain']
                               for _,a,octet,_ in rows]])
    total+=len(rows)
assert total==4699==result['summary']['cylinders']
print(json.dumps(out,separators=(',',':')))
