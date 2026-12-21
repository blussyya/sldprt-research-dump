from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S,D,out=map(Path,sys.argv[1:])
src=S/'EXP2027'
p=lzma.decompress((src/'residual.ndjson.xz').read_bytes())
assert sha256(p).hexdigest()==json.loads((src/'counts.json').read_bytes())['residualSHA256']=='8db0a61c2fecd31bea32ff60311964408a833632b400075aa5556cd3f38e39a8'
proof,=json.loads((D/'original.json').read_bytes())
assert proof['h'].startswith('3c4752f1') and proof['stream']==proof['frame']==proof['config']==0
new=[]
for r in proof['rows']:
    assert r['z']-r['a']==16 and r['type']=='R' and r['uniqueBest']
    c,y=r['pairs']
    assert c['kind']=='CONE' and c['literalFrameAxisLineDifferent'] and c['agreesWithOffsetDirection']
    assert y['kind']=='CYLINDER' and y['exact'] and not any(x[1]for x in r['displaced'])
    a,b=r['a'],r['z']
    new.extend([[a,a+8,'localBlend.documentedOffsetFirstSupportBE64',2029,'plain'],
                [a+8,b,'localBlend.checkedOffsetSecondSupportBE64',2029,'plain']])
assert len(new)==4
offsets={(new[i][0],new[i+1][1])for i in (0,2)}
assert offsets=={(35052,35068),(36003,36019)}
delta=[[proof['h'],0,0,new]]
db=(json.dumps(delta,separators=(',',':'))+'\n').encode()
(out/'delta.json').write_bytes(db)
g=bytearray();remain=Counter()
for h,i,j,rows in map(json.loads,p.splitlines()):
    keep=[]
    for a,b,k,v in rows:
        if (h,i,j)==(proof['h'],0,0) and (a,b) in offsets:
            assert (k,v)==('BLENDED_EDGE.range','f')
            offsets.remove((a,b))
        else:
            keep.append([a,b,k,v]);remain[k+'|'+v]+=b-a
    g.extend((json.dumps([h,i,j,keep],separators=(',',':'))+'\n').encode())
assert not offsets and sum(remain.values())==77976 and len(g.splitlines())==289
(out/'residual.ndjson').write_bytes(g)
print(json.dumps(dict(newBytes=32,remaining=77976,frames=289,byField=remain,
                      deltaSHA256=sha256(db).hexdigest(),residualSHA256=sha256(g).hexdigest()),
                 sort_keys=True,separators=(',',':')))
