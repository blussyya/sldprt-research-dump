"""Locate candidate mass fields in the earlier checked configuration slots."""
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

root,maps,S,group=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]
S=S.resolve()
sys.path.insert(0,str(S/'EXP183'))
from arrays import inputs

I=struct.pack('<9d',1,0,0,0,1,0,0,0,1)
W=defaultdict(list)
for r in json.loads((S/'EXP1043'/'checked.json').read_bytes())[group]['records']:
    if r['state']=='checked':
        W[r['file']].append(r)
rows=[]
counts=Counter()
for f in inputs(root,maps):
    d=f['sha']
    for r in W.get(d,()):
        possible=[]
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            key=s['name'].rsplit('/',1)[-1]
            if not key.startswith('Config-') or not key[7:].isdecimal():
                continue
            i=int(key[7:])
            if (s['id']if group=='original'else i)!=r['stream']:
                continue
            p=r['manager']+23
            b=s['data']
            if hashlib.sha256(b[p:r['views']]).hexdigest()!=r['digest']:
                continue
            possible.append((i,s,p))
        if len(possible)!=1:
            counts['unresolvedArchive']+=1
            continue
        i,s,p=possible[0]
        b=s['data']
        CM=[v for v in f['streams']if v['type']=='CMgr']
        for index,slot in enumerate(r['slots']):
            if slot.get('inactive'):
                continue
            counts['activeSlots']+=1
            u,v=slot['matrix'];d0,d1=slot['firstDoubles']
            a=p+u-176
            z=p+v
            if not p+slot['start']+4<=a<a+96<=z<=p+slot['end'] or z-a!=248 or b[z-72:z]!=I:
                counts['differentLayout']+=1
                continue
            val=struct.unpack_from('<12d',b,a)
            if not all(math.isfinite(x)for x in val)or min(val[3:6])<=0:
                counts['noPositiveMassCore']+=1
                continue
            copyAt=CM[0]['data'].find(b[a:z])if len(CM)==1 else -1
            row=dict(file=d,code=r['code'],stream=s['id'],config=i,at=a,end=z,copyAt=copyAt,
                     manager=r['manager'],slot=index,relativeToDoubles=a-(p+d0),
                     payloadSHA256=hashlib.sha256(b[a:z]).hexdigest())
            rows.append(row)
print(json.dumps(dict(counts=counts,rows=rows),indent=1))
