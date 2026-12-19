"""Locate the copied property core by its trailing identity matrix."""
from collections import Counter,defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

root,maps,S,appearance=map(Path,sys.argv[1:])
S=S.resolve()
sys.path.insert(0,str(S/'EXP183'))
from arrays import inputs

wanted=defaultdict(list)
for r in json.loads(gzip.decompress(appearance.read_bytes())):
    wanted[r[0],r[1]].append(r)
I=struct.pack('<9d',1,0,0,0,1,0,0,0,1)
rows=[]
counts=Counter()
for f in inputs(root,maps):
    d=f['sha']
    for s in f['streams']:
        i=s['id'];b=s['data']
        for _,_,code,cfg,order,_,_,_,a,_ in wanted.get((d,i),()):
            counts['appearanceRows']+=1
            cfg0=[r for r in f['streams'] if r['type']=='Config-N' and r['name'].rsplit('/',1)[-1]=='Config-'+str(cfg)]
            candidates=[]
            for p in range(a+119,min(a+185,len(b)-248)+1):
                if b[p+176:p+248]!=I:
                    continue
                vals=struct.unpack_from('<12d',b,p)
                if not all(math.isfinite(x)for x in vals)or not min(vals[3:6])>0:
                    continue
                j=-1
                if len(cfg0)==1:
                    x=cfg0[0]['data']
                    candidate=b[p:p+248]
                    j=x.find(candidate)
                    if j>=0 and x.find(candidate,j+1)>=0:
                        j=-2
                candidates.append((p,j,cfg0[0]['id']if len(cfg0)==1 else None))
            if len(candidates)!=1:
                counts['noUniqueCore']+=1
                continue
            p,j,part=candidates[0]
            if j>=0:counts['confirmedCopy']+=1
            else:counts['noConfirmedCopy']+=1
            rows.append(dict(file=d,stream=i,config=cfg,code=code,order=order,appearanceEnd=a,copyAt=j,copyStream=part,
                             at=p,end=p+248,sha256=hashlib.sha256(b[p:p+248]).hexdigest()))
print(json.dumps(dict(counts=counts,rows=rows),indent=1))
