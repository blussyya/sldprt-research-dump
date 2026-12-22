import json,lzma,sys
from pathlib import Path
from hashlib import sha256
S,P,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
expected={'original':'a04e19af8357ed9ad08d9644da83527cda7aad1451e7747ab05985a9285bb565',
          'net':'a9e53e638cc4067da298f1c49726ea1987dec665b95f99f12e145cc9c857e134'}
raw=P.read_bytes()
assert sha256(raw).hexdigest()==expected[mode]
alt=json.loads(lzma.decompress((S/f'EXP1078/{mode}-archive.json.xz').read_bytes()))
index={(r['file'],r['stream']):r['rows'] for r in alt}
rows=[]
for h,i,c,cfg,a,z,x,digest,_,lit,*_ in json.loads(raw)['rows']:
    if lit:continue
    assert z-a==86 and x==a+24
    rows.append([h,i,c,cfg,a,z,digest,len(index.get((h,i),[]))])
assert len(rows)=={'original':34,'net':18}[mode]
assert not any(r[-1] for r in rows)
print(json.dumps(dict(rows=rows),sort_keys=True,separators=(',',':')))
